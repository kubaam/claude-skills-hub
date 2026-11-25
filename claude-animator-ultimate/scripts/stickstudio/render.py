"""Film render orchestration: spec -> lint -> voice -> plan -> Blender per shot -> post -> H.264 -> mix/mux -> QA.

    python -X utf8 -m stickstudio.render SPEC.json OUT_DIR [--stills] [--storyboard sheet.png] [--force]

Per-shot Blender renders are cached in OUT_DIR/shots/NN (keyed by a fingerprint of the shot plan); `shots` forces
those indices to re-render. Post runs per film frame: transition from the previous shot's handle frames, fx
overlays, POV vignette, burned captions; frames are piped raw into ffmpeg (libx264 CRF 17, yuv420p, faststart).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import fx as fxmod
from . import retention
from .blender import BlenderError, run_blender
from .captions import Caption, CaptionStyle, Word, burn, group_words
from .draw import Canvas, font
from .lint import LintReport, format_report, lint_script, lint_shots
from .plan import TRANSITION_S, ShotPlan, ShotTiming, plan_film, resolve_time, shot_move, shot_timings, write_shot
from .spec import Film, parse, read

BLENDER_TIMEOUT_S = 3600.0
BLENDER_WORKERS = max(1, min(2, (os.cpu_count() or 2) // 4))  # stills: one frame each, scene build (CPU) dominates
# full shots: EEVEE is GPU-bound and parallel Blenders thrash the GPU (measured: 2 processes = 2x slower in total)
RENDER_WORKERS = max(1, int(os.environ.get("STICKSTUDIO_RENDER_WORKERS", "1")))
FFMPEG_TIMEOUT_S = 900.0
LINT_LIGHT = {"overcast": "day", "studio": "day"}  # lint knows day/golden/night only
FX_DUR_S = {"impact": 0.28, "flash": 0.18, "confetti": 2.5, "speed_lines": 0.6}
SPOKEN_WPS_MIN = 3.55  # narration words / spoken span; shot leads/tails bring the film to ~3.3-3.6 words/s
SPOKEN_WPS_TARGET = 3.75
VOICE_RATE_MAX = 15  # %: above this edge-tts sounds rushed (review 2026-11-25); fit the script length instead
VOICE_RATE_STEPS = 2
VOICE_WPS_BAND = (2.6, 3.9)  # film words/s of a real edge-tts read at +0..+15 % (measured 2.77-2.85 here, Andrew +15 %)
STORYBOARD_COLS = 7
STORYBOARD_MAX_W = 540


class FilmLintError(RuntimeError):
    """Script or shot lint found errors (pass force=True to render anyway)."""


class EncodeError(RuntimeError):
    """ffmpeg failed or timed out while encoding frames."""


@dataclass
class Result:
    report: Path
    video: Path | None = None
    stills: list[Path] = field(default_factory=list)
    contact: Path | None = None
    qa_passed: bool | None = None
    lint_ok: bool = True


class _Clock:
    def __init__(self) -> None:
        self.timings: dict[str, float] = {}

    def lap(self, name: str, t0: float) -> None:
        self.timings[name] = round(self.timings.get(name, 0.0) + time.monotonic() - t0, 3)


# ---------------------------------------------------------------- lint / voice
def lint_film(film: Film, timings: Sequence[ShotTiming]) -> tuple[LintReport, LintReport]:
    total = sum(t.duration for t in timings)
    voiced = all(t.voice_src is not None for t in timings)
    # real voice timing: judge the measured read against what edge-tts actually speaks, not the 3.6 w/s estimate
    script = lint_script(film.narration, total, film.style, wps_band=VOICE_WPS_BAND if voiced else None)
    rows: list[dict[str, object]] = []
    for s, t in zip(film.shots, timings):
        light = s.light or str(film.sets[s.set].world.get("preset", "day"))
        rows.append({"duration": t.duration, "camera": s.camera.type, "light": LINT_LIGHT.get(light, light),
                     "move": shot_move(film, s), "text": s.text})
    return script, lint_shots(rows)


def _findings(rep: LintReport) -> list[dict[str, object]]:
    return [{"level": f.level, "rule": f.rule_id, "message": f.message, "index": f.sentence_index}
            for f in rep.findings]


def narrate(film: Film, audio_dir: Path) -> tuple[list[Word], Path] | None:
    """TTS the whole narration once (natural prosody); None when the voice is disabled."""
    if not film.voice.enabled:
        return None
    from .voice import synthesize

    from .lint import count_words

    rate = film.voice.rate
    res = synthesize(film.narration, audio_dir / "narration.wav", film.voice.voice, rate)
    n_words = count_words(film.narration)
    for _ in range(VOICE_RATE_STEPS):  # edge-tts reads slower than the script pace: raise the rate, never lower it
        span = res.words[-1].end - res.words[0].start if res.words else 0.0
        wps = n_words / span if span > 0 else math.inf
        cur = int(rate.rstrip("%"))
        if wps >= SPOKEN_WPS_MIN or cur >= VOICE_RATE_MAX:
            break
        # edge-tts speeds up a little faster than its rate %, hence the 0.85 exponent (measured: +6% -> +42% = 1.48x)
        nxt = min(VOICE_RATE_MAX, math.ceil((1 + cur / 100) * (SPOKEN_WPS_TARGET / wps) ** 0.85 * 100 - 100))
        if nxt <= cur:
            break
        rate = f"+{nxt}%"
        res = synthesize(film.narration, audio_dir / "narration.wav", film.voice.voice, rate)
    (audio_dir / "voice_rate.txt").write_text(rate, "utf-8")
    return [Word(w.text, w.start, w.end) for w in res.words], res.wav_path


def voice_track(raw_wav: Path, timings: Sequence[ShotTiming], total: float, out_wav: Path) -> Path:
    """Re-time the narration: each shot's sentence window is placed at that shot's film start."""
    import numpy as np

    from .mix import decode_audio, write_wav
    from .sfx import SR, n_samples, place

    src = decode_audio(raw_wav)
    out = np.zeros(n_samples(total), dtype=np.float64)
    for tm in timings:
        if tm.voice_src is None:
            raise ValueError(f"shot {tm.index}: no voice window (timing was not built from the narration)")
        a, b = tm.voice_src
        place(out, src[round(a * SR):round(b * SR)].astype(np.float64), round(tm.start * SR))
    return write_wav(out_wav, out)


# ---------------------------------------------------------------- Blender
def _fingerprint(sp: ShotPlan, film: Film) -> str:
    pd = sp.plan_dict(film, {a.id: Path(a.id) for a in sp.actors})
    looks = [repr(film.cast[a.id].look) for a in sp.actors]
    blob = json.dumps(pd, sort_keys=True) + repr([a.cards for a in sp.actors]) + repr(looks)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def render_shot(sp: ShotPlan, film: Film, shot_dir: Path, force: bool = False,
                timeout: float = BLENDER_TIMEOUT_S) -> tuple[list[Path], bool]:
    """Blender frames for one shot (still_0001.png ...), reusing a cached render when the plan is unchanged.

    Frames are rendered through build.py's --stills path: its animation path (render(animation=True)) segfaults in
    Blender 5.3 (deg_check_base_in_depsgraph) after frame 1 on some shots with character cards."""
    fp = _fingerprint(sp, film)
    fp_file = shot_dir / "fingerprint.txt"
    frames = sorted(shot_dir.glob("still_*.png"))
    if not force and fp_file.is_file() and fp_file.read_text("utf-8") == fp and len(frames) == sp.timing.rendered:
        return frames, True
    for f in frames:
        f.unlink()
    if (shot_dir / "cards").is_dir():
        shutil.rmtree(shot_dir / "cards")
    plan_path = write_shot(sp, film, shot_dir)
    todo = list(range(1, sp.timing.rendered + 1))
    try:
        run_blender(plan_path, shot_dir, stills=todo, timeout=timeout, log=shot_dir / "blender.log")
    except BlenderError:  # EEVEE crashes now and then mid-shot (render_read_result): resume once from the gap
        left = [k for k in todo if not (shot_dir / f"still_{k:04d}.png").is_file()]
        run_blender(plan_path, shot_dir, stills=left, timeout=timeout, log=shot_dir / "blender_retry.log")
    frames = [shot_dir / f"still_{k:04d}.png" for k in todo]
    frames = [f for f in frames if f.is_file()]
    if len(frames) != sp.timing.rendered:
        raise RuntimeError(f"shot {sp.timing.index}: Blender wrote {len(frames)} frames, expected "
                           f"{sp.timing.rendered} in {shot_dir}")
    fp_file.write_text(fp, "utf-8")
    return frames, False


def render_stills(film: Film, plans: Sequence[ShotPlan], out_dir: Path, workers: int = BLENDER_WORKERS,
                  timeout: float = BLENDER_TIMEOUT_S) -> list[Path]:
    """The middle frame of each planned shot as a PNG (one Blender run per shot, one-frame plan)."""

    def one(sp: ShotPlan) -> Path:
        d = out_dir / f"{sp.timing.index:02d}"
        if d.is_dir():
            shutil.rmtree(d)
        plan_path = write_shot(sp, film, d, frames=[sp.timing.frames // 2])
        still = run_blender(plan_path, d, stills=[1], timeout=timeout, log=d / "blender.log")[0]
        return still.replace(out_dir / f"shot_{sp.timing.index:02d}.png")

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:  # each job is a Blender subprocess
        return list(pool.map(one, plans))


# ---------------------------------------------------------------- post
def film_captions(film: Film, timings: Sequence[ShotTiming]) -> list[Caption]:
    words = [Word(w.text, tm.start + w.start, tm.start + min(w.end, tm.duration)) for tm in timings for w in tm.words]
    return group_words([w for w in words if w.end > w.start], keywords=film.captions.keywords)


def _overlay(film: Film, sp: ShotPlan, k: int) -> Image.Image | None:
    """Transparent RGBA layer with the shot's fx active at rendered frame k (None when nothing is active)."""
    fps, w, h = film.format.fps, film.format.width, film.format.height
    t = k / fps
    active = []
    for i, cue in enumerate(sp.shot.fx):
        tr = t - resolve_time(cue.at, sp.timing, sp.shot.text)
        if 0 <= tr < FX_DUR_S[cue.type]:
            active.append((i, cue.type, tr))
    if not active:
        return None
    cv = Canvas(w, h, ss=2, bg=(255, 255, 255), transparent=True)
    for i, kind, tr in active:
        seed = f"{sp.timing.index}:{i}"
        if kind == "impact":
            x, y = sp.subject_px(k, w, h)
            fxmod.impact(cv, x, y, 0.16 * w, tr, seed=seed)
        elif kind == "flash":
            fxmod.flash(cv, tr)
        elif kind == "confetti":
            fxmod.confetti(cv, w, h, tr, seed=seed)
        else:
            fxmod.speed_lines(cv, w, h, t, seed=seed, radial=True)
    return cv.finish()


