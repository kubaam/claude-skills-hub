"""Lift the 2D rig (rig.solve) into 3D joints for the Blender toon character.

The 2D rig lives in one plane. `front` decides which 3D plane that is: front=0 puts limb motion in the
sagittal plane (profile poses: walking, pointing ahead), front=1 puts it in the frontal plane (arms out,
cheering, shrugging). Blends in between are continuous, so pose tracks can morph freely.

Character frame (character units, 1.0 = height): fwd = facing direction, lat = character's left, up = +Z.
World frame (Blender, Z up): yaw 0 faces -Y (toward a default front camera); lat then points to +X.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from .ease import clamp
from .rig import Pose, Proportions, full_pose, solve

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]

SHOULDER_W = 0.075  # half shoulder width, character units
HIP_W = 0.045

BODY_JOINTS: tuple[str, ...] = ("hip", "chest", "neck", "head")
LIMB_ROOT: dict[str, str] = {
    "elbow_b": "chest", "hand_b": "chest", "elbow_f": "chest", "hand_f": "chest",
    "knee_b": "hip", "foot_b": "hip", "knee_f": "hip", "foot_f": "hip",
}
# (name, from joint, to joint) - rigid segments the builder skins with tubes/meshes
SEGMENTS: tuple[tuple[str, str, str], ...] = (
    ("torso", "hip", "chest"), ("neck", "chest", "neck"),
    ("upper_arm_b", "shoulder_b", "elbow_b"), ("forearm_b", "elbow_b", "hand_b"),
    ("upper_arm_f", "shoulder_f", "elbow_f"), ("forearm_f", "elbow_f", "hand_f"),
    ("thigh_b", "hipj_b", "knee_b"), ("shin_b", "knee_b", "foot_b"),
    ("thigh_f", "hipj_f", "knee_f"), ("shin_f", "knee_f", "foot_f"),
)


def joints3d(pose: Pose, prop: Proportions = Proportions(), ik: dict[str, Vec2] | None = None) -> dict[str, Vec3]:
    """Pose (+ optional facing-normalised IK targets) -> joints as (fwd, lat, up) in character units."""
    p = full_pose(pose)
    fv = clamp(p["front"])
    sol = solve(p, 1, prop, ik=ik)
    out: dict[str, Vec3] = {}
    for name in BODY_JOINTS:
        x, y = sol.pts[name]
        out[name] = ((1 - fv) * x, fv * x, -y)
    for side, sign in (("b", -1.0), ("f", 1.0)):
        for root, width, joint_name in (("chest", SHOULDER_W, f"shoulder_{side}"), ("hip", HIP_W, f"hipj_{side}")):
            rf, rl, ru = out[root]
            out[joint_name] = (rf, rl + sign * width, ru)
        for name in (f"elbow_{side}", f"hand_{side}", f"knee_{side}", f"foot_{side}"):
            root = LIMB_ROOT[name]
            rx = sol.pts[root][0]
            x, y = sol.pts[name]
            rel = x - rx
            rf, rl, _ = out[root]
            width = SHOULDER_W if root == "chest" else HIP_W
            out[name] = (rf + (1 - fv) * rel, rl + sign * width + fv * rel, -y)
    return out


def head_radius(pose: Pose, prop: Proportions = Proportions()) -> float:
    sq = full_pose(pose)["sq"]
    return prop.head_r * (1 / math.sqrt(sq) if sq != 1.0 else 1.0)


@dataclass(frozen=True)
class Placement:
    x: float          # world metres
    y: float
    z: float          # ground height under the character
    yaw: float = 0.0  # degrees, 0 faces -Y, 90 faces +X
    height: float = 1.0  # metres


def basis(yaw_deg: float) -> tuple[Vec3, Vec3]:
    r = math.radians(yaw_deg)
    fwd = (math.sin(r), -math.cos(r), 0.0)
    lat = (math.cos(r), math.sin(r), 0.0)
    return fwd, lat


def to_world(j: Vec3, pl: Placement) -> Vec3:
    fwd, lat = basis(pl.yaw)
    f, l, u = j
    h = pl.height
    return (pl.x + h * (f * fwd[0] + l * lat[0]), pl.y + h * (f * fwd[1] + l * lat[1]), pl.z + h * u)


def world_joints(pose: Pose, pl: Placement, prop: Proportions = Proportions(),
                 ik: dict[str, Vec2] | None = None) -> dict[str, Vec3]:
    return {k: to_world(v, pl) for k, v in joints3d(pose, prop, ik).items()}


def advance(pl: Placement, distance: float) -> Placement:
    """Move a placement `distance` character heights along its facing direction."""
    fwd, _ = basis(pl.yaw)
    d = distance * pl.height
    return Placement(pl.x + fwd[0] * d, pl.y + fwd[1] * d, pl.z, pl.yaw, pl.height)
