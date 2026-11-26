"""Narration via edge-tts (cloud TTS; only the narration text is sent) with word timings.

Word timings come from edge-tts WordBoundary events (offset/duration in 100 ns ticks); no forced
alignment, no local models. Results are cached by sha256(text, voice, rate) so re-runs are offline.

``fit_rate`` picks the slowest natural rate (-5..+15 %) whose measured spoken span fits a target length
and says how many words to cut when even +15 % is too long; ``add_sentence_pauses`` stretches the gaps
between sentences to a minimum pause (word timings shifted to match).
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

from .lint import count_words
from .mix import AudioToolError, decode_audio, run_tool, write_wav
from .sfx import SR

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_CACHE = Path.home() / ".cache" / "stickstudio" / "tts"
TICKS_PER_SEC = 10_000_000
_RATE_RE = re.compile(r"^[+-]\d{1,3}%$")


class VoiceUnavailableError(RuntimeError):
    """edge-tts is not installed or the service could not be reached."""


class VoiceFitError(ValueError):
    """The narration is too long for its target even at the fastest natural rate."""

    def __init__(self, message: str, words_to_cut: int, rate: str, span: float) -> None:
        super().__init__(message)
        self.words_to_cut = words_to_cut
        self.rate = rate
        self.span = span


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


@dataclass(frozen=True)
class RateFit:
    rate: str  # edge-tts rate, e.g. "+4%"
    span: float  # first word start -> last word end, seconds (sentence pauses included)
    result: VoiceResult  # narration at that rate (pauses applied when requested)
    tried: dict[str, float]  # every measured rate -> span (s)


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


# live run: three films read at once, the service answered "No audio was received" three times in 3 s and a film
# that had passed every gate died. Waits of 1, 3, 9, 27 and 60 s outlast a throttle.
VOICE_MIN_TRIES = 6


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
    tries = max(tries, VOICE_MIN_TRIES)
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
                time.sleep(min(60.0, 1.0 * 3 ** attempt) + jitter.uniform(0, 0.5))
    raise VoiceUnavailableError(f"edge-tts failed after {tries} tries (voice {voice}, rate {rate}): {last!r}") from last


CHUNK_WORDS = 260  # edge-tts reads up to this many words per request; longer narrations go in sentence blocks
TTS_PARALLEL = 4  # concurrent block requests
TTS_S_PER_WORD = 0.6  # measured 2026-11-25: 248 words took 123 s to stream (the timeout scales with the text)


def _chunks(text: str) -> list[str]:
    """Sentence-aligned blocks of <= CHUNK_WORDS words (one block for a Short)."""
    if len(text.split()) <= CHUNK_WORDS:
        return [text]
    out: list[str] = []
    cur: list[str] = []
    n = 0
    for s in split_sentences(text):
        k = len(s.split())
        if cur and n + k > CHUNK_WORDS:
            out.append(" ".join(cur))
            cur, n = [], 0
        cur.append(s)
        n += k
    if cur:
        out.append(" ".join(cur))
    return out


# Character voices: quoted lines are read by the speaking character's voice, the rest by the narrator.
# shortcut: module state set once per film by render.narrate (synthesize is called from worker threads, where a
# ContextVar would not follow); pass it as a parameter if two films are ever narrated in one process at once.
_QUOTE_VOICES: dict[str, str] = {}
_QUOTE_RE = re.compile(r"[\"“]([^\"”]*)[\"”]")
CHARACTER_VOICES: dict[str, tuple[str, ...]] = {  # free edge-tts neural voices, distinct in timbre and accent
    "male": ("en-US-GuyNeural", "en-GB-RyanNeural", "en-AU-WilliamNeural", "en-US-ChristopherNeural",
             "en-IE-ConnorNeural", "en-US-EricNeural", "en-GB-ThomasNeural", "en-US-RogerNeural"),
    "female": ("en-US-AriaNeural", "en-GB-SoniaNeural", "en-AU-NatashaNeural", "en-US-JennyNeural",
               "en-IE-EmilyNeural", "en-US-MichelleNeural"),
    "kid": ("en-US-AnaNeural", "en-GB-MaisieNeural"),
}
# Other languages: the native voices first, then multilingual voices (they read any language, with an accent
# that suits a character). A language without an entry uses the multilingual set alone.
_MULTI_MALE = ("en-US-BrianMultilingualNeural", "fr-FR-RemyMultilingualNeural", "en-AU-WilliamMultilingualNeural",
               "it-IT-GiuseppeMultilingualNeural", "en-US-AndrewMultilingualNeural")
_MULTI_FEMALE = ("en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural", "fr-FR-VivienneMultilingualNeural",
                 "pt-BR-ThalitaMultilingualNeural")
NATIVE_VOICES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {  # language -> (male, female)
    "cs": (("cs-CZ-AntoninNeural",), ("cs-CZ-VlastaNeural",)),
    "es": (("es-ES-AlvaroNeural", "es-MX-JorgeNeural"), ("es-ES-ElviraNeural", "es-MX-DaliaNeural", "es-ES-XimenaNeural")),
    "de": (("de-DE-ChristophNeural",), ("de-DE-TanjaNeural",)),
    "fr": (("fr-FR-HenriNeural",), ("fr-FR-DeniseNeural", "fr-FR-EloiseNeural")),
    "pt": (("pt-BR-AntonioNeural",), ("pt-BR-FranciscaNeural",)),
}


def character_pools(language: str) -> dict[str, tuple[str, ...]]:
    """Voice pools (male, female, kid) for the film's language."""
    if language == "en":
        return CHARACTER_VOICES
    male, female = NATIVE_VOICES.get(language, ((), ()))
    return {"male": (*male, *_MULTI_MALE), "female": (*female, *_MULTI_FEMALE), "kid": (*female, *_MULTI_FEMALE)}


