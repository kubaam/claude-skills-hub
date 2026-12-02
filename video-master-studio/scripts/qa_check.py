#!/usr/bin/env python3
"""
qa_check.py — Gate G6 (Final Media QA) for rendered MP4 videos.

Hard checks (any failure => FAIL, exit 1):
  * Container/stream spec: H.264 (or HEVC with --allow-hevc), yuv420p, even dimensions, square pixels (SAR 1:1),
    expected WxH (from --platform or --expected-*), fps 23.976-60 and == --expected-fps if given, constant frame rate
  * Audio: present (unless --allow-silent), AAC, 48000 Hz, A/V duration mismatch <= 0.20 s
  * Duration: > 0.5 s and <= platform max (--max-duration overrides)
  * Picture: no black span >= 0.2 s, no frozen span >= --freeze-sec (0.4 s)
  * Loudness: integrated = --target-lufs +/- --lufs-tol (-14 +/- 1.0), true peak <= --max-dbtp (-1.0 dBTP)
  * Visual craft (with --sheet and Pillow): craft_score_10 >= --min-craft (6.5)
Warnings (reported, do not fail): BT.709 colour tags missing, LRA > 11 LU, video bitrate < 4 Mbps @1080p,
  moov atom not at front (no faststart), mono audio.

Output: JSON report + final line "QA GATE: PASS|FAIL ...". Exit 0 = PASS, 1 = FAIL, 2 = tool/input error.

Usage:
  python scripts/qa_check.py out/final.mp4 --platform shorts --expected-fps 30 --sheet out/qa_sheet.png
  python scripts/qa_check.py out/explainer.mp4 --platform youtube --expected-fps 30
"""

import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

PLATFORMS = {  # width, height, max duration (s)
    "shorts": (1080, 1920, 180), "tiktok": (1080, 1920, 600),
    "reels": (1080, 1920, 180), "youtube": (1920, 1080, 43200),
}


def run_cmd(cmd: list) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _rate(txt: str) -> float:
    try:
        n, d = (txt or "0/1").split("/")
        return float(n) / float(d) if float(d) else 0.0
    except ValueError:
        return 0.0


def probe_media(video_path: Path) -> dict:
    res = run_cmd(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(video_path)])
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {res.stderr.strip() or 'unreadable media'}")
    data = json.loads(res.stdout or "{}")
    v_streams = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    a_streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    if not v_streams:
        raise RuntimeError("No video stream found")
    vs = v_streams[0]
    a = a_streams[0] if a_streams else {}
    fmt = data.get("format", {})
    return {
        "width": int(vs.get("width", 0)),
        "height": int(vs.get("height", 0)),
        "codec": vs.get("codec_name", ""),
        "pix_fmt": vs.get("pix_fmt", ""),
        "sar": vs.get("sample_aspect_ratio", "1:1"),
        "fps": round(_rate(vs.get("r_frame_rate")), 3),
        "avg_fps": round(_rate(vs.get("avg_frame_rate")), 3),
        "color_primaries": vs.get("color_primaries", "unknown"),
        "color_transfer": vs.get("color_transfer", "unknown"),
        "color_space": vs.get("color_space", "unknown"),
        "video_bitrate_kbps": round(int(vs.get("bit_rate", 0) or 0) / 1000),
        "video_duration_sec": round(float(vs.get("duration", fmt.get("duration", 0.0)) or 0.0), 3),
        "duration_sec": round(float(fmt.get("duration", 0.0) or 0.0), 3),
        "size_mb": round(video_path.stat().st_size / (1024 * 1024), 2),
        "has_audio": bool(a_streams),
        "audio_codec": a.get("codec_name", ""),
        "audio_sample_rate": int(a.get("sample_rate", 0) or 0),
        "audio_channels": int(a.get("channels", 0) or 0),
        "audio_duration_sec": round(float(a.get("duration", 0.0) or 0.0), 3) if a else 0.0,
    }


def moov_first(path: Path) -> bool:
    """True if the 'moov' atom precedes 'mdat' (faststart: playback/upload processing starts sooner)."""
    try:
        with path.open("rb") as f:
            while True:
                hdr = f.read(8)
                if len(hdr) < 8:
                    return False
                size, kind = struct.unpack(">I4s", hdr)
                if kind == b"moov":
                    return True
                if kind == b"mdat":
                    return False
                if size == 1:
                    size = struct.unpack(">Q", f.read(8))[0] - 8
                if size < 8:
                    return False
                f.seek(size - 8, 1)
    except OSError:
        return False


