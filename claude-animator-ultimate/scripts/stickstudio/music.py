"""Procedural music beds (48 kHz float32, mono or stereo), deterministic by seed, seamlessly loopable.

A loop is ``bars`` bars of 4/4 over a fixed chord progression per mood, arranged like a narrated cartoon
Short: voice-led chords (smallest total motion between bars, guide tones first), a genre bass (walking
pizzicato, oom-pah tuba, bouncy synth, low ostinato), a seeded call/answer melody on chord tones, and
percussion. Every note is humanised (seeded timing and velocity jitter, optional swing) and panned
(constant power). A stereo convolution reverb (decorrelated synthetic IRs) and a zero-phase mastering EQ
(32 Hz high-pass, -1.5 dB mud cut at 320 Hz, -2.5 dB voice pocket at 2.9 kHz, -1.5 dB fizz cut at 11 kHz,
mono lows under 160 Hz) run circularly on the loop, so ``np.tile(loop, k)`` has no seam. With pedalboard
installed a glue stage (2:1 bus compressor, small room) runs over two loop copies, keeping the second, so its
state and tail wrap like the loop too.

``render(..., stop_at=t)`` cuts the music at ``t`` and lets a low drone carry on (the twist-line rule);
``stingers=[...]`` drops a key-matched orchestral hit on the beat nearest each time. ``beat_times`` /
``snap_to_beat`` give the tempo map (beat k sits at k * 60 / BPM from the start of the bed).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import combinations
import math

import numpy as np
from scipy.signal import butter, freqz

from .sfx import (SR, ar, bell, bp, crash, decay, drum_clap, drum_hat, drum_kick, drum_snare, drum_tom, lp,
                  make_ir, n_samples, place, reson, times)

try:  # optional studio DSP (Spotify pedalboard / JUCE) for the music-bus glue
    import pedalboard as pb
except ImportError:  # pragma: no cover - depends on the environment
    pb = None

Arr = np.ndarray
CHORD_TONES: dict[str, tuple[int, ...]] = {
    "maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10), "dom7": (0, 4, 7, 10),
    "6": (0, 4, 7, 9), "madd9": (0, 3, 7, 14),
}


@dataclass(frozen=True)
class Mood:
    tempo: float
    root: int  # MIDI note of the key tonic, melody register
    scale: tuple[int, ...]  # melody scale, semitones above root
    chords: tuple[tuple[int, str], ...]  # one (root offset, quality) per bar, cycled
    reverb_s: float
    wet: float
    swing: float = 0.5  # position of the off-beat eighth inside the beat (0.5 straight, ~0.6 light swing)
    width: float = 1.0  # stereo side gain after mastering


MAJ_PENT = (0, 2, 4, 7, 9)
MIN_PENT = (0, 3, 5, 7, 10)
MOODS: dict[str, Mood] = {
    # D major I-vi-ii-V: pizzicato + marimba over a walking bass
    "curious": Mood(100, 62, MAJ_PENT, ((0, "maj7"), (9, "min7"), (2, "min7"), (7, "dom7")), 1.2, 0.18,
                     width=1.4),
    # Bb major I-IV-V7-I: oom-pah tuba, brass stabs, snare rudiments, glockenspiel + piccolo tune
    "march": Mood(112, 58, (0, 2, 4, 5, 7, 9, 11), ((0, "maj"), (5, "maj"), (7, "dom7"), (0, "maj")), 1.0, 0.15,
                  width=1.5),
    # A minor i-VI-iv-V7: low strings, sub, 3-3-2 muted pulse, ticking, celesta with echo
    "mystery": Mood(76, 57, MIN_PENT, ((0, "madd9"), (8, "maj7"), (5, "min7"), (7, "dom7")), 2.6, 0.32, width=1.2),
    # C major I6-vi7-ii7-V7, light swing: e-piano off-beats, bouncy bass, claps, marimba + whistle
    "upbeat": Mood(118, 60, MAJ_PENT, ((0, "6"), (9, "min7"), (2, "min7"), (7, "dom7")), 1.0, 0.15, swing=0.6,
                    width=1.7),
    # D minor i-VI-III-VII: choir, string ostinato, taiko, brass
    "epic": Mood(88, 50, MIN_PENT, ((0, "min"), (8, "maj"), (3, "maj"), (10, "maj")), 2.2, 0.28, width=1.4),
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


def pizz(rng: np.random.Generator, f: float, dur: float) -> Arr:
    """Pizzicato string: dark short pluck with a body low-pass."""
    x = pluck(rng, f, dur, 0.55 if f < 150 else 0.32, 0.3)
    return lp(x, min(3800.0, f * 9), 2)


def fm(f: float, dur: float, ratio: float, index: float, idx_tau: float, env: Arr | None = None) -> Arr:
    n = n_samples(dur)
    t = times(n)
    mod = index * np.exp(-t / idx_tau) * np.sin(2 * np.pi * f * ratio * t)
    out = np.sin(2 * np.pi * f * t + mod)
    return out * (env if env is not None else adsr(n, 0.003, 0.3, 0.4, 0.15))


def epiano(f: float, dur: float) -> Arr:
    """FM electric piano: 1:1 bell-ish body plus a short 14:1 tine."""
    n = n_samples(dur)
    t = times(n)
    x = fm(f, dur, 1.0, 1.6, 0.4, adsr(n, 0.002, 0.6, 0.3, 0.12))
    if f * 14 < 18000:
        x += np.sin(2 * np.pi * f * 14 * t) * np.exp(-t / 0.012) * 0.12
    return x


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


def strings(rng: np.random.Generator, f: float, dur: float, attack: float = 0.5) -> Arr:
    """Section strings: detuned saws, darkened, slow bow attack."""
    n = n_samples(dur)
    return lp(detuned_saw(rng, f, n, 8.0), min(f * 5, 2200.0), 2) * adsr(n, attack, 0.3, 0.85, 0.8)


def choir(rng: np.random.Generator, f: float, dur: float) -> Arr:
    """'Aah' choir: detuned saws through /a/ formants, slow swell."""
    n = n_samples(dur)
    x = detuned_saw(rng, f, n, 9.0)
    y = reson(x, 700, 6) + 0.6 * reson(x, 1150, 8) + 0.3 * reson(x, 2650, 10)
    return y * adsr(n, 0.6, 0.3, 0.85, 0.9)


def brass(rng: np.random.Generator, f: float, dur: float) -> Arr:
    n = n_samples(dur)
    x = detuned_saw(rng, f, n, 4.0)
    fenv = decay(n, 0.15, 0.03) * 0.7 + 0.3  # filter opens on the attack ("blat")
    lo, hi = lp(x, min(700.0, f * 3), 2), lp(x, min(3200.0, f * 10), 2)
    return (lo + (hi - lo) * fenv) * adsr(n, 0.03, 0.1, 0.8, 0.08)


def flute(rng: np.random.Generator, f: float, dur: float) -> Arr:
    """Whistle / piccolo lead: near-sine with delayed vibrato and a little breath."""
    n = n_samples(dur)
    t = times(n)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.12) / 0.2, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    x = np.sin(ph) + 0.12 * np.sin(2 * ph) + 0.04 * np.sin(3 * ph)
    x += bp(rng.standard_normal(n), f * 0.8, min(f * 3, 15000.0), 2) * 0.05
    return x * adsr(n, 0.035, 0.1, 0.85, 0.07)


def glock(f: float, dur: float) -> Arr:
    return bell(f, n_samples(dur), 0.45)


def bass(f: float, dur: float) -> Arr:
    n = n_samples(dur)
    t = times(n)
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return x * adsr(n, 0.005, 0.1, 0.7, 0.05)


def sub(f: float, dur: float) -> Arr:
    n = n_samples(dur)
    t = times(n)
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * adsr(n, 0.08, 0.2, 0.8, 0.4)


def marimba(f: float, dur: float) -> Arr:
    n = n_samples(dur)
    t = times(n)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) + 0.3 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05)
    if f * 9.8 < 18000:
        x += 0.06 * np.sin(2 * np.pi * 9.8 * f * t) * np.exp(-t / 0.012)  # mallet "tock"
    return x * adsr(n, 0.002, 0.0, 1.0, 0.03)


def woodblock(rng: np.random.Generator, dur: float = 0.08, f: float = 1150.0) -> Arr:
    n = n_samples(dur)
    t = times(n)
    return (np.sin(2 * np.pi * f * t) + 0.3 * lp(rng.standard_normal(n), 4000)) * decay(n, 0.015, 0.0005)


def shaker(rng: np.random.Generator, dur: float = 0.06) -> Arr:
    n = n_samples(dur)
    return drum_hat(rng, n, 0.02) * ar(n, 0.012, 0.03)


# ---------------------------------------------------------------- harmony

def voice_lead(prev: Sequence[int] | None, pcs: Sequence[int], lo: int, hi: int, voices: int) -> list[int]:
    """``voices`` chord tones in [lo, hi] with the smallest total motion from ``prev``.

    Wanted pitch classes: all for triads; root, 3rd and 7th/9th (guide tones, 5th dropped) when a
    4-note chord gets 3 voices. Missing wanted tones and semitone clusters are penalised."""
    pcl = [p % 12 for p in pcs]
    want = [pcl[0], pcl[1], pcl[3]] if voices == 3 and len(pcl) == 4 else pcl[:voices]
    cand = [m for m in range(lo, hi + 1) if m % 12 in pcl]
    if len(cand) < voices:
        raise ValueError(f"range {lo}..{hi} holds only {len(cand)} tones of chord {pcl}, need {voices}")
    centre = (lo + hi) / 2
    best: tuple[int, ...] = tuple(cand[:voices])
    best_cost = math.inf
    for combo in combinations(cand, voices):
        cost = 4.0 * len(set(want) - {m % 12 for m in combo})
        cost += 3.0 * sum(1 for a, b in zip(combo, combo[1:]) if b - a <= 1)
        if prev is not None:
            cost += sum(abs(a - b) for a, b in zip(combo, sorted(prev)))
        else:
            cost += abs(sum(combo) / voices - centre)
        if cost < best_cost:
            best, best_cost = combo, cost
    return list(best)


# ---------------------------------------------------------------- arrangement

def _pan_gains(pan: float) -> tuple[float, float]:
    """Constant-power pan, -1 = left .. +1 = right; centre gives 1.0 per channel."""
    th = (min(1.0, max(-1.0, pan)) + 1) * math.pi / 4
    return math.cos(th) * math.sqrt(2), math.sin(th) * math.sqrt(2)


@dataclass
class _Ctx:
    mood: Mood
    tempo: float
    bars: int
    rng: np.random.Generator
    buf: Arr  # (samples, 2)
    loop_n: int

    @property
    def beat_s(self) -> float:
        return 60.0 / self.tempo

    def add(self, sig: Arr, beat: float, gain: float, pan: float = 0.0, tight: bool = False) -> None:
        """Place a note: swing on off-beat eighths, seeded timing (6 ms, drums 1.5 ms) and velocity jitter."""
        if abs(beat % 1.0 - 0.5) < 1e-9:
            beat += self.mood.swing - 0.5
        sec = beat * self.beat_s + self.rng.normal(0.0, 0.0015 if tight else 0.006)
        g = gain * 10 ** (self.rng.normal(0.0, 0.6 if tight else 1.2) / 20)
        start = round(sec * SR) % self.loop_n  # early notes on beat 0 wrap to the loop end
        lg, rg = _pan_gains(pan)
        place(self.buf[:, 0], sig, start, g * lg)
        place(self.buf[:, 1], sig, start, g * rg)

    def dur(self, beats: float) -> float:
        return beats * self.beat_s

    def chord(self, bar: int, base: int) -> list[int]:
        """Chord tones of this bar, root placed in the octave at/above ``base``."""
        off, q = self.mood.chords[bar % len(self.mood.chords)]
        r = base + (self.mood.root + off - base) % 12
        return [r + i for i in CHORD_TONES[q]]

    def chord_root(self, bar: int, base: int) -> int:
        return self.chord(bar, base)[0]

    def voicings(self, lo: int, hi: int, voices: int) -> list[list[int]]:
        """Voice-led voicing per bar; two passes so the last bar also leads smoothly into bar 0."""
        prev: list[int] | None = None
        out: list[list[int]] = []
        for _ in range(2):
            out = []
            for bar in range(self.bars):
                prev = voice_lead(prev, self.chord(bar, 0), lo, hi, voices)
                out.append(prev)
        return out

    def walk(self, bar: int, lo: int) -> list[int]:
        """Walking bass: root, chord tone, chord/scale tone, chromatic approach into the next bar's root."""
        tones = self.chord(bar, lo)
        root = tones[0]
        nxt = self.chord((bar + 1) % self.bars, lo)[0]
        if self.rng.uniform() < 0.5:
            line = [root, tones[1], tones[2]]
        else:
            line = [root, tones[2], root + 12 if root + 12 - lo < 20 else tones[1]]
        line.append(nxt + (1 if self.rng.uniform() < 0.5 else -1))
        return line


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


