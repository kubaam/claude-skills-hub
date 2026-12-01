#!/usr/bin/env python3
"""
Measure any reference MP4 for style-cloning: resolution, fps, duration,
scene cuts & cuts/min, silence ratio, integrated LUFS / LRA / dBTP,
and export a 1-fps contact sheet for visual inspection.

Use the numbers as the TARGETS for a style-clone: match cuts/min within +/-20 %, mean shot length within
+/-0.5 s, integrated loudness within +/-1 LU. Final line: STYLE MEASURE: PASS|FAIL. Exit 0/1/2 (ok/fail/input error).

Usage:
  python scripts/style_measure.py reference.mp4 --out-dir ref_analysis
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _rate(txt: str) -> float:
    try:
        n, d = (txt or "0/1").split("/")
        return round(float(n) / float(d), 3) if float(d) else 0.0
    except ValueError:
        return 0.0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Measure reference video pacing, cuts, silence, loudness, and export a contact sheet.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("video", type=Path, help="Reference MP4/MOV file")
    parser.add_argument("--out-dir", type=Path, default=Path("ref_analysis"), help="Output folder for style_metrics.json and ref_sheet.jpg")
    parser.add_argument("--scene-thresh", type=float, default=0.30,
                        help="ffmpeg scene-change threshold 0-1: 0.30 = hard cuts only, 0.18 = cuts + big motion (viral_check)")
    parser.add_argument("--silence-db", type=float, default=-38.0, help="Silence threshold (dB) for silence_ratio")
    parser.add_argument("--max-frames", type=int, default=30, help="Max thumbnails in the contact sheet (6 columns)")
    args = parser.parse_args()

    def die(msg: str, code: int = 2) -> int:
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"STYLE MEASURE: FAIL ({msg})")
        return code

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return die("ffmpeg/ffprobe not found on PATH")
    if not args.video.is_file():
        return die(f"File not found: {args.video}")
    if not 0 < args.scene_thresh < 1:
        return die("--scene-thresh must be between 0 and 1")

    args.out_dir.mkdir(parents=True, exist_ok=True)

    # Probe stream info
    p_res = run_cmd([
        "ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(args.video)
    ])
    if p_res.returncode != 0:
        return die(f"ffprobe failed: {p_res.stderr.strip()}", 1)
    meta = json.loads(p_res.stdout or "{}")
    v_streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "video"]
    if not v_streams:
        return die(f"no video stream in {args.video}", 1)
    vs = v_streams[0]
    has_audio = any(s.get("codec_type") == "audio" for s in meta.get("streams", []))
    dur = float(meta.get("format", {}).get("duration", 0.0) or 0.0)
    if dur <= 0:
        return die("duration is 0 — file empty or truncated", 1)
    fps = _rate(vs.get("r_frame_rate")) or _rate(vs.get("avg_frame_rate")) or 30.0

    # Detect scene cuts
    c_res = run_cmd([
        "ffmpeg", "-hide_banner", "-i", str(args.video),
        "-vf", f"select='gt(scene,{args.scene_thresh})',showinfo",
        "-an", "-f", "null", "-"
    ])
    cuts = [round(float(t), 3) for t in re.findall(r"pts_time:([\d.]+)", c_res.stderr)]
    cuts_per_min = round((len(cuts) / dur) * 60.0, 2) if dur > 0 else 0.0
    mean_shot = round(dur / (len(cuts) + 1), 2) if dur > 0 else 0.0

    # Measure loudness
    loudness = {"integrated_lufs": None, "lra_lu": None, "true_peak_dbtp": None}
    silence_ratio = None
    if has_audio:
        s_res = run_cmd(["ffmpeg", "-hide_banner", "-i", str(args.video), "-af",
                         f"silencedetect=n={args.silence_db}dB:d=0.3", "-vn", "-f", "null", "-"])
        sil = sum(float(x) for x in re.findall(r"silence_duration:\s*([\d.]+)", s_res.stderr))
        silence_ratio = round(min(1.0, sil / dur), 3)
        l_res = run_cmd(["ffmpeg", "-hide_banner", "-i", str(args.video), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"])
        i_m = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", l_res.stderr)
        lra_m = re.findall(r"LRA:\s*([\d.]+)\s*LU", l_res.stderr)
        tp_m = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", l_res.stderr)  # -inf peaks are skipped
        loudness = {
            "integrated_lufs": float(i_m[-1]) if i_m else None,
            "lra_lu": float(lra_m[-1]) if lra_m else None,
            "true_peak_dbtp": float(tp_m[-1]) if tp_m else None,
        }

    # Contact sheet: 1 fps up to --max-frames thumbnails, 6 columns, rows sized to the frame count
    sheet_path = args.out_dir / "ref_sheet.jpg"
    n_frames = max(1, min(args.max_frames, int(dur) or 1))
    rows = max(1, -(-n_frames // 6))
    sample_fps = n_frames / dur
    sh = run_cmd([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(args.video),
        "-vf", f"fps={sample_fps:.4f},scale=320:-1,tile=6x{rows}:padding=6:color=0x18181B",
        "-frames:v", "1", str(sheet_path)
    ])
    sheet_ok = sh.returncode == 0 and sheet_path.is_file()

    report = {
        "source": str(args.video),
        "width": int(vs.get("width", 0)),
        "height": int(vs.get("height", 0)),
        "fps": fps,
        "duration_sec": round(dur, 3),
        "scene_cuts_count": len(cuts),
        "cuts_per_min": cuts_per_min,
        "mean_shot_sec": mean_shot,
        "cut_timestamps_sec": cuts[:40],
        "silence_ratio": silence_ratio,
        "loudness": loudness,
        "contact_sheet": str(sheet_path) if sheet_ok else None,
        "clone_targets": {"cuts_per_min": [round(cuts_per_min * 0.8, 1), round(cuts_per_min * 1.2, 1)],
                          "mean_shot_sec": [max(0.0, round(mean_shot - 0.5, 2)), round(mean_shot + 0.5, 2)],
                          "integrated_lufs": loudness["integrated_lufs"]},
    }
    out_json = args.out_dir / "style_metrics.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    ok = sheet_ok and out_json.is_file()
    print(f"STYLE MEASURE: {'PASS' if ok else 'FAIL'} — {report['width']}x{report['height']}@{fps} {dur:.1f}s, "
          f"{len(cuts)} cuts ({cuts_per_min}/min, mean shot {mean_shot}s), silence {silence_ratio}, "
          f"{loudness['integrated_lufs']} LUFS" + ("" if sheet_ok else f" | contact sheet failed: {sh.stderr.strip()[:200]}"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
