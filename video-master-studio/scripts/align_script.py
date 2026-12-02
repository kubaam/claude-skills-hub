#!/usr/bin/env python3
"""
Align a plain-text narration script to an audio file using ffprobe + ffmpeg silencedetect
and syllable-weighted dynamic distribution (zero local Whisper/ASR models required).
Outputs words.json and captions.srt, plus a pacing report (words per second vs. format target).

Gate G2 (Script & Hook) checks reported here:
  * speaking rate: short 3.5-4.1 wps (210-246 wpm), explainer 2.5-2.8 wps (150-170 wpm), long 2.3-2.8 wps
  * first word starts <= 0.30 s (no dead air before the hook)
  * hook (first 3 s) carries >= 6 words on short formats
Exit 0 = PASS, 1 = pacing FAIL (files still written), 2 = input/tool error. Final line: ALIGN: PASS|FAIL.

Usage:
  python scripts/align_script.py work/vo.wav work/script.txt --out-dir out --format short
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


def get_duration(audio_path: Path) -> float:
    res = run_cmd([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)
    ])
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"ffprobe failed: {res.stderr.strip()}")
    return float(res.stdout.strip())


def detect_speech_segments(audio_path: Path, duration: float, noise_db: float, min_silence: float) -> list[tuple[float, float]]:
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(audio_path),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
        "-f", "null", "-"
    ]
    res = run_cmd(cmd)
    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", res.stderr)]

    silences = []
    for i, st in enumerate(starts):
        en = ends[i] if i < len(ends) else duration
        silences.append((st, min(en, duration)))

    speech = []
    cur = 0.0
    for st, en in silences:
        if st - cur > 0.05:
            speech.append((cur, st))
        cur = max(cur, en)
    if duration - cur > 0.05:
        speech.append((cur, duration))

    return speech if speech else [(0.0, duration)]


def count_syllables(word: str) -> int:
    w = re.sub(r"[^\w]", "", word, flags=re.UNICODE).lower()
    if not w:
        return 1
    if w.isdigit():
        return max(1, len(w))
    groups = re.findall(r"[aeiouyàáâãäåæèéêëìíîïòóôõöøùúûüýÿąęěėīįłőűůœ]+", w)
    cnt = len(groups)
    if w.endswith("e") and cnt > 1:
        cnt -= 1
    return max(1, cnt)


def split_phrases(text: str) -> list[list[str]]:
    raw_phrases = re.split(r"(?<=[.!?;:\n])\s+", text.strip())
    phrases = []
    for p in raw_phrases:
        words = [w for w in p.strip().split() if w]
        if words:
            phrases.append(words)
    return phrases


def align_words(phrases: list[list[str]], segments: list[tuple[float, float]]) -> list[dict]:
    all_words = [w for p in phrases for w in p]
    if not all_words:
        return []

    total_speech_dur = sum(en - st for st, en in segments)
    syllables = [count_syllables(w) for w in all_words]
    total_syl = max(1, sum(syllables))

    # Map cumulative syllable fraction onto active speech segments
    word_entries = []
    cum_syl = 0

    def map_speech_time(target_speech_pos: float) -> float:
        acc = 0.0
        for st, en in segments:
            seg_len = en - st
            if acc + seg_len >= target_speech_pos - 1e-6:
                return st + max(0.0, target_speech_pos - acc)
            acc += seg_len
        return segments[-1][1]

    for w, syl in zip(all_words, syllables):
        start_pos = (cum_syl / total_syl) * total_speech_dur
        cum_syl += syl
        end_pos = (cum_syl / total_syl) * total_speech_dur
        t0 = round(map_speech_time(start_pos), 3)
        t1 = round(map_speech_time(end_pos), 3)
        if t1 <= t0:
            t1 = round(t0 + 0.05, 3)
        word_entries.append({"word": w, "start": t0, "end": t1})

    return word_entries


def format_srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    hrs = ms // 3_600_000
    ms %= 3_600_000
    mins = ms // 60_000
    ms %= 60_000
    secs = ms // 1000
    ms %= 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def write_srt(words: list[dict], out_srt: Path, words_per_cue: int = 3) -> None:
    lines = []
    idx = 1
    for i in range(0, len(words), words_per_cue):
        chunk = words[i:i + words_per_cue]
        st = format_srt_time(chunk[0]["start"])
        en = format_srt_time(chunk[-1]["end"])
        text = " ".join(c["word"] for c in chunk)
        lines.append(f"{idx}\n{st} --> {en}\n{text}\n")
        idx += 1
    out_srt.write_text("\n".join(lines), encoding="utf-8")


PACE = {
    "short": (3.5, 4.1),
    "explainer": (2.5, 2.8),
    "long": (2.3, 2.8),
    "deadpan": (2.9, 3.6),
    "doc": (2.2, 2.6),
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Align script text to voiceover audio using ffmpeg silencedetect (no local ASR model) and "
                    "report pacing. Exit 0 = PASS, 1 = pacing FAIL, 2 = input/tool error.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("audio", type=Path, help="Input voiceover file (.wav/.mp3), ideally the dry VO stem")
    parser.add_argument("script", type=Path, help="Plain-text narration script file (exactly what is spoken)")
    parser.add_argument("--out-dir", type=Path, default=Path("work"), help="Output directory for words.json and captions.srt")
    parser.add_argument("--noise-db", type=float, default=-32.0, help="Silence threshold in dB; raise (e.g. -28) for noisy VO")
    parser.add_argument("--min-silence", type=float, default=0.18, help="Minimum pause (s) treated as a phrase gap")
    parser.add_argument("--words-per-cue", type=int, default=3, help="Words per SRT caption cue")
    parser.add_argument("--format", choices=sorted(PACE), default="short",
                        help="Pacing target: short 3.5-4.1, deadpan 2.9-3.6, explainer 2.5-2.8, long 2.3-2.8, doc 2.2-2.6 wps")
    parser.add_argument("--no-pace-fail", action="store_true", help="Report pacing problems as warnings only")
    args = parser.parse_args()

    def die(msg: str) -> int:
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"ALIGN: FAIL ({msg})")
        return 2

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return die("ffmpeg/ffprobe not found on PATH")
    for label, pth in (("audio", args.audio), ("script", args.script)):
        if not pth.is_file():
            return die(f"{label} file not found: {pth}")
    if args.words_per_cue < 1:
        return die("--words-per-cue must be >= 1")
    phrases = split_phrases(args.script.read_text(encoding="utf-8", errors="replace"))
    if not phrases:
        return die(f"script is empty: {args.script}")
    try:
        duration = get_duration(args.audio)
    except (RuntimeError, ValueError) as e:
        return die(str(e))
    if duration <= 0.2:
        return die(f"audio duration {duration:.2f}s — file empty or truncated")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    segments = detect_speech_segments(args.audio, duration, args.noise_db, args.min_silence)
    words = align_words(phrases, segments)

    speech_dur = sum(e - s for s, e in segments)
    wps = round(len(words) / speech_dur, 2) if speech_dur > 0 else 0.0
    lo, hi = PACE[args.format]
    first = words[0]["start"] if words else duration
    hook_words = len([w for w in words if w["start"] < 3.0])
    beat_pauses = sum(
        1 for i in range(len(words) - 1) if 0.35 <= (words[i + 1]["start"] - words[i]["end"]) <= 1.20
    )
    problems = []
    if not lo <= wps <= hi:
        direction = "tighten pauses or speed up delivery" if wps < lo else "slow delivery or trim copy"
        problems.append(f"speaking rate {wps} wps outside {lo}-{hi} for {args.format} ({direction}; "
                        f"target {round(lo * speech_dur)}-{round(hi * speech_dur)} words for {speech_dur:.1f}s speech)")
    if first > 0.30:
        problems.append(f"first word starts at {first:.2f}s (> 0.30s) — trim leading silence")
    if args.format == "short" and hook_words < 6:
        problems.append(f"hook carries {hook_words} words in first 3s (< 6) — front-load the claim")

    payload = {
        "duration_sec": round(duration, 3),
        "format": args.format,
        "pacing": {"words_per_sec": wps, "target_wps": [lo, hi], "speech_sec": round(speech_dur, 3),
                   "first_word_sec": round(first, 3), "hook_words_first_3s": hook_words,
                   "beat_pauses_035_120": beat_pauses, "problems": problems},
        "speech_segments": [{"start": round(s, 3), "end": round(e, 3)} for s, e in segments],
        "word_count": len(words),
        "words": words,
    }
    (args.out_dir / "words.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_srt(words, args.out_dir / "captions.srt", words_per_cue=args.words_per_cue)
    failed = bool(problems) and not args.no_pace_fail
    for pr in problems:
        print(f"{'FAIL' if failed else 'WARN'}: {pr}", file=sys.stderr)
    print(f"ALIGN: {'FAIL' if failed else 'PASS'} — {len(words)} words, {len(segments)} speech segments, "
          f"{duration:.2f}s, {wps} wps (target {lo}-{hi}) -> {args.out_dir / 'words.json'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