def _post_frame(film: Film, plans: Sequence[ShotPlan], frames: Sequence[Sequence[Path]], i: int, k: int,
                captions: Sequence[Caption], style: CaptionStyle) -> Image.Image:
    sp = plans[i]
    img = Image.open(frames[i][k]).convert("RGB")
    n_tr = round(TRANSITION_S[sp.shot.transition] * film.format.fps) if i > 0 else 0
    if k < n_tr:
        prev = plans[i - 1].timing
        a = Image.open(frames[i - 1][prev.frames + k]).convert("RGB")  # outgoing shot keeps moving (handle frames)
        img = fxmod.transition(a, img, sp.shot.transition, (k + 1) / (n_tr + 1))
    layer = _overlay(film, sp, k)
    if layer is not None:
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    if sp.shot.camera.type == "pov":
        img = fxmod.vignette(img, 0.45)
    if film.captions.enabled:
        img = burn(img, captions, sp.timing.start + k / film.format.fps, style)
    return img


def encode(film: Film, plans: Sequence[ShotPlan], frames: Sequence[Sequence[Path]], out_mp4: Path,
           timeout: float = FFMPEG_TIMEOUT_S) -> Path:
    w, h, fps = film.format.width, film.format.height, film.format.fps
    captions = film_captions(film, [p.timing for p in plans]) if film.captions.enabled else []
    style = CaptionStyle(fps=float(fps))
    log = out_mp4.with_suffix(".ffmpeg.log")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)]
    t0 = time.monotonic()
    with log.open("wb") as err:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err)
        assert proc.stdin is not None
        try:
            for i, sp in enumerate(plans):
                for k in range(sp.timing.frames):
                    if time.monotonic() - t0 > timeout:
                        raise EncodeError(f"encoding {out_mp4.name} exceeded {timeout:.0f}s at shot {i} frame {k}")
                    img = _post_frame(film, plans, frames, i, k, captions, style)
                    if img.size != (w, h):
                        raise EncodeError(f"shot {i} frame {k}: {img.size} != {w}x{h}")
                    proc.stdin.write(img.tobytes())
            proc.stdin.close()
            code = proc.wait(timeout=max(1.0, timeout - (time.monotonic() - t0)))
        except BrokenPipeError as exc:
            proc.kill()
            proc.wait(timeout=30)
            raise EncodeError(f"ffmpeg closed the pipe: {log.read_text('utf-8', 'replace')[-1500:]}") from exc
        except (subprocess.TimeoutExpired, EncodeError) as exc:
            proc.kill()
            proc.wait(timeout=30)
            raise EncodeError(f"encoding {out_mp4.name} failed: {exc}") from exc
    if code != 0:
        raise EncodeError(f"ffmpeg exit {code} for {out_mp4}: {log.read_text('utf-8', 'replace')[-1500:]}")
    return out_mp4


