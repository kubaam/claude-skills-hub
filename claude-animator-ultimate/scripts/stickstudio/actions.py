"""Procedural motion: pose keyframe tracks, gait cycles with IK foot planting, jump, additive layers,
blinks and lip-sync. Every function is a pure function of time (+ seed), so frames render in any order.

Units: character heights. IK targets are facing-normalised (+x = forward), ground y = 0 (see rig.solve).
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from .ease import clamp, get_ease, hash01, lerp, noise1
from .poses import resolve_pose
from .rig import Pose, Proportions, add, blend, full_pose, solve

Vec = tuple[float, float]


@dataclass(frozen=True)
class Motion:
    pose: Pose
    ik: dict[str, Vec] | None = None
    dx: float = 0.0  # forward travel in character heights since the action started


@dataclass(frozen=True)
class PoseKey:
    t: float
    pose: Pose
    ease: str = "in_out_cubic"  # easing used to arrive at this key


def pose_key(t: float, pose: str | Pose, ease: str = "in_out_cubic") -> PoseKey:
    get_ease(ease)  # validate early
    return PoseKey(t, resolve_pose(pose), ease)


def pose_at(keys: list[PoseKey], t: float) -> Pose:
    """Pose-to-pose interpolation; holds the first/last key outside the range."""
    if not keys:
        raise ValueError("pose track needs at least one key")
    ks = sorted(keys, key=lambda k: k.t)
    if t <= ks[0].t:
        return dict(ks[0].pose)
    for a, b in zip(ks, ks[1:]):
        if t <= b.t:
            span = b.t - a.t
            p = get_ease(b.ease)(clamp((t - a.t) / span)) if span > 0 else 1.0
            return blend(a.pose, b.pose, p)
    return dict(ks[-1].pose)


# ---- additive layers (add with rig.add) -------------------------------------
def breathe(t: float, seed: int | str = 0, amount: float = 1.0) -> Pose:
    b = math.sin(t * 2 * math.pi * 0.28 + hash01(seed, "br") * 6.28)
    return {
        "torso": 1.2 * amount * b,
        "head": 2.0 * amount * noise1(t * 0.35, f"{seed}h"),
        "sh_f": 2.0 * amount * b, "sh_b": 2.0 * amount * b,
        "sq": 1 + 0.006 * amount * b,
    }


def talk_gesture(t: float, seed: int | str = 0, energy: float = 1.0) -> Pose:
    """Beat gestures while speaking: forearm/upper-arm drift + small nods."""
    return {
        "sh_f": 14 * energy * noise1(t * 1.4, f"{seed}a"),
        "el_f": 22 * energy * noise1(t * 1.9, f"{seed}b"),
        "sh_b": 6 * energy * noise1(t * 1.1, f"{seed}c"),
        "head": 4 * energy * noise1(t * 2.3, f"{seed}d"),
        "torso": 1.5 * energy * noise1(t * 0.9, f"{seed}e"),
    }


def wave_layer(t: float, hz: float = 2.2, amount: float = 1.0) -> Pose:
    return {"el_f": 28 * amount * math.sin(t * hz * 2 * math.pi)}


def nod_layer(t: float, t0: float, dur: float = 0.5, amount: float = 1.0) -> Pose:
    if not t0 <= t < t0 + dur:
        return {}
    q = (t - t0) / dur
    return {"head": 14 * amount * math.sin(q * 2 * math.pi) * (1 - q)}


def tremble_layer(t: float, amount: float = 1.0, seed: int | str = 0) -> Pose:
    return {"x": 0.006 * amount * noise1(t * 30, f"{seed}tx"), "torso": 1.5 * amount * noise1(t * 25, f"{seed}tt")}


def recoil(t: float, t0: float, strength: float = 1.0, dur: float = 0.7) -> Pose:
    """Hit reaction: snap back, elastic settle."""
    if not t0 <= t < t0 + dur:
        return {}
    q = (t - t0) / dur
    k = math.exp(-5 * q) * math.cos(q * 9)
    return {"torso": -22 * strength * k, "head": -18 * strength * k, "x": -0.05 * strength * (1 - math.exp(-8 * q))}


# ---- gaits ---------------------------------------------------------------------
@dataclass(frozen=True)
class Gait:
    cycle: float        # forward travel per full cycle (2 steps), character heights
    stance: float       # fraction of the cycle a foot is planted
    lift: float         # swing foot clearance
    torso: float        # forward lean, degrees
    arm_swing: float    # degrees at full stride
    elbow: float        # base elbow bend
    bob: float          # hip bob amplitude
    crouch: float       # extra hip drop


GAITS: dict[str, Gait] = {
    "walk": Gait(cycle=0.62, stance=0.6, lift=0.07, torso=4, arm_swing=28, elbow=18, bob=0.012, crouch=0.0),
    "run": Gait(cycle=1.25, stance=0.30, lift=0.16, torso=15, arm_swing=55, elbow=95, bob=0.03, crouch=0.035),
    "sneak": Gait(cycle=0.45, stance=0.65, lift=0.08, torso=22, arm_swing=12, elbow=80, bob=0.008, crouch=0.09),
    "march": Gait(cycle=0.6, stance=0.55, lift=0.13, torso=0, arm_swing=45, elbow=5, bob=0.015, crouch=0.0),
}


def _foot(p: float, g: Gait) -> tuple[float, float, float]:
    """Foot (x, lift, normalised x in -1..1) relative to the hip's ground point for leg phase p in [0,1)."""
    half = g.cycle * g.stance / 2
    if p < g.stance:  # planted: moves back exactly as fast as the body moves forward
        q = p / g.stance
        x = half * (1 - 2 * q)
        return x, 0.0, x / half if half else 0.0
    q = (p - g.stance) / (1 - g.stance)
    s = 0.5 - 0.5 * math.cos(math.pi * q)
    x = -half + 2 * half * s
    return x, g.lift * math.sin(math.pi * q), x / half if half else 0.0