def set_quote_voices(mapping: dict[str, str]) -> None:
    """quote text (as written between the quotation marks) -> edge-tts voice, for the next synthesize calls."""
    _QUOTE_VOICES.clear()
    _QUOTE_VOICES.update({_norm_quote(k): v for k, v in mapping.items()})


def _norm_quote(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


def voice_segments(text: str, narrator: str) -> list[tuple[str, str]]:
    """(text, voice) runs in reading order: mapped quotes go to their character voice, everything else to the
    narrator. Quotation marks stay with the narrator's side of the cut so word tokens do not change."""
    out: list[tuple[str, str]] = []
    pos = 0
    for m in _QUOTE_RE.finditer(text):
        voice = _QUOTE_VOICES.get(_norm_quote(m.group(1)))
        if voice is None or voice == narrator or not m.group(1).strip():
            continue
        before = text[pos:m.start()].strip()
        if before:
            out.append((before, narrator))
        out.append((m.group(1).strip(), voice))
        pos = m.end()
    rest = text[pos:].strip()
    if rest and any(ch.isalnum() for ch in rest):
        out.append((rest, narrator))
    elif rest and out:  # trailing punctuation only: nothing to speak
        pass
    return out if len(out) > 1 or (out and out[0][1] != narrator) else [(text, narrator)]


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
    timeout = max(timeout, 30.0 + TTS_S_PER_WORD * len(text.split()))
    parts = _chunks(text)
    if len(parts) > 1:  # long form: the service times out on ~1,500 words; read it in sentence-aligned blocks
        from concurrent.futures import ThreadPoolExecutor

        xs: list[np.ndarray] = []
        words_all: list[Word] = []
        t = 0.0
        cached_all = True
        with ThreadPoolExecutor(max_workers=TTS_PARALLEL) as pool:  # the service reads ~real time: overlap blocks
            results = list(pool.map(lambda ip: synthesize(ip[1], out.with_name(f"{out.stem}.part{ip[0]:02d}.wav"), voice,
                                                          rate, cache_dir=cdir, timeout=timeout, tries=tries),
                                    enumerate(parts)))
        for r in results:
            x = decode_audio(r.wav_path, timeout).astype(np.float64)
            words_all += [Word(w.text, w.start + t, w.end + t) for w in r.words]
            xs.append(x)
            t += len(x) / SR
            cached_all = cached_all and r.cached
        y = np.concatenate(xs)
        return VoiceResult(write_wav(out, y), words_all, len(y) / SR, cached_all)
    segs = voice_segments(text, voice) if _QUOTE_VOICES else [(text, voice)]
    if len(segs) > 1 or segs[0][1] != voice:  # a character speaks: read each run with its voice and join them
        ys: list[np.ndarray] = []
        seg_words: list[Word] = []
        t0 = 0.0
        all_cached = True
        saved = dict(_QUOTE_VOICES)
        _QUOTE_VOICES.clear()  # the runs themselves are plain reads
        try:
            for k, (seg_text, seg_voice) in enumerate(segs):
                r = synthesize(seg_text, out.with_name(f"{out.stem}.seg{k:02d}.wav"), seg_voice, rate,
                               cache_dir=cdir, timeout=timeout, tries=tries)
                x = decode_audio(r.wav_path, timeout).astype(np.float64)
                seg_words += [Word(w.text, w.start + t0, w.end + t0) for w in r.words]
                ys.append(x)
                t0 += len(x) / SR
                all_cached = all_cached and r.cached
        finally:
            _QUOTE_VOICES.update(saved)
        joined = np.concatenate(ys)
        return VoiceResult(write_wav(out, joined), seg_words, len(joined) / SR, all_cached)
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


RATE_MIN, RATE_MAX = 0, 15  # never slower than the voice's own pace (a short script read at -5 % was a sleepy 2.3 words/s)
_SENT_RE = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    return [p for p in (s.strip() for s in _SENT_RE.split(text)) if p]


def spoken_span(words: list[Word]) -> float:
    return words[-1].end - words[0].start if words else 0.0


def _pause_cuts(words: list[Word], sentences: list[str], pause_s: float) -> list[tuple[float, float]]:
    """(cut time, silence to insert) per sentence boundary whose gap is shorter than ``pause_s``."""
    spans = sentence_spans(words, sentences)
    cuts: list[tuple[float, float]] = []
    for (_, end), (start, _) in zip(spans, spans[1:]):
        gap = max(0.0, start - end)
        if gap < pause_s:
            cuts.append(((end + start) / 2, pause_s - gap))
    return cuts


def add_sentence_pauses(res: VoiceResult, sentences: list[str], pause_s: float, out_path: str | Path,
                        timeout: float = 120.0) -> VoiceResult:
    """Insert silence mid-gap so every sentence boundary pauses at least ``pause_s``; words are shifted."""
    if not (math.isfinite(pause_s) and 0.0 <= pause_s <= 3.0):
        raise ValueError(f"pause_s must be 0..3 s, got {pause_s}")
    x = decode_audio(res.wav_path, timeout).astype(np.float64)
    parts: list[np.ndarray] = []
    words = list(res.words)
    prev, shift = 0, 0.0
    for t, add in _pause_cuts(res.words, sentences, pause_s):
        k = min(len(x), round(t * SR))
        parts += [x[prev:k], np.zeros(round(add * SR))]
        words = [Word(w.text, w.start + add, w.end + add) if w.start >= t + shift else w for w in words]
        shift += add
        prev = k
    parts.append(x[prev:])
    y = np.concatenate(parts)
    return VoiceResult(write_wav(out_path, y), words, len(y) / SR, res.cached)


PAUSE_FRAME_S = 0.01
QUIET_DB = -36.0  # a frame this far under the read's loud frames (98th percentile) counts as silence
EDGE_PAD_S = 0.04  # search a little past the word timings: edge-tts word ends are approximate


def _frame_rms(x: np.ndarray) -> np.ndarray:
    n = int(PAUSE_FRAME_S * SR)
    k = len(x) // n
    return np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(axis=1)) if k else np.zeros(0)