def _spread(i: int, k: int, width: float = 0.5) -> float:
    return 0.0 if k <= 1 else -width + 2 * width * i / (k - 1)


def _curious(c: _Ctx) -> None:
    r = c.rng
    chords = c.voicings(55, 72, 3)
    for bar in range(c.bars):
        b0 = bar * 4
        for bt, note in enumerate(c.walk(bar, 36)):
            c.add(pizz(r, hz(note), c.dur(0.95)), b0 + bt, 1.1 if bt == 0 else 0.95, -0.05)
        for bt in (1, 3):
            for i, note in enumerate(chords[bar]):
                c.add(pizz(r, hz(note), c.dur(0.6)), b0 + bt, 0.45, _spread(i, 3, 0.45))
        c.add(marimba(hz(chords[bar][-1] + 12), c.dur(0.5)), b0 + 2.5, 0.09, 0.4)
        c.add(drum_kick(n_samples(0.25), 110, 55, 0.12), b0, 0.24, 0.0, True)
        c.add(drum_kick(n_samples(0.25), 110, 55, 0.12), b0 + 2, 0.17, 0.0, True)
        for i in range(8):
            c.add(shaker(r), b0 + i * 0.5, 0.075 if i % 2 else 0.045, 0.5, True)
        c.add(woodblock(r), b0 + 3, 0.1, -0.5, True)
        c.add(woodblock(r, f=880.0), b0 + 3.5, 0.07, -0.5, True)
    for beat, ln, note in _melody(c, R_BUSY, 69, 86):
        c.add(marimba(hz(note), c.dur(ln) + 0.3), beat, 0.2, 0.2)