def check_black_and_freeze(video_path: Path, freeze_dur: float = 0.4, black_dur: float = 0.2) -> dict:
    vf = f"blackdetect=d={black_dur}:pix_th=0.10,freezedetect=n=0.003:d={freeze_dur}"
    res = run_cmd(["ffmpeg", "-hide_banner", "-i", str(video_path), "-vf", vf, "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", res.stderr)
    freezes = re.findall(r"freeze_start:\s*([\d.]+).*?freeze_duration:\s*([\d.]+)", res.stderr, re.S)
    return {
        "black_spans": [{"start": float(s), "end": float(e), "dur": float(d)} for s, e, d in blacks],
        "freeze_spans": [{"start": float(s), "dur": float(d)} for s, d in freezes],
    }


def check_loudness(video_path: Path) -> dict:
    res = run_cmd(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video_path), "-af", "ebur128=peak=true",
                   "-vn", "-f", "null", "-"])
    i_match = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", res.stderr)
    lra_match = re.findall(r"LRA:\s*([\d.]+)\s*LU", res.stderr)
    tp_match = re.findall(r"Peak:\s*(-?[\d.]+|-inf)\s*dBFS", res.stderr)
    return {
        "integrated_lufs": float(i_match[-1]) if i_match else None,
        "lra_lu": float(lra_match[-1]) if lra_match else None,
        "true_peak_dbtp": (float(tp_match[-1]) if tp_match[-1] != "-inf" else -99.0) if tp_match else None,
    }


def make_contact_sheet(video_path: Path, out_img: Path, duration: float, cols: int = 4, rows: int = 3) -> None:
    total = cols * rows
    fps_sample = max(total / max(duration, 0.5), 0.1)
    vf = f"fps={fps_sample:.4f},scale=360:-1,tile={cols}x{rows}"
    out_img.parent.mkdir(parents=True, exist_ok=True)
    res = run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path), "-vf", vf,
                   "-frames:v", "1", str(out_img)])
    if res.returncode != 0 or not out_img.is_file():
        raise RuntimeError(f"contact sheet failed: {res.stderr.strip()}")


ARCHETYPES = (
    "auto",
    "ricks-toon",
    "zack-cutaway",
    "lowpoly-story",
    "fern-doc",
    "paint-2d",
    "archival-edit",
    "deadpan-stick",
    "bespoke-vector-essay",
    "tactical-map-history",
    "atmospheric-doc",
    "uncanny-auteur",
)


