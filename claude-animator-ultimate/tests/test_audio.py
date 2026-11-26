"""B5: audio (synth SFX, procedural music, edge-tts voice, voice bus, ducked mix + mastering, mux, previews).

Run: python -X utf8 tests/test_audio.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import socket
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import numpy as np  # noqa: E402
from scipy.io import wavfile  # noqa: E402
from scipy.signal import welch  # noqa: E402

from stickstudio import actions, foley, music, sfx  # noqa: E402
import stickstudio.mix as mix_mod  # noqa: E402
from stickstudio.mix import (Cue, audio_report, decode_audio, duck_gain, gated_rms, master_loudness,  # noqa: E402
                             measure_loudness, mix, mux, true_peak_limit, voice_bus, write_wav)
from stickstudio.sfx import SR  # noqa: E402
import stickstudio.voice as voice_mod  # noqa: E402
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


NEW_SFX = ("boing", "slide_whistle_up", "slide_whistle_down", "cartoon_run", "zip", "swoosh_soft", "pop_soft", "bubble",
           "tick_tock", "record_scratch", "crowd_laugh_small", "crowd_gasp", "cash", "page_turn", "door_creak",
           "glass_crack", "metal_stress_creak", "water_splash_big", "air_hiss", "cloth_swish", "body_fall")
NOISY_SFX = ("whoosh", "swish", "swoosh_soft", "wind", "water", "page_turn", "air_hiss", "crowd_murmur",
             "crowd_laugh_small", "crowd_gasp", "cloth_swish", "dust_puff", "splash", "water_splash_big", "scrape",
             "fire_crackle", "footstep_grass", "footstep_water", "crash", "record_scratch", "zip", "rise")


def _band_share(x: np.ndarray, lo: float, hi: float) -> float:
    f, p = welch(np.asarray(x, dtype=np.float64), SR, nperseg=4096)
    return float(p[(f >= lo) & (f < hi)].sum() / p.sum())


def test_cartoon_sfx_variation_and_spectra() -> None:
    assert set(NEW_SFX) <= set(sfx.REGISTRY) and len(sfx.REGISTRY) >= 55
    for name in NEW_SFX:
        a, b = sfx.render(name, 1), sfx.render(name, 2)
        assert not np.array_equal(a[: min(len(a), len(b))], b[: min(len(a), len(b))]), f"{name}: seed has no effect"
    for name in sfx.REGISTRY:
        r = audio_report(sfx.render(name, 5))
        assert r["clipped"] == 0 and r["true_peak_db"] <= 0.5, (name, r)
        assert r["hf_share"] < 0.55, (name, r["hf_share"])  # no fizz-dominated sounds
    for name in NOISY_SFX:  # noise-based sounds: no resonant 1/3-octave bump (tonal ones ring on purpose)
        assert audio_report(sfx.render(name, 5))["resonance_db"] < 6.0, name
    for name in ("impact", "thunk", "body_fall", "footstep", "low_hit"):  # lows must survive phone speakers
        assert _band_share(sfx.render(name, 5), 100, 5000) > 0.15, name


def test_music_harmony_tempo_map_and_stingers() -> None:
    for mood in music.MOODS:
        c = music._Ctx(music.MOODS[mood], music.MOODS[mood].tempo, 8, np.random.default_rng(0), np.zeros((10, 2)), 10)
        vs = c.voicings(50, 70, 4)
        for bar, v in enumerate(vs):
            assert {m % 12 for m in v} <= {m % 12 for m in c.chord(bar, 0)}, (mood, bar, v)
        moves = [sum(abs(a - b) for a, b in zip(vs[i], vs[(i + 1) % 8])) / 4 for i in range(8)]
        assert max(moves) <= 3.0, (mood, moves)  # smooth voice leading, including the loop wrap
        st = music.render_loop(mood, seed=3, bars=4, stereo=True)
        mono = music.render_loop(mood, seed=3, bars=4)
        assert st.shape == (len(mono), 2) and 0.5 <= float(np.corrcoef(st[:, 0], st[:, 1])[0, 1]) <= 0.97, mood
    bt = music.beat_times("curious", None, 3.0)
    assert len(bt) == 5 and abs(bt[1] - 0.6) < 1e-12, bt  # 100 BPM
    assert music.beat_times("curious", 120, 2.0, every=4.0) == [0.0]
    assert abs(music.snap_to_beat(3.1, "curious") - 3.0) < 1e-12
    assert abs(music.snap_to_beat(1.0, "upbeat", every=0.5) - 30 / 118 * 4) < 1e-12
    plain = music.render("curious", 6.0, seed=1, stereo=True).astype(np.float64)
    hit = music.render("curious", 6.0, seed=1, stereo=True, stingers=[3.1]).astype(np.float64)
    diff = np.abs(hit - plain).mean(axis=1)
    onset = int(np.argmax(diff > 0.05 * diff.max()))
    assert abs(onset / SR - 3.0) < 0.005, onset / SR  # on the beat, not at 3.1
    for bad in (lambda: music.beat_times("curious", None, 0.0), lambda: music.snap_to_beat(-1.0, "curious"),
                lambda: music.render("curious", 4.0, stingers=[9.0]), lambda: music.render_loop("curious", tempo=10)):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("bad music argument accepted")


def _sibilant_voice(secs: float = 3.0) -> np.ndarray:
    """Vowel buzz with three loud 's' noise bursts (6-10 kHz)."""
    n = int(secs * SR)
    t = np.arange(n) / SR
    x = sum((np.sin(2 * np.pi * 150 * k * t) / k for k in range(1, 25)), np.zeros(n)) * 0.2
    x *= 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 2 * t))
    rng = np.random.default_rng(1)
    for a in (0.5, 1.4, 2.3):
        i0, m = int(a * SR), int(0.15 * SR)
        x[i0:i0 + m] = sfx.bp(rng.standard_normal(m), 6000, 10000) * 0.5 * sfx.ar(m, 0.01, 0.01)
    return x


def test_voice_bus_deesses_and_compresses() -> None:
    x = _sibilant_voice()
    s_mask = np.zeros(len(x), dtype=bool)
    for a in (0.5, 1.4, 2.3):
        s_mask[int((a + 0.02) * SR):int((a + 0.13) * SR)] = True
    for studio in ([False, True] if mix_mod.pb is not None else [False]):
        y = voice_bus(x, studio=studio)
        assert abs(20 * np.log10(gated_rms(y) / 0.1)) < 0.1  # normalised to -20 dBFS gated
        rel_x = np.sqrt(np.mean(x[s_mask] ** 2)) / np.sqrt(np.mean(x[~s_mask] ** 2))
        rel_y = np.sqrt(np.mean(y[s_mask] ** 2)) / np.sqrt(np.mean(y[~s_mask] ** 2))
        assert 20 * np.log10(rel_y / rel_x) < -3.0, (studio, rel_x, rel_y)  # sibilants tamed vs vowels
        assert np.all(np.isfinite(y)) and float(np.max(np.abs(y))) < 1.0


def test_true_peak_limiter_and_loudness() -> None:
    n = 4 * SR
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (SR / 4) * t + np.pi / 4) * 2.0  # samples at 0.707x the true (inter-sample) peak
    x += np.sin(2 * np.pi * 200 * t) * 0.5
    y = true_peak_limit(np.stack([x, x * 0.8], axis=1), -1.0)
    assert audio_report(y)["true_peak_db"] <= -0.99, audio_report(y)
    music_bed = music.render("upbeat", 10.0, seed=2, stereo=True).astype(np.float64) * 4
    if mix_mod.pyln is not None:
        out, lufs = master_loudness(music_bed, -14.0, -1.2)
        assert abs(lufs + 14.0) < 0.06 and audio_report(out)["true_peak_db"] <= -1.19, (lufs, audio_report(out))


def test_mix_keeps_music_9db_under_voice() -> None:
    dur = 10.0
    vpath = write_wav(OUT / "sep_voice.wav", _fake_voice(dur, [(0.5, 4.0), (5.0, 9.0)]))
    bed = music.render("epic", dur, seed=4, stereo=True)
    cues = [Cue("footstep_stone", 1.0, -9.0, 1, None, -0.6), Cue("boing", 4.3, 0.0, 2, None, 0.5)]
    res = mix(vpath, bed, cues, OUT / "sep_mix.wav", dur)
    assert res.voice_music_db is not None and res.voice_music_db >= 9.0, res
    assert abs(res.lufs + 14.0) <= 0.5 and res.true_peak <= -1.0, res
    st, _ = sf_read(res.path)
    assert st.ndim == 2 and st.shape[1] == 2
    i0 = int(4.3 * SR)
    seg = st[i0:i0 + SR // 4]  # boing panned right: right channel louder
    assert np.sqrt(np.mean(seg[:, 1] ** 2)) > np.sqrt(np.mean(seg[:, 0] ** 2))


def _fake_synth(calls: list[str]):  # type: ignore[no-untyped-def]
    def synth(text: str, out_path: Path, voice: str = "", rate: str = "+0%", **_: object) -> voice_mod.VoiceResult:
        calls.append(rate)
        span = 10.0 / (1 + int(rate.rstrip("%")) / 100)
        n = 20
        words = [Word(f"w{i}", 0.1 + span * i / n, 0.1 + span * (i + 0.8) / n) for i in range(n)]
        return voice_mod.VoiceResult(Path(out_path), words, span + 0.3, True)
    return synth


def test_fit_rate_picks_slowest_fitting_rate() -> None:
    real = voice_mod.synthesize
    calls: list[str] = []
    voice_mod.synthesize = _fake_synth(calls)  # type: ignore[assignment]
    try:
        text = " ".join(f"word{i}" for i in range(20)) + "."
        fit = voice_mod.fit_rate(text, 9.3, cache_dir=OUT / "fit_cache")
        assert fit.rate == "+7%", (fit, calls)  # spoken span 9.9 s / 1.07 = 9.25 s fits, +6% = 9.34 s does not
        assert len(calls) <= 6, calls
        assert voice_mod.fit_rate(text, 12.0, cache_dir=OUT / "fit_cache").rate == "+0%"  # never slower than the voice's own pace
        try:
            voice_mod.fit_rate(text, 7.0, cache_dir=OUT / "fit_cache")
        except voice_mod.VoiceFitError as e:
            assert e.words_to_cut == 4 and e.rate == "+15%" and "cut about 4 of 20 words" in str(e), e
        else:
            raise AssertionError("over-long narration accepted")
    finally:
        voice_mod.synthesize = real  # type: ignore[assignment]


def test_sentence_pauses_shift_words() -> None:
    n = int(3.0 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 220 * t) * 0.3 * (((t > 0.1) & (t < 1.2)) | ((t > 1.3) & (t < 2.8)))
    wav = write_wav(OUT / "pause_src.wav", x)
    words = [Word("One", 0.1, 0.6), Word("two.", 0.7, 1.2), Word("Three", 1.3, 2.0), Word("four.", 2.1, 2.8)]
    res = voice_mod.VoiceResult(wav, words, 3.0, True)
    out = voice_mod.add_sentence_pauses(res, ["One two.", "Three four."], 0.5, OUT / "pause_out.wav")
    assert abs(out.duration - 3.4) < 1e-3, out.duration  # 0.1 s gap stretched to 0.5 s
    assert out.words[:2] == words[:2] and abs(out.words[2].start - 1.7) < 1e-9 and abs(out.words[3].end - 3.2) < 1e-9
    y = decode_audio(out.wav_path)
    assert abs(len(y) / SR - 3.4) < 1e-3 and float(np.max(np.abs(y[int(1.3 * SR):int(1.6 * SR)]))) < 1e-4


PREVIEW = Path(__file__).resolve().parent / "_out" / "audio_preview"
PREVIEW_TEXT = ("A farmer bets 300 cows that his scarecrow can win the county fair. Everyone laughs at him. "
                "You see, the scarecrow is a robot.")


def test_render_listenable_previews() -> None:
    """Writes tests/_out/audio_preview/*.wav + report.json and checks levels/spectra numerically."""
    PREVIEW.mkdir(parents=True, exist_ok=True)
    report: dict[str, dict[str, float]] = {}
    for mood in music.MOODS:
        bed = music.render(mood, 12.0, seed=7, stereo=True)
        write_wav(PREVIEW / f"music_{mood}.wav", bed)
        r = audio_report(bed)
        r["sub120_share"] = _band_share(bed.mean(axis=1), 0, 120)
        r["mid250_2k_share"] = _band_share(bed.mean(axis=1), 250, 2000)
        report[f"music_{mood}"] = r
        assert r["clipped"] == 0 and r["dc"] < 1e-3 and r["true_peak_db"] <= -2.5, (mood, r)
        # tonal beds: one melody note can fill a 1/3 octave (worst of 50 seed renders: 6.7 dB); a resonance is > 8
        assert r["resonance_db"] < 8.0 and 0.5 <= r["lr_corr"] <= 0.95, (mood, r)
        assert r["sub120_share"] < 0.7 and r["mid250_2k_share"] > 0.15, (mood, r)
    names = [k for k in sfx.REGISTRY if k not in ("boom", "twist")]
    clips = [sfx.render(k, 11) for k in names]
    reel = np.zeros(sum(len(c) + int(0.4 * SR) for c in clips))
    pos, index = 0, {}
    for k, c in zip(names, clips):
        index[k] = round(pos / SR, 3)
        sfx.place(reel, c.astype(np.float64) * 0.5, pos)
        pos += len(c) + int(0.4 * SR)
    write_wav(PREVIEW / "sfx_reel.wav", reel)
    (PREVIEW / "sfx_reel_index.json").write_text(json.dumps(index, indent=1), "utf-8")
    report["sfx_reel"] = audio_report(reel)
    assert report["sfx_reel"]["clipped"] == 0

    # full mix: fitted narration (real edge-tts when online), music stop + drone + stinger at the twist, sfx, foley
    vwav, words = OUT / "preview_voice_fake.wav", None
    if _network_ok():
        try:
            fit = voice_mod.fit_rate(PREVIEW_TEXT, 9.6, sentence_pause=0.4, out_path=PREVIEW / "voice_fitted.wav",
                                     cache_dir=OUT / "tts_cache")
            vwav, words = fit.result.wav_path, fit.result.words
            report["voice_fit"] = {"rate_pct": float(fit.rate.rstrip("%")), "span_s": fit.span}
        except VoiceUnavailableError as e:
            print(f"preview: fake voice ({e})")
    if words is None:
        write_wav(vwav, _fake_voice(10.0, [(0.3, 4.2), (4.7, 6.3), (6.9, 9.6)]))
        words = [Word("A", 0.3, 0.5), Word("laughs.", 4.7, 6.3), Word("You", 6.9, 7.1), Word("robot.", 9.0, 9.6)]
    twist = music.snap_to_beat(next(w.start for w in words if w.text.strip(",.").lower() == "you"), "curious")
    dur = math.ceil(words[-1].end + 1.6)
    bed = music.render("curious", dur, seed=7, stereo=True, stop_at=twist, stingers=[twist])
    walk_n = int(2.4 * 30)
    walk_lift = []
    for k in range(walk_n):
        m = actions.gait(k / 30, 0.9, "walk")
        walk_lift.append([max(0.0, -m.ik[leg][1] - m.pose["y"]) for leg in ("leg_f", "leg_b")])  # type: ignore[index]
    tracks = [{"id": "farmer", "x": [0.2 + 0.6 * k / walk_n for k in range(walk_n)], "lift": walk_lift}]
    cues = [Cue("swoosh_soft", 0.05), Cue("cash", 1.6, -3.0, 3, None, 0.3), Cue("crowd_laugh_small", 4.6, -2.0),
            Cue("record_scratch", max(0.0, twist - 0.45), -1.0), Cue("boing", words[-1].end + 0.2, -2.0, 5, None, -0.3)]
    cues += foley.foley_cues(tracks, 30, "grass", start=0.4)
    res = mix(vwav, bed, cues, PREVIEW / "full_mix.wav", dur)
    st, _ = sf_read(res.path)
    r = audio_report(st)
    r.update({"lufs": res.lufs, "true_peak_dbtp": res.true_peak, "voice_music_db": float(res.voice_music_db or 0.0)})
    report["full_mix"] = r
    (PREVIEW / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
    assert abs(res.lufs + 14.0) <= 0.5 and res.true_peak <= -1.0, res
    assert res.voice_music_db is not None and res.voice_music_db >= 9.0, res
    assert r["clipped"] == 0 and r["dc"] < 1e-3, r

def sf_read(path: Path) -> tuple[np.ndarray, int]:
    """WAV -> float64 in [-1, 1] (16/24/32-bit PCM or float)."""
    sr, a = wavfile.read(str(path))
    scale = {np.dtype("int16"): 2 ** 15, np.dtype("int32"): 2 ** 31}.get(a.dtype, 1)
    return a.astype(np.float64) / scale, sr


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
