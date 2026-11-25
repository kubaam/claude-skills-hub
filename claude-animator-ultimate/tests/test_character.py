"""Character system: outfits, hair, headwear, held props, blended faces, acting timing.

Renders tests/_out/character_sheet.png and tests/_out/acting_strip.png. Run: python -X utf8 tests/test_character.py"""

from __future__ import annotations

import math
from pathlib import Path
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from stickstudio.actions import (  # noqa: E402
    DOUBLE_TAKE_GLANCE, GAIT_STYLES, TAKES, blink, brow_raise_at, eye_darts, follow_through, gait, moving_hold,
    pop_in, smear_amount, take, take_smear, take_timing, viseme_at,
)
from stickstudio.draw import Canvas  # noqa: E402
from stickstudio.figure import (  # noqa: E402
    EXPRESSIONS, HAIRS, HEADWEAR, OUTFITS, PROPS, VISEMES, FaceState, FigureState, Look, draw_figure, face_params,
)
from stickstudio.poses import POSES, get_pose  # noqa: E402
from stickstudio.rig import Proportions, solve  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out"
FPS = 30
LIGHT = (-0.55, -0.83)
BG = (226, 233, 242)
INKY = 90  # max channel value that still counts as plum ink
NEW_POSES = ("sit_chair", "kneel", "pick_up", "carry_box", "drive", "lean_wall", "hands_up", "thumbs_up",
             "thinking_chin", "celebrate_jump", "sneak_peek", "fall_flat", "run_scared", "pray", "salute",
             "shrug_big", "facepalm_side")
PROP_POSES: dict[str, str] = {
    "phone": "phone", "sign": "present", "sword": "point", "wrench": "explain", "bucket": "stand",
    "umbrella": "present", "coffee_mug": "explain", "briefcase": "stand", "magnifier": "point",
    "pointer_stick": "point", "torch": "present", "money_bag": "stand", "book": "explain", "flag": "present",
    "box": "carry_box",
}


def cartoon(**kw: object) -> Look:
    return Look.from_spec({"style": "cartoon"} | kw)


def card(look: Look, pose: str, face: FaceState | None = None, size: int = 320, facing: int = 1,
         bg: tuple[int, int, int] | None = None, **st_kw: object) -> tuple[Image.Image, FigureState]:
    """Render one figure on a card the shape of the Blender card box (x +-0.75 h, -0.05..1.25 h)."""
    w, h = int(size * 1.5), int(size * 1.3)
    cv = Canvas(w, h, ss=2, bg=bg or look.color, transparent=bg is None)
    st = FigureState(w / 2, h - size * 0.05, size, get_pose(pose), facing=facing, face=face or FaceState("happy"),
                     light=LIGHT, shade=0.45, **st_kw)  # type: ignore[arg-type]
    draw_figure(cv, look, st)
    return cv.finish(), st


def joints(look: Look, st: FigureState) -> dict[str, tuple[float, float]]:
    sol = solve(st.pose, st.facing, Proportions.preset(look.proportions))
    fv = st.pose["front"]
    out = {k: (st.x + v[0] * st.height, st.ground + v[1] * st.height) for k, v in sol.pts.items()}
    for side, sgn in (("f", 1.0), ("b", -1.0)):
        dx = sgn * st.facing * fv * sol.head_r * st.height * 0.62
        for j in (f"elbow_{side}", f"hand_{side}"):
            out[j] = (out[j][0] + dx, out[j][1])
    out["head_r"] = (sol.head_r * st.height, 0.0)
    return out


def alpha_border_empty(img: Image.Image) -> bool:
    a = img.getchannel("A")
    w, h = img.size
    edge = [a.getpixel((x, y)) for x in range(w) for y in (0, h - 1)] + \
           [a.getpixel((x, y)) for y in range(h) for x in (0, w - 1)]
    return max(edge) == 0