# ---------------------------------------------------------------- audio
def mix_audio(film: Film, timings: Sequence[ShotTiming], audio_dir: Path, voice_wav: Path | None) -> Path | None:
    """Voice (re-timed) + music bed + word-anchored SFX, loudness-normalised; None when there is nothing to mix."""
    from .mix import Cue, mix, write_wav
    from .music import render as render_music

    total = sum(t.duration for t in timings)
    cues = [Cue(c.name, tm.start + resolve_time(c.at, tm, s.text), c.gain_db, seed=31 * s.index + j)
            for s, tm in zip(film.shots, timings) for j, c in enumerate(s.sfx)]
    cues = [c for c in cues if c.t < total]
    music = None
    if film.music.enabled:
        stop = film.music.stop_at_shot
        stop_at = timings[stop].start if stop is not None and timings[stop].start > 0 else None
        music = render_music(film.music.mood, total, seed=film.music.seed, stop_at=stop_at)
    out = audio_dir / "mix.wav"
    if voice_wav is not None:
        return mix(voice_wav, music, cues, out, total).path
    if music is not None:  # no narration: the bed takes the voice's role as level reference
        bed = write_wav(audio_dir / "music.wav", music)
        return mix(bed, None, cues, out, total).path
    return None


# ---------------------------------------------------------------- entry points
def prepare(film: Film, out_dir: Path, words: Sequence[Word] | None = None,
            clock: _Clock | None = None) -> tuple[list[ShotTiming], Path | None, list[float] | None]:
    """Shot timings (+ re-timed voice track and its lip-sync envelope when narrated)."""
    clock = clock or _Clock()
    t0 = time.monotonic()
    narration = None if words is not None else narrate(film, out_dir / "audio")
    clock.lap("voice", t0)
    timings = shot_timings(film, list(words) if words is not None else (narration[0] if narration else None))
    if narration is None:
        return timings, None, None
    from .voice import rms_envelope

    total = sum(t.duration for t in timings)
    vt = voice_track(narration[1], timings, total, out_dir / "audio" / "voice.wav")
    return timings, vt, rms_envelope(vt, film.format.fps)


