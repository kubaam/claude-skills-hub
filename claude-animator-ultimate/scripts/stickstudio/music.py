"""Procedural music beds (48 kHz mono float32), deterministic by seed, seamlessly loopable.

A loop is ``bars`` bars of 4/4 over a fixed chord progression: scale-aware seeded melody, bass,
percussion and pads from additive / FM / Karplus-Strong / polyBLEP-saw voices with ADSR, plus
convolution reverb with a synthetic IR. Note tails and the reverb wrap circularly onto the loop
start, so ``np.tile(loop, k)`` has no seam. ``render(..., stop_at=t)`` cuts the music at ``t`` and
lets a low drone carry on (the twist-line rule).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import math

import numpy as np

from .sfx import (SR, ar, decay, drum_clap, drum_hat, drum_kick, drum_snare, drum_tom, lp, make_ir, n_samples,
                  place, times)

Arr = np.ndarray
CHORD_TONES: dict[str, tuple[int, int, int]] = {"maj": (0, 4, 7), "min": (0, 3, 7)}


@dataclass(frozen=True)
class Mood:
    tempo: float
    root: int  # MIDI note of the key tonic, melody register
    scale: tuple[int, ...]  # melody scale, semitones above root
    chords: tuple[tuple[int, str], ...]  # one (root offset, quality) per bar, cycled
    reverb_s: float
    wet: float


MAJ_PENT = (0, 2, 4, 7, 9)
MIN_PENT = (0, 3, 5, 7, 10)
MOODS: dict[str, Mood] = {
    "curious": Mood(100, 62, MAJ_PENT, ((0, "maj"), (9, "min"), (5, "maj"), (7, "maj")), 1.4, 0.22),
    "march": Mood(112, 58, (0, 2, 4, 5, 7, 9, 11), ((0, "maj"), (5, "maj"), (7, "maj"), (0, "maj")), 1.2, 0.18),
    "mystery": Mood(76, 57, MIN_PENT, ((0, "min"), (8, "maj"), (5, "min"), (7, "min")), 2.5, 0.35),
    "upbeat": Mood(118, 60, MAJ_PENT, ((0, "maj"), (7, "maj"), (9, "min"), (5, "maj")), 1.1, 0.16),
    "epic": Mood(88, 50, MIN_PENT, ((0, "min"), (8, "maj"), (3, "maj"), (10, "maj")), 2.2, 0.30),
}


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


# ---------------------------------------------------------------- voices

def adsr(n: int, a: float, d: float, s: float, r: float) -> Arr:
    """ADSR over exactly n samples; starts at 0 and ends at 0 (release fills the tail)."""
    an = max(1, min(n, int(a * SR)))
    rn = max(1, min(n - an, int(r * SR)))
    dn = max(0, min(n - an - rn, int(d * SR)))
    sn = max(0, n - an - dn - rn)
    return np.concatenate([np.linspace(0.0, 1.0, an, endpoint=False), np.linspace(1.0, s, dn, endpoint=False),
                           np.full(sn, s), np.linspace(s, 0.0, rn)])[:n]


def pluck(rng: np.random.Generator, f: float, dur: float, t60: float, bright: float = 0.5) -> Arr:
    """Karplus-Strong string, block-vectorised (delay >= block length so each block is one numpy op)."""
    n = n_samples(dur)
    period = max(2, round(SR / f))
    g = 10 ** (-3 / (t60 * f))  # per-period loop gain -> -60 dB after t60 seconds
    exc = rng.uniform(-1.0, 1.0, period)
    for _ in range(int((1 - bright) * 6) + 1):
        exc = 0.5 * (exc + np.roll(exc, 1))
    y = np.zeros(n)
    y[:min(n, period)] = exc[:min(n, period)]
    for i in range(period, n, period):
        j = min(i + period, n)
        prev = y[i - period:j - period]
        prev2 = y[i - period - 1:j - period - 1] if i > period else np.concatenate([[0.0], y[:j - period - 1]])
        y[i:j] += 0.5 * g * (prev + prev2)
    return y * adsr(n, 0.001, 0.0, 1.0, 0.02)


def fm(f: float, dur: float, ratio: float, index: float, idx_tau: float, env: Arr | None = None) -> Arr:
    n = n_samples(dur)
    t = times(n)
    mod = index * np.exp(-t / idx_tau) * np.sin(2 * np.pi * f * ratio * t)
    out = np.sin(2 * np.pi * f * t + mod)
    return out * (env if env is not None else adsr(n, 0.003, 0.3, 0.4, 0.15))


def saw(f: float, n: int, phase0: float = 0.0) -> Arr:
    """Band-limited sawtooth via polyBLEP."""
    dt = f / SR
    ph = (phase0 + dt * np.arange(n)) % 1.0
    y = 2 * ph - 1
    m = ph < dt
    x = ph[m] / dt
    y[m] -= x + x - x * x - 1
    m = ph > 1 - dt
    x = (ph[m] - 1) / dt
    y[m] -= x * x + x + x + 1
    return y


def detuned_saw(rng: np.random.Generator, f: float, n: int, cents: float = 7.0) -> Arr:
    return sum((saw(f * 2 ** (c / 1200), n, rng.uniform()) for c in (-cents, 0.0, cents)), np.zeros(n)) / 3


def pad(rng: np.random.Generator, notes: list[int], dur: float, cutoff: float, a: float = 0.5, r: float = 0.8) -> Arr:
    n = n_samples(dur)
    x = sum((detuned_saw(rng, hz(m), n) for m in notes), np.zeros(n))
    return lp(x, cutoff, 2) * adsr(n, a, 0.2, 0.85, r)


def brass(rng: np.random.Generator, f: float, dur: float) -> Arr:
    n = n_samples(dur)
    x = detuned_saw(rng, f, n, 4.0)
    fenv = decay(n, 0.15, 0.03) * 0.7 + 0.3  # filter opens on the attack ("blat")
    lo, hi = lp(x, min(700.0, f * 3), 2), lp(x, min(3200.0, f * 10), 2)
    return (lo + (hi - lo) * fenv) * adsr(n, 0.03, 0.1, 0.8, 0.08)


def bass(f: float, dur: float) -> Arr:
    n = n_samples(dur)
    t = times(n)
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return x * adsr(n, 0.005, 0.1, 0.7, 0.05)


def marimba(f: float, dur: float) -> Arr:
    n = n_samples(dur)
    t = times(n)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) + 0.3 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)
    return x * adsr(n, 0.002, 0.0, 1.0, 0.03)


def woodblock(rng: np.random.Generator, dur: float = 0.08) -> Arr:
    n = n_samples(dur)
    t = times(n)
    return (np.sin(2 * np.pi * 1150 * t) + 0.3 * lp(rng.standard_normal(n), 4000)) * decay(n, 0.015, 0.0005)


def shaker(rng: np.random.Generator, dur: float = 0.06) -> Arr:
    n = n_samples(dur)
    return drum_hat(rng, n, 0.02) * ar(n, 0.012, 0.03)


# ---------------------------------------------------------------- arrangement

@dataclass
class _Ctx:
    mood: Mood
    tempo: float
    bars: int
    rng: np.random.Generator
    buf: Arr

    @property
    def beat_s(self) -> float:
        return 60.0 / self.tempo

    def add(self, sig: Arr, beat: float, gain: float) -> None:
        place(self.buf, sig, round(beat * self.beat_s * SR), gain)

    def dur(self, beats: float) -> float:
        return beats * self.beat_s

    def chord(self, bar: int, base: int) -> list[int]:
        """Triad of this bar's chord, root placed in the octave at/above ``base``."""
        off, q = self.mood.chords[bar % len(self.mood.chords)]
        r = base + (self.mood.root + off - base) % 12
        return [r + i for i in CHORD_TONES[q]]

    def chord_root(self, bar: int, base: int) -> int:
        return self.chord(bar, base)[0]