def _march(c: _Ctx) -> None:
    r = c.rng
    chords = c.voicings(55, 70, 3)
    snare_pat = ((0, 1.0), (1, 0.7), (1.75, 0.5), (2, 0.9), (3, 0.7), (3.25, 0.45), (3.5, 0.55))
    for bar in range(c.bars):
        b0 = bar * 4
        for bt in (0, 2):
            c.add(drum_kick(n_samples(0.4), 110, 45, 0.3), b0 + bt, 0.32, 0.0, True)
        pat = snare_pat if bar % 4 != 3 else tuple((3 + i * 0.25, 0.35 + 0.15 * i) for i in range(4)) + snare_pat[:4]
        for bt, g in pat:
            c.add(drum_snare(r, n_samples(0.2), 200, 0.9), b0 + bt, 0.3 * g, -0.15, True)
        if bar % 4 == 0:
            c.add(crash(int(r.integers(1 << 30)), 1.6), b0, 0.05, 0.45, True)
        root = c.chord_root(bar, 34)
        c.add(brass(r, hz(root), c.dur(0.9)), b0, 0.45)  # oom
        c.add(brass(r, hz(root - 5), c.dur(0.9)), b0 + 2, 0.4)
        for bt in (1, 3):  # pah
            for i, note in enumerate(chords[bar]):
                c.add(brass(r, hz(note), c.dur(0.45)), b0 + bt, 0.11, _spread(i, 3, 0.5))
    for beat, ln, note in _melody(c, R_BUSY, 70, 86):
        c.add(glock(hz(note + 12), c.dur(ln) + 0.6), beat, 0.22, 0.3)
        c.add(flute(r, hz(note), c.dur(ln * 0.9)), beat, 0.2, -0.2)


