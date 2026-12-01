"""Film render orchestration: spec -> lint -> voice -> plan (+ set dressing) -> Blender per shot -> post -> H.264 ->
music + SFX + foley mix -> mux -> QA (incl. the closed-world check) + pacing.

    python -X utf8 -m stickstudio.render SPEC.json OUT_DIR [--stills] [--storyboard sheet.png] [--force]

Per-shot Blender renders are cached in OUT_DIR/shots/NN (keyed by a fingerprint of the shot plan) and resume after a
crash: frames already written under the same fingerprint are kept. Long-form films encode one video segment and one
unmastered audio premix per chapter (each cached by its inputs), concatenate them, and master the audio in one pass.
Post runs per film frame: transition from the previous shot's handle frames, fx overlays, POV vignette, chapter
title cards, burned captions; frames are piped raw into ffmpeg (libx264 CRF 17, yuv420p, faststart).
"""

from __future__ import annotations

import colorsys
import functools
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Collection, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import bubble
from . import fx as fxmod
from . import retention
from .blender import BlenderError, run_blender
from .captions import Caption, CaptionStyle, Word, burn, group_words, resolve_font
from .draw import Canvas, font
from .lint import (ESC_SHOT_WORDS, LONG_WPS_ERROR, QUOTED_RE, SHOT_MAX_S, LintReport, format_report, lint_format,
                   lint_script, lint_shots, reveal_index)
from .plan import (EST_WORDS_PER_S, REAL_WORDS_PER_S, TRANSITION_S, ShotPlan, ShotTiming, look_of, plan_film,
                   quote_windows, resolve_time, shot_move, shot_timings, write_shot)
from .spec import Film, parse, read

BLENDER_TIMEOUT_S = 3600.0
# stills: one Blender at a time by default; two concurrent EEVEE processes on one GPU crash in
# eevee::Instance::render_read_result (reproduced 2026-11-25 on the RTX 3080 Ti; the same plan alone renders fine)
BLENDER_WORKERS = max(1, int(os.environ.get("STICKSTUDIO_STILL_WORKERS", "1")))
# full shots: EEVEE is GPU-bound and parallel Blenders thrash the GPU (measured: 2 processes = 2x slower in total)
RENDER_WORKERS = max(1, int(os.environ.get("STICKSTUDIO_RENDER_WORKERS", "1")))
FFMPEG_TIMEOUT_S = 900.0
RENDER_ATTEMPTS = 4  # a crash costs one Blender restart; frames already written are kept
LINT_LIGHT = {"overcast": "day", "studio": "day", "underwater": "day"}  # lint knows day/golden/night only
FX_DUR_S = {"impact": 0.28, "flash": 0.18, "confetti": 2.5, "speed_lines": 0.6}
SPOKEN_WPS_MIN = 3.55  # fixed-rate voices: narration words / spoken span below this re-synthesizes faster
SPOKEN_WPS_TARGET = 3.75
VOICE_RATE_MAX = 15  # %: above this edge-tts sounds rushed (review 2026-11-25); fit the script length instead
VOICE_RATE_STEPS = 2
VOICE_WPS_BAND = (2.4, 3.9)  # film words/s of a real edge-tts read at -5..+15 % (measured 2.5-3.4 here)
SENTENCE_PAUSE_S = {"short": 0.2, "long": 0.4}
# longest pause kept inside a sentence; a Short's sentence ends pause exactly SENTENCE_PAUSE_S (viral Shorts survey
# 2026-11-26: references read 3.3 words/s with no audible gap; our edge-tts read was 17 % silence, 2.7 words/s)
MAX_GAP_S: dict[str, float | None] = {"short": 0.12, "long": None}
STORYBOARD_COLS = 7
STORYBOARD_MAX_W = 540
MUSIC_XFADE_S = 2.0  # chapter mood changes crossfade
MUSIC_TAIL_FADE_S = 4 / 30  # the bed plays to the last frame (loop seam stays hidden)
GAP_AFTER_QUOTE_S = 0.5  # silence after a mocking line ...
GAP_BEFORE_HIT_S = 0.45  # ... and before the payoff hit (viral-playbook: 0.3-0.8 s)
CARD_S = 1.6  # chapter title card on screen
VOID_MAX = 0.004  # closed world: share of camera rays that may look into a hole below the horizon
INDOOR_SKY_MAX = 0.01  # an indoor set (a room) may show at most 1 % sky rays (ceiling + walls close it)
SKY_ONLY = (0.10, 0.30)  # a frame with < 10 % ground rays and > 30 % sky rays shows no land at all
CHANGE_SFX: dict[tuple[object, str], tuple[str, float]] = {  # (item type, change channel) -> (sfx, gain dB)
    ("airliner", "rip"): ("crash", -3.0), ("airliner", "crack_len"): ("metal_stress_creak", -4.0),
    ("counter", "value"): ("click", -8.0), ("gauge", "value"): ("air_hiss", -10.0)}
CHANGE_SFX_CLEAR_S = 0.3  # an authored cue this close to the change already covers it
NO_PAN = frozenset({"whoosh", "swish", "sting", "wind", "water", "crowd_murmur", "fire_crackle", "bird_chirps"})
SURFACE_OF_GROUND = {"grass": "grass", "field": "grass", "dirt": "grass", "sand": "grass", "snow": "grass",
                     "asphalt": "stone", "stone": "stone", "floor": "wood", "seabed": "grass"}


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
def predicted_duration(film: Film, timings: Sequence[ShotTiming]) -> float:
    """Film length as the real voice will read it: measured when voiced, else scaled from the script estimate."""
    total = sum(t.duration for t in timings)
    if all(t.voice_src is not None for t in timings):
        return total
    return total * EST_WORDS_PER_S.get(film.format.kind, EST_WORDS_PER_S["short"]) / REAL_WORDS_PER_S


from .plan import longest_hold, split_frame  # noqa: E402, F401


def lint_film(film: Film, timings: Sequence[ShotTiming]) -> tuple[LintReport, LintReport]:
    """(script + format report, shot report) for the planned timing; the format findings ride on the script report."""
    total = sum(t.duration for t in timings)
    voiced = all(t.voice_src is not None for t in timings)
    kind = film.format.kind
    if kind == "long":  # written at the voice rate: judge the read against the long-form budget
        band = LONG_WPS_ERROR if voiced else (2.7, 3.3)
    else:  # real voice timing: judge the measured read against what edge-tts actually speaks
        band = VOICE_WPS_BAND if voiced else None
    texts = [s.text for s in film.shots]
    if film.language == "en":
        script = lint_script(film.narration, total, film.style, wps_band=band)
        reveal = reveal_index(texts)
    else:  # the English wording rules ran on the English master; a translation keeps the format and shot gates
        script = LintReport()
        marked = [s.index for s in film.shots if s.beat == "reveal"]
        reveal = marked[-1] if marked else None
    starts = [t.start for t in timings]
    chapters = [starts[i] for i, _ in film.chapters]
    rehooks = [starts[s.index] for s in film.shots if s.beat == "rehook"]
    used_sets = len({s.set for s in film.shots})
    from .lint import count_words

    pred = predicted_duration(film, timings)
    fmt = lint_format(kind, pred, chapters, rehooks, used_sets,
                      reveal_at=starts[reveal] if reveal is not None else None,
                      voiced_wps=count_words(film.narration) / total if voiced and kind == "long" else None)
    script.findings.extend(fmt.findings)
    rows: list[dict[str, object]] = []
    for s, t in zip(film.shots, timings):
        light = s.light or str(film.sets[s.set].world.get("preset", "day"))
        hold = longest_hold(s, t)  # cuts on words make several holds of one line: judge the longest
        rows.append({"duration": hold, "camera": s.camera.type, "light": LINT_LIGHT.get(light, light),
                     "move": shot_move(film, s), "text": s.text, "reveal": s.index == reveal})
    return script, lint_shots(rows, SHOT_MAX_S.get(kind, SHOT_MAX_S["short"]), 6.0 if kind == "long" else 4.0)


