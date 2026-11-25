"""Stick-figure renderer: body, head, expressive face, outfits, hair, headwear, held props and accessories."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
import math

from PIL import Image

from .draw import Canvas, Color, Vec, hex_color, mix
from .ease import out_back
from .rig import NEUTRAL, Pose, Proportions, Solved, solve

INK: Color = (20, 20, 24)
WHITE: Color = (255, 255, 255)
PLUM: Color = (36, 23, 38)  # cartoon-style character ink
STYLES: tuple[str, ...] = ("stick", "cartoon")
SHADOW: Color = (40, 36, 80)  # violet-blue form shadow (never brown)

# eyes, brows (deg, + = angry inner-down), mouth, extras
EXPRESSIONS: dict[str, dict[str, object]] = {
    "neutral": {"eyes": "dot", "brow": 0, "mouth": "flat"},
    "happy": {"eyes": "dot", "brow": -6, "mouth": "smile"},
    "joy": {"eyes": "happy", "brow": -10, "mouth": "grin"},
    "laugh": {"eyes": "happy", "brow": -12, "mouth": "open_smile"},
    "sad": {"eyes": "dot", "brow": -22, "mouth": "frown"},
    "cry": {"eyes": "closed", "brow": -25, "mouth": "wavy", "extras": ("tears",)},
    "angry": {"eyes": "dot", "brow": 28, "mouth": "frown", "extras": ("anger",)},
    "furious": {"eyes": "wide", "brow": 35, "mouth": "teeth", "extras": ("anger",)},
    "surprised": {"eyes": "wide", "brow": -18, "mouth": "o"},
    "shocked": {"eyes": "wide", "brow": -25, "mouth": "big_o", "extras": ("sweat",)},
    "scared": {"eyes": "wide", "brow": -20, "mouth": "wavy", "extras": ("sweat",)},
    "nervous": {"eyes": "dot", "brow": -15, "mouth": "wavy", "extras": ("sweat",)},
    "thinking": {"eyes": "look_up", "brow": 8, "mouth": "smirk"},
    "smirk": {"eyes": "half", "brow": 10, "mouth": "smirk"},
    "confident": {"eyes": "half", "brow": 6, "mouth": "smile"},
    "bored": {"eyes": "half", "brow": 0, "mouth": "flat"},
    "tired": {"eyes": "closed", "brow": -8, "mouth": "flat"},
    "love": {"eyes": "heart", "brow": -10, "mouth": "smile", "extras": ("blush",)},
    "embarrassed": {"eyes": "closed", "brow": -12, "mouth": "wavy", "extras": ("blush", "sweat")},
    "dizzy": {"eyes": "spiral", "brow": 0, "mouth": "wavy"},
    "dead": {"eyes": "x", "brow": 0, "mouth": "flat"},
    "determined": {"eyes": "dot", "brow": 20, "mouth": "flat"},
    "evil": {"eyes": "half", "brow": 32, "mouth": "grin"},
    "sleep": {"eyes": "closed", "brow": 0, "mouth": "o"},
}

ACCESSORIES: tuple[str, ...] = (
    "cap", "tophat", "crown", "hair_spiky", "hair_long", "bow", "glasses", "sunglasses",
    "tie", "scarf", "cape", "beard", "mustache", "headband", "helmet", "backpack", "skirt", "hood",
)

# outfit -> default (main, second, third) colours; Look.shirt overrides main, Look.palette overrides any
OUTFITS: dict[str, tuple[Color, Color, Color]] = {
    "tunic": ((79, 127, 191), (124, 84, 52), (236, 196, 92)),
    "tshirt": ((226, 82, 64), (150, 44, 40), (250, 250, 250)),
    "suit": ((52, 60, 84), (246, 246, 246), (204, 40, 54)),
    "dress": ((222, 93, 131), (252, 214, 110), (255, 255, 255)),
    "lab_coat": ((246, 247, 250), (120, 172, 222), (52, 104, 200)),
    "hoodie": ((88, 160, 110), (62, 124, 84), (250, 250, 250)),
    "vest_hivis": ((70, 84, 110), (255, 150, 30), (216, 222, 230)),
    "uniform": ((44, 70, 130), (32, 30, 40), (238, 192, 60)),
    "robe": ((110, 70, 160), (240, 200, 90), (204, 62, 62)),
    "overalls": ((228, 84, 72), (62, 104, 174), (240, 200, 80)),
    "armor": ((164, 174, 190), (98, 66, 46), (228, 186, 70)),
}
HAIRS: tuple[str, ...] = ("short", "spiky", "bob", "ponytail", "bald", "curly")
HEADWEAR: dict[str, Color] = {  # headwear -> default colour
    "cap": (45, 108, 223), "hardhat": (250, 200, 40), "beanie": (214, 72, 64), "tophat": (64, 58, 78),
    "crown": (246, 192, 44), "helmet": (104, 124, 74), "chef_hat": (252, 252, 252), "cowboy": (156, 102, 58),
    "headband": (220, 48, 56), "samurai_kabuto": (44, 48, 72),
}
PROPS: tuple[str, ...] = ("phone", "sign", "sword", "wrench", "bucket", "umbrella", "coffee_mug", "briefcase",
                          "magnifier", "pointer_stick", "torch", "money_bag", "book", "flag", "box")
VISEMES: tuple[str, ...] = ("A", "E", "O", "M")
_LONG_OUTFITS = ("dress", "robe", "lab_coat")  # these cover the legs: both legs are drawn behind them
_SLEEVE: dict[str, tuple[float, float, float]] = {  # outfit -> (length along upper arm, width at root, width at end) in w
    "tunic": (0.32, 3.0, 2.8), "tshirt": (0.42, 3.2, 3.0), "suit": (0.62, 3.0, 2.6), "dress": (0.26, 3.4, 3.4),
    "lab_coat": (0.66, 3.2, 3.0), "hoodie": (0.66, 3.4, 3.0), "vest_hivis": (0.42, 3.2, 3.0),
    "uniform": (0.5, 3.1, 2.8), "robe": (0.75, 3.2, 5.2), "overalls": (0.42, 3.2, 3.0),
}


@dataclass
class Look:
    """Visual identity of one character (stable across the film)."""

    color: Color = INK
    thickness: float = 0.03          # stroke width as fraction of height
    head: str = "outline"            # outline | solid
    head_fill: Color = WHITE
    shirt: Color | None = None       # torso garment colour
    pants: Color | None = None       # leg colour override
    accent: Color = (230, 57, 70)    # accessory colour
    rim: Color | None = None         # rim-light colour (cinematic dark sets)
    hands: bool = True
    feet: bool = True
    accessories: tuple[str, ...] = ()
    proportions: str = "classic"
    label: str | None = None         # name tag under the figure
    style: str = "stick"             # stick | cartoon (bean head + outfit, plum ink, dot hands, no feet)
    seed: int = 0                    # per-character wobble of the hand-drawn head outline
    outfit: str | None = None        # OUTFITS key; None = plain bean body (cartoon) / stick torso
    palette: tuple[Color, ...] = ()  # outfit colour overrides: main, second, third
    hair: str | None = None          # HAIRS key
    hair_color: Color = (74, 48, 36)
    headwear: str | None = None      # HEADWEAR key
    headwear_color: Color | None = None
    prop: str | None = None          # PROPS key held by default (FigureState.prop overrides per frame)
    prop_hand: str = "f"             # f = near hand, b = far hand
    prop_text: str = ""              # text on a sign prop
    prop_color: Color | None = None  # main prop colour override

    @staticmethod
    def from_spec(d: dict[str, object]) -> "Look":
        def col(key: str, default: Color | None) -> Color | None:
            v = d.get(key)
            return hex_color(str(v)) if v is not None else default

        acc = tuple(str(a) for a in d.get("accessories", ()) or ())  # type: ignore[union-attr]
        bad = [a for a in acc if a not in ACCESSORIES]
        if bad:
            raise ValueError(f"unknown accessories {bad}; known: {', '.join(ACCESSORIES)}")
        head = str(d.get("head", "outline"))
        if head not in ("outline", "solid"):
            raise ValueError(f"head must be outline|solid, got {head!r}")
        style = str(d.get("style", "stick"))
        if style not in STYLES:
            raise ValueError(f"style must be one of {STYLES}, got {style!r}")
        cartoon = style == "cartoon"
        props = str(d.get("proportions", "cartoon" if cartoon else "classic"))
        Proportions.preset(props)

        def choice(key: str, known: Sequence[str]) -> str | None:
            v = d.get(key)
            if v is None or v == "":
                return None
            if str(v) not in known:
                raise ValueError(f"unknown {key} {v!r}; known: {', '.join(known)}")
            return str(v)

        hand = str(d.get("prop_hand", "f"))
        if hand not in ("f", "b"):
            raise ValueError(f"prop_hand must be f|b, got {hand!r}")
        pal = d.get("palette", ()) or ()
        if not isinstance(pal, (list, tuple)):
            raise ValueError(f"palette must be a list of colours, got {pal!r}")
        return Look(
            color=col("color", PLUM if cartoon else INK) or INK,
            thickness=float(d.get("thickness", 0.0157 if cartoon else 0.03)),  # type: ignore[arg-type]
            head=head,
            head_fill=col("head_fill", WHITE) or WHITE,
            shirt=col("shirt", None),
            pants=col("pants", None),
            accent=col("accent", (230, 57, 70)) or (230, 57, 70),
            rim=col("rim", None),
            hands=bool(d.get("hands", True)),
            feet=bool(d.get("feet", not cartoon)),
            accessories=acc,
            proportions=props,
            label=str(d["label"]) if d.get("label") else None,
            style=style,
            seed=int(d.get("seed", 0)),  # type: ignore[arg-type]
            outfit=choice("outfit", tuple(OUTFITS)),
            palette=tuple(hex_color(str(c)) for c in pal),
            hair=choice("hair", HAIRS),
            hair_color=col("hair_color", (74, 48, 36)) or (74, 48, 36),
            headwear=choice("headwear", tuple(HEADWEAR)),
            headwear_color=col("headwear_color", None),
            prop=choice("prop", PROPS),
            prop_hand=hand,
            prop_text=str(d.get("prop_text", "")),
            prop_color=col("prop_color", None),
        )


@dataclass
class FaceState:
    expr: str = "neutral"
    look_x: float = 0.0   # -1..1 gaze (eye darts)
    look_y: float = 0.0
    blink: float = 0.0    # 0 open .. 1 closed
    mouth: float = 0.0    # 0 closed .. 1 wide open (lip-sync)
    mix: Sequence[tuple[str, float]] | None = None  # blended expressions [(expr, weight)]; overrides expr
    brow: float = 0.0     # 0..1 emphasis brow raise
    viseme: str | None = None  # A | E | O | M lip-sync mouth shape (overrides `mouth`)
    extras_in: float = 1.0     # 0..1 scale-in progress of sweat/tears/anger marks (out_back pop)


@dataclass
class FigureState:
    x: float
    ground: float
    height: float
    pose: Pose
    facing: int = 1
    face: FaceState = field(default_factory=FaceState)
    ik: dict[str, Vec] | None = None
    alpha: float = 1.0
    light: Vec | None = None   # screen-space unit vector toward the key light; shades head/outfit (cartoon style)
    shade: float = 0.3         # 0 flat .. 1 strong form shadow
    sway: float = 0.0          # secondary motion -1..1: + swings hair/tie/hat/flag toward screen +x
    prop: str | None = None    # per-frame held prop ("none" = empty hands); None = look.prop
    prop_hand: str | None = None
    prop_text: str | None = None
    thumb: str | None = None   # "f" | "b": that dot hand shows a raised thumb
    smear_from: Pose | None = None  # previous-frame pose; with smear > 0 draws stretched limbs + streaks
    smear: float = 0.0
    t: float = 0.0             # seconds, drives cyclic details (flame flicker, flag wave, steam)


def _w(pt: Vec, st: FigureState) -> Vec:
    return (st.x + pt[0] * st.height, st.ground + pt[1] * st.height)


def draw_figure(cv: Canvas, look: Look, st: FigureState) -> Solved:
    prop = Proportions.preset(look.proportions)
    sol = solve(st.pose, st.facing, prop, ik=st.ik)
    if look.rim is not None:
        off = st.height * 0.006
        _draw_body(cv, look, st, sol, color_override=look.rim, offset=(off * st.facing, -off))
    _draw_body(cv, look, st, sol)
    if look.label:
        cv.text((st.x, st.ground + st.height * 0.09), look.label, st.height * 0.075, look.color, family="bold")
    return sol


def _alpha(c: Color, a: float) -> Color:
    return (c[0], c[1], c[2], int(255 * a)) if a < 1 else c


def _with_alpha(c: Color, a: float) -> Color:
    return (c[0], c[1], c[2], max(0, min(255, int(255 * a))))


def _screen_points(sol: Solved, st: FigureState, look: Look, offset: Vec, pose: Pose) -> dict[str, Vec]:
    P = {k: (_w(v, st)[0] + offset[0], _w(v, st)[1] + offset[1]) for k, v in sol.pts.items()}
    if look.style == "cartoon":
        # in front view limbs hang from the shoulders/hips of the outfit, not from the spine
        fv = max(0.0, min(1.0, pose.get("front", 0.0)))
        for side, sgn in (("f", 1.0), ("b", -1.0)):
            for joints, half in (((f"elbow_{side}", f"hand_{side}"), sol.head_r * st.height * 0.62),
                                 ((f"knee_{side}", f"foot_{side}"), sol.head_r * st.height * 0.3)):
                dx = sgn * st.facing * fv * half
                for j in joints:
                    P[j] = (P[j][0] + dx, P[j][1])
            P[f"shoulder_{side}"] = (P["chest"][0] + sgn * st.facing * fv * sol.head_r * st.height * 0.62, P["chest"][1])
            P[f"hipj_{side}"] = (P["hip"][0] + sgn * st.facing * fv * sol.head_r * st.height * 0.3, P["hip"][1])
    return P


def _draw_body(cv: Canvas, look: Look, st: FigureState, sol: Solved,
               color_override: Color | None = None, offset: Vec = (0.0, 0.0)) -> None:
    P = _screen_points(sol, st, look, offset, st.pose)
    if look.style == "cartoon":
        _draw_cartoon(cv, look, st, sol, P, color_override)
        return
    ink = _alpha(color_override or look.color, st.alpha)
    w = look.thickness * st.height
    legc = _alpha(color_override or look.pants or look.color, st.alpha)
    hr = sol.head_r * st.height
    front = st.pose.get("front", 0.0)
    sil = color_override is not None
    prop_name, prop_hand, prop_text = _held(look, st)

    def limb(a: str, b: str, c: str, col: Color) -> None:
        cv.line([P[a], P[b], P[c]], col, w)

    # back limbs slightly darker when there is no shirt colour, for depth in side view
    back = mix(ink, (90, 90, 100), 0.18 * (1 - front)) if color_override is None else ink
    if "cape" in look.accessories and not sil:
        _cape(cv, look, st, P, w)
    if "backpack" in look.accessories and not sil:
        _backpack(cv, look, st, P, w)
    hc = P["head"]
    _hair(cv, look, st, hc, hr, hr, w, ink, "back", sil)
    limb("chest", "elbow_b", "hand_b", back)
    if prop_name and prop_hand == "b":
        _prop(cv, look, st, P, "b", prop_name, prop_text, hr, w, ink, sil)
    limb("hip", "knee_b", "foot_b", back if look.pants is None else legc)
    if look.feet:
        _foot(cv, P["knee_b"], P["foot_b"], st, w, back if look.pants is None else legc)
    cv.line([P["hip"], P["chest"], P["neck"]], ink, w)
    if look.shirt is not None and not sil:
        _shirt(cv, look, st, P, w)
    if "skirt" in look.accessories and not sil:
        _skirt(cv, look, st, P, w)
    limb("hip", "knee_f", "foot_f", legc)
    if look.feet:
        _foot(cv, P["knee_f"], P["foot_f"], st, w, legc)
    if "tie" in look.accessories and not sil:
        _tie(cv, look, st, P, w)
    if "scarf" in look.accessories and not sil:
        _scarf(cv, look, st, P, w)
    if look.head == "solid" or sil:
        cv.circle(hc, hr + w * 0.5, fill=ink)
    else:
        cv.circle(hc, hr, fill=_alpha(look.head_fill, st.alpha), outline=ink, width=w)
    _hair(cv, look, st, hc, hr, hr, w, ink, "front", sil)
    if not sil:
        _face(cv, look, st, hc, hr, front, w)
        for acc in look.accessories:
            fn = _HEAD_ACC.get(acc)
            if fn is not None:
                fn(cv, look, st, hc, hr, w, front)
    _headwear(cv, look, st, P, hc, hr, hr, w, ink, sil)
    if prop_name == "box":
        _prop(cv, look, st, P, "f", "box", prop_text, hr, w, ink, sil)
    limb("chest", "elbow_f", "hand_f", ink)
    if prop_name and prop_name != "box" and prop_hand == "f":
        _prop(cv, look, st, P, "f", prop_name, prop_text, hr, w, ink, sil)
    if look.hands:
        hand_r = w * 0.85
        cv.circle(P["hand_f"], hand_r, fill=ink)
        cv.circle(P["hand_b"], hand_r, fill=back)


# ---------------------------------------------------------------- cartoon body
def _draw_cartoon(cv: Canvas, look: Look, st: FigureState, sol: Solved, P: dict[str, Vec],
                  color_override: Color | None) -> None:
    sil = color_override is not None
    ink = _alpha(color_override or look.color, st.alpha)
    w = look.thickness * st.height
    hr = sol.head_r * st.height
    fv = max(0.0, min(1.0, st.pose.get("front", 0.0)))
    back = ink if sil else _alpha(mix(look.color, (90, 90, 100), 0.18 * (1 - fv)), st.alpha)
    legc = _alpha(color_override or look.pants or look.color, st.alpha)
    back_leg = back if look.pants is None or sil else legc
    outfit = look.outfit
    if outfit is not None and outfit not in OUTFITS:
        raise ValueError(f"unknown outfit {outfit!r}; known: {', '.join(OUTFITS)}")
    pal = _palette(look)
    prop_name, prop_hand, prop_text = _held(look, st)
    covers = outfit in _LONG_OUTFITS
    arms_after = fv > 0.5  # front view: both arms read on top of the outfit, symmetric
    hc = P["head"]
    rx, ry = hr, hr * 0.94

    if "cape" in look.accessories and not sil:
        _cape(cv, look, st, P, w)
    if "backpack" in look.accessories and not sil:
        _backpack(cv, look, st, P, w)
    _hair(cv, look, st, hc, rx, ry, w, ink, "back", sil)
    if outfit == "hoodie":
        _hood_back(cv, look, st, P, hc, hr, ink, pal, sil, color_override)
    if not arms_after:
        _arm(cv, look, st, P, "b", back, pal, prop_name, prop_hand, prop_text, hr, w, ink, sil)
    _leg(cv, look, st, P, "b", back_leg, pal, w, hr, ink, sil)
    if covers:
        _leg(cv, look, st, P, "f", legc, pal, w, hr, ink, sil)
    if outfit is None:
        _outfit_blob(cv, look, st, P, hr, color_override)
    else:
        _outfit(cv, look, st, P, outfit, pal, hr, w, ink, sil)
    if not covers:
        _leg(cv, look, st, P, "f", legc, pal, w, hr, ink, sil)
    if not sil:
        if "skirt" in look.accessories:
            _skirt(cv, look, st, P, w)
        if "tie" in look.accessories:
            _tie(cv, look, st, P, w)
        if "scarf" in look.accessories:
            _scarf(cv, look, st, P, w)
    if arms_after:
        _arm(cv, look, st, P, "b", back, pal, prop_name, prop_hand, prop_text, hr, w, ink, sil)
    _bean_head(cv, look, st, hc, hr, ink, sil)
    _hair(cv, look, st, hc, rx, ry, w, ink, "front", sil)
    if not sil:
        _face(cv, look, st, hc, hr, fv, w)
    _headwear(cv, look, st, P, hc, rx, ry, w, ink, sil)
    if not sil:
        for acc in look.accessories:
            fn = _HEAD_ACC.get(acc)
            if fn is not None:
                fn(cv, look, st, hc, hr, w, fv)
    if prop_name == "box":
        _prop(cv, look, st, P, "f", "box", prop_text, hr, w, ink, sil)
    _arm(cv, look, st, P, "f", ink, pal, prop_name, prop_hand, prop_text, hr, w, ink, sil)
    if st.smear > 0 and st.smear_from is not None and not sil:
        _smear(cv, look, st, P, sol, hr, w, ink)


def _palette(look: Look) -> tuple[Color, Color, Color]:
    base = OUTFITS.get(look.outfit or "tunic", OUTFITS["tunic"])
    main = look.shirt or base[0]
    cols = [main, base[1], base[2]]
    for i, c in enumerate(look.palette[:3]):
        cols[i] = c
    return cols[0], cols[1], cols[2]


def _held(look: Look, st: FigureState) -> tuple[str | None, str, str]:
    name = st.prop if st.prop is not None else look.prop
    if name in (None, "", "none"):
        return None, "f", ""
    if name not in PROPS:
        raise ValueError(f"unknown prop {name!r}; known: {', '.join(PROPS)}")
    hand = st.prop_hand or look.prop_hand
    if hand not in ("f", "b"):
        raise ValueError(f"prop_hand must be f|b, got {hand!r}")
    text = st.prop_text if st.prop_text is not None else look.prop_text
    return name, hand, text


def _arm(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], side: str, col: Color,
         pal: tuple[Color, Color, Color], prop_name: str | None, prop_hand: str, prop_text: str,
         hr: float, w: float, ink: Color, sil: bool) -> None:
    sh, el, ha = P[f"shoulder_{side}"], P[f"elbow_{side}"], P[f"hand_{side}"]
    cv.line([sh, el, ha], col, w)
    outfit = look.outfit
    if outfit == "armor":
        _pauldron(cv, look, st, sh, el, hr, w, ink, pal, sil)
    elif outfit in _SLEEVE:
        length, w0, w1 = _SLEEVE[outfit]
        sleeve_col = pal[0]
        end = (sh[0] + (el[0] - sh[0]) * length, sh[1] + (el[1] - sh[1]) * length)
        pts = _strip([sh, end], [w0 * w * 0.5, w1 * w * 0.5])
        if side == "b" and not sil:
            sleeve_col = mix(sleeve_col, SHADOW, 0.18)
        _paint(cv, pts, sleeve_col, st, look, hr, ink, sil, shade=False)
    if prop_name and prop_name != "box" and prop_hand == side:
        _prop(cv, look, st, P, side, prop_name, prop_text, hr, w, ink, sil)
    if look.hands:
        r = w * 1.7
        cv.circle(ha, r, fill=col)
        if st.thumb == side:
            tip = (ha[0] + st.facing * hr * 0.1, ha[1] - hr * 0.36)
            cv.line([ha, tip], col, w * 1.25)


def _leg(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], side: str, col: Color,
         pal: tuple[Color, Color, Color], w: float, hr: float, ink: Color, sil: bool) -> None:
    root = P[f"hipj_{side}"] if f"hipj_{side}" in P else P["hip"]
    knee, foot = P[f"knee_{side}"], P[f"foot_{side}"]
    cv.line([root, knee, foot], col, w)
    if look.feet:
        _foot(cv, knee, foot, st, w, col)
    if look.outfit == "overalls":
        end = (root[0] + (knee[0] - root[0]) * 0.62, root[1] + (knee[1] - root[1]) * 0.62)
        c = pal[1] if side == "f" or sil else mix(pal[1], SHADOW, 0.18)
        _paint(cv, _strip([root, end], [w * 1.9, w * 1.7]), c, st, look, hr, ink, sil, shade=False)


def _strip(pts: Sequence[Vec], half_widths: Sequence[float]) -> list[Vec]:
    """Polygon around a 2-point centreline with per-end half widths (tapered segment)."""
    (ax, ay), (bx, by) = pts[0], pts[1]
    dx, dy = bx - ax, by - ay
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    h0, h1 = half_widths[0], half_widths[1]
    return [(ax + nx * h0, ay + ny * h0), (bx + nx * h1, by + ny * h1),
            (bx - nx * h1, by - ny * h1), (ax - nx * h0, ay - ny * h0)]


def _shift(pts: Sequence[Vec], dx: float, dy: float) -> list[Vec]:
    return [(x + dx, y + dy) for x, y in pts]


def _rot_pts(pts: Sequence[Vec], pivot: Vec, deg: float) -> list[Vec]:
    if not deg:
        return list(pts)
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [(pivot[0] + (x - pivot[0]) * c - (y - pivot[1]) * s, pivot[1] + (x - pivot[0]) * s + (y - pivot[1]) * c)
            for x, y in pts]


def _morph(a: Sequence[Vec], b: Sequence[Vec], t: float) -> list[Vec]:
    return [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]


def _paint(cv: Canvas, pts: list[Vec], base: Color, st: FigureState, look: Look, hr: float, ink: Color,
           sil: bool, shade: bool = True, ink_k: float = 1.0) -> None:
    """Flat colour + light-following form shadow, plum ink that is thicker on the bottom side."""
    w = look.thickness * st.height * ink_k
    if sil:
        cv.poly(pts, fill=ink, outline=ink, width=w)
        return
    cv.poly(_shift(pts, 0, w * 0.45), fill=ink, outline=ink, width=w)
    if shade and st.light is not None and st.shade > 0:
        cv.poly(pts, fill=_alpha(mix(base, SHADOW, 0.38 * st.shade), st.alpha))
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        d = 0.18 * min(1.0, st.shade * 2)
        lx, ly = st.light
        lit = [(cx + (x - cx) * (1 - d) + lx * hr * 1.1 * d, cy + (y - cy) * (1 - d) + ly * hr * 1.1 * d)
               for x, y in pts]
        cv.poly(lit, fill=_alpha(base, st.alpha))
    else:
        cv.poly(pts, fill=_alpha(base, st.alpha))


def _bean_point(c: Vec, rx: float, ry: float, a: float, seed: int, wobble: float = 0.015) -> Vec:
    sa, ca = math.sin(a), math.cos(a)
    r = 1 + wobble * math.sin(5 * a + seed * 1.7) + wobble * 0.6 * math.sin(3 * a + seed)
    x = ca * rx * r * (1 - 0.09 * max(0.0, sa))
    y = sa * ry * r * (1.05 if sa < 0 else 0.97)
    return (c[0] + x, c[1] + y)


def _bean(c: Vec, rx: float, ry: float, seed: int, wobble: float = 0.015) -> list[Vec]:
    """Hand-drawn bean: pointier crown, narrower chin, slight deterministic wobble."""
    return [_bean_point(c, rx, ry, 2 * math.pi * i / 48, seed, wobble) for i in range(48)]


def _bean_head(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, ink: Color, silhouette: bool) -> None:
    w = look.thickness * st.height
    rx, ry = hr, hr * 0.94
    # ink ring thicker on the bottom/shadow side: dark bean shifted down, white bean on top
    cv.poly(_bean((hc[0], hc[1] + w * 0.55), rx + w * 1.05, ry + w * 1.25, look.seed), fill=ink)
    if silhouette:
        return
    fill = _alpha(look.head_fill, st.alpha)
    if st.light is None or st.shade <= 0:
        cv.poly(_bean(hc, rx, ry, look.seed), fill=fill)
        return
    # form shadow: shaded bean, then lit beans shrunk toward the light (they stay inside -> crescent)
    shade_c = mix(look.head_fill, (128, 124, 170), 0.42 * st.shade)
    cv.poly(_bean(hc, rx, ry, look.seed), fill=_alpha(shade_c, st.alpha))
    lx, ly = st.light
    for d, k in ((0.2, 0.5), (0.24, 1.0)):
        dd = d * min(1.0, st.shade * 2)
        c2 = (hc[0] + lx * rx * dd, hc[1] + ly * ry * dd)
        cv.poly(_bean(c2, rx * (1 - dd), ry * (1 - dd), look.seed), fill=_alpha(mix(shade_c, look.head_fill, k), st.alpha))


def _outfit_blob(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], hr: float,
                 color_override: Color | None) -> None:
    """Outfit IS the body: a bean from hips to shoulders with plum ink."""
    c, h = P["chest"], P["hip"]
    w = look.thickness * st.height
    dx, dy = c[0] - h[0], c[1] - h[1]
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    front = st.pose.get("front", 0.0)
    half = hr * (0.55 + 0.2 * front)
    top_ext, bot_ext = hr * 0.18, hr * 0.12
    pts: list[Vec] = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        t = 0.5 + 0.5 * math.sin(a)          # 0 at shoulders .. 1 at hem
        along = -top_ext + (ln + top_ext + bot_ext) * t
        width = half * (0.86 + 0.24 * t) * math.cos(a)  # widens toward the hem like a tunic
        bx = c[0] - ux * along + nx * width
        by = c[1] - uy * along + ny * width
        pts.append((bx, by))
    base = look.shirt or (79, 127, 191)
    if color_override is not None:
        cv.poly(pts, fill=color_override)
        return
    if st.light is not None and st.shade > 0:
        cv.poly(pts, fill=_alpha(mix(base, (40, 36, 80), 0.38 * st.shade), st.alpha))
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        d = 0.2 * min(1.0, st.shade * 2)
        lx, ly = st.light
        lit = [(cx + (x - cx) * (1 - d) + lx * hr * 1.2 * d, cy + (y - cy) * (1 - d) + ly * hr * 1.2 * d)
               for x, y in pts]
        cv.poly(lit, fill=_alpha(base, st.alpha))
        cv.poly(pts, outline=_alpha(look.color, st.alpha), width=w * 1.1)
    else:
        cv.poly(pts, fill=_alpha(base, st.alpha), outline=_alpha(look.color, st.alpha), width=w * 1.1)


# ---------------------------------------------------------------- outfits
@dataclass(frozen=True)
class _Torso:
    """Torso frame: s = distance down from the chest, l = lateral (+ = facing side), both in head radii."""

    c: Vec
    u: Vec  # hip -> chest unit vector
    n: Vec  # lateral unit vector (+x when upright)
    L: float  # chest -> hip length in head radii
    hr: float
    fv: float
    facing: int
    room: float = 99.0  # head radii between the hip and the ground along the torso axis (caps long hems)

    def at(self, s: float, l: float) -> Vec:
        lx = l * self.facing
        return (self.c[0] - self.u[0] * s * self.hr + self.n[0] * lx * self.hr,
                self.c[1] - self.u[1] * s * self.hr + self.n[1] * lx * self.hr)

    @property
    def k(self) -> float:  # half-width scale: side .55, front .75 head radii
        return 0.55 + 0.2 * self.fv

    @property
    def dc(self) -> float:  # lateral centre of front details (zip, buttons, tie): moves to the chest front in profile
        return (1 - self.fv) * self.k * 0.6

    @property
    def sp(self) -> float:  # lateral spread of front details (foreshortened in profile)
        return self.fv + (1 - self.fv) * 0.4


def _torso(P: dict[str, Vec], hr: float, fv: float, facing: int, ground: float | None = None) -> _Torso:
    c, h = P["chest"], P["hip"]
    dx, dy = c[0] - h[0], c[1] - h[1]
    ln = math.hypot(dx, dy) or 1.0
    u = (dx / ln, dy / ln)
    room = 99.0
    if ground is not None and -u[1] > 0.3:
        room = max(0.0, (ground - h[1]) / (-u[1] * hr))
    return _Torso(c, u, (-u[1], u[0]), ln / hr, hr, fv, facing, room)


SideFn = Callable[[float], float]


def _garment(T: _Torso, rows: Sequence[tuple[float, float]], hem: float = 0.1,
             lo: SideFn | None = None, hi: SideFn | None = None, cap: float = 0.2) -> list[Vec]:
    """Garment outline from (s, half-width) rows, with rounded shoulders above the first row.

    lo/hi clamp the lateral extent per s (open coats, vest panels)."""
    def clampl(s: float, l: float) -> float:
        a = lo(s) if lo else -1e9
        b = hi(s) if hi else 1e9
        return max(a, min(b, l))

    s0, hw0 = rows[0]
    prof: list[tuple[float, float]] = []
    for i in range(7):
        ph = math.radians(85 - i * 85 / 6)
        prof.append((s0 - cap * math.sin(ph), hw0 * math.cos(ph)))
    prof += list(rows[1:])
    right = [T.at(s, clampl(s, hw)) for s, hw in prof]
    left = [T.at(s, clampl(s, -hw)) for s, hw in prof]
    s_end, hw_end = prof[-1]
    bottom = []
    for j in range(1, 8):
        q = 1 - 2 * j / 8
        l = hw_end * q
        bottom.append(T.at(s_end + hem * (1 - q * q), clampl(s_end, l)))
    return right + bottom + left[::-1]


def _hw_at(rows: Sequence[tuple[float, float]], s: float) -> float:
    if s <= rows[0][0]:
        return rows[0][1]
    for (s0, a), (s1, b) in zip(rows, rows[1:]):
        if s <= s1:
            return a + (b - a) * (s - s0) / ((s1 - s0) or 1)
    return rows[-1][1]


def _band(T: _Torso, rows: Sequence[tuple[float, float]], s0: float, s1: float,
          lo: SideFn | None = None, hi: SideFn | None = None) -> list[Vec]:
    """Band across the garment between s0..s1 (belts, stripes, hem bands)."""
    pts: list[Vec] = []
    for s in (s0, s1):
        hw = _hw_at(rows, s) * 1.005
        a, b = -hw, hw
        if lo:
            a = max(a, lo(s))
        if hi:
            b = min(b, hi(s))
        pts.append(T.at(s, a))
        pts.append(T.at(s, b))
    return [pts[0], pts[1], pts[3], pts[2]]


def _outfit(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], outfit: str,
            pal: tuple[Color, Color, Color], hr: float, w: float, ink: Color, sil: bool) -> None:
    fv = max(0.0, min(1.0, st.pose.get("front", 0.0)))
    T = _torso(P, hr, fv, st.facing, st.ground)
    k, L, dc, sp = T.k, T.L, T.dc, T.sp

    def hem_len(nominal: float) -> float:  # long hems stop above the ground (sitting, kneeling)
        return max(0.15, min(nominal, T.room - 0.2))
    main, second, third = pal
    line_c = _alpha(mix(main, look.color, 0.55), st.alpha)

    def paint(pts: list[Vec], col: Color, shade: bool = True, ink_k: float = 1.0) -> None:
        _paint(cv, pts, col, st, look, hr, ink, sil, shade=shade, ink_k=ink_k)

    def flat(pts: list[Vec], col: Color) -> None:
        if not sil:
            cv.poly(pts, fill=_alpha(col, st.alpha))

    def stroke(pts: list[Vec], col: Color, width: float) -> None:
        if not sil:
            cv.line(pts, _alpha(col, st.alpha), width)

    def dot(s: float, l: float, r: float, col: Color) -> None:
        if not sil:
            cv.circle(T.at(s, l), r * hr, fill=_alpha(col, st.alpha))

    if outfit == "tunic":
        rows = [(0.0, k), (L * 0.5, k * 1.05), (L + 0.12, k * 1.16)]
        paint(_garment(T, rows, 0.14), main)
        flat(_band(T, rows, L * 0.72, L * 0.86), second)
        stroke([T.at(-0.16, dc - 0.22 * sp), T.at(0.18, dc), T.at(-0.16, dc + 0.22 * sp)], line_c, w * 0.7)
    elif outfit == "tshirt":
        rows = [(0.0, k * 1.02), (L + 0.08, k * 1.0)]
        paint(_garment(T, rows, 0.06), main)
        stroke([T.at(-0.17, dc - 0.3 * sp), T.at(-0.02, dc), T.at(-0.17, dc + 0.3 * sp)], second, w * 0.9)
        stroke([T.at(L - 0.06, -k * 0.95), T.at(L - 0.06, k * 0.95)], line_c, w * 0.45)
    elif outfit == "suit":
        rows = [(0.0, k * 1.06), (L * 0.55, k * 0.98), (L + 0.25, k * 1.02)]
        paint(_garment(T, rows, 0.08), main)
        v_bot = L * 0.58
        flat([T.at(-0.16, dc - 0.3 * sp), T.at(-0.16, dc + 0.3 * sp), T.at(v_bot, dc)], second)
        tip_l = dc + st.sway * 0.25
        tie = [T.at(-0.08, dc - 0.07 * sp - 0.02), T.at(-0.08, dc + 0.07 * sp + 0.02), T.at(0.08, dc + 0.05),
               T.at(L * 0.72, tip_l + 0.1), T.at(L * 0.8, tip_l), T.at(L * 0.72, tip_l - 0.1), T.at(0.08, dc - 0.05)]
        paint(tie, third, shade=False, ink_k=0.5)
        lapel = _alpha(mix(main, look.color, 0.3), st.alpha)
        for sg in (-1, 1):
            pts = [T.at(-0.16, dc + sg * 0.3 * sp), T.at(v_bot, dc), T.at(0.28, dc + sg * 0.55 * sp)]
            if not sil:
                cv.poly(pts, fill=lapel)
                cv.line(pts + [pts[0]], _alpha(look.color, st.alpha), w * 0.5)
        for s in (L * 0.68, L * 0.88):
            dot(s, dc + 0.06 * sp, 0.06, mix(main, look.color, 0.6))
    elif outfit == "dress":
        sw = L * 0.6
        skirt = hem_len(sw + 1.35 - L) + L - sw
        rows = [(0.0, k * 0.95), (L * 0.5, k * 0.8), (sw, k * 0.85), (sw + skirt * 0.45, k * (0.85 + 0.45 * min(1.0, skirt / 1.35))),
                (sw + skirt, k * (0.85 + 1.05 * min(1.0, skirt / 1.35)))]
        paint(_garment(T, rows, 0.16), main)
        flat(_band(T, rows, L * 0.48, L * 0.62), second)
        stroke([T.at(-0.15, dc - 0.34 * sp), T.at(0.05, dc), T.at(-0.15, dc + 0.34 * sp)], line_c, w * 0.6)
        hem_s = sw + skirt - 0.07
        hw = _hw_at(rows, hem_s)
        stroke([T.at(hem_s + 0.06 * math.sin(i * 1.6) ** 2, -hw + 2 * hw * i / 10) for i in range(11)], third, w * 0.8)
    elif outfit == "lab_coat":
        shirt_rows = [(0.0, k * 1.0), (L, k * 1.0)]
        paint(_garment(T, shirt_rows, 0.02), second)
        stroke([T.at(-0.05, dc - 0.05 * sp), T.at(L * 0.55, dc - 0.02 * sp)], third, w * 1.4)  # tie stripe
        rows = [(0.0, k * 1.08), (L * 0.5, k * 1.08), (L + hem_len(1.15), k * 1.32)]
        gap = 0.06 + 0.1 * fv

        def open_w(s: float) -> float:
            return gap + max(0.0, L * 0.48 - s) * 0.42 * sp

        def hi_l(s: float) -> float:
            return dc - open_w(s)

        def lo_r(s: float) -> float:
            return dc + open_w(s)
        paint(_garment(T, rows, 0.06, hi=hi_l), main)
        paint(_garment(T, rows, 0.06, lo=lo_r), main)
        # breast pocket with a pen on the far panel
        px = dc + 0.36 * sp
        pk = [T.at(L * 0.28, px - 0.14 * sp), T.at(L * 0.28, px + 0.14 * sp), T.at(L * 0.45, px + 0.14 * sp),
              T.at(L * 0.45, px - 0.14 * sp)]
        stroke(pk + [pk[0]], line_c, w * 0.45)
        stroke([T.at(L * 0.2, px - 0.05 * sp), T.at(L * 0.34, px - 0.05 * sp)], third, w * 0.8)
    elif outfit == "hoodie":
        rows = [(0.0, k * 1.1), (L * 0.5, k * 1.12), (L + 0.16, k * 1.04)]
        paint(_garment(T, rows, 0.05), main)
        flat(_band(T, rows, L + 0.0, L + 0.17), second)
        pocket = [T.at(L * 0.55, dc - 0.38 * sp), T.at(L * 0.55, dc + 0.38 * sp), T.at(L * 0.97, dc + 0.5 * sp),
                  T.at(L * 0.97, dc - 0.5 * sp)]
        flat(pocket, mix(main, second, 0.55))
        stroke(pocket + [pocket[0]], line_c, w * 0.5)
        for sg in (-1, 1):
            x = dc + sg * 0.14 * sp
            stroke([T.at(-0.02, x), T.at(0.5 + 0.04 * sg * st.sway, x + st.sway * 0.08)], third, w * 0.55)
        stroke([T.at(-0.02, dc), T.at(L * 0.52, dc)], line_c, w * 0.45)
    elif outfit == "vest_hivis":
        rows = [(0.0, k * 1.02), (L + 0.08, k * 1.0)]
        paint(_garment(T, rows, 0.05), main)
        vrows = [(0.02, k * 1.06), (L + 0.1, k * 1.06)]

        def open_v(s: float) -> float:
            return 0.06 * sp + max(0.0, L * 0.42 - s) * 0.4 * sp

        def v_hi(s: float) -> float:
            return dc - open_v(s)

        def v_lo(s: float) -> float:
            return dc + open_v(s)
        for lo, hi in ((None, v_hi), (v_lo, None)):
            paint(_garment(T, vrows, 0.04, lo=lo, hi=hi, cap=0.12), second, ink_k=0.8)
            for s0 in (L * 0.48, L * 0.76):
                flat(_band(T, vrows, s0, s0 + 0.16, lo=lo, hi=hi), third)
                flat(_band(T, vrows, s0 + 0.06, s0 + 0.1, lo=lo, hi=hi), (255, 255, 255))
    elif outfit == "uniform":
        rows = [(0.0, k * 1.04), (L * 0.5, k * 0.98), (L + 0.12, k * 1.0)]
        paint(_garment(T, rows, 0.05), main)
        collar = _alpha(mix(main, look.color, 0.35), st.alpha)
        for sg in (-1, 1):
            pts = [T.at(-0.16, dc + sg * 0.05 * sp), T.at(-0.16, dc + sg * 0.32 * sp), T.at(0.12, dc + sg * 0.1 * sp)]
            if not sil:
                cv.poly(pts, fill=collar)
        for i in range(4):
            dot(0.12 + i * (L - 0.25) / 3.5, dc, 0.05, third)
        flat(_band(T, rows, L - 0.04, L + 0.1), second)
        flat([T.at(L - 0.06, dc - 0.12 * sp), T.at(L - 0.06, dc + 0.12 * sp), T.at(L + 0.12, dc + 0.12 * sp),
              T.at(L + 0.12, dc - 0.12 * sp)], third)
        for sg in (-1, 1):
            px = dc + sg * 0.38 * sp
            pk = [T.at(L * 0.25, px - 0.13 * sp), T.at(L * 0.25, px + 0.13 * sp), T.at(L * 0.42, px + 0.13 * sp),
                  T.at(L * 0.42, px - 0.13 * sp)]
            stroke(pk + [pk[0]], line_c, w * 0.4)
    elif outfit == "robe":
        robe_len = hem_len(1.95)
        rows = [(0.0, k * 1.0), (L * 0.5, k * 1.08), (L + robe_len, k * (1.08 + 0.42 * robe_len / 1.95))]
        paint(_garment(T, rows, 0.1), main)
        hem_s = L + robe_len - 0.15
        flat(_band(T, rows, hem_s, hem_s + 0.15), second)
        stroke([T.at(-0.16, dc - 0.38 * sp), T.at(L * 0.62, dc + 0.3 * sp)], look.color, w * 2.6)
        stroke([T.at(-0.16, dc - 0.38 * sp), T.at(L * 0.62, dc + 0.3 * sp)], second, w * 1.5)
        flat(_band(T, rows, L * 0.58, L * 0.74), third)
        knot = (L * 0.66, dc + 0.3 * sp)
        for dl in (0.0, 0.12):
            stroke([T.at(*knot), T.at(knot[0] + 0.75, knot[1] + dl + st.sway * 0.3)], third, w * 1.3)
    elif outfit == "overalls":
        rows = [(0.0, k * 1.02), (L + 0.05, k * 1.0)]
        paint(_garment(T, rows, 0.03), main)
        lower = [(L * 0.72, k * 1.02), (L + 0.18, k * 1.06)]
        bib_top = L * 0.3
        bib = [T.at(bib_top, dc - 0.4 * sp), T.at(bib_top, dc + 0.4 * sp), T.at(L * 0.8, dc + 0.46 * sp),
               T.at(L * 0.8, dc - 0.46 * sp)]
        paint(_garment(T, lower, 0.08, cap=0.02), second, ink_k=0.8)
        paint(bib, second, shade=False, ink_k=0.8)
        for sg in (-1, 1):
            a = T.at(bib_top + 0.03, dc + sg * 0.32 * sp)
            b = T.at(-0.14, sg * k * 0.62 if fv > 0.5 else dc + sg * 0.3 * sp - 0.2)
            stroke([a, b], look.color, w * 2.1)
            stroke([a, b], second, w * 1.2)
            dot(bib_top + 0.06, dc + sg * 0.3 * sp, 0.06, third)
        pk = [T.at(L * 0.45, dc - 0.18 * sp), T.at(L * 0.45, dc + 0.18 * sp), T.at(L * 0.65, dc + 0.18 * sp),
              T.at(L * 0.65, dc - 0.18 * sp)]
        stroke(pk + [pk[0]], mix(second, look.color, 0.5), w * 0.45)
    elif outfit == "armor":
        rows = [(0.0, k * 1.12), (L * 0.45, k * 1.0), (L + 0.02, k * 1.0)]
        for sg in (-1.0, 1.0):  # tassets (skirt plates) under the belt
            x0, x1 = (0.06, 0.62) if sg > 0 else (-0.62, -0.06)
            tas = [T.at(L, x0 * k), T.at(L, x1 * k), T.at(L + 0.62, x1 * k * 1.15), T.at(L + 0.62, x0 * k * 0.9)]
            paint(tas, main, ink_k=0.8)
        paint(_garment(T, rows, 0.04), main)
        for s in (L * 0.58, L * 0.74):
            hw = _hw_at(rows, s)
            stroke([T.at(s, -hw * 0.98), T.at(s + 0.05, 0.0 + dc * 0.3), T.at(s, hw * 0.98)], line_c, w * 0.5)
        stroke([T.at(-0.1, dc), T.at(L * 0.5, dc)], mix(main, (255, 255, 255), 0.6), w * 0.8)
        flat(_band(T, rows, L - 0.08, L + 0.06), second)
        flat([T.at(L - 0.1, dc - 0.1 * sp), T.at(L - 0.1, dc + 0.1 * sp), T.at(L + 0.08, dc + 0.1 * sp),
              T.at(L + 0.08, dc - 0.1 * sp)], third)
        stroke([T.at(-0.14, dc - 0.34 * sp), T.at(0.0, dc), T.at(-0.14, dc + 0.34 * sp)], third, w * 0.9)


def _pauldron(cv: Canvas, look: Look, st: FigureState, sh: Vec, el: Vec, hr: float, w: float, ink: Color,
              pal: tuple[Color, Color, Color], sil: bool) -> None:
    dx, dy = el[0] - sh[0], el[1] - sh[1]
    a = math.atan2(dy, dx)
    pts = []
    for i in range(13):
        ph = math.pi * i / 12 - math.pi / 2
        r = (0.46 * math.cos(ph), 0.36 * math.sin(ph))
        x = sh[0] + (math.cos(a) * (r[0] - 0.05) - math.sin(a) * r[1]) * hr
        y = sh[1] + (math.sin(a) * (r[0] - 0.05) + math.cos(a) * r[1]) * hr
        pts.append((x, y))
    _paint(cv, pts, pal[0], st, look, hr, ink, sil, ink_k=0.8)
    if not sil:
        mid = pts[3:10]
        cv.line(_morph(mid, [sh] * len(mid), 0.25), _alpha(pal[2], st.alpha), w * 0.6)


def _hood_back(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], hc: Vec, hr: float, ink: Color,
               pal: tuple[Color, Color, Color], sil: bool, color_override: Color | None) -> None:
    fv = max(0.0, min(1.0, st.pose.get("front", 0.0)))
    nk = P["neck"]
    side_c = (hc[0] - st.facing * hr * 0.62 + st.sway * hr * 0.1, hc[1] + hr * 0.5)
    front_c = (nk[0], nk[1] - hr * 0.05)
    cx = side_c[0] + (front_c[0] - side_c[0]) * fv
    cy = side_c[1] + (front_c[1] - side_c[1]) * fv
    rx = hr * (0.6 + 0.45 * fv)
    ry = hr * (0.62 - 0.2 * fv)
    pts = [(cx + math.cos(2 * math.pi * i / 28) * rx, cy + math.sin(2 * math.pi * i / 28) * ry) for i in range(28)]
    _paint(cv, pts, mix(pal[0], SHADOW, 0.15), st, look, hr, ink, sil, shade=False)


# ---------------------------------------------------------------- hair
def _hp(hc: Vec, rx: float, ry: float, a_deg: float, k: float, facing: int, seed: int) -> Vec:
    """Point on the bean head outline at facing-normalised angle (0 = forward, -90 = crown), scaled by k."""
    a = a_deg if facing == 1 else 180 - a_deg
    return _bean_point(hc, rx * k, ry * k, math.radians(a), seed, 0.0)


def _hl(hc: Vec, rx: float, ry: float, x: float, y: float, facing: int) -> Vec:
    """Head-local point: x in rx units toward the facing side, y in ry units (down)."""
    return (hc[0] + facing * x * rx, hc[1] + y * ry)


def _arc_pts(hc: Vec, rx: float, ry: float, a0: float, a1: float, k: float, facing: int, seed: int,
             n: int = 14) -> list[Vec]:
    return [_hp(hc, rx, ry, a0 + (a1 - a0) * i / n, k, facing, seed) for i in range(n + 1)]


def _qbez(p0: Vec, p1: Vec, p2: Vec, n: int = 10) -> list[Vec]:
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def _inked(cv: Canvas, pts: list[Vec], fill: Color, ink: Color, ow: float, sil: bool) -> None:
    """Fill with an ink rim on the outside, thicker below."""
    cv.poly(_shift(pts, 0, ow * 0.5), fill=ink, outline=ink, width=ow * 2)
    if not sil:
        cv.poly(pts, fill=fill)


def _hair_cap(hc: Vec, rx: float, ry: float, fv: float, facing: int, seed: int, k: float = 1.07,
              af: tuple[float, float] = (-42, -22), ab: tuple[float, float] = (-186, -158),
              ctrl_side: Vec = (-0.3, -0.58), ctrl_front: Vec = (0.0, -0.62)) -> tuple[list[Vec], list[Vec]]:
    """Hair mass over the crown: (outer arc, inner hairline) blended between profile and front view."""
    a_front = af[0] + (af[1] - af[0]) * fv
    a_back = ab[0] + (ab[1] - ab[0]) * fv
    outer = _arc_pts(hc, rx, ry, a_front, a_back, k, facing, seed, 18)
    cx = ctrl_side[0] + (ctrl_front[0] - ctrl_side[0]) * fv
    cy = ctrl_side[1] + (ctrl_front[1] - ctrl_side[1]) * fv
    inner = _qbez(_hp(hc, rx, ry, a_back, 0.98, facing, seed), _hl(hc, rx, ry, cx, cy, facing),
                  _hp(hc, rx, ry, a_front, 0.98, facing, seed), 12)
    return outer, inner


def _hair(cv: Canvas, look: Look, st: FigureState, hc: Vec, rx: float, ry: float, w: float, ink: Color,
          layer: str, sil: bool) -> None:
    kind = look.hair
    if kind is None:
        return
    if kind not in HAIRS:
        raise ValueError(f"unknown hair {kind!r}; known: {', '.join(HAIRS)}")
    fv = max(0.0, min(1.0, st.pose.get("front", 0.0)))
    f = st.facing
    col = _alpha(look.hair_color, st.alpha)
    ow = w * 0.55
    seed = look.seed
    if layer == "back":
        if kind == "bob":
            pts = _arc_pts(hc, rx, ry, -25 + 50 * fv, -205, 1.12, f, seed, 22)
            pts += [_hl(hc, rx, ry, -1.05 - 0.05 * fv, 0.6, f), _hl(hc, rx, ry, -0.2 + 1.3 * fv, 0.6, f)]
            _inked(cv, _shift(pts, 0, ry * 0.06), col, ink, ow, sil)
        elif kind == "ponytail":
            root = _hp(hc, rx, ry, -150 + 50 * fv, 1.0, f, seed)
            sway = st.sway * rx * 0.5
            back_dir = -f * (1 - fv * 0.8)
            tip = (root[0] + back_dir * rx * 0.95 + sway, root[1] + ry * 1.25)
            ctrl = (root[0] + back_dir * rx * 1.05 + sway * 0.4, root[1] + ry * 0.2)
            spine = _qbez(root, ctrl, tip, 10)
            pts_l, pts_r = [], []
            for i, p in enumerate(spine):
                q = spine[min(i + 1, len(spine) - 1)] if i < len(spine) - 1 else p
                pp = spine[max(i - 1, 0)]
                dx, dy = q[0] - pp[0], q[1] - pp[1]
                d = math.hypot(dx, dy) or 1.0
                ww = rx * (0.3 * (1 - i / len(spine)) + 0.06) * (1 + 0.6 * math.sin(math.pi * i / len(spine)))
                pts_l.append((p[0] - dy / d * ww, p[1] + dx / d * ww))
                pts_r.append((p[0] + dy / d * ww, p[1] - dx / d * ww))
            _inked(cv, pts_l + pts_r[::-1], col, ink, ow, sil)
            if not sil:
                cv.circle(root, rx * 0.16, fill=_alpha(look.accent, st.alpha), outline=ink, width=ow)
        return
    # front layer: drawn over the head, under the face
    if kind == "bald":
        if not sil:
            shine = _arc_pts(hc, rx, ry, -150 + 20 * fv, -110 + 20 * fv, 0.8, f, seed, 6)
            cv.line(shine, (255, 255, 255, int(170 * st.alpha)), w * 0.9)
            tuft = _arc_pts(hc, rx, ry, -195, -160, 1.04, f, seed, 6)
            if fv < 0.7:
                tuft += [_hl(hc, rx, ry, -0.72, -0.2, f)]
                _inked(cv, tuft, col, ink, ow * 0.8, sil)
        return
    if kind in ("short", "ponytail"):
        outer, inner = _hair_cap(hc, rx, ry, fv, f, seed)
        _inked(cv, outer + inner, col, ink, ow, sil)
        if not sil:  # fringe strands
            for a in (-60, -80):
                p0 = _hp(hc, rx, ry, a + 10 * fv, 1.0, f, seed)
                cv.line([p0, _hl(hc, rx, ry, 0.15 + 0.2 * (1 - fv) + (a + 70) * 0.01, -0.62, f)], ink, ow * 0.7)
    elif kind == "spiky":
        a0 = -34 + 14 * fv
        a1 = -205 + 45 * fv
        n = 9
        outer: list[Vec] = []
        for i in range(n * 2 + 1):
            a = a0 + (a1 - a0) * i / (n * 2)
            kk = 1.06 if i % 2 == 0 else 1.42 - 0.08 * abs(i - n) / n
            lean = 0 if i % 2 == 0 else -9 * (1 - fv) + st.sway * 6 * f
            outer.append(_hp(hc, rx, ry, a + lean, kk, f, seed))
        _, inner = _hair_cap(hc, rx, ry, fv, f, seed, af=(a0, a0), ab=(a1, a1))
        _inked(cv, outer + inner, col, ink, ow, sil)
    elif kind == "bob":
        outer, inner = _hair_cap(hc, rx, ry, fv, f, seed, k=1.1, af=(-30, -8), ab=(-214, -172),
                                 ctrl_side=(0.0, -0.45), ctrl_front=(0.0, -0.66))
        _inked(cv, outer + inner, col, ink, ow, sil)
        if not sil:
            for x in (-0.25, 0.1, 0.45):
                cv.line([_hl(hc, rx, ry, x * fv + (x + 0.3) * (1 - fv), -0.95, f),
                         _hl(hc, rx, ry, x * fv + (x + 0.35) * (1 - fv), -0.55, f)], ink, ow * 0.6)
    elif kind == "curly":
        a0 = -42 + 24 * fv
        a1 = -200 + 38 * fv
        outer, inner = _hair_cap(hc, rx, ry, fv, f, seed, af=(a0, a0), ab=(a1, a1))
        blobs = [_hp(hc, rx, ry, a0 + (a1 - a0) * i / 8, 1.06, f, seed) for i in range(9)]
        r = rx * 0.27
        for c in blobs:
            cv.circle((c[0], c[1] + ow * 0.5), r + ow, fill=ink)
        if not sil:
            for c in blobs:
                cv.circle(c, r, fill=col)
            cv.poly(outer + inner, fill=col)
            for c in blobs[1:-1:2]:
                cv.arc(c, r * 0.55, 200, 330, ink, ow * 0.55)


# ---------------------------------------------------------------- headwear
Part = tuple[str, list[Vec], Color, float]  # (poly|spoly|line, points, colour, line width or ink scale)


def _headwear(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], hc: Vec, rx: float, ry: float,
              w: float, ink: Color, sil: bool) -> None:
    kind = look.headwear
    if kind is None:
        return
    if kind not in HEADWEAR:
        raise ValueError(f"unknown headwear {kind!r}; known: {', '.join(HEADWEAR)}")
    fv = max(0.0, min(1.0, st.pose.get("front", 0.0)))
    f = st.facing
    col = look.headwear_color or HEADWEAR[kind]
    dark = mix(col, look.color, 0.3)
    light = mix(col, (255, 255, 255), 0.35)
    seed = look.seed

    def L(x: float, y: float) -> Vec:
        return _hl(hc, rx, ry, x, y, f)

    def dome(y_band: float, k: float = 1.08, top: float = 1.0) -> list[Vec]:
        # crown cap clipped at the band height; top > 1 makes it taller
        a = math.degrees(math.asin(max(-1.0, min(1.0, y_band / (1.05 * k)))))
        pts = _arc_pts(hc, rx, ry, a, -180 - a, k, f, seed, 16)
        return [(p[0], hc[1] + (p[1] - hc[1]) * (top if p[1] < hc[1] + y_band * ry else 1.0)) for p in pts]

    parts: list[Part] = []
    band_y = -0.5
    if kind == "cap":
        parts.append(("spoly", dome(-0.52, 1.08), col, 1.0))
        bill = _morph([(0.55, -0.56), (1.0, -0.56), (1.62, -0.5), (1.58, -0.41), (1.0, -0.45), (0.55, -0.47)],
                      [(-0.98, -0.52), (0.0, -0.58), (0.98, -0.52), (0.66, -0.4), (0.0, -0.36), (-0.66, -0.4)], fv)
        parts.append(("poly", [L(x, y) for x, y in bill], dark, 1.0))
        parts.append(("poly", [L(0.0, -1.16 + 0.02), L(0.08, -1.1), L(-0.08, -1.1)], dark, 0.0))
        band_y = -0.52
    elif kind == "hardhat":
        parts.append(("spoly", dome(-0.5, 1.13, 1.04), col, 1.0))
        brim = _morph([(-1.12, -0.56), (1.5, -0.56), (1.5, -0.46), (-1.12, -0.46)],
                      [(-1.3, -0.58), (1.3, -0.58), (1.3, -0.46), (-1.3, -0.46)], fv)
        parts.append(("poly", [L(x, y) for x, y in brim], col, 1.0))
        parts.append(("line", [L(0.08 * (1 - fv) - 0.0, -1.2), L(0.08 * (1 - fv), -0.6)], dark, w * 1.4))
        band_y = -0.5
    elif kind == "beanie":
        parts.append(("spoly", dome(-0.5, 1.1, 1.12), col, 1.0))
        parts.append(("poly", [L(-1.08, -0.72), L(1.08, -0.72), L(1.1, -0.44), L(-1.1, -0.44)], dark, 1.0))
        for x in (-0.7, -0.35, 0.0, 0.35, 0.7):
            parts.append(("line", [L(x, -0.68), L(x, -0.48)], mix(dark, look.color, 0.4), w * 0.4))
        pom = L(0.0 - 0.12 * (1 - fv), -1.32)
        parts.append(("poly", [(pom[0] + math.cos(a / 6) * rx * 0.26, pom[1] + math.sin(a / 6) * rx * 0.26)
                               for a in range(0, 38)], mix(col, (255, 255, 255), 0.75), 1.0))
    elif kind == "tophat":
        parts.append(("spoly", [L(-0.72, -0.62), L(-0.76, -1.95), L(0.76, -1.95), L(0.72, -0.62)], col, 1.0))
        parts.append(("poly", [L(-0.74, -0.66), L(0.74, -0.66), L(0.75, -0.9), L(-0.75, -0.9)], look.accent, 0.0))
        brim = [(math.cos(a / 10) * 1.3, -0.62 + math.sin(a / 10) * 0.12 * (0.4 + fv)) for a in range(0, 63)]
        parts.append(("poly", [L(x, y) for x, y in brim], col, 1.0))
        band_y = -0.62
    elif kind == "crown":
        s = 0.85 + 0.15 * fv
        xs = [-0.75, -0.75, -0.4, 0.0, 0.4, 0.75, 0.75]
        ys = [-0.66, -1.42, -1.02, -1.6, -1.02, -1.42, -0.66]
        parts.append(("spoly", [L(x * s - 0.06 * (1 - fv), y) for x, y in zip(xs, ys)], col, 1.0))
        parts.append(("line", [L(-0.74 * s, -0.8), L(0.74 * s, -0.8)], dark, w * 0.7))
        for x, c in ((-0.4, (220, 40, 60)), (0.0, (40, 110, 230)), (0.4, (220, 40, 60))):
            p = L(x * s - 0.06 * (1 - fv), -0.88)
            parts.append(("poly", [(p[0] + math.cos(a / 3) * rx * 0.1, p[1] + math.sin(a / 3) * rx * 0.1)
                                   for a in range(19)], c, 0.0))
        for x, y in ((-0.75, -1.42), (0.0, -1.6), (0.75, -1.42)):
            p = L(x * s - 0.06 * (1 - fv), y)
            parts.append(("poly", [(p[0] + math.cos(a / 3) * rx * 0.09, p[1] + math.sin(a / 3) * rx * 0.09)
                                   for a in range(19)], light, 0.6))
        band_y = -0.66
    elif kind == "helmet":
        parts.append(("spoly", dome(-0.42, 1.16, 1.02), col, 1.0))
        rim = _morph([(-1.32, -0.48), (1.18, -0.48), (1.2, -0.36), (-1.36, -0.34)],
                     [(-1.26, -0.48), (1.26, -0.48), (1.3, -0.36), (-1.3, -0.36)], fv)
        parts.append(("poly", [L(x, y) for x, y in rim], dark, 1.0))
        if fv > 0.5:  # chin straps along the cheeks (hidden in profile, where they would cross the face)
            for sg in (-1.0, 1.0):
                parts.append(("line", [L(sg * 0.88, -0.36), L(sg * 0.52, 0.8)], mix(dark, look.color, 0.5), w * 0.5))
        band_y = -0.42
    elif kind == "chef_hat":
        parts.append(("poly", [L(-0.82, -0.58), L(0.82, -0.58), L(0.8, -1.02), L(-0.8, -1.02)], col, 1.0))
        for x, y, r in ((-0.52, -1.3, 0.45), (0.52, -1.3, 0.45), (0.0, -1.5, 0.52)):
            p = L(x - 0.08 * (1 - fv), y)
            parts.append(("spoly", [(p[0] + math.cos(a / 5) * rx * r, p[1] + math.sin(a / 5) * rx * r * 0.9)
                                    for a in range(32)], col, 1.0))
        parts.append(("poly", [L(-0.78, -0.95), L(0.78, -0.95), L(0.78, -1.04), L(-0.78, -1.04)], col, 0.0))
        for x in (-0.45, 0.0, 0.45):
            parts.append(("line", [L(x, -0.66), L(x, -0.95)], (214, 214, 226), w * 0.5))
        band_y = -0.58
    elif kind == "cowboy":
        crown = [(-0.72, -0.6), (-0.66, -1.36), (-0.3, -1.46), (0.0, -1.3), (0.3, -1.46), (0.66, -1.36), (0.72, -0.6)]
        parts.append(("spoly", [L(x, y) for x, y in crown], col, 1.0))
        parts.append(("poly", [L(-0.72, -0.62), L(0.72, -0.62), L(0.7, -0.8), L(-0.7, -0.8)], dark, 0.0))
        brim_front = [(-1.62, -0.86), (-1.2, -0.62), (0.0, -0.5), (1.2, -0.62), (1.62, -0.86),
                      (1.25, -0.5), (0.0, -0.38), (-1.25, -0.5)]
        brim_side = [(-1.35, -0.7), (-0.9, -0.62), (0.4, -0.58), (1.4, -0.6), (1.7, -0.52),
                     (1.25, -0.46), (0.3, -0.48), (-0.9, -0.52)]
        parts.append(("poly", [L(x, y) for x, y in _morph(brim_side, brim_front, fv)], col, 1.0))
        band_y = -0.6
    elif kind == "headband":
        yb0, yb1 = -0.66, -0.47
        def chord(y: float, k: float = 1.03) -> float:
            return k * math.sqrt(max(0.0, 1 - (y / 1.05) ** 2))
        band = [L(-chord(yb0), yb0), L(chord(yb0), yb0), L(chord(yb1), yb1), L(-chord(yb1), yb1)]
        knot_x = -chord(-0.56) * (1 - fv) - 0.0
        knot = L(knot_x, -0.56)
        sw = st.sway * f
        if fv < 0.8:
            for dy, ln in ((0.0, 0.85), (0.16, 0.7)):
                tail = [knot, L(knot_x - 0.35 + sw * 0.3, -0.38 + dy), L(knot_x - ln * 0.6 + sw * 0.6, 0.05 + dy * 1.6)]
                parts.append(("line", tail, look.color, w * 2.3))
                parts.append(("line", tail, col, w * 1.3))
        parts.append(("poly", band, col, 1.0))
        band_y = -0.56
    elif kind == "samurai_kabuto":
        gold = (232, 186, 60)
        for sg in ((-1.0, 1.0) if fv > 0.3 else (-1.0,)):
            if fv > 0.3:
                guard = [(sg * 0.9, -0.5), (sg * 1.45, 0.02), (sg * 1.12, 0.12), (sg * 0.86, -0.22)]
            else:
                guard = [(-0.3, -0.5), (-1.02, -0.46), (-1.52, 0.1), (-0.8, 0.22), (-0.62, -0.12)]
            parts.append(("spoly", [L(x, y) for x, y in guard], col, 1.0))
            for t in (0.4, 0.75):
                a, b = guard[0], guard[1]
                c, d = guard[-1], guard[-2]
                p0 = (a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t)
                p1 = (b[0] + (d[0] - b[0]) * t, b[1] + (d[1] - b[1]) * t)
                parts.append(("line", [L(*p0), L(*p1)], (200, 50, 50), w * 0.6))
        parts.append(("spoly", dome(-0.5, 1.12, 1.05), col, 1.0))
        parts.append(("poly", [L(-1.12, -0.6), L(1.12, -0.6), L(1.14, -0.46), L(-1.14, -0.46)], dark, 1.0))
        base = L(0.0 + 0.7 * (1 - fv), -0.72)
        horn_r = [(0.0, -0.72), (0.5, -1.2), (0.95, -1.85), (0.62, -1.25), (0.12, -0.92)]
        if fv > 0.3:
            for sg in (-1.0, 1.0):
                parts.append(("poly", [L(x * sg * fv, y) for x, y in horn_r], gold, 0.7))
        else:
            side = [(0.7, -0.72), (1.2, -1.15), (1.75, -1.75), (1.32, -1.15), (0.85, -0.9)]
            parts.append(("poly", [L(x, y) for x, y in side], gold, 0.7))
        parts.append(("poly", [(base[0] + math.cos(a / 3) * rx * 0.14, base[1] + math.sin(a / 3) * rx * 0.14)
                               for a in range(19)], gold, 0.6))
        band_y = -0.53

    neck, head = P["neck"], P["head"]
    tilt = math.degrees(math.atan2(head[0] - neck[0], neck[1] - head[1]))
    deg = max(-12.0, min(12.0, tilt * 0.35 + st.sway * 6))
    pivot = L(0.0, band_y)
    ow = w * 0.55
    for kind_p, pts, c, wd in parts:
        rp = _rot_pts(pts, pivot, deg)
        if kind_p == "line":
            if not sil:
                cv.line(rp, _alpha(c, st.alpha), wd)
            continue
        if wd > 0:
            cv.poly(_shift(rp, 0, ow * 0.5), fill=ink, outline=ink, width=ow * 2 * wd)
        if sil:
            continue
        if kind_p == "spoly" and st.light is not None and st.shade > 0:
            cv.poly(rp, fill=_alpha(mix(c, SHADOW, 0.3 * st.shade), st.alpha))
            cx = sum(p[0] for p in rp) / len(rp)
            cy = sum(p[1] for p in rp) / len(rp)
            d = 0.16 * min(1.0, st.shade * 2)
            lx, ly = st.light
            cv.poly([(cx + (x - cx) * (1 - d) + lx * rx * d, cy + (y - cy) * (1 - d) + ly * rx * d) for x, y in rp],
                    fill=_alpha(c, st.alpha))
        else:
            cv.poly(rp, fill=_alpha(c, st.alpha))


# ---------------------------------------------------------------- props
def _prop(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], side: str, name: str, text: str,
          hr: float, w: float, ink: Color, sil: bool) -> None:
    f = st.facing
    hand, elbow = P[f"hand_{side}"], P[f"elbow_{side}"]
    dx, dy = hand[0] - elbow[0], hand[1] - elbow[1]
    dl = math.hypot(dx, dy)
    d = (dx / dl, dy / dl) if dl > 1e-6 else (0.0, 1.0)
    ow = w * 0.5
    pc = look.prop_color

    def frame(tilt: float) -> Callable[[float, float], Vec]:
        # a along the forearm, b perpendicular ("up" when the forearm points forward); tilt leans b forward
        r = math.radians(tilt * f)
        da = (d[0] * math.cos(r) - d[1] * math.sin(r), d[0] * math.sin(r) + d[1] * math.cos(r))
        b = (da[1] * f, -da[0] * f)
        return lambda a, bb: (hand[0] + (da[0] * a + b[0] * bb) * hr, hand[1] + (da[1] * a + b[1] * bb) * hr)

    def upright(k: float) -> Callable[[float, float], Vec]:
        # poles (flag, torch, umbrella): the wrist turns the pole toward screen-up by k
        b0 = (d[1] * f, -d[0] * f)
        bx, by = b0[0] * (1 - k), b0[1] * (1 - k) - k
        bl = math.hypot(bx, by) or 1.0
        b = (bx / bl, by / bl)
        da = (-b[1] * f, b[0] * f)
        return lambda a, bb: (hand[0] + (da[0] * a + b[0] * bb) * hr, hand[1] + (da[1] * a + b[1] * bb) * hr)

    def world(x: float, y: float) -> Vec:  # screen-aligned frame at the hand (gravity / upright props)
        return (hand[0] + f * x * hr, hand[1] + y * hr)

    def shape(pts: list[Vec], col: Color, k: float = 1.0) -> None:
        if k > 0:
            cv.poly(_shift(pts, 0, ow * 0.5), fill=ink, outline=ink, width=ow * 2 * k)
        if not sil:
            cv.poly(pts, fill=_alpha(col, st.alpha))

    def rect(T: Callable[[float, float], Vec], a0: float, a1: float, b0: float, b1: float) -> list[Vec]:
        return [T(a0, b0), T(a1, b0), T(a1, b1), T(a0, b1)]

    def line(pts: list[Vec], col: Color, width: float) -> None:
        if not sil:
            cv.line(pts, _alpha(col, st.alpha), width)

    def circle(c: Vec, r: float, col: Color, k: float = 1.0) -> None:
        shape([(c[0] + math.cos(i / 4) * r, c[1] + math.sin(i / 4) * r) for i in range(26)], col, k)

    steel, wood = (214, 222, 234), (150, 98, 54)
    if name == "phone":
        T = frame(-10)
        shape(rect(T, -0.14, 0.14, -0.12, 0.5), pc or (44, 44, 56))
        if not sil:
            cv.poly(rect(T, -0.09, 0.09, -0.04, 0.42), fill=_alpha((126, 204, 255), st.alpha))
            line([T(-0.05, 0.36), T(0.05, 0.3)], (255, 255, 255), w * 0.35)
    elif name == "sign":
        top = (hand[0], hand[1] - hr * 1.55)
        shape(_strip([(hand[0], hand[1] + hr * 0.25), top], [w * 0.75, w * 0.75]), wood, 0.8)
        bw, bh = hr * 1.05, hr * 0.62
        board = [(top[0] - bw, top[1] - bh), (top[0] + bw, top[1] - bh), (top[0] + bw, top[1] + bh * 0.4),
                 (top[0] - bw, top[1] + bh * 0.4)]
        shape(board, pc or (250, 246, 232), 1.2)
        if text and not sil:
            size = min(hr * 0.5, 2 * bw * 0.86 / max(1, len(text)) * 1.75)
            cv.text((top[0], top[1] - bh * 0.3), text, size, _alpha(look.color, st.alpha), family="bold")
    elif name == "sword":
        T = frame(12)
        blade = [T(-0.12, 0.32), T(0.12, 0.32), T(0.1, 2.2), T(0.0, 2.5), T(-0.1, 2.2)]
        shape(blade, pc or steel)
        if not sil:
            cv.poly([T(0.0, 0.34), T(0.1, 0.34), T(0.08, 2.2), T(0.0, 2.45)], fill=_alpha((170, 180, 196), st.alpha))
        shape(rect(T, -0.08, 0.08, -0.38, 0.28), (110, 60, 40), 0.8)
        shape(rect(T, -0.4, 0.4, 0.24, 0.36), (230, 186, 64), 0.8)
        circle(T(0.0, -0.42), hr * 0.09, (230, 186, 64), 0.6)
    elif name == "wrench":
        T = frame(8)
        shape(rect(T, -0.09, 0.09, -0.3, 1.15), pc or (176, 184, 196))
        jaw = [T(-0.32, 1.05), T(0.32, 1.05), T(0.32, 1.62), T(0.12, 1.62), T(0.12, 1.36), T(-0.12, 1.36),
               T(-0.12, 1.62), T(-0.32, 1.62)]
        shape(jaw, pc or (176, 184, 196))
    elif name == "bucket":
        rim_y, bot_y = 0.55, 1.35
        body = [world(-0.58, rim_y), world(0.58, rim_y), world(0.44, bot_y), world(-0.44, bot_y)]
        handle = [world(-0.56, rim_y), world(-0.3, 0.05), world(0.0, -0.05), world(0.3, 0.05), world(0.56, rim_y)]
        line(handle, look.color, w * 0.8)
        shape(body, pc or (90, 140, 210))
        if not sil:
            cv.ellipse(world(0.0, rim_y), hr * 0.56, hr * 0.12, fill=_alpha((50, 80, 140), st.alpha))
            line([world(-0.5, 0.78), world(0.5, 0.78)], mix(pc or (90, 140, 210), (255, 255, 255), 0.4), w * 0.6)
    elif name == "umbrella":
        T = upright(0.65)
        line([T(0.0, -0.25), T(0.0, 2.1)], look.color, w * 0.8)
        hook = [T(0.0, -0.25), T(0.08, -0.45), T(0.22, -0.48), T(0.3, -0.36)]
        line(hook, look.color, w * 0.9)
        canopy = [T(math.cos(math.pi * i / 12) * 1.7, 1.9 + math.sin(math.pi * i / 12) * 0.95) for i in range(13)]
        scallop = []
        for i in range(6):
            a0 = 1.7 - i * 3.4 / 6
            scallop += [T(a0 - 0.28, 1.98), T(a0 - 3.4 / 6, 1.9)]
        shape(canopy + scallop[::-1][::-1], pc or look.accent)
        if not sil:
            for x in (-0.6, 0.6):
                line([T(0.0, 2.85), T(x, 1.94)], mix(pc or look.accent, look.color, 0.4), w * 0.45)
        circle(T(0.0, 2.9), hr * 0.07, look.color, 0.0)
    elif name == "coffee_mug":
        body = [world(0.12, -0.32), world(0.62, -0.32), world(0.6, 0.26), world(0.14, 0.26)]
        if not sil:
            cv.arc(world(0.12, -0.03), hr * 0.17, 90, 270, ink, w * 1.6)
        shape(body, pc or (250, 250, 250))
        if not sil:
            line([world(0.14, -0.2), world(0.6, -0.2)], look.accent, w * 0.9)
            for i, x in enumerate((0.28, 0.46)):
                ph = st.t * 3 + i
                steam = [world(x + 0.06 * math.sin(ph + j), -0.42 - j * 0.14) for j in range(4)]
                cv.line(steam, (255, 255, 255, int(150 * st.alpha)), w * 0.5)
    elif name == "briefcase":
        line([world(-0.2, 0.18), world(-0.18, -0.05), world(0.18, -0.05), world(0.2, 0.18)], look.color, w * 0.8)
        shape([world(-0.72, 0.16), world(0.72, 0.16), world(0.72, 0.98), world(-0.72, 0.98)], pc or (122, 80, 48))
        if not sil:
            line([world(-0.7, 0.44), world(0.7, 0.44)], mix(pc or (122, 80, 48), look.color, 0.4), w * 0.5)
            for x in (-0.38, 0.38):
                cv.circle(world(x, 0.3), hr * 0.07, fill=_alpha((232, 188, 66), st.alpha))
    elif name == "magnifier":
        T = frame(10)
        shape(rect(T, -0.08, 0.08, -0.3, 0.62), pc or (50, 40, 46))
        ring = [T(math.cos(i / 4) * 0.4, 1.02 + math.sin(i / 4) * 0.4) for i in range(26)]
        cv.poly(_shift(ring, 0, ow * 0.5), fill=ink, outline=ink, width=ow * 2)
        if not sil:
            cv.poly(ring, fill=_alpha((214, 182, 70), st.alpha))
            lens = [T(math.cos(i / 4) * 0.3, 1.02 + math.sin(i / 4) * 0.3) for i in range(26)]
            cv.poly(lens, fill=(200, 232, 255, int(220 * st.alpha)))
            cv.line([T(-0.16, 1.14), T(-0.02, 1.25)], (255, 255, 255, int(230 * st.alpha)), w * 0.5)
    elif name == "pointer_stick":
        T = frame(0)
        shape(_strip([T(-0.15, 0.0), T(2.9, 0.0)], [w * 0.55, w * 0.35]), pc or (196, 150, 90), 0.7)
        shape(_strip([T(2.6, 0.0), T(2.95, 0.0)], [w * 0.4, w * 0.35]), (214, 50, 50), 0.7)
    elif name == "torch":
        T = upright(0.65)
        shape(rect(T, -0.1, 0.1, -0.3, 0.9), pc or wood)
        if not sil:
            for b in (0.55, 0.75):
                line([T(-0.11, b), T(0.11, b)], (90, 60, 40), w * 0.6)
        tip = T(0.0, 0.92)
        fl = 1 + 0.12 * math.sin(st.t * 17) + 0.08 * math.sin(st.t * 29 + 1)
        lean = st.sway * 0.3 + 0.08 * math.sin(st.t * 11)
        outer = [(tip[0] - hr * 0.3, tip[1]), (tip[0] + hr * 0.3, tip[1]),
                 (tip[0] + hr * (0.24 + lean), tip[1] - hr * 0.5 * fl), (tip[0] + hr * lean * 1.6, tip[1] - hr * 1.05 * fl),
                 (tip[0] - hr * (0.22 - lean), tip[1] - hr * 0.5 * fl)]
        if not sil:
            cv.circle((tip[0], tip[1] - hr * 0.4), hr * 0.9, fill=(255, 190, 80, int(50 * st.alpha)))
        shape(outer, (255, 136, 30), 0.6)
        if not sil:
            inner = _morph(outer, [(tip[0], tip[1] - hr * 0.2)] * len(outer), 0.45)
            cv.poly(inner, fill=_alpha((255, 226, 90), st.alpha))
    elif name == "money_bag":
        body = [world(math.cos(i / 4) * 0.58, 0.82 + math.sin(i / 4) * 0.55) for i in range(26)]
        neck = [world(-0.16, 0.05), world(0.16, 0.05), world(0.3, 0.36), world(-0.3, 0.36)]
        shape(body, pc or (206, 172, 96))
        shape(neck, pc or (206, 172, 96), 0.8)
        if not sil:
            line([world(-0.22, 0.28), world(0.22, 0.28)], look.color, w * 0.9)
            cv.text(world(0.0, 0.86), "$", hr * 0.62, _alpha((40, 120, 60), st.alpha), family="bold")
    elif name == "book":
        b = [world(-0.05, -0.55), world(0.75, -0.62), world(0.78, 0.38), world(-0.02, 0.42)]
        shape(b, pc or look.accent)
        if not sil:
            line([world(0.7, -0.55), world(0.72, 0.33)], (250, 246, 232), w * 1.1)
            for y in (-0.3, -0.15):
                line([world(0.15, y), world(0.55, y - 0.02)], mix(pc or look.accent, (255, 255, 255), 0.6), w * 0.5)
    elif name == "flag":
        T = upright(0.65)
        line([T(0.0, -0.35), T(0.0, 2.7)], look.color, w * 1.0)
        circle(T(0.0, 2.75), hr * 0.08, (232, 186, 64), 0.6)
        top, mid = T(0.0, 2.6), T(0.0, 1.85)
        cloth_top, cloth_bot = [], []
        for i in range(9):
            q = i / 8
            wave = 0.12 * math.sin(st.t * 7 - q * 5) * q + st.sway * 0.25 * q
            dxw = -f * hr * 1.7 * q
            cloth_top.append((top[0] + dxw, top[1] + hr * wave))
            cloth_bot.append((mid[0] + dxw, mid[1] + hr * wave))
        shape(cloth_top + cloth_bot[::-1], pc or look.accent, 0.8)
        if not sil:
            stripe = _morph(cloth_top, cloth_bot, 0.38) + _morph(cloth_top, cloth_bot, 0.62)[::-1]
            cv.poly(stripe, fill=_alpha((255, 255, 255), st.alpha))
    elif name == "box":
        ha, hb = P["hand_f"], P["hand_b"]
        fv = max(0.0, min(1.0, st.pose.get("front", 0.0)))
        bw, bh = hr * (0.8 + 0.25 * fv), hr * 0.62
        cx = (ha[0] + hb[0]) / 2 - f * bw * 0.5 * (1 - fv)  # hands grip the far side / bottom corners
        cy = (ha[1] + hb[1]) / 2 - bh * 0.35
        box = [(cx - bw, cy - bh), (cx + bw, cy - bh), (cx + bw, cy + bh), (cx - bw, cy + bh)]
        shape(box, pc or (198, 152, 98), 1.2)
        if not sil:
            cv.poly([(cx - bw * 0.16, cy - bh), (cx + bw * 0.16, cy - bh), (cx + bw * 0.16, cy - bh * 0.2),
                     (cx - bw * 0.16, cy - bh * 0.2)], fill=_alpha((226, 196, 140), st.alpha))
            cv.line([(cx - bw * 0.6, cy + bh * 0.45), (cx - bw * 0.15, cy + bh * 0.45)],
                    _alpha(mix((198, 152, 98), look.color, 0.5), st.alpha), w * 0.5)


def _smear(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], sol: Solved, hr: float, w: float,
           ink: Color) -> None:
    """Smear frame: the fast limb streaks back to where it was last frame (ink ghosts + stretched forearm)."""
    assert st.smear_from is not None
    prev = solve(st.smear_from, st.facing, Proportions.preset(look.proportions), ik=None)
    Pp = _screen_points(prev, st, look, (0.0, 0.0), st.smear_from)
    k = max(0.0, min(1.0, st.smear))
    for side in ("f", "b"):
        h0, h1 = Pp[f"hand_{side}"], P[f"hand_{side}"]
        if math.dist(h0, h1) < hr * 0.35:
            continue
        a = 0.5 * k * st.alpha
        cv.poly(_strip([h1, h0], [w * 1.6, w * 0.25]), fill=_with_alpha(look.color, a * 0.6))
        for i in range(1, 4):
            q = i / 4
            p = (h1[0] + (h0[0] - h1[0]) * q, h1[1] + (h0[1] - h1[1]) * q)
            cv.circle(p, w * 1.7 * (1 - q * 0.45), fill=_with_alpha(look.color, a * (1 - q * 0.7)))
        mid = (h1[0] + (h0[0] - h1[0]) * 0.45 * k, h1[1] + (h0[1] - h1[1]) * 0.45 * k)
        cv.line([h1, mid], ink, w * 0.9)


# ---------------------------------------------------------------- legacy stick garments
def _foot(cv: Canvas, knee: Vec, foot: Vec, st: FigureState, w: float, col: Color) -> None:
    front = st.pose.get("front", 0.0)
    ln = st.height * 0.045 * (1 - 0.6 * front)
    dx, dy = foot[0] - knee[0], foot[1] - knee[1]
    d = math.hypot(dx, dy) or 1.0
    # foot points forward, perpendicular-ish to the shin
    fx, fy = -dy / d * st.facing, dx / d * st.facing
    if fx * st.facing < 0:
        fx, fy = -fx, -fy
    cv.line([foot, (foot[0] + fx * ln, foot[1] + fy * ln)], col, w)


def _shirt(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    assert look.shirt is not None
    c, h = P["chest"], P["hip"]
    front = st.pose.get("front", 0.0)
    half_top = st.height * (0.045 + 0.04 * front)
    half_bot = st.height * (0.04 + 0.03 * front)
    dx, dy = c[0] - h[0], c[1] - h[1]
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    pts = [(c[0] + nx * half_top, c[1] + ny * half_top), (c[0] - nx * half_top, c[1] - ny * half_top),
           (h[0] - nx * half_bot, h[1] - ny * half_bot), (h[0] + nx * half_bot, h[1] + ny * half_bot)]
    cv.poly(pts, fill=_alpha(look.shirt, st.alpha), outline=_alpha(look.color, st.alpha), width=w * 0.6)


def _skirt(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    h = P["hip"]
    s = st.height
    pts = [(h[0] - s * 0.04, h[1] - s * 0.02), (h[0] + s * 0.04, h[1] - s * 0.02),
           (h[0] + s * 0.09, h[1] + s * 0.11), (h[0] - s * 0.09, h[1] + s * 0.11)]
    cv.poly(pts, fill=_alpha(look.accent, st.alpha), outline=look.color, width=w * 0.6)


def _tie(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    n, c = P["neck"], P["chest"]
    s = st.height
    top = (c[0] + (n[0] - c[0]) * 0.2, c[1] + (n[1] - c[1]) * 0.2)
    sw = st.sway * s * 0.02
    pts = [top, (top[0] + s * 0.018, top[1] + s * 0.03), (top[0] + sw, top[1] + s * 0.12), (top[0] - s * 0.018, top[1] + s * 0.03)]
    cv.poly(pts, fill=look.accent)


def _scarf(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    n = P["neck"]
    s = st.height
    cv.line([(n[0] - s * 0.04, n[1] + s * 0.01), (n[0] + s * 0.04, n[1] + s * 0.01)], look.accent, w * 1.6)
    cv.line([(n[0] - s * 0.02 * st.facing, n[1] + s * 0.01),
             (n[0] - s * 0.07 * st.facing + st.sway * s * 0.03, n[1] + s * 0.08)], look.accent, w * 1.2)


def _cape(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    n, h = P["neck"], P["hip"]
    s = st.height
    back = -st.facing
    sw = st.sway * s * 0.05
    pts = [(n[0] - s * 0.03, n[1]), (n[0] + s * 0.03, n[1]),
           (h[0] + back * s * 0.16 + sw, h[1] + s * 0.12), (h[0] + back * s * 0.02 + sw, h[1] + s * 0.16)]
    cv.poly(pts, fill=look.accent)


def _backpack(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    c, h = P["chest"], P["hip"]
    s = st.height
    back = -st.facing
    mx, my = (c[0] + h[0]) / 2 + back * s * 0.05, (c[1] + h[1]) / 2 - s * 0.02
    cv.rect(mx - s * 0.045, my - s * 0.08, mx + s * 0.045, my + s * 0.08, fill=look.accent,
            outline=look.color, width=w * 0.5, radius=s * 0.02)


# ---------------------------------------------------------------- face
# mouth shape parameters: curve (-1 frown .. 1 smile), open 0..1, width, round 0..1 (O shapes), teeth 0..1
_MOUTH_P: dict[str, tuple[float, float, float, float, float]] = {
    "flat": (0.0, 0.0, 0.62, 0.0, 0.0), "smile": (0.75, 0.0, 1.0, 0.0, 0.0), "frown": (-0.6, 0.0, 0.8, 0.0, 0.0),
    "grin": (0.8, 0.55, 1.0, 0.0, 0.0), "open_smile": (0.9, 0.8, 1.1, 0.0, 0.0), "o": (0.0, 0.42, 0.42, 1.0, 0.0),
    "big_o": (0.0, 0.95, 0.6, 1.0, 0.0), "smirk": (0.4, 0.0, 0.8, 0.0, 0.0), "wavy": (-0.15, 0.0, 0.8, 0.0, 0.0),
    "teeth": (-0.1, 0.5, 1.0, 0.0, 1.0),
}
_SPECIAL_MOUTHS = ("smirk", "wavy", "teeth")
_VISEME_P: dict[str, tuple[float, float, float, float]] = {  # open, width, round, teeth
    "A": (0.85, 0.85, 0.15, 0.0), "E": (0.38, 1.1, 0.0, 0.8), "O": (0.62, 0.5, 1.0, 0.0), "M": (0.0, 0.55, 0.0, 0.0),
}
_EYE_P: dict[str, tuple[float, float, float]] = {  # sclera (wide), lid (half-closed), look-up
    "dot": (0.0, 0.0, 0.0), "wide": (1.0, 0.0, 0.0), "half": (0.0, 0.55, 0.0), "look_up": (0.0, 0.0, 1.0),
}


@dataclass(frozen=True)
class FaceParams:
    """Blended face parameters (from expression mix + emphasis + viseme)."""

    brow: float           # degrees, + = angry inner-down
    brow_y: float         # head radii the brows are raised
    eye_kind: str         # "param" or a special eye kind (happy, closed, x, heart, spiral)
    sclera: float
    lid: float
    up: float
    mouth_kind: str       # "param" or a special mouth (smirk, wavy, teeth)
    curve: float
    open: float
    width: float
    round: float
    teeth: float
    pressed: float        # M viseme: lips pressed (thicker line)
    extras: tuple[tuple[str, float], ...]


def face_params(face: FaceState) -> FaceParams:
    """Blend expressions (face.mix or face.expr), emphasis brow raise and lip-sync into drawable parameters."""
    pairs = list(face.mix) if face.mix else [(face.expr, 1.0)]
    for name, _ in pairs:
        if name not in EXPRESSIONS:
            raise ValueError(f"unknown expression {name!r}; known: {', '.join(sorted(EXPRESSIONS))}")
    total = sum(max(0.0, wt) for _, wt in pairs)
    if total <= 0:
        pairs, total = [(face.expr, 1.0)], 1.0
    ws = [(EXPRESSIONS[n], max(0.0, wt) / total) for n, wt in pairs]
    brow = sum(float(s["brow"]) * wt for s, wt in ws)  # type: ignore[arg-type]
    eye_w: dict[str, float] = {}
    mouth_w: dict[str, float] = {}
    extras: dict[str, float] = {}
    for s, wt in ws:
        eye_w[str(s["eyes"])] = eye_w.get(str(s["eyes"]), 0.0) + wt
        mouth_w[str(s["mouth"])] = mouth_w.get(str(s["mouth"]), 0.0) + wt
        for e in s.get("extras", ()):  # type: ignore[union-attr]
            extras[str(e)] = extras.get(str(e), 0.0) + wt
    special_eye = max(((k, v) for k, v in eye_w.items() if k not in _EYE_P), key=lambda kv: kv[1], default=("", 0.0))
    eye_kind = special_eye[0] if special_eye[1] >= 0.5 else "param"
    pw = sum(v for k, v in eye_w.items() if k in _EYE_P) or 1.0
    sclera = sum(_EYE_P[k][0] * v for k, v in eye_w.items() if k in _EYE_P) / pw
    lid = sum(_EYE_P[k][1] * v for k, v in eye_w.items() if k in _EYE_P) / pw
    up = sum(_EYE_P[k][2] * v for k, v in eye_w.items() if k in _EYE_P) / pw
    top_mouth = max(mouth_w.items(), key=lambda kv: kv[1])
    mouth_kind = top_mouth[0] if top_mouth[0] in _SPECIAL_MOUTHS and top_mouth[1] >= 0.5 else "param"
    mp = [sum(_MOUTH_P[k][i] * v for k, v in mouth_w.items()) for i in range(5)]
    curve, open_, width, round_, teeth = mp
    pressed = 0.0
    if face.viseme is not None:
        if face.viseme not in _VISEME_P:
            raise ValueError(f"unknown viseme {face.viseme!r}; known: {', '.join(VISEMES)}")
        vo, vw, vr, vt = _VISEME_P[face.viseme]
        open_, width, round_, teeth = vo, vw, vr, vt
        curve *= 0.5
        mouth_kind = "param"
        pressed = 1.0 if face.viseme == "M" else 0.0
    elif face.mouth > 0.08 and mouth_kind == "param" and open_ < 0.3:
        # RMS lip-sync without visemes: an open oval scaled by voice energy
        open_ = max(open_, 0.2 + 0.7 * face.mouth)
        width = width * 0.75 + 0.15
        round_ = max(round_, 0.6)
    elif face.mouth > 0.08 and mouth_kind == "param":
        open_ = min(1.0, open_ + 0.3 * face.mouth)
    b = max(0.0, min(1.0, face.brow))
    brow_y = 0.12 * b + (0.05 if brow < -12 else 0.0)
    brow *= 1 - 0.5 * b
    return FaceParams(brow, brow_y, eye_kind, sclera, lid, up, mouth_kind, curve, open_, width, round_, teeth,
                      pressed, tuple(sorted(extras.items())))


def _face(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, front: float, w: float) -> None:
    fp = face_params(st.face)
    ink: Color = WHITE if look.head == "solid" else look.color
    ink = _alpha(ink, st.alpha)
    cartoon = look.style == "cartoon"
    f = st.facing
    side = 1 - front
    # face centre shifts toward facing direction in profile
    fx = hc[0] + f * hr * (0.38 * side) + st.face.look_x * hr * 0.12
    fy = hc[1] + st.face.look_y * hr * 0.1
    sep = hr * ((0.26 if cartoon else 0.36) * front + 0.2 * side)
    eye_y = fy - hr * (0.04 if cartoon else 0.12)
    ew = max(w * 0.55, hr * 0.06)
    pos = [(fx - sep, eye_y), (fx + sep, eye_y)] if front > 0.25 else [(fx - sep * 0.3, eye_y), (fx + sep * 0.9, eye_y)]
    blinkable = fp.eye_kind == "param"
    blink = st.face.blink if blinkable else 0.0
    for ex, ey in pos:
        if fp.eye_kind == "param":
            _param_eye(cv, ex, ey, hr, ink, ew, blink, f, fp, st.face.look_x, st.face.look_y)
        else:
            _eye(cv, fp.eye_kind, ex, ey, hr, ink, ew, blink, f)
    brow_gap = hr * (0.24 if cartoon else 0.25)
    if abs(fp.brow) > 0.5 or fp.brow_y > 0.01:
        bl = hr * 0.17
        drop = math.tan(math.radians(fp.brow)) * bl  # + pushes the inner end down (angry)
        for i, (ex, ey) in enumerate(pos):
            by = ey - brow_gap - hr * fp.brow_y
            inner = 1 if i == 0 else -1  # left eye's inner end is its right end
            p0, p1 = (ex - bl, by - drop * inner), (ex + bl, by + drop * inner)
            arch = hr * 0.05 * (1 + fp.brow_y * 4)
            cv.bezier(p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - arch), p1, ink, ew * (0.9 if cartoon else 0.8))
    mx, my = fx + f * hr * 0.05 * side, fy + hr * (0.34 if cartoon else 0.32)
    if fp.mouth_kind == "param":
        _param_mouth(cv, mx, my, hr, ink, ew, fp)
    else:
        _mouth(cv, fp.mouth_kind, mx, my, hr, ink, ew, st.face.mouth, f)
    pop = out_back(max(0.0, min(1.0, st.face.extras_in)))
    for ex_name, wt in fp.extras:
        if cartoon and ex_name == "blush":
            continue  # cartoon look: no blush
        s = min(1.0, wt * 2) * pop
        if s > 0.02:
            _extra(cv, ex_name, hc, hr, f, look, scale=s, eyes=pos)


def _param_eye(cv: Canvas, x: float, y: float, hr: float, ink: Color, ew: float, blink: float, f: int,
               fp: FaceParams, look_x: float, look_y: float) -> None:
    r = hr * 0.075
    if blink > 0.6:
        cv.line([(x - r * 1.3, y), (x + r * 1.3, y)], ink, ew * 0.8)
        return
    open_k = 1 - blink * 0.9
    if fp.sclera > 0.35:
        sr = r * (1.25 + 0.85 * fp.sclera)
        cv.ellipse((x, y), sr, sr * open_k, fill=(255, 255, 255), outline=ink, width=ew * 0.6)
        px = x + (f * 0.3 + look_x * 0.5) * r
        py = y + (look_y * 0.4 - fp.up * 0.8) * r
        cv.ellipse((px, py), r * 0.9, r * 0.9 * open_k, fill=ink)
    else:
        rr = r * (1 + 0.3 * fp.sclera)
        lid = fp.lid
        cx, cy = x + f * r * 0.4 * fp.up, y + r * (0.3 * lid - 0.8 * fp.up)
        cv.ellipse((cx, cy), rr * (1 + 0.1 * lid), rr * (1 - 0.45 * lid) * open_k, fill=ink)
    if fp.lid > 0.3:
        cv.line([(x - r * 1.5, y - r * 0.3), (x + r * 1.5, y - r * 0.3)], ink, ew * 0.7)


def _param_mouth(cv: Canvas, x: float, y: float, hr: float, ink: Color, ew: float, fp: FaceParams) -> None:
    mw = hr * 0.28 * fp.width
    c = fp.curve
    if fp.open < 0.08:
        cv.bezier((x - mw, y - c * mw * 0.35), (x, y + c * mw * 0.95), (x + mw, y - c * mw * 0.35), ink,
                  ew * (0.8 + 0.45 * fp.pressed))
        return
    o = fp.open
    left, right = (x - mw, y - c * mw * 0.3), (x + mw, y - c * mw * 0.3)
    upper = _qbez(left, (x, y + c * mw * 0.35 - o * mw * 0.15), right, 12)
    lower = _qbez(right, (x, y + c * mw * 0.9 + o * mw * 1.5), left, 12)
    lip = upper + lower
    if fp.round > 0:
        cy = y + o * mw * 0.35
        ry = mw * (0.35 + 0.75 * o)
        rx = mw * 0.9
        n = len(lip)
        oval = [(x - math.cos(math.pi * i / 12) * rx, cy - math.sin(math.pi * i / 12) * ry) for i in range(13)]
        oval += [(x + math.cos(math.pi * i / 12) * rx, cy + math.sin(math.pi * i / 12) * ry) for i in range(13)]
        lip = _morph(lip, oval[:n], min(1.0, fp.round))
    cv.poly(lip, fill=ink)
    if o > 0.35:
        tongue_c = (x + mw * 0.15, y + c * mw * 0.5 + o * mw * 0.75)
        cv.ellipse(tongue_c, mw * 0.42 * (1 - 0.4 * fp.round), mw * 0.2 * o, fill=(226, 92, 104))
    if fp.teeth > 0.3:
        top = upper[2:-2]
        band = top + [(p[0], p[1] + mw * 0.22 * fp.teeth) for p in top[::-1]]
        cv.poly(band, fill=(255, 255, 255))


def _eye(cv: Canvas, kind: str, x: float, y: float, hr: float, ink: Color, ew: float, blink: float, f: int) -> None:
    r = hr * 0.075
    if blink > 0.6:
        cv.line([(x - r * 1.3, y), (x + r * 1.3, y)], ink, ew * 0.8)
        return
    if kind == "dot":
        cv.ellipse((x, y), r, r * (1 - blink * 0.9), fill=ink)
    elif kind == "wide":
        cv.circle((x, y), r * 2.1, fill=(255, 255, 255), outline=ink, width=ew * 0.6)
        cv.circle((x + f * r * 0.3, y), r * 0.9, fill=ink)
    elif kind == "half":
        cv.ellipse((x, y + r * 0.3), r * 1.1, r * 0.55, fill=ink)
        cv.line([(x - r * 1.5, y - r * 0.3), (x + r * 1.5, y - r * 0.3)], ink, ew * 0.7)
    elif kind == "look_up":
        cv.circle((x + f * r * 0.4, y - r * 0.8), r * 0.95, fill=ink)
    elif kind == "happy":
        cv.arc((x, y + r * 0.6), r * 1.4, 200, 340, ink, ew * 0.8)
    elif kind == "closed":
        cv.arc((x, y - r * 0.6), r * 1.4, 20, 160, ink, ew * 0.8)
    elif kind == "x":
        s = r * 1.3
        cv.line([(x - s, y - s), (x + s, y + s)], ink, ew * 0.8)
        cv.line([(x - s, y + s), (x + s, y - s)], ink, ew * 0.8)
    elif kind == "heart":
        s = r * 1.6
        red: Color = (230, 40, 70)
        cv.circle((x - s * 0.45, y - s * 0.2), s * 0.5, fill=red)
        cv.circle((x + s * 0.45, y - s * 0.2), s * 0.5, fill=red)
        cv.poly([(x - s * 0.92, y - s * 0.05), (x + s * 0.92, y - s * 0.05), (x, y + s * 0.95)], fill=red)
    elif kind == "spiral":
        pts = [(x + math.cos(a / 3) * r * a / 9, y + math.sin(a / 3) * r * a / 9) for a in range(1, 28)]
        cv.line(pts, ink, ew * 0.5)
    else:
        raise ValueError(f"unknown eye kind {kind!r}")


def _mouth(cv: Canvas, kind: str, x: float, y: float, hr: float, ink: Color, ew: float, open_: float, f: int) -> None:
    mw = hr * 0.28
    if open_ > 0.08 and kind not in ("o", "big_o", "open_smile", "teeth"):
        # lip-sync overrides closed mouths: an open oval scaled by voice energy
        cv.ellipse((x, y), mw * (0.55 + 0.2 * open_), hr * (0.05 + 0.16 * open_), fill=ink)
        return
    if kind == "flat":
        cv.line([(x - mw * 0.6, y), (x + mw * 0.6, y)], ink, ew * 0.8)
    elif kind == "smile":
        cv.bezier((x - mw, y - mw * 0.25), (x, y + mw * 0.7), (x + mw, y - mw * 0.25), ink, ew * 0.8)
    elif kind == "frown":
        cv.bezier((x - mw * 0.8, y + mw * 0.35), (x, y - mw * 0.45), (x + mw * 0.8, y + mw * 0.35), ink, ew * 0.8)
    elif kind == "grin":
        cv.poly([(x - mw, y - mw * 0.2), (x + mw, y - mw * 0.2), (x, y + mw * 0.75)], fill=ink)
    elif kind == "open_smile":
        cv.poly([(x - mw * 1.1, y - mw * 0.3), (x + mw * 1.1, y - mw * 0.3), (x + mw * 0.4, y + mw * 0.9),
                 (x - mw * 0.4, y + mw * 0.9)], fill=ink)
    elif kind == "o":
        cv.circle((x, y), mw * (0.35 + 0.3 * open_), fill=ink)
    elif kind == "big_o":
        cv.ellipse((x, y + mw * 0.2), mw * 0.6, mw * 0.85, fill=ink)
    elif kind == "smirk":
        cv.bezier((x - mw * 0.6 * f, y + mw * 0.05), (x + mw * 0.2 * f, y + mw * 0.25), (x + mw * 0.9 * f, y - mw * 0.35), ink, ew * 0.8)
    elif kind == "wavy":
        pts = [(x - mw + i * mw / 4, y + (mw * 0.15 if i % 2 else -mw * 0.15)) for i in range(9)]
        cv.line(pts, ink, ew * 0.7)
    elif kind == "teeth":
        cv.rect(x - mw, y - mw * 0.35, x + mw, y + mw * 0.35, fill=(255, 255, 255), outline=ink, width=ew * 0.6)
        cv.line([(x - mw, y), (x + mw, y)], ink, ew * 0.4)
    else:
        raise ValueError(f"unknown mouth kind {kind!r}")


def _extra(cv: Canvas, kind: str, hc: Vec, hr: float, f: int, look: Look, scale: float = 1.0,
           eyes: Sequence[Vec] | None = None) -> None:
    s = scale
    if kind == "tears":
        blue: Color = (70, 150, 240)
        anchors = list(eyes) if eyes else [(hc[0] + sg * hr * 0.4, hc[1]) for sg in (-1, 1)]
        for ex, ey in anchors:
            x, y = ex, ey + hr * 0.1
            cv.poly([(x, y), (x - hr * 0.08 * s, y + hr * 0.35 * s), (x + hr * 0.08 * s, y + hr * 0.35 * s)], fill=blue)
            cv.circle((x, y + hr * 0.36 * s), hr * 0.08 * s, fill=blue)
    elif kind == "sweat":
        blue = (110, 190, 255)
        x, y = hc[0] - f * hr * 0.95, hc[1] - hr * 0.55
        cv.poly([(x, y - hr * 0.22 * s), (x - hr * 0.1 * s, y + hr * 0.05 * s), (x + hr * 0.1 * s, y + hr * 0.05 * s)],
                fill=blue, outline=look.color, width=hr * 0.03 * s)
        cv.circle((x, y + hr * 0.06 * s), hr * 0.1 * s, fill=blue)
    elif kind == "blush":
        pink: Color = (255, 120, 140, int(150 * min(1.0, s)))
        for sg in (-1, 1):
            cv.ellipse((hc[0] + sg * hr * 0.5, hc[1] + hr * 0.15), hr * 0.15 * s, hr * 0.08 * s, fill=pink)
    elif kind == "anger":
        red: Color = (220, 30, 40)
        x, y = hc[0] + f * hr * 0.75, hc[1] - hr * 0.8
        r = hr * 0.18 * s
        for ax, ay in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            cv.arc((x + ax * r, y + ay * r), r * 0.8, 0 if ax > 0 else 180, 90 if ax > 0 else 270, red, hr * 0.06 * s)
    else:
        raise ValueError(f"unknown face extra {kind!r}")


# ---------------------------------------------------------- head accessories (legacy)
def _dome(hc: Vec, hr: float, k: float = 1.04, a0: int = 198, a1: int = 342) -> list[Vec]:
    """Top cap of the head above a chord (stays above the eyes)."""
    return [(hc[0] + math.cos(math.radians(a)) * hr * k, hc[1] + math.sin(math.radians(a)) * hr * k)
            for a in range(a0, a1 + 1, 8)]


def _cap(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    dome = _dome(hc, hr)
    cv.poly(dome, fill=look.accent, outline=look.color, width=w * 0.45)
    y = dome[0][1]
    side = 1 - front
    tip = hc[0] + st.facing * hr * (0.55 + 0.75 * side)
    root = hc[0] + st.facing * hr * 0.2
    cv.poly([(root, y - hr * 0.04), (tip, y + hr * 0.06 * side), (tip, y + hr * (0.06 * side + 0.12)),
             (root, y + hr * 0.08)], fill=look.accent, outline=look.color, width=w * 0.45)


def _tophat(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    top = hc[1] - hr * 0.8
    cv.rect(hc[0] - hr * 1.15, top - hr * 0.12, hc[0] + hr * 1.15, top + hr * 0.08, fill=look.color)
    cv.rect(hc[0] - hr * 0.7, top - hr * 1.2, hc[0] + hr * 0.7, top, fill=look.color)
    cv.rect(hc[0] - hr * 0.7, top - hr * 0.35, hc[0] + hr * 0.7, top - hr * 0.15, fill=look.accent)


def _crown(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    gold: Color = (245, 190, 40)
    b = hc[1] - hr * 0.75
    x0, x1 = hc[0] - hr * 0.75, hc[0] + hr * 0.75
    pts = [(x0, b), (x0, b - hr * 0.6), (x0 + hr * 0.37, b - hr * 0.25), (hc[0], b - hr * 0.75),
           (x1 - hr * 0.37, b - hr * 0.25), (x1, b - hr * 0.6), (x1, b)]
    cv.poly(pts, fill=gold, outline=look.color, width=w * 0.4)


def _hair_spiky(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    for i, a in enumerate(range(200, 341, 28)):
        r0 = math.radians(a)
        base = (hc[0] + math.cos(r0) * hr, hc[1] + math.sin(r0) * hr)
        tip = (hc[0] + math.cos(r0) * hr * 1.55, hc[1] + math.sin(r0) * hr * 1.55 - hr * 0.1 * (i % 2))
        cv.line([base, tip], look.color, w * 0.9)


def _hair_long(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    back = -st.facing
    cv.arc(hc, hr * 1.08, 180, 360, look.color, w * 1.4)
    cv.bezier((hc[0] + back * hr * 0.9, hc[1] - hr * 0.2), (hc[0] + back * hr * 1.5 + st.sway * hr * 0.3, hc[1] + hr * 0.8),
              (hc[0] + back * hr * 1.0 + st.sway * hr * 0.5, hc[1] + hr * 1.6), look.color, w * 1.6)


def _bow(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    x, y = hc[0] - st.facing * hr * 0.55, hc[1] - hr * 0.95
    s = hr * 0.35
    cv.poly([(x, y), (x - s, y - s * 0.7), (x - s, y + s * 0.7)], fill=look.accent)
    cv.poly([(x, y), (x + s, y - s * 0.7), (x + s, y + s * 0.7)], fill=look.accent)
    cv.circle((x, y), s * 0.3, fill=look.accent)


def _glasses(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float, dark: bool = False) -> None:
    side = 1 - front
    cartoon = look.style == "cartoon"
    fx = hc[0] + st.facing * hr * 0.38 * side
    sep = hr * ((0.26 if cartoon else 0.36) * front + 0.2 * side)
    y = hc[1] - hr * (0.04 if cartoon else 0.12)
    r = hr * (0.19 if cartoon else 0.22)
    ink = WHITE if look.head == "solid" and not dark else look.color
    for x in (fx - sep, fx + sep):
        cv.circle((x, y), r, fill=look.color if dark else None, outline=ink, width=w * 0.45)
    cv.line([(fx - sep + r, y), (fx + sep - r, y)], ink, w * 0.4)


def _sunglasses(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    _glasses(cv, look, st, hc, hr, w, front, dark=True)


def _beard(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    pts = [(hc[0] + math.cos(math.radians(a)) * hr * 1.02, hc[1] + math.sin(math.radians(a)) * hr * 1.02) for a in range(10, 171, 15)]
    pts.append((hc[0], hc[1] + hr * 1.45))
    cv.poly(pts, fill=look.color)


def _mustache(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    fx = hc[0] + st.facing * hr * 0.38 * (1 - front)
    y = hc[1] + hr * 0.2
    cv.bezier((fx - hr * 0.35, y + hr * 0.08), (fx, y - hr * 0.12), (fx + hr * 0.35, y + hr * 0.08),
              WHITE if look.head == "solid" else look.color, w * 0.9)


def _headband(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    y = hc[1] - hr * 0.55
    half = math.sqrt(max(0.0, hr * hr - (y - hc[1]) ** 2))
    cv.line([(hc[0] - half, y), (hc[0] + half, y)], look.accent, w * 1.4)
    cv.line([(hc[0] - st.facing * half, y), (hc[0] - st.facing * (half + hr * 0.5), y + hr * 0.4)], look.accent, w)


def _helmet(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    dome = _dome(hc, hr, 1.1, 196, 344)
    cv.poly(dome, fill=look.accent, outline=look.color, width=w * 0.45)
    y = dome[0][1]
    cv.rect(hc[0] - hr * 1.25, y - hr * 0.02, hc[0] + hr * 1.25, y + hr * 0.1, fill=look.accent, outline=look.color,
            width=w * 0.45, radius=hr * 0.05)


def _hood(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    cv.arc(hc, hr * 1.18, 150, 390, look.accent, w * 1.8)


_HEAD_ACC = {
    "cap": _cap, "tophat": _tophat, "crown": _crown, "hair_spiky": _hair_spiky, "hair_long": _hair_long,
    "bow": _bow, "glasses": _glasses, "sunglasses": _sunglasses, "beard": _beard, "mustache": _mustache,
    "headband": _headband, "helmet": _helmet, "hood": _hood,
}


def face_texture(face: FaceState, size: int = 256, ink: Color = INK, skin: Color = WHITE,
                 facing: int = 1) -> Image.Image:
    """Front-view face decal for the 3D head: the image disc maps onto the head's front hemisphere."""
    cv = Canvas(size, size, ss=2, bg=skin)
    hr = size * 0.5
    st = FigureState(size / 2, size / 2, size, NEUTRAL, facing=facing, face=face)
    _face(cv, Look(color=ink), st, (size / 2, size / 2), hr * 0.92, 1.0, hr * 0.27)
    return cv.finish()