def gap_trims(x: np.ndarray, words: list[Word], sentences: list[str], max_gap: float,
              sentence_gap: float) -> list[tuple[float, float]]:
    """(start, end) seconds of silence to remove so no pause between words outlasts ``max_gap`` (``sentence_gap``
    after a sentence's last word). Only measured silence is cut, and half the kept pause stays on each side, so a
    word's tail or breath-in is never clipped."""
    if len(words) < 2:
        return []
    rms = _frame_rms(x)
    if not rms.size:
        return []
    quiet = rms < float(np.percentile(rms, 98)) * 10 ** (QUIET_DB / 20)
    ends = {round(b, 4) for _, b in sentence_spans(words, sentences)} if sentences else set()
    out: list[tuple[float, float]] = []
    for prev, nxt in zip(words, words[1:]):
        limit = sentence_gap if round(prev.end, 4) in ends else max_gap
        a = max(0, int((prev.end - EDGE_PAD_S) / PAUSE_FRAME_S))
        b = min(len(quiet), int((nxt.start + EDGE_PAD_S) / PAUSE_FRAME_S))
        best, run_start = (0, 0), None
        for i in range(a, b + 1):
            if i < b and quiet[i]:
                run_start = i if run_start is None else run_start
            elif run_start is not None:
                if i - run_start > best[1] - best[0]:
                    best = (run_start, i)
                run_start = None
        s0, s1 = best[0] * PAUSE_FRAME_S, best[1] * PAUSE_FRAME_S
        if s1 - s0 > limit + PAUSE_FRAME_S:
            out.append((s0 + limit / 2, s1 - limit / 2))
    return out


def cap_pauses(res: VoiceResult, sentences: list[str], max_gap: float, sentence_gap: float, out_path: str | Path,
               timeout: float = 120.0) -> VoiceResult:
    """Cut the silence of every pause longer than ``max_gap`` (``sentence_gap`` at a sentence end); words shift."""
    if not (0.0 <= max_gap <= 3.0 and 0.0 <= sentence_gap <= 3.0):
        raise ValueError(f"pauses must be 0..3 s, got max_gap={max_gap} sentence_gap={sentence_gap}")
    x = decode_audio(res.wav_path, timeout).astype(np.float64)
    trims = gap_trims(x, list(res.words), sentences, max_gap, sentence_gap)
    if not trims:
        return res
    keep, prev = [], 0
    for t0, t1 in trims:
        keep.append(x[prev:round(t0 * SR)])
        prev = round(t1 * SR)
    keep.append(x[prev:])
    words = []
    for w in res.words:
        shift = sum(t1 - t0 for t0, t1 in trims if t1 <= w.start + 1e-6)
        words.append(Word(w.text, w.start - shift, w.end - shift))
    y = np.concatenate(keep)
    return VoiceResult(write_wav(out_path, y), words, len(y) / SR, res.cached)