def _findings(rep: LintReport) -> list[dict[str, object]]:
    return [{"level": f.level, "rule": f.rule_id, "message": f.message, "index": f.sentence_index}
            for f in rep.findings]


def character_voices(film: Film) -> dict[str, str]:
    """quote text -> edge-tts voice of the character who says it (STICKSTUDIO_CHARACTER_VOICES=0 turns it off).

    The speaker of a quote is the shot's actor with speaks=True, else its first actor. Each cast member keeps one
    voice for the film: a kid voice for kid proportions, a female voice for a dress/ponytail/bob/long hair look,
    else a male voice, dealt in cast order and never the narrator's."""
    if os.environ.get("STICKSTUDIO_CHARACTER_VOICES", "1") == "0":
        return {}
    from .voice import character_pools

    pools = character_pools(film.language)

    used: dict[str, int] = {}
    voice_of: dict[str, str] = {}
    for cid, member in film.cast.items():
        look = member.look
        group = ("kid" if look.proportions == "kid" else
                 "female" if look.outfit == "dress" or look.hair in ("ponytail", "bob") or "hair_long" in look.accessories
                 or "skirt" in look.accessories else "male")
        pool = [v for v in pools[group] if v != film.voice.voice]
        voice_of[cid] = pool[used.get(group, 0) % len(pool)]
        used[group] = used.get(group, 0) + 1
    out: dict[str, str] = {}
    for shot in film.shots:
        quotes = [m.group(0).strip("\"“”") for m in QUOTED_RE.finditer(shot.text)]
        if not quotes or not shot.actors:
            continue
        speaker = next((a.id for a in shot.actors if a.speaks), shot.actors[0].id)
        for q in quotes:
            out[q] = voice_of[speaker]
    return out


def narrate(film: Film, audio_dir: Path) -> tuple[list[Word], Path] | None:
    """TTS the whole narration once (natural prosody); None when the voice is disabled.

    rate 'auto' (default): voice.fit_rate picks the slowest natural rate (-5..+15 %) whose read, with sentence
    pauses, fits the 3.0 words/s budget; a script too long even at +15 % is read at +15 % and the overflow (words to
    cut) is written to voice_fit.json. A fixed rate ('+8%') is raised in steps only when the read is too slow."""
    if not film.voice.enabled:
        return None
    from .lint import count_words
    from .voice import (VoiceFitError, add_sentence_pauses, cap_pauses, fit_rate, set_quote_voices, split_sentences,
                        synthesize)

    casting = character_voices(film)
    set_quote_voices(casting)
    audio_dir.mkdir(parents=True, exist_ok=True)
    (audio_dir / "character_voices.json").write_text(json.dumps(casting, indent=1, ensure_ascii=False), "utf-8")
    n_words = count_words(film.narration)
    if film.voice.rate == "auto":
        pause = film.voice.sentence_pause
        pause = SENTENCE_PAUSE_S.get(film.format.kind, 0.25) if pause is None else pause
        target = max(1.0, n_words / REAL_WORDS_PER_S - 0.25)  # film = spoken span + lead/tail padding
        max_gap = MAX_GAP_S.get(film.format.kind)
        info: dict[str, object] = {"target_s": round(target, 2), "sentence_pause": pause, "max_gap": max_gap}
        try:
            fit = fit_rate(film.narration, target, film.voice.voice, sentence_pause=pause or None, max_gap=max_gap,
                           out_path=audio_dir / "narration.wav")
            rate, res = fit.rate, fit.result
            info |= {"rate": rate, "span_s": round(fit.span, 2), "tried": fit.tried, "fits": True}
        except VoiceFitError as exc:
            rate = exc.rate
            res = synthesize(film.narration, audio_dir / "narration_raw.wav", film.voice.voice, rate)
            if max_gap is not None:
                res = cap_pauses(res, split_sentences(film.narration), max_gap, pause or max_gap,
                                 audio_dir / "narration_capped.wav")
            if pause:
                res = add_sentence_pauses(res, split_sentences(film.narration), pause, audio_dir / "narration.wav")
            else:
                shutil.copyfile(res.wav_path, audio_dir / "narration.wav")
            info |= {"rate": rate, "span_s": round(exc.span, 2), "fits": False, "words_to_cut": exc.words_to_cut}
        if Path(res.wav_path).resolve() != (audio_dir / "narration.wav").resolve():
            shutil.copyfile(res.wav_path, audio_dir / "narration.wav")
        (audio_dir / "voice_fit.json").write_text(json.dumps(info, indent=1), "utf-8")
        (audio_dir / "voice_rate.txt").write_text(rate, "utf-8")
        return [Word(w.text, w.start, w.end) for w in res.words], audio_dir / "narration.wav"
    rate = film.voice.rate
    res = synthesize(film.narration, audio_dir / "narration.wav", film.voice.voice, rate)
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
BLENDER_SCRIPTS = Path(__file__).resolve().parents[1] / "blender"


@functools.cache
def builder_hash() -> str:
    """Hash of the Blender-side scene code: a change to build.py or its prop kit must re-render cached shots
    (demo v3: a forced shot re-render kept its stale encoded segment because the plan fingerprint was unchanged)."""
    h = hashlib.sha256()
    for f in sorted(BLENDER_SCRIPTS.glob("*.py")):
        h.update(f.name.encode("utf-8") + f.read_bytes())
    return h.hexdigest()


