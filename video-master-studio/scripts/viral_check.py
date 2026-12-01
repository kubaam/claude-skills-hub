#!/usr/bin/env python3
"""
viral_check.py — Gate G7 (Viral Gate): automated retention/virality verifier for a rendered MP4.

Measures the viral signals that CAN be measured from the file (stdlib + ffmpeg/ffprobe only):
  * hook_first_motion  — first visual change (cut / big motion) must land by 0.5 s           (15 pts, HARD on short)
  * hook_density       — >= 2 visual changes inside the first 3 s                               (10 pts)
  * pattern_interrupts — longest stretch with NO visual change <= --max-static (4 s short, 9 s long) (15 pts)
  * interrupt_density  — visual changes per 10 s per retention block C0..C4 >= 2 (short) / 1 (long) (4 pts/block, max 12)
  * hook_dead_air      — no silence >= 0.35 s starting inside the first 3 s                     (10 pts, HARD on short)
  * dead_air           — no silence >= 0.8 s anywhere                                           (2 pts/span, max 8)
  * hook_loudness      — first-3 s momentary loudness not > 2 LU below the body                 (5 pts)
  * caption_coverage   — words.json display spans cover >= 85 % of speech time                  (10 pts; SKIP w/o --words)
  * audio_present      — an audio stream exists                                                  (25 pts, HARD)
  * duration           — platform sweet spots / dead zones / hard limits (see PLATFORMS)
  * loop_seam          — last frame vs first frame similarity >= 0.80 (short only)               (WARN, 3 pts)

Scoring: starts at 100, deductions above. Gate PASS = retention_score >= --min-score (75) AND no HARD fail.
Exit code 0 = PASS, 1 = FAIL, 2 = tool/input error.

Output: JSON report (stdout and/or --out) + a final one-line summary "VIRAL GATE: PASS|FAIL ...".
Use --json to print ONLY the JSON (machine parsing). Use --verbose for a per-check table on stderr.

Usage:
  python scripts/viral_check.py final.mp4 --platform shorts --words words.json --out viral_report.json
  python scripts/viral_check.py final.mp4 --platform tiktok --verbose
  python scripts/viral_check.py long.mp4 --platform youtube
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Platform profiles: format, sweet-spot duration windows (s), soft max (penalised), hard max (gate fail).
PLATFORMS = {
    "shorts":  {"format": "short", "sweet": [(13, 20), (25, 35), (45, 58)], "dead": (61, 89),
                "soft_max": 60, "hard_max": 180, "label": "YouTube Shorts"},
    "tiktok":  {"format": "short", "sweet": [(7, 15), (21, 34)], "dead": None,
                "soft_max": 60, "hard_max": 600, "label": "TikTok"},
    "reels":   {"format": "short", "sweet": [(7, 15), (15, 30)], "dead": None,
                "soft_max": 90, "hard_max": 180, "label": "Instagram Reels"},
    "youtube": {"format": "long", "sweet": [(480, 1200)], "dead": None,
                "soft_max": None, "hard_max": None, "min": 60, "label": "YouTube long-form"},
}


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def duration_of(path: Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)])
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {r.stderr.strip() or 'unreadable media'}")
    try:
        return float(r.stdout.strip() or 0.0)
    except ValueError:
        raise RuntimeError(f"ffprobe returned no duration for {path}")


def has_video(path: Path) -> bool:
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)])
    return bool(r.stdout.strip())


def has_audio(path: Path) -> bool:
    r = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)])
    return bool(r.stdout.strip())


def scene_changes(path: Path, thresh: float) -> list:
    """Timestamps (s) where the frame differs strongly from the previous one (cuts / big motion)."""
    vf = f"scale=320:-2,select='gt(scene,{thresh})',showinfo"
    r = run(["ffmpeg", "-hide_banner", "-i", str(path), "-vf", vf, "-an", "-f", "null", "-"])
    return sorted(float(t) for t in re.findall(r"pts_time:([\d.]+)", r.stderr))


def silences(path: Path, noise_db: float = -38.0, min_d: float = 0.35) -> list:
    r = run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"silencedetect=n={noise_db}dB:d={min_d}",
             "-vn", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", r.stderr)]
    ends = re.findall(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", r.stderr)
    out = []
    for i, s in enumerate(starts):
        if i < len(ends):
            out.append({"start": round(max(0.0, s), 2), "end": float(ends[i][0]), "dur": float(ends[i][1])})
        else:  # silence runs to the end of the file
            out.append({"start": round(max(0.0, s), 2), "end": None, "dur": None})
    return out


def momentary_loudness(path: Path) -> list:
    """List of (t, M LUFS) from ebur128 (10 Hz).
    NOTE: framelog must be 'info' — 'verbose' hides the per-frame lines at ffmpeg's default loglevel."""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=framelog=info",
             "-vn", "-f", "null", "-"])
    pts = re.findall(r"t:\s*([\d.]+)\s+TARGET:.*?M:\s*(-?[\d.]+|-inf)", r.stderr)
    return [(float(t), float(m)) for t, m in pts if m != "-inf" and float(m) > -70]