def _mystery(c: _Ctx) -> None:
    r = c.rng
    chords = c.voicings(48, 67, 4)
    for bar in range(c.bars):
        b0 = bar * 4
        for i, note in enumerate(chords[bar]):
            c.add(strings(r, hz(note), c.dur(4) + 0.9, 0.8), b0, 0.2, _spread(i, 4, 0.6))
        root = c.chord_root(bar, 33)
        c.add(sub(hz(root), c.dur(4) + 0.3), b0, 0.1)
        pr = c.chord_root(bar, 45)
        for i in range(8):
            g = 0.3 if i in (0, 3, 6) else 0.14  # 3-3-2 pulse
            c.add(pluck(r, hz(pr), c.dur(0.45), 0.15, 0.2), b0 + i * 0.5, g, 0.2)
        for bt in range(4):
            c.add(drum_hat(r, n_samples(0.05), 0.008), b0 + bt, 0.05 if bt % 2 else 0.08, -0.45, True)
        if bar % 2 == 0:
            c.add(drum_tom(r, n_samples(1.6), 55.0, 0.8), b0, 0.22, 0.0, True)
    for beat, ln, note in _melody(c, R_SPARSE, 69, 88):
        n = n_samples(c.dur(ln) + 1.2)
        tone = fm(hz(note), c.dur(ln) + 1.2, 3.5, 2.0, 0.6, None) * decay(n, 0.9, 0.002)
        c.add(tone, beat, 0.22, 0.3)
        c.add(tone, beat + 0.75, 0.06, -0.4)  # dotted-eighth echo on the other side