def _fingerprint(sp: ShotPlan, film: Film) -> str:
    pd = sp.plan_dict(film, {a.id: Path(a.id) for a in sp.actors})
    looks = [repr(look_of(film, a)) for a in sp.actors]
    blob = json.dumps(pd, sort_keys=True) + repr([a.cards for a in sp.actors]) + repr(looks) + builder_hash()
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def render_shot(sp: ShotPlan, film: Film, shot_dir: Path, force: bool = False,
                timeout: float = BLENDER_TIMEOUT_S) -> tuple[list[Path], bool]:
    """Blender frames for one shot (still_0001.png ...), reusing a cached render when the plan is unchanged and
    resuming a crashed one (frames written under the same pending fingerprint are kept).

    Frames are rendered through build.py's --stills path: its animation path (render(animation=True)) segfaults in
    Blender 5.3 (deg_check_base_in_depsgraph) after frame 1 on some shots with character cards."""
    fp = _fingerprint(sp, film)
    fp_file, pending = shot_dir / "fingerprint.txt", shot_dir / "fingerprint.pending"
    frames = sorted(shot_dir.glob("still_*.png"))
    if not force and fp_file.is_file() and fp_file.read_text("utf-8") == fp and len(frames) == sp.timing.rendered:
        if not all((shot_dir / n).is_file() for n in ("world_check.json", "world_mask.json")):  # older cache
            _world_check_only(shot_dir / "plan.json", shot_dir, sp.timing.rendered, timeout)
        return frames, True
    resume = not force and pending.is_file() and pending.read_text("utf-8") == fp
    if not resume:
        for f in frames:
            f.unlink()
        for name in ("world_check.json", "world_mask.json", "fingerprint.txt"):
            (shot_dir / name).unlink(missing_ok=True)
        if (shot_dir / "cards").is_dir():
            shutil.rmtree(shot_dir / "cards")
        shot_dir.mkdir(parents=True, exist_ok=True)
        plan_path = write_shot(sp, film, shot_dir)
        pending.write_text(fp, "utf-8")
    else:
        plan_path = shot_dir / "plan.json"
        for f in frames:  # a frame cut off mid-write by the crash or a kill is rendered again
            try:
                with Image.open(f) as im:
                    im.verify()
            except (OSError, SyntaxError):
                f.unlink()
    todo =[k for k in range(1, sp.timing.rendered + 1) if not (shot_dir / f"still_{k:04d}.png").is_file()]
    for attempt in range(RENDER_ATTEMPTS):  # EEVEE crashes now and then (render_read_result): resume from the gap
        if not todo:
            break
        try:
            run_blender(plan_path, shot_dir, stills=todo, timeout=timeout,
                        log=shot_dir / ("blender.log" if attempt == 0 else f"blender_retry{attempt}.log"))
        except BlenderError:
            if attempt == RENDER_ATTEMPTS - 1:
                raise
        todo = [k for k in todo if not (shot_dir / f"still_{k:04d}.png").is_file()]
    frames = [shot_dir / f"still_{k:04d}.png" for k in range(1, sp.timing.rendered + 1)]
    frames = [f for f in frames if f.is_file()]
    if len(frames) != sp.timing.rendered:
        raise RuntimeError(f"shot {sp.timing.index}: Blender wrote {len(frames)} frames, expected "
                           f"{sp.timing.rendered} in {shot_dir}")
    if not (shot_dir / "world_check.json").is_file():  # the last attempt crashed after its frames, in the ray check
        _world_check_only(plan_path, shot_dir, sp.timing.rendered, timeout)
    fp_file.write_text(fp, "utf-8")
    pending.unlink(missing_ok=True)
    return frames, False


def _world_check_only(plan_path: Path, shot_dir: Path, n: int, timeout: float) -> None:
    ks = list(range(1, n + 1))
    run_blender(plan_path, shot_dir, stills=sorted({*ks[::15], ks[-1]}), timeout=timeout,
                log=shot_dir / "blender_check.log", check_only=True)


