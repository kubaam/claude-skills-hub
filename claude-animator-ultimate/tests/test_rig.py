"""B1: rig FK/IK, pose library, easing, canvas + figure drawing. Run: python -X utf8 tests/test_rig.py"""

from __future__ import annotations

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from stickstudio.draw import Canvas  # noqa: E402
from stickstudio.ease import EASES, hash01, noise1, progress  # noqa: E402
from stickstudio.figure import EXPRESSIONS, FaceState, FigureState, Look, draw_figure  # noqa: E402
from stickstudio.poses import POSES, get_pose, resolve_pose  # noqa: E402
from stickstudio.rig import NEUTRAL, Proportions, blend, full_pose, ik2, solve  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out"


def test_easing() -> None:
    for name, fn in EASES.items():
        assert abs(fn(0.0)) < 1e-9, name
        assert abs(fn(1.0) - 1.0) < 1e-6, name
    assert progress(5, 0, 0) == 1.0 and progress(-1, 0, 0) == 0.0
    assert hash01(1, "a") == hash01(1, "a") and hash01(1, "a") != hash01(2, "a")
    assert all(-1.0 <= noise1(x / 7, 3) <= 1.0 for x in range(200))


def test_ik_reaches_and_clamps() -> None:
    mid, end = ik2((0, 0), (0.3, 0.1), 0.2, 0.2, 1)
    assert math.dist(end, (0.3, 0.1)) < 1e-6
    assert abs(math.dist((0, 0), mid) - 0.2) < 1e-6 and abs(math.dist(mid, end) - 0.2) < 1e-6
    _, end = ik2((0, 0), (5, 0), 0.2, 0.2, 1)  # unreachable -> full extension on the line
    assert abs(math.dist((0, 0), end) - 0.4) < 1e-5 and abs(end[1]) < 1e-9
    m1, _ = ik2((0, 0), (0.3, 0), 0.2, 0.2, 1)
    m2, _ = ik2((0, 0), (0.3, 0), 0.2, 0.2, -1)
    assert m1[1] * m2[1] < 0  # bend flips side
    s = solve(get_pose("stand"), 1, ik={"leg_f": (0.05, 0.0), "arm_f": (0.15, -0.55)})
    assert s.pts["knee_f"][0] > s.pts["hip"][0]  # knee bulges forward
    assert s.pts["elbow_f"][0] < s.pts["hand_f"][0]  # elbow trails behind the hand


def test_grounding_and_bone_lengths() -> None:
    pr = Proportions()
    for name in POSES:
        s = solve(get_pose(name), 1, pr)
        low = max(max(v[1] for v in s.pts.values()), s.pts["head"][1] + s.head_r)
        assert abs(low) < 1e-6, f"{name} not grounded: {low}"
        if get_pose(name)["sq"] == 1.0:
            assert abs(math.dist(s.pts["hip"], s.pts["knee_f"]) - pr.thigh) < 1e-6
            assert abs(math.dist(s.pts["elbow_b"], s.pts["hand_b"]) - pr.forearm) < 1e-6
    st = solve(NEUTRAL)
    assert abs(st.pts["head"][1] - -(pr.thigh + pr.shin + pr.torso + pr.neck + pr.head_r)) < 1e-6


def test_facing_mirrors() -> None:
    p = get_pose("point")
    r, l = solve(p, 1), solve(p, -1)
    for k in r.pts:
        assert abs(r.pts[k][0] + l.pts[k][0]) < 1e-9 and abs(r.pts[k][1] - l.pts[k][1]) < 1e-9
    assert r.pts["hand_f"][0] > 0.2  # pointing forward


def test_front_view_symmetry() -> None:
    s = solve(get_pose("tpose"))
    assert abs(s.pts["hand_f"][0] + s.pts["hand_b"][0]) < 1e-9
    assert s.pts["hand_f"][0] > 0.3


def test_squash_preserves_area() -> None:
    a = solve(get_pose("stand"))
    b = solve(full_pose(get_pose("stand") | {"sq": 0.8}))
    ha = -a.pts["head"][1]
    hb = -b.pts["head"][1]
    assert abs(hb / ha - 0.8) < 1e-6


def test_validation() -> None:
    for bad in ({"torsoo": 1}, ):
        try:
            full_pose(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("typo key accepted")
    try:
        get_pose("nope")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown pose accepted")
    assert resolve_pose({"base": "wave", "el_f": 10})["el_f"] == 10
    assert blend(get_pose("stand"), get_pose("cheer"), 0.5)["sh_f"] == (10 + 150) / 2


def test_legacy_looks_and_new_layers_render() -> None:
    cv = Canvas(360, 240, ss=2)
    old = Look.from_spec({"style": "cartoon", "shirt": "#d9482f", "accessories": ["cap", "tie"]})
    assert old.outfit is None and old.hair is None and old.headwear is None and old.prop is None
    draw_figure(cv, old, FigureState(90, 220, 200, get_pose("stand"), face=FaceState("happy")))
    stick = Look(hair="spiky", headwear="tophat", prop="sword")  # layers also work on classic stick figures
    draw_figure(cv, stick, FigureState(270, 220, 200, get_pose("point"), face=FaceState(mix=[("happy", 1.0)])))
    img = cv.finish().convert("L")
    assert sum(1 for x in range(0, 360, 3) for y in range(0, 240, 3) if img.getpixel((x, y)) < 80) > 100


def test_pose_sheet_renders() -> None:
    OUT.mkdir(exist_ok=True)
    names = sorted(POSES)
    cols = 8
    rows = math.ceil(len(names) / cols)
    cell = 240
    cv = Canvas(cols * cell, rows * cell, ss=2)
    exprs = sorted(EXPRESSIONS)
    look = Look(shirt=(66, 135, 245), accessories=("cap",))
    for i, n in enumerate(names):
        x = (i % cols) * cell + cell / 2
        y = (i // cols) * cell + cell * 0.86
        draw_figure(cv, look if i % 3 == 0 else Look(), FigureState(x, y, cell * 0.7, get_pose(n),
                    face=FaceState(expr=exprs[i % len(exprs)])))
        cv.text((x, y + cell * 0.08), n, 16, (200, 30, 30), family="sans")
    img = cv.finish()
    assert img.size == (cols * cell, rows * cell)
    img.save(OUT / "pose_sheet.png")
    # pixel sanity: something dark was drawn in every cell
    px = img.convert("L").load()
    for i in range(len(names)):
        cx0, cy0 = (i % cols) * cell, (i // cols) * cell
        dark = sum(1 for xx in range(cx0, cx0 + cell, 4) for yy in range(cy0, cy0 + cell, 4) if px[xx, yy] < 80)
        assert dark > 20, f"cell {names[i]} empty"


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