def directed(spec_path: str | Path) -> tuple[Film, dict[str, object], list[str]]:
    """Validate the authored spec, run the retention director pass over it, and parse the result."""
    raw = read(spec_path)
    parse(raw)  # report authoring errors against the author's own spec
    spec_dict, changes = retention.direct_with_changes(raw)
    return parse(spec_dict), spec_dict, changes


def make(spec_path: str | Path, out_dir: str | Path, stills_only: bool = False, shots: Sequence[int] | None = None,
         force: bool = False, words: Sequence[Word] | None = None, workers: int | None = None) -> Result:
    """Render a film spec to OUT_DIR/<slug>.mp4 (or per-shot stills) and write OUT_DIR/report.json.

    The retention director pass (retention.direct) runs before planning; its output is saved as directed.json.
    shots: full render -> indices forced to re-render (others reuse cached frames); stills -> only these shots.
    force: render even when lint or the retention script gate fails. words: narration word timings (film seconds)
    instead of TTS. workers: Blender processes in parallel (one shot each); default BLENDER_WORKERS for stills,
    RENDER_WORKERS for full shots.
    """
    clock = _Clock()
    out = Path(out_dir).resolve()  # Blender resolves relative paths against its own directory
    out.mkdir(parents=True, exist_ok=True)
    film, spec_dict, changes = directed(spec_path)
    (out / "directed.json").write_text(json.dumps(spec_dict, indent=2), "utf-8")
    n = len(film.shots)
    picked = sorted(set(shots)) if shots is not None else list(range(n))
    bad = [i for i in picked if not 0 <= i < n]
    if bad:
        raise ValueError(f"shot indices {bad} outside 0..{n - 1}")
    timings, voice_wav, envelope = prepare(film, out, words, clock)
    total = sum(t.duration for t in timings)
    script_rep, shot_rep = lint_film(film, timings)
    lint_ok = script_rep.ok and shot_rep.ok
    score = retention.score_script(film.narration, total)
    report: dict[str, object] = {
        "title": film.title, "spec": str(Path(spec_path).resolve()),
        "format": {"width": film.format.width, "height": film.format.height, "fps": film.format.fps},
        "duration": round(total, 3),
        "lint": {"ok": lint_ok, "script": _findings(script_rep), "shots": _findings(shot_rep)},
        "retention": {"script": {"verdict": score.verdict, "passed": score.passed, "total": score.total,
                                 "hook": score.hook.total, "parts": score.parts, "words_per_s": score.words_per_s,
                                 "fixes": score.fixes},
                      "director_changes": changes},
    }
    rate_file = out / "audio" / "voice_rate.txt"
    if words is None and film.voice.enabled and rate_file.is_file():
        report["voice_rate"] = rate_file.read_text("utf-8")  # may be above the spec's rate (auto-raised)
    report_path = out / "report.json"
    if (not lint_ok or not score.passed) and not force:
        report["error"] = "lint errors or retention gate failed; pass force=True to render anyway"
        report_path.write_text(json.dumps(report, indent=2), "utf-8")
        raise FilmLintError(f"{format_report(script_rep)}\n{format_report(shot_rep)}\nretention: {score.verdict} "
                            f"(script {score.total}, hook {score.hook.total}); fixes: {'; '.join(score.fixes)}")
    t0 = time.monotonic()
    plans = plan_film(film, timings, envelope)
    clock.lap("plan", t0)
    shot_rows: list[dict[str, object]] = [{"index": p.timing.index, "start": round(p.timing.start, 3),
                                           "frames": p.timing.frames, "handle": p.timing.handle, **p.meta}
                                          for p in plans]
    report["shots"] = shot_rows
    result = Result(report_path, lint_ok=lint_ok and score.passed)
    if stills_only:
        t0 = time.monotonic()
        result.stills = render_stills(film, [plans[i] for i in picked], out / "stills", workers or BLENDER_WORKERS)
        clock.lap("blender", t0)
    else:
        t0 = time.monotonic()
        with ThreadPoolExecutor(max_workers=max(1, workers or RENDER_WORKERS)) as pool:  # one Blender per job
            done = list(pool.map(lambda p: render_shot(p, film, out / "shots" / f"{p.timing.index:02d}",
                                                       force=shots is not None and p.timing.index in picked), plans))
        clock.lap("blender", t0)
        frames = [fr for fr, _ in done]
        for row, (_, cached) in zip(shot_rows, done):
            row["cached"] = cached
        slug = re.sub(r"[^a-z0-9]+", "-", film.title.lower()).strip("-") or "film"
        t0 = time.monotonic()
        silent = encode(film, plans, frames, out / f"{slug}.video.mp4")
        clock.lap("encode", t0)
        t0 = time.monotonic()
        mixed = mix_audio(film, timings, out / "audio", voice_wav)
        final = out / f"{slug}.mp4"
        if mixed is not None:
            from .mix import mux

            mux(silent, mixed, final)
            silent.unlink()
        else:
            silent.replace(final)
        clock.lap("audio", t0)
        result.video = final
        t0 = time.monotonic()
        from .qa import QAError, contact_sheet, run_gates

        try:
            qa = run_gates(final, {"width": film.format.width, "height": film.format.height,
                                   "fps": float(film.format.fps), "duration": round(total, 3)})
            report["qa"] = {"passed": qa.passed, "gates": [{"name": g.name, "passed": g.passed, "detail": g.detail}
                                                           for g in qa.gates]}
            pace = retention.pacing(final, retention.spec_timing(spec_dict))
            report["pacing"] = {"passed": pace.passed, "dead_pct": pace.dead_pct, "overload_pct": pace.overload_pct,
                                "longest_dead_s": pace.longest_dead_s,
                                "gates": [{"name": g.name, "passed": g.passed, "detail": g.detail} for g in pace.gates]}
            result.qa_passed = qa.passed and pace.passed
            result.contact = contact_sheet(final, out / "contact.png")
        except QAError as exc:
            report["qa_error"] = str(exc)
            result.qa_passed = False
        clock.lap("qa", t0)
        report["video"] = str(final)
        report["audio"] = str(mixed) if mixed else None
    report["stills"] = [str(s) for s in result.stills]
    report["timings_s"] = clock.timings
    report_path.write_text(json.dumps(report, indent=2), "utf-8")
    return result


