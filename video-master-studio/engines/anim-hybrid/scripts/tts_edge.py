"""Edge TTS narration with word timings (no voice cloning: stock Microsoft neural voices only).

Usage: python tts_edge.py <text_file> <voice> <out.mp3> <out_words.json> [--rate +0%]
Needs the `edge_tts` package; hybrid.py runs this with the noterino venv's Python, which has it.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import edge_tts  # type: ignore[import-not-found]

TICKS_PER_SECOND = 10_000_000  # edge-tts offsets are in 100 ns ticks


async def synthesize(text: str, voice: str, rate: str, mp3: Path, words_json: Path) -> int:
    words: list[dict[str, object]] = []
    com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    with mp3.open("wb") as fh:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / TICKS_PER_SECOND
                words.append({"w": chunk["text"], "t0": round(start, 3),
                              "t1": round(start + chunk["duration"] / TICKS_PER_SECOND, 3)})
    words_json.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    return len(words)


def main() -> None:
    args = sys.argv[1:]
    if len(args) < 4:
        raise SystemExit(__doc__)
    rate = args[args.index("--rate") + 1] if "--rate" in args else "+0%"
    text = Path(args[0]).read_text(encoding="utf-8").strip()
    n = asyncio.run(synthesize(text, args[1], rate, Path(args[2]), Path(args[3])))
    if n == 0:
        raise SystemExit("edge-tts returned no word boundaries; check the voice name")
    print(f"TTS_DONE words={n}")


main()