def frame_gray(path: Path, t: float, size: int = 32) -> bytes:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1",
                        "-vf", f"scale={size}:{size},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    return r.stdout


def similarity(a: bytes, b: bytes) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    diff = sum(abs(x - y) for x, y in zip(a, b)) / (255.0 * len(a))
    return round(1.0 - diff, 3)


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def load_words(words_path: Path) -> list:
    """Parse words.json ({"words":[{"text","start","end"}]} or a bare list). Raises ValueError on bad data."""
    data = json.loads(words_path.read_text(encoding="utf-8"))
    words = data.get("words", data) if isinstance(data, dict) else data
    if not isinstance(words, list):
        raise ValueError("words.json must be a list or an object with a 'words' list")
    spans = []
    for i, w in enumerate(words):
        if not isinstance(w, dict):
            raise ValueError(f"word #{i} is not an object")
        s, e = w.get("start", w.get("start_s", w.get("s"))), w.get("end", w.get("end_s", w.get("e")))
        if s is None or e is None:
            raise ValueError(f"word #{i} ({w.get('text', w.get('word', '?'))!r}) lacks start/end")
        s, e = float(s), float(e)
        if e < s:
            raise ValueError(f"word #{i} ends before it starts ({s} > {e})")
        spans.append((s, e))
    return sorted(spans)


