"""Final audio mix: narration bus + ducked music bed + panned SFX/foley -> two-pass loudnorm (-14 LUFS, -1 dBTP).

The narration runs through a voice bus first (80 Hz high-pass, -1.5 dB box cut at 250 Hz, +2.5 dB presence
at 3.5 kHz, 3:1 compressor, zero-phase split-band de-esser over 5 kHz, gentle peak limiter). Compressor and
limiter are pedalboard's (JUCE) when it is installed, numpy equivalents otherwise. Levels are set relative to the
processed voice's gated RMS: music sits ``music_under_db`` under the voice while it speaks (sidechain ducking
with look-ahead, hold, attack and release) and lifts in pauses; each SFX lands at ``sfx_rel_db`` (default
-6 dB = 50 %) of voice level with its peak capped at 0.7x the voice peak, panned by ``Cue.pan``. The bus is
stereo (voice centred, music mono or stereo). Mastering: pyloudnorm (BS.1770) sets the integrated loudness and a
look-ahead true-peak limiter (4x oversampled) holds the ceiling; without pyloudnorm, ffmpeg's two-pass loudnorm
does it. ffmpeg verifies the result (ebur128) and muxes, always under a timeout. ``MixResult.voice_music_db``
is the measured voice-over-music gap inside speech windows.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, minimum_filter1d
from scipy.signal import butter, lfilter, resample_poly, sosfilt, sosfiltfilt, welch

from . import sfx
from .music import peq
from .sfx import SR

try:  # optional studio DSP (Spotify pedalboard / JUCE); numpy fallbacks below
    import pedalboard as pb
except ImportError:  # pragma: no cover - depends on the environment
    pb = None
try:  # optional BS.1770 meter; ffmpeg loudnorm fallback below
    import pyloudnorm as pyln
except ImportError:  # pragma: no cover
    pyln = None

Arr = np.ndarray
HOP = 480  # 10 ms analysis hop
WIN = 2400  # 50 ms RMS window


class AudioToolError(RuntimeError):
    """ffmpeg/ffprobe failed, timed out or is missing."""


@dataclass(frozen=True)
class Cue:
    sound: str | Arr  # sfx registry name or a mono 48 kHz signal
    t: float  # start time, seconds
    gain_db: float = 0.0  # relative to the automatic SFX level
    seed: int = 0
    dur: float | None = None
    pan: float = 0.0  # -1 left .. +1 right (constant power)


@dataclass(frozen=True)
class MixResult:
    path: Path
    lufs: float
    true_peak: float
    voice_music_db: float | None = None  # voice gated RMS over music RMS in speech windows (pre-loudnorm)


def run_tool(cmd: list[str], timeout: float, what: str) -> subprocess.CompletedProcess[bytes]:
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
    except FileNotFoundError as e:
        raise AudioToolError(f"{what}: {cmd[0]} not found on PATH") from e
    except subprocess.TimeoutExpired as e:
        raise AudioToolError(f"{what}: timed out after {timeout:.0f}s") from e
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", errors="replace")[-1500:]
        raise AudioToolError(f"{what}: {cmd[0]} exited {proc.returncode}: {tail}")
    return proc


def decode_audio(path: str | Path, timeout: float = 120.0) -> Arr:
    """Decode any audio file to 48 kHz mono float32 via ffmpeg."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"audio file not found: {p}")
    proc = run_tool(["ffmpeg", "-v", "error", "-nostdin", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                    timeout, f"decode {p.name}")
    x = np.frombuffer(proc.stdout, dtype="<f4").astype(np.float32)
    if x.size == 0:
        raise AudioToolError(f"decode {p.name}: no audio samples")
    return x


def write_wav(path: str | Path, x: Arr) -> Path:
    """48 kHz float32 WAV; ``x`` is (n,) mono or (n, 2) stereo."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(p), SR, np.asarray(x, dtype=np.float32))
    return p


def _power(x: Arr) -> Arr:
    """Per-sample signal whose square is the mean channel power (stereo -> one level track)."""
    a = np.asarray(x, dtype=np.float64)
    return np.sqrt(np.mean(a ** 2, axis=1)) if a.ndim == 2 else a


def block_rms(x: Arr, win: int = WIN, hop: int = HOP) -> Arr:
    """RMS over a ``win`` window every ``hop`` samples (block k centred on sample k*hop + hop/2)."""
    x = _power(x)
    nb = max(1, math.ceil(len(x) / hop))
    c = np.concatenate([[0.0], np.cumsum(x ** 2)])
    centres = np.arange(nb) * hop + hop // 2
    lo = np.clip(centres - win // 2, 0, len(x))
    hi = np.clip(centres + win // 2, 0, len(x))
    return np.sqrt((c[hi] - c[lo]) / np.maximum(hi - lo, 1))


def gated_rms(x: Arr) -> float:
    """BS.1770-style gated RMS: drop blocks under -70 dBFS, then under (ungated mean - 20 dB). 0 if silent."""
    r = block_rms(x)
    r = r[r > 10 ** (-70 / 20)]
    if r.size == 0:
        return 0.0
    rel = np.sqrt(np.mean(r ** 2)) * 0.1
    r = r[r > rel]
    return float(np.sqrt(np.mean(r ** 2)))


def speech_blocks(voice: Arr) -> Arr:
    """Boolean per analysis block: voice within 20 dB of its gated RMS (the speech windows)."""
    level = gated_rms(voice)
    r = block_rms(voice)
    return (r > level * 0.1) if level > 0 else np.zeros(len(r), dtype=bool)


def voice_music_gap_db(voice: Arr, music: Arr) -> float:
    """Voice RMS over music RMS inside speech windows (dB); inf when there is no music there."""
    act = speech_blocks(voice)
    if not act.any():
        raise ValueError("voice has no speech windows")
    if len(music) != len(voice):
        raise ValueError(f"voice ({len(voice)}) and music ({len(music)}) must have the same length")
    rv, rm = block_rms(voice)[act], block_rms(music)[act]
    m = float(np.sqrt(np.mean(rm ** 2)))
    return math.inf if m <= 0 else 20 * math.log10(float(np.sqrt(np.mean(rv ** 2))) / m)


def duck_gain(voice: Arr, depth_db: float = 5.0, attack: float = 0.03, release: float = 0.4,
              hold: float = 0.3, lookahead: float = 0.05) -> Arr:
    """Per-sample music gain: 1.0 in voice pauses, 10^(-depth_db/20) while the voice speaks.

    Voice activity = blocks within 20 dB of the voice's gated RMS, held for ``hold`` after speech so word gaps
    do not pump; the curve is shifted ``lookahead`` earlier so the duck lands before the onset."""
    n = len(voice)
    active = speech_blocks(voice)
    hold_b = max(1, int(hold * SR / HOP))
    # causal hold: block i stays active if any of the previous hold_b blocks was active
    active = maximum_filter1d(active.astype(np.float64), size=hold_b + 1, origin=hold_b // 2) > 0.5
    shift = int(lookahead * SR / HOP)
    if shift:
        active = np.concatenate([active[shift:], np.repeat(active[-1:], shift)])
    low = 10 ** (-depth_db / 20)
    target = np.where(active, low, 1.0)
    a_c = math.exp(-HOP / (attack * SR))
    r_c = math.exp(-HOP / (release * SR))
    g = np.empty_like(target)
    cur = target[0]
    for i, tv in enumerate(target):
        coef = a_c if tv < cur else r_c
        cur = tv + (cur - tv) * coef
        g[i] = cur
    centres = np.arange(len(g)) * HOP + HOP / 2
    return np.interp(np.arange(n), centres, g)


# ---------------------------------------------------------------- narration bus

def _smooth_gain(target_db: Arr, hop: int, attack: float, release: float) -> Arr:
    """One-pole attack/release on a per-block gain-reduction curve (dB, <= 0)."""
    a_c, r_c = math.exp(-hop / (attack * SR)), math.exp(-hop / (release * SR))
    out = np.empty_like(target_db)
    cur = 0.0
    for i, tv in enumerate(target_db):
        cur = tv + (cur - tv) * (a_c if tv < cur else r_c)
        out[i] = cur
    return out


def _per_sample(curve: Arr, hop: int, n: int) -> Arr:
    return np.interp(np.arange(n), np.arange(len(curve)) * hop + hop / 2, curve)


def deess(x: Arr, split_hz: float = 5000.0, max_ratio: float = 0.3, max_cut_db: float = 9.0) -> Arr:
    """Split-band de-esser: where the band over ``split_hz`` exceeds ``max_ratio`` of the total RMS
    (sibilants), turn that band down (up to ``max_cut_db``). Below the split the signal is untouched."""
    hi = sosfiltfilt(butter(4, split_hz, "high", fs=SR, output="sos"), x)  # zero phase: x - hi is the exact low band
    hop, win = 120, 480  # 2.5 ms hop, 10 ms window
    ratio = block_rms(hi, win, hop) / (block_rms(x, win, hop) + 1e-9)
    cut = -np.clip(20 * np.log10(np.maximum(ratio, 1e-9) / max_ratio) * 1.5, 0.0, max_cut_db)
    g = 10 ** (_per_sample(_smooth_gain(cut, hop, 0.001, 0.04), hop, len(x)) / 20)
    return x - hi + hi * g


def compress(x: Arr, thresh_db: float = -6.0, ratio: float = 2.5, knee_db: float = 6.0,
             attack: float = 0.005, release: float = 0.09) -> Arr:
    """Soft-knee feed-forward compressor; threshold relative to the gated RMS; output keeps the gated RMS."""
    ref = gated_rms(x)
    if ref <= 0:
        return x
    hop, win = 120, 480
    lvl = 20 * np.log10(block_rms(x, win, hop) / ref + 1e-9) - thresh_db
    over = np.where(lvl > knee_db / 2, lvl, np.where(lvl > -knee_db / 2, (lvl + knee_db / 2) ** 2 / (2 * knee_db), 0))
    gr = -over * (1 - 1 / ratio)
    y = x * 10 ** (_per_sample(_smooth_gain(gr, hop, attack, release), hop, len(x)) / 20)
    return y * (ref / (gated_rms(y) + 1e-12))


VOICE_EQ: tuple[tuple[float, float, float], ...] = ((250.0, -1.5, 1.0), (3500.0, 2.5, 1.0))


def voice_bus(x: Arr, studio: bool | None = None) -> Arr:
    """Narration chain: 80 Hz high-pass, box cut + presence EQ, light 3:1 compression, de-ess (after the
    compressor, so it also catches the presence boost and make-up gain), gentle peak limiter at +11 dB over
    the gated RMS. ``studio``: use pedalboard (None = when installed). Output gated RMS = -20 dBFS."""
    y = sosfilt(butter(2, 80.0, "high", fs=SR, output="sos"), np.asarray(x, dtype=np.float64))
    for f0, gdb, q in VOICE_EQ:
        y = lfilter(*peq(f0, gdb, q), y)
    ref = gated_rms(y)
    if ref <= 0:
        return y
    y *= 0.1 / ref  # gated RMS -20 dBFS: thresholds below are absolute
    use_pb = pb is not None if studio is None else studio
    if use_pb:
        if pb is None:
            raise RuntimeError("voice_bus(studio=True) needs pedalboard (pip install pedalboard)")
        # JUCE compressor detects peaks: -18 dBFS = 2 dB over the RMS reference -> ~1 dB median, ~5 dB on loud words
        comp = pb.Pedalboard([pb.Compressor(threshold_db=-18.0, ratio=3.0, attack_ms=5.0, release_ms=90.0)])
        y = deess(comp(y.astype(np.float32)[None, :], SR)[0].astype(np.float64))
        lim_db = -9.0  # JUCE's limiter adds make-up gain to 0 dBFS: undo it so it only catches peaks
        y = pb.Limiter(threshold_db=lim_db, release_ms=60.0)(y.astype(np.float32)[None, :], SR)[0] * 10 ** (lim_db / 20)
        y = y.astype(np.float64)
    else:
        y = deess(compress(y, thresh_db=-4.0, ratio=3.0))
        y = true_peak_limit(y, -9.0, oversample=1)
    return y * (0.1 / (gated_rms(y) + 1e-12))


def looks_like_music(x: Arr) -> bool:
    """True for a music bed rather than narration: under 12 % of blocks are pauses (speech measures 20-35 %),
    or over 12 % of the power sits under 100 Hz."""
    a = _power(x)
    if len(a) < 4096:
        return False
    level = gated_rms(a)
    if level <= 0:
        return False
    if float(np.mean(block_rms(a) < level * 0.1)) < 0.12:
        return True
    f, p = welch(a, SR, nperseg=4096)
    return float(p[f < 100].sum()) / float(p.sum()) > 0.12


# ---------------------------------------------------------------- analysis

def audio_report(x: Arr) -> dict[str, float]:
    """Level/spectrum facts for QA: peak and 4x-oversampled true peak (dBFS), DC, clipped samples,
    crest (dB), spectral centroid, share of power over 8 kHz, strongest narrow peak in 1-8 kHz above its
    1/3-octave median (tonality: high for tonal sounds), the largest 1/3-octave band bump in 1.6-8 kHz over the
    mean of its neighbours (harsh-resonance check), stereo L/R correlation (1.0 for mono)."""
    a = np.asarray(x, dtype=np.float64)
    if a.size == 0 or not np.all(np.isfinite(a)):
        raise ValueError("audio_report: empty or non-finite signal")
    mono = a.mean(axis=1) if a.ndim == 2 else a
    peak = float(np.max(np.abs(a)))
    tp = float(np.max(np.abs(resample_poly(a, 4, 1, axis=0))))
    rms = float(np.sqrt(np.mean(a ** 2)))
    f, p = welch(mono, SR, nperseg=min(8192, len(mono)))
    p = np.maximum(p, 1e-20)
    db = 10 * np.log10(p)
    df = f[1] - f[0]
    band = np.nonzero((f >= 1000) & (f <= 8000))[0]
    prom = max(db[i] - float(np.median(db[int(f[i] / 2 ** (1 / 6) / df):int(f[i] * 2 ** (1 / 6) / df) + 1]))
               for i in band) if band.size else 0.0
    centres = 1000 * 2 ** (np.arange(-1, 13) / 3)  # 794 Hz .. 10 kHz
    lv = np.array([10 * np.log10(p[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() + 1e-30) for c in centres])
    bump = max(lv[i] - (lv[i - 1] + lv[i + 1]) / 2 for i in range(1, len(centres) - 1) if 1600 <= centres[i] <= 8000)
    corr = float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]) if a.ndim == 2 and a.std() > 0 else 1.0
    return {
        "peak_db": 20 * math.log10(peak + 1e-12), "true_peak_db": 20 * math.log10(tp + 1e-12),
        "dc": float(np.max(np.abs(a.mean(axis=0)))), "clipped": float(np.sum(np.abs(a) >= 0.999)),
        "crest_db": 20 * math.log10((peak + 1e-12) / (rms + 1e-12)),
        "centroid_hz": float((f * p).sum() / p.sum()), "hf_share": float(p[f > 8000].sum() / p.sum()),
        "peak_prominence_db": float(prom), "resonance_db": float(bump), "lr_corr": corr,
    }


def true_peak_limit(x: Arr, ceiling_db: float = -1.0, lookahead: float = 0.0015, release: float = 0.06,
                    oversample: int = 4) -> Arr:
    """Look-ahead limiter: gain reaches its target before each (oversampled, i.e. true) peak, releases
    exponentially; the output never exceeds ``ceiling_db`` at ``oversample``x. (n,) or (n, ch)."""
    a = np.asarray(x, dtype=np.float64)
    st = a if a.ndim == 2 else a[:, None]
    n = len(st)
    ceil_ = 10 ** (ceiling_db / 20)
    pk = _true_peaks(st, oversample)
    need = np.minimum(1.0, ceil_ / np.maximum(pk, 1e-12))
    blk = 16  # control rate: 1 value per 16 samples (0.33 ms)
    nb = math.ceil(n / blk)
    need_b = np.pad(need, (0, nb * blk - n), constant_values=1.0).reshape(nb, blk).min(axis=1)
    la = max(1, round(lookahead * SR / blk))
    h = minimum_filter1d(need_b, size=2 * la + 1, mode="nearest")  # min over [j-la, j+la]
    c = np.concatenate([[0.0], np.cumsum(h)])
    j = np.arange(nb)
    lo = np.maximum(j - la, 0)
    # causal box mean of h over [j-la, j]: each of those windows contains block j, so s_[j] <= need_b[j],
    # and the gain ramps down over la blocks ahead of a peak instead of jumping
    s_ = (c[j + 1] - c[lo]) / (j + 1 - lo)
    r_c = math.exp(-blk / (release * SR))
    g = np.empty(nb)
    cur = 1.0
    for i, v in enumerate(s_):
        cur = v if v < cur else v + (cur - v) * r_c  # instant (already ramped) attack, exponential release
        g[i] = cur
    step = np.repeat(g, blk)[:n]
    gain = np.minimum(np.interp(np.arange(n), np.arange(nb) * blk + blk / 2, g), step)  # smooth, never above g
    y = st * gain[:, None]
    over = float(np.max(_true_peaks(y, oversample))) if n else 0.0
    if over > ceil_:  # interpolation residue between control points: trim the last fraction of a dB
        y *= ceil_ / over
    return y if a.ndim == 2 else y[:, 0]


TP_CHUNK = 1 << 20  # samples per oversampling block: long-form masters never hold a 4x copy of the whole film
TP_MARGIN = 256  # filter context on each side of a block (resample_poly's FIR is ~ 20 taps per phase)


def _true_peaks(st: Arr, oversample: int) -> Arr:
    """Per-sample peak of the ``oversample``x interpolated signal (max over channels), computed in blocks."""
    n = len(st)
    if oversample <= 1:
        return np.abs(st).max(axis=1)
    pk = np.empty(n)
    for a in range(0, n, TP_CHUNK):
        b = min(n, a + TP_CHUNK)
        lo, hi = max(0, a - TP_MARGIN), min(n, b + TP_MARGIN)
        up = np.abs(resample_poly(st[lo:hi], oversample, 1, axis=0)).max(axis=1)
        k0 = (a - lo) * oversample
        pk[a:b] = up[k0:k0 + (b - a) * oversample].reshape(b - a, oversample).max(axis=1)
    return pk


def master_loudness(bus: Arr, target_lufs: float = -14.0, ceiling_db: float = -1.0) -> tuple[Arr, float]:
    """Gain to ``target_lufs`` (pyloudnorm BS.1770 integrated) with the true-peak limiter in the loop
    (limiting lowers loudness, so the gain is refined up to 4 times). Returns (signal, measured LUFS)."""
    if pyln is None:
        raise RuntimeError("master_loudness needs pyloudnorm (pip install pyloudnorm)")
    meter = pyln.Meter(SR)
    x = np.asarray(bus, dtype=np.float64)
    lufs = float(meter.integrated_loudness(x))
    if not math.isfinite(lufs):
        raise ValueError("master_loudness: signal is silent")
    gain_db = target_lufs - lufs
    y = x
    for _ in range(4):
        y = true_peak_limit(x * 10 ** (gain_db / 20), ceiling_db)
        lufs = float(meter.integrated_loudness(y))
        if abs(lufs - target_lufs) < 0.05:
            break
        gain_db += target_lufs - lufs
    return y, lufs


def _fit(x: Arr, n: int) -> Arr:
    a = np.asarray(x, dtype=np.float64)
    out = np.zeros((n, *a.shape[1:]))
    m = min(n, len(a))
    out[:m] = a[:m]
    return out


def _as_signal(sound: str | Arr, seed: int, dur: float | None, what: str, stereo_ok: bool = False) -> Arr:
    if isinstance(sound, str):
        return sfx.render(sound, seed, dur).astype(np.float64)
    a = np.asarray(sound, dtype=np.float64)
    ok_shape = a.ndim == 1 or (stereo_ok and a.ndim == 2 and a.shape[1] == 2)
    if not ok_shape or a.size == 0 or not np.all(np.isfinite(a)):
        raise ValueError(f"{what}: expected finite non-empty 1-D{' or (n, 2)' if stereo_ok else ''} array, "
                         f"got shape {a.shape}")
    return a


def _pan(pan: float) -> tuple[float, float]:
    th = (min(1.0, max(-1.0, pan)) + 1) * math.pi / 4
    return math.cos(th) * math.sqrt(2), math.sin(th) * math.sqrt(2)


_JSON_RE = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)


def _channels(path: Path, timeout: float) -> int:
    proc = run_tool(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels",
                     "-of", "csv=p=0", str(path)], timeout, f"ffprobe {path.name}")
    try:
        return int(proc.stdout.decode("ascii", errors="replace").strip().splitlines()[0])
    except (ValueError, IndexError) as e:
        raise AudioToolError(f"ffprobe {path.name}: no channel count in {proc.stdout[:80]!r}") from e


def _stereo_af(path: Path, timeout: float) -> str:
    """Filter prefix that plays mono as dual-mono and leaves stereo as is."""
    return "pan=stereo|c0=c0|c1=c0," if _channels(path, timeout) == 1 else ""


def _loudnorm_measure(path: Path, target: float, tp: float, lra: float, timeout: float) -> dict[str, str]:
    af = f"{_stereo_af(path, timeout)}loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json"
    proc = run_tool(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-i", str(path), "-af", af, "-f", "null", "-"],
                    timeout, "loudnorm measure")
    m = _JSON_RE.findall(proc.stderr.decode("utf-8", errors="replace"))
    if not m:
        raise AudioToolError("loudnorm measure: no JSON in ffmpeg output")
    data: dict[str, str] = json.loads(m[-1])
    return data


def measure_loudness(path: str | Path, timeout: float = 300.0) -> tuple[float, float]:
    """(integrated LUFS, true peak dBTP) via ffmpeg ebur128 (mono is played as dual-mono)."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"audio file not found: {p}")
    proc = run_tool(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-i", str(p), "-af",
                     f"{_stereo_af(p, timeout)}ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
                    timeout, f"ebur128 {p.name}")
    err = proc.stderr.decode("utf-8", errors="replace")
    summary = err[err.rfind("Summary:"):] if "Summary:" in err else ""
    mi = re.search(r"I:\s*(-?[\d.]+|-inf)\s*LUFS", summary)
    mp = re.search(r"True peak:\s*Peak:\s*(-?[\d.]+|-inf)\s*dBFS", summary)
    if not (mi and mp):
        raise AudioToolError(f"ebur128 {p.name}: could not parse summary")
    return float(mi.group(1)), float(mp.group(1))


def premix(voice: Arr, music: Arr | None, sfx_cues: list[Cue], n: int, *, music_under_db: float = 10.0,
           duck_depth_db: float = 5.0, sfx_rel_db: float = -6.0, voice_fx: bool | None = None,
           what: str = "voice") -> tuple[Arr, float | None]:
    """Unmastered stereo bus (n, 2) of voice + ducked music + panned SFX, and the voice-over-music gap (dB).
    Levels are relative to this voice's gated RMS, so segments of one narration mix to the same levels."""
    voice = _fit(voice, n)
    if voice_fx is None:
        voice_fx = not looks_like_music(voice)
    if voice_fx:
        voice = voice_bus(voice)
    v_rms = gated_rms(voice)
    if v_rms <= 0:
        raise ValueError(f"voice track is silent: {what}")
    v_peak = float(np.max(np.abs(voice)))
    bus = np.repeat(voice[:, None], 2, axis=1)
    duration = n / SR

    gap: float | None = None
    if music is not None:
        m = _fit(_as_signal(music, 0, None, "music", stereo_ok=True), n)
        m = m if m.ndim == 2 else np.repeat(m[:, None], 2, axis=1)
        m_rms = gated_rms(m)
        if m_rms > 0:
            low = 10 ** (-duck_depth_db / 20)
            g_ducked = v_rms * 10 ** (-music_under_db / 20) / m_rms  # level while the voice speaks
            m = m * ((g_ducked / low) * duck_gain(voice, duck_depth_db))[:, None]
            bus += m
            gap = voice_music_gap_db(voice, m)

    for i, cue in enumerate(sfx_cues):
        if not (math.isfinite(cue.t) and 0 <= cue.t < duration):
            raise ValueError(f"sfx cue {i} ({cue.sound if isinstance(cue.sound, str) else 'array'}): "
                             f"t={cue.t} outside [0, {duration})")
        s = _as_signal(cue.sound, cue.seed, cue.dur, f"sfx cue {i}")
        s_rms = gated_rms(s)
        if s_rms <= 0:
            continue
        s = s * (v_rms * 10 ** ((sfx_rel_db + cue.gain_db) / 20) / s_rms)
        cap = 0.7 * v_peak
        pk = float(np.max(np.abs(s)))
        if pk > cap:
            s *= cap / pk
        start = round(cue.t * SR)
        for ch, g in enumerate(_pan(cue.pan)):
            sfx.place(bus[:, ch], s, start, g)
    return bus, gap


def master_to(bus: Arr, out_wav: str | Path, *, target_lufs: float = -14.0, true_peak_db: float = -1.0,
              gap: float | None = None, timeout: float = 300.0) -> MixResult:
    """One mastering pass over a whole bus (BS.1770 loudness + true-peak limiter) -> 48 kHz 24-bit WAV."""
    out = Path(out_wav)
    out.parent.mkdir(parents=True, exist_ok=True)
    if pyln is not None:
        y, _ = master_loudness(bus, target_lufs, true_peak_db - 0.2)  # 0.2 dB margin for the AAC encode
        with tempfile.TemporaryDirectory(prefix="stickmix_") as td:
            pre = write_wav(Path(td) / "master.wav", y)
            run_tool(["ffmpeg", "-y", "-hide_banner", "-nostdin", "-nostats", "-i", str(pre), "-c:a", "pcm_s24le",
                      str(out)], timeout, "write master")
        lufs, tp = measure_loudness(out, timeout)
        return MixResult(out, lufs, tp, gap)
    tp_target = true_peak_db - 0.5  # loudnorm's limiter overshoots slightly; aim under the ceiling
    with tempfile.TemporaryDirectory(prefix="stickmix_") as td:
        pre = write_wav(Path(td) / "premix.wav", bus / max(1.0, float(np.max(np.abs(bus)))))
        meas = _loudnorm_measure(pre, target_lufs, tp_target, 20.0, timeout)
        af = (f"loudnorm=I={target_lufs}:TP={tp_target}:LRA=20"
              f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:measured_LRA={meas['input_lra']}"
              f":measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:linear=true")
        run_tool(["ffmpeg", "-y", "-hide_banner", "-nostdin", "-nostats", "-i", str(pre), "-af", af,
                  "-ar", str(SR), "-c:a", "pcm_s24le", str(out)], timeout, "loudnorm apply")
    lufs, tp = measure_loudness(out, timeout)
    return MixResult(out, lufs, tp, gap)


def mix(voice_wav: str | Path, music: Arr | None, sfx_cues: list[Cue], out_wav: str | Path, duration: float, *,
        music_under_db: float = 10.0, duck_depth_db: float = 5.0, sfx_rel_db: float = -6.0,
        target_lufs: float = -14.0, true_peak_db: float = -1.0, voice_fx: bool | None = None,
        timeout: float = 300.0) -> MixResult:
    """Mix voice + music (mono or (n, 2)) + SFX into ``out_wav`` (48 kHz stereo 24-bit), loudness-normalised.

    ``voice_fx``: run the narration bus; None = auto (skipped when the 'voice' track is a music bed)."""
    if not (math.isfinite(duration) and duration > 0):
        raise ValueError(f"duration must be positive seconds, got {duration}")
    n = sfx.n_samples(duration)
    bus, gap = premix(decode_audio(voice_wav, timeout), music, sfx_cues, n, music_under_db=music_under_db,
                      duck_depth_db=duck_depth_db, sfx_rel_db=sfx_rel_db, voice_fx=voice_fx, what=str(voice_wav))
    return master_to(bus, out_wav, target_lufs=target_lufs, true_peak_db=true_peak_db, gap=gap, timeout=timeout)


def mux(video_path: str | Path, audio_wav: str | Path, out_mp4: str | Path, timeout: float = 600.0) -> Path:
    """Copy the video stream, encode audio to AAC 192k, stop at the shorter stream, faststart."""
    v, a, o = Path(video_path), Path(audio_wav), Path(out_mp4)
    for p in (v, a):
        if not p.is_file():
            raise FileNotFoundError(f"mux input not found: {p}")
    o.parent.mkdir(parents=True, exist_ok=True)
    run_tool(["ffmpeg", "-y", "-hide_banner", "-nostdin", "-i", str(v), "-i", str(a), "-map", "0:v:0", "-map", "1:a:0",
              "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-shortest", "-movflags", "+faststart",
              str(o)], timeout, f"mux {o.name}")
    return o
