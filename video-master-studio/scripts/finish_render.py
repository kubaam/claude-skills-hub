#!/usr/bin/env python3
"""
finish_render.py — Pure non-visual post-production finisher for bespoke 3D/2D renders.
Takes a bespoke muted render (--video-muted) + --script (or --vo), then runs:
  1. Edge-TTS synthesis (if --vo omitted) + silence clamp + wps fit -> G2 align_script.py (ALIGN: PASS)
  2. Audio master (-14.0 LUFS, <= -1.0 dBTP) via audio_studio.py mix (AUDIO: PASS)
  3. Safe-zone BT.709 caption burn via captions_burn.py (CAPTIONS: PASS)
  4. Media QA (G6 qa_check.py) + Viral Gate (G7 viral_check.py) -> FINISH: PASS

Zero premade scenes or visuals: 100% of visual craft stays bespoke in Blender / code.

Usage:
  python -X utf8 scripts/finish_render.py --video-muted work/video_muted.mp4 --script input/script.txt --out-dir . --platform shorts
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
HOME = Path.home()

SLOP_WORDS = (
    "delve", "tapestry", "game-changer", "synergy", "leverage", "robust", "landscape",
    "fascinating", "incredible", "journey", "unpack", "realm", "unleash",
)
_ONES = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
         "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def _int_to_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (f" {_ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        r = n % 100
        return f"{_ONES[n // 100]} hundred" + (f" {_int_to_words(r)}" if r else "")
    if n < 1_000_000:
        r = n % 1000
        return f"{_int_to_words(n // 1000)} thousand" + (f" {_int_to_words(r)}" if r else "")
    return str(n)


def heal_script_text(text: str, lang: str) -> str:
    for w in SLOP_WORDS:
        text = re.sub(rf"\b{re.escape(w)}\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    if lang.startswith("en"):
        text = re.sub(r"\b\d+\b", lambda m: _int_to_words(int(m.group(0))) if int(m.group(0)) < 100000 else m.group(0), text)
    return text


def find_tts_python() -> str:
    candidates = [
        sys.executable,
        str(HOME / "Desktop" / "chackere" / "!_AI" / "uzvicneplsnotere" / ".venv" / "Scripts" / "python.exe"),
        str(HOME / "Desktop" / "chackere" / "!_AI" / "nOTERINO" / ".venv" / "Scripts" / "python.exe"),
        str(HOME / "Desktop" / "chackere" / "!_AI" / "nenoter" / ".venv" / "Scripts" / "python.exe"),
    ]
    for py in candidates:
        if not py or not Path(py).is_file():
            continue
        if subprocess.run([py, "-c", "import edge_tts, numpy, scipy"], capture_output=True).returncode == 0:
            return py
    raise RuntimeError("No Python found with edge_tts + numpy + scipy")


def probe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip().splitlines()[0])


def synth_and_fit_vo(tts_py: str, script_path: Path, out_wav: Path, voice: str, word_count: int, fmt: str) -> float:
    work = out_wav.parent.parent / "work"
    work.mkdir(parents=True, exist_ok=True)
    raw_mp3 = work / "vo_raw.mp3"
    raw_wav = work / "vo_raw.wav"

    if fmt == "short":
        rate = "+24%"
        target_band = (3.60, 3.95, 3.78)
    elif fmt == "deadpan":
        rate = "+10%"
        target_band = (2.95, 3.55, 3.25)
    elif fmt == "doc":
        rate = "+0%"
        target_band = (2.25, 2.55, 2.40)
    else:
        rate = "+6%"
        target_band = (2.52, 2.78, 2.65)
    helper = (
        "import asyncio, sys, edge_tts\n"
        "from pathlib import Path\n"
        "txt = ' '.join(l.strip() for l in Path(sys.argv[1]).read_text('utf-8').splitlines() if l.strip())\n"
        "async def run():\n"
        "  c = edge_tts.Communicate(txt, voice=sys.argv[2], rate=sys.argv[3])\n"
        "  buf = bytearray()\n"
        "  async for m in c.stream():\n"
        "    if m['type'] == 'audio': buf.extend(m['data'])\n"
        "  Path(sys.argv[4]).write_bytes(bytes(buf))\n"
        "asyncio.run(run())\n"
    )
    subprocess.run([tts_py, "-X", "utf8", "-c", helper, str(script_path), voice, rate, str(raw_mp3)], check=True)
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_mp3), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(raw_wav)],
        check=True,
    )
    fit_code = (
        "import shutil, subprocess, sys, numpy as np\n"
        "from scipy.io import wavfile\n"
        "sr, d = wavfile.read(sys.argv[1])\n"
        "m = d.astype(np.float32) / max(1.0, float(np.max(np.abs(d))))\n"
        "w = max(1, int(sr * 0.015))\n"
        "rms = np.sqrt(np.convolve(m**2, np.ones(w)/w, mode='same'))\n"
        "v = rms >= 10**(-34/20)\n"
        "idx = np.flatnonzero(v)\n"
        "s0, s1 = max(0, int(idx[0]) - int(sr*0.03)), min(len(d), int(idx[-1]) + int(sr*0.05))\n"
        "c, vc = d[s0:s1], v[s0:s1]\n"
        "mg, chunks, i = int(sr * 0.12), [], 0\n"
        "while i < len(vc):\n"
        "  j = i\n"
        "  while j < len(vc) and vc[j] == vc[i]: j += 1\n"
        "  if not vc[i] and (j - i) > mg:\n"
        "    h = mg // 2\n"
        "    chunks.extend([c[i:i+h], c[j-(mg-h):j]])\n"
        "  else: chunks.append(c[i:j])\n"
        "  i = j\n"
        "arr = np.concatenate(chunks, axis=0)\n"
        "wavfile.write(sys.argv[2], sr, arr.astype(np.int16))\n"
        "dur = len(arr) / sr; wc = int(sys.argv[3]); wps = wc / dur\n"
        "lo, hi, mid = float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])\n"
        "if wps < lo or wps > hi:\n"
        "  ratio = max(0.85, min(1.22, mid / max(0.5, wps)))\n"
        "  tmp = sys.argv[2] + '.tmp.wav'\n"
        "  subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',sys.argv[2],'-af',f'atempo={ratio:.4f}','-ar','48000',tmp], check=True)\n"
        "  shutil.move(tmp, sys.argv[2])\n"
        "  sr2, arr2 = wavfile.read(sys.argv[2]); dur = len(arr2) / sr2\n"
        "print(f'{dur:.3f}')\n"
    )
    res = subprocess.run(
        [tts_py, "-X", "utf8", "-c", fit_code, str(raw_wav), str(out_wav), str(word_count),
         str(target_band[0]), str(target_band[1]), str(target_band[2])],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip().splitlines()[-1])


def main() -> int:
    p = argparse.ArgumentParser(
        description="Pure non-visual post-production finisher (VO align G2 + -14 LUFS mix G5 + captions + QA G6 + Viral G7). "
                    "Exit 0 = FINISH: PASS, 1 = gate fail, 2 = bad input.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--video-muted", required=True, type=Path, help="Bespoke muted render (work/video_muted.mp4)")
    p.add_argument("--script", required=True, type=Path, help="Plain-text narration script (one shot/sentence per line)")
    p.add_argument("--out-dir", required=True, type=Path, help="Project directory containing work/ and out/")
    p.add_argument("--vo", type=Path, default=None, help="Optional pre-recorded VO WAV/MP3 (skips Edge-TTS)")
    p.add_argument("--music", type=Path, default=None, help="Optional music bed WAV/MP3")
    p.add_argument("--sfx", type=Path, default=None, help="Optional pre-aligned SFX stem WAV")
    p.add_argument("--voice", default="en-US-ChristopherNeural", help="Edge-TTS voice if --vo is omitted")
    p.add_argument("--platform", choices=("shorts", "tiktok", "reels", "youtube"), default="shorts")
    p.add_argument("--archetype", default="auto", help="75-channel archetype (passed to qa_check.py and pacing)")
    p.add_argument("--caption-preset", choices=("ricks-1word", "bold-pop", "editorial", "horror-strip"), default="ricks-1word")
    p.add_argument("--fps", type=int, default=30, help="Expected video frame rate")
    args = p.parse_args()

    def die(msg: str, code: int = 2) -> int:
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"FINISH: FAIL ({msg})")
        return code

    if not args.video_muted.is_file():
        return die(f"--video-muted not found: {args.video_muted}")
    if not args.script.is_file():
        return die(f"--script not found: {args.script}")
    if args.vo and not args.vo.is_file():
        return die(f"--vo not found: {args.vo}")

    out_dir = args.out_dir.resolve()
    for sub in ("input", "work", "out"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    if args.archetype == "deadpan-stick":
        fmt = "deadpan"
    elif args.archetype in ("tactical-map-history", "atmospheric-doc"):
        fmt = "doc"
    elif args.archetype == "bespoke-vector-essay":
        fmt = "explainer"
    else:
        fmt = "long" if args.platform == "youtube" else "short"
    lang = "cs" if args.voice.startswith("cs-") else "en"
    raw_lines = [ln.strip() for ln in args.script.read_text(encoding="utf-8").splitlines() if ln.strip()]
    healed_lines = [heal_script_text(ln, lang) for ln in raw_lines]
    clean_script = out_dir / "work" / "script_clean.txt"
    clean_script.write_text("\n".join(healed_lines) + "\n", encoding="utf-8")
    word_count = sum(len(re.findall(r"[A-Za-z0-9'-]+", ln)) for ln in healed_lines)

    vo_path = args.vo or (out_dir / "input" / "vo.wav")
    if not args.vo:
        tts_py = find_tts_python()
        synth_and_fit_vo(tts_py, clean_script, vo_path, args.voice, word_count, fmt)

    steps = [
        [sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "align_script.py"),
         str(vo_path), str(clean_script), "--out-dir", str(out_dir / "work"), "--format", fmt],
    ]
    mix_cmd = [
        sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "audio_studio.py"), "mix",
        "--voice", str(vo_path),
        "--mode", "explainer" if fmt == "long" else "short",
        "--out-wav", str(out_dir / "work" / "master.wav"),
        "--video-in", str(args.video_muted),
        "--video-out", str(out_dir / "work" / "final_nocap.mp4"),
    ]
    if args.music and args.music.is_file():
        mix_cmd += ["--music", str(args.music)]
    if args.sfx and args.sfx.is_file():
        mix_cmd += ["--sfx", str(args.sfx)]
    steps.append(mix_cmd)

    final_mp4 = out_dir / "out" / "final.mp4"
    steps.append([
        sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "captions_burn.py"),
        str(out_dir / "work" / "words.json"), "--preset", args.caption_preset,
        "--out-ass", str(out_dir / "work" / "captions.ass"),
        "--video-in", str(out_dir / "work" / "final_nocap.mp4"),
        "--video-out", str(final_mp4),
    ])

    qa_sheet = out_dir / "out" / "qa_sheet.png"
    steps.append([
        sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "qa_check.py"),
        str(final_mp4), "--platform", args.platform, "--expected-fps", str(args.fps),
        "--archetype", args.archetype, "--sheet", str(qa_sheet),
    ])
    viral_format_long = fmt in ("long", "doc", "explainer") and args.platform == "youtube"
    viral_cmd = [
        sys.executable, "-X", "utf8", str(SCRIPTS_DIR / "viral_check.py"),
        str(final_mp4), "--platform", args.platform, "--words", str(out_dir / "work" / "words.json"),
        "--out", str(out_dir / "out" / "viral_report.json"), "--verbose",
    ]
    if viral_format_long:
        viral_cmd += ["--format", "long"]
    steps.append(viral_cmd)

    for cmd in steps:
        res = subprocess.run(cmd)
        if res.returncode != 0:
            return die(f"step failed ({Path(cmd[2]).name})", 1)

    print(json.dumps({"final_mp4": str(final_mp4), "qa_sheet": str(qa_sheet), "duration_sec": round(probe_duration(final_mp4), 2)}, indent=2))
    print(f"FINISH: PASS — {final_mp4}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
