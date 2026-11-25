"""Named key poses (pose-to-pose library). Side-view poses use front=0, front-view poses front=1.

See rig.py for angle conventions. Poses are partial dicts; missing keys are neutral.
"""

from __future__ import annotations

from .rig import Pose, full_pose

_SIDE: Pose = {"front": 0.0}
_FRONT: Pose = {"front": 1.0}

POSES: dict[str, Pose] = {
    # --- neutral / idle -------------------------------------------------
    "stand": _SIDE | {"sh_b": -10, "el_b": 10, "sh_f": 10, "el_f": 10, "hip_b": -5, "hip_f": 5, "kn_b": -3, "kn_f": -3},
    "front_stand": _FRONT | {"sh_b": 12, "el_b": 6, "sh_f": 12, "el_f": 6, "hip_b": 6, "hip_f": 6},
    "tpose": _FRONT | {"sh_b": 90, "sh_f": 90, "hip_b": 8, "hip_f": 8},
    "hands_hips": _FRONT | {"sh_b": 42, "el_b": -125, "sh_f": 42, "el_f": -125, "hip_b": 9, "hip_f": 9},
    "arms_crossed": _FRONT | {"sh_b": 15, "el_b": -150, "sh_f": 18, "el_f": -148, "hip_b": 6, "hip_f": 6},
    "confident": _FRONT | {"torso": -3, "head": -6, "sh_b": 42, "el_b": -125, "sh_f": 42, "el_f": -125, "hip_b": 12, "hip_f": 12},
    # --- talking / explaining -------------------------------------------
    "explain": _FRONT | {"sh_b": 20, "el_b": 15, "sh_f": 45, "el_f": 70, "hip_b": 6, "hip_f": 6},
    "present": _FRONT | {"sh_b": 15, "el_b": 10, "sh_f": 75, "el_f": 35, "hip_b": 6, "hip_f": 6, "torso": -3},
    "point": _SIDE | {"torso": 3, "sh_f": 90, "el_f": 0, "sh_b": -12, "el_b": 15, "hip_b": -6, "hip_f": 8},
    "point_up": _SIDE | {"head": -15, "sh_f": 165, "el_f": 0, "sh_b": -8, "el_b": 10, "hip_b": -5, "hip_f": 5},
    "point_viewer": _FRONT | {"sh_f": 70, "el_f": 0, "sh_b": 12, "el_b": 8, "hip_b": 6, "hip_f": 6},
    "wave": _FRONT | {"sh_f": 125, "el_f": 40, "sh_b": 12, "el_b": 6, "hip_b": 6, "hip_f": 6},
    "think": _SIDE | {"head": 12, "sh_f": 45, "el_f": 160, "sh_b": 35, "el_b": 95, "hip_b": -4, "hip_f": 4},
    "shrug": _FRONT | {"head": 8, "sh_b": 42, "el_b": 100, "sh_f": 42, "el_f": 100, "hip_b": 6, "hip_f": 6},
    "facepalm": _FRONT | {"head": 14, "torso": 4, "sh_f": 110, "el_f": 120, "sh_b": 10, "el_b": 6, "hip_b": 6, "hip_f": 6},
    "phone": _SIDE | {"head": 22, "sh_f": 28, "el_f": 105, "sh_b": 20, "el_b": 100, "hip_b": -4, "hip_f": 4},
    # --- emotion --------------------------------------------------------
    "cheer": _FRONT | {"head": -10, "sh_b": 150, "el_b": 12, "sh_f": 150, "el_f": 12, "hip_b": 10, "hip_f": 10},
    "fist_pump": _SIDE | {"torso": -4, "head": -8, "sh_f": 150, "el_f": 70, "sh_b": -15, "el_b": 40, "hip_b": -6, "hip_f": 8},
    "surprised": _FRONT | {"torso": -5, "head": -8, "sh_b": 55, "el_b": 60, "sh_f": 55, "el_f": 60, "hip_b": 9, "hip_f": 9},
    "scared": _FRONT | {"torso": 6, "head": 10, "sh_b": 25, "el_b": -150, "sh_f": 25, "el_f": -150, "hip_b": 14, "kn_b": -35, "hip_f": 14, "kn_f": -35},
    "sad": _SIDE | {"torso": 10, "head": 28, "sh_b": -2, "el_b": 4, "sh_f": 2, "el_f": 4, "hip_b": -3, "hip_f": 3},
    "angry": _FRONT | {"torso": 4, "head": 6, "sh_b": 28, "el_b": 35, "sh_f": 28, "el_f": 35, "hip_b": 12, "hip_f": 12},
    "bow": _SIDE | {"torso": 60, "head": 10, "sh_b": 0, "el_b": 0, "sh_f": 5, "el_f": 0, "hip_b": -3, "hip_f": 3},
    "dejected": _SIDE | {"torso": 28, "head": 30, "sh_b": 5, "el_b": 0, "sh_f": 8, "el_f": 0, "hip_b": 0, "hip_f": 4, "kn_b": -8, "kn_f": -10},
    # --- body actions ---------------------------------------------------
    "crouch": _SIDE | {"torso": 30, "sh_f": 30, "el_f": 40, "sh_b": 20, "el_b": 40, "hip_f": 75, "kn_f": -130, "hip_b": 65, "kn_b": -120},
    "jump_air": _SIDE | {"torso": -5, "head": -6, "sh_f": 160, "el_f": 15, "sh_b": 145, "el_b": 15, "hip_f": 40, "kn_f": -70, "hip_b": -15, "kn_b": -50},
    "star_jump": _FRONT | {"head": -8, "sh_b": 140, "el_b": 10, "sh_f": 140, "el_f": 10, "hip_b": 30, "hip_f": 30},
    "land": _SIDE | {"torso": 22, "sh_f": -25, "el_f": 30, "sh_b": -35, "el_b": 30, "hip_f": 60, "kn_f": -100, "hip_b": 50, "kn_b": -95},
    "sit": _SIDE | {"torso": -4, "sh_f": 18, "el_f": 55, "sh_b": 12, "el_b": 50, "hip_f": 92, "kn_f": -92, "hip_b": 87, "kn_b": -90},
    "sit_type": _SIDE | {"torso": 4, "head": 10, "sh_f": 40, "el_f": 55, "sh_b": 35, "el_b": 55, "hip_f": 92, "kn_f": -92, "hip_b": 87, "kn_b": -90},
    "sit_floor": _SIDE | {"torso": -6, "sh_f": 40, "el_f": 10, "sh_b": 30, "el_b": 10, "hip_f": 70, "kn_f": -140, "hip_b": 62, "kn_b": -135},
    "lie": _SIDE | {"rot": -90, "sh_f": 160, "el_f": 10, "sh_b": 20, "el_b": 10, "hip_f": 6, "hip_b": -6},
    "knocked_out": _SIDE | {"rot": -90, "head": -20, "sh_f": 110, "el_f": 30, "sh_b": 60, "el_b": 50, "hip_f": 25, "kn_f": -40, "hip_b": -5},
    "fall_back": _SIDE | {"rot": -35, "torso": -15, "head": -20, "sh_f": 130, "el_f": 30, "sh_b": 110, "el_b": 40, "hip_f": 45, "kn_f": -20, "hip_b": 10},
    "punch": _SIDE | {"torso": 12, "sh_f": 90, "el_f": 0, "sh_b": 45, "el_b": 120, "hip_f": 30, "kn_f": -20, "hip_b": -25, "kn_b": -5},
    "punch_wind": _SIDE | {"torso": -6, "sh_f": -30, "el_f": 110, "sh_b": 50, "el_b": 120, "hip_f": 25, "kn_f": -25, "hip_b": -20, "kn_b": -8},
    "kick": _SIDE | {"torso": -15, "sh_f": -40, "el_f": 60, "sh_b": 45, "el_b": 60, "hip_f": 95, "kn_f": 0, "hip_b": -5, "kn_b": -5},
    "block": _SIDE | {"torso": -4, "head": 10, "sh_f": 70, "el_f": 110, "sh_b": 60, "el_b": 115, "hip_f": 20, "kn_f": -20, "hip_b": -18, "kn_b": -10},
    "push": _SIDE | {"torso": 22, "sh_f": 82, "el_f": 10, "sh_b": 76, "el_b": 15, "hip_f": 30, "kn_f": -25, "hip_b": -35, "kn_b": -5},
    "carry": _SIDE | {"torso": -3, "sh_f": 55, "el_f": 35, "sh_b": 50, "el_b": 35, "hip_b": -5, "hip_f": 5},
    "reach": _SIDE | {"torso": 18, "sh_f": 105, "el_f": 5, "sh_b": -20, "el_b": 15, "hip_f": 12, "hip_b": -18},
    "pull": _SIDE | {"torso": -18, "sh_f": 75, "el_f": 10, "sh_b": 70, "el_b": 18, "hip_f": 35, "kn_f": -10, "hip_b": -10, "kn_b": -20},
    "sneak": _SIDE | {"torso": 22, "head": -8, "sh_f": 40, "el_f": 80, "sh_b": 10, "el_b": 70, "hip_f": 35, "kn_f": -60, "hip_b": -12, "kn_b": -45},
    "hide": _SIDE | {"torso": 40, "head": 15, "sh_f": 30, "el_f": 130, "sh_b": 25, "el_b": 130, "hip_f": 70, "kn_f": -125, "hip_b": 62, "kn_b": -118},
    "dance_a": _FRONT | {"torso": 8, "head": 10, "sh_b": 135, "el_b": 30, "sh_f": 30, "el_f": 90, "hip_b": 22, "kn_b": -30, "hip_f": 5},
    "dance_b": _FRONT | {"torso": -8, "head": -10, "sh_b": 30, "el_b": 90, "sh_f": 135, "el_f": 30, "hip_f": 22, "kn_f": -30, "hip_b": 5},
    "run_a": _SIDE | {"torso": 16, "sh_f": -55, "el_f": 95, "sh_b": 55, "el_b": 95, "hip_f": 60, "kn_f": -75, "hip_b": -35, "kn_b": -45},
    "run_b": _SIDE | {"torso": 16, "sh_f": 55, "el_f": 95, "sh_b": -55, "el_b": 95, "hip_f": -35, "kn_f": -45, "hip_b": 60, "kn_b": -75},
    # --- acting (cartoon Shorts): side poses front=0, front poses front=1 ----
    "sit_chair": _SIDE | {"torso": 3, "head": -4, "sh_f": 26, "el_f": 8, "sh_b": 20, "el_b": 12, "hip_f": 88, "kn_f": -88, "hip_b": 84, "kn_b": -84},
    "kneel": _SIDE | {"torso": 6, "head": -4, "sh_f": 41, "el_f": -34, "sh_b": 6, "el_b": 12, "hip_f": 90, "kn_f": -90, "hip_b": 0, "kn_b": -90},
    "pick_up": _SIDE | {"torso": 62, "head": -28, "sh_f": -32, "el_f": 8, "sh_b": -42, "el_b": 10, "hip_f": 38, "kn_f": -62, "hip_b": 18, "kn_b": -52},
    "carry_box": _SIDE | {"torso": -6, "head": -4, "sh_f": 52, "el_f": 52, "sh_b": 46, "el_b": 58, "hip_f": 10, "kn_f": -12, "hip_b": -8, "kn_b": -10},
    "drive": _SIDE | {"torso": -10, "head": 4, "sh_f": 72, "el_f": 28, "sh_b": 64, "el_b": 34, "hip_f": 82, "kn_f": -62, "hip_b": 78, "kn_b": -58},
    "lean_wall": _SIDE | {"rot": -7, "torso": -6, "head": 6, "sh_f": 24, "el_f": 112, "sh_b": 18, "el_b": 110, "hip_f": 16, "kn_f": -26, "hip_b": -4, "kn_b": -2},
    "hands_up": _FRONT | {"torso": -2, "head": -4, "sh_b": 95, "el_b": 85, "sh_f": 95, "el_f": 85, "hip_b": 7, "hip_f": 7},
    "thumbs_up": _FRONT | {"head": -4, "sh_f": 38, "el_f": 92, "sh_b": 12, "el_b": 8, "hip_b": 7, "hip_f": 7},
    "thinking_chin": _SIDE | {"head": 10, "sh_f": 18, "el_f": 148, "sh_b": 30, "el_b": 98, "hip_b": -4, "hip_f": 4},
    "celebrate_jump": _SIDE | {"torso": -8, "head": -12, "sh_f": 148, "el_f": 18, "sh_b": 128, "el_b": 24, "hip_f": 62, "kn_f": -92, "hip_b": 24, "kn_b": -100},
    "sneak_peek": _SIDE | {"torso": 34, "head": -22, "sh_f": 36, "el_f": 108, "sh_b": 18, "el_b": 96, "hip_f": 28, "kn_f": -40, "hip_b": -26, "kn_b": -18},
    "fall_flat": _SIDE | {"rot": 90, "head": -30, "sh_f": 172, "el_f": 6, "sh_b": 150, "el_b": 10, "hip_f": -4, "kn_f": -6, "hip_b": -6, "kn_b": -10},
    "run_scared": _SIDE | {"torso": 20, "head": -18, "sh_f": -72, "el_f": 58, "sh_b": 118, "el_b": 40, "hip_f": 62, "kn_f": -78, "hip_b": -36, "kn_b": -50},
    "pray": _FRONT | {"head": 12, "torso": 2, "sh_b": 22, "el_b": -132, "sh_f": 22, "el_f": -132, "hip_b": 6, "hip_f": 6},
    "salute": _FRONT | {"head": -3, "sh_f": 135, "el_f": 100, "sh_b": 10, "el_b": 4, "hip_b": 5, "hip_f": 5},
    "shrug_big": _FRONT | {"torso": -3, "head": 14, "sh_b": 58, "el_b": 112, "sh_f": 58, "el_f": 112, "hip_b": 8, "hip_f": 8, "sq": 0.97},
    "facepalm_side": _SIDE | {"torso": 8, "head": 24, "sh_f": 66, "el_f": 122, "sh_b": 2, "el_b": 6, "hip_b": -4, "hip_f": 4},
}


def get_pose(name: str) -> Pose:
    try:
        return full_pose(POSES[name])
    except KeyError as exc:
        raise ValueError(f"unknown pose {name!r}; known: {', '.join(sorted(POSES))}") from exc


def resolve_pose(p: str | Pose) -> Pose:
    """Accept a pose name, a partial dict, or a dict with 'base' naming a pose plus overrides."""
    if isinstance(p, str):
        return get_pose(p)
    d = dict(p)
    base = d.pop("base", None)
    out = get_pose(str(base)) if base is not None else full_pose(None)
    out.update({k: float(v) for k, v in d.items()})
    return full_pose(out)  # validates keys