def _upbeat(c: _Ctx) -> None:
    r = c.rng
    chords = c.voicings(57, 74, 4)
    for bar in range(c.bars):
        b0 = bar * 4
        for bt, g in ((0, 0.38), (2, 0.34), (2.5, 0.15)):
            c.add(drum_kick(n_samples(0.3), 140, 50, 0.18), b0 + bt, g, 0.0, True)
        for bt in (1, 3):
            c.add(drum_clap(r, n_samples(0.25)), b0 + bt, 0.28, 0.1, True)
        for i in range(8):
            c.add(drum_hat(r, n_samples(0.12), 0.05 if i % 2 else 0.02), b0 + i * 0.5, 0.09 if i % 2 else 0.05,
                  0.35, True)
        root = c.chord_root(bar, 36)
        nxt = c.chord_root((bar + 1) % c.bars, 36)
        for bt, note in ((0, root), (1.5, root + 7), (2, root + 12), (3, root + 7), (3.5, nxt - 1)):
            c.add(lp(bass(hz(note), c.dur(0.45)), 900, 2), b0 + bt, 0.32, -0.05)
        for bt in (0.5, 1.5, 2.5, 3.5):
            for i, note in enumerate(chords[bar]):
                c.add(epiano(hz(note), c.dur(0.4)), b0 + bt, 0.12, _spread(i, 4, 0.5))
    for beat, ln, note in _melody(c, R_BUSY, 72, 88):
        c.add(marimba(hz(note), c.dur(ln) + 0.3), beat, 0.3, -0.25)
        c.add(flute(r, hz(note), c.dur(ln * 0.85)), beat, 0.08, 0.3)


def _epic(c: _Ctx) -> None:
    r = c.rng
    chords = c.voicings(50, 69, 4)
    taiko = ((0, 1.0), (0.75, 0.5), (1.5, 0.6), (2, 0.9), (3, 0.7), (3.5, 0.6))
    for bar in range(c.bars):
        b0 = bar * 4
        for i, note in enumerate(chords[bar]):
            c.add(choir(r, hz(note), c.dur(4) + 0.8), b0, 0.22, _spread(i, 4, 0.7))
        root = c.chord_root(bar, 38)
        for i in range(8):
            n = n_samples(c.dur(0.45))
            note = root + (12 if i in (3, 7) else 0)
            c.add(lp(detuned_saw(r, hz(note), n, 5.0), 900, 2) * adsr(n, 0.01, 0.1, 0.6, 0.05), b0 + i * 0.5,
                  0.2 if i % 4 == 0 else 0.13, -0.3 if i % 2 else 0.3)
        for bt, g in taiko:
            c.add(drum_tom(r, n_samples(0.6), 70.0, 0.3), b0 + bt, 0.26 * g, 0.0, True)
        if bar % 2 == 0:
            c.add(drum_tom(r, n_samples(1.5), 45.0, 1.0) + drum_kick(n_samples(1.5), 90, 35, 0.5), b0, 0.22, 0.0, True)
    for beat, ln, note in _melody(c, R_LONG, 62, 74):
        c.add(brass(r, hz(note), c.dur(ln * 0.95)), beat, 0.3)