def render_stills(film: Film, plans: Sequence[ShotPlan], out_dir: Path, workers: int = BLENDER_WORKERS,
                  timeout: float = BLENDER_TIMEOUT_S) -> list[Path]:
    """The middle frame of each planned shot as a PNG (one Blender run per shot, one-frame plan)."""

    def one(sp: ShotPlan) -> Path:
        d = out_dir / f"{sp.timing.index:02d}"
        if d.is_dir():
            shutil.rmtree(d)
        plan_path = write_shot(sp, film, d, frames=[sp.timing.frames // 2])
        try:
            still = run_blender(plan_path, d, stills=[1], timeout=timeout, log=d / "blender.log")[0]
        except BlenderError:  # EEVEE's rare render_read_result crash: one retry, a second failure is real
            still = run_blender(plan_path, d, stills=[1], timeout=timeout, log=d / "blender_retry.log")[0]
        return still.replace(out_dir / f"shot_{sp.timing.index:02d}.png")

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:  # each job is a Blender subprocess
        return list(pool.map(one, plans))


def indoor_shots(film: Film) -> set[int]:
    """Indices of shots whose set is a room: their frames must never show sky."""
    return {sh.index for sh in film.shots if any(it.get("type") == "room" for it in film.sets[sh.set].items)}


def world_gates(checks: dict[int, dict[str, list[float]]], indoor: Collection[int] = ()) -> list[dict[str, object]]:
    """closed_world (no hole below the horizon in any checked frame), ground_visible (no shot that shows only
    sky) and indoor_closed (no sky inside a room), from build.py's per-frame ray-cast check [void, ground, sky, cam_z]."""
    worst_void, worst_shot = 0.0, None
    sky_shots: list[str] = []
    open_rooms: list[str] = []
    rows = 0
    for i, frames in sorted(checks.items()):
        vals = list(frames.values())
        rows += len(vals)
        if not vals:
            continue
        v = max(r[0] for r in vals)
        if v > worst_void:
            worst_void, worst_shot = v, i
        only_sky = sum(1 for r in vals if r[1] < SKY_ONLY[0] and r[2] > SKY_ONLY[1]) / len(vals)
        if only_sky > 0.5:
            sky_shots.append(f"{i} ({only_sky:.0%} frames)")
        roof = max(r[2] for r in vals)
        if i in indoor and roof > INDOOR_SKY_MAX:
            open_rooms.append(f"{i} ({roof:.0%} sky rays)")
    return [
        {"name": "closed_world", "passed": worst_void <= VOID_MAX and rows > 0,
         "detail": (f"max {worst_void:.2%} of camera rays see a hole below the horizon (<= {VOID_MAX:.1%})"
                    + (f", worst shot {worst_shot}" if worst_shot is not None else "") + f"; {rows} frames checked")},
        {"name": "ground_visible", "passed": not sky_shots,
         "detail": "every shot shows land" if not sky_shots else f"sky-only framing in shot {', '.join(sky_shots)}"},
        {"name": "indoor_closed", "passed": not open_rooms,
         "detail": "no sky inside a room" if not open_rooms else f"sky above the walls in shot {', '.join(open_rooms)}"},
    ]


OCCLUDED_MAX = 0.34  # share of a shot's checked frames whose subject may sit behind a solid (glides pass props)
FLAT_MAX = 0.8  # share of non-sky cells of one colour: above it the frame is a blank wall (calibrated: demo max 0.69)
MASK_COLS = 12  # = VOID_GRID[0] in scripts/blender/build.py (rays per row of the world-check mask)
SKY_LOOKALIKE_RGB = 30.0  # a near surface whose colour is this close (RGB distance) to the frame's sky reads as sky
SKY_LOOKALIKE_MAX = 0.15  # share of near downward cells that may look like sky in any checked frame
SKY_LOOKALIKE_MIN_CELLS = 4
SKY_GAMUT = ((180.0, 225.0), (0.15, 0.6), 0.75)  # hue deg, saturation, min value: pale clear-sky blue/cyan


def sky_like(rgb: Sequence[float], sky: Sequence[Sequence[float]] = ()) -> bool:
    """True when a colour reads as sky: within SKY_LOOKALIKE_RGB of a sky sample of the same frame, or inside the
    pale clear-sky gamut (demo v3's tank water #a6e8fc read as sky under a grey overcast sky #8ea3b8)."""
    h, sat, val = colorsys.rgb_to_hsv(*(c / 255.0 for c in rgb[:3]))
    # grey concrete near an overcast horizon is not sky; nor is a dark night ground under a dark night sky
    blue_cast = 170.0 <= h * 360.0 <= 250.0 and sat >= 0.08 and val >= 0.5
    if blue_cast and any(math.dist(rgb, k) < SKY_LOOKALIKE_RGB for k in sky):
        return True
    (h0, h1), (s0, s1), v0 = SKY_GAMUT
    return h0 <= h * 360.0 <= h1 and s0 <= sat <= s1 and val >= v0


def _cell_rgb(img: Image.Image, i: int, j: int, rows: int) -> tuple[float, float, float]:
    """Mean colour of a 5x5 patch at the centre of mask cell (column i, row j)."""
    w, h = img.size
    x, y = int((i + 0.5) / MASK_COLS * w), int((j + 0.5) / rows * h)
    patch = [img.getpixel((min(w - 1, max(0, x + dx)), min(h - 1, max(0, y + dy))))
             for dx in (-2, 0, 2) for dy in (-2, 0, 2)]
    return tuple(sum(float(px[c]) for px in patch) / len(patch) for c in range(3))  # type: ignore[return-value]


def sky_lookalike(frames: dict[int, dict[str, tuple[Path, str]]]) -> dict[str, object]:
    """Gate: a near surface below the horizon (water, floor) must not share the sky's colour.

    frames: shot -> frame -> (rendered still, world-check mask). Demo v3 failed this by eye: pale tank water
    under the plane read as open sky although every camera ray hit geometry."""
    worst, worst_at = 0.0, ""
    for shot, per in sorted(frames.items()):
        for fr, (still, mask) in sorted(per.items()):
            if not still.is_file() or not mask or len(mask) % MASK_COLS:
                continue
            rows = len(mask) // MASK_COLS
            with Image.open(still) as im:
                img = im.convert("RGB")
            cells = [(k % MASK_COLS, k // MASK_COLS, c) for k, c in enumerate(mask) if c in "ns"]
            sky = [_cell_rgb(img, i, j, rows) for i, j, c in cells if c == "s"]
            near = [_cell_rgb(img, i, j, rows) for i, j, c in cells if c == "n"]
            if len(near) < SKY_LOOKALIKE_MIN_CELLS:
                continue
            alike = sum(1 for n in near if sky_like(n, sky)) / len(near)
            if alike > worst:
                worst, worst_at = alike, f"shot {shot} frame {fr}"
    return {"name": "sky_lookalike", "passed": worst <= SKY_LOOKALIKE_MAX,
            "detail": f"max {worst:.0%} of near surfaces below the horizon share the sky colour (<= "
                      f"{SKY_LOOKALIKE_MAX:.0%})" + (f", worst {worst_at}" if worst_at else "")}


def flat_share(still: Path, mask: str) -> float:
    """Share of the non-sky mask cells within 12 RGB of the frame's most common non-sky colour."""
    if not still.is_file() or not mask or len(mask) % MASK_COLS:
        return 0.0
    rows = len(mask) // MASK_COLS
    with Image.open(still) as im:
        img = im.convert("RGB")
    cells = [_cell_rgb(img, k % MASK_COLS, k // MASK_COLS, rows) for k, c in enumerate(mask) if c != "s"]
    if not cells:
        return 0.0
    return max(sum(1 for d in cells if math.dist(c, d) < 12.0) for c in cells) / len(cells)


def view_gates(checks: dict[int, dict[str, list[float]]],
               frames: dict[int, dict[str, tuple[Path, str]]]) -> list[dict[str, object]]:
    """subject_visible (no prop or wall between the lens and the shot's target) and frame_detail (no blank frame:
    demo storyboard v1 of the composer showed a pure white fuselage and a barrel in front of a counter insert)."""
    hidden: list[str] = []
    for i, per in sorted(checks.items()):
        rows = [r for r in per.values() if len(r) > 4]
        share = sum(r[4] for r in rows) / len(rows) if rows else 0.0
        if share > OCCLUDED_MAX:
            hidden.append(f"{i} ({share:.0%} frames)")
    worst, worst_at = 0.0, ""
    for i, per in sorted(frames.items()):
        for fr, (still, mask) in sorted(per.items()):
            f = flat_share(still, mask)
            if f > worst:
                worst, worst_at = f, f"shot {i} frame {fr}"
    return [
        {"name": "subject_visible", "passed": not hidden,
         "detail": "every shot sees its subject" if not hidden else f"a solid hides the subject in shot {', '.join(hidden)}"},
        {"name": "frame_detail", "passed": worst <= FLAT_MAX,
         "detail": f"max {worst:.0%} of a frame is one flat colour (<= {FLAT_MAX:.0%})"
                   + (f", worst {worst_at}" if worst_at else "")},
    ]


HEAD_CUT_TYPES = frozenset({"insert", "pov", "ots", "birdseye"})  # framings where the subject's head may leave
ACTOR_GAP_M = 0.45  # two bodies closer than this overlap
CAM_HEAD_MIN_M = 0.5  # a lens closer than this to a head in view (animated-shorts-kit check list)
LOGIC_MAX_SHARE = 0.1  # share of a shot's frames a logic fault may last before it fails


def logic_gates(plans: Sequence[ShotPlan], width: int, height: int) -> list[dict[str, object]]:
    """Plan-time checks no render is needed for (from the animated-shorts-kit check list):
    bodies_clear (no actor inside a solid prop or another actor), head_in_frame (the subject's head is never cut
    by the frame edge) and camera_clear_of_heads (no lens within 0.5 m of a visible head)."""
    from .plan import CONTINUE_GLIDE_S, EYE, project, set_obstacles

    through: list[str] = []
    cut: list[str] = []
    close: list[str] = []
    for sp in plans:
        i = sp.timing.index
        boxes = [(lo, hi) for lo, hi in set_obstacles(sp.items) if hi[2] > 0.5]  # low props are stepped over
        acting = [a for a in sp.actors if not a.extra]
        n = len(sp.camera.rows)
        hits = cuts = near = 0
        glide = min(n // 2, round(CONTINUE_GLIDE_S * sp.timing.fps))
        for k in range(n):
            row = sp.camera.rows[k]
            spots = [(a, a.track[k]) for a in acting if a.track[k][3]]
            bad = False
            for a, (x, y, _z, _v) in spots:
                if any(lo[0] < x < hi[0] and lo[1] < y < hi[1] and lo[2] < 0.3 for lo, hi in boxes):
                    bad = True
            for j, (a, pa) in enumerate(spots):
                for _b, pb in spots[j + 1:]:
                    if math.hypot(pa[0] - pb[0], pa[1] - pb[1]) < ACTOR_GAP_M:
                        bad = True
            hits += bad
            for a, (x, y, z, _v) in spots:
                head = (x, y, z + a.height * 0.97)
                eye = (x, y, z + a.height * EYE)
                u, v, depth = project(row, head, width, height)
                if depth > 0 and 0 <= u <= width and 0 <= v <= height and math.dist(row[0:3], eye) < CAM_HEAD_MIN_M:
                    near += 1
                # the first second may be a camera.continue glide in from the previous framing
                if a.id == sp.camera.subject and sp.shot.camera.type not in HEAD_CUT_TYPES and k >= glide:
                    eu, ev, ed = project(row, eye, width, height)
                    if ed <= 0 or not (0 <= eu <= width and 0 <= ev <= height):
                        cuts += 1
        if n and hits / n > LOGIC_MAX_SHARE:
            through.append(f"{i} ({hits / n:.0%} frames)")
        if n and cuts / n > LOGIC_MAX_SHARE:
            cut.append(f"{i} ({cuts / n:.0%} frames)")
        if n and near / n > LOGIC_MAX_SHARE:
            close.append(f"{i} ({near / n:.0%} frames)")
    return [
        {"name": "bodies_clear", "passed": not through,
         "detail": "no actor inside a prop or another actor" if not through
         else f"an actor stands in or walks through a solid in shot {', '.join(through)}"},
        {"name": "head_in_frame", "passed": not cut,
         "detail": "the subject's eyes stay in frame" if not cut else f"subject's head leaves the frame in shot {', '.join(cut)}"},
        {"name": "camera_clear_of_heads", "passed": not close,
         "detail": f"no lens within {CAM_HEAD_MIN_M} m of a head" if not close else f"lens too close to a head in shot {', '.join(close)}"},
    ]


def open_sky(film: Film, frames: dict[int, dict[str, tuple[Path, str]]]) -> dict[int, dict[str, tuple[Path, str]]]:
    """The shots that have a sky to be mistaken for: under water there is none (a pale hull there is just a hull)."""
    wet = {s.index for s in film.shots if str(film.sets[s.set].world.get("preset", "day")) == "underwater"
           or "lit" in film.sets[s.set].world}  # a designed place: its sky colour was checked against its objects
    return {i: f for i, f in frames.items() if i not in wet}


def _sky_frames(dirs: dict[int, Path]) -> dict[int, dict[str, tuple[Path, str]]]:
    out: dict[int, dict[str, tuple[Path, str]]] = {}
    for i, d in dirs.items():
        f = d / "world_mask.json"
        masks: dict[str, str] = json.loads(f.read_text("utf-8")) if f.is_file() else {}
        per: dict[str, tuple[Path, str]] = {}
        for fr, m in masks.items():
            still = d / f"still_{int(fr):04d}.png"
            if not still.is_file():  # render_stills moves its one frame next to the shot folder
                still = d.parent / f"shot_{i:02d}.png"
            per[fr] = (still, m)
        out[i] = per
    return out


def _world_checks(dirs: dict[int, Path]) -> dict[int, dict[str, list[float]]]:
    out: dict[int, dict[str, list[float]]] = {}
    for i, d in dirs.items():
        f = d / "world_check.json"
        out[i] = json.loads(f.read_text("utf-8")) if f.is_file() else {}
    return out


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


def chapter_card(img: Image.Image, number: int, title: str, age: float, style: CaptionStyle) -> Image.Image:
    """Burn 'CHAPTER n' + the title as a pill near the top for CARD_S seconds (fade in 0.2 s, out 0.3 s)."""
    a = min(1.0, age / 0.2, max(0.0, (CARD_S - age) / 0.3))
    if a <= 0:
        return img
    w, h = img.size
    path, _ = resolve_font(style)
    big = ImageFont.truetype(str(path), max(12, round(w * 0.075)))
    small = ImageFont.truetype(str(path), max(10, round(w * 0.038)))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    head = f"CHAPTER {number}"
    tw = max(d.textlength(title.upper(), font=big), d.textlength(head, font=small))
    pad = round(w * 0.04)
    y0 = round(h * 0.12)
    bh = round(w * 0.075 + w * 0.038 + pad * 1.8)
    d.rounded_rectangle((w / 2 - tw / 2 - pad, y0, w / 2 + tw / 2 + pad, y0 + bh), radius=round(pad * 0.8),
                        fill=(24, 20, 30, round(215 * a)))
    d.text((w / 2, y0 + pad * 0.6), head, font=small, anchor="mt", fill=(242, 194, 48, round(255 * a)))
    d.text((w / 2, y0 + pad * 0.9 + w * 0.038), title.upper(), font=big, anchor="mt", fill=(255, 255, 255, round(255 * a)),
           stroke_width=max(1, round(w * 0.004)), stroke_fill=(10, 8, 12, round(255 * a)))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def speech_bubbles(img: Image.Image, sp: ShotPlan, t: float, style: CaptionStyle, k: int) -> Image.Image:
    """Each quoted line of the shot in a comic bubble while it is spoken, tail toward the shot's subject."""
    quotes = [m.group(0) for m in QUOTED_RE.finditer(sp.shot.text)]
    if not quotes:
        return img
    w, h = img.size
    for text, (q0, q1) in zip(quotes, quote_windows(sp.shot, sp.timing.words)):
        age, alpha = bubble.alpha_at(t, q0, q1)
        if alpha > 0:
            img = bubble.draw(img, text, resolve_font(style)[0], sp.subject_px(k, w, h), age, alpha)
    return img


def _post_frame(film: Film, plans: Sequence[ShotPlan], frames: Sequence[Sequence[Path]], i: int, k: int,
                captions: Sequence[Caption], style: CaptionStyle,
                chapter_no: dict[int, int] | None = None) -> Image.Image:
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
        img = speech_bubbles(img, sp, k / film.format.fps, style, k)
    ch = sp.shot.chapter
    if ch is not None and ch.card and k / film.format.fps < CARD_S:
        img = chapter_card(img, (chapter_no or {}).get(sp.timing.index, 1), ch.title, k / film.format.fps, style)
    if film.captions.enabled:
        img = burn(img, captions, sp.timing.start + k / film.format.fps, style)
    return img


def encode(film: Film, plans: Sequence[ShotPlan], frames: Sequence[Sequence[Path]], out_mp4: Path,
           timeout: float = FFMPEG_TIMEOUT_S, shots: range | None = None) -> Path:
    """H.264 of the shots in `shots` (default all) with every post effect."""
    w, h, fps = film.format.width, film.format.height, film.format.fps
    captions = film_captions(film, [p.timing for p in plans]) if film.captions.enabled else []
    # Fredoka has no e-caron / c-caron / r-caron / u-ring: Czech and other non-English captions use Nunito
    style = CaptionStyle(fps=float(fps)) if film.language == "en" else CaptionStyle(fps=float(fps), font="nunito")
    chapter_no = {i: n for n, (i, _) in enumerate(film.chapters, 1)}
    log = out_mp4.with_suffix(".ffmpeg.log")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)]
    rng = shots if shots is not None else range(len(plans))
    t0 = time.monotonic()
    with log.open("wb") as err:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err)
        assert proc.stdin is not None
        try:
            for i in rng:
                sp = plans[i]
                for k in range(sp.timing.frames):
                    if time.monotonic() - t0 > timeout:
                        raise EncodeError(f"encoding {out_mp4.name} exceeded {timeout:.0f}s at shot {i} frame {k}")
                    img = _post_frame(film, plans, frames, i, k, captions, style, chapter_no)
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


def segments(film: Film) -> list[range]:
    """Shot ranges encoded (and premixed) separately: one per chapter for long-form, the whole film otherwise."""
    n = len(film.shots)
    starts = [i for i, _ in film.chapters] if film.format.kind == "long" else []
    starts = sorted({0, *starts})
    return [range(a, b) for a, b in zip(starts, [*starts[1:], n])]


def encode_segments(film: Film, plans: Sequence[ShotPlan], frames: Sequence[Sequence[Path]], seg_dir: Path,
                    out_mp4: Path, fingerprints: Sequence[str]) -> tuple[Path, list[dict[str, object]]]:
    """Encode each segment once (cached by its shots' fingerprints, captions and chapter cards) and concatenate them
    losslessly; a crash or a change re-encodes only the affected segments."""
    seg_dir.mkdir(parents=True, exist_ok=True)
    caps = film_captions(film, [p.timing for p in plans]) if film.captions.enabled else []
    rows: list[dict[str, object]] = []
    files: list[Path] = []
    for n, rng in enumerate(segments(film)):
        a = plans[rng.start].timing.start
        b = plans[rng.stop - 1].timing.start + plans[rng.stop - 1].timing.duration
        key = hashlib.sha256(json.dumps({
            "fp": [fingerprints[i] for i in range(max(0, rng.start - 1), rng.stop)],
            "caps": [(c.text, round(c.start, 3), round(c.end, 3)) for c in caps if c.end > a and c.start < b],
            "fmt": [film.format.width, film.format.height, film.format.fps],
            "ch": [repr(plans[i].shot.chapter) for i in rng], "tr": [plans[i].shot.transition for i in rng]},
            sort_keys=True, default=str).encode()).hexdigest()
        mp4, keyf = seg_dir / f"seg_{n:02d}.mp4", seg_dir / f"seg_{n:02d}.key"
        cached = mp4.is_file() and keyf.is_file() and keyf.read_text("utf-8") == key
        if not cached:
            keyf.unlink(missing_ok=True)
            encode(film, plans, frames, mp4, shots=rng)
            keyf.write_text(key, "utf-8")
        rows.append({"segment": n, "shots": [rng.start, rng.stop - 1], "cached": cached})
        files.append(mp4)
    if len(files) == 1:
        shutil.copyfile(files[0], out_mp4)
        return out_mp4, rows
    lst = seg_dir / "concat.txt"
    lst.write_text("".join(f"file '{f.resolve().as_posix()}'\n" for f in files), "utf-8")
    proc = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "concat", "-safe",
                           "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out_mp4)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=FFMPEG_TIMEOUT_S)
    if proc.returncode != 0:
        raise EncodeError(f"concat of {len(files)} segments failed: {proc.stderr[-1500:]}")
    return out_mp4, rows


# ---------------------------------------------------------------- audio
def set_surface(film: Film, set_id: str) -> str:
    """Footstep surface of a set: authored `surface`, else from its ground kind / room / water."""
    st = film.sets[set_id]
    if st.surface:
        return st.surface
    for it in st.items:
        if it.get("type") == "room":
            return "wood"
        if it.get("type") == "ground":
            return SURFACE_OF_GROUND.get(str(it.get("kind", "grass")), "grass")
    return "water" if any(it.get("type") == "water" for it in st.items) else "grass"


def _pan(x01: float) -> float:
    return max(-0.6, min(0.6, (x01 - 0.5) * 1.2))


def spec_cues(film: Film, plans: Sequence[ShotPlan]) -> list[tuple[float, str, float, int, float]]:
    """(film t, sfx name, gain dB, seed, pan) for every spec/director SFX. A cue on the word of a pose key lands on
    the take's contact frame (the overshoot), not on its start; pan follows the subject's screen x."""
    from .actions import take_timing
    from .spec import word_key

    w, h, fps = film.format.width, film.format.height, film.format.fps
    out = []
    for sp in plans:
        s, tm = sp.shot, sp.timing
        for j, c in enumerate(s.sfx):
            t = resolve_time(c.at, tm, s.text)
            if isinstance(c.at, str):
                for a in s.actors:
                    k = next((k for k in a.keys if k.pose is not None and isinstance(k.at, str)
                              and word_key(k.at.removeprefix("word:")) == word_key(c.at.removeprefix("word:"))), None)
                    if k is not None:
                        tt = take_timing(k.take, fps)
                        t += tt["settle"] - tt["action"]
                        break
            kf = min(tm.rendered - 1, max(0, round(t * fps)))
            pan = 0.0 if c.name in NO_PAN else _pan(sp.subject_px(kf, w, h)[0] / w)
            out.append((tm.start + t, c.name, c.gain_db, 31 * s.index + j, pan))
        authored = [resolve_time(c.at, tm, s.text) for c in s.sfx]
        types = {it.get("id"): it.get("type") for it in film.sets[s.set].items}
        for j, ch in enumerate(s.changes):  # a story prop changing state is an action: it gets its own hit
            t = resolve_time(ch.at, tm, s.text)
            cue = next((CHANGE_SFX[(types.get(ch.id), k)] for k, _ in ch.to if (types.get(ch.id), k) in CHANGE_SFX),
                       None)
            if cue is None or any(abs(t - u) < CHANGE_SFX_CLEAR_S for u in authored):
                continue
            out.append((tm.start + t, cue[0], cue[1], 31 * s.index + 17 + j, 0.0))
    return out


def foley(film: Film, plans: Sequence[ShotPlan]) -> list[object]:
    """Auto foley (footsteps, swishes, falls, landings) of the cast per shot, on the set's surface."""
    from .foley import foley_cues, tracks_from_plan

    out: list[object] = []
    w, h, fps = film.format.width, film.format.height, film.format.fps
    for sp in plans:
        tracks = [t for t, a in zip(tracks_from_plan(sp, w, h), sp.actors) if not a.extra]
        end = sp.timing.start + sp.timing.duration
        out += [c for c in foley_cues(tracks, fps, set_surface(film, sp.shot.set), start=sp.timing.start)
                if c.t < end]
    return out


def music_plan(film: Film, timings: Sequence[ShotTiming]) -> dict[str, object]:
    """Music decisions: chapter beds, stop at the reveal, stingers on escalation peaks, gaps around punchlines."""
    texts = [s.text for s in film.shots]
    reveal = reveal_index(texts)
    stop = film.music.stop_at_shot
    stop_at = timings[stop].start if stop is not None and timings[stop].start > 0 else None
    chapters = film.chapters if film.chapters else []
    bounds = sorted({0, *[i for i, _ in chapters]})
    beds = []
    mood, seed = film.music.mood, film.music.seed
    by_start = {i: c for i, c in chapters}
    for a, b in zip(bounds, [*bounds[1:], len(film.shots)]):
        ch = by_start.get(a)
        if ch is not None:
            mood = ch.mood or mood
            seed = ch.seed if ch.seed is not None else seed
        beds.append({"start": timings[a].start, "end": timings[b - 1].start + timings[b - 1].duration,
                     "mood": mood, "seed": seed})
    stingers = []
    for a, b in zip(bounds, [*bounds[1:], len(film.shots)]):  # one hit per chapter: its last escalation shot
        last = reveal if reveal is not None and a <= reveal < b else b
        cand = [i for i in range(max(a, 1), last) if ESC_SHOT_WORDS.search(texts[i])]
        if cand:
            tm = timings[cand[-1]]
            stingers.append(round(tm.start + (tm.words[0].start if tm.words else 0.1), 3))
    gaps = []
    for s, tm in zip(film.shots, timings):
        if QUOTED_RE.search(s.text) and tm.words:
            from .plan import quote_windows

            for _, q_end in quote_windows(s, tm.words)[-1:]:
                gaps.append((round(tm.start + q_end, 3), round(tm.start + q_end + GAP_AFTER_QUOTE_S, 3)))
    last_s, last_tm = film.shots[-1], timings[-1]
    hit = next((c for c in reversed(last_s.sfx) if c.name in ("impact", "ding", "low_hit")), None)
    if hit is not None and len(film.shots) > 1:
        t = last_tm.start + resolve_time(hit.at, last_tm, last_s.text)
        gaps.append((round(max(0.0, t - GAP_BEFORE_HIT_S), 3), round(t, 3)))
    return {"beds": beds, "stop_at": stop_at, "stingers": stingers, "gaps": gaps}


def music_bed(film: Film, timings: Sequence[ShotTiming], mp: dict[str, object]) -> object:
    """Stereo bed: per-chapter moods with 2 s equal-power crossfades, stop at the reveal, stingers, gaps."""
    import numpy as np

    from .music import render as render_music
    from .sfx import SR, n_samples

    total = sum(t.duration for t in timings)
    n = n_samples(total)
    out = np.zeros((n, 2))
    beds = mp["beds"]  # type: ignore[assignment]
    stop_at = mp["stop_at"]
    for i, bed in enumerate(beds):  # type: ignore[arg-type]
        a, b = float(bed["start"]), float(bed["end"])
        last = i == len(beds) - 1  # type: ignore[arg-type]
        length = (b - a) + (0.0 if last else MUSIC_XFADE_S)
        length = min(length, total - a)
        rel = [t - a for t in mp["stingers"] if a <= t < a + length]  # type: ignore[union-attr]
        gaps = [(max(0.0, g0 - a), g1 - a) for g0, g1 in mp["gaps"] if g1 > a and g0 < a + length]  # type: ignore[misc]
        stop = float(stop_at) - a if stop_at is not None and a <= float(stop_at) < a + length else None  # type: ignore[arg-type]
        if stop_at is not None and float(stop_at) < a:  # type: ignore[arg-type]
            stop = 0.0  # after the reveal: the drone continues through later chapters
        y = render_music(str(bed["mood"]), length, seed=int(bed["seed"]), stop_at=stop if stop is None or stop > 0 else None,
                         stereo=True, fade_out=MUSIC_TAIL_FADE_S if last else 0.0, stingers=rel, gaps=gaps).astype(np.float64)
        from . import lyria

        if lyria.enabled() and stop != 0.0:
            try:  # the owner's Lyria track for this mood, shaped by the synthesized bed's level and silences
                y = lyria.shape_like(lyria.bed(str(bed["mood"]), len(y), offset_s=a), y)
            except lyria.LyriaError as exc:
                print(f"[music] Lyria unavailable ({exc}); using the synthesized bed", flush=True)
        if stop == 0.0:
            from .music import drone

            lvl = float(np.sqrt(np.mean(y ** 2))) or 1.0
            y = np.stack([drone(str(bed["mood"]), length, int(bed["seed"])),
                          drone(str(bed["mood"]), length, int(bed["seed"]) + 1)], axis=1)[: len(y)] * lvl * 10 ** (-10 / 20)
        k0 = round(a * SR)
        m = min(len(y), n - k0)
        y = y[:m]
        if i > 0:  # fade in over the crossfade (equal power)
            xf = min(m, round(MUSIC_XFADE_S * SR))
            y[:xf] *= np.sin(np.linspace(0, math.pi / 2, xf))[:, None]
        if not last:
            xf = min(m, round(MUSIC_XFADE_S * SR))
            y[m - xf:] *= np.cos(np.linspace(0, math.pi / 2, xf))[:, None]
        out[k0:k0 + m] += y
    return out


def mix_audio(film: Film, timings: Sequence[ShotTiming], audio_dir: Path, voice_wav: Path | None,
              plans: Sequence[ShotPlan] | None = None) -> tuple[Path | None, dict[str, object]]:
    """Voice (re-timed) + music bed + spec SFX + foley, loudness-normalised; (None, info) when nothing to mix.

    Long-form: one unmastered premix per chapter (cached by its inputs), concatenated, mastered once."""
    import numpy as np

    from .mix import Cue, decode_audio, master_to, mix, premix, write_wav
    from .sfx import SR, n_samples

    total = sum(t.duration for t in timings)
    info: dict[str, object] = {}
    if plans is not None:
        sc = spec_cues(film, plans)
        cues = [Cue(name, t, g, seed=seed, pan=pan) for t, name, g, seed, pan in sc]
        fol = foley(film, plans)
        cues += fol  # type: ignore[arg-type]
        info["foley_cues"] = len(fol)
    else:
        cues = [Cue(c.name, tm.start + resolve_time(c.at, tm, s.text), c.gain_db, seed=31 * s.index + j)
                for s, tm in zip(film.shots, timings) for j, c in enumerate(s.sfx)]
    cues = [c for c in cues if 0 <= c.t < total]
    info["sfx_cues"] = len(cues) - int(info.get("foley_cues", 0))  # type: ignore[call-overload]
    music = None
    if film.music.enabled:
        mp = music_plan(film, timings)
        info["music"] = mp
        music = music_bed(film, timings, mp)
    out = audio_dir / "mix.wav"
    if voice_wav is None:
        if music is None:
            return None, info
        bed = write_wav(audio_dir / "music.wav", music)
        res = mix(bed, None, cues, out, total)
        info |= {"lufs": res.lufs, "true_peak": res.true_peak}
        return res.path, info
    segs = segments(film)
    if len(segs) == 1:
        res = mix(voice_wav, music, cues, out, total)
        info |= {"lufs": round(res.lufs, 2), "true_peak": round(res.true_peak, 2),
                 "voice_over_music_db": None if res.voice_music_db is None else round(res.voice_music_db, 2)}
        return res.path, info
    voice = decode_audio(voice_wav)
    n_total = n_samples(total)
    parts: list[object] = []
    rows = []
    for k, rng in enumerate(segs):
        a = timings[rng.start].start
        b = total if rng.stop == len(timings) else timings[rng.stop].start
        ka, kb = round(a * SR), min(n_total, round(b * SR))
        v = np.zeros(kb - ka)
        vs = voice[ka:kb]
        v[:len(vs)] = vs
        m = None if music is None else music[ka:kb]  # type: ignore[index]
        seg_cues = [Cue(c.sound, c.t - a, c.gain_db, c.seed, c.dur, c.pan) for c in cues if a <= c.t < b]
        key = hashlib.sha256(np.ascontiguousarray(v).tobytes() + (b"" if m is None else np.ascontiguousarray(m).tobytes())
                             + repr([(c.sound if isinstance(c.sound, str) else "arr", round(c.t, 4), c.gain_db, c.seed,
                                      round(c.pan, 3)) for c in seg_cues]).encode()).hexdigest()
        f, keyf = audio_dir / f"premix_{k:02d}.npy", audio_dir / f"premix_{k:02d}.key"
        cached = f.is_file() and keyf.is_file() and keyf.read_text("utf-8") == key
        if cached:
            bus = np.load(f)
        else:
            bus, _ = premix(v, m, seg_cues, kb - ka, what=f"segment {k}")
            np.save(f, bus.astype(np.float32))
            keyf.write_text(key, "utf-8")
        parts.append(bus)
        rows.append({"segment": k, "start": round(a, 2), "cached": cached})
    whole = np.concatenate(parts, axis=0)  # type: ignore[arg-type]
    res = master_to(whole, out)
    info |= {"segments": rows, "lufs": round(res.lufs, 2), "true_peak": round(res.true_peak, 2)}
    return res.path, info


def dub_kit(film: Film, timings: Sequence[ShotTiming], dub_dir: Path, plans: Sequence[ShotPlan]) -> dict[str, object]:
    """What a dubbing pipeline needs to add audio tracks in other languages to this exact video: every spoken line
    with its start and end (ms), and the music + SFX bed without the voice, as long as the film."""
    dub_dir.mkdir(parents=True, exist_ok=True)
    segs = [{"segment_id": t.index, "start_ms": round(t.start * 1000), "end_ms": round((t.start + t.duration) * 1000),
             "source_text": s.text.strip(), "speaker_gender": "neutral"}
            for s, t in zip(film.shots, timings) if s.text.strip()]
    seg_path = dub_dir / "segments.json"
    seg_path.write_text(json.dumps({"source_language": film.language,
                                    "target_duration_ms": round(sum(t.duration for t in timings) * 1000),
                                    "segments": segs}, indent=1, ensure_ascii=False), "utf-8")
    bed, _ = mix_audio(film, timings, dub_dir, None, plans)
    return {"segments": str(seg_path), "bed": str(bed) if bed else None, "lines": len(segs)}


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


def real_timing(film: Film, timings: Sequence[ShotTiming], cues: Sequence[tuple[float, str, float, int, float]]
                ) -> retention.SpecTiming:
    """The pacing gate's timeline from the real voice timing (the spec estimate drifts on long films)."""
    reveal = reveal_index([s.text for s in film.shots])
    speech = tuple((tm.start + tm.words[0].start, tm.start + tm.words[-1].end) for tm in timings if tm.words)
    rv = None
    if reveal is not None:
        tm = timings[reveal]
        rv = tm.start + (tm.words[min(1, len(tm.words) - 1)].start if tm.words else 0.3)
    total = sum(t.duration for t in timings)
    return retention.SpecTiming(total, speech, tuple(sorted((t, n) for t, n, *_ in cues)), (), rv)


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
    score = retention.score_script(film.narration, total, film.format.kind)
    report: dict[str, object] = {
        "title": film.title, "spec": str(Path(spec_path).resolve()),
        "format": {"kind": film.format.kind, "width": film.format.width, "height": film.format.height,
                   "fps": film.format.fps},
        "duration": round(total, 3),
        "chapters": [{"shot": i, "title": c.title, "start": round(timings[i].start, 2)} for i, c in film.chapters],
        "lint": {"ok": lint_ok, "script": _findings(script_rep), "shots": _findings(shot_rep)},
        "retention": {"script": {"verdict": score.verdict, "passed": score.passed, "total": score.total,
                                 "hook": score.hook.total, "parts": score.parts, "words_per_s": score.words_per_s,
                                 "fixes": score.fixes},
                      "director_changes": changes},
    }
    fit_file = out / "audio" / "voice_fit.json"
    rate_file = out / "audio" / "voice_rate.txt"
    if words is None and film.voice.enabled and rate_file.is_file():
        report["voice_rate"] = rate_file.read_text("utf-8")
        if fit_file.is_file():
            report["voice_fit"] = json.loads(fit_file.read_text("utf-8"))
    report_path = out / "report.json"
    text_ok = score.passed or film.language != "en"  # a translation was scored as its English master
    if (not lint_ok or not text_ok) and not force:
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
    result = Result(report_path, lint_ok=lint_ok and text_ok)
    if stills_only:
        t0 = time.monotonic()
        result.stills = render_stills(film, [plans[i] for i in picked], out / "stills", workers or BLENDER_WORKERS)
        sdirs = {i: out / "stills" / f"{i:02d}" for i in picked}
        wc, sf = _world_checks(sdirs), _sky_frames(sdirs)
        report["world_check"] = world_gates(wc, indoor_shots(film)) + [sky_lookalike(open_sky(film, sf))] + view_gates(wc, sf) + logic_gates([plans[i] for i in picked], film.format.width, film.format.height)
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
        sdirs = {p.timing.index: out / "shots" / f"{p.timing.index:02d}" for p in plans}
        wc, sf = _world_checks(sdirs), _sky_frames(sdirs)
        wgates = world_gates(wc, indoor_shots(film)) + [sky_lookalike(open_sky(film, sf))] + view_gates(wc, sf) + logic_gates(plans, film.format.width, film.format.height)
        slug = re.sub(r"[^a-z0-9]+", "-", film.title.lower()).strip("-") or "film"
        t0 = time.monotonic()
        fps_ = [(out / "shots" / f"{p.timing.index:02d}" / "fingerprint.txt").read_text("utf-8") for p in plans]
        silent, seg_rows = encode_segments(film, plans, frames, out / "segments", out / f"{slug}.video.mp4", fps_)
        report["segments"] = seg_rows
        clock.lap("encode", t0)
        t0 = time.monotonic()
        mixed, audio_info = mix_audio(film, timings, out / "audio", voice_wav, plans)
        report["audio_mix"] = audio_info
        final = out / f"{slug}.mp4"
        if mixed is not None:
            from .mix import mux

            mux(silent, mixed, final)
            silent.unlink()
        else:
            silent.replace(final)
        clock.lap("audio", t0)
        result.video = final
        report["dub"] = dub_kit(film, timings, out / "dub", plans)
        t0 = time.monotonic()
        from .qa import QAError, contact_sheet, run_gates

        try:
            qa = run_gates(final, {"width": film.format.width, "height": film.format.height,
                                   "fps": float(film.format.fps), "duration": round(total, 3)})
            gates = [{"name": g.name, "passed": g.passed, "detail": g.detail} for g in qa.gates] + wgates
            pace = retention.pacing(final, real_timing(film, timings, spec_cues(film, plans)), film.format.kind)
            if film.format.kind == "long":
                gates += [
                    {"name": "long_min_duration", "passed": total >= 480.0, "detail": f"{total:.1f} s (>= 480 s)"},
                    {"name": "chapters", "passed": len(film.chapters) >= 1, "detail": f"{len(film.chapters)} chapters"},
                    {"name": "no_dead_over_2s", "passed": pace.longest_dead_s <= 2.0,
                     "detail": f"longest dead span {pace.longest_dead_s:.1f} s"}]
            qa_ok = all(bool(g["passed"]) for g in gates)
            report["qa"] = {"passed": qa_ok, "gates": gates}
            report["pacing"] = {"passed": pace.passed, "dead_pct": pace.dead_pct, "overload_pct": pace.overload_pct,
                                "longest_dead_s": pace.longest_dead_s, "events_per_10s": pace.events_per_10s,
                                "gates": [{"name": g.name, "passed": g.passed, "detail": g.detail} for g in pace.gates]}
            result.qa_passed = qa_ok and pace.passed
            result.contact = contact_sheet(final, out / "contact.png")
        except QAError as exc:
            report["qa_error"] = str(exc)
            result.qa_passed = False
        clock.lap("qa", t0)
        report["video"] = str(final)
        report["audio"] = str(mixed) if mixed else None
    report["stills"] = [str(s) for s in result.stills]
    report["timings_s"] = clock.timings
    report_path.write_text(json.dumps(report, indent=2, default=str), "utf-8")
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
               work_dir: str | Path | None = None, shots: Sequence[int] | None = None,
               estimate: bool = False) -> Path:
    """Middle frame of every shot (or of `shots`) at preview resolution in a 7-column labelled grid, for review
    before rendering. estimate=True times shots at the script estimate instead of a TTS read (long-form chapters)."""
    from dataclasses import replace

    film, _, _ = directed(spec_path)
    scale = min(1.0, STORYBOARD_MAX_W / film.format.width)
    w, h = max(64, round(film.format.width * scale / 2) * 2), max(64, round(film.format.height * scale / 2) * 2)
    film = replace(film, quality="preview", format=replace(film.format, width=w, height=h))
    out = Path(out_png).resolve()
    work = Path(work_dir).resolve() if work_dir else out.with_suffix("")
    if estimate and words is None:
        timings, envelope = shot_timings(film, None), None
    else:
        timings, _, envelope = prepare(film, work, words)
    plans = plan_film(film, timings, envelope)
    if shots is not None:
        keep = set(shots)
        plans = [p for p in plans if p.timing.index in keep]
    stills = render_stills(film, plans, work / "stills")
    sdirs = {p.timing.index: work / "stills" / f"{p.timing.index:02d}" for p in plans}
    wc, sf = _world_checks(sdirs), _sky_frames(sdirs)
    gates = world_gates(wc, indoor_shots(film)) + [sky_lookalike(open_sky(film, sf))] + view_gates(wc, sf) + logic_gates(plans, film.format.width, film.format.height)
    (work / "world_check.json").write_text(json.dumps(gates, indent=1), "utf-8")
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
        head = f"{sp.timing.index:02d} {sp.shot.camera.type} · {_keyword(sp.shot.text)}"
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
