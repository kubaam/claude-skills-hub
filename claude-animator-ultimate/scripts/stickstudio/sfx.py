"""Synthesized SFX library (48 kHz mono float32). Every sound is pure numpy/scipy DSP, no samples.

Each registry entry is ``fn(seed, dur) -> np.ndarray``: same seed -> identical samples. Output is
DC-free, faded in/out (no clicks) and peak-normalised to -1 dBFS; apply gain afterwards.
"""

from __future__ import annotations

from collections.abc import Callable
import math

import numpy as np
from scipy.signal import butter, fftconvolve, istft, sosfilt, stft

SR = 48_000
PEAK = 10 ** (-1 / 20)  # -1 dBFS

SfxFn = Callable[[int, "float | None"], np.ndarray]
Arr = np.ndarray


# ---------------------------------------------------------------- DSP building blocks

def n_samples(dur: float) -> int:
    if not (math.isfinite(dur) and dur > 0):
        raise ValueError(f"duration must be a positive finite number of seconds, got {dur!r}")
    return max(1, round(dur * SR))


def times(n: int) -> Arr:
    return np.arange(n) / SR


def lp(x: Arr, hz: float, order: int = 4) -> Arr:
    return sosfilt(butter(order, min(hz, SR * 0.45), "low", fs=SR, output="sos"), x)


def hp(x: Arr, hz: float, order: int = 4) -> Arr:
    return sosfilt(butter(order, hz, "high", fs=SR, output="sos"), x)


def bp(x: Arr, lo: float, hi: float, order: int = 4) -> Arr:
    return sosfilt(butter(order, [lo, min(hi, SR * 0.45)], "band", fs=SR, output="sos"), x)


def decay(n: int, tau: float, attack: float = 0.001) -> Arr:
    """Linear attack then exponential decay with time constant ``tau`` seconds."""
    e = np.exp(-times(n) / tau)
    na = min(n, max(1, int(attack * SR)))
    e[:na] *= np.linspace(0.0, 1.0, na)
    return e