LAYERS: dict[str, Callable[[_Ctx], None]] = {
    "curious": _curious, "march": _march, "mystery": _mystery, "upbeat": _upbeat, "epic": _epic,
}


# ---------------------------------------------------------------- mastering

def peq(f0: float, gain_db: float, q: float) -> tuple[list[float], list[float]]:
    """RBJ peaking-EQ biquad."""
    a_ = 10 ** (gain_db / 40)
    w = 2 * math.pi * f0 / SR
    al, cw = math.sin(w) / (2 * q), math.cos(w)
    return [1 + al * a_, -2 * cw, 1 - al * a_], [1 + al / a_, -2 * cw, 1 - al / a_]


MASTER_EQ: tuple[tuple[float, float, float], ...] = ((320.0, -1.5, 0.8), (2900.0, -2.5, 0.9), (11000.0, -1.5, 0.7))


def _eq_gain(f: Arr) -> Arr:
    """Zero-phase magnitude of the mastering chain at frequencies ``f``."""
    b, a = butter(2, 32.0, "high", fs=SR)
    g = np.abs(freqz(b, a, worN=f, fs=SR)[1])
    for f0, gdb, q in MASTER_EQ:
        g *= np.abs(freqz(*peq(f0, gdb, q), worN=f, fs=SR)[1])
    return g


def _glue(y: Arr) -> Arr:
    """Music-bus glue (pedalboard): 2:1 compressor, 30 ms / 250 ms, plus a small room. Loop-safe: processed
    over two copies of the loop and the second kept (compressor state and room tail carry over the seam)."""
    if pb is None:
        return y
    ref = float(np.sqrt(np.mean(y ** 2)))
    if ref < 1e-9:
        return y
    k = 10 ** (-18 / 20) / ref  # RMS -18 dBFS so the (peak-detecting) threshold is meaningful
    board = pb.Pedalboard([pb.Compressor(threshold_db=-12.0, ratio=2.0, attack_ms=30.0, release_ms=250.0),
                           pb.Reverb(room_size=0.22, damping=0.55, wet_level=0.06, dry_level=1.0, width=0.5)])
    two = (np.concatenate([y, y]) * k).T.astype(np.float32)
    return board(two, SR).T[len(y):].astype(np.float64) / k


def _master(y: Arr, width: float) -> Arr:
    """Circular (loop-safe) EQ + mono lows + side gain, gentle saturation, peak -3 dBFS."""
    n = len(y)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = np.fft.rfft(y, axis=0) * _eq_gain(f)[:, None]
    mid, side = (spec[:, 0] + spec[:, 1]) / 2, (spec[:, 0] - spec[:, 1]) / 2
    side *= width * (f / 160.0) ** 2 / (1 + (f / 160.0) ** 2)
    out = np.stack([np.fft.irfft(mid + side, n), np.fft.irfft(mid - side, n)], axis=1)
    out -= out.mean(axis=0)
    pk = float(np.max(np.abs(out)))
    if pk < 1e-9:
        return out
    out = np.tanh(1.3 * out / pk) / math.tanh(1.3)
    out -= out.mean(axis=0)
    return out * (10 ** (-3 / 20) / float(np.max(np.abs(out))))


# ---------------------------------------------------------------- public API

def _spec(mood: str) -> Mood:
    spec = MOODS.get(mood)
    if spec is None:
        raise ValueError(f"unknown mood {mood!r}; known: {', '.join(MOODS)}")
    return spec