def fit_rate(text: str, target_s: float, voice: str = DEFAULT_VOICE, *, lo: int = RATE_MIN, hi: int = RATE_MAX,
             sentence_pause: float | None = None, max_gap: float | None = None, out_path: str | Path | None = None,
             cache_dir: str | Path | None = None, timeout: float = 60.0, tries: int = 3) -> RateFit:
    """Slowest edge-tts rate in [lo, hi] % whose real spoken span (plus ``sentence_pause`` gaps) fits ``target_s``.

    Every probe is a real synthesis (cached by text/voice/rate, so repeats are offline): +0 %, then +hi % when
    +0 % is too long, then a bisection seeded with span(r) ~ span(0) / (1 + r/100), about 4-6 probes.
    Raises VoiceFitError (with ``words_to_cut``) when even ``hi`` is too long."""
    if not (math.isfinite(target_s) and target_s > 0):
        raise ValueError(f"target_s must be positive seconds, got {target_s}")
    if not (-50 <= lo <= hi <= 100):
        raise ValueError(f"need -50 <= lo <= hi <= 100, got lo={lo} hi={hi}")
    if sentence_pause is not None and not (math.isfinite(sentence_pause) and 0.0 <= sentence_pause <= 3.0):
        raise ValueError(f"sentence_pause must be 0..3 s, got {sentence_pause}")
    sentences = split_sentences(text)
    cdir = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE
    work = cdir / "fit"
    results: dict[int, VoiceResult] = {}
    spans: dict[int, float] = {}

    def span_at(r: int) -> float:
        if r not in spans:
            rate = f"{r:+d}%"
            res = synthesize(text, work / f"{cache_key(text, voice, rate)[:16]}.wav", voice, rate,
                             cache_dir=cdir, timeout=timeout, tries=tries)
            extra = sum(a for _, a in _pause_cuts(res.words, sentences, sentence_pause)) if sentence_pause else 0.0
            if max_gap is not None:  # the pauses cap_pauses will cut do not count against the target
                x = decode_audio(res.wav_path, timeout).astype(np.float64)
                extra -= sum(t1 - t0 for t0, t1 in gap_trims(x, res.words, sentences, max_gap,
                                                             sentence_pause or max_gap))
            results[r], spans[r] = res, spoken_span(res.words) + extra
        return spans[r]

    r0 = min(hi, max(lo, 0))
    d0 = span_at(r0)
    if d0 <= target_s:
        a, b = lo, r0  # b always fits; search the slowest fitting rate in [a, b]
    else:
        if span_at(hi) > target_s:
            n = count_words(text)
            cut = max(1, math.ceil(n * (1 - target_s / spans[hi])))
            raise VoiceFitError(f"narration speaks {spans[hi]:.2f} s at {hi:+d}% but the target is {target_s:.2f} s: "
                                f"cut about {cut} of {n} words (or lengthen the target)", cut, f"{hi:+d}%", spans[hi])
        a, b = r0 + 1, hi
    # shortcut: edge-tts span is noisy in the rate (+/-0.3 s per 1 %), so bisection stops at any fitting rate
    guess: int | None = math.ceil((1 + r0 / 100) * (d0 / target_s) * 100 - 100 - 1e-6)  # model, k = 1
    while a < b:
        mid = min(max(guess, a), b - 1) if guess is not None else (a + b) // 2
        guess = None
        if span_at(mid) <= target_s:
            b = mid
        else:
            a = mid + 1
    best = b
    res = results[best]
    if max_gap is not None:
        cap_dest = Path(out_path) if out_path is not None and not sentence_pause else \
            work / f"cap_{cache_key(text, voice, str(best))[:16]}.wav"
        res = cap_pauses(res, sentences, max_gap, sentence_pause or max_gap, cap_dest, timeout)
    if sentence_pause:
        dest = Path(out_path) if out_path is not None else work / f"fit_{cache_key(text, voice, str(best))[:16]}.wav"
        res = add_sentence_pauses(res, sentences, sentence_pause, dest, timeout)
    elif out_path is not None and max_gap is None:
        res = synthesize(text, out_path, voice, f"{best:+d}%", cache_dir=cdir, timeout=timeout, tries=tries)
    return RateFit(f"{best:+d}%", spans[best], res, {f"{q:+d}%": v for q, v in sorted(spans.items())})
