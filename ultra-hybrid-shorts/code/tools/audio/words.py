#!/usr/bin/env python3
"""Word timings for the voiceover -> words.json for src/engine/tools/timeline.py.

usage: python words.py voice.wav words.json [--model small] [--language en]

Uses faster-whisper if installed (pip install faster-whisper), else openai-whisper (pip install openai-whisper).
Output: [{"w": "He", "s": 0.00, "e": 0.24}, ...] (seconds, 3 decimals, sorted, non-overlapping).
Claude cannot hear audio: these timings ARE the clock of the whole video, so check a few by ear in the studio.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def with_faster(path: str, model: str, lang: str | None) -> list[dict]:
    from faster_whisper import WhisperModel  # type: ignore
    m = WhisperModel(model, device="auto", compute_type="auto")
    segs, _ = m.transcribe(path, language=lang, word_timestamps=True, vad_filter=False, beam_size=5)
    return [{"w": w.word.strip(), "s": float(w.start), "e": float(w.end)} for s in segs for w in (s.words or [])]


def with_openai(path: str, model: str, lang: str | None) -> list[dict]:
    import whisper  # type: ignore
    m = whisper.load_model(model)
    r = m.transcribe(path, language=lang, word_timestamps=True, fp16=False)
    return [{"w": w["word"].strip(), "s": float(w["start"]), "e": float(w["end"])}
            for s in r.get("segments", []) for w in s.get("words", [])]


def clean(words: list[dict]) -> list[dict]:
    out: list[dict] = []
    for w in sorted((x for x in words if x["w"]), key=lambda x: x["s"]):
        s, e = max(0.0, w["s"]), max(w["s"], w["e"])
        if out and s < out[-1]["e"]:
            s = out[-1]["e"]
        e = max(e, s + 0.02)
        out.append({"w": w["w"], "s": round(s, 3), "e": round(e, 3)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("voice", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--model", default="small")
    ap.add_argument("--language", default="en", help="ISO code, or 'auto'")
    a = ap.parse_args()
    if not a.voice.is_file():
        raise SystemExit(f"not found: {a.voice}")
    lang = None if a.language == "auto" else a.language
    errors = []
    words = None
    for fn in (with_faster, with_openai):
        try:
            words = fn(str(a.voice), a.model, lang)
            break
        except ImportError as e:
            errors.append(f"{fn.__name__}: {e}")
    if words is None:
        raise SystemExit("no speech recognizer installed. Run:  pip install faster-whisper   (or: pip install openai-whisper)\n"
                         + "\n".join(errors))
    words = clean(words)
    if not words:
        raise SystemExit("no words recognised: check the file is the narration and the --language")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(words, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(words)} words, {words[0]['s']:.2f}-{words[-1]['e']:.2f} s -> {a.out}")


if __name__ == "__main__":
    main()
