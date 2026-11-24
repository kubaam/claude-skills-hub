"""B5: audio (synth SFX, procedural music, edge-tts voice, ducked mix + loudnorm, mux).

Run: python -X utf8 tests/test_audio.py
"""

from __future__ import annotations

import json
from pathlib import Path
import socket
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import numpy as np  # noqa: E402

from stickstudio import music, sfx  # noqa: E402
from stickstudio.mix import Cue, decode_audio, duck_gain, measure_loudness, mix, mux, write_wav  # noqa: E402
from stickstudio.sfx import SR  # noqa: E402
from stickstudio.voice import VoiceUnavailableError, Word, rms_envelope, sentence_spans, synthesize  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out" / "audio"
OUT.mkdir(parents=True, exist_ok=True)


def _fake_voice(secs: float, talk: list[tuple[float, float]]) -> np.ndarray:
    """Speech-like test signal: 140 Hz harmonic buzz, syllable AM, only inside ``talk`` spans."""
    n = int(secs * SR)
    t = np.arange(n) / SR
    x = sum((np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 20)), np.zeros(n))
    x *= 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 2.2 * t))
    gate = np.zeros(n)
    for a, b in talk:
        i0, i1 = int(a * SR), int(b * SR)
        gate[i0:i1] = sfx.ar(i1 - i0, 0.02, 0.02)
    return 0.3 * x * gate


def _band_energy(x: np.ndarray, lo_hz: float) -> float:
    spec = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return float(spec[f >= lo_hz].sum() / len(x))


def test_every_sfx_renders_clean_and_deterministic() -> None:
    assert len(sfx.REGISTRY) >= 30
    for name in sfx.REGISTRY:
        x = sfx.render(name, seed=5)
        assert x.dtype == np.float32 and x.ndim == 1 and len(x) > 0, name
        assert np.all(np.isfinite(x)), name
        peak = float(np.max(np.abs(x)))
        assert 0.85 < peak <= 1.0, (name, peak)
        assert abs(float(np.mean(x))) < 0.005, (name, float(np.mean(x)))
        assert abs(float(x[0])) < 1e-3 and abs(float(x[-1])) < 1e-3, name  # faded: no click
        assert np.array_equal(x, sfx.render(name, seed=5)), name
        assert len(sfx.render(name, seed=1, dur=0.5)) == SR // 2, name
    try:
        sfx.render("nope")
    except ValueError as e:
        assert "whoosh" in str(e)
    else:
        raise AssertionError("unknown sfx accepted")


