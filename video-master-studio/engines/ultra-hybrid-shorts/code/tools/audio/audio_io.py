"""Shared audio I/O for the ULTRA-HYBRID sound tools (numpy + ffmpeg, no other dependencies).

All signals are float32 numpy arrays shaped (n, 2) at SR = 48000 Hz, values nominally in [-1, 1].
Reading goes through ffmpeg so any format works (mp3, wav, m4a, ogg); writing is 24-bit PCM WAV via the stdlib.
"""
from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000


def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise SystemExit("ffmpeg not found on PATH. Windows: winget install Gyan.FFmpeg  |  Mac: brew install ffmpeg")
    return exe


def read_audio(path: str | Path) -> np.ndarray:
    """Decode any audio file to float32 stereo at SR."""
    p = Path(path)
    if not p.is_file():
        raise SystemExit(f"audio file not found: {p}")
    r = subprocess.run([ffmpeg_bin(), "-v", "error", "-i", str(p), "-f", "f32le", "-acodec", "pcm_f32le",
                        "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"ffmpeg could not decode {p}: {r.stderr.decode(errors='replace').strip()[-400:]}")
    x = np.frombuffer(r.stdout, dtype=np.float32)
    if x.size == 0 or x.size % 2:
        raise SystemExit(f"{p} decoded to no usable audio")
    return x.reshape(-1, 2).copy()


def write_wav(path: str | Path, x: np.ndarray) -> None:
    """Write float audio as 24-bit stereo WAV. Clips to [-1, 1] (callers limit first)."""
    a = np.asarray(x, dtype=np.float64)
    if a.ndim == 1:
        a = np.stack([a, a], axis=1)
    if a.ndim != 2 or a.shape[1] != 2:
        raise ValueError(f"expected (n, 2) audio, got {a.shape}")
    if not np.all(np.isfinite(a)):
        raise ValueError("audio contains NaN or inf")
    q = np.round(np.clip(a, -1.0, 1.0) * 8388607.0).astype(np.int32)
    b = q.astype("<i4").tobytes()
    raw = bytearray(len(q) * 6)
    mv = memoryview(b)
    # keep the 3 low bytes of each little-endian int32
    raw[0::3] = mv[0::4]
    raw[1::3] = mv[1::4]
    raw[2::3] = mv[2::4]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(bytes(raw))


def db(x: float) -> float:
    return 20.0 * np.log10(max(float(x), 1e-12))


def undb(d: float) -> float:
    return float(10.0 ** (d / 20.0))


def gated_rms(x: np.ndarray, block_s: float = 0.4, gate_db: float = -70.0, rel_db: float = -10.0) -> float:
    """Loudness-style gated RMS (mono sum): 400 ms blocks, absolute gate -70 dBFS and relative gate -10 dB (as in
    ITU-R BS.1770, without the K-weighting).
    Measures what the ear hears while the source is actually playing, so silences do not drag it down."""
    m = np.asarray(x, dtype=np.float64)
    m = m.mean(axis=1) if m.ndim == 2 else m
    n = int(block_s * SR)
    if m.size < n:
        return float(np.sqrt(np.mean(m * m))) if m.size else 0.0
    k = m.size // n
    blocks = np.sqrt(np.mean(m[: k * n].reshape(k, n) ** 2, axis=1))
    on = blocks[blocks > undb(gate_db)]
    if on.size == 0:
        return 0.0
    mean = float(np.sqrt(np.mean(on ** 2)))
    on = on[on > mean * undb(rel_db)]
    return float(np.sqrt(np.mean(on ** 2))) if on.size else mean


def peak(x: np.ndarray) -> float:
    return float(np.max(np.abs(x))) if np.size(x) else 0.0


def fit(x: np.ndarray, n: int) -> np.ndarray:
    """Pad with silence or cut to exactly n samples."""
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros((n - len(x), 2), dtype=x.dtype)])
