#!/usr/bin/env python3
"""Synthesize a music bed for a story short. Deterministic, royalty-free (pure synthesis, no samples).

usage: python music.py music.wav --dur 58.4 [--style march|pluck|tension|wonder] [--bpm 112] [--key C]
                       [--stop 51.2] [--seed 3]

  --style  march   : the cartoon-story default (kick/snare, plucked bass, brass-like pad), curious and bouncy
           pluck   : light pizzicato + soft kick, for explainers and quiet setups
           tension : low pulse + drone, for build-ups and "it gets worse" stretches
           wonder  : slow pad + bell arpeggio, for reveals and night scenes
  --stop   the twist line (seconds): the groove stops there and a low drone carries to the end (the "sting" moment).
The bed is written at a reference level; mix.py sets its final level against the voice.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_io import SR, write_wav  # noqa: E402

NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
        "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
# I - vi - IV - V in semitones from the root (major) for the bright styles; i - VI - iv - V for tension
PROG_MAJ = [(0, 4, 7), (9, 12, 16), (5, 9, 12), (7, 11, 14)]
PROG_MIN = [(0, 3, 7), (8, 12, 15), (5, 8, 12), (7, 11, 14)]


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def env(n: int, a: float, d: float, s: float = 0.0, r: float = 0.05) -> np.ndarray:
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-4), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    tail = int(r * SR)
    if 0 < tail < n:
        e[-tail:] *= np.linspace(1, 0, tail)
    return e


def osc(f: float, n: int, shape: str = "sine", detune: float = 0.0) -> np.ndarray:
    t = np.arange(n) / SR
    if shape == "sine":
        return np.sin(2 * np.pi * f * t)
    if shape == "saw":   # 12 harmonics, band-limited enough for a bed
        return sum(np.sin(2 * np.pi * f * k * t + detune * k) / k for k in range(1, 13)) * 0.55
    if shape == "square":
        return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 12, 2)) * 0.7
    raise ValueError(shape)


def add(bus: np.ndarray, x: np.ndarray, at: int, pan: float = 0.0) -> None:
    if at >= len(bus):
        return
    m = min(len(x), len(bus) - at)
    bus[at:at + m, 0] += x[:m] * (1 - pan)
    bus[at:at + m, 1] += x[:m] * (1 + pan)


def kick(rng):
    n = int(0.25 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(55 + 110 * np.exp(-t * 35)) / SR) * env(n, 0.002, 0.08)


def snare(rng):
    n = int(0.2 * SR)
    return (rng.standard_normal(n) * 0.6 + osc(190, n) * 0.4) * env(n, 0.001, 0.05)


def hat(rng):
    n = int(0.05 * SR); x = rng.standard_normal(n)
    return np.diff(x, prepend=0.0) * env(n, 0.0005, 0.012) * 0.5


def pluck(f: float, dur: float) -> np.ndarray:
    n = int(dur * SR)
    return (osc(f, n, "saw") * 0.6 + osc(f * 2, n) * 0.2) * env(n, 0.003, 0.12, 0.0, 0.03)


def pad(freqs, dur: float, shape: str = "saw") -> np.ndarray:
    n = int(dur * SR)
    x = sum(osc(f, n, shape, detune=0.3 * i) for i, f in enumerate(freqs)) / max(1, len(freqs))
    # soften: running mean as a cheap low-pass
    k = 24
    x = np.convolve(x, np.ones(k) / k, mode="same")
    return x * env(n, 0.25, 9.0, 0.85, 0.3)


def bell(f: float, dur: float) -> np.ndarray:
    n = int(dur * SR)
    return (osc(f, n) + 0.35 * osc(f * 2.76, n) + 0.15 * osc(f * 5.4, n)) * env(n, 0.002, 0.6)


def build(style: str, dur: float, bpm: float, root: int, stop: float | None, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(round(dur * SR))
    bus = np.zeros((n, 2))
    beat = 60.0 / bpm
    bar = beat * 4
    prog = PROG_MIN if style == "tension" else PROG_MAJ
    groove_end = min(dur, stop) if stop is not None else dur
    nbars = int(np.ceil(groove_end / bar))
    base = 48 + root   # C3 + key offset
    for b in range(nbars):
        t0 = b * bar
        ch = prog[b % 4]
        for q in range(4):
            tb = t0 + q * beat
            if tb >= groove_end:
                break
            at = int(tb * SR)
            if style == "march":
                add(bus, kick(rng) * (0.9 if q in (0, 2) else 0.0), at)
                if q in (1, 3):
                    add(bus, snare(rng) * 0.45, at, 0.1)
                add(bus, pluck(hz(base - 12 + ch[0] + (7 if q % 2 else 0)), beat * 0.9) * 0.5, at)
                add(bus, hat(rng) * 0.35, int((tb + beat / 2) * SR), -0.3)
            elif style == "pluck":
                if q == 0:
                    add(bus, kick(rng) * 0.6, at)
                for e8 in range(2):
                    note = base + 12 + ch[(q * 2 + e8) % 3]
                    add(bus, pluck(hz(note), beat * 0.45) * 0.28, int((tb + e8 * beat / 2) * SR), 0.25 * (-1) ** e8)
            elif style == "tension":
                add(bus, kick(rng) * 0.55, at)
                add(bus, pluck(hz(base - 12 + ch[0]), beat * 0.5) * 0.35, int((tb + beat / 2) * SR))
            elif style == "wonder":
                for e8 in range(2):
                    note = base + 24 + ch[(q + e8) % 3]
                    add(bus, bell(hz(note), beat * 2) * 0.12, int((tb + e8 * beat / 2) * SR), 0.3 * (-1) ** q)
        if t0 < groove_end:
            pad_len = min(bar + 0.3, groove_end - t0 + 0.3)
            shape = "sine" if style in ("wonder", "pluck") else "saw"
            add(bus, pad([hz(base + x) for x in ch], pad_len, shape) * (0.22 if style == "march" else 0.3), int(t0 * SR))
    if stop is not None and stop < dur:
        # the twist: groove stops, a low drone on the root carries to the end
        i0 = int(stop * SR)
        m = n - i0
        if m > 0:
            dr = (osc(hz(base - 12), m) * 0.5 + osc(hz(base - 5), m) * 0.25) * env(m, 0.08, 30, 0.9, min(0.5, m / SR / 2))
            add(bus, dr * 0.5, i0)
            fade = int(0.04 * SR)
            bus[i0:i0 + fade] *= np.linspace(1, 0.2, min(fade, n - i0))[:, None]
    # 0.5 s fade-out at the very end so the loop back to frame 0 has no click
    fo = min(n, int(0.5 * SR))
    bus[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return bus / max(np.max(np.abs(bus)), 1e-9) * 0.5


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--style", choices=["march", "pluck", "tension", "wonder"], default="march")
    ap.add_argument("--bpm", type=float, default=112.0)
    ap.add_argument("--key", default="C", help="root note, e.g. C, F#, Bb")
    ap.add_argument("--stop", type=float, default=None, help="twist time in seconds (groove stops, drone continues)")
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    if not (1 <= a.dur <= 600):
        raise SystemExit("--dur must be 1..600 s")
    if not (50 <= a.bpm <= 200):
        raise SystemExit("--bpm must be 50..200")
    if a.key not in NOTE:
        raise SystemExit(f"--key must be one of {', '.join(NOTE)}")
    if a.stop is not None and not (0 < a.stop < a.dur):
        raise SystemExit("--stop must be inside the video (0 < stop < dur)")
    write_wav(a.out, build(a.style, a.dur, a.bpm, NOTE[a.key], a.stop, a.seed))
    print(f"music: {a.style} {a.bpm:g} bpm in {a.key}, {a.dur:.2f} s" + (f", twist stop {a.stop:.2f} s" if a.stop else "") + f" -> {a.out}")


if __name__ == "__main__":
    main()