def caption_coverage(spans: list, speech_total: float, bridge: float = 0.30) -> float:
    """Share of speech time with a caption on screen. Gaps <= bridge s between words are treated as covered,
    because captions_burn.py holds a cue across short gaps (no flashing)."""
    if speech_total <= 0 or not spans:
        return 0.0
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s - merged[-1][1] <= bridge:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    shown = sum(e - s for s, e in merged)
    return round(min(1.0, shown / speech_total), 3)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Gate G7 — Viral/retention verifier. Exit 0 = PASS, 1 = FAIL, 2 = tool/input error.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("video", type=Path, help="Rendered MP4 (final mix muxed in)")
    ap.add_argument("--platform", choices=sorted(PLATFORMS), default=None,
                    help="Target platform: sets format + duration sweet spots/limits. Omit = generic Shorts rules")
    ap.add_argument("--format", choices=["short", "long"], default=None,
                    help="Override format (short = vertical <=3 min rules, long = 16:9 long-form rules)")
    ap.add_argument("--scene-thresh", type=float, default=0.18,
                    help="ffmpeg scene score (0-1) that counts as a 'visual change'; lower = more sensitive")
    ap.add_argument("--max-static", type=float, default=None,
                    help="Max seconds without a visual change (default 4.0 short / 9.0 long)")
    ap.add_argument("--words", type=Path, default=None,
                    help="words.json from align_script.py; enables caption_coverage (strongly recommended)")
    ap.add_argument("--min-score", type=int, default=75, help="Minimum retention_score to pass")
    ap.add_argument("--out", type=Path, default=None, help="Write the JSON report here (e.g. viral_report.json)")
    ap.add_argument("--verbose", action="store_true", help="Print a per-check table to stderr, passing checks included")
    ap.add_argument("--json", action="store_true", help="Print only JSON on stdout (no summary line)")
    a = ap.parse_args()

    def die(msg: str) -> int:
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"VIRAL GATE: FAIL (tool error: {msg})")
        return 2

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            return die(f"'{tool}' not found on PATH — install ffmpeg")
    if not a.video.is_file():
        return die(f"video not found: {a.video}")
    if a.words is not None and not a.words.is_file():
        return die(f"--words file not found: {a.words} (run scripts/align_script.py first)")
    if not 0 < a.scene_thresh < 1:
        return die("--scene-thresh must be between 0 and 1")
    try:
        dur = duration_of(a.video)
    except Exception as e:  # noqa: BLE001
        return die(str(e))
    if dur <= 0.1:
        return die(f"duration is {dur:.2f}s — file is empty or truncated")
    if not has_video(a.video):
        return die("no video stream in file")
    word_spans = None
    if a.words is not None:
        try:
            word_spans = load_words(a.words)
        except (ValueError, json.JSONDecodeError) as e:
            return die(f"invalid words.json ({a.words}): {e}")

    prof = PLATFORMS.get(a.platform) if a.platform else None
    fmt = a.format or (prof["format"] if prof else "short")
    short = fmt == "short"
    max_static = a.max_static if a.max_static is not None else (4.0 if short else 9.0)
    checks, fixes, hard_fail = {}, [], False
    score = 100

    def fail(name, pts, fix, hard=False, **data):
        nonlocal score, hard_fail
        score -= pts
        hard_fail = hard_fail or hard
        checks[name] = {"status": "FAIL", "points_lost": pts, "hard": hard, **data}
        fixes.append({"check": name, "points": pts, "hard": hard, "fix": fix})

    def warn(name, pts, note, **data):
        nonlocal score
        score -= pts
        checks[name] = {"status": "WARN", "points_lost": pts, "note": note, **data}
        fixes.append({"check": name, "points": pts, "hard": False, "fix": note})

    def ok(name, **data):
        checks[name] = {"status": "PASS", **data}

    # --- Visual change map -------------------------------------------------
    cuts = scene_changes(a.video, a.scene_thresh)
    first_change = cuts[0] if cuts else None
    in_hook = [c for c in cuts if c <= 3.0]
    if first_change is None or first_change > 0.5:
        when = "never" if first_change is None else f"at {first_change:.2f}s"
        fail("hook_first_motion", 15,
             f"First visual change happens {when}; must be <= 0.50s. Add a hard cut, a punch-in "
             f"(scale 1.00->1.15 over 0.3s) or an object entering frame on frame 0-15.",
             hard=short, first_change_sec=first_change, target_sec=0.5)
    else:
        ok("hook_first_motion", first_change_sec=round(first_change, 2), target_sec=0.5)
    if len(in_hook) < 2:
        fail("hook_density", 10,
             f"First 3s has {len(in_hook)} visual change(s); needs >= 2. Add {2 - len(in_hook)} more "
             f"(cut, zoom, text slam or reveal) between 0.5s and 3.0s.",
             changes_in_first_3s=len(in_hook), target=2)
    else:
        ok("hook_density", changes_in_first_3s=len(in_hook), target=2)

    marks = [0.0] + cuts + [dur]
    gaps = [(marks[i], marks[i + 1] - marks[i]) for i in range(len(marks) - 1)]
    worst = max(gaps, key=lambda g: g[1]) if gaps else (0.0, dur)
    over = [g for g in gaps if g[1] > max_static]
    if worst[1] > max_static:
        locs = ", ".join(f"{s:.1f}-{s + d:.1f}s" for s, d in over[:5])
        fail("pattern_interrupts", 15,
             f"{len(over)} static stretch(es) longer than {max_static:.1f}s (worst {worst[1]:.1f}s at {worst[0]:.1f}s): "
             f"{locs}. Insert an angle change, punch-in, B-roll, graphic pop or SFX-synced cut at least every "
             f"{max_static:.1f}s inside each span.",
             longest_static_sec=round(worst[1], 2), at_sec=round(worst[0], 2), limit_sec=max_static,
             spans_over_limit=len(over))
    else:
        ok("pattern_interrupts", longest_static_sec=round(worst[1], 2), limit_sec=max_static)

    # Retention blocks C0..C4 (0-3 s hook, 3-8 s setup, then thirds of the rest)
    blocks = [(0, min(3, dur)), (3, min(8, dur))]
    if dur > 8:
        third = (dur - 8) / 3
        blocks += [(8 + i * third, 8 + (i + 1) * third) for i in range(3)]
    need = 2.0 if short else 1.0
    density, weak = [], []
    for i, (s, e) in enumerate(blocks):
        if e - s <= 0.5:
            continue
        n = len([c for c in cuts if s <= c < e])
        per10 = round(n / (e - s) * 10, 2)
        density.append({"block": f"C{i}", "start": round(s, 2), "end": round(e, 2), "changes_per_10s": per10})
        if per10 < need:
            missing = max(1, int(round(need * (e - s) / 10 - n + 0.49)))
            weak.append(f"C{i} {s:.0f}-{e:.0f}s has {per10}/10s (add ~{missing} change(s))")
    if weak:
        fail("interrupt_density", 4 * min(len(weak), 3),
             f"Visual energy below {need:.0f} changes/10s in: " + "; ".join(weak) +
             ". Mid-video sag kills completion — add escalation beats (new angle, reveal, stat pop).",
             blocks=density, target_per_10s=need)
    else:
        ok("interrupt_density", blocks=density, target_per_10s=need)

    # --- Audio ------------------------------------------------------------
    if has_audio(a.video):
        ok("audio_present")
        sil = silences(a.video)
        for s in sil:  # open-ended silence runs to EOF
            if s["dur"] is None:
                s["end"], s["dur"] = round(dur, 2), round(dur - s["start"], 2)
        hook_sil = [s for s in sil if s["start"] < 3.0]
        long_sil = [s for s in sil if s["dur"] >= 0.8]
        if hook_sil:
            spans = ", ".join(f"{s['start']:.2f}s ({s['dur']:.2f}s)" for s in hook_sil)
            fail("hook_dead_air", 10,
                 f"Silence >= 0.35s inside the first 3s at {spans}. Start VO or an impact SFX on frame 0 and "
                 f"trim breaths/pauses so no gap >= 0.35s remains before 3.0s.",
                 hard=short, spans=hook_sil)
        else:
            ok("hook_dead_air")
        if long_sil:
            spans = ", ".join(f"{s['start']:.1f}s ({s['dur']:.1f}s)" for s in long_sil[:6])
            fail("dead_air", min(8, 2 * len(long_sil)),
                 f"{len(long_sil)} silence(s) >= 0.8s: {spans}. Jump-cut each to <= 0.3s or fill with a "
                 f"whoosh/riser/music swell at >= -30 dBFS.",
                 spans=long_sil[:10])
        else:
            ok("dead_air")
        ml = momentary_loudness(a.video)
        hook_l = mean([m for t, m in ml if t <= 3.0])
        body_l = mean([m for t, m in ml if t > 3.0])
        if hook_l is not None and body_l is not None and hook_l < body_l - 2.0:
            fail("hook_loudness", 5,
                 f"Hook averages {hook_l:.1f} LUFS-M vs body {body_l:.1f} LUFS-M ({body_l - hook_l:.1f} LU quieter, "
                 f"max 2.0). Add an impact SFX/riser on frame 0 or raise hook VO by {body_l - hook_l:.1f} dB.",
                 hook_lufs_m=round(hook_l, 1), body_lufs_m=round(body_l, 1))
        else:
            ok("hook_loudness", hook_lufs_m=None if hook_l is None else round(hook_l, 1),
               body_lufs_m=None if body_l is None else round(body_l, 1))
        if word_spans is not None:
            speech = max(0.0, dur - sum(s["dur"] for s in sil))
            cov = caption_coverage(word_spans, speech)
            if cov < 0.85:
                fail("caption_coverage", 10,
                     f"Caption coverage is {cov * 100:.0f}% of {speech:.1f}s speech; must reach 85%. "
                     f"Add one caption word per spoken word (~{max(1, int(speech * 3.5))} words at 3.5 wps) and "
                     f"re-run align_script.py + captions_burn.py.",
                     coverage=cov, speech_sec=round(speech, 2), target=0.85)
            else:
                ok("caption_coverage", coverage=cov, speech_sec=round(speech, 2), target=0.85)
        else:
            checks["caption_coverage"] = {"status": "SKIP", "note": "Pass --words words.json to measure (target >= 85%)."}
    else:
        fail("audio_present", 25,
             "No audio stream — mux the mastered mix: ffmpeg -i video.mp4 -i master.wav -map 0:v -map 1:a "
             "-c:v copy -c:a aac -b:a 192k -ar 48000 -shortest final.mp4", hard=True)

    # --- Duration bucket --------------------------------------------------
    d = round(dur, 2)
    if prof is None and short:
        prof = PLATFORMS["shorts"]
    if prof and prof["format"] == fmt:
        lbl, sweet = prof["label"], prof["sweet"]
        windows = " / ".join(f"{lo}-{hi}s" for lo, hi in sweet)
        if prof.get("hard_max") and dur > prof["hard_max"]:
            fail("duration", 20, f"{d}s exceeds the {lbl} limit of {prof['hard_max']}s — cut to {windows} "
                                 f"or publish as long-form.", hard=True, duration_sec=d)
        elif prof.get("dead") and prof["dead"][0] <= dur <= prof["dead"][1]:
            fail("duration", 8, f"{d}s sits in the {prof['dead'][0]}-{prof['dead'][1]}s dead zone — trim "
                                f"{dur - 58:.1f}s to land <= 58s (completion collapses past 60s).", duration_sec=d)
        elif prof.get("soft_max") and dur > prof["soft_max"]:
            fail("duration", 6, f"{d}s is longer than the {lbl} soft max {prof['soft_max']}s — trim "
                                f"{dur - prof['soft_max']:.1f}s or split into a series.", duration_sec=d)
        elif prof.get("min") and dur < prof["min"]:
            warn("duration", 3, f"{d}s is very short for {lbl}; publish as a Short or extend to >= 480s for mid-rolls.",
                 duration_sec=d)
        elif not any(lo <= dur <= hi for lo, hi in sweet):
            warn("duration", 3, f"{d}s is outside the {lbl} sweet spots {windows}; nearest-fit the edit.",
                 duration_sec=d)
        else:
            ok("duration", duration_sec=d, sweet_spots=windows)
    else:
        ok("duration", duration_sec=d)

    # --- Loop seam --------------------------------------------------------
    sim = similarity(frame_gray(a.video, 0.05), frame_gray(a.video, max(0.0, dur - 0.08)))
    if short and sim < 0.80:
        warn("loop_seam", 3, f"Last/first frame similarity {sim:.2f} (< 0.80). End on a frame that matches the "
                             f"opening composition so the loop replays seamlessly.", first_last_similarity=sim)
    else:
        ok("loop_seam", first_last_similarity=sim)

    score = max(0, score)
    passed = score >= a.min_score and not hard_fail
    fixes.sort(key=lambda f: (not f["hard"], -f["points"]))
    report = {
        "video": str(a.video), "platform": a.platform or ("shorts" if short else "generic-long"), "format": fmt,
        "duration_sec": d, "visual_changes": len(cuts), "retention_score": score, "min_score": a.min_score,
        "hard_fail": hard_fail, "viral_gate": "PASS" if passed else "FAIL", "checks": checks,
        "fixes": [f"{f['check']}{' [HARD]' if f['hard'] else ''} (-{f['points']}): {f['fix']}" for f in fixes],
    }
    txt = json.dumps(report, indent=2)
    if a.out:
        try:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(txt, encoding="utf-8")
        except OSError as e:
            print(f"WARNING: could not write {a.out}: {e}", file=sys.stderr)
    if a.verbose:
        print(f"{'check':<20} {'status':<6} details", file=sys.stderr)
        for name, c in checks.items():
            det = {k: v for k, v in c.items() if k not in ("status", "blocks", "spans")}
            print(f"{name:<20} {c['status']:<6} {json.dumps(det)}", file=sys.stderr)
            for b in c.get("blocks", []):
                print(f"{'':<27}{b['block']} {b['start']}-{b['end']}s: {b['changes_per_10s']} changes/10s", file=sys.stderr)
    print(txt)
    if not a.json:
        n_fail = sum(1 for c in checks.values() if c["status"] == "FAIL")
        print(f"VIRAL GATE: {'PASS' if passed else 'FAIL'} — retention_score {score}/100 (min {a.min_score}), "
              f"{n_fail} failed check(s){', HARD fail' if hard_fail else ''}, platform={report['platform']}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
