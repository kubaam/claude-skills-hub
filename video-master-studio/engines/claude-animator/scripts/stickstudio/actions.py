"""Procedural motion: pose keyframe tracks, gait cycles with IK foot planting, jump, additive layers,
blinks and lip-sync. Every function is a pure function of time (+ seed), so frames render in any order.

Units: character heights. IK targets are facing-normalised (+x = forward), ground y = 0 (see rig.solve).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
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


@dataclass(frozen=True)
class GaitStyle:
    """Personality layered on a gait: bounce = hip bob as a fraction of height (3-7 % reads cartoony),
    lean = extra forward lean in degrees (1-7), arm_swing = swing multiplier, stride = cycle length multiplier."""

    bounce: float = 0.03
    lean: float = 2.0
    arm_swing: float = 1.0
    stride: float = 1.0


GAIT_STYLES: dict[str, GaitStyle] = {
    "normal": GaitStyle(0.03, 2.0, 1.0, 1.0),
    "bouncy": GaitStyle(0.06, 3.0, 1.3, 1.0),
    "proud": GaitStyle(0.035, 1.0, 1.4, 1.1),
    "heavy": GaitStyle(0.045, 6.0, 0.7, 0.85),
    "sneaky": GaitStyle(0.03, 7.0, 0.5, 0.8),
    "scared": GaitStyle(0.07, 7.0, 1.6, 1.1),
}


def gait(t: float, speed: float, kind: str = "walk", prop: Proportions = Proportions(), t0: float = 0.0,
         style: GaitStyle | str | None = None) -> Motion:
    """Locomotion at `speed` character-heights/second. Feet stay planted in world space during stance.

    style: optional GaitStyle (or GAIT_STYLES name) adding bounce, lean, arm swing and stride."""
    try:
        g = GAITS[kind]
    except KeyError as exc:
        raise ValueError(f"unknown gait {kind!r}; known: {', '.join(GAITS)}") from exc
    if isinstance(style, str):
        try:
            style = GAIT_STYLES[style]
        except KeyError as exc:
            raise ValueError(f"unknown gait style {style!r}; known: {', '.join(GAIT_STYLES)}") from exc
    if style is not None:
        g = replace(g, cycle=g.cycle * style.stride, bob=style.bounce, torso=g.torso + style.lean,
                    arm_swing=g.arm_swing * style.arm_swing)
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
    """0 open .. 1 closed. Blink times are hashed per slot, so any frame is computable on its own.

    Starts sit in the middle 60 % of each slot, so gaps stay within mean_gap +- 60 % (no twin blinks)."""
    slot = math.floor(t / mean_gap)
    for s in (slot - 1, slot):
        start = s * mean_gap + (0.2 + 0.6 * hash01(seed, "blink", s)) * (mean_gap - dur)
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


def blink(t: float, seed: int | str = 0, fps: float = 30.0) -> float:
    """Cartoon blink timing: one 4-frame blink every 0.5-2.3 s."""
    return blink_at(t, seed, 1.4, 4 / fps)


# ---- acting: anticipation -> action -> overshoot -> settle -------------------------
# kind -> (anticipation frames, action frames, settle frames, anticipation fraction, overshoot fraction)
TAKES: dict[str, tuple[int, int, int, float, float]] = {
    "snap": (3, 5, 8, 0.10, 0.12),
    "heavy": (7, 9, 12, 0.20, 0.10),
    "double_take": (3, 4, 9, 0.15, 0.15),
}
DOUBLE_TAKE_GLANCE: tuple[int, int, int] = (4, 5, 4)  # glance, stare-hold, return frames before the real take
_GLANCE_K = 0.35


def _extrap(a: Pose, b: Pose, k: float) -> Pose:
    """a + (b - a) * k with front kept in 0..1 and sq positive."""
    out = blend(a, b, k)
    out["front"] = clamp(out["front"])
    out["sq"] = max(0.5, out["sq"])
    return out


def _take_spec(kind: str) -> tuple[int, int, int, float, float]:
    try:
        return TAKES[kind]
    except KeyError as exc:
        raise ValueError(f"unknown take {kind!r}; known: {', '.join(TAKES)}") from exc


def take_timing(kind: str = "snap", fps: float = 30.0) -> dict[str, float]:
    """Phase start times (s, relative to t0) of a take: anticipation, action, settle, hold."""
    ant, act, settle, _, _ = _take_spec(kind)
    pre = sum(DOUBLE_TAKE_GLANCE) if kind == "double_take" else 0
    return {"anticipation": pre / fps, "action": (pre + ant) / fps, "settle": (pre + ant + act) / fps,
            "hold": (pre + ant + act + settle) / fps}


def take(t: float, t0: float, from_pose: str | Pose, to_pose: str | Pose, kind: str = "snap", fps: float = 30.0,
         hold_drift: float = 1.0, seed: int | str = 0) -> Pose:
    """Pose change with cartoon timing, frame-accurate at `fps`.

    snap: 3 f anticipation (10 % away), 5 f action to a 12 % overshoot, 8 f settle.
    heavy: 7 f / 9 f / 12 f with 20 % anticipation, 10 % overshoot and a squash on arrival.
    double_take: 4 f glance toward the target, 5 f stare, 4 f back, then a 15 % overshoot snap.
    After the settle the pose becomes a moving hold (never a frozen frame) unless hold_drift=0."""
    ant, act, settle, ka, ko = _take_spec(kind)
    a, b = resolve_pose(from_pose), resolve_pose(to_pose)
    f = (t - t0) * fps
    if f <= 0:
        return dict(a)
    if kind == "double_take":
        g, hold, back = DOUBLE_TAKE_GLANCE
        glance = _extrap(a, b, _GLANCE_K)
        if f < g:
            return blend(a, glance, get_ease("out_cubic")(f / g))
        if f < g + hold:
            return glance
        if f < g + hold + back:
            return blend(glance, a, get_ease("in_out_sine")((f - g - hold) / back))
        f -= g + hold + back
    antic = _extrap(a, b, -ka)
    over = _extrap(a, b, 1 + ko)
    if f < ant:
        return blend(a, antic, get_ease("in_out_sine")(f / ant))
    if f < ant + act:
        return blend(antic, over, get_ease("out_cubic")((f - ant) / act))
    if f < ant + act + settle:
        q = (f - ant - act) / settle
        p = blend(over, b, get_ease("in_out_sine")(q))
        if kind == "heavy":
            p["sq"] = p["sq"] * (1 - 0.07 * math.sin(math.pi * min(1.0, q * 1.6)))
        return p
    if hold_drift <= 0:
        return dict(b)
    return add(b, moving_hold(t, t0 + take_timing(kind, fps)["hold"], seed, hold_drift))


def take_smear(t: float, t0: float, kind: str = "snap", fps: float = 30.0) -> float:
    """0..1 smear strength: peaks mid-action (scale by smear_amount for FigureState.smear)."""
    tm = take_timing(kind, fps)
    q = (t - t0 - tm["action"]) / (tm["settle"] - tm["action"])
    if not 0 <= q <= 1:
        return 0.0
    return math.sin(math.pi * q) * (0.5 if kind == "heavy" else 1.0)


def moving_hold(t: float, t_start: float, seed: int | str = 0, amount: float = 1.0) -> Pose:
    """Additive drift for holds: eases in from the hold start so the pose lands exactly, then never freezes."""
    if t <= t_start:
        return {}
    k = amount * (1 - math.exp(-(t - t_start) / 0.35))
    u = t * 0.45
    return {
        "torso": 1.0 * k * noise1(u, f"{seed}mt"), "head": 2.2 * k * noise1(u * 1.3, f"{seed}mh"),
        "sh_f": 2.5 * k * noise1(u * 1.1, f"{seed}mf"), "sh_b": 2.0 * k * noise1(u * 0.9, f"{seed}mb"),
        "el_f": 3.0 * k * noise1(u * 1.2, f"{seed}me"), "x": 0.003 * k * noise1(u * 0.7, f"{seed}mx"),
    }


# ---- secondary motion & smears ------------------------------------------------------
def spring_follow(fn: Callable[[float], float], t: float, freq: float = 2.5, damping: float = 0.3,
                  window: float = 1.2, dt: float = 1 / 120) -> float:
    """Value of a damped spring chasing fn: lags behind, overshoots, settles (hair, tie, hat, flag).

    Integrated from rest over the last `window` seconds, so any frame is computable on its own."""
    w0 = 2 * math.pi * freq
    t1 = t - window
    x, v = fn(t1), 0.0
    n = max(1, int(round(window / dt)))
    h = window / n
    for i in range(1, n + 1):
        target = fn(t1 + i * h)
        v += (w0 * w0 * (target - x) - 2 * damping * w0 * v) * h
        x += v * h
    return x


def follow_through(fn: Callable[[float], float], t: float, gain: float = 1.0, freq: float = 2.5,
                   damping: float = 0.3) -> float:
    """FigureState.sway (-1..1) from a moving signal (e.g. the character's x): drags on starts, swings on stops."""
    return clamp((spring_follow(fn, t, freq, damping) - fn(t)) * gain, -1.0, 1.0)


def smear_amount(prev: Pose, cur: Pose, prop: Proportions = Proportions(), threshold: float = 0.06,
                 full: float = 0.16) -> float:
    """0..1 smear strength from the fastest hand travel between two consecutive frames (character heights)."""
    a, b = solve(full_pose(prev), 1, prop), solve(full_pose(cur), 1, prop)
    d = max(math.dist(a.pts[k], b.pts[k]) for k in ("hand_f", "hand_b"))
    return clamp((d - threshold) / (full - threshold))


# ---- face acting ----------------------------------------------------------------------
def eye_darts(t: float, seed: int | str = 0, mean_gap: float = 0.9, amp: float = 0.5,
              fps: float = 30.0) -> tuple[float, float]:
    """(look_x, look_y) saccades: holds, then a 2-frame dart to a new target; ~35 % of targets re-centre."""
    td = 2 / fps

    def target(s: int) -> tuple[float, float]:
        if hash01(seed, "dc", s) < 0.35:
            return (0.0, 0.0)
        return ((hash01(seed, "dx", s) * 2 - 1) * amp, (hash01(seed, "dy", s) * 2 - 1) * amp * 0.4)

    def start_of(s: int) -> float:
        return s * mean_gap + (0.2 + 0.6 * hash01(seed, "ds", s)) * mean_gap

    slot = math.floor(t / mean_gap)
    if t < start_of(slot):
        slot -= 1
    a, b = target(slot - 1), target(slot)
    q = clamp((t - start_of(slot)) / td)
    q = q * q * (3 - 2 * q)
    return (lerp(a[0], b[0], q), lerp(a[1], b[1], q))


def brow_raise_at(t: float, emphasis: Sequence[float], rise: float = 3 / 30, hold: float = 0.25,
                  fall: float = 0.3) -> float:
    """0..1 brow raise peaking on emphasis-word times: up in 3 frames, hold, ease down."""
    v = 0.0
    for te in emphasis:
        d = t - te + rise
        if d < 0 or d > rise + hold + fall:
            continue
        if d < rise:
            e = d / rise
        elif d < rise + hold:
            e = 1.0
        else:
            e = 1 - get_ease("in_out_sine")((d - rise - hold) / fall)
        v = max(v, e)
    return v


def viseme_at(t: float, envelope: list[float], env_fps: float, gate: float = 0.04, rate: float = 15.0) -> str:
    """Lip-sync mouth shape A/E/O/M from a normalised RMS envelope; shapes change at most `rate` times/s."""
    if not envelope or env_fps <= 0:
        return "M"
    tq = math.floor(t * rate) / rate
    i = int(math.floor(tq * env_fps + 1e-9))
    if i < 0 or i >= len(envelope):
        return "M"
    v = envelope[i]
    slope = v - envelope[max(0, i - max(1, int(env_fps / rate)))]
    if v < gate * 1.5:
        return "M"
    if v > 0.55:
        return "A"
    if v > 0.25:
        return "E" if slope >= 0 else "O"
    return "O" if slope < 0 else "E"


def pop_in(t: float, t0: float, dur: float = 6 / 30) -> float:
    """0..1 progress for FaceState.extras_in (sweat/tears/anger marks pop in with an out_back overshoot)."""
    return clamp((t - t0) / dur) if dur > 0 else float(t >= t0)