def check_visual_craft(sheet_img: Path, archetype: str = "auto") -> dict:
    """Luminance contrast, edge/detail energy and colour richness on the contact sheet —
    calibrated per 75-channel archetype so lineless vector or ink-on-paper styles are scored fairly."""
    try:
        from PIL import Image, ImageFilter, ImageStat
    except ImportError:
        return {"available": False, "reason": "Pillow not installed (pip install pillow)"}

    img = Image.open(sheet_img).convert("RGB")
    gray = img.convert("L")
    contrast_std = float(ImageStat.Stat(gray).stddev[0])
    edge_energy = float(ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).mean[0])
    sat_mean = float(ImageStat.Stat(img.convert("HSV")).mean[1])
    w_img, h_img = gray.size
    center_box = (int(w_img * 0.25), int(h_img * 0.25), int(w_img * 0.75), int(h_img * 0.75))
    center_std = float(ImageStat.Stat(gray.crop(center_box)).stddev[0])

    warnings = []
    if archetype == "bespoke-vector-essay":
        if edge_energy < 6.0:
            warnings.append(f"low_detail (edge_energy {edge_energy:.1f} < 6.0): sharpen shapes or metaphor contrast")
        if contrast_std < 26.0:
            warnings.append(f"low_contrast (contrast_std {contrast_std:.1f} < 26.0): separate foreground vs backdrop")
        if sat_mean < 45.0:
            warnings.append(f"flat_palette (saturation_mean {sat_mean:.1f} < 45.0): enrich bespoke vector palette")
        c_pts = min(3.5, (contrast_std / 35.0) * 3.5)
        e_pts = min(2.5, (edge_energy / 8.5) * 2.5)
        s_pts = min(4.0, (sat_mean / 140.0) * 4.0)
    elif archetype == "deadpan-stick":
        if edge_energy < 10.0:
            warnings.append(f"low_ink_definition (edge_energy {edge_energy:.1f} < 10.0): thicken ink strokes")
        if contrast_std < 45.0:
            warnings.append(f"low_contrast (contrast_std {contrast_std:.1f} < 45.0): sharpen ink vs paper contrast")
        c_pts = min(4.5, (contrast_std / 60.0) * 4.5)
        e_pts = min(4.5, (edge_energy / 14.0) * 4.5)
        s_pts = min(1.0, (sat_mean / 25.0) * 1.0) if sat_mean > 0 else 0.5
    elif archetype in ("tactical-map-history", "atmospheric-doc"):
        if edge_energy < 10.0:
            warnings.append(f"low_detail (edge_energy {edge_energy:.1f} < 10.0): clarify map/diagram callouts")
        if contrast_std < 38.0:
            warnings.append(f"low_contrast (contrast_std {contrast_std:.1f} < 38.0): deepen slate backdrop vs highlights")
        if sat_mean < 20.0:
            warnings.append(f"flat_or_washed_color (saturation_mean {sat_mean:.1f} < 20.0): add unit/callout accent")
        c_pts = min(4.0, (contrast_std / 52.0) * 4.0)
        e_pts = min(3.5, (edge_energy / 14.0) * 3.5)
        s_pts = min(2.5, (sat_mean / 60.0) * 2.5)
    else:
        if edge_energy < 12.0:
            warnings.append(f"low_detail_or_flat_primitives (edge_energy {edge_energy:.1f} < 12.0): add texture, "
                            f"ink outlines, rim light, or secondary props")
        if contrast_std < 32.0:
            warnings.append(f"low_contrast (contrast_std {contrast_std:.1f} < 32.0; 75-ch winner target 50+): deepen shadows / brighten key")
        if center_std < max(18.0, contrast_std * 0.55):
            warnings.append(f"weak_center_hero (center_std {center_std:.1f} vs global {contrast_std:.1f}): frame hero at 40-70% of height")
        if sat_mean < 22.0:
            warnings.append(f"flat_or_washed_color (saturation_mean {sat_mean:.1f} < 22.0): apply the palette accent")
        c_pts = min(3.5, (contrast_std / 55.0) * 3.5)
        e_pts = min(4.0, (edge_energy / 24.0) * 4.0)
        s_pts = min(2.5, (sat_mean / 75.0) * 2.5)

    return {
        "available": True,
        "archetype": archetype,
        "contrast_std": round(contrast_std, 2),
        "center_contrast_std": round(center_std, 2),
        "edge_energy": round(edge_energy, 2),
        "saturation_mean": round(sat_mean, 2),
        "craft_score_10": round(min(10.0, c_pts + e_pts + s_pts), 1),
        "warnings": warnings,
    }