def ar(n: int, attack: float, release: float) -> Arr:
    """Trapezoid envelope: linear rise, hold at 1, linear fall to 0 at the last sample."""
    e = np.ones(n)
    na, nr = min(n // 2, max(1, int(attack * SR))), min(n // 2, max(1, int(release * SR)))
    e[:na] = np.linspace(0.0, 1.0, na)
    e[n - nr:] = np.linspace(1.0, 0.0, nr)
    return e


def sweep(f: Arr | float, n: int, phase0: float = 0.0) -> Arr:
    """Sine whose instantaneous frequency is ``f`` (Hz, scalar or per-sample array)."""
    fa = np.broadcast_to(np.asarray(f, dtype=np.float64), (n,))
    return np.sin(phase0 + 2 * np.pi * np.cumsum(fa) / SR)


def smooth_random(rng: np.random.Generator, n: int, points_per_sec: float) -> Arr:
    """Smooth random curve in [0, 1] (cosine-interpolated control points)."""
    k = max(2, int(n / SR * points_per_sec) + 2)
    vals = rng.uniform(0.0, 1.0, k)
    pos = np.linspace(0, k - 1, n)
    i = np.minimum(pos.astype(int), k - 2)
    fr = (1 - np.cos(np.pi * (pos - i))) / 2
    return vals[i] * (1 - fr) + vals[i + 1] * fr


def stft_shape(x: Arr, weight: Callable[[Arr, Arr], Arr]) -> Arr:
    """Time-varying spectral filter: ``weight(freqs[:,None], u[None,:])`` with u = frame time in [0, 1]."""
    seg = 1024
    n = len(x)
    f, tt, z = stft(np.concatenate([x, np.zeros(seg)]), fs=SR, nperseg=seg)
    u = np.clip(tt / max(n / SR, 1e-9), 0.0, 1.0)
    _, y = istft(z * weight(np.maximum(f, 1.0)[:, None], u[None, :]), fs=SR, nperseg=seg)
    out = np.zeros(n)
    m = min(n, len(y))
    out[:m] = y[:m]
    return out


def band_noise(rng: np.random.Generator, n: int, center: Callable[[Arr], Arr], bw_oct: float) -> Arr:
    """Noise through a Gaussian (in octaves) band-pass whose centre follows ``center(u)``."""
    return stft_shape(rng.standard_normal(n),
                      lambda f, u: np.exp(-0.5 * (np.log2(f / center(u)) / bw_oct) ** 2))


def place(buf: Arr, sig: Arr, start: int, gain: float = 1.0) -> None:
    """Add ``sig`` into ``buf`` at sample ``start`` (clipped to buffer bounds)."""
    if start >= len(buf) or start + len(sig) <= 0:
        return
    s0 = max(0, -start)
    b0 = max(0, start)
    m = min(len(sig) - s0, len(buf) - b0)
    buf[b0:b0 + m] += gain * sig[s0:s0 + m]


def make_ir(rng: np.random.Generator, seconds: float, damp_hz: float = 5000.0) -> Arr:
    """Synthetic room impulse response: exponentially decaying filtered noise (-60 dB at ``seconds``)."""
    m = n_samples(seconds)
    ir = rng.standard_normal(m) * np.exp(-times(m) * 6.9 / seconds)
    ir = lp(ir, damp_hz, 2)
    ir *= ar(m, 0.004, 0.01)
    return ir / (np.sqrt(np.sum(ir ** 2)) + 1e-12)


def reverb(x: Arr, ir: Arr, wet: float) -> Arr:
    """Linear convolution reverb, output length == input length (leave room in the buffer for tails)."""
    return (1 - wet) * x + wet * fftconvolve(x, ir)[: len(x)]


def finish(x: Arr, fade_in: float = 0.002, fade_out: float = 0.02) -> Arr:
    """High-pass (DC removal), raised-cosine fades, peak-normalise to -1 dBFS, float32."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 1 or len(x) == 0:
        raise ValueError(f"expected non-empty 1-D signal, got shape {x.shape}")
    if not np.all(np.isfinite(x)):
        raise ValueError("signal contains NaN/inf")
    x = hp(x, 20.0, 2)
    x = x - x.mean()
    n = len(x)
    for secs, head in ((fade_in, True), (fade_out, False)):
        k = min(n // 2, max(2, int(secs * SR)))
        ramp = (1 - np.cos(np.linspace(0.0, np.pi, k))) / 2
        if head:
            x[:k] *= ramp
        else:
            x[n - k:] *= ramp[::-1]
    peak = float(np.max(np.abs(x)))
    if peak < 1e-9:
        raise ValueError("signal is silent after processing")
    return (x * (PEAK / peak)).astype(np.float32)


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _u(n: int) -> Arr:
    return np.linspace(0.0, 1.0, n)


# ---------------------------------------------------------------- drum / instrument voices (raw, not normalised)

def drum_kick(n: int, f_hi: float = 150.0, f_lo: float = 48.0, tau: float = 0.25) -> Arr:
    t = times(n)
    body = sweep(f_lo + (f_hi - f_lo) * np.exp(-t / 0.035), n) * decay(n, tau, 0.0008)
    click = np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.002) * 0.25
    return body + click


def drum_snare(rng: np.random.Generator, n: int, tone: float = 190.0, snappy: float = 1.0) -> Arr:
    t = times(n)
    wires = bp(rng.standard_normal(n), 1500, 9000, 2) * decay(n, 0.07, 0.0008) * snappy
    body = (np.sin(2 * np.pi * tone * t) * 0.7 + np.sin(2 * np.pi * tone * 1.74 * t) * 0.3) * decay(n, 0.03, 0.0008)
    return wires * 0.8 + body


def drum_hat(rng: np.random.Generator, n: int, tau: float = 0.03) -> Arr:
    return hp(rng.standard_normal(n), 7000, 4) * decay(n, tau, 0.0005)


def drum_clap(rng: np.random.Generator, n: int) -> Arr:
    out = np.zeros(n)
    nz = bp(rng.standard_normal(n), 900, 5000, 2)
    for i, d in enumerate((0.0, 0.011, 0.022)):
        s = int(d * SR)
        place(out, nz[: n - s] * decay(n - s, 0.008 if i < 2 else 0.09, 0.0005), s)
    return out


def drum_tom(rng: np.random.Generator, n: int, f0: float = 80.0, tau: float = 0.35) -> Arr:
    t = times(n)
    body = sweep(f0 * (1 + 0.5 * np.exp(-t / 0.05)), n) * decay(n, tau, 0.001)
    skin = lp(rng.standard_normal(n), 1200, 2) * decay(n, 0.02, 0.0008) * 0.4
    return body + skin


def bell(freq: float, n: int, tau: float, detune: float = 0.0) -> Arr:
    """Inharmonic struck-bell partials (ratio, amp, decay multiplier)."""
    t = times(n)
    out = np.zeros(n)
    for ratio, amp, tm in ((1.0, 1.0, 1.0), (2.0, 0.5, 0.6), (2.76, 0.35, 0.45), (5.4, 0.18, 0.3), (8.93, 0.08, 0.2)):
        f = freq * ratio * (1 + detune * ratio * 0.001)
        if f < SR * 0.45:
            out += amp * np.sin(2 * np.pi * f * t) * np.exp(-t / (tau * tm))
    return out * decay(n, 1e9, 0.0015)


# ---------------------------------------------------------------- sounds

def whoosh(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.6)
    pk = 0.55 + rng.uniform(-0.05, 0.05)

    def bell_u(u: Arr) -> Arr:
        return np.exp(-0.5 * ((u - pk) / 0.2) ** 2)

    x = band_noise(rng, n, lambda u: 250.0 * 12.0 ** bell_u(u), 0.9)
    return finish(x * bell_u(_u(n)) ** 1.3, fade_out=0.05)


def swish(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.3)
    pk = 0.45 + rng.uniform(-0.05, 0.05)
    x = band_noise(rng, n, lambda u: 1500.0 * 4.0 ** np.clip(u / pk, 0, 1), 0.5)
    return finish(x * np.exp(-0.5 * ((_u(n) - pk) / 0.16) ** 2), fade_out=0.03)


def impact(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.5)
    t = times(n)
    body = sweep(45 + 75 * np.exp(-t / 0.04), n) * decay(n, 0.12)
    crack = lp(rng.standard_normal(n), 2500) * decay(n, 0.012, 0.0005)
    mid = np.sin(2 * np.pi * 190 * t) * decay(n, 0.05) * 0.4
    return finish(body + 0.6 * crack + mid)


def thunk(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.3)
    t = times(n)
    body = sweep(110 + 60 * np.exp(-t / 0.02), n) * decay(n, 0.06)
    knock = bp(rng.standard_normal(n), 300, 1500) * decay(n, 0.015, 0.0005) * 0.5
    return finish(body + knock)


def low_hit(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 2.0)
    t = times(n)
    sub = sweep(32 + 40 * np.exp(-t / 0.08), n) * decay(n, 0.6, 0.002)
    rum = lp(rng.standard_normal(n), 120) * decay(n, 0.5, 0.003) * 0.4
    crack = lp(rng.standard_normal(n), 1200) * decay(n, 0.02, 0.0005) * 0.3
    return finish(reverb(sub + rum + crack, make_ir(rng, 1.5, 3000), 0.2), fade_out=0.2)


def sting(seed: int = 0, dur: float | None = None) -> Arr:
    """Dissonant orchestral stab + boom: the 'twist' hit."""
    rng, n = _rng(seed), n_samples(dur or 2.5)
    t = times(n)
    x = np.zeros(n)
    for f in (55.0, 110.0, 116.54, 164.81, 174.61, 233.08):
        for k in range(1, 13):
            if f * k > 8000:
                break
            fk = f * k * (1 + rng.uniform(-0.002, 0.002))
            x += np.sin(2 * np.pi * fk * t + rng.uniform(0, 2 * np.pi)) / k
    x = lp(x, 3000, 2) * decay(n, 0.9, 0.005)
    boom = sweep(36 + 50 * np.exp(-t / 0.06), n) * decay(n, 0.5) * 2.0
    return finish(reverb(x + boom, make_ir(rng, 2.0, 4000), 0.35), fade_out=0.3)


def pop(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.12)
    t = times(n)
    f0 = 300 * (1 + rng.uniform(-0.08, 0.08))
    x = sweep(f0 + 700 * np.exp(-t / 0.008), n) * decay(n, 0.025, 0.0005)
    x += hp(rng.standard_normal(n), 3000) * decay(n, 0.002, 0.0003) * 0.2
    return finish(x, fade_out=0.01)


def click(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.05)
    t = times(n)
    x = bp(rng.standard_normal(n), 2000, 7000) * decay(n, 0.002, 0.0003)
    x += np.sin(2 * np.pi * 3200 * t) * decay(n, 0.004, 0.0003) * 0.5
    return finish(x, fade_in=0.0005, fade_out=0.008)


def ding(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 1.5)
    return finish(bell(1318.5, n, 0.6, rng.uniform(-1, 1)), fade_out=0.1)


def ting(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.8)
    return finish(bell(2637.0, n, 0.3, rng.uniform(-1, 1)), fade_out=0.08)


def shimmer(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 1.8)
    x = np.zeros(n)
    notes = [1046.5, 1174.7, 1318.5, 1568.0, 1760.0, 2093.0, 2349.3, 2637.0, 3136.0, 3520.0]
    for _ in range(12):
        f = notes[int(rng.integers(len(notes)))]
        s = int(rng.uniform(0, 0.5) * n)
        place(x, bell(f, n - s, 0.35, rng.uniform(-2, 2)), s, rng.uniform(0.3, 1.0))
    x *= 1 + 0.25 * np.sin(2 * np.pi * 7 * times(n))
    return finish(reverb(x, make_ir(rng, 1.6, 9000), 0.4), fade_in=0.01, fade_out=0.3)


def rumble(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 3.0)
    t = times(n)
    x = lp(rng.standard_normal(n), 90) * (0.5 + smooth_random(rng, n, 2.0))
    x += np.sin(2 * np.pi * 38 * t + 0.3 * np.sin(2 * np.pi * 0.3 * t)) * 0.02
    return finish(x, fade_in=0.3, fade_out=0.6)


def crash(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 2.5)
    t = times(n)
    x = hp(rng.standard_normal(n), 3000) * decay(n, 0.7, 0.001)
    x += bp(rng.standard_normal(n), 6000, 12000) * decay(n, 0.25, 0.0005) * 0.5
    for r in (1.0, 1.47, 2.09, 2.56, 3.39):
        x += np.sign(np.sin(2 * np.pi * 520 * r * t + rng.uniform(0, 6.28))) * decay(n, 0.15, 0.0005) * 0.05
    return finish(x, fade_out=0.3)


def metal_clang(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 1.5)
    t = times(n)
    f0 = 330 * (1 + rng.uniform(-0.02, 0.02))
    x = np.zeros(n)
    for r, a, tau in ((1, 1, 1.2), (2.32, 0.8, 0.9), (4.25, 0.6, 0.6), (6.63, 0.45, 0.4), (9.38, 0.3, 0.3), (12.1, 0.2, 0.2)):
        f = f0 * r
        x += a * (np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * (f + 1.5) * t)) * np.exp(-t / tau)
    x = x * decay(n, 1e9, 0.0008) + bp(rng.standard_normal(n), 2000, 8000) * decay(n, 0.005, 0.0003) * 2
    return finish(x, fade_out=0.15)


def scrape(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.8)
    t = times(n)
    rough = np.abs(lp(rng.standard_normal(n), 60, 2))
    rough /= rough.max() + 1e-12
    x = bp(rng.standard_normal(n), 900, 4500) * (0.4 + rough)
    x += (np.sin(2 * np.pi * 1250 * t) + 0.6 * np.sin(2 * np.pi * 2730 * t)) * rough * 0.05
    return finish(x * ar(n, 0.03, 0.15))


def footstep(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.25)
    k = 1 + rng.uniform(-0.1, 0.1)
    t = times(n)
    x = sweep(85 * k * (1 + 0.4 * np.exp(-t / 0.01)), n) * decay(n, 0.03)
    x += bp(rng.standard_normal(n), 150 * k, 1200 * k) * decay(n, 0.04, 0.001) * 0.7
    x += hp(rng.standard_normal(n), 3000) * decay(n, 0.006, 0.0005) * 0.2
    return finish(x)


def dust_puff(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.6)
    env = decay(n, 0.18, 0.015)
    x = lp(rng.standard_normal(n), 1400) * env + lp(rng.standard_normal(n), 250) * env * 0.6
    return finish(x, fade_out=0.08)


def splash(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 1.0)
    x = lp(hp(rng.standard_normal(n), 800), 6000) * decay(n, 0.25, 0.005)
    for _ in range(25):
        start = min(rng.exponential(0.25), 0.8 * n / SR)
        m = min(int(0.04 * SR), n)
        tt = times(m)
        f0 = rng.uniform(600, 1800)
        place(x, sweep(f0 * (1 + 0.8 * tt / 0.03), m) * decay(m, rng.uniform(0.008, 0.02), 0.0005),
              int(start * SR), rng.uniform(0.1, 0.5))
    return finish(x, fade_out=0.15)


def wind(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 8.0)
    ctrl = rng.uniform(0, 1, 16)

    def center(u: Arr) -> Arr:
        return 350.0 * 2.0 ** (1.3 * np.interp(u, np.linspace(0, 1, len(ctrl)), ctrl))

    x = band_noise(rng, n, center, 1.1)
    x += band_noise(rng, n, lambda u: center(u) * 2.8, 0.12) * 0.25
    gust = 0.35 + smooth_random(rng, n, 0.4)
    return finish(x * gust, fade_in=0.8, fade_out=0.8)


def water(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 8.0)
    x = lp(rng.standard_normal(n), 2500) * 0.15 + bp(rng.standard_normal(n), 200, 800) * 0.1
    for _ in range(int(35 * n / SR)):
        tau = rng.uniform(0.008, 0.025)
        m = min(int(tau * 5 * SR), n)
        tt = times(m)
        f0 = rng.uniform(400, 1600)
        place(x, sweep(f0 * (1 + 0.8 * tt / tau), m) * decay(m, tau, 0.0008), int(rng.integers(n)), rng.uniform(0.05, 0.3))
    return finish(x, fade_in=0.5, fade_out=0.5)


def crowd_murmur(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 6.0)
    vowels = np.array([(730, 1090), (530, 1840), (270, 2290), (570, 840), (300, 870), (660, 1700)], dtype=np.float64)
    secs = n / SR
    x = np.zeros(n)
    for _ in range(14):
        f0 = rng.uniform(95, 230) * (1 + 0.06 * (smooth_random(rng, n, 2.0) - 0.5))
        ph = np.cumsum(f0) / SR
        src = 2 * (ph % 1.0) - 1 + rng.standard_normal(n) * 0.3
        rate = rng.uniform(3.0, 5.0)
        nsyl = int(secs * rate) + 2
        seq = vowels[rng.integers(len(vowels), size=nsyl)]

        def weight(f: Arr, u: Arr, seq: Arr = seq, rate: float = rate) -> Arr:
            idx = np.minimum((u * secs * rate).astype(int), len(seq) - 1)
            f1, f2 = seq[idx, 0], seq[idx, 1]
            return (np.exp(-0.5 * (np.log2(f / f1) / 0.25) ** 2)
                    + 0.7 * np.exp(-0.5 * (np.log2(f / f2) / 0.25) ** 2) + 0.03)

        voice = stft_shape(src, weight)
        syl = np.clip(np.sin(np.pi * ((times(n) * rate + rng.uniform()) % 1.0)), 0, 1) ** 1.5
        talk = (smooth_random(rng, n, 0.8) > 0.35).astype(np.float64)
        talk = lp(talk, 3.0, 2)
        x += voice * syl * np.clip(talk, 0, 1) * rng.uniform(0.4, 1.0)
    return finish(lp(x, 3500), fade_in=0.6, fade_out=0.6)


def fire_crackle(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 6.0)
    x = lp(rng.standard_normal(n), 400) * 3.0 * (0.7 + 0.3 * smooth_random(rng, n, 1.5))
    x += hp(rng.standard_normal(n), 4000) * 0.03
    for _ in range(int(18 * n / SR)):
        m = int(0.02 * SR)
        burst = hp(rng.standard_normal(m), 1500, 2) * decay(m, rng.uniform(0.001, 0.004), 0.0002)
        place(x, burst, int(rng.integers(n)), min(rng.pareto(2.5) * 0.15 + 0.05, 0.6))
    for _ in range(int(2 * n / SR)):
        m = int(0.05 * SR)
        place(x, bp(rng.standard_normal(m), 300, 2000, 2) * decay(m, 0.008, 0.0005), int(rng.integers(n)), 0.5)
    return finish(x, fade_in=0.4, fade_out=0.4)


def typing(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 2.0)
    x = np.zeros(n)
    pos, k = 0.02, 0
    m = int(0.06 * SR)
    tt = times(m)
    while k == 0 or pos < n / SR - 0.08:
        space = k % 6 == 5
        f = rng.uniform(180, 220) if space else rng.uniform(280, 420)
        key = hp(rng.standard_normal(m), 2500) * decay(m, 0.003, 0.0003) * 0.6
        key += np.sin(2 * np.pi * f * tt) * decay(m, 0.025 if space else 0.015, 0.0005)
        key += bp(rng.standard_normal(m), 500, 2000) * decay(m, 0.01, 0.0005) * 0.4
        place(x, key, int(pos * SR), rng.uniform(0.6, 1.0))
        pos += rng.uniform(0.07, 0.2)
        k += 1
    return finish(x)


def camera_shutter(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.35)
    x = np.zeros(n)
    m = int(0.03 * SR)
    tt = times(m)
    for at, f, g in ((0.01, 2400, 1.0), (0.085, 2000, 0.8)):
        c = bp(rng.standard_normal(m), 1500, 9000) * decay(m, 0.003, 0.0002) + np.sin(2 * np.pi * f * tt) * decay(m, 0.005, 0.0002) * 0.5
        place(x, c, int(at * SR), g)
    place(x, np.sin(2 * np.pi * 160 * tt) * decay(m, 0.015, 0.0005) * 0.6, int(0.012 * SR))
    wm = int(0.06 * SR)
    whir = bp(rng.standard_normal(wm), 2000, 5000) * np.sin(np.linspace(0, np.pi, wm)) * 0.15
    place(x, whir, int(0.02 * SR))
    return finish(x)


def cash_register(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 1.4)
    x = np.zeros(n)
    m = int(0.04 * SR)
    place(x, bp(rng.standard_normal(m), 800, 6000) * decay(m, 0.004, 0.0003) + sweep(140.0, m) * decay(m, 0.02, 0.0005), 0)
    sm = int(0.22 * SR)
    rough = 0.5 + 0.5 * np.abs(lp(rng.standard_normal(sm), 40, 2)) / 0.05
    place(x, bp(rng.standard_normal(sm), 400, 2500) * np.clip(rough, 0, 3) * ar(sm, 0.01, 0.05) * 0.15, int(0.03 * SR))
    bs = int(0.28 * SR)
    place(x, bell(2637.0, max(1, n - bs), 0.5), bs, 0.8)
    place(x, bell(3520.0, max(1, n - bs), 0.45), bs, 0.55)
    for _ in range(4):
        cs = int(rng.uniform(0.32, 0.6) * SR)
        place(x, bell(rng.uniform(4000, 6000), max(1, n - cs), 0.08), cs, rng.uniform(0.1, 0.25))
    return finish(x, fade_out=0.15)


def coin(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.6)
    x = np.zeros(n)
    place(x, bell(1975.5, n, 0.08, rng.uniform(-1, 1)), 0, 0.7)
    s = int(0.07 * SR)
    place(x, bell(2637.0, max(1, n - s), 0.25, rng.uniform(-1, 1)), s, 1.0)
    return finish(x, fade_out=0.1)


def error_buzz(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 0.5)
    t = times(n)
    f = 120 * (1 + rng.uniform(-0.01, 0.01))
    tone = np.zeros(n)
    for k in range(1, 34, 2):
        if f * k * 1.05 > 4000:
            break
        tone += (np.sin(2 * np.pi * f * k * t) + np.sin(2 * np.pi * (f + 6) * k * t)) / k
    gate = np.zeros(n)
    for a, b in ((0.0, 0.18), (0.24, 0.42)):
        i0, i1 = int(a * SR), min(n, int(b * SR))
        if i1 > i0:
            gate[i0:i1] = ar(i1 - i0, 0.005, 0.005)
    return finish(lp(tone, 3000) * gate)


def rise(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 2.0)
    u = _u(n)
    x = band_noise(rng, n, lambda uu: 300.0 * 20.0 ** (uu ** 2), 0.7)
    f = 180 * (1400 / 180) ** u
    x += sweep(f, n) * 0.35 * x.std() * 3
    x *= 1 + 0.4 * np.sin(2 * np.pi * np.cumsum(4 + 12 * u) / SR)
    return finish(x * u ** 2.2, fade_in=0.05, fade_out=0.03)


def drum_roll(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 2.0)
    x = np.zeros(n)
    m = int(0.15 * SR)
    hits = [drum_snare(rng, m, 200, 0.9) for _ in range(4)]
    secs = n / SR
    pos, i = 0.0, 0
    end = max(secs - 0.4, secs * 0.6)
    while pos < end:
        vel = (0.8 if i % 2 else 1.0) * rng.uniform(0.85, 1.0) * (0.3 + 0.7 * pos / end)
        place(x, hits[i % 4], int(pos * SR), vel)
        pos += 1 / 18 + rng.uniform(-0.004, 0.004)
        i += 1
    fm = n - int(end * SR)
    place(x, drum_snare(rng, fm, 180, 1.2) * 1.4 + drum_kick(fm) * 0.8, int(end * SR))
    return finish(x, fade_out=0.1)


def heartbeat(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 2.0)
    x = np.zeros(n)
    period = 60 / (70 + rng.uniform(-3, 3))
    m = int(0.25 * SR)
    tt = times(m)
    beat_at = 0.005
    while beat_at == 0.005 or beat_at < n / SR - 0.1:
        for off, f, g in ((0.0, 55.0, 1.0), (0.28, 65.0, 0.7)):
            th = np.sin(2 * np.pi * f * tt) * decay(m, 0.06, 0.008) + lp(rng.standard_normal(m), 150) * decay(m, 0.04, 0.005) * 0.5
            place(x, th, int((beat_at + off) * SR), g)
        beat_at += period
    return finish(lp(x, 300))


def bird_chirps(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 2.5)
    x = np.zeros(n)
    secs = n / SR
    for g in range(max(1, int(secs / 0.7))):
        pos = g * 0.7 + rng.uniform(0, 0.3 * min(1.0, secs))
        for _ in range(int(rng.integers(2, 7))):
            cd = rng.uniform(0.04, 0.11)
            m = int(cd * SR)
            u = _u(m)
            hi, lo = rng.uniform(4200, 5500), rng.uniform(2500, 3300)
            f = lo + (hi - lo) * (1 - u) ** 1.5 + 250 * np.sin(2 * np.pi * rng.uniform(30, 60) * times(m))
            place(x, sweep(f, m) * np.sin(np.pi * u) ** 2, int(pos * SR), rng.uniform(0.4, 1.0))
            pos += cd + rng.uniform(0.02, 0.08)
    return finish(x, fade_out=0.05)


def car_pass(seed: int = 0, dur: float | None = None) -> Arr:
    """Engine + tyres passing the listener with physical Doppler shift and 1/r level."""
    rng, n = _rng(seed), n_samples(dur or 3.0)
    t = times(n)
    c, v, d = 343.0, rng.uniform(22, 28), 4.0
    xpos = v * (t - n / SR / 2)
    r = np.sqrt(xpos ** 2 + d ** 2)
    f = 80.0 * c / (c + v * xpos / r)
    phase = 2 * np.pi * np.cumsum(f) / SR
    eng = np.zeros(n)
    for k in range(1, 26):
        eng += np.sin(k * phase + rng.uniform(0, 6.28)) / k ** 0.8
    tyre = bp(rng.standard_normal(n), 300, 3000)
    amp = d / r
    x = (lp(eng, 4000) * 0.6 + tyre * 0.5) * amp + hp(tyre, 2000) * amp ** 2 * 0.6
    return finish(x, fade_in=0.2, fade_out=0.2)


def engine(seed: int = 0, dur: float | None = None) -> Arr:
    rng, n = _rng(seed), n_samples(dur or 3.0)
    u = _u(n)
    rpm = 900 + 2900 * np.sin(np.pi * u) ** 2 + 40 * (smooth_random(rng, n, 8) - 0.5)
    fire = rpm / 60 * 2  # 4-cylinder 4-stroke firing rate
    phase = 2 * np.pi * np.cumsum(fire) / SR
    x = np.zeros(n)
    for k in range(1, 31):
        x += np.sin(k * phase + rng.uniform(0, 6.28)) / k * (1.5 if k in (2, 4) else 1.0)
    pulse = (0.5 + 0.5 * np.cos(phase)) ** 4
    x += lp(rng.standard_normal(n), 1500) * pulse * 0.8
    return finish(lp(x, 5000), fade_in=0.15, fade_out=0.3)


REGISTRY: dict[str, SfxFn] = {
    "whoosh": whoosh, "swish": swish, "impact": impact, "thunk": thunk,
    "low_hit": low_hit, "boom": low_hit, "sting": sting, "twist": sting,
    "pop": pop, "click": click, "ding": ding, "ting": ting, "shimmer": shimmer,
    "rumble": rumble, "crash": crash, "metal_clang": metal_clang, "scrape": scrape,
    "footstep": footstep, "dust_puff": dust_puff, "splash": splash,
    "wind": wind, "water": water, "crowd_murmur": crowd_murmur, "fire_crackle": fire_crackle,
    "typing": typing, "camera_shutter": camera_shutter, "cash_register": cash_register, "coin": coin,
    "error_buzz": error_buzz, "rise": rise, "drum_roll": drum_roll, "heartbeat": heartbeat,
    "bird_chirps": bird_chirps, "car_pass": car_pass, "engine": engine,
}


def render(name: str, seed: int = 0, dur: float | None = None) -> Arr:
    """Render SFX ``name`` (see REGISTRY) at -1 dBFS peak."""
    fn = REGISTRY.get(name)
    if fn is None:
        raise ValueError(f"unknown sfx {name!r}; known: {', '.join(sorted(REGISTRY))}")
    return fn(seed, dur)