def _bpm(mood: str, tempo: float | None) -> float:
    bpm = float(tempo if tempo is not None else _spec(mood).tempo)
    if not (math.isfinite(bpm) and 40.0 <= bpm <= 220.0):
        raise ValueError(f"tempo must be 40..220 BPM, got {bpm}")
    return bpm


def beat_times(mood: str, tempo: float | None, length: float, every: float = 1.0) -> list[float]:
    """Tempo map: times (s) of every ``every`` beats in a bed of ``length`` s (4.0 = bar lines)."""
    if not (math.isfinite(length) and length > 0):
        raise ValueError(f"length must be positive seconds, got {length}")
    if not (math.isfinite(every) and every > 0):
        raise ValueError(f"every must be a positive number of beats, got {every}")
    step = every * 60.0 / _bpm(mood, tempo)
    return [k * step for k in range(int(length / step + 1e-9) + 1) if k * step < length]


def snap_to_beat(t: float, mood: str, tempo: float | None = None, every: float = 1.0) -> float:
    """Nearest grid time to ``t`` (``every`` beats; 0.5 = eighths, 4.0 = bars)."""
    if not (math.isfinite(t) and t >= 0):
        raise ValueError(f"t must be a non-negative time, got {t}")
    if not (math.isfinite(every) and every > 0):
        raise ValueError(f"every must be a positive number of beats, got {every}")
    step = every * 60.0 / _bpm(mood, tempo)
    return round(t / step) * step


def render_loop(mood: str = "curious", *, tempo: float | None = None, seed: int = 0, bars: int = 8,
                stereo: bool = False) -> Arr:
    """One seamless loop (``bars`` bars of 4/4), peak -3 dBFS; shape (n,) or (n, 2) with ``stereo``."""
    spec = _spec(mood)
    bpm = _bpm(mood, tempo)
    if bars < 1:
        raise ValueError(f"bars must be >= 1, got {bars}")
    rng = np.random.default_rng(seed)
    loop_n = round(bars * 4 * 60.0 / bpm * SR)
    buf = np.zeros((loop_n + 6 * SR, 2))
    LAYERS[mood](_Ctx(spec, bpm, bars, rng, buf, loop_n))
    dry = np.zeros((loop_n, 2))
    for i in range(0, len(buf), loop_n):  # wrap note tails onto the loop start
        seg = buf[i:i + loop_n]
        dry[:len(seg)] += seg
    rs = min(spec.reverb_s, loop_n / SR)
    irs = np.stack([np.fft.rfft(make_ir(rng, rs, 6000.0), n=loop_n) for _ in range(2)], axis=1)
    wet = np.fft.irfft(np.fft.rfft(dry, axis=0) * irs, n=loop_n, axis=0)  # circular = wrapped tail
    y = _master(_glue((1 - spec.wet) * dry + spec.wet * wet), spec.width)
    if float(np.max(np.abs(y))) < 1e-9:
        raise ValueError(f"mood {mood!r} rendered silence")
    if stereo:
        return y.astype(np.float32)
    mono = y.mean(axis=1)
    mono -= mono.mean()
    return (mono * (10 ** (-3 / 20) / float(np.max(np.abs(mono))))).astype(np.float32)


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


def stinger(mood: str, seed: int = 0) -> Arr:
    """Key-matched orchestral hit (tonic-chord brass stab + timpani boom + cymbal), (n, 2), peak -1 dBFS."""
    spec = _spec(mood)
    rng = np.random.default_rng(seed + 104729)
    n = n_samples(2.2)
    off, q = spec.chords[0]
    root = spec.root + off - 12
    notes = [root - 12, *(root + i for i in CHORD_TONES[q][:3]), root + 12]
    dry = np.zeros((n, 2))
    for i, m in enumerate(notes):
        lg, rg = _pan_gains(_spread(i, len(notes), 0.5))
        s = brass(rng, hz(m), 0.32)
        place(dry[:, 0], s, 0, 0.3 * lg)
        place(dry[:, 1], s, 0, 0.3 * rg)
    boom = drum_tom(rng, n, hz(root - 12), 0.6) + drum_kick(n, 90, 38, 0.5)
    cym = crash(int(rng.integers(1 << 30)), 2.2)[:n] * 0.12
    dry[:, 0] += boom * 0.6 + cym * 0.7
    dry[:, 1] += boom * 0.6 + cym * 1.0
    wet = np.stack([np.convolve(dry[:, k], make_ir(rng, 1.6, 5000.0))[:n] for k in range(2)], axis=1)
    y = 0.7 * dry + 0.3 * wet
    y[-int(0.3 * SR):] *= np.linspace(1.0, 0.0, int(0.3 * SR))[:, None]
    y -= y.mean(axis=0)
    return (y * (10 ** (-1 / 20) / float(np.max(np.abs(y))))).astype(np.float32)


