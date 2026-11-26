"""cap_pauses: long silences shrink to the cap, speech samples survive untouched, word times shift with the cut."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from stickstudio.mix import decode_audio, write_wav  # noqa: E402
from stickstudio.sfx import SR  # noqa: E402
from stickstudio.voice import VoiceResult, Word, cap_pauses, gap_trims  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out" / "pauses"


def _read(gaps: list[float], word_s: float = 0.4) -> tuple[np.ndarray, list[Word]]:
    """Tone bursts ("words") separated by the given silences."""
    t = np.arange(round(word_s * SR)) / SR
    tone = 0.5 * np.sin(2 * np.pi * 220 * t)
    parts, words, now = [], [], 0.0
    for i, g in enumerate([*gaps, None]):
        parts.append(tone)
        words.append(Word(f"w{i}", now, now + word_s))
        now += word_s
        if g is not None:
            parts.append(np.zeros(round(g * SR)))
            now += g
    return np.concatenate(parts), words


def test_long_gaps_shrink_to_cap_and_short_ones_stay() -> None:
    x, words = _read([0.05, 0.6, 0.1, 0.9])
    trims = gap_trims(x, words, [], max_gap=0.12, sentence_gap=0.2)
    assert len(trims) == 2  # only the 0.6 s and 0.9 s pauses
    removed = sum(b - a for a, b in trims)
    assert abs(removed - ((0.6 - 0.12) + (0.9 - 0.12))) < 0.03


def test_sentence_end_keeps_its_own_pause() -> None:
    x, words = _read([0.6, 0.6])
    trims = gap_trims(x, words, ["w0 w1.", "w2."], max_gap=0.12, sentence_gap=0.3)
    kept = [0.6 - (b - a) for a, b in trims]
    assert abs(kept[0] - 0.12) < 0.03 and abs(kept[1] - 0.3) < 0.03


def test_cap_pauses_keeps_speech_and_shifts_words() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    x, words = _read([0.8, 0.05, 0.7])
    src = write_wav(OUT / "src.wav", x)
    res = cap_pauses(VoiceResult(src, words, len(x) / SR, False), [], 0.12, 0.2, OUT / "capped.wav")
    y = decode_audio(res.wav_path).astype(np.float64)
    assert len(y) / SR < len(x) / SR - 1.1
    assert abs(float((y ** 2).sum()) - float((x ** 2).sum())) / float((x ** 2).sum()) < 0.02  # no speech lost
    assert res.words[0].start == 0.0
    assert abs((res.words[1].start - res.words[0].end) - 0.12) < 0.03
    assert abs((res.words[2].start - res.words[1].end) - 0.05) < 1e-6  # a short pause is untouched


def test_nothing_to_cut_returns_the_same_read() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    x, words = _read([0.05, 0.1])
    src = write_wav(OUT / "tight.wav", x)
    res = VoiceResult(src, words, len(x) / SR, False)
    assert cap_pauses(res, [], 0.12, 0.2, OUT / "tight_out.wav") is res
