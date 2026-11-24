"""Easing curves, interpolation and deterministic noise (no global RNG anywhere)."""

from __future__ import annotations

from collections.abc import Callable
import math

EaseFn = Callable[[float], float]


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else hi if v > hi else v


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def linear(t: float) -> float:
    return t


def in_quad(t: float) -> float:
    return t * t


def out_quad(t: float) -> float:
    return 1 - (1 - t) * (1 - t)


def in_out_quad(t: float) -> float:
    return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2


def in_cubic(t: float) -> float:
    return t * t * t


def out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def in_out_cubic(t: float) -> float:
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def in_out_sine(t: float) -> float:
    return -(math.cos(math.pi * t) - 1) / 2


def out_expo(t: float) -> float:
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def in_back(t: float) -> float:
    """Anticipation: dips below 0 before moving (wind-up)."""
    c1 = 1.70158
    return (c1 + 1) * t ** 3 - c1 * t * t


def out_back(t: float) -> float:
    """Overshoot then settle (follow-through)."""
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def in_out_back(t: float) -> float:
    c2 = 1.70158 * 1.525
    if t < 0.5:
        return ((2 * t) ** 2 * ((c2 + 1) * 2 * t - c2)) / 2
    return ((2 * t - 2) ** 2 * ((c2 + 1) * (t * 2 - 2) + c2) + 2) / 2


def out_elastic(t: float) -> float:
    if t <= 0 or t >= 1:
        return clamp(t)
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi) / 3) + 1


def out_bounce(t: float) -> float:
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1:
        return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def snap(t: float) -> float:
    """Cartoon snap: fast in, hard hold (pose-to-pose)."""
    return out_expo(t)


EASES: dict[str, EaseFn] = {
    "linear": linear,
    "in_quad": in_quad,
    "out_quad": out_quad,
    "in_out_quad": in_out_quad,
    "in_cubic": in_cubic,
    "out_cubic": out_cubic,
    "in_out_cubic": in_out_cubic,
    "in_out_sine": in_out_sine,
    "out_expo": out_expo,
    "in_back": in_back,
    "out_back": out_back,
    "in_out_back": in_out_back,
    "out_elastic": out_elastic,
    "out_bounce": out_bounce,
    "snap": snap,
}


def get_ease(name: str) -> EaseFn:
    try:
        return EASES[name]
    except KeyError as exc:
        raise ValueError(f"unknown ease {name!r}; known: {', '.join(sorted(EASES))}") from exc


def progress(t: float, start: float, dur: float, ease: str = "in_out_cubic") -> float:
    """Eased 0..1 progress of time t through window [start, start+dur]."""
    if dur <= 0:
        return 1.0 if t >= start else 0.0
    return get_ease(ease)(clamp((t - start) / dur))


def hash01(*keys: float | int | str) -> float:
    """Stable pseudo-random value in [0,1) from any keys (FNV-1a over repr)."""
    h = 2166136261
    for k in keys:
        for ch in repr(k).encode("utf-8"):
            h ^= ch
            h = (h * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    h ^= h >> 15
    return h / 4294967296.0


def noise1(x: float, seed: int | str = 0) -> float:
    """Smooth 1D value noise in [-1,1], deterministic per seed."""
    i = math.floor(x)
    f = x - i
    a = hash01(seed, i) * 2 - 1
    b = hash01(seed, i + 1) * 2 - 1
    u = f * f * (3 - 2 * f)
    return a + (b - a) * u


def osc(t: float, hz: float, phase: float = 0.0) -> float:
    return math.sin(2 * math.pi * (hz * t + phase))
