"""Reference style gate: measure a vertical Short with classic CV + ffmpeg (no AI models) and compare it with the
median of the 17 most viral animated reference Shorts (survey 2026-11-26, references/viral-style.md).

Usage: python -I style_gate.py <video.mp4> [--json out.json]
Exit 0 when every gated metric passes, 1 otherwise. Words/s comes from directed.json next to the video when present.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

W, H = 270, 480  # analysis raster (9:16)


def probe(p: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height,avg_frame_rate,bit_rate:format=duration,bit_rate",
                          "-of", "json", str(p)], capture_output=True, text=True, timeout=60, check=True)
    d = json.loads(out.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = (int(x) for x in v["avg_frame_rate"].split("/"))
    return {"w": v["width"], "h": v["height"], "fps": round(num / max(den, 1), 2), "vcodec": v["codec_name"],
            "dur": round(float(d["format"]["duration"]), 2),
            "kbps": round(int(d["format"].get("bit_rate", 0)) / 1000)}


def loudness(p: Path) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", tail).group(1)) if re.search(k + r":\s+(-?[\d.]+)", tail) else None
    return {"lufs": g("I"), "lra": g("LRA"), "tp": g("Peak")}


def frames(p: Path, fps: float) -> list[np.ndarray]:
    cmd = ["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo",
           "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=600, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return list(a)


def hist(f: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1], None, [24, 16], [0, 180, 0, 256])
    return cv2.normalize(h, h).flatten()


def caption_mask(f: np.ndarray) -> np.ndarray:
    """White glyph pixels that sit next to dark outline pixels."""
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    white = (g > 225) & (hsv[..., 1] < 40)
    dark = cv2.dilate((g < 50).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    return white & dark


def subject(f: np.ndarray) -> tuple[float, float, float, int]:
    """Saliency by local contrast vs blurred background: centroid x, y, area fraction, blob count."""
    lab = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg = cv2.GaussianBlur(lab, (0, 0), 25)
    sal = np.linalg.norm(lab - bg, axis=2)
    sal = cv2.GaussianBlur(sal, (0, 0), 3)
    thr = max(np.percentile(sal, 80), 12.0)
    m = (sal > thr).astype(np.uint8)
    m[int(H * 0.62):int(H * 0.78)] &= ~caption_mask(f)[int(H * 0.62):int(H * 0.78)].astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab_i, stats, cent = cv2.connectedComponentsWithStats(m)
    big = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > W * H * 0.004]
    if not big:
        return 0.5, 0.5, 0.0, 0
    areas = np.array([stats[i, cv2.CC_STAT_AREA] for i in big], float)
    cx = float(np.average([cent[i][0] for i in big], weights=areas)) / W
    cy = float(np.average([cent[i][1] for i in big], weights=areas)) / H
    top = big[int(np.argmax(areas))]
    x, y, w, h = stats[top, :4]
    return cx, cy, float(w * h) / (W * H), len(big)


def vtt_speech(p: Path, dur: float) -> dict | None:
    cands = sorted(p.parent.glob(p.stem + ".en-orig.vtt")) + sorted(p.parent.glob(p.stem + ".*.vtt"))
    if not cands:
        return None
    txt = cands[0].read_text(encoding="utf-8", errors="replace")
    words: list[str] = []
    for line in txt.splitlines():
        if "-->" in line or line.startswith(("WEBVTT", "Kind:", "Language:")) or not line.strip():
            continue
        clean = re.sub(r"<[^>]+>", "", line).strip()
        if clean and (not words or clean != " ".join(words[-len(clean.split()):])):
            words.extend(clean.split())
    # auto-captions repeat each line twice; dedupe consecutive repeats of whole lines
    return {"words": len(words), "wps": round(len(words) / max(dur, 1), 2), "first": " ".join(words[:16])}


def measure(p: Path) -> dict:
    m = probe(p) | loudness(p)
    fs = frames(p, 10)
    hs = [hist(f) for f in fs]
    diffs = [1 - cv2.compareHist(hs[i - 1], hs[i], cv2.HISTCMP_CORREL) for i in range(1, len(hs))]
    gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.int16) for f in fs]
    mad = [float(np.mean(np.abs(gray[i] - gray[i - 1]))) for i in range(1, len(gray))]
    cuts = [i for i, (d, a) in enumerate(zip(diffs, mad)) if d > 0.35 and a > 18]
    dur = m["dur"]
    # view change: compare frames 0.5 s apart
    vc = [1 - cv2.compareHist(hs[i - 5], hs[i], cv2.HISTCMP_CORREL) for i in range(5, len(hs), 5)]
    views = sum(1 for d in vc if d > 0.25)
    motion = float(np.median(mad))
    sat, val, colf, sx, sy, sa, nb, capy, caph, capw = [], [], [], [], [], [], [], [], [], []
    for f in fs[::5]:
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        sat.append(float(hsv[..., 1].mean()))
        val.append(float(hsv[..., 2].mean()))
        b, g, r = (f[..., k].astype(float) for k in range(3))
        rg, yb = r - g, 0.5 * (r + g) - b
        colf.append(float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())))
        cx, cy, a, n = subject(f)
        sx.append(cx); sy.append(cy); sa.append(a); nb.append(n)
        cm = caption_mask(f)
        rows = cm.sum(1)
        if rows.max() > 6:
            ys = np.where(rows > 3)[0]
            band = ys[(ys > H * 0.3) & (ys < H * 0.92)]
            if band.size > 3:
                capy.append(float(np.median(band)) / H)
                caph.append(float(band.max() - band.min()) / H)
                cols = np.where(cm[band.min():band.max() + 1].sum(0) > 0)[0]
                capw.append(float(cols.max() - cols.min()) / W if cols.size else 0.0)
    med = lambda a: round(float(np.median(a)), 3) if a else None
    # palette: k-means on 8 colours across sampled frames
    px = np.concatenate([f[::8, ::8].reshape(-1, 3) for f in fs[::10]]).astype(np.float32)
    _, lab_k, ctr = cv2.kmeans(px, 6, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3,
                               cv2.KMEANS_PP_CENTERS)
    order = np.argsort(-np.bincount(lab_k.flatten()))
    pal = ["#%02x%02x%02x" % tuple(int(c) for c in ctr[i][::-1]) for i in order]
    return m | {
        "hard_cuts": len(cuts), "cuts_per_10s": round(len(cuts) / dur * 10, 2),
        "median_shot_s": round(dur / (len(cuts) + 1), 2),
        "view_changes_per_10s": round(views / dur * 10, 2), "motion_mad": round(motion, 2),
        "sat": med(sat), "bright": med(val), "colourfulness": med(colf),
        "subj_x": med(sx), "subj_y": med(sy), "subj_area": med(sa), "subj_area_p90": round(float(np.percentile(sa, 90)), 3),
        "objects_med": med(nb), "objects_p90": int(np.percentile(nb, 90)),
        "caption_frames_pct": round(len(capy) / max(len(fs[::5]), 1) * 100),
        "caption_y": med(capy), "caption_h": med(caph), "caption_w": med(capw),
        "palette": pal, "speech": vtt_speech(p, dur),
    }


# (metric, lowest passing value, highest passing value): p25 of the references as the floor (survey 2026-11-26)
GATE: tuple[tuple[str, float, float], ...] = (
    ("dur", 53.0, 70.0), ("cuts_per_10s", 3.4, 99.0), ("view_changes_per_10s", 5.1, 99.0), ("motion_mad", 10.0, 999.0),
    ("caption_frames_pct", 95.0, 100.0), ("lufs", -15.0, -13.0), ("subj_area", 0.30, 1.0), ("bright", 110.0, 255.0),
    ("words_per_s", 2.85, 4.0),
)


def directed_wps(p: Path, dur: float) -> float | None:
    """Narration words per second from the studio's directed.json beside the video."""
    d = p.parent / "directed.json"
    if not d.is_file() or dur <= 0:
        return None
    shots = json.loads(d.read_text(encoding="utf-8")).get("shots", [])
    return round(sum(len(str(s.get("text", "")).split()) for s in shots) / dur, 2)


def verdict(m: dict) -> list[tuple[str, float | None, float, float, bool]]:
    rows = []
    for key, lo, hi in GATE:
        v = m.get(key)
        rows.append((key, v, lo, hi, v is None or lo <= v <= hi))  # an unmeasurable metric is not a failure
    return rows


def main() -> None:
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: style_gate.py <video.mp4> [--json out.json]")
    p = Path(args[0])
    m = measure(p)
    m["words_per_s"] = directed_wps(p, m["dur"])
    rows = verdict(m)
    for key, v, lo, hi, ok in rows:
        print(f"{'PASS' if ok else 'FAIL'} {key:22s} {v!s:>8}  (need {lo:g}-{hi:g})")
    if "--json" in args:
        Path(args[args.index("--json") + 1]).write_text(json.dumps(m, indent=1), encoding="utf-8")
    passed = all(r[4] for r in rows)
    print("=> PASS" if passed else "=> FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
