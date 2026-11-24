"""Stick-figure skeleton: forward kinematics, analytic two-bone IK, auto-grounding, squash.

Units: 1.0 = character height. Screen axes: +x right, +y down.
Solving happens in a facing-normalised frame (+x = the way the figure faces), then mirrors.

Angle conventions (degrees):
  torso   lean from vertical-up, + = forward
  head    tilt relative to torso, + = forward (nod)
  sh_*    upper arm from torso-down, + = swings forward
  el_*    forearm relative to upper arm, + = bends forward/up (natural elbow)
  hip_*   thigh from world-down, + = forward (knee up)
  kn_*    shin relative to thigh, - = natural knee bend (shin goes back)
  rot     whole-body rotation about the hip, + = tips forward
  front   0 = side/profile view, 1 = front view (b limbs mirror to the left); blendable
_b = back/far limb (drawn first), _f = front/near limb.
In front view every + limb angle swings that limb outward (f to screen-forward, b to screen-back).
"""

from __future__ import annotations

from dataclasses import dataclass
import math

Vec = tuple[float, float]
Pose = dict[str, float]

ANGLE_KEYS: tuple[str, ...] = (
    "torso", "head",
    "sh_b", "el_b", "sh_f", "el_f",
    "hip_b", "kn_b", "hip_f", "kn_f",
    "rot",
)
OFFSET_KEYS: tuple[str, ...] = ("x", "y", "sq", "front")
POSE_KEYS: tuple[str, ...] = ANGLE_KEYS + OFFSET_KEYS
NEUTRAL: Pose = {k: 0.0 for k in ANGLE_KEYS} | {"x": 0.0, "y": 0.0, "sq": 1.0, "front": 0.0}

LIMBS: dict[str, tuple[str, str, str]] = {
    # limb -> (root joint, middle joint, end joint)
    "arm_b": ("chest", "elbow_b", "hand_b"),
    "arm_f": ("chest", "elbow_f", "hand_f"),
    "leg_b": ("hip", "knee_b", "foot_b"),
    "leg_f": ("hip", "knee_f", "foot_f"),
}


@dataclass(frozen=True)
class Proportions:
    head_r: float = 0.105
    neck: float = 0.035
    torso: float = 0.30
    upper_arm: float = 0.165
    forearm: float = 0.155
    thigh: float = 0.205
    shin: float = 0.205

    @staticmethod
    def preset(name: str) -> "Proportions":
        presets: dict[str, Proportions] = {
            "classic": Proportions(),
            "chibi": Proportions(head_r=0.16, neck=0.02, torso=0.24, upper_arm=0.13,
                                 forearm=0.12, thigh=0.15, shin=0.15),
            "tall": Proportions(head_r=0.085, neck=0.04, torso=0.32, upper_arm=0.18,
                                forearm=0.17, thigh=0.23, shin=0.23),
            "kid": Proportions(head_r=0.14, neck=0.025, torso=0.25, upper_arm=0.14,
                               forearm=0.13, thigh=0.17, shin=0.17),
            # narrated-cartoon look: ~3.5 head-heights tall, legs 1.4 head-heights
            "cartoon": Proportions(head_r=0.143, neck=0.015, torso=0.27, upper_arm=0.15,
                                   forearm=0.14, thigh=0.2, shin=0.2),
        }
        try:
            return presets[name]
        except KeyError as exc:
            raise ValueError(f"unknown proportions {name!r}; known: {', '.join(presets)}") from exc


def full_pose(p: Pose | None) -> Pose:
    """Fill missing keys with neutral values; reject unknown keys (catches typos in specs)."""
    out = dict(NEUTRAL)
    if p:
        bad = set(p) - set(POSE_KEYS)
        if bad:
            raise ValueError(f"unknown pose keys {sorted(bad)}; allowed: {', '.join(POSE_KEYS)}")
        out.update(p)
    return out


def blend(a: Pose, b: Pose, t: float) -> Pose:
    fa, fb = full_pose(a), full_pose(b)
    return {k: fa[k] + (fb[k] - fa[k]) * t for k in POSE_KEYS}


def add(a: Pose, b: Pose, w: float = 1.0) -> Pose:
    """Additive layer: angles/offsets of b added onto a (sq multiplies)."""
    fa = full_pose(a)
    out = dict(fa)
    for k, v in b.items():
        if k == "sq":
            out["sq"] = fa["sq"] * (1 + (v - 1) * w)
        elif k in fa:
            out[k] = fa[k] + v * w
        else:
            raise ValueError(f"unknown pose key {k!r}")
    return out


def _down(deg: float) -> Vec:
    r = math.radians(deg)
    return (math.sin(r), math.cos(r))


def _up(deg: float) -> Vec:
    r = math.radians(deg)
    return (math.sin(r), -math.cos(r))


def _plus(a: Vec, b: Vec, s: float) -> Vec:
    return (a[0] + b[0] * s, a[1] + b[1] * s)


