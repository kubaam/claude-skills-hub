"""B2: renderer-independent motion (actions, 3D lift, fx overlays). Run: python -X utf8 tests/test_motion.py"""

from __future__ import annotations

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PIL import Image  # noqa: E402

from stickstudio.actions import (GAIT_STYLES, GAITS, apply_layers, blink_at, breathe, gait, jump, mouth_at, pose_at,  # noqa: E402
                                 pose_key, recoil, talk_gesture)
from stickstudio.draw import Canvas  # noqa: E402
from stickstudio.fx import TRANSITIONS, confetti, grain, impact, transition, vignette  # noqa: E402
from stickstudio.pose3d import HIP_W, SEGMENTS, Placement, advance, joints3d, world_joints  # noqa: E402
from stickstudio.poses import POSES, get_pose  # noqa: E402
from stickstudio.rig import Proportions  # noqa: E402


def test_pose_track() -> None:
    keys = [pose_key(0, "stand"), pose_key(1, "cheer", "out_back"), pose_key(2, {"base": "wave", "el_f": 10})]
    assert pose_at(keys, -1) == get_pose("stand")
    assert pose_at(keys, 1)["sh_f"] == get_pose("cheer")["sh_f"]
    assert pose_at(keys, 9)["el_f"] == 10
    mid = pose_at(keys, 0.5)["sh_f"]
    assert get_pose("stand")["sh_f"] < mid


def test_gait_feet_planted_in_world() -> None:
    pr = Proportions()
    for kind, g in GAITS.items():
        speed = 1.2
        dt = 1 / 120
        stance_samples: list[tuple[float, float]] = []
        prev_phase = None
        for i in range(int(3 * g.cycle / speed / dt)):
            t = i * dt
            m = gait(t, speed, kind, pr)
            phase = (m.dx / g.cycle) % 1.0
            j = joints3d(m.pose, pr, m.ik)
            world_fwd = m.dx + j["foot_f"][0]
            if phase < g.stance * 0.95 and (prev_phase is None or phase > prev_phase):
                stance_samples.append((world_fwd, j["foot_f"][2]))
            elif stance_samples:
                xs = [s[0] for s in stance_samples]
                assert max(xs) - min(xs) < 2e-3, f"{kind}: planted foot slid {max(xs) - min(xs):.4f}"
                assert all(abs(s[1]) < 2e-3 for s in stance_samples), f"{kind}: planted foot off ground"
                stance_samples = []
            prev_phase = phase
        knee = joints3d(gait(0.3, speed, kind, pr).pose, pr, gait(0.3, speed, kind, pr).ik)
        assert knee["knee_f"][2] > 0.08 and knee["hip"][2] > 0.27, kind  # knees above ground, no deep crouch


def test_gait_styles_keep_feet_planted() -> None:
    pr = Proportions.preset("cartoon")
    for style in GAIT_STYLES:
        for kind in ("walk", "run"):
            speed, dt = 1.0, 1 / 120
            g = GAITS[kind]
            planted: list[float] = []
            for i in range(int(2.5 * g.cycle / speed / dt)):
                m = gait(i * dt, speed, kind, pr, style=style)
                cycle = g.cycle * GAIT_STYLES[style].stride
                j = joints3d(m.pose, pr, m.ik)
                assert min(v[2] for v in j.values()) > -1e-6, (style, kind)
                if (m.dx / cycle) % 1.0 < g.stance * 0.9:
                    planted.append(m.dx + j["foot_f"][0])
                elif planted:
                    assert max(planted) - min(planted) < 2e-3, (style, kind)
                    planted = []


def test_jump_arc_and_landing() -> None:
    ys = [jump(t / 100, 0, 1.1).pose["y"] for t in range(0, 111)]
    assert min(ys) < -0.3  # airborne
    assert abs(ys[-1]) < 1e-9
    sq = [jump(t / 100, 0, 1.1).pose["sq"] for t in range(0, 111)]
    assert min(sq) < 0.9 and max(sq) > 1.05  # squash and stretch both happen
    assert jump(5, 0, 1.1).pose["sh_f"] == get_pose("stand")["sh_f"]


def test_layers_and_face_timing() -> None:
    p = apply_layers(get_pose("explain"), breathe(1.3, 7), talk_gesture(1.3, 7), recoil(0.2, 0.0))
    assert set(p) == set(get_pose("stand"))
    vals = [blink_at(i / 30, "rick") for i in range(30 * 20)]
    assert all(0 <= v <= 1 for v in vals) and sum(v > 0.5 for v in vals) >= 4
    assert vals == [blink_at(i / 30, "rick") for i in range(30 * 20)]
    env = [0.0, 0.5, 1.0, 0.2]
    assert mouth_at(0.0, env, 10) == 0.0 and mouth_at(0.2, env, 10) == 1.0 and mouth_at(5, env, 10) == 0.0


def test_lift_side_and_front() -> None:
    pr = Proportions()
    side = joints3d(get_pose("point"), pr)
    assert side["hand_f"][0] > 0.2 and abs(side["hand_f"][1] - (side["chest"][1] + 0.075)) < 1e-9
    front = joints3d(get_pose("tpose"), pr)
    assert abs(front["hand_f"][0]) < 1e-9 and front["hand_f"][1] > 0.35 and front["hand_b"][1] < -0.35
    assert abs(front["hand_f"][1] + front["hand_b"][1]) < 1e-9  # symmetric
    for name in POSES:
        j = joints3d(get_pose(name), pr)
        assert min(v[2] for v in j.values()) > -1e-6, name  # nothing below ground
        for _, a, b in SEGMENTS:
            assert math.dist(j[a], j[b]) > 1e-4, (name, a, b)
    assert abs(front["hipj_f"][1] - HIP_W) < 1e-9


def test_world_transform() -> None:
    pl = Placement(1.0, 2.0, 0.5, yaw=90, height=1.8)
    w = world_joints(get_pose("point"), pl)
    assert w["hand_f"][0] > 1.0 + 0.3  # yaw 90 faces +X
    assert abs(min(v[2] for v in w.values()) - 0.5) < 1e-6
    a = advance(Placement(0, 0, 0, yaw=0, height=2.0), 1.5)
    assert abs(a.y + 3.0) < 1e-9 and abs(a.x) < 1e-9


def test_fx_overlays() -> None:
    cv = Canvas(320, 180)
    impact(cv, 160, 90, 50, 0.08, seed=3)
    confetti(cv, 320, 180, 0.5, seed=1)
    img = cv.finish()
    assert len(img.getcolors(1 << 16) or []) > 10
    a, b = Image.new("RGB", (64, 36), (0, 0, 0)), Image.new("RGB", (64, 36), (255, 255, 255))
    for kind in TRANSITIONS:
        assert transition(a, b, kind, 0) is a and transition(a, b, kind, 1) is b
        transition(a, b, kind, 0.5)
    g1, g2 = grain(b, 0.05, 7, 1), grain(b, 0.05, 7, 1)
    assert g1.tobytes() == g2.tobytes()
    assert vignette(b, 0.5).getpixel((0, 0))[0] < 200


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
