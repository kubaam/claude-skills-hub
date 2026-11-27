#!/usr/bin/env python3
"""Master + mux + QA. Turns a silent Remotion render and the level-locked mix into the final upload file.

usage: python tools/finish.py out/v3_silent.mp4 work/mix_raw.wav "The Bridge That Fell" [--lufs -14] [--tp -1]
                              [--outdir out] [--reencode]

1. measures the mix's integrated loudness (EBU R128) and applies ONE linear gain to hit --lufs (default -14, the
   Shorts/TikTok/Reels norm), then a true-peak style limiter at --tp dBFS (no compression, ratios stay as mixed);
2. muxes it with the video (stream copy; --reencode = H.264 CRF 17, slow preset, yuv420p, +faststart);
3. QA: duration match, frozen spans >= 0.4 s, black frames, final loudness, one-frame flicker stride
   (qa/flicker.py), and a 2 fps contact sheet <title>_qa.jpg. Writes <title>_qa.json and exits 2 on a hard fail.
Never overwrites: an existing output gets a _v2, _v3 ... suffix (keep every version).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], what: str) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"{what} failed:\n{r.stderr.strip()[-800:]}")
    return r


def need(tool: str) -> str:
    p = shutil.which(tool)
    if not p:
        raise SystemExit(f"{tool} not found on PATH. Windows: winget install Gyan.FFmpeg  |  Mac: brew install ffmpeg")
    return p


def probe_duration(ffprobe: str, path: Path) -> float:
    r = run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], f"ffprobe {path.name}")
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise SystemExit(f"cannot read the duration of {path}")


def loudness(ffmpeg: str, path: Path) -> dict:
    r = run([ffmpeg, "-hide_banner", "-nostats", "-i", str(path), "-af", "loudnorm=print_format=json", "-f", "null", "-"],
            f"loudness of {path.name}")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        raise SystemExit("could not parse the loudness measurement")
    d = json.loads(m.group(0))
    return {"i": float(d["input_i"]), "tp": float(d["input_tp"]), "lra": float(d["input_lra"])}


def safe_name(title: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_-]+", "-", title.strip()).strip("-")
    return s[:80] or "short"


def unique(path: Path) -> Path:
    if not path.exists():
        return path
    k = 2
    while True:
        p = path.with_name(f"{path.stem}_v{k}{path.suffix}")
        if not p.exists():
            return p
        k += 1


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("mix", type=Path)
    ap.add_argument("title")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--tp", type=float, default=-1.0)
    ap.add_argument("--outdir", type=Path, default=Path("out"))
    ap.add_argument("--reencode", action="store_true")
    a = ap.parse_args()
    if not (-24 <= a.lufs <= -9):
        raise SystemExit("--lufs must be within -24..-9")
    if not (-3 <= a.tp <= -0.1):
        raise SystemExit("--tp must be within -3..-0.1 dBFS")
    for p in (a.video, a.mix):
        if not p.is_file():
            raise SystemExit(f"not found: {p}")
    ffmpeg, ffprobe = need("ffmpeg"), need("ffprobe")
    a.outdir.mkdir(parents=True, exist_ok=True)
    name = safe_name(a.title)
    out = unique(a.outdir / f"{name}.mp4")
    master = out.with_name(out.stem + "_master.wav")

    # 1. one linear gain + limiter
    L = loudness(ffmpeg, a.mix)
    if L["i"] < -70:
        raise SystemExit("the mix is silent")
    gain = a.lufs - L["i"]
    lim = 10 ** (a.tp / 20)
    run([ffmpeg, "-v", "error", "-y", "-i", str(a.mix), "-af",
         f"volume={gain:.3f}dB,alimiter=limit={lim:.4f}:attack=3:release=60:level=false",
         "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(master)], "mastering")

    # 2. mux
    vcodec = ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p"] if a.reencode else ["-c:v", "copy"]
    run([ffmpeg, "-v", "error", "-y", "-i", str(a.video), "-i", str(master), "-map", "0:v:0", "-map", "1:a:0", *vcodec,
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], "mux")

    # 3. QA
    qa: dict = {"file": str(out), "hard_fail": []}
    dv, da = probe_duration(ffprobe, a.video), probe_duration(ffprobe, master)
    qa["video_s"], qa["audio_s"] = round(dv, 3), round(da, 3)
    if abs(dv - da) > 0.5:
        qa["hard_fail"].append(f"video {dv:.2f} s vs audio {da:.2f} s differ by more than 0.5 s (wrong render or mix length)")
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", str(out), "-vf", "freezedetect=n=0.0005:d=0.4,blackdetect=d=0.05",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    freezes = re.findall(r"freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)", r.stderr, re.S)
    blacks = re.findall(r"black_start:([\d.]+)", r.stderr)
    qa["frozen_spans"] = [[float(s), float(d)] for s, d in freezes]
    qa["black_starts"] = [float(b) for b in blacks]
    if blacks:
        qa["hard_fail"].append(f"black frames at {', '.join(blacks)} s")
    if any(float(d) >= 1.0 for _, d in freezes):
        qa["hard_fail"].append("a frozen stretch of 1 s or more (planned holds still need micro-motion)")
    F = loudness(ffmpeg, out)
    qa["loudness"] = F
    if abs(F["i"] - a.lufs) > 1.0:
        qa["hard_fail"].append(f"final loudness {F['i']:.1f} LUFS is not within 1 LU of {a.lufs}")
    sheet = out.with_name(out.stem + "_qa.jpg")
    run([ffmpeg, "-v", "error", "-y", "-i", str(out), "-vf", "fps=2,scale=180:-2,tile=10x6", "-frames:v", "1", str(sheet)], "contact sheet")
    qa["sheet"] = str(sheet)
    fl = Path(__file__).resolve().parent / "qa" / "flicker.py"
    if fl.is_file():
        rr = subprocess.run([sys.executable, str(fl), str(out), "--ffmpeg", ffmpeg], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        qa["flicker_exit"] = rr.returncode
        if rr.returncode == 3:
            qa["hard_fail"].append("one-frame flicker with a stride pattern (broken render tab): re-render with lower --concurrency")
    out.with_name(out.stem + "_qa.json").write_text(json.dumps(qa, indent=2), encoding="utf-8")

    print(f"master  {L['i']:.1f} -> {F['i']:.1f} LUFS (gain {gain:+.1f} dB), true peak {F['tp']:.1f} dBTP, LRA {F['lra']:.1f}")
    print(f"video   {dv:.2f} s   audio {da:.2f} s")
    print(f"frozen  {len(freezes)} span(s) >= 0.4 s   black {len(blacks)}")
    print(f"sheet   {sheet}")
    if qa["hard_fail"]:
        print("HARD FAIL:\n  - " + "\n  - ".join(qa["hard_fail"]))
        print(f"output kept for inspection: {out}")
        sys.exit(2)
    print(f"OK      {out}")


if __name__ == "__main__":
    main()
