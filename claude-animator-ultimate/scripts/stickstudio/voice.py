"""Narration via edge-tts (cloud TTS; only the narration text is sent) with word timings.

Word timings come from edge-tts WordBoundary events (offset/duration in 100 ns ticks); no forced
alignment, no local models. Results are cached by sha256(text, voice, rate) so re-runs are offline.
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import time

import numpy as np

from .mix import AudioToolError, decode_audio, run_tool
from .sfx import SR

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_CACHE = Path.home() / ".cache" / "stickstudio" / "tts"
TICKS_PER_SEC = 10_000_000
_RATE_RE = re.compile(r"^[+-]\d{1,3}%$")


class VoiceUnavailableError(RuntimeError):
    """edge-tts is not installed or the service could not be reached."""


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class VoiceResult:
    wav_path: Path
    words: list[Word]
    duration: float
    cached: bool


async def _fetch(text: str, voice: str, rate: str) -> tuple[bytes, list[Word]]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    audio = bytearray()
    words: list[Word] = []
    async for chunk in comm.stream():
        kind = chunk.get("type")
        if kind == "audio":
            audio += chunk.get("data", b"")
        elif kind == "WordBoundary":
            start = float(chunk.get("offset", 0)) / TICKS_PER_SEC
            words.append(Word(str(chunk.get("text", "")), start, start + float(chunk.get("duration", 0)) / TICKS_PER_SEC))
    return bytes(audio), words


def _fetch_with_retry(text: str, voice: str, rate: str, timeout: float, tries: int) -> tuple[bytes, list[Word]]:
    try:
        import aiohttp
        import edge_tts
    except ImportError as e:
        raise VoiceUnavailableError("edge-tts is not installed (pip install edge-tts)") from e
    retryable: tuple[type[BaseException], ...] = (edge_tts.exceptions.EdgeTTSException, aiohttp.ClientError,
                                                  OSError, TimeoutError)
    jitter = random.SystemRandom()
    last: BaseException | None = None
    for attempt in range(tries):
        try:
            audio, words = asyncio.run(asyncio.wait_for(_fetch(text, voice, rate), timeout))
            if not audio or not words:
                raise VoiceUnavailableError(f"edge-tts returned {len(audio)} audio bytes and {len(words)} word "
                                            f"boundaries for voice {voice}")
            return audio, words
        except (*retryable, VoiceUnavailableError) as e:
            last = e
            if attempt + 1 < tries:
                time.sleep(min(8.0, 0.8 * 2 ** attempt) + jitter.uniform(0, 0.5))
    raise VoiceUnavailableError(f"edge-tts failed after {tries} tries (voice {voice}, rate {rate}): {last!r}") from last


def cache_key(text: str, voice: str, rate: str) -> str:
    return hashlib.sha256(f"{text}\x1f{voice}\x1f{rate}".encode()).hexdigest()


def synthesize(text: str, out_path: str | Path, voice: str = DEFAULT_VOICE, rate: str = "+8%", *,
               cache_dir: str | Path | None = None, timeout: float = 60.0, tries: int = 3) -> VoiceResult:
    """Speak ``text`` to ``out_path`` (48 kHz mono 16-bit WAV) and return per-word timings in seconds."""
    if not text.strip():
        raise ValueError("narration text is empty")
    if not _RATE_RE.match(rate):
        raise ValueError(f"rate must look like '+8%' or '-10%', got {rate!r}")
    out = Path(out_path)
    if out.suffix.lower() != ".wav":
        raise ValueError(f"out_path must be a .wav file, got {out}")
    cdir = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE
    cdir.mkdir(parents=True, exist_ok=True)
    key = cache_key(text, voice, rate)
    mp3, meta = cdir / f"{key}.mp3", cdir / f"{key}.json"
    cached = mp3.is_file() and meta.is_file()
    if cached:
        words = [Word(**w) for w in json.loads(meta.read_text(encoding="utf-8"))["words"]]
    else:
        audio, words = _fetch_with_retry(text, voice, rate, timeout, tries)
        tmp = mp3.with_suffix(".mp3.tmp")
        tmp.write_bytes(audio)
        os.replace(tmp, mp3)
        tmpj = meta.with_suffix(".json.tmp")
        tmpj.write_text(json.dumps({"voice": voice, "rate": rate, "words": [asdict(w) for w in words]},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmpj, meta)
    out.parent.mkdir(parents=True, exist_ok=True)
    run_tool(["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(mp3), "-ac", "1", "-ar", str(SR),
              "-c:a", "pcm_s16le", str(out)], timeout, f"tts decode {key[:8]}")
    duration = len(decode_audio(out, timeout)) / SR
    words = [Word(w.text, min(w.start, duration), min(w.end, duration)) for w in words]
    return VoiceResult(out, words, duration, cached)


def _norm(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


def sentence_spans(words: list[Word], sentences: list[str]) -> list[tuple[float, float]]:
    """(start, end) seconds per sentence, by aligning word characters onto the sentence text.

    Robust to tokenisation differences (edge-tts may split or merge hyphenated words and numbers):
    each word is assigned to the sentence containing its first character in the normalised text."""
    if not sentences:
        return []
    bounds: list[int] = []
    total = 0
    for s in sentences:
        total += len(_norm(s))
        bounds.append(total)
    spans: list[list[float]] = [[math.inf, -math.inf] for _ in sentences]
    pos = 0
    for w in words:
        k = len(_norm(w.text))
        if k == 0:
            continue
        si = next((i for i, b in enumerate(bounds) if pos < b), len(sentences) - 1)
        spans[si][0] = min(spans[si][0], w.start)
        spans[si][1] = max(spans[si][1], w.end)
        pos += k
    out: list[tuple[float, float]] = []
    for i, (a, b) in enumerate(spans):
        if not math.isfinite(a):
            raise ValueError(f"sentence {i} ({sentences[i][:40]!r}) matched no spoken words")
        out.append((a, b))
    return out


def rms_envelope(wav_path: str | Path, fps: float, timeout: float = 120.0) -> list[float]:
    """Per-video-frame RMS of the audio, normalised 0..1 (98th percentile = 1, < 5 % gated to 0)."""
    if not (math.isfinite(fps) and fps > 0):
        raise ValueError(f"fps must be positive, got {fps}")
    try:
        x = decode_audio(wav_path, timeout).astype(np.float64)
    except AudioToolError as e:
        raise AudioToolError(f"rms_envelope: {e}") from e
    frames = round(len(x) / SR * fps)
    if frames == 0:
        return []
    c = np.concatenate([[0.0], np.cumsum(x ** 2)])
    edges = np.minimum(np.round(np.arange(frames + 1) * SR / fps).astype(int), len(x))
    lo, hi = edges[:-1], edges[1:]
    rms = np.sqrt((c[hi] - c[lo]) / np.maximum(hi - lo, 1))
    ref = float(np.percentile(rms, 98))
    if ref <= 1e-9:
        return [0.0] * frames
    env = np.clip(rms / ref, 0.0, 1.0)
    env[env < 0.05] = 0.0
    return [float(v) for v in env]