def gait(t: float, speed: float, kind: str = "walk", prop: Proportions = Proportions(), t0: float = 0.0) -> Motion:
    """Locomotion at `speed` character-heights/second. Feet stay planted in world space during stance."""
    try:
        g = GAITS[kind]
    except KeyError as exc:
        raise ValueError(f"unknown gait {kind!r}; known: {', '.join(GAITS)}") from exc
    dist = max(0.0, t - t0) * speed
    phase = (dist / g.cycle) % 1.0
    fx_f, lift_f, n_f = _foot(phase, g)
    fx_b, lift_b, n_b = _foot((phase + 0.5) % 1.0, g)
    leg = prop.thigh + prop.shin
    half = g.cycle * g.stance / 2
    reach_h = math.sqrt(max(leg * leg - half * half, 0.0)) * 0.985
    hip_h = min(leg * 0.97, reach_h) - g.crouch - g.bob * (0.5 + 0.5 * math.cos(4 * math.pi * phase))
    base = full_pose({
        "torso": g.torso, "head": -g.torso * 0.5,
        "sh_f": g.arm_swing * n_b, "el_f": g.elbow, "sh_b": g.arm_swing * n_f, "el_b": g.elbow,
    })
    stand_hip = -solve(base, 1, prop).pts["hip"][1]  # straight legs -> hip height after grounding
    drop = stand_hip - hip_h
    base["y"] = drop
    ik = {"leg_f": (fx_f, -drop - lift_f), "leg_b": (fx_b, -drop - lift_b)}
    return Motion(base, ik, dist)


# ---- one-shot actions -------------------------------------------------------------
def jump(t: float, t0: float = 0.0, dur: float = 1.1, height: float = 0.35) -> Motion:
    """Anticipation crouch -> stretched take-off -> airborne arc -> squash landing -> recover."""
    q = clamp((t - t0) / dur)
    stand, crouch, air, land = (resolve_pose(n) for n in ("stand", "crouch", "jump_air", "land"))
    if q < 0.22:
        p = get_ease("in_out_sine")(q / 0.22)
        pose = blend(stand, crouch, p)
        pose["sq"] = lerp(1.0, 0.9, p)
    elif q < 0.72:
        p = (q - 0.22) / 0.5
        pose = blend(crouch, air, get_ease("out_cubic")(min(1.0, p * 3)))
        pose["y"] = -height * 4 * p * (1 - p)
        pose["sq"] = 1 + 0.1 * max(0.0, 1 - p * 4) - 0.03 * max(0.0, p * 4 - 3)
    elif q < 0.86:
        p = (q - 0.72) / 0.14
        pose = blend(air, land, get_ease("out_quad")(p))
        pose["sq"] = lerp(1.0, 0.86, math.sin(p * math.pi / 2))
    else:
        p = get_ease("out_back")((q - 0.86) / 0.14)
        pose = blend(land, stand, p)
        pose["sq"] = lerp(0.86, 1.0, clamp(p))
    return Motion(pose)


def fall_down(t: float, t0: float = 0.0, dur: float = 0.9) -> Motion:
    q = clamp((t - t0) / dur)
    a, b, c = resolve_pose("surprised"), resolve_pose("fall_back"), resolve_pose("knocked_out")
    if q < 0.45:
        return Motion(blend(a, b, get_ease("in_quad")(q / 0.45)))
    p = get_ease("out_bounce")((q - 0.45) / 0.55)
    return Motion(blend(b, c, p))


def apply_layers(base: Pose, *layers: Pose) -> Pose:
    out = full_pose(base)
    for layer in layers:
        if layer:
            out = add(out, layer)
    return out


# ---- face timing ----------------------------------------------------------------
def blink_at(t: float, seed: int | str = 0, mean_gap: float = 3.6, dur: float = 0.14) -> float:
    """0 open .. 1 closed. Blink times are hashed per slot, so any frame is computable on its own."""
    slot = math.floor(t / mean_gap)
    for s in (slot - 1, slot):
        start = s * mean_gap + hash01(seed, "blink", s) * (mean_gap - dur)
        if start <= t < start + dur:
            q = (t - start) / dur
            return math.sin(q * math.pi)
    return 0.0


def mouth_at(t: float, envelope: list[float], env_fps: float, gain: float = 2.4, gate: float = 0.04) -> float:
    """Lip-sync openness from a voice RMS envelope (one value per 1/env_fps s, normalised 0..1)."""
    if not envelope or env_fps <= 0:
        return 0.0
    i = t * env_fps
    i0 = int(math.floor(i))
    if i0 < 0 or i0 >= len(envelope):
        return 0.0
    a = envelope[i0]
    b = envelope[min(i0 + 1, len(envelope) - 1)]
    v = lerp(a, b, i - i0)
    return clamp((v - gate) * gain)
