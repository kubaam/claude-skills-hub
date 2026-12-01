"""anim-hybrid: one CLI for 2D, 3D and hybrid animation made by Claude from code.

  python hybrid.py doctor                       check every renderer and tool
  python hybrid.py engines                      all engines with dimension and how to run them
  python hybrid.py pick "<brief>"               rank engines for a brief
  python hybrid.py new <spec.json> [--flat]     starter gp-hybrid spec (hero, prop, camera move)
  python hybrid.py validate <spec.json>
  python hybrid.py render <spec.json> --out <dir> [--stills 1,60,120]
  python hybrid.py qa <video.mp4>
  python hybrid.py ship <video.mp4> --channel main --title .. --description .. --spoken .. --hook .. [--go]
  python hybrid.py animator|studio <args...>    pass through to claude-animator / claude-animator-ultimate

render = Edge TTS narration with word timings -> Blender Grease Pencil 2D figures in a toon 3D world -> burned
captions -> two-pass -14 LUFS master -> final.mp4 + contact sheet + qa.json.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO_ROOT = HERE.parent.parent.parent
SKILLS = STUDIO_ROOT.parent
sys.path.insert(0, str(HERE))
from gp import spec as S  # noqa: E402

NOTERINO = Path(os.environ.get("NOTERINO_ROOT", r"C:\Users\jakub\Desktop\chackere\!_AI\nOTERINO"))
VENV_PY = NOTERINO / ".venv" / "Scripts" / "python.exe"
TARGET_LUFS = -14.0
CHANNELS = ("main", "infamous", "redline", "nightferry", "social_cz", "learning_cz")


class HybridError(RuntimeError):
    """A step failed; the message names the step and the reason."""


def run(cmd: list[str], step: str, timeout: int, cwd: Path | None = None) -> str:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                             timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired as exc:
        raise HybridError(f"{step}: timed out after {timeout}s") from exc
    if res.returncode != 0:
        tail = "\n".join((res.stderr or res.stdout).strip().splitlines()[-15:])
        raise HybridError(f"{step}: exit {res.returncode}\n{tail}")
    return res.stdout + res.stderr


def find_blender() -> Path | None:
    env = os.environ.get("BLENDER")
    if env and Path(env).is_file():
        return Path(env)
    if (p := shutil.which("blender")):
        return Path(p)
    found = sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"))
    return Path(found[-1]) if found else None


# ---------------------------------------------------------------- engine registry and routing
@dataclass(frozen=True)
class Engine:
    name: str
    dim: str  # 2d | 3d | hybrid
    how: str
    best: str
    keys: tuple[str, ...]


ENGINES: tuple[Engine, ...] = (
    Engine("gp-hybrid", "hybrid", "hybrid.py render <spec>",
           "Hero stick figure (glasses, hair, outfit) drawn as 2D Grease Pencil lines inside a toon 3D Blender world; "
           "props he picks up; Shorts and long; captions + -14 LUFS + factory handoff",
           ("hero", "stickman", "stick", "2d", "3d", "hybrid", "short", "story", "object", "carry", "noterino", "ship", "grease", "pencil", "blender")),
    Engine("ultimate-studio", "hybrid", "hybrid.py studio auto|make ...",
           "Narrated cartoon story / explainer / what-if, Short or 8+ min long with chapters, Pillow 2D cards in a dressed Blender world (92 sets)",
           ("long", "chapters", "explainer", "what-if", "whatif", "cartoon", "story", "sets", "narrated", "rickclips")),
    Engine("ultra-hybrid-shorts", "hybrid", "open engines/ultra-hybrid-shorts/SKILL.md",
           "Premium 2D-in-3D viral story Short in Three.js + Remotion with critic loop",
           ("premium", "viral", "remotion", "threejs", "three.js", "tiktok", "reels", "critic")),
    Engine("animator:stick2d", "2d", "hybrid.py animator new stick2d ...", "Canvas house-style explainer Shorts, whip cuts",
           ("canvas", "explainer", "2d", "short", "stickman")),
    Engine("animator:p5brush", "2d", "hybrid.py animator new p5brush ...", "Hand-painted watercolour/gouache cartoons, 31 emotions",
           ("watercolour", "watercolor", "painted", "brush", "gouache", "artsy")),
    Engine("animator:long2d", "2d", "hybrid.py animator new long2d ...", "3-15 min ink-on-paper long-form (nightferry, learning_cz)",
           ("long", "ink", "paper", "nightferry", "learning", "lesson", "podcast")),
    Engine("animator:explainer-board", "2d", "hybrid.py animator new explainer-board ...", "74 animated boards: charts, timelines, Venn",
           ("chart", "data", "timeline", "graph", "infographic", "learning")),
    Engine("animator:gta-hud", "2d", "hybrid.py animator new gta-hud ...", "GTA-style HUD/maps/wheels motion graphics (no leaks, no spoilers)",
           ("gta", "hud", "map", "game", "main")),
    Engine("animator:riks3d", "3d", "hybrid.py animator new riks3d ...", "Deadpan 3D characters with 140 GLB props",
           ("3d", "deadpan", "office", "props", "glb")),
    Engine("animator:zach3d", "3d", "hybrid.py animator new zach3d ...", "Procedural 3D cutaway 'what if' explainer Shorts",
           ("3d", "cutaway", "what-if", "whatif", "science", "body")),
    Engine("animator:inkbeat3d", "3d", "hybrid.py animator new inkbeat3d ...", "Toon-shaded R3F Shorts and calm 16:9 films",
           ("3d", "toon", "calm", "film", "r3f")),
    Engine("animator:whatif3d", "3d", "hybrid.py animator new whatif3d ...", "1-15 min toon-3D what-if with ball-head characters",
           ("3d", "what-if", "whatif", "long")),
    Engine("animator:onetake", "2d", "hybrid.py animator new onetake ...", "Continuous-camera motion film, zero cuts",
           ("motion", "graphics", "continuous", "camera", "product")),
    Engine("kits:blender", "3d", "hybrid.py animator search blender", "94 arjun988 Blender skills + EL4CTEO + cc-blender + education-video kits",
           ("blender", "rig", "model", "product", "realistic", "3d", "education")),
    Engine("kits:threejs", "3d", "hybrid.py animator search three", "3dviz-pro-max, open-3d-skills, threejs-skills",
           ("three.js", "threejs", "webgl", "3d", "visualization", "web")),
    Engine("kits:2d-sprites", "2d", "hybrid.py animator search sprite", "sprite-gen atlases, pixel-studio, pixelfx (244 effects)",
           ("sprite", "pixel", "game", "8bit", "retro")),
)


def pick(brief: str, top: int = 3) -> list[tuple[int, Engine]]:
    words = set(re.findall(r"[a-z0-9.\-]+", brief.lower()))
    scored = [(sum(2 if k in words else 1 if any(k in w or w in k for w in words if len(w) > 3) else 0 for k in e.keys), e)
              for e in ENGINES]
    scored.sort(key=lambda x: (-x[0], ENGINES.index(x[1])))
    return scored[:top]


# ---------------------------------------------------------------- hero palette
def hero_palette() -> dict[str, str]:
    """Hero colours from noterino's config/hero_character.yaml (the shared hero of every engine)."""
    yml = NOTERINO / "config" / "hero_character.yaml"
    if not (yml.is_file() and VENV_PY.is_file()):
        return dict(S.DEFAULT_PALETTE)
    code = ("import json,sys,yaml;d=yaml.safe_load(open(sys.argv[1],encoding='utf-8'));i=d['identity'];"
            "o=d['outfits'][d.get('default_outfit','hoodie')];h=lambda c:'#%02x%02x%02x'%tuple(c);"
            "print(json.dumps({'skin':h(i['skin']),'hair':h(i['hair']['color']),'glasses':h(i['glasses']['color']),"
            "'brows':h(i['brows']['color']),'outfit':h(o['color'])}))")
    return json.loads(run([str(VENV_PY), "-c", code, str(yml)], "hero palette", 60).strip().splitlines()[-1])