def ik2(root: Vec, target: Vec, l1: float, l2: float, bend: float) -> tuple[Vec, Vec]:
    """Analytic two-bone IK (law of cosines). bend=+1/-1 picks the side the middle joint bulges.

    Unreachable targets are clamped to full extension along the root->target line.
    Returns (middle_joint, end_joint)."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = math.hypot(dx, dy)
    reach = l1 + l2
    if d < 1e-9:
        return ((root[0], root[1] + l1), (root[0], root[1] + l1 - l2))
    d_c = min(max(d, abs(l1 - l2) + 1e-6), reach - 1e-6)
    base = math.atan2(dy, dx)
    cos_a = (l1 * l1 + d_c * d_c - l2 * l2) / (2 * l1 * d_c)
    a = math.acos(max(-1.0, min(1.0, cos_a)))
    ang = base - a * bend
    mid = (root[0] + math.cos(ang) * l1, root[1] + math.sin(ang) * l1)
    ux, uy = dx / d, dy / d
    end = (root[0] + ux * d_c, root[1] + uy * d_c)
    return mid, end


@dataclass(frozen=True)
class Solved:
    pts: dict[str, Vec]
    head_r: float

    def bbox(self) -> tuple[float, float, float, float]:
        xs = [p[0] for p in self.pts.values()]
        ys = [p[1] for p in self.pts.values()]
        h = self.pts["head"]
        xs += [h[0] - self.head_r, h[0] + self.head_r]
        ys += [h[1] - self.head_r, h[1] + self.head_r]
        return min(xs), min(ys), max(xs), max(ys)


def solve(
    pose: Pose,
    facing: int = 1,
    prop: Proportions = Proportions(),
    ik: dict[str, Vec] | None = None,
    grounded: bool = True,
) -> Solved:
    """Pose -> joint positions in character units, origin at the ground contact point.

    ik: limb name ('arm_f', 'leg_b', ...) -> end-effector target in facing-normalised units
        relative to the ground point (x forward, y down; ground is y=0, hip is ~y=-0.41)."""
    p = full_pose(pose)
    if facing not in (1, -1):
        raise ValueError(f"facing must be 1 or -1, got {facing}")
    hip: Vec = (0.0, 0.0)
    chest = _plus(hip, _up(p["torso"]), prop.torso)
    neck = _plus(chest, _up(p["torso"] + p["head"] * 0.4), prop.neck)
    head = _plus(neck, _up(p["torso"] + p["head"]), prop.head_r)
    pts: dict[str, Vec] = {"hip": hip, "chest": chest, "neck": neck, "head": head}
    fv = max(0.0, min(1.0, p["front"]))
    for side in ("b", "f"):
        sgn = 1.0 - 2.0 * fv if side == "b" else 1.0
        a_up = p["torso"] + sgn * p[f"sh_{side}"]
        elbow = _plus(chest, _down(a_up), prop.upper_arm)
        hand = _plus(elbow, _down(a_up + sgn * p[f"el_{side}"]), prop.forearm)
        t_ang = sgn * p[f"hip_{side}"]
        knee = _plus(hip, _down(t_ang), prop.thigh)
        foot = _plus(knee, _down(t_ang + sgn * p[f"kn_{side}"]), prop.shin)
        pts |= {f"elbow_{side}": elbow, f"hand_{side}": hand, f"knee_{side}": knee, f"foot_{side}": foot}

    if p["rot"]:
        r = math.radians(p["rot"])
        c, s = math.cos(r), math.sin(r)
        pts = {k: (v[0] * c - v[1] * s, v[0] * s + v[1] * c) for k, v in pts.items()}

    # Ground: lowest body point (head bottom included) sits on y=0.
    if grounded:
        low = max(max(v[1] for v in pts.values()), pts["head"][1] + prop.head_r)
        pts = {k: (v[0], v[1] - low) for k, v in pts.items()}

    if ik:
        for limb, target in ik.items():
            if limb not in LIMBS:
                raise ValueError(f"unknown IK limb {limb!r}; known: {', '.join(LIMBS)}")
            root_j, mid_j, end_j = LIMBS[limb]
            is_leg = limb.startswith("leg")
            l1 = prop.thigh if is_leg else prop.upper_arm
            l2 = prop.shin if is_leg else prop.forearm
            # Screen y points down, so bend=+1 bulges a downward limb toward +x: knees forward, elbows back/down.
            bend = 1.0 if is_leg else -1.0
            mid, end = ik2(pts[root_j], target, l1, l2, bend)
            pts[mid_j], pts[end_j] = mid, end

    sq = p["sq"]
    if sq != 1.0:
        sx = 1 / math.sqrt(sq)  # volume-preserving squash & stretch about the ground point
        pts = {k: (v[0] * sx, v[1] * sq) for k, v in pts.items()}
    pts = {k: ((v[0] + p["x"]) * facing, v[1] + p["y"]) for k, v in pts.items()}
    return Solved(pts=pts, head_r=prop.head_r * (1 / math.sqrt(sq) if sq != 1.0 else 1.0))
