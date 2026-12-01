#!/usr/bin/env python3
"""
sheet.py — Gate G4 (Stills): build a contact-sheet grid from a folder of PNG/JPG/WEBP stills or an MP4.

Review the sheet against the storyboard: every beat present, subject readable at thumbnail size, safe zones clear,
no two adjacent thumbnails near-identical (static stretch). Final line: SHEET: PASS|FAIL. Exit 0/1/2.

Usage:
  python scripts/sheet.py work/stills --out work/stills_sheet.jpg --cols 4
  python scripts/sheet.py out/final.mp4 --out out/final_sheet.jpg --cols 4 --rows 3
"""

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def build_from_images(images: list[Path], out_path: Path, cols: int, thumb_w: int) -> None:
    rows = max(1, math.ceil(len(images) / cols))
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        for img in images:
            safe = str(img.resolve()).replace("'", r"\'")
            tf.write(f"file '{safe}'\n")
            tf.write("duration 1\n")
        # concat demuxer ignores the last entry's duration -> repeat it so the final still is included
        tf.write(f"file '{safe}'\n")
        list_path = Path(tf.name)

    try:
        vf = (f"scale={thumb_w}:-2:force_original_aspect_ratio=decrease,pad={thumb_w}:ceil(ih/2)*2:(ow-iw)/2:0:color=0x18181B,"
              f"tile={cols}x{rows}:padding=8:color=0x18181B")
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(list_path),
            "-vf", vf, "-frames:v", "1", str(out_path)
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            raise RuntimeError(f"ffmpeg tile failed: {res.stderr.strip()}")
    finally:
        list_path.unlink(missing_ok=True)


def build_from_video(video: Path, out_path: Path, cols: int, rows: int, thumb_w: int) -> None:
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    try:
        dur = float(probe.stdout.strip())
    except ValueError:
        raise RuntimeError(f"ffprobe could not read duration of {video}: {probe.stderr.strip()}")
    if dur <= 0:
        raise RuntimeError(f"{video} has zero duration")
    total = cols * rows
    fps_val = max(total / max(dur, 0.5), 0.1)
    vf = f"fps={fps_val:.4f},scale={thumb_w}:-1,tile={cols}x{rows}:padding=8:color=0x18181B"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(video), "-vf", vf, "-frames:v", "1", str(out_path)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg video sheet failed: {res.stderr.strip()}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a contact sheet image from a stills folder or an MP4. "
                                                 "Exit 0 = PASS, 1 = render FAIL, 2 = input error.")
    parser.add_argument("source", type=Path, help="Directory of PNG/JPG/WEBP stills (sorted by name) or a video file")
    parser.add_argument("--out", type=Path, default=Path("sheet.jpg"), help="Output contact sheet image (.jpg/.png)")
    parser.add_argument("--cols", type=int, default=4, help="Grid columns (default: 4)")
    parser.add_argument("--rows", type=int, default=3, help="Grid rows when source is video (default: 3 -> 12 frames)")
    parser.add_argument("--width", type=int, default=360, help="Thumbnail width in pixels (default: 360)")
    args = parser.parse_args()

    def die(msg: str, code: int = 2) -> int:
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"SHEET: FAIL ({msg})")
        return code

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return die("ffmpeg/ffprobe not found on PATH")
    if args.cols < 1 or args.rows < 1 or args.width < 16:
        return die("--cols/--rows must be >= 1 and --width >= 16")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        if args.source.is_dir():
            imgs = sorted([p for p in args.source.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")])
            if not imgs:
                return die(f"No images found in {args.source}")
            build_from_images(imgs, args.out, args.cols, args.width)
            label = f"{len(imgs)} stills"
        elif args.source.is_file():
            build_from_video(args.source, args.out, args.cols, args.rows, args.width)
            label = f"video {args.cols}x{args.rows}"
        else:
            return die(f"Source not found: {args.source}")
    except RuntimeError as e:
        return die(str(e), 1)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "json", str(args.out)], capture_output=True, text=True)
    try:
        st = json.loads(probe.stdout)["streams"][0]
        dims = f"{st['width']}x{st['height']}"
    except (ValueError, KeyError, IndexError):
        return die(f"output image unreadable: {args.out}", 1)
    print(f"SHEET: PASS — {label} -> {args.out} ({dims})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