# ---------------------------------------------------------------- audio
def probe_seconds(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], "ffprobe", 60)
    return float(out.strip().splitlines()[0])


def narrate(film_raw: dict[str, object], out: Path) -> tuple[Path | None, list[dict[str, object]]]:
    narration = film_raw.get("narration")
    if isinstance(narration, dict):
        if not VENV_PY.is_file():
            raise HybridError(f"narration: edge_tts lives in the noterino venv, not found at {VENV_PY}")
        txt = out / "narration.txt"
        txt.write_text(str(narration["text"]), encoding="utf-8")
        mp3, words = out / "voice.mp3", out / "words.json"
        run([str(VENV_PY), str(HERE / "tts_edge.py"), str(txt), str(narration.get("voice", "en-US-GuyNeural")),
             str(mp3), str(words), "--rate", str(narration.get("rate", "+0%"))], "edge-tts", 300)
        return mp3, json.loads(words.read_text(encoding="utf-8"))
    audio = film_raw.get("audio")
    if isinstance(audio, str):
        p = Path(audio)
        if not p.is_file():
            raise HybridError(f"audio: file not found: {p}")
        return p, []
    return None, []


def ass_time(t: float) -> str:
    cs = max(0, round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def caption_chunks(words: list[dict[str, object]], max_words: int = 3) -> list[tuple[float, float, str]]:
    """Group word timings into short caption chunks; a chunk ends at punctuation or after max_words."""
    chunks: list[tuple[float, float, str]] = []
    cur: list[dict[str, object]] = []
    for i, w in enumerate(words):
        cur.append(w)
        if len(cur) >= max_words or str(w["w"])[-1:] in ".,!?;:" or i == len(words) - 1:
            chunks.append((float(cur[0]["t0"]), float(cur[-1]["t1"]), " ".join(str(c["w"]) for c in cur)))
            cur = []
    # hold each chunk until the next one starts so captions never blink off between words
    return [(t0, chunks[i + 1][0] if i + 1 < len(chunks) else t1 + 0.4, txt) for i, (t0, t1, txt) in enumerate(chunks)]


def write_ass(chunks: list[tuple[float, float, str]], size: tuple[int, int], path: Path) -> None:
    w, h = size
    fs = round(h * 0.042)
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n"
            # bottom-centre, lifted above the Shorts UI (bottom ~25 % is covered by title/buttons)
            f"Style: Cap,Arial Black,{fs},&H00FFFFFF,&H00FFFFFF,&H00101010,&H64000000,1,0,0,0,100,100,0,0,1,"
            f"{max(3, fs // 12)},2,2,{w // 10},{w // 10},{round(h * 0.28)},1\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    lines = [f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\fad(60,0)}}{t.upper()}" for a, b, t in chunks]
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def loudnorm_filter(audio: Path) -> str:
    """Two-pass loudnorm: measure, then apply linear normalisation to exactly -14 LUFS."""
    out = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(audio), "-af",
               f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], "loudnorm measure", 300)
    m = json.loads(out[out.rindex("{"):out.rindex("}") + 1])
    return (f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


# ---------------------------------------------------------------- commands
def cmd_doctor(_: argparse.Namespace) -> int:
    checks: list[tuple[str, bool, str]] = []
    b = find_blender()
    checks.append(("blender", b is not None, str(b) if b else "install Blender 4.3+ or set BLENDER"))
    for tool in ("ffmpeg", "ffprobe", "node", "npx"):
        p = shutil.which(tool)
        checks.append((tool, p is not None, p or "missing"))
    checks.append(("edge_tts (noterino venv)", VENV_PY.is_file(), str(VENV_PY)))
    checks.append(("noterino repo", (NOTERINO / "pyproject.toml").is_file(), str(NOTERINO)))
    # the canvas/three.js engines take Playwright's Chromium or fall back to installed Chrome/Edge
    browsers = glob.glob(str(Path.home() / "AppData" / "Local" / "ms-playwright" / "chromium*")) + [
        p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if Path(p).is_file()]
    checks.append(("chromium for three.js/canvas engines", bool(browsers), browsers[0] if browsers else "install Chrome"))
    for label, p in (
        ("video-master-studio", STUDIO_ROOT / "SKILL.md"),
        ("engine claude-animator", STUDIO_ROOT / "engines" / "claude-animator" / "SKILL.md"),
        ("engine ultra-hybrid-shorts", STUDIO_ROOT / "engines" / "ultra-hybrid-shorts" / "SKILL.md"),
        ("module video-studio", STUDIO_ROOT / "modules" / "video-studio" / "SKILL.md"),
    ):
        checks.append((label, p.is_file(), str(p)))
    lib = Path.home() / ".claude" / "animator-lib"
    checks.append(("animator-lib kits", lib.is_dir(), f"{len(list(lib.iterdir())) if lib.is_dir() else 0} kits"))
    for name, ok, info in checks:
        print(f"{'OK  ' if ok else 'FAIL'} {name:<48} {info}")
    return 0 if all(ok for _, ok, _ in checks[:3]) else 1


def cmd_engines(_: argparse.Namespace) -> int:
    for e in ENGINES:
        print(f"{e.name:<26} {e.dim:<7} {e.how:<38} {e.best}")
    print("\nFull list of the 18 claude-animator engines: python hybrid.py animator engines")
    return 0


def cmd_pick(a: argparse.Namespace) -> int:
    for score, e in pick(a.brief):
        print(f"{score:>3}  {e.name:<26} {e.dim:<7} {e.how}\n     {e.best}")
    return 0


def cmd_new(a: argparse.Namespace) -> int:
    demo = json.loads((HERE.parent / "examples" / "hero_box.json").read_text(encoding="utf-8"))
    if a.flat:
        demo.update(mode="flat", ortho_scale=7, lineart=False, ground=None,
                    camera=[{"t": 0, "loc": [0.5, -10, 2.2], "look": [0.5, 0, 2.2], "lens": 50}])
        demo["solids"] = [s for s in demo["solids"] if s["id"] == "box"]
    Path(a.spec).write_text(json.dumps(demo, indent=2), encoding="utf-8")
    print(f"wrote {a.spec}")
    return 0


def cmd_validate(a: argparse.Namespace) -> int:
    raw = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    film = S.parse_film(raw, audio_seconds=1.0 if raw.get("narration") or raw.get("audio") else None)
    print(f"OK mode={film.mode} {film.size[0]}x{film.size[1]} figures={len(film.figures)} solids={len(film.solids)}")
    return 0


def cmd_render(a: argparse.Namespace) -> int:
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    raw = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    audio, words = narrate(raw, out)
    raw.setdefault("palette", hero_palette())
    film = S.parse_film(raw, audio_seconds=probe_seconds(audio) if audio else None)
    raw["duration"] = film.duration
    resolved = out / "spec.resolved.json"
    resolved.write_text(json.dumps(raw, indent=2), encoding="utf-8")
    blender = find_blender()
    if blender is None:
        raise HybridError("render: Blender not found (set BLENDER)")
    frames = out / ("stills" if a.stills else "frames")
    if frames.is_dir():
        shutil.rmtree(frames)
    cmd = [str(blender), "-b", "--factory-startup", "--python", str(HERE / "gp" / "build.py"), "--", str(resolved), str(frames)]
    if a.stills:
        cmd += ["--stills", a.stills]
    print(f"blender: {film.frames} frames ...", flush=True)
    run(cmd, "blender render", 6 * 3600)
    if a.stills:
        print(f"stills in {frames}")
        return 0
    chunks = caption_chunks(words) if words else []
    vf = "null"
    if chunks:
        write_ass(chunks, film.size, out / "captions.ass")
        vf = "ass=captions.ass"  # relative path: ffmpeg's filter parser chokes on Windows drive colons
    final = out / "final.mp4"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(film.fps), "-i", str(frames / "%04d.png")]
    if audio:
        cmd += ["-i", str(audio), "-filter_complex", f"[0:v]{vf}[v];[1:a]{loudnorm_filter(audio)},apad[a]", "-map", "[v]", "-map", "[a]"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-vf", vf, "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(film.fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{film.duration:.3f}", "-movflags", "+faststart", str(final)]
    run(cmd, "ffmpeg mux", 1800, cwd=out)
    print(f"final: {final}")
    return cmd_qa(argparse.Namespace(video=str(final)))


def cmd_qa(a: argparse.Namespace) -> int:
    """Hard-fail only real defects (missing/odd file, no audio); style metrics warn (gates-not-too-harsh)."""
    video = Path(a.video).resolve()
    if not video.is_file():
        raise HybridError(f"qa: no such file {video}")
    info = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)], "ffprobe", 60))
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    dur = float(info["format"]["duration"])
    meas = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128", "-f", "null", "-"], "ebur128", 600)
    lufs_m = re.findall(r"I:\s+(-?[\d.]+) LUFS", meas)
    lufs = float(lufs_m[-1]) if lufs_m else None
    fails, warns = [], []
    if v is None or not has_audio:
        fails.append("missing video or audio stream")
    elif (int(v["width"]), int(v["height"])) != (1080, 1920):
        warns.append(f"size {v['width']}x{v['height']} (Shorts want 1080x1920)")
    if lufs is None or abs(lufs - TARGET_LUFS) > 1.5:
        warns.append(f"loudness {lufs} LUFS, target {TARGET_LUFS}")
    if dur > 180:
        warns.append(f"{dur:.1f}s is over the 3 min Shorts limit (fine for a long)")
    sheet = video.with_name(video.stem + "_sheet.png")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf",
         f"fps={6 / max(dur, 1):.4f},scale=270:-1,tile=6x1", "-frames:v", "1", str(sheet)], "contact sheet", 300)
    report = {"video": str(video), "seconds": round(dur, 2), "lufs": lufs, "fails": fails, "warns": warns, "sheet": str(sheet)}
    video.with_name("qa.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 1 if fails else 0


def cmd_ship(a: argparse.Namespace) -> int:
    video = Path(a.video).resolve()
    if not video.is_file():
        raise HybridError(f"ship: no such file {video}")
    payload = {"channel_key": a.channel, "media_path": str(video), "title": a.title, "description": a.description,
               "spoken_text": a.spoken, "hook": a.hook, "content_format": a.format,
               "credits": a.credit or ["Animated in code with Blender Grease Pencil; voice: Microsoft Edge neural TTS"],
               "stickman": True}
    if not a.go:
        print("dry run (add --go to queue it in the factory):\n" + json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    print(run(["uv", "run", "--no-sync", "noterino", "actions", "run", "production.ingest_external",
               "--payload", json.dumps(payload, ensure_ascii=False)], "ingest_external", 1800, cwd=NOTERINO))
    return 0


def passthrough(script: Path, args: list[str]) -> int:
    return subprocess.run([sys.executable, str(script), *args], check=False).returncode


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("animator", "studio"):
        ca_scripts = STUDIO_ROOT / "engines" / "claude-animator" / "scripts"
        target = ca_scripts / ("animator.py" if sys.argv[1] == "animator" else "studio.py")
        return passthrough(target, sys.argv[2:])
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    sub.add_parser("engines").set_defaults(fn=cmd_engines)
    sp = sub.add_parser("pick"); sp.add_argument("brief"); sp.set_defaults(fn=cmd_pick)
    sp = sub.add_parser("new"); sp.add_argument("spec"); sp.add_argument("--flat", action="store_true"); sp.set_defaults(fn=cmd_new)
    sp = sub.add_parser("validate"); sp.add_argument("spec"); sp.set_defaults(fn=cmd_validate)
    sp = sub.add_parser("render"); sp.add_argument("spec"); sp.add_argument("--out", required=True)
    sp.add_argument("--stills", help="comma list of frames to render as PNG only"); sp.set_defaults(fn=cmd_render)
    sp = sub.add_parser("qa"); sp.add_argument("video"); sp.set_defaults(fn=cmd_qa)
    sp = sub.add_parser("ship"); sp.add_argument("video"); sp.add_argument("--channel", required=True, choices=CHANNELS)
    sp.add_argument("--title", required=True); sp.add_argument("--description", required=True)
    sp.add_argument("--spoken", required=True); sp.add_argument("--hook", required=True)
    sp.add_argument("--format", default="short", choices=("short", "long")); sp.add_argument("--credit", action="append")
    sp.add_argument("--go", action="store_true", help="really queue it (otherwise prints the payload)")
    sp.set_defaults(fn=cmd_ship)
    a = p.parse_args()
    try:
        return int(a.fn(a))
    except (HybridError, S.SpecError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
