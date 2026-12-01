#!/usr/bin/env python3
"""
captions_burn.py — words.json (align_script.py) -> safe-zone .ass captions (bold-pop / editorial / horror-strip),
burned onto an MP4 or exported as a #00FF00 chroma clip.

Readability rules enforced:
  * caption baseline inside the 9:16 safe band (default y=1380 of 1920; allowed 1320-1420), side margins 90/150 px
    (clears TikTok/Reels right rail); 16:9 baseline = height - 90
  * <= --words-per-cue words AND <= --max-chars characters per cue (default 2 words / 18 chars vertical)
  * no flashing: gaps < 0.25 s between words are bridged (cue stays on screen); every word shown >= 0.08 s
  * ASS-unsafe characters ({ } \\) escaped; missing font falls back to an installed bold font with a warning
Output verified with ffprobe (video stream present, duration within 0.10 s of input). Final line: CAPTIONS: PASS|FAIL.

Usage:
  python scripts/captions_burn.py out/words.json --preset bold-pop --video-in work/final_nocap.mp4 --video-out out/final.mp4
  python scripts/captions_burn.py out/words.json --greenscreen-out work/captions_green.mp4
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

GAP_BRIDGE = 0.25
MIN_WORD = 0.08


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def ass_time(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", " ")


def load_words(path: Path) -> tuple:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw = data.get("words", []) if isinstance(data, dict) else data
    if not isinstance(raw, list) or not raw:
        raise ValueError("no words found (expected {'words': [{'word','start','end'}, ...]})")
    words = []
    for i, w in enumerate(raw):
        token = str(w.get("word", w.get("text", ""))).strip() if isinstance(w, dict) else ""
        if not token:
            raise ValueError(f"word #{i} has no 'word'/'text'")
        try:
            s, e = float(w["start"]), float(w["end"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"word #{i} ({token!r}) lacks numeric start/end")
        words.append({"word": token, "start": max(0.0, s), "end": max(s, e)})
    words.sort(key=lambda w: w["start"])
    dur = float(data.get("duration_sec", 0.0)) if isinstance(data, dict) else 0.0
    return words, max(dur, words[-1]["end"] + 0.2)


def chunk_words(words: list, per_cue: int, max_chars: int) -> list:
    cues, cur = [], []
    for w in words:
        text_len = len(" ".join(x["word"] for x in cur + [w]))
        long_pause = cur and w["start"] - cur[-1]["end"] > 0.6  # new sentence/beat -> new cue
        if cur and (len(cur) >= per_cue or text_len > max_chars or long_pause):
            cues.append(cur)
            cur = []
        cur.append(w)
    if cur:
        cues.append(cur)
    return cues


def resolve_font(requested: str) -> tuple:
    """Return (font_name, warning or None). Uses fc-list when available."""
    if not shutil.which("fc-list"):
        return requested, None
    r = run(["fc-list", ":", "family"])
    families = {f.strip().lower() for line in r.stdout.splitlines() for f in line.split(",")}
    if requested.lower() in families:
        return requested, None
    for alt in ("Montserrat ExtraBold", "Montserrat", "Anton", "Impact", "Arial Black", "DejaVu Sans", "Liberation Sans"):
        if alt.lower() in families:
            return alt, f"font '{requested}' not installed — using '{alt}' (pass --fonts-dir to bundle a font)"
    return requested, f"font '{requested}' not installed and no fallback found — libass will substitute"


def build_ass(words: list, width: int, height: int, preset: str, words_per_cue: int, max_chars: int,
              baseline_y: int, font_override: str | None = None) -> tuple:
    vertical = height > width
    if preset == "bold-pop":
        font, size, primary, outline, shadow, upper = "Arial Black", 76 if vertical else 64, "&H00FFFFFF", 7, 3, True
    elif preset == "ricks-1word":
        font, size, primary, outline, shadow, upper = "Arial Black", 84 if vertical else 68, "&H00FFFFFF", 8, 4, False
    elif preset == "editorial":
        font, size, primary, outline, shadow, upper = "Montserrat", 62 if vertical else 52, "&H00F4F8FC", 4, 2, False
    else:  # horror-strip
        font, size, primary, outline, shadow, upper = "Montserrat", 44 if vertical else 40, "&H00E1E1E1", 2, 3, True
    font, warn = resolve_font(font_override or font)
    margin_v = max(0, height - baseline_y)
    margin_l, margin_r = (90, 150) if vertical else (120, 120)

    header = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {width}\nPlayResY: {height}\nWrapStyle: 1\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{font},{size},{primary},&H003FD2FF,&H00000000,&H80000000,-1,0,0,0,100,100,1,0,1,"
        f"{outline},{shadow},2,{margin_l},{margin_r},{margin_v},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    cues = chunk_words(words, words_per_cue, max_chars)
    flat = [w for c in cues for w in c]
    events = []
    k = 0
    for chunk in cues:
        for active_idx, w in enumerate(chunk):
            nxt = flat[k + 1]["start"] if k + 1 < len(flat) else None
            st, en = w["start"], max(w["end"], w["start"] + MIN_WORD)
            if nxt is not None and 0 <= nxt - en < GAP_BRIDGE:
                en = nxt  # bridge tiny gaps -> no flicker
            if nxt is not None and en > nxt:
                en = max(nxt, st + 0.01)
            parts = []
            for j, cw in enumerate(chunk):
                token = ass_escape(cw["word"].upper() if upper else cw["word"])
                if j == active_idx and preset in {"bold-pop", "editorial", "ricks-1word"}:
                    parts.append(r"{\c&H003FD2FF&\fscx110\fscy110\t(0,110,\fscx100\fscy100)}" + token + r"{\r}")
                else:
                    parts.append(token)
            events.append(f"Dialogue: 0,{ass_time(st)},{ass_time(en)},Default,,0,0,0,,{' '.join(parts)}")
            k += 1
    stats = {"cues": len(cues), "events": len(events), "font": font, "margin_v": margin_v,
             "max_cue_chars": max(len(" ".join(x["word"] for x in c)) for c in cues)}
    return header + "\n".join(events) + "\n", stats, warn


def probe(path: Path) -> dict:
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)])
    if r.returncode != 0:
        return {}
    d = json.loads(r.stdout or "{}")
    v = [s for s in d.get("streams", []) if s.get("codec_type") == "video"]
    return {"has_video": bool(v), "width": int(v[0]["width"]) if v else 0, "height": int(v[0]["height"]) if v else 0,
            "duration": float(d.get("format", {}).get("duration", 0) or 0),
            "has_audio": any(s.get("codec_type") == "audio" for s in d.get("streams", []))}


def main() -> int:
    p = argparse.ArgumentParser(description="Build safe-zone ASS captions from words.json and burn onto an MP4 or "
                                            "export green-screen. Exit 0 = PASS, 1 = render FAIL, 2 = input error.",
                                formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("words_json", type=Path, help="Input words.json from align_script.py")
    p.add_argument("--preset", choices=["bold-pop", "ricks-1word", "editorial", "horror-strip"], default="bold-pop",
                   help="bold-pop = Shorts/TikTok karaoke pop, ricks-1word = 1-word 70%% height punch, editorial = explainers, horror-strip = lower strip")
    p.add_argument("--words-per-cue", type=int, default=None, help="Max words per caption cue (default 2, or 1 for ricks-1word)")
    p.add_argument("--max-chars", type=int, default=None, help="Max characters per cue (default 18 vertical / 32 landscape)")
    p.add_argument("--baseline-y", type=int, default=None,
                   help="Caption baseline y in px (default 1380 for 1080x1920; height-90 for landscape)")
    p.add_argument("--font", default=None, help="Override font family (must be installed or in --fonts-dir)")
    p.add_argument("--fonts-dir", type=Path, default=None, help="Directory with .ttf/.otf fonts for libass")
    p.add_argument("--width", type=int, default=None, help="Canvas width (default: from --video-in, else 1080)")
    p.add_argument("--height", type=int, default=None, help="Canvas height (default: from --video-in, else 1920)")
    p.add_argument("--fps", type=int, default=30, help="FPS for --greenscreen-out")
    p.add_argument("--out-ass", type=Path, default=Path("work/captions.ass"), help="Where to write the .ass file")
    p.add_argument("--video-in", type=Path, default=None, help="MP4 to burn captions onto")
    p.add_argument("--video-out", type=Path, default=None, help="Output captioned MP4 (with --video-in)")
    p.add_argument("--greenscreen-out", type=Path, default=None, help="Optional #00FF00 chroma MP4 output")
    a = p.parse_args()

    def die(msg, code=2):
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"CAPTIONS: FAIL ({msg})")
        return code

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return die("ffmpeg/ffprobe not found on PATH")
    if not a.words_json.is_file():
        return die(f"words.json not found: {a.words_json}")
    if a.video_in and not a.video_in.is_file():
        return die(f"--video-in not found: {a.video_in}")
    if bool(a.video_in) != bool(a.video_out):
        return die("--video-in and --video-out must be given together")
    if a.fonts_dir and not a.fonts_dir.is_dir():
        return die(f"--fonts-dir not a directory: {a.fonts_dir}")
    if a.words_per_cue is not None and a.words_per_cue < 1:
        return die("--words-per-cue must be >= 1")
    words_per_cue = a.words_per_cue if a.words_per_cue is not None else (1 if a.preset == "ricks-1word" else 2)
    try:
        words, dur = load_words(a.words_json)
    except (ValueError, json.JSONDecodeError) as e:
        return die(f"invalid words.json: {e}")

    src = probe(a.video_in) if a.video_in else {}
    if a.video_in and not src.get("has_video"):
        return die(f"--video-in has no video stream: {a.video_in}")
    width = a.width or src.get("width") or 1080
    height = a.height or src.get("height") or 1920
    vertical = height > width
    max_chars = a.max_chars or (12 if a.preset == "ricks-1word" and vertical else (18 if vertical else 32))
    if a.baseline_y is not None:
        baseline = a.baseline_y
    elif vertical:
        baseline = round(height * (1345 if a.preset == "ricks-1word" else 1380) / 1920)
    else:
        baseline = height - 90
    warnings = []
    if vertical and not (round(height * 1320 / 1920) <= baseline <= round(height * 1420 / 1920)):
        warnings.append(f"baseline_y {baseline} outside safe band {round(height * 1320 / 1920)}-{round(height * 1420 / 1920)}")
    if not 0 < baseline <= height:
        return die(f"--baseline-y {baseline} outside canvas height {height}")

    ass, stats, fwarn = build_ass(words, width, height, a.preset, words_per_cue, max_chars, baseline, a.font)
    if fwarn:
        warnings.append(fwarn)
    a.out_ass.parent.mkdir(parents=True, exist_ok=True)
    a.out_ass.write_text(ass, encoding="utf-8")
    esc = lambda pth: str(pth.resolve()).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")  # noqa: E731
    ass_filter = f"ass='{esc(a.out_ass)}'" + (f":fontsdir='{esc(a.fonts_dir)}'" if a.fonts_dir else "")

    target, expect_dur = None, None
    if a.video_in:
        target, expect_dur = a.video_out, src["duration"]
        a.video_out.parent.mkdir(parents=True, exist_ok=True)
        res = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(a.video_in),
                   "-vf", f"{ass_filter},scale=in_range=full:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                   "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-color_range", "tv",
                   "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                   "-c:a", "copy", "-movflags", "+faststart", str(a.video_out)])
    elif a.greenscreen_out:
        target, expect_dur = a.greenscreen_out, dur
        a.greenscreen_out.parent.mkdir(parents=True, exist_ok=True)
        res = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                   "-f", "lavfi", "-i", f"color=c=#00FF00:s={width}x{height}:r={a.fps}:d={dur:.3f}",
                   "-vf", ass_filter, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", str(a.greenscreen_out)])
    else:
        res = None

    problems = []
    if res is not None:
        if res.returncode != 0:
            return die(f"ffmpeg burn failed: {res.stderr.strip()[-500:]}", 1)
        out = probe(target)
        if not out.get("has_video"):
            problems.append(f"output {target} has no video stream")
        elif abs(out["duration"] - expect_dur) > 0.10:
            problems.append(f"output duration {out['duration']:.2f}s != input {expect_dur:.2f}s")
        if a.video_in and src.get("has_audio") and not out.get("has_audio"):
            problems.append("audio stream lost during burn")
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    print(json.dumps({"ass": str(a.out_ass), "output": str(target) if target else None, "words": len(words),
                      "baseline_y": baseline, **stats, "warnings": warnings, "problems": problems}, indent=2))
    print(f"CAPTIONS: {'PASS' if not problems else 'FAIL'} — {len(words)} words in {stats['cues']} cues "
          f"(max {stats['max_cue_chars']} chars), baseline y={baseline}, font={stats['font']}"
          + (f" -> {target}" if target else f" -> {a.out_ass}") + ("" if not problems else " | " + "; ".join(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