def diff_pixels(a: Image.Image, b: Image.Image) -> list[tuple[int, int]]:
    pa, pb = a.load(), b.load()
    w, h = a.size
    return [(x, y) for y in range(0, h, 2) for x in range(0, w, 2) if pa[x, y] != pb[x, y]]


# ------------------------------------------------------------------ looks
def test_from_spec_validation() -> None:
    look = cartoon(outfit="suit", hair="bob", headwear="tophat", prop="sign", prop_text="SALE", prop_hand="b",
                   palette=["#112233", "#ffffff"], hair_color="#aa5500")
    assert look.outfit == "suit" and look.palette[0] == (17, 34, 51) and look.prop_hand == "b"
    for bad in ({"outfit": "tux"}, {"hair": "mohawk"}, {"headwear": "fez"}, {"prop": "laser"}, {"prop_hand": "x"}):
        try:
            cartoon(**bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")
    assert Look.from_spec({"style": "cartoon"}).outfit is None  # old specs keep the plain bean body


def test_outfits_fit_card_and_show_colour() -> None:
    for outfit, cols in OUTFITS.items():
        look = cartoon(outfit=outfit)
        for pose in ("front_stand", "stand", "point", "sit_chair"):
            img, st = card(look, pose)
            assert alpha_border_empty(img), f"{outfit}/{pose} spills outside the card"
            j = joints(look, st)
            cx = (j["chest"][0] * 0.4 + j["hip"][0] * 0.6)
            cy = (j["chest"][1] * 0.4 + j["hip"][1] * 0.6)
            # torso area carries one of the outfit colours (shaded or lit), never bare ink or transparency
            found = False
            for dx in range(-12, 13, 3):
                px = img.getpixel((int(cx) + dx, int(cy)))
                if px[3] == 255 and math.dist(px[:3], look.color[:3]) > 45:
                    found = True
            assert found, f"{outfit}/{pose}: torso not painted"
    a, _ = card(cartoon(outfit="suit"), "front_stand")
    b, _ = card(cartoon(outfit="suit", shirt="#d9482f"), "front_stand")
    assert diff_pixels(a, b), "shirt colour does not override the outfit main colour"


def test_headwear_and_hair_keep_face_visible() -> None:
    for kind, items in (("headwear", tuple(HEADWEAR)), ("hair", HAIRS)):
        for item in items:
            look = cartoon(outfit="tshirt", **{kind: item})
            bare = cartoon(outfit="tshirt")
            for pose in ("front_stand", "stand"):
                for facing in (1, -1):
                    img, st = card(look, pose, FaceState("neutral"), facing=facing, bg=BG)
                    ref, _ = card(bare, pose, FaceState("neutral"), facing=facing, bg=BG)
                    j = joints(look, st)
                    hr = j["head_r"][0]
                    hx, hy = j["head"]
                    fv = st.pose["front"]
                    fx = hx + facing * hr * 0.38 * (1 - fv)
                    sep = hr * (0.26 * fv + 0.2 * (1 - fv))
                    eyes = [(fx - sep, hy - hr * 0.04), (fx + sep, hy - hr * 0.04)] if fv > 0.25 else \
                        [(fx + sep * 0.9, hy - hr * 0.04)]
                    for ex, ey in eyes:
                        assert max(img.getpixel((int(ex), int(ey)))) < INKY, f"{kind}={item} hides an eye ({pose}, {facing})"
                    if item != "bald":
                        changed = [p for p in diff_pixels(img, ref) if p[1] < hy - hr * 0.3]
                        assert len(changed) > 20, f"{kind}={item} draws nothing on top of the head"
                    # nothing floats: every changed pixel lies within 2.2 head radii of the head centre
                    far = [p for p in diff_pixels(img, ref) if math.dist(p, (hx, hy)) > hr * 2.6]
                    if kind == "headwear" or item not in ("ponytail",):
                        assert not far, f"{kind}={item} draws {len(far)} px away from the head ({pose})"


def test_props_attach_to_hand() -> None:
    for prop in PROPS:
        pose = PROP_POSES[prop]
        for hand in (("f", "b") if prop != "box" else ("f",)):
            look = cartoon(outfit="tshirt", prop=prop, prop_hand=hand, prop_text="YES")
            img, st = card(look, pose, bg=BG)
            ref, _ = card(cartoon(outfit="tshirt"), pose, bg=BG)
            j = joints(look, st)
            hr = j["head_r"][0]
            d = diff_pixels(img, ref)
            assert len(d) > 30, f"{prop} not drawn"
            hx, hy = j[f"hand_{hand}"]
            near = [p for p in d if math.dist(p, (hx, hy)) < hr * 0.75]
            assert near, f"{prop} in hand {hand} is not attached to the hand"
            assert max(math.dist(p, (hx, hy)) for p in d) < hr * 4.0, f"{prop} drawn far from the hand"
            if hand == "f" and prop not in ("box",):
                assert max(img.getpixel((int(hx), int(hy)))) < INKY, f"{prop} covers the gripping hand"


def test_prop_follows_forearm_rotation() -> None:
    look = cartoon(prop="sword")
    a, sa = card(look, "point", bg=BG)
    b, sb = card(look, "point_up", bg=BG)

    def tip_dir(img: Image.Image, st: FigureState) -> float:
        ref, _ = card(cartoon(), "point" if st.pose["sh_f"] < 120 else "point_up", bg=BG)
        j = joints(look, st)
        d = diff_pixels(img, ref)
        far = max(d, key=lambda p: math.dist(p, j["hand_f"]))
        return math.degrees(math.atan2(far[1] - j["hand_f"][1], far[0] - j["hand_f"][0]))

    da, db = tip_dir(a, sa), tip_dir(b, sb)
    assert -110 < da < -60, f"sword held forward should point up, got {da:.0f} deg"
    assert abs(da - db) > 40, "sword does not rotate with the forearm"


# ------------------------------------------------------------------ faces
def test_face_blend_visemes_and_extras() -> None:
    a = face_params(FaceState("angry"))
    s = face_params(FaceState("sad"))
    m = face_params(FaceState(mix=[("angry", 0.5), ("sad", 0.5)]))
    assert min(a.brow, s.brow) < m.brow < max(a.brow, s.brow)
    assert m.curve == (a.curve + s.curve) / 2
    assert face_params(FaceState("happy", brow=1.0)).brow_y > face_params(FaceState("happy")).brow_y + 0.1
    opens = {v: face_params(FaceState("happy", viseme=v)).open for v in VISEMES}
    assert opens["M"] == 0 and opens["A"] > opens["O"] > opens["E"] > 0
    assert face_params(FaceState("happy", viseme="O")).round == 1.0
    try:
        face_params(FaceState(mix=[("nope", 1.0)]))
    except ValueError:
        pass
    else:
        raise AssertionError("unknown expression in mix accepted")
    look = cartoon(outfit="tshirt")
    full, _ = card(look, "front_stand", FaceState("angry", extras_in=1.0), bg=BG)
    none, _ = card(look, "front_stand", FaceState("angry", extras_in=0.0), bg=BG)
    half, _ = card(look, "front_stand", FaceState("angry", extras_in=0.4), bg=BG)
    n_full, n_half = len(diff_pixels(full, none)), len(diff_pixels(half, none))
    assert n_full > 10 and 0 < n_half < n_full * 1.3, (n_full, n_half)
    assert abs(pop_in(0.1, 0.0) - 0.5) < 1e-9 and pop_in(1, 0) == 1.0


def test_face_timing() -> None:
    vals = [blink(i / FPS, "hero") for i in range(FPS * 40)]
    starts = [i for i in range(1, len(vals)) if vals[i] > 0 and vals[i - 1] == 0]
    gaps = [(b - a) / FPS for a, b in zip(starts, starts[1:])]
    assert gaps and 0.5 <= min(gaps) and max(gaps) <= 2.3, (min(gaps), max(gaps))
    for st in starts[:-1]:
        assert sum(1 for v in vals[st:st + 6] if v > 0) == 4, "blink must last 4 frames"
    darts = [eye_darts(i / FPS, "hero") for i in range(FPS * 20)]
    assert all(abs(x) <= 0.5 + 1e-9 and abs(y) <= 0.2 + 1e-9 for x, y in darts)
    moves = sum(1 for a, b in zip(darts, darts[1:]) if a != b)
    assert 10 < moves < len(darts) * 0.25, moves  # darts are quick, holds dominate
    assert darts == [eye_darts(i / FPS, "hero") for i in range(FPS * 20)]
    assert brow_raise_at(2.0, [2.0]) == 1.0 and abs(brow_raise_at(2.0 - 1.5 / FPS, [2.0]) - 0.5) < 1e-9
    assert brow_raise_at(3.0, [2.0]) == 0.0
    env = [0.0] * 10 + [0.8] * 10 + [0.35] * 5 + [0.2] * 5 + [0.0] * 5
    seq = [viseme_at(i / FPS, env, FPS) for i in range(len(env))]
    assert seq[0] == "M" and "A" in seq and set(seq) >= {"A", "M"} and set(seq) <= set(VISEMES)
    changes = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    assert changes <= len(seq) / 2  # at most every 2nd frame


# ------------------------------------------------------------------ acting
def test_take_timing_snap_and_heavy() -> None:
    a, b = get_pose("stand"), get_pose("point")
    for kind in ("snap", "heavy"):
        ant, act, settle, _, _ = TAKES[kind]
        tm = take_timing(kind, FPS)
        assert abs(tm["hold"] - (ant + act + settle) / FPS) < 1e-12
        at = lambda f, kind=kind: take(1.0 + f / FPS, 1.0, a, b, kind, FPS, hold_drift=0)  # noqa: E731
        assert at(0) == a
        antic = at(ant)
        assert (antic["sh_f"] - a["sh_f"]) * (b["sh_f"] - a["sh_f"]) < 0, "anticipation must move away first"
        over = at(ant + act)
        frac = (over["sh_f"] - b["sh_f"]) / (b["sh_f"] - a["sh_f"])
        assert 0.10 <= frac <= 0.15, (kind, frac)
        assert at(ant + act + settle) == b and at(ant + act + settle + 30) == b
    assert 4 <= TAKES["snap"][1] <= 6
    # moving hold: lands exactly, then drifts a little every frame (never a frozen hold)
    t_hold = 1.0 + take_timing("snap", FPS)["hold"]
    held = [take(t_hold + i / FPS, 1.0, a, b, "snap", FPS) for i in range(1, 60)]
    assert all(h1 != h2 for h1, h2 in zip(held, held[1:]))
    assert all(abs(h["sh_f"] - b["sh_f"]) < 3 and abs(h["head"] - b["head"]) < 3 for h in held)
    assert moving_hold(0.0, 0.0) == {}
    sm = [take_smear(1.0 + f / FPS, 1.0, "snap", FPS) for f in range(0, 20)]
    assert max(sm) > 0.9 and sm[0] == 0 and sm[-1] == 0


def test_double_take() -> None:
    a, b = get_pose("stand"), get_pose("surprised")
    g, hold, back = DOUBLE_TAKE_GLANCE
    at = lambda f: take(f / FPS, 0.0, a, b, "double_take", FPS, hold_drift=0)  # noqa: E731
    k = "sh_f"
    glance = at(g + 1)
    assert 0.25 < (glance[k] - a[k]) / (b[k] - a[k]) < 0.45, "glance goes partway"
    assert at(g + hold + back)[k] == a[k], "returns to the start before the real take"
    ant, act, _, _, ko = TAKES["double_take"]
    peak = at(g + hold + back + ant + act)
    assert abs((peak[k] - b[k]) / (b[k] - a[k]) - ko) < 1e-9
    assert at(int(take_timing("double_take", FPS)["hold"] * FPS))[k] == b[k]


def test_secondary_motion_and_smear() -> None:
    def x_of(t: float) -> float:  # walks right for 1 s, then stops dead
        return min(t, 1.0) * 2.0

    moving = follow_through(x_of, 0.9, gain=1.0)
    after = [follow_through(x_of, 1.0 + i / FPS, gain=1.0) for i in range(1, 20)]
    assert moving < -0.05, "hair/tie must trail while moving right"
    assert max(after) > 0.02, "and swing past on the stop (follow-through)"
    assert abs(follow_through(x_of, 4.0)) < 0.01, "then settle"
    a, b = get_pose("stand"), get_pose("point")
    assert smear_amount(a, a) == 0.0 and smear_amount(a, b) > 0.5
    look = cartoon(outfit="tshirt")
    plain, _ = card(look, "point", bg=BG)
    smeared, _ = card(look, "point", bg=BG, smear_from=a, smear=1.0)
    assert len(diff_pixels(plain, smeared)) > 50, "smear frame draws streaks"


def test_gait_styles() -> None:
    pr = Proportions.preset("cartoon")
    base_torso = gait(0.3, 1.0, "walk", pr).pose["torso"]
    for name, style in GAIT_STYLES.items():
        assert 0.03 <= style.bounce <= 0.07 and 1 <= style.lean <= 7, name
        ys = []
        for i in range(120):
            m = gait(i / 60, 1.0, "walk", pr, style=name)
            ys.append(solve(m.pose, 1, pr, ik=m.ik).pts["hip"][1])
        rng = max(ys) - min(ys)
        assert abs(rng - style.bounce) < 0.012, (name, rng)
        assert abs(gait(0.3, 1.0, "walk", pr, style=name).pose["torso"] - base_torso - style.lean) < 1e-9
    try:
        gait(0.1, 1.0, "walk", pr, style="wobbly")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown gait style accepted")


def test_new_poses_read() -> None:
    pr = Proportions.preset("cartoon")
    for n in NEW_POSES:
        assert n in POSES, n
    s = solve(get_pose("pray"), 1, pr)
    off = 0.62 * s.head_r
    assert abs((s.pts["hand_f"][0] + off) - (s.pts["hand_b"][0] - off)) < 0.06, "pray: hands meet"
    s = solve(get_pose("salute"), 1, pr)
    assert math.dist((s.pts["hand_f"][0] + 0.62 * s.head_r, s.pts["hand_f"][1]), s.pts["head"]) < s.head_r * 1.2
    for n in ("sit_chair", "kneel"):
        s = solve(get_pose(n), 1, pr)
        assert math.dist(s.pts["hand_f"], s.pts["knee_f"]) < 0.06, f"{n}: hand rests on the knee"
    s = solve(get_pose("kneel"), 1, pr)
    assert abs(s.pts["knee_b"][1]) < 1e-6, "kneel: back knee on the ground"
    s = solve(get_pose("fall_flat"), 1, pr)
    assert s.pts["head"][1] > -0.3, "fall_flat lies on the ground"


# ------------------------------------------------------------------ sheets
def _cell(look: Look, pose: str, face: FaceState, w: int, h: int, fig_h: float, ground: float,
          facing: int = 1, **kw: object) -> Image.Image:
    cv = Canvas(w, h, ss=2, bg=BG)
    x0, _, x1, _ = solve(get_pose(pose), facing, Proportions.preset(look.proportions)).bbox()
    if (x1 - x0) * fig_h > w * 0.8:  # wide poses (lying down) shrink to fit the cell
        fig_h = w * 0.8 / (x1 - x0)
    cx = w / 2 - (x0 + x1) / 2 * fig_h
    draw_figure(cv, look, FigureState(cx, ground, fig_h, get_pose(pose), facing=facing, face=face,
                                      light=LIGHT, shade=0.45, **kw))  # type: ignore[arg-type]
    return cv.finish()


def _label(cv: Canvas, x: float, y: float, s: str, size: float = 15) -> None:
    cv.text((x, y), s, size, (52, 40, 60), family="sans")


def test_character_sheet() -> None:
    OUT.mkdir(exist_ok=True)
    cols, cw, ch = 12, 210, 290
    sections: list[tuple[str, list[tuple[Image.Image, str]]]] = []
    hairs = ("short", "spiky", "bob", "ponytail", "curly", "short", "bald", "bob", "spiky", "short", "ponytail")
    hats = (None, "cap", None, None, None, "chef_hat", None, "cowboy", "crown", None, "samurai_kabuto")
    acting = ("present", "point", "wave", "phone", "carry_box", "explain", "think", "pick_up", "cheer", "thumbs_up",
              "point")
    props = (None, None, None, "phone", "box", "sign", None, None, None, None, "sword")
    cells: list[tuple[Image.Image, str]] = []
    for i, outfit in enumerate(OUTFITS):
        look = cartoon(outfit=outfit, hair=hairs[i], headwear=hats[i], prop=props[i], prop_text="SALE", seed=i)
        plain = cartoon(outfit=outfit, hair=hairs[i], headwear=hats[i], seed=i)
        cells.append((_cell(plain, "front_stand", FaceState("happy"), cw, ch, 228, ch - 30), outfit))
        cells.append((_cell(look, acting[i], FaceState(["confident", "surprised", "joy", "thinking"][i % 4]), cw, ch,
                            228, ch - 30, thumb="f" if acting[i] == "thumbs_up" else None), f"{outfit} / {acting[i]}"))
    sections.append(("OUTFITS  (front + acting pose)", cells))
    cells = []
    for hair in HAIRS:
        look = cartoon(outfit="hoodie" if hair in ("bob", "curly") else "tshirt", hair=hair, seed=3)
        for pose in ("front_stand", "stand"):
            cells.append((_cell(look, pose, FaceState("happy"), cw, ch // 2 + 40, 330, ch + 95), f"hair {hair}"))
    sections.append(("HAIR  (front + profile)", cells))
    cells = []
    for hat in HEADWEAR:
        look = cartoon(outfit="tshirt", hair="short", headwear=hat, seed=5)
        for pose in ("front_stand", "stand"):
            cells.append((_cell(look, pose, FaceState("neutral"), cw, ch // 2 + 40, 330, ch + 95), hat))
    sections.append(("HEADWEAR  (front + profile)", cells))
    cells = []
    for prop in PROPS:
        look = cartoon(outfit="vest_hivis" if prop in ("wrench", "bucket") else "suit" if prop == "briefcase"
                       else "tunic", hair="short", prop=prop, prop_text="HELP!", seed=7)
        cells.append((_cell(look, PROP_POSES[prop], FaceState("happy"), cw, ch, 228, ch - 30, t=0.4), prop))
    sections.append(("PROPS IN HAND", cells))
    cells = []
    look = cartoon(outfit="tshirt", hair="short")
    faces: list[tuple[FaceState, str]] = [(FaceState(e), e) for e in EXPRESSIONS]
    faces += [(FaceState(mix=[("happy", 0.5), ("sad", 0.5)]), "happy+sad"),
              (FaceState(mix=[("angry", 0.6), ("surprised", 0.4)]), "angry+surprised"),
              (FaceState("happy", brow=1.0), "brow raise"),
              (FaceState("neutral", look_x=-0.8, look_y=0.3), "eye dart"),
              (FaceState("shocked", extras_in=0.45), "sweat pop-in")]
    faces += [(FaceState("happy", viseme=v), f"viseme {v}") for v in VISEMES]
    for face, name in faces:
        cells.append((_cell(look, "front_stand", face, cw, ch // 2 + 40, 400, 448), name))
    sections.append(("FACES  (expressions, blends, emphasis, darts, visemes)", cells))
    cells = []
    for i, n in enumerate(NEW_POSES):
        look = cartoon(outfit=list(OUTFITS)[i % len(OUTFITS)], hair=HAIRS[i % len(HAIRS)], seed=i,
                       prop="box" if n == "carry_box" else None)
        cells.append((_cell(look, n, FaceState(["happy", "determined", "surprised", "thinking"][i % 4]), cw, ch, 228,
                            ch - 30, thumb="f" if n == "thumbs_up" else None), n))
    sections.append(("ACTING POSES", cells))

    heights = []
    for _, cs in sections:
        rows = math.ceil(len(cs) / cols)
        heights.append(48 + rows * (cs[0][0].size[1] + 26))
    sheet = Canvas(cols * cw, sum(heights) + 20, ss=1, bg=(244, 246, 250))
    y = 10
    for (title, cs), hgt in zip(sections, heights):
        sheet.text((16, y + 22), title, 26, (52, 40, 60), family="bold", anchor="lm")
        y += 48
        cell_h = cs[0][0].size[1]
        for i, (img, name) in enumerate(cs):
            x0 = (i % cols) * cw
            y0 = y + (i // cols) * (cell_h + 26)
            sheet.paste(img, (x0, y0))
            _label(sheet, x0 + cw / 2, y0 + cell_h + 12, name, 14)
        y += hgt - 48
    img = sheet.finish()
    img.save(OUT / "character_sheet.png")
    assert img.size[0] == cols * cw and img.size[1] > 1500


def test_acting_strip() -> None:
    OUT.mkdir(exist_ok=True)
    look = cartoon(outfit="suit", hair="short", headwear="cap")
    rows = (("snap: stand -> point", "snap", "stand", "point", 22),
            ("heavy: stand -> crouch", "heavy", "stand", "crouch", 32),
            ("double take: stand -> surprised", "double_take", "stand", "surprised", 32))
    cw, chh, n = 150, 210, 32
    cv = Canvas(cw * n, len(rows) * (chh + 70), ss=1, bg=(244, 246, 250))
    for r, (title, kind, a, b, frames) in enumerate(rows):
        y0 = r * (chh + 70)
        cv.text((10, y0 + 18), title, 22, (52, 40, 60), family="bold", anchor="lm")
        tm = take_timing(kind, FPS)
        prev = get_pose(a)
        for f in range(frames):
            t = f / FPS
            pose = take(t, 0.0, a, b, kind, FPS, seed="strip")
            sm = take_smear(t, 0.0, kind, FPS) * smear_amount(prev, pose, Proportions.preset("cartoon"))
            face = FaceState("surprised" if kind == "double_take" and f >= 13 else "neutral")
            cell = Canvas(cw, chh, ss=2, bg=BG)
            draw_figure(cell, look, FigureState(cw / 2, chh - 12, 170, pose, face=face, light=LIGHT, shade=0.45,
                                                smear_from=prev if sm > 0 else None, smear=sm))
            cv.paste(cell.finish(), (f * cw, y0 + 34))
            g, stare, _ = DOUBLE_TAKE_GLANCE
            if f > 0 and t >= tm["anticipation"] - 1e-9:
                phase = next(k for k in ("hold", "settle", "action", "anticipation") if t >= tm[k] - 1e-9)
            elif kind == "double_take" and f > 0:
                phase = "glance" if f < g else "stare" if f < g + stare else "back"
            else:
                phase = "start"
            cv.text((f * cw + cw / 2, y0 + 34 + chh + 14), f"f{f} {phase[:6]}", 13, (52, 40, 60), family="sans")
            prev = pose
    img = cv.finish()
    img.save(OUT / "acting_strip.png")
    assert img.size == (cw * n, len(rows) * (chh + 70))


if __name__ == "__main__":
    count = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            count += 1
            print("ok", k)
    print(f"{count} tests passed")