def test_music_loops_seamlessly() -> None:
    for mood in music.MOODS:
        loop = music.render_loop(mood, seed=2, bars=4).astype(np.float64)
        assert np.all(np.isfinite(loop)) and float(np.max(np.abs(loop))) <= 1.0, mood
        step = np.abs(np.diff(loop))
        wrap = abs(loop[0] - loop[-1])
        assert wrap <= max(float(np.percentile(step, 99.9)), 1e-3), (mood, wrap)
        assert np.array_equal(loop, music.render_loop(mood, seed=2, bars=4)), mood
        L = len(loop)
        bed = music.render(mood, 2 * L / SR + 3.0, seed=2, bars=4, fade_out=1.0).astype(np.float64)
        a, b = bed[SR // 10:L], bed[L + SR // 10:2 * L]
        assert np.allclose(a, b, atol=1e-6), mood  # second pass identical: tile has no seam
        rms_head = np.sqrt(np.mean(bed[L - SR // 2:L] ** 2))
        rms_tail = np.sqrt(np.mean(bed[L:L + SR // 2] ** 2))
        assert rms_head > 0 and rms_tail > 0, mood


def test_music_stop_at_leaves_low_drone() -> None:
    bed = music.render("mystery", 12.0, seed=3, stop_at=6.0).astype(np.float64)
    assert len(bed) == 12 * SR
    before, after = bed[4 * SR:6 * SR], bed[int(6.5 * SR):10 * SR]
    rms_b, rms_a = np.sqrt(np.mean(before ** 2)), np.sqrt(np.mean(after ** 2))
    assert rms_a > 0.01 * rms_b, "drone missing after stop_at"
    assert rms_a < rms_b, "drone should sit under the music"
    assert _band_energy(after, 400) < 0.02 * _band_energy(before, 400), "music not cut at stop_at"
    assert abs(bed[6 * SR]) < 0.05  # no click at the cut


def test_ducking_reduces_music_under_voice() -> None:
    voice = _fake_voice(8.0, [(2.0, 4.0)])
    g = duck_gain(voice, depth_db=6.0)
    assert len(g) == len(voice)
    g_gap, g_talk, g_after = g[int(0.5 * SR)], g[int(3.0 * SR)], g[int(7.5 * SR)]
    assert 20 * np.log10(g_gap / g_talk) >= 5.0, (g_gap, g_talk)
    assert g_after > 0.95 and g_gap > 0.95
    assert g[int(1.97 * SR)] < g_gap  # look-ahead: duck starts before the onset
    assert np.all(np.diff(g)[: int(1.8 * SR)] == 0)  # no pumping in silence


def test_mix_hits_loudness_targets() -> None:
    dur = 10.0
    vpath = write_wav(OUT / "fake_voice.wav", _fake_voice(dur, [(0.5, 3.5), (4.5, 8.5)]))
    bed = music.render("upbeat", dur, seed=4, stop_at=8.8)
    cues = [Cue("whoosh", 0.3), Cue("impact", 3.6, 2.0), Cue("sting", 8.8), Cue(sfx.render("pop", 9), 5.0, -3.0)]
    res = mix(vpath, bed, cues, OUT / "mix.wav", dur)
    assert res.path.is_file()
    assert abs(res.lufs + 14.0) <= 1.0, res
    assert res.true_peak <= -1.0, res
    lufs2, tp2 = measure_loudness(res.path)
    assert abs(lufs2 - res.lufs) < 0.05 and abs(tp2 - res.true_peak) < 0.05
    out = decode_audio(res.path)
    assert abs(len(out) / SR - dur) < 0.01, len(out) / SR


def test_sentence_spans_alignment() -> None:
    words = [Word("Hello", 0.1, 0.4), Word("world", 0.45, 0.8), Word("It's", 1.2, 1.4), Word("well", 1.4, 1.6),
             Word("known", 1.6, 1.9), Word("1990", 2.0, 2.6)]
    spans = sentence_spans(words, ["Hello, world!", "It's well-known: 1990."])
    assert spans == [(0.1, 0.8), (1.2, 2.6)], spans
    try:
        sentence_spans(words[:2], ["Hello world.", "Missing."])
    except ValueError as e:
        assert "sentence 1" in str(e)
    else:
        raise AssertionError("unmatched sentence accepted")


def test_envelope_length_and_range() -> None:
    n = int(2.5 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 220 * t) * (t > 1.0) * 0.5
    p = write_wav(OUT / "tone.wav", x)
    env = rms_envelope(p, 30)
    assert len(env) == 75
    assert all(0.0 <= v <= 1.0 for v in env) and max(env) == 1.0
    assert env[10] == 0.0 and env[50] > 0.9


def test_mux_audio_into_video() -> None:
    vid = OUT / "blank.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=white:s=320x180:d=3:r=30",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(vid)], check=True, timeout=60)
    aud = write_wav(OUT / "mux_audio.wav", sfx.render("wind", 1, 2.0))
    out = mux(vid, aud, OUT / "muxed.mp4")
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)],
                           capture_output=True, check=True, timeout=30)
    info = json.loads(probe.stdout.decode("utf-8"))
    kinds = sorted(s["codec_type"] for s in info["streams"])
    assert kinds == ["audio", "video"], kinds
    aac = next(s for s in info["streams"] if s["codec_type"] == "audio")
    assert aac["codec_name"] == "aac"
    assert float(info["format"]["duration"]) < 2.3  # -shortest: audio (2 s) bounds the output


def _network_ok() -> bool:
    try:
        with socket.create_connection(("speech.platform.bing.com", 443), timeout=4):
            return True
    except OSError:
        return False


def test_voice_edge_tts_word_timings() -> None:
    if not _network_ok():
        print("skip test_voice_edge_tts_word_timings: no network to speech.platform.bing.com")
        return
    text = "Stick figures can move. Every frame comes from code."
    try:
        res = synthesize(text, OUT / "voice.wav", cache_dir=OUT / "tts_cache")
    except VoiceUnavailableError as e:
        print(f"skip test_voice_edge_tts_word_timings: {e}")
        return
    assert res.duration > 1.0 and len(res.words) >= 8, res
    starts = [w.start for w in res.words]
    assert starts == sorted(starts) and all(w.end >= w.start for w in res.words)
    assert all(res.words[i].end <= res.words[i + 1].start + 0.05 for i in range(len(res.words) - 1))
    assert res.words[0].start < 0.6 and res.words[-1].end > res.duration - 1.0, (res.words[-1], res.duration)
    spans = sentence_spans(res.words, ["Stick figures can move.", "Every frame comes from code."])
    assert spans[0][1] <= spans[1][0]
    again = synthesize(text, OUT / "voice2.wav", cache_dir=OUT / "tts_cache")
    assert again.cached and again.words == res.words
    env = rms_envelope(res.wav_path, 30)
    assert len(env) == round(res.duration * 30)
    assert max(env) == 1.0


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
