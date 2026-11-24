"""claude-animator glue: reel folder <-> noter2 bot.

    animator.py new <slug>                       copy the stick-figure template to a new reel
    animator.py voice <reel> <channel_key>       bot TTS -> audio/vo.wav + word timings
    animator.py stills <reel> 1.5,4.2,9.0        QA stills at those seconds
    animator.py render <reel>                    sound mix + picture + mux -> <reel>/<name>.mp4
    animator.py ship <reel> <channel_key> --title T --description D [--format long] [--media F]
    animator.py bot <action_id> '<json payload>' any bot action

Environment: NOTER2_HOME (bot repo), NOTER2_DB (test database; isolates all bot state),
ANIMATOR_WORK (reel root), ANIMATOR_KIT (folder with node_modules/playwright and .venv).
Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
BOT = Path(os.environ.get("NOTER2_HOME", HOME / "Desktop" / "chackere" / "!_AI" / "nenoter"))
LIB = HOME / ".claude" / "animator-lib"
WORK = Path(os.environ.get("ANIMATOR_WORK", HOME / ".claude" / "animator-work"))
ENGINE = (
    LIB / "claude-animation-skills" / "claude-animation-skills-main" / "skills" / "stick-figure"
    / "engine"
)  # fmt: skip
KIT = Path(
    os.environ.get(
        "ANIMATOR_KIT",
        HOME / ".claude" / "skills" / "video-studio" / "modules" / "claude-animation-skills" / "kit",
    )
)
FPS = 30


def run(cmd: list[str], *, cwd: Path, timeout_s: float, env: dict[str, str] | None = None) -> str:
    """Run a tool, return stdout; a failure carries the command and the end of stderr."""
    done = subprocess.run(
        cmd, cwd=cwd, env=env, timeout=timeout_s, capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=False,
    )  # fmt: skip
    if done.returncode != 0:
        tail = (done.stderr or done.stdout)[-1500:]
        raise SystemExit(f"FAILED ({done.returncode}): {' '.join(cmd[:4])} ...\n{tail}")
    return done.stdout


def bot(action_id: str, payload: dict[str, object], *, timeout_s: float = 1800.0) -> dict[str, object]:
    """Invoke one ActionRegistry verb of the bot through its CLI."""
    cmd = ["uv", "run", "noter2", "actions", "run", action_id, "--payload", json.dumps(payload)]
    if os.environ.get("NOTER2_DB"):
        cmd += ["--db", os.environ["NOTER2_DB"]]
    out = run(cmd, cwd=BOT, timeout_s=timeout_s)
    result: dict[str, object] = json.loads(out[out.index("{") :])
    return result


def reel_dir(arg: str) -> Path:
    path = Path(arg) if Path(arg).is_dir() else WORK / arg
    if not (path / "script.json").is_file():
        raise SystemExit(f"not a reel folder (no script.json): {path}")
    return path.resolve()


def script_lines(reel: Path) -> list[str]:
    lines = json.loads((reel / "script.json").read_text("utf-8"))
    if not isinstance(lines, list) or not all(isinstance(x, str) and x.strip() for x in lines):
        raise SystemExit("script.json must be a JSON list of non-empty sentences")
    return lines


def node_env() -> dict[str, str]:
    if not (KIT / "node_modules" / "playwright").is_dir():
        raise SystemExit(f"Playwright missing in {KIT}/node_modules: run `npm i playwright` there")
    return {**os.environ, "NODE_PATH": str(KIT / "node_modules")}


def cmd_new(args: argparse.Namespace) -> None:
    reel = WORK / args.slug
    if reel.exists():
        raise SystemExit(f"reel already exists: {reel}")
    shutil.copytree(ENGINE / "template", reel)
    shutil.rmtree(reel / "audio")
    (reel / "audio").mkdir()
    print(reel)


def cmd_voice(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    lines = script_lines(reel)
    text = " ".join(lines)
    voice = bot(
        "tts.synthesize",
        {
            "request_id": f"anim-{reel.name}-{hashlib.sha1(text.encode()).hexdigest()[:8]}",
            "channel_key": args.channel_key,
            "text": text,
            "language": "cs" if args.channel_key.endswith("_cz") else "en",
        },
    )
    timings = voice.get("word_timings")
    if not isinstance(timings, list) or not timings:
        # Engines without alignment (Gemini, Edge): the bot's caption aligner spreads the
        # words over the detected speech, the same way its own Shorts get captions.
        captions = bot(
            "audio.compile_captions",
            {
                "text": str(voice.get("normalized_text") or text),
                "audio_path": str(voice["audio_path"]),
                "stem": f"anim-{reel.name}",
                "channel_key": args.channel_key,
            },
        )
        cues = captions.get("cues")
        timings = [
            {"word": w["word"], "start_s": w["start_ms"] / 1000, "end_s": w["end_ms"] / 1000}
            for cue in (cues if isinstance(cues, list) else [])
            for w in cue["words"]
        ]
        if not timings:
            raise SystemExit(f"no word timings from TTS ({voice.get('engine_used')}) or captions")
        voice["timing_source"] = "audio.compile_captions (interpolated)"
    audio = reel / "audio"
    run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(voice["audio_path"]), "-ac", "1", "-ar", "44100",
         str(audio / "vo.wav")],
        cwd=reel, timeout_s=120.0,
    )  # fmt: skip
    # Each timed word belongs to the script sentence its running index falls in.
    ends: list[int] = []
    for line in lines:
        ends.append((ends[-1] if ends else 0) + len(line.split()))
    words = [
        {
            "w": str(w["word"]),
            "s": round(float(w["start_s"]), 3),
            "e": round(float(w["end_s"]), 3),
            "line": next((n for n, end in enumerate(ends) if i < end), len(lines) - 1),
        }
        for i, w in enumerate(timings)
    ]
    for name in ("words_new.json", "words_ref.json"):
        (audio / name).write_text(json.dumps(words), encoding="utf-8")
    (audio / "warp.json").unlink(missing_ok=True)  # this take is the timing reference
    (reel / "web" / "words.js").write_text("const WORDS=" + json.dumps(words) + ";", "utf-8")
    (reel / "web" / "warp.js").write_text("window.WARP=null;", "utf-8")
    voice.pop("word_timings")
    (audio / "voice.json").write_text(json.dumps(voice, indent=1), encoding="utf-8")
    print(f"voice {voice.get('engine_used')} {words[-1]['e']:.2f}s, {len(words)} words")
    for n, line in enumerate(lines):
        mine = [w for w in words if w["line"] == n]
        if mine:
            start, end = float(mine[0]["s"]), float(mine[-1]["e"])
            print(f"{start:6.2f}-{end:6.2f}s  f{round(start * FPS):4d}  {line}")


def cmd_stills(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    run(
        ["node", str(ENGINE / "tools" / "render.js"), "stills", args.times],
        cwd=reel, timeout_s=600.0, env=node_env(),
    )  # fmt: skip
    print(reel / "stills")


def cmd_render(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    if not (reel / "audio" / "vo.wav").is_file():
        raise SystemExit("no audio/vo.wav: run `voice` first")
    kit_python = KIT / ".venv" / "Scripts" / "python.exe"
    python = str(kit_python) if kit_python.is_file() else sys.executable
    run([python, "audio.py"], cwd=reel, timeout_s=900.0)
    run(
        ["node", str(ENGINE / "tools" / "render.js"), "video", "silent.mp4"],
        cwd=reel, timeout_s=7200.0, env=node_env(),
    )  # fmt: skip
    final = reel / f"{reel.name}.mp4"
    run(
        ["ffmpeg", "-y", "-v", "error", "-i", "silent.mp4", "-i", "audio/mix.wav",
         "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-af", "alimiter=limit=0.8:attack=2:release=60,loudnorm=I=-14:TP=-1.5:LRA=9",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
         "-movflags", "+faststart", str(final)],
        cwd=reel, timeout_s=900.0,
    )  # fmt: skip
    print(final)


def cmd_ship(args: argparse.Namespace) -> None:
    reel = reel_dir(args.reel)
    media = Path(args.media) if args.media else reel / f"{reel.name}.mp4"
    lines = script_lines(reel)
    payload: dict[str, object] = {
        "channel_key": args.channel_key,
        "media_path": str(media.resolve()),
        "title": args.title,
        "description": args.description,
        "spoken_text": " ".join(lines),
        "hook": lines[0],
        "content_format": args.format,
    }
    if args.channel_id:
        payload["channel_id"] = args.channel_id
    manifest = bot("production.ingest_external", payload)
    keep = ("job_id", "status", "queued", "final_mp4", "duration_sec", "integrated_lufs",
            "media_qc_failures", "preclearance_verdict_id", "contact_sheet_path")  # fmt: skip
    print(json.dumps({k: manifest.get(k) for k in keep}, indent=1))
    if manifest.get("status") != "READY_FOR_REVIEW":
        raise SystemExit(2)


def cmd_bot(args: argparse.Namespace) -> None:
    print(json.dumps(bot(args.action_id, json.loads(args.payload)), indent=1, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    sub = parser.add_subparsers(required=True)
    p = sub.add_parser("new")
    p.add_argument("slug")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("voice")
    p.add_argument("reel")
    p.add_argument("channel_key")
    p.set_defaults(fn=cmd_voice)
    p = sub.add_parser("stills")
    p.add_argument("reel")
    p.add_argument("times")
    p.set_defaults(fn=cmd_stills)
    p = sub.add_parser("render")
    p.add_argument("reel")
    p.set_defaults(fn=cmd_render)
    p = sub.add_parser("ship")
    p.add_argument("reel")
    p.add_argument("channel_key")
    p.add_argument("--title", required=True)
    p.add_argument("--description", required=True)
    p.add_argument("--format", choices=("short", "long"), default="short")
    p.add_argument("--media")
    p.add_argument("--channel-id")
    p.set_defaults(fn=cmd_ship)
    p = sub.add_parser("bot")
    p.add_argument("action_id")
    p.add_argument("payload")
    p.set_defaults(fn=cmd_bot)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