def main() -> int:
    p = argparse.ArgumentParser(
        description="Gate G6 — verify MP4 spec, loudness, black/freeze spans and visual craft. "
                    "Exit 0 = PASS, 1 = FAIL, 2 = tool/input error.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("video", type=Path, help="Path to rendered MP4 file")
    p.add_argument("--platform", choices=sorted(PLATFORMS), default=None,
                   help="Sets expected WxH (1080x1920 vertical / 1920x1080 youtube) and max duration")
    p.add_argument("--expected-width", type=int, default=None, help="Expected pixel width (overrides --platform)")
    p.add_argument("--expected-height", type=int, default=None, help="Expected pixel height (overrides --platform)")
    p.add_argument("--expected-fps", type=float, default=None, help="Expected frame rate, e.g. 30 or 60 (+/-0.01)")
    p.add_argument("--max-duration", type=float, default=None, help="Max duration in seconds (overrides --platform)")
    p.add_argument("--target-lufs", type=float, default=-14.0, help="Target integrated loudness (LUFS)")
    p.add_argument("--lufs-tol", type=float, default=1.0, help="Allowed LUFS deviation (master aims for +/-0.5)")
    p.add_argument("--max-dbtp", type=float, default=-1.0, help="Maximum allowed true peak (dBTP)")
    p.add_argument("--freeze-sec", type=float, default=0.4, help="Minimum frozen span duration to flag (s)")
    p.add_argument("--sheet", type=Path, default=None, help="Write a 4x3 contact sheet here and score visual craft")
    p.add_argument("--min-craft", type=float, default=6.5, help="Minimum visual craft score /10 (needs --sheet)")
    p.add_argument("--archetype", choices=ARCHETYPES, default="auto",
                   help="75-channel archetype for calibrated visual craft scoring")
    p.add_argument("--allow-silent", action="store_true", help="Do not fail when there is no audio stream")
    p.add_argument("--allow-hevc", action="store_true", help="Accept HEVC/H.265 in addition to H.264")
    p.add_argument("--json", action="store_true", help="Print only JSON on stdout (no summary line)")
    args = p.parse_args()

    def die(msg: str) -> int:
        print(json.dumps({"ok": False, "error": msg}))
        if not args.json:
            print(f"QA GATE: FAIL (tool error: {msg})")
        return 2

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            return die(f"'{tool}' not found on PATH — install ffmpeg")
    if not args.video.is_file():
        return die(f"File not found: {args.video}")
    try:
        info = probe_media(args.video)
    except (RuntimeError, json.JSONDecodeError) as e:
        return die(str(e))

    plat = PLATFORMS.get(args.platform) if args.platform else None
    exp_w = args.expected_width or (plat[0] if plat else None)
    exp_h = args.expected_height or (plat[1] if plat else None)
    max_dur = args.max_duration or (plat[2] if plat else None)

    failures, warnings = [], []
    # --- Stream spec -------------------------------------------------------
    ok_codecs = {"h264", "hevc"} if args.allow_hevc else {"h264"}
    if info["codec"] not in ok_codecs:
        failures.append(f"video codec {info['codec']} not in {sorted(ok_codecs)} — re-encode with -c:v libx264")
    if info["pix_fmt"] != "yuv420p":
        failures.append(f"pix_fmt {info['pix_fmt']} != yuv420p — add -pix_fmt yuv420p (platforms reject/garble others)")
    if info["width"] % 2 or info["height"] % 2:
        failures.append(f"odd dimensions {info['width']}x{info['height']} — use even sizes (scale=trunc(iw/2)*2:trunc(ih/2)*2)")
    if info["sar"] not in ("1:1", "0:1", "N/A", ""):
        failures.append(f"non-square pixels SAR {info['sar']} — add setsar=1")
    if exp_w and info["width"] != exp_w:
        failures.append(f"width {info['width']} != expected {exp_w}")
    if exp_h and info["height"] != exp_h:
        failures.append(f"height {info['height']} != expected {exp_h}")
    if not 23.9 <= info["fps"] <= 60.01:
        failures.append(f"fps {info['fps']} outside 23.976-60")
    if args.expected_fps and abs(info["fps"] - args.expected_fps) > 0.01:
        failures.append(f"fps {info['fps']} != expected {args.expected_fps}")
    if info["avg_fps"] and abs(info["avg_fps"] - info["fps"]) > 0.05 * max(info["fps"], 1):
        failures.append(f"variable frame rate (avg {info['avg_fps']} vs r {info['fps']}) — re-encode with -r {round(info['fps'])} -vsync cfr")
    # --- Duration ----------------------------------------------------------
    if info["duration_sec"] <= 0.5:
        failures.append(f"duration {info['duration_sec']}s — file empty or truncated")
    if max_dur and info["duration_sec"] > max_dur:
        failures.append(f"duration {info['duration_sec']}s > max {max_dur}s for {args.platform or 'target'}")
    # --- Audio spec --------------------------------------------------------
    if not info["has_audio"]:
        if not args.allow_silent:
            failures.append("no audio stream — mux master.wav (-c:a aac -b:a 192k -ar 48000)")
    else:
        if info["audio_codec"] != "aac":
            failures.append(f"audio codec {info['audio_codec']} != aac")
        if info["audio_sample_rate"] != 48000:
            failures.append(f"audio sample rate {info['audio_sample_rate']} != 48000 — add -ar 48000")
        if info["audio_channels"] == 1:
            warnings.append("mono audio — stereo (-ac 2) recommended")
        if info["audio_duration_sec"] and info["video_duration_sec"]:
            gap = abs(info["audio_duration_sec"] - info["video_duration_sec"])
            if gap > 0.20:
                failures.append(f"A/V duration mismatch {gap:.2f}s (> 0.20s) — mux with -shortest or pad audio")
    # --- Picture anomalies -------------------------------------------------
    anomalies = check_black_and_freeze(args.video, freeze_dur=args.freeze_sec)
    if anomalies["black_spans"]:
        at = ", ".join(f"{b['start']:.2f}s ({b['dur']:.2f}s)" for b in anomalies["black_spans"][:5])
        failures.append(f"black spans >= 0.2s: {at}")
    if anomalies["freeze_spans"]:
        at = ", ".join(f"{f['start']:.2f}s ({f['dur']:.2f}s)" for f in anomalies["freeze_spans"][:5])
        failures.append(f"frozen spans >= {args.freeze_sec}s: {at} — add camera drift/secondary motion")
    # --- Loudness ----------------------------------------------------------
    loudness = {"integrated_lufs": None, "lra_lu": None, "true_peak_dbtp": None}
    if info["has_audio"]:
        loudness = check_loudness(args.video)
        il, tp, lra = loudness["integrated_lufs"], loudness["true_peak_dbtp"], loudness["lra_lu"]
        if il is None:
            failures.append("could not measure integrated loudness")
        elif abs(il - args.target_lufs) > args.lufs_tol:
            failures.append(f"loudness {il} LUFS outside {args.target_lufs} +/- {args.lufs_tol} — re-master with "
                            f"audio_studio.py mix (two-pass loudnorm)")
        if tp is not None and tp > args.max_dbtp:
            failures.append(f"true peak {tp} dBTP > {args.max_dbtp} — limiter ceiling too high")
        if lra is not None and lra > 11:
            warnings.append(f"LRA {lra} LU > 11 — mix too dynamic for phone speakers")
    # --- Colour / delivery hints --------------------------------------------
    if info["color_primaries"] in ("unknown", "") or info["color_space"] in ("unknown", ""):
        warnings.append("BT.709 colour tags missing — add -colorspace bt709 -color_primaries bt709 -color_trc bt709")
    if info["height"] >= 1080 and min(info["width"], info["height"]) >= 1080 and 0 < info["video_bitrate_kbps"] < 4000:
        warnings.append(f"video bitrate {info['video_bitrate_kbps']} kbps < 4000 at 1080p — use -crf 18 to survive re-encode")
    if not moov_first(args.video):
        warnings.append("moov atom not at file start — add -movflags +faststart")
    # --- Visual craft -------------------------------------------------------
    visual_craft = None
    if args.sheet:
        try:
            make_contact_sheet(args.video, args.sheet, info["duration_sec"])
            visual_craft = check_visual_craft(args.sheet, archetype=args.archetype)
        except RuntimeError as e:
            failures.append(str(e))
        if visual_craft and visual_craft.get("available"):
            if visual_craft["craft_score_10"] < args.min_craft:
                failures.append(f"visual craft {visual_craft['craft_score_10']}/10 < {args.min_craft} — "
                                + "; ".join(visual_craft["warnings"] or ["raise contrast/detail/colour"]))
        elif visual_craft:
            warnings.append(f"visual craft not scored: {visual_craft.get('reason')}")

    report = {
        "ok": not failures,
        "failures": failures,
        "warnings": warnings,
        "stream": info,
        "anomalies": anomalies,
        "loudness": loudness,
        "visual_craft": visual_craft,
        "sheet": str(args.sheet) if args.sheet else None,
    }
    print(json.dumps(report, indent=2))
    if not args.json:
        print(f"QA GATE: {'PASS' if report['ok'] else 'FAIL'} — {len(failures)} failure(s), {len(warnings)} warning(s), "
              f"{info['width']}x{info['height']}@{info['fps']} {info['duration_sec']}s, "
              f"{loudness['integrated_lufs']} LUFS / {loudness['true_peak_dbtp']} dBTP")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