def _keyword(text: str) -> str:
    toks = [re.sub(r"[^\w]+", "", t) for t in text.split()]
    nums = [t for t in toks if any(c.isdigit() for c in t)]
    return (nums or sorted(toks, key=len, reverse=True) or [""])[0].upper()


def _fit(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont | ImageFont.ImageFont, width: int) -> str:
    """`text` cut with an ellipsis so it fits `width` pixels."""
    if draw.textlength(text, font=fnt) <= width:
        return text
    while text and draw.textlength(text + "…", font=fnt) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def storyboard(spec_path: str | Path, out_png: str | Path, words: Sequence[Word] | None = None,
               work_dir: str | Path | None = None) -> Path:
    """Middle frame of every shot at preview resolution in a 7-column labelled grid, for review before rendering."""
    from dataclasses import replace

    film, _, _ = directed(spec_path)
    scale = min(1.0, STORYBOARD_MAX_W / film.format.width)
    w, h = max(64, round(film.format.width * scale / 2) * 2), max(64, round(film.format.height * scale / 2) * 2)
    film = replace(film, quality="preview", format=replace(film.format, width=w, height=h))
    out = Path(out_png).resolve()
    work = Path(work_dir).resolve() if work_dir else out.with_suffix("")
    timings, _, envelope = prepare(film, work, words)
    plans = plan_film(film, timings, envelope)
    stills = render_stills(film, plans, work / "stills")
    tw = w // 2
    th = h // 2
    size = max(10, tw // 14)  # 2 label lines that fit the thumbnail width, never the neighbour's
    label_h = size * 3 + 8
    cols = min(STORYBOARD_COLS, len(stills))
    rows = math.ceil(len(stills) / cols)
    sheet = Image.new("RGB", (cols * tw + (cols - 1) * 4, rows * (th + label_h)), (18, 18, 20))
    draw = ImageDraw.Draw(sheet)
    head_f, text_f = font("bold", size + 2), font("sans", size)
    for i, (sp, still) in enumerate(zip(plans, stills)):
        x, y = (i % cols) * (tw + 4), (i // cols) * (th + label_h)
        sheet.paste(Image.open(still).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x, y))
        head = f"{i:02d} {sp.shot.camera.type} · {_keyword(sp.shot.text)}"
        draw.text((x + 4, y + th + 3), _fit(draw, head, head_f, tw - 8), fill=(250, 214, 90), font=head_f)
        draw.text((x + 4, y + th + 6 + size + 2), _fit(draw, sp.shot.text, text_f, tw - 8), fill=(225, 225, 225),
                  font=text_f)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def main(argv: Sequence[str]) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="stickstudio.render", description="Render a film spec (schema/film.schema.json).")
    ap.add_argument("spec", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--stills", action="store_true", help="only the middle frame of each shot")
    ap.add_argument("--storyboard", type=Path, help="write a storyboard sheet PNG and stop")
    ap.add_argument("--shots", type=lambda s: [int(x) for x in s.split(",") if x], help="e.g. 0,3,4")
    ap.add_argument("--force", action="store_true", help="render despite lint errors")
    a = ap.parse_args(argv)
    if a.storyboard:
        print(storyboard(a.spec, a.storyboard, work_dir=a.out_dir / "storyboard"))
        return 0
    res = make(a.spec, a.out_dir, stills_only=a.stills, shots=a.shots, force=a.force)
    print(json.dumps({"video": str(res.video) if res.video else None, "report": str(res.report),
                      "qa_passed": res.qa_passed, "lint_ok": res.lint_ok, "stills": [str(s) for s in res.stills]}))
    return 0 if res.qa_passed in (None, True) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
