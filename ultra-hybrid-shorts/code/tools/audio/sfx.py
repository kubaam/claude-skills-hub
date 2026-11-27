#!/usr/bin/env python3
"""Synthesize the SFX stem from a cue list. Deterministic: the same cues always give the same file.

usage: python sfx.py cues.json sfx.wav --dur SECONDS [--seed 7]

cues.json: [{"t": 1.23, "kind": "whoosh", "gain": 1.0, "len": 0.5}, ...]
  t     seconds (picture time; put hits 0-2 frames BEFORE the visual impact so they feel in sync)
  kind  one of KINDS below
  gain  linear, default 1.0 (0..4)
  len   seconds, optional, overrides the kind's default length (0.03..6)
Kinds: whoosh, whoosh_up, thunk, pop, ting, sting, rumble, crash, click, boing, splash, scrape, tick, riser, swell
The stem is written un-normalised at a fixed reference level; mix.py sets its final level against the voice.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_io import SR, write_wav  # noqa: E402


def _env(n: int, a: float, r: float) -> np.ndarray:
    """attack (s) / exponential release (s) envelope of n samples"""
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    return att * np.exp(-np.maximum(t - a, 0) / max(r, 1e-4))


def _noise(n: int, rng: np.random.Generator) -> np.ndarray:
    return rng.standard_normal(n)


def _onepole(x: np.ndarray, cutoff_hz: np.ndarray | float, high: bool = False) -> np.ndarray:
    """time-varying one-pole low/high-pass (vectorised per block of 64 samples)"""
    c = np.broadcast_to(np.asarray(cutoff_hz, dtype=np.float64), x.shape)
    y = np.empty_like(x)
    s = 0.0
    for i0 in range(0, len(x), 64):
        i1 = min(len(x), i0 + 64)
        a = 1.0 - np.exp(-2 * np.pi * float(c[i0]) / SR)
        for i in range(i0, i1):
            s += a * (x[i] - s)
            y[i] = s
    return x - y if high else y


def _sine(f: np.ndarray | float, n: int) -> np.ndarray:
    ph = np.cumsum(np.broadcast_to(np.asarray(f, dtype=np.float64), (n,)) / SR)
    return np.sin(2 * np.pi * ph)


def synth(kind: str, length: float | None, rng: np.random.Generator) -> np.ndarray:
    L = {"whoosh": 0.5, "whoosh_up": 0.6, "thunk": 0.35, "pop": 0.12, "ting": 1.2, "sting": 1.8, "rumble": 1.6,
         "crash": 1.4, "click": 0.04, "boing": 0.5, "splash": 0.9, "scrape": 0.7, "tick": 0.03, "riser": 1.5,
         "swell": 1.2}[kind]
    n = int(SR * (length if length is not None else L))
    t = np.arange(n) / SR
    u = t / max(t[-1], 1e-6)
    if kind in ("whoosh", "whoosh_up"):
        bell = np.sin(np.pi * u) ** 2
        sweep = 300 + 2600 * (u if kind == "whoosh_up" else np.sin(np.pi * u))
        x = _onepole(_noise(n, rng), sweep) * bell * 2.2
    elif kind == "thunk":
        x = _sine(90 * np.exp(-t * 18) + 45, n) * _env(n, 0.002, 0.09) + _onepole(_noise(n, rng), 900) * _env(n, 0.001, 0.02) * 0.6
    elif kind == "pop":
        x = _sine(900 * np.exp(-t * 30) + 300, n) * _env(n, 0.001, 0.03)
    elif kind == "ting":
        x = sum(_sine(f, n) * w * _env(n, 0.001, 0.35 / (1 + k)) for k, (f, w) in
                enumerate([(1760, 0.6), (2637, 0.3), (3520, 0.18), (4699, 0.1)]))
    elif kind == "sting":
        x = (sum(_sine(f, n) for f in (55, 82.4, 110, 164.8)) * 0.3 * _env(n, 0.005, 0.7)
             + _onepole(_noise(n, rng), 400) * _env(n, 0.002, 0.12) * 0.8)
    elif kind == "rumble":
        x = _onepole(_noise(n, rng), 120) * 3.0 * np.sin(np.pi * np.clip(u * 1.3, 0, 1)) ** 0.7
    elif kind == "crash":
        x = (_onepole(_noise(n, rng), 5000 * np.exp(-t * 3) + 300) * _env(n, 0.002, 0.35) * 1.4
             + _sine(60 * np.exp(-t * 6) + 35, n) * _env(n, 0.002, 0.25))
    elif kind in ("click", "tick"):
        x = _onepole(_noise(n, rng), 6000, high=True) * _env(n, 0.0005, 0.006 if kind == "click" else 0.004)
    elif kind == "boing":
        x = _sine(220 + 140 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 5), n) * _env(n, 0.002, 0.18)
    elif kind == "splash":
        x = _onepole(_noise(n, rng), 3500 * np.exp(-t * 4) + 500) * _env(n, 0.004, 0.25) * 1.5
    elif kind == "scrape":
        x = _onepole(_noise(n, rng) * (1 + 0.8 * np.sin(2 * np.pi * 37 * t)), 2200) * np.sin(np.pi * u) * 1.3
    elif kind == "riser":
        x = (_onepole(_noise(n, rng), 200 + 5000 * u ** 2) * u ** 1.5 * 1.6 + _sine(110 + 330 * u ** 2, n) * u ** 2 * 0.25)
    elif kind == "swell":
        x = sum(_sine(f, n) for f in (220, 277.2, 329.6)) * 0.25 * np.sin(np.pi * u) ** 1.5
    else:
        raise ValueError(kind)
    # 3 ms fades so nothing clicks at the edges
    f = min(n // 2, int(0.003 * SR))
    if f > 0:
        ramp = np.linspace(0, 1, f)
        x[:f] *= ramp
        x[-f:] *= ramp[::-1]
    return x.astype(np.float64)


KINDS = ("whoosh", "whoosh_up", "thunk", "pop", "ting", "sting", "rumble", "crash", "click", "boing", "splash",
         "scrape", "tick", "riser", "swell")


def load_cues(path: Path, dur: float) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise SystemExit(f"cannot read cues {path}: {e}")
    if not isinstance(data, list):
        raise SystemExit("cues.json must be a JSON array of objects")
    out = []
    for i, c in enumerate(data):
        if not isinstance(c, dict):
            raise SystemExit(f"cue {i}: must be an object")
        k, t = c.get("kind"), c.get("t")
        if k not in KINDS:
            raise SystemExit(f"cue {i}: unknown kind {k!r}; use one of {', '.join(KINDS)}")
        if not isinstance(t, (int, float)) or not (0 <= t < dur):
            raise SystemExit(f"cue {i}: t={t!r} must be a number in [0, {dur})")
        g = c.get("gain", 1.0)
        if not isinstance(g, (int, float)) or not (0 <= g <= 4):
            raise SystemExit(f"cue {i}: gain {g!r} must be in [0, 4]")
        ln = c.get("len")
        if ln is not None and (not isinstance(ln, (int, float)) or not (0.03 <= ln <= 6)):
            raise SystemExit(f"cue {i}: len {ln!r} must be in [0.03, 6] seconds")
        out.append({"t": float(t), "kind": k, "gain": float(g), "len": None if ln is None else float(ln)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cues", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--dur", type=float, required=True, help="stem length in seconds (= video length)")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    if not (0.5 <= a.dur <= 600):
        raise SystemExit("--dur must be between 0.5 and 600 s")
    cues = load_cues(a.cues, a.dur)
    n = int(round(a.dur * SR))
    bus = np.zeros((n, 2))
    for i, c in enumerate(cues):
        rng = np.random.default_rng(a.seed * 1000 + i)   # per-cue seed: editing one cue never changes the others
        x = synth(c["kind"], c["len"], rng)
        x = x / max(np.max(np.abs(x)), 1e-9) * 0.5 * c["gain"]
        pan = 0.12 * np.sin(i * 2.399)                   # gentle deterministic stereo spread
        i0 = int(round(c["t"] * SR))
        i1 = min(n, i0 + len(x))
        seg = x[: i1 - i0]
        bus[i0:i1, 0] += seg * (1 - pan)
        bus[i0:i1, 1] += seg * (1 + pan)
    write_wav(a.out, bus * 0.5)
    print(f"sfx: {len(cues)} cues -> {a.out} ({a.dur:.2f} s)")


if __name__ == "__main__":
    main()
