"""Final audio mix: voice + ducked music bed + levelled SFX -> two-pass loudnorm (-14 LUFS, -1 dBTP).

Levels are set relative to the voice's gated RMS: music sits ``music_under_db`` under the voice
while it speaks (sidechain ducking with look-ahead, hold, attack and release) and lifts in pauses;
each SFX lands at ``sfx_rel_db`` (default -6 dB = 50 %) of voice level with its peak capped at
0.7x the voice peak. ffmpeg does loudness normalisation and muxing, always under a timeout.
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
from scipy.ndimage import maximum_filter1d

from . import sfx
from .sfx import SR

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


@dataclass(frozen=True)
class MixResult:
    path: Path
    lufs: float
    true_peak: float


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
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(p), SR, np.asarray(x, dtype=np.float32))
    return p


def block_rms(x: Arr) -> Arr:
    """RMS over a 50 ms window every 10 ms (block k centred on sample k*HOP + HOP/2)."""
    nb = max(1, math.ceil(len(x) / HOP))
    c = np.concatenate([[0.0], np.cumsum(np.asarray(x, dtype=np.float64) ** 2)])
    centres = np.arange(nb) * HOP + HOP // 2
    lo = np.clip(centres - WIN // 2, 0, len(x))
    hi = np.clip(centres + WIN // 2, 0, len(x))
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


def duck_gain(voice: Arr, depth_db: float = 5.0, attack: float = 0.03, release: float = 0.4,
              hold: float = 0.3, lookahead: float = 0.05) -> Arr:
    """Per-sample music gain: 1.0 in voice pauses, 10^(-depth_db/20) while the voice speaks.

    Voice activity = blocks within 20 dB of the voice's gated RMS, held for ``hold`` after speech so word gaps
    do not pump; the curve is shifted ``lookahead`` earlier so the duck lands before the onset."""
    n = len(voice)
    level = gated_rms(voice)
    r = block_rms(voice)
    active = (r > level * 0.1) if level > 0 else np.zeros(len(r), dtype=bool)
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


def _fit(x: Arr, n: int) -> Arr:
    out = np.zeros(n)
    m = min(n, len(x))
    out[:m] = x[:m]
    return out


def _as_signal(sound: str | Arr, seed: int, dur: float | None, what: str) -> Arr:
    if isinstance(sound, str):
        return sfx.render(sound, seed, dur).astype(np.float64)
    a = np.asarray(sound, dtype=np.float64)
    if a.ndim != 1 or a.size == 0 or not np.all(np.isfinite(a)):
        raise ValueError(f"{what}: expected finite non-empty 1-D array, got shape {a.shape}")
    return a


_JSON_RE = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)


def _loudnorm_measure(path: Path, target: float, tp: float, lra: float, timeout: float) -> dict[str, str]:
    af = f"pan=stereo|c0=c0|c1=c0,loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json"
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
                     "pan=stereo|c0=c0|c1=c0,ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
                    timeout, f"ebur128 {p.name}")
    err = proc.stderr.decode("utf-8", errors="replace")
    summary = err[err.rfind("Summary:"):] if "Summary:" in err else ""
    mi = re.search(r"I:\s*(-?[\d.]+|-inf)\s*LUFS", summary)
    mp = re.search(r"True peak:\s*Peak:\s*(-?[\d.]+|-inf)\s*dBFS", summary)
    if not (mi and mp):
        raise AudioToolError(f"ebur128 {p.name}: could not parse summary")
    return float(mi.group(1)), float(mp.group(1))


def mix(voice_wav: str | Path, music: Arr | None, sfx_cues: list[Cue], out_wav: str | Path, duration: float, *,
        music_under_db: float = 6.0, duck_depth_db: float = 5.0, sfx_rel_db: float = -6.0,
        target_lufs: float = -14.0, true_peak_db: float = -1.0, timeout: float = 300.0) -> MixResult:
    """Mix voice + music + SFX into ``out_wav`` (48 kHz stereo 24-bit), loudness-normalised."""
    if not (math.isfinite(duration) and duration > 0):
        raise ValueError(f"duration must be positive seconds, got {duration}")
    n = sfx.n_samples(duration)
    voice = _fit(decode_audio(voice_wav, timeout).astype(np.float64), n)
    v_rms = gated_rms(voice)
    if v_rms <= 0:
        raise ValueError(f"voice track is silent: {voice_wav}")
    v_peak = float(np.max(np.abs(voice)))
    bus = voice.copy()

    if music is not None:
        m = _as_signal(music, 0, None, "music")
        m = _fit(m, n)
        m_rms = gated_rms(m)
        if m_rms > 0:
            low = 10 ** (-duck_depth_db / 20)
            g_ducked = v_rms * 10 ** (-music_under_db / 20) / m_rms  # level while the voice speaks
            bus += m * (g_ducked / low) * duck_gain(voice, duck_depth_db)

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
        sfx.place(bus, s, round(cue.t * SR))

    out = Path(out_wav)
    out.parent.mkdir(parents=True, exist_ok=True)
    tp_target = true_peak_db - 0.5  # loudnorm's limiter overshoots slightly; aim under the ceiling
    with tempfile.TemporaryDirectory(prefix="stickmix_") as td:
        pre = write_wav(Path(td) / "premix.wav", bus / max(1.0, float(np.max(np.abs(bus)))))
        meas = _loudnorm_measure(pre, target_lufs, tp_target, 20.0, timeout)
        af = (f"pan=stereo|c0=c0|c1=c0,loudnorm=I={target_lufs}:TP={tp_target}:LRA=20"
              f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:measured_LRA={meas['input_lra']}"
              f":measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:linear=true")
        run_tool(["ffmpeg", "-y", "-hide_banner", "-nostdin", "-nostats", "-i", str(pre), "-af", af,
                  "-ar", str(SR), "-c:a", "pcm_s24le", str(out)], timeout, "loudnorm apply")
    lufs, tp = measure_loudness(out, timeout)
    return MixResult(out, lufs, tp)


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