Rhythm = list[tuple[float, float]]  # (beat in bar, length in beats)
R_BUSY: list[Rhythm] = [
    [(0, 1), (1, 1), (2, 1), (3, 1)],
    [(0, 1.5), (1.5, 0.5), (2, 2)],
    [(0, 0.5), (0.5, 0.5), (1, 1), (2, 0.5), (2.5, 0.5), (3, 1)],
    [(0, 2), (2, 1), (3, 1)],
    [(0, 1), (1.5, 0.5), (2, 1), (3, 0.5), (3.5, 0.5)],
]
R_SPARSE: list[Rhythm] = [[(0, 3)], [(1, 2), (3, 1)], [(0, 1.5), (2, 2)]]
R_LONG: list[Rhythm] = [[(0, 2), (2, 2)], [(0, 3), (3, 1)], [(0, 4)]]


def _melody(ctx: _Ctx, rhythms: list[Rhythm], lo: int, hi: int) -> list[tuple[float, float, int]]:
    """Seeded scale melody: chord tone on each downbeat, stepwise motion between, second half repeats
    the first (call/answer) and the loop's last note resolves to a tonic-chord tone."""
    m = ctx.mood
    pool = sorted(m.root + o + 12 * k for k in range(-2, 3) for o in m.scale if lo <= m.root + o + 12 * k <= hi)
    if not pool:
        raise ValueError(f"empty melody range {lo}..{hi} for root {m.root}")
    idx = len(pool) // 2
    half = max(1, ctx.bars // 2)
    motif: list[list[tuple[float, float, int]]] = []
    for bar in range(half):
        notes: list[tuple[float, float, int]] = []
        for i, (pos, ln) in enumerate(rhythms[int(ctx.rng.integers(len(rhythms)))]):
            if i == 0:
                tones = {t % 12 for t in ctx.chord(bar, 0)}
                cands = [k for k, p in enumerate(pool) if p % 12 in tones] or list(range(len(pool)))
                idx = min(cands, key=lambda k: abs(k - idx))
            else:
                idx = int(np.clip(idx + int(ctx.rng.choice([-2, -1, -1, 0, 1, 1, 2])), 0, len(pool) - 1))
            notes.append((pos, ln, pool[idx]))
        motif.append(notes)
    out: list[tuple[float, float, int]] = []
    for bar in range(ctx.bars):
        for pos, ln, note in motif[bar % half]:
            out.append((bar * 4 + pos, ln, note))
    tonic = {t % 12 for t in ctx.chord(0, 0)}
    last_beat, last_len, last_note = out[-1]
    if last_note % 12 not in tonic:
        last_note = min((p for p in pool if p % 12 in tonic), key=lambda p: abs(p - last_note), default=last_note)
        out[-1] = (last_beat, last_len, last_note)
    return out


def _curious(c: _Ctx) -> None:
    r = c.rng
    for bar in range(c.bars):
        b0 = bar * 4
        root = c.chord_root(bar, 38)
        c.add(pluck(r, hz(root), c.dur(1.0), 1.0, 0.2), b0, 0.35)
        c.add(pluck(r, hz(root + 7), c.dur(1.0), 1.0, 0.2), b0 + 2, 0.3)
        c.add(pluck(r, hz(root), c.dur(0.5), 0.6, 0.2), b0 + 3.5, 0.22)
        tri = c.chord(bar, 57)
        for i, k in enumerate((0, 1, 2, 1, 0, 1, 2, 1)):
            note = tri[k] + (12 if i == 6 else 0)
            c.add(pluck(r, hz(note), c.dur(0.6), 0.35, 0.5), b0 + i * 0.5, 0.22 if i % 2 else 0.28)
        for bt in (0, 2):
            c.add(drum_kick(n_samples(0.3), 120, 50, 0.15), b0 + bt, 0.18)
        for bt in (1, 3):
            c.add(woodblock(r), b0 + bt, 0.15)
        for i in range(8):
            c.add(shaker(r), b0 + i * 0.5, 0.08 if i % 2 else 0.05)
    for beat, ln, note in _melody(c, R_BUSY, 69, 86):
        c.add(pluck(r, hz(note), c.dur(ln) + 0.3, 0.5, 0.6), beat, 0.38)


def _march(c: _Ctx) -> None:
    r = c.rng
    snare_pat = ((0, 1.0), (1, 0.7), (1.75, 0.5), (2, 0.9), (3, 0.7), (3.25, 0.45), (3.5, 0.55))
    for bar in range(c.bars):
        b0 = bar * 4
        for bt in (0, 2):
            c.add(drum_kick(n_samples(0.4), 110, 45, 0.3), b0 + bt, 0.6)
        pat = snare_pat if bar % 4 != 3 else tuple((3 + i * 0.25, 0.35 + 0.15 * i) for i in range(4)) + snare_pat[:4]
        for bt, g in pat:
            c.add(drum_snare(r, n_samples(0.2), 200, 0.9), b0 + bt, 0.32 * g)
        for bt in (1, 3):
            c.add(drum_hat(r, n_samples(0.4), 0.2), b0 + bt, 0.06)
        root = c.chord_root(bar, 34)
        c.add(brass(r, hz(root), c.dur(0.9)), b0, 0.42)
        c.add(brass(r, hz(root + 7), c.dur(0.9)), b0 + 2, 0.36)
        for bt in (1, 3):
            for note in c.chord(bar, 55):
                c.add(brass(r, hz(note), c.dur(0.5)), b0 + bt, 0.12)
    for beat, ln, note in _melody(c, R_BUSY, 65, 82):
        c.add(brass(r, hz(note), c.dur(ln * 0.92)), beat, 0.28)


def _mystery(c: _Ctx) -> None:
    r = c.rng
    for bar in range(c.bars):
        b0 = bar * 4
        low = c.chord(bar, 40)
        c.add(pad(r, [low[0], low[2], low[0] + 12], c.dur(4) + 1.0, 500.0, 0.8, 1.0), b0, 0.22)
        pr = c.chord_root(bar, 45)
        for i in range(8):
            g = 0.32 if i in (0, 5) else 0.18
            c.add(pluck(r, hz(pr), c.dur(0.45), 0.15, 0.2), b0 + i * 0.5, g)
        for bt in range(4):
            c.add(drum_hat(r, n_samples(0.05), 0.008), b0 + bt, 0.05 if bt % 2 else 0.08)
        if bar % 4 == 0:
            c.add(drum_tom(r, n_samples(1.6), 55.0, 0.8), b0, 0.5)
    for beat, ln, note in _melody(c, R_SPARSE, 69, 88):
        c.add(fm(hz(note), c.dur(ln) + 1.2, 3.5, 2.0, 0.6, None) * decay(n_samples(c.dur(ln) + 1.2), 0.9, 0.002),
              beat, 0.16)


def _upbeat(c: _Ctx) -> None:
    r = c.rng
    for bar in range(c.bars):
        b0 = bar * 4
        for bt in range(4):
            c.add(drum_kick(n_samples(0.3), 140, 50, 0.18), b0 + bt, 0.55)
        for bt in (1, 3):
            c.add(drum_clap(r, n_samples(0.25)), b0 + bt, 0.3)
        for i in range(8):
            c.add(drum_hat(r, n_samples(0.12), 0.05 if i % 2 else 0.02), b0 + i * 0.5, 0.1 if i % 2 else 0.05)
        root = c.chord_root(bar, 36)
        for bt, octv in ((0, 0), (0.75, 0), (1.5, 12), (2, 0), (2.75, 0), (3.5, 12)):
            c.add(lp(bass(hz(root + octv), c.dur(0.4)), 900, 2), b0 + bt, 0.45)
        for bt in (0.5, 1.5, 2.5, 3.5):
            for note in c.chord(bar, 60):
                c.add(fm(hz(note), c.dur(0.35), 1.0, 1.5, 0.2, adsr(n_samples(c.dur(0.35)), 0.003, 0.1, 0.5, 0.06)),
                      b0 + bt, 0.1)
    for beat, ln, note in _melody(c, R_BUSY, 72, 88):
        c.add(marimba(hz(note), c.dur(ln) + 0.3), beat, 0.3)


def _epic(c: _Ctx) -> None:
    r = c.rng
    taiko = ((0, 1.0), (0.75, 0.5), (1.5, 0.6), (2, 0.9), (3, 0.7), (3.5, 0.6))
    for bar in range(c.bars):
        b0 = bar * 4
        tri = c.chord(bar, 50)
        c.add(pad(r, [tri[0] - 12, *tri], c.dur(4) + 0.6, 1600.0, 0.5, 0.8), b0, 0.16)
        root = c.chord_root(bar, 38)
        for i in range(8):
            n = n_samples(c.dur(0.45))
            c.add(lp(detuned_saw(r, hz(root), n, 5.0), 900, 2) * adsr(n, 0.01, 0.1, 0.6, 0.05), b0 + i * 0.5,
                  0.2 if i % 4 == 0 else 0.13)
        for bt, g in taiko:
            c.add(drum_tom(r, n_samples(0.6), 70.0, 0.3), b0 + bt, 0.5 * g)
        if bar % 2 == 0:
            c.add(drum_tom(r, n_samples(1.5), 45.0, 1.0) + drum_kick(n_samples(1.5), 90, 35, 0.5), b0, 0.6)
    for beat, ln, note in _melody(c, R_LONG, 62, 74):
        c.add(brass(r, hz(note), c.dur(ln * 0.95)), beat, 0.2)


LAYERS: dict[str, Callable[[_Ctx], None]] = {
    "curious": _curious, "march": _march, "mystery": _mystery, "upbeat": _upbeat, "epic": _epic,
}


def _spec(mood: str) -> Mood:
    spec = MOODS.get(mood)
    if spec is None:
        raise ValueError(f"unknown mood {mood!r}; known: {', '.join(MOODS)}")
    return spec


def render_loop(mood: str = "curious", *, tempo: float | None = None, seed: int = 0, bars: int = 8) -> Arr:
    """One seamless loop (``bars`` bars of 4/4), peak -3 dBFS. Tiling it has no seam."""
    spec = _spec(mood)
    bpm = float(tempo if tempo is not None else spec.tempo)
    if not 40.0 <= bpm <= 220.0:
        raise ValueError(f"tempo must be 40..220 BPM, got {bpm}")
    if bars < 1:
        raise ValueError(f"bars must be >= 1, got {bars}")
    rng = np.random.default_rng(seed)
    loop_n = round(bars * 4 * 60.0 / bpm * SR)
    buf = np.zeros(loop_n + 4 * SR)
    LAYERS[mood](_Ctx(spec, bpm, bars, rng, buf))
    dry = np.zeros(loop_n)
    for i in range(0, len(buf), loop_n):  # wrap note tails onto the loop start
        seg = buf[i:i + loop_n]
        dry[:len(seg)] += seg
    ir = make_ir(rng, min(spec.reverb_s, loop_n / SR), 6000.0)
    wet = np.fft.irfft(np.fft.rfft(dry) * np.fft.rfft(ir, n=loop_n), n=loop_n)  # circular = wrapped tail
    y = (1 - spec.wet) * dry + spec.wet * wet
    y -= y.mean()
    peak = float(np.max(np.abs(y)))
    if peak < 1e-9:
        raise ValueError(f"mood {mood!r} rendered silence")
    return (y * (10 ** (-3 / 20) / peak)).astype(np.float32)


def drone(mood: str, dur: float, seed: int = 0) -> Arr:
    """Low sustained drone on the key tonic (fundamental + fifth + octave + dark noise), unit RMS."""
    spec = _spec(mood)
    rng = np.random.default_rng(seed + 7919)
    n = n_samples(dur)
    root = spec.root - 24
    while hz(root) < 45.0:
        root += 12
    f = hz(root)
    t = times(n)
    x = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * (f * 1.5 + 0.3) * t)
         + 0.35 * np.sin(2 * np.pi * (f * 2 - 0.2) * t) + 3.0 * lp(rng.standard_normal(n), 150.0, 4))
    x *= 1 + 0.15 * np.sin(2 * np.pi * 0.2 * t)
    x *= ar(n, 0.04, 0.02)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def render(mood: str, length: float, *, tempo: float | None = None, seed: int = 0, stop_at: float | None = None,
           bars: int = 8, drone_db: float = -10.0, fade_out: float = 1.5) -> Arr:
    """Music bed of ``length`` seconds (tiled loop). With ``stop_at`` the music cuts there (20 ms ramp)
    and a low drone ``drone_db`` relative to the music RMS continues to the end."""
    n = n_samples(length)
    loop = render_loop(mood, tempo=tempo, seed=seed, bars=bars).astype(np.float64)
    out = np.tile(loop, math.ceil(n / len(loop)))[:n]
    k0 = min(n, int(0.01 * SR))
    out[:k0] *= np.linspace(0.0, 1.0, k0)
    if stop_at is not None:
        if not (math.isfinite(stop_at) and 0.0 <= stop_at < length):
            raise ValueError(f"stop_at must be within [0, {length}), got {stop_at}")
        k = round(stop_at * SR)
        f = min(k, int(0.02 * SR))
        if f:
            out[k - f:k] *= np.linspace(1.0, 0.0, f)
        out[k:] = 0.0
        if k >= n:
            return out.astype(np.float32)
        level = float(np.sqrt(np.mean(loop ** 2))) * 10 ** (drone_db / 20)
        out[k:] = drone(mood, (n - k) / SR, seed)[: n - k] * level
    kf = min(n // 2, int(fade_out * SR))
    if kf > 1:
        out[n - kf:] *= (1 + np.cos(np.linspace(0.0, np.pi, kf))) / 2
    return out.astype(np.float32)