def render(mood: str, length: float, *, tempo: float | None = None, seed: int = 0, stop_at: float | None = None,
           bars: int = 8, drone_db: float = -10.0, fade_out: float = 1.5, stereo: bool = False,
           stingers: Sequence[float] = (), stinger_db: float = 3.0,
           gaps: Sequence[tuple[float, float]] = ()) -> Arr:
    """Music bed of ``length`` seconds (tiled loop). With ``stop_at`` the music cuts there (20 ms ramp)
    and a low drone ``drone_db`` relative to the music RMS continues to the end. Each time in
    ``stingers`` gets a hit on the nearest beat, ``stinger_db`` over the music RMS. Each (start, end) in ``gaps``
    is silence (15 ms ramps): the punchline beat (viral-playbook: 0.3-0.8 s of nothing sells the joke)."""
    n = n_samples(length)
    bpm = _bpm(mood, tempo)
    loop = render_loop(mood, tempo=bpm, seed=seed, bars=bars, stereo=True).astype(np.float64)
    out = np.tile(loop, (math.ceil(n / len(loop)), 1))[:n]
    k0 = min(n, int(0.01 * SR))
    out[:k0] *= np.linspace(0.0, 1.0, k0)[:, None]
    level = float(np.sqrt(np.mean(loop ** 2)))
    if stop_at is not None:
        if not (math.isfinite(stop_at) and 0.0 <= stop_at < length):
            raise ValueError(f"stop_at must be within [0, {length}), got {stop_at}")
        k = round(stop_at * SR)
        f = min(k, int(0.02 * SR))
        if f:
            out[k - f:k] *= np.linspace(1.0, 0.0, f)[:, None]
        out[k:] = 0.0
        if k < n:
            d = (n - k) / SR
            pair = np.stack([drone(mood, d, seed)[: n - k], drone(mood, d, seed + 1)[: n - k]], axis=1)
            out[k:] = pair * level * 10 ** (drone_db / 20)
    for t in stingers:
        if not (math.isfinite(t) and 0.0 <= t < length):
            raise ValueError(f"stinger time must be within [0, {length}), got {t}")
        hit = stinger(mood, seed + round(t * 1000)).astype(np.float64)
        g = level * 10 ** (stinger_db / 20) / (float(np.sqrt(np.mean(hit[: SR // 2] ** 2))) + 1e-12)
        at = round(snap_to_beat(t, mood, bpm) * SR)
        for ch in range(2):
            place(out[:, ch], hit[:, ch], at, g)
    if gaps:
        g = np.ones(n)
        r = max(1, int(0.015 * SR))
        ramp = (1 - np.cos(np.linspace(0.0, np.pi, r))) / 2  # 0 -> 1
        for a, b in gaps:
            if not (math.isfinite(a) and math.isfinite(b) and 0.0 <= a < b):
                raise ValueError(f"gap must be 0 <= start < end, got ({a}, {b})")
            ka, kb = min(n, round(a * SR)), min(n, round(b * SR))
            g[ka:kb] = 0.0
            lo = max(0, ka - r)
            g[lo:ka] = np.minimum(g[lo:ka], ramp[::-1][r - (ka - lo):])
            hi = min(n, kb + r)
            g[kb:hi] = np.minimum(g[kb:hi], ramp[:hi - kb])
        out *= g[:, None]
    kf = min(n // 2, int(fade_out * SR))
    if kf > 1:
        out[n - kf:] *= ((1 + np.cos(np.linspace(0.0, np.pi, kf))) / 2)[:, None]
    return (out if stereo else out.mean(axis=1)).astype(np.float32)
