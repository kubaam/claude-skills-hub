"""Stick-figure renderer: body, head, expressive face, clothing and accessories."""

from __future__ import annotations

from dataclasses import dataclass, field
import math

from PIL import Image

from .draw import Canvas, Color, Vec, hex_color, mix
from .rig import NEUTRAL, Pose, Proportions, Solved, solve

INK: Color = (20, 20, 24)
WHITE: Color = (255, 255, 255)
PLUM: Color = (36, 23, 38)  # cartoon-style character ink
STYLES: tuple[str, ...] = ("stick", "cartoon")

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
    style: str = "stick"             # stick | cartoon (bean head + outfit blob, plum ink, dot hands, no feet)
    seed: int = 0                    # per-character wobble of the hand-drawn head outline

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
        )


@dataclass
class FaceState:
    expr: str = "neutral"
    look_x: float = 0.0   # -1..1 gaze
    look_y: float = 0.0
    blink: float = 0.0    # 0 open .. 1 closed
    mouth: float = 0.0    # 0 closed .. 1 wide open (lip-sync)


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


def _draw_body(cv: Canvas, look: Look, st: FigureState, sol: Solved,
               color_override: Color | None = None, offset: Vec = (0.0, 0.0)) -> None:
    P = {k: (_w(v, st)[0] + offset[0], _w(v, st)[1] + offset[1]) for k, v in sol.pts.items()}
    if look.style == "cartoon":
        # in front view limbs hang from the shoulders/hips of the outfit blob, not from the spine
        fv = max(0.0, min(1.0, st.pose.get("front", 0.0)))
        for side, sgn in (("f", 1.0), ("b", -1.0)):
            for joints, half in (((f"elbow_{side}", f"hand_{side}"), sol.head_r * st.height * 0.62),
                                 ((f"knee_{side}", f"foot_{side}"), sol.head_r * st.height * 0.3)):
                dx = sgn * st.facing * fv * half
                for j in joints:
                    P[j] = (P[j][0] + dx, P[j][1])
            P[f"shoulder_{side}"] = (P["chest"][0] + sgn * st.facing * fv * sol.head_r * st.height * 0.62, P["chest"][1])
            P[f"hipj_{side}"] = (P["hip"][0] + sgn * st.facing * fv * sol.head_r * st.height * 0.3, P["hip"][1])
    ink = _alpha(color_override or look.color, st.alpha)
    w = look.thickness * st.height
    legc = _alpha(color_override or look.pants or look.color, st.alpha)
    hr = sol.head_r * st.height
    front = st.pose.get("front", 0.0)

    def limb(a: str, b: str, c: str, col: Color) -> None:
        if look.style == "cartoon":
            a = {"chest": f"shoulder_{b[-1]}", "hip": f"hipj_{b[-1]}"}.get(a, a)
        cv.line([P[a], P[b], P[c]], col, w)

    # back limbs slightly darker when there is no shirt colour, for depth in side view
    back = mix(ink, (90, 90, 100), 0.18 * (1 - front)) if color_override is None else ink
    if "cape" in look.accessories and color_override is None:
        _cape(cv, look, st, P, w)
    if "backpack" in look.accessories and color_override is None:
        _backpack(cv, look, st, P, w)
    limb("chest", "elbow_b", "hand_b", back)
    limb("hip", "knee_b", "foot_b", back if look.pants is None else legc)
    if look.feet:
        _foot(cv, P["knee_b"], P["foot_b"], st, w, back if look.pants is None else legc)
    # torso
    if look.style == "cartoon":
        _outfit_blob(cv, look, st, P, hr, color_override)
    else:
        cv.line([P["hip"], P["chest"], P["neck"]], ink, w)
    if look.shirt is not None and color_override is None and look.style != "cartoon":
        _shirt(cv, look, st, P, w)
    if "skirt" in look.accessories and color_override is None:
        _skirt(cv, look, st, P, w)
    limb("hip", "knee_f", "foot_f", legc)
    if look.feet:
        _foot(cv, P["knee_f"], P["foot_f"], st, w, legc)
    if "tie" in look.accessories and color_override is None:
        _tie(cv, look, st, P, w)
    if "scarf" in look.accessories and color_override is None:
        _scarf(cv, look, st, P, w)
    # head
    hc = P["head"]
    if look.style == "cartoon":
        _bean_head(cv, look, st, hc, hr, ink, color_override is not None)
    elif look.head == "solid" or color_override is not None:
        cv.circle(hc, hr + w * 0.5, fill=ink)
    else:
        cv.circle(hc, hr, fill=_alpha(look.head_fill, st.alpha), outline=ink, width=w)
    if color_override is None:
        _face(cv, look, st, hc, hr, front, w)
        for acc in look.accessories:
            fn = _HEAD_ACC.get(acc)
            if fn is not None:
                fn(cv, look, st, hc, hr, w, front)
    limb("chest", "elbow_f", "hand_f", ink)
    if look.hands:
        hand_r = w * (1.7 if look.style == "cartoon" else 0.85)
        cv.circle(P["hand_f"], hand_r, fill=ink)
        cv.circle(P["hand_b"], hand_r, fill=back)


def _bean(c: Vec, rx: float, ry: float, seed: int, wobble: float = 0.015) -> list[Vec]:
    """Hand-drawn bean: pointier crown, narrower chin, slight deterministic wobble."""
    pts: list[Vec] = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        sa, ca = math.sin(a), math.cos(a)
        r = 1 + wobble * math.sin(5 * a + seed * 1.7) + wobble * 0.6 * math.sin(3 * a + seed)
        x = ca * rx * r * (1 - 0.09 * max(0.0, sa))
        y = sa * ry * r * (1.05 if sa < 0 else 0.97)
        pts.append((c[0] + x, c[1] + y))
    return pts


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
    pts = [top, (top[0] + s * 0.018, top[1] + s * 0.03), (top[0], top[1] + s * 0.12), (top[0] - s * 0.018, top[1] + s * 0.03)]
    cv.poly(pts, fill=look.accent)


def _scarf(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    n = P["neck"]
    s = st.height
    cv.line([(n[0] - s * 0.04, n[1] + s * 0.01), (n[0] + s * 0.04, n[1] + s * 0.01)], look.accent, w * 1.6)
    cv.line([(n[0] - s * 0.02 * st.facing, n[1] + s * 0.01), (n[0] - s * 0.07 * st.facing, n[1] + s * 0.08)], look.accent, w * 1.2)


def _cape(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    n, h = P["neck"], P["hip"]
    s = st.height
    back = -st.facing
    pts = [(n[0] - s * 0.03, n[1]), (n[0] + s * 0.03, n[1]),
           (h[0] + back * s * 0.16, h[1] + s * 0.12), (h[0] + back * s * 0.02, h[1] + s * 0.16)]
    cv.poly(pts, fill=look.accent)


def _backpack(cv: Canvas, look: Look, st: FigureState, P: dict[str, Vec], w: float) -> None:
    c, h = P["chest"], P["hip"]
    s = st.height
    back = -st.facing
    mx, my = (c[0] + h[0]) / 2 + back * s * 0.05, (c[1] + h[1]) / 2 - s * 0.02
    cv.rect(mx - s * 0.045, my - s * 0.08, mx + s * 0.045, my + s * 0.08, fill=look.accent,
            outline=look.color, width=w * 0.5, radius=s * 0.02)


# ---------------------------------------------------------------- face
def _face(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, front: float, w: float) -> None:
    try:
        spec = EXPRESSIONS[st.face.expr]
    except KeyError as exc:
        raise ValueError(f"unknown expression {st.face.expr!r}; known: {', '.join(sorted(EXPRESSIONS))}") from exc
    ink: Color = WHITE if look.head == "solid" else look.color
    f = st.facing
    side = 1 - front
    # face centre shifts toward facing direction in profile
    fx = hc[0] + f * hr * (0.38 * side) + st.face.look_x * hr * 0.12
    fy = hc[1] + st.face.look_y * hr * 0.1
    sep = hr * (0.36 * front + 0.2 * side)
    eye_y = fy - hr * 0.12
    eyes = str(spec["eyes"])
    blink = st.face.blink if eyes in ("dot", "wide", "half", "look_up") else 0.0
    ew = max(w * 0.55, hr * 0.06)
    pos = [(fx - sep, eye_y), (fx + sep, eye_y)] if front > 0.25 else [(fx - sep * 0.3, eye_y), (fx + sep * 0.9, eye_y)]
    for ex, ey in pos:
        _eye(cv, eyes, ex, ey, hr, ink, ew, blink, f)
    brow = float(spec["brow"])  # type: ignore[arg-type]
    if brow:
        bl = hr * 0.17
        drop = math.tan(math.radians(brow)) * bl  # + pushes the inner end down (angry)
        for i, (ex, ey) in enumerate(pos):
            by = ey - hr * 0.25
            inner = 1 if i == 0 else -1  # left eye's inner end is its right end
            cv.line([(ex - bl, by - drop * inner), (ex + bl, by + drop * inner)], ink, ew * 0.8)
    _mouth(cv, str(spec["mouth"]), fx + f * hr * 0.05 * side, fy + hr * 0.32, hr, ink, ew, st.face.mouth, f)
    for ex_name in spec.get("extras", ()):  # type: ignore[union-attr]
        _extra(cv, str(ex_name), hc, hr, f, look)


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


def _extra(cv: Canvas, kind: str, hc: Vec, hr: float, f: int, look: Look) -> None:
    if kind == "tears":
        blue: Color = (70, 150, 240)
        for s in (-1, 1):
            x = hc[0] + s * hr * 0.4
            cv.poly([(x, hc[1]), (x - hr * 0.08, hc[1] + hr * 0.35), (x + hr * 0.08, hc[1] + hr * 0.35)], fill=blue)
            cv.circle((x, hc[1] + hr * 0.36), hr * 0.08, fill=blue)
    elif kind == "sweat":
        blue = (110, 190, 255)
        x, y = hc[0] - f * hr * 0.95, hc[1] - hr * 0.55
        cv.poly([(x, y - hr * 0.22), (x - hr * 0.1, y + hr * 0.05), (x + hr * 0.1, y + hr * 0.05)], fill=blue)
        cv.circle((x, y + hr * 0.06), hr * 0.1, fill=blue)
    elif kind == "blush":
        pink: Color = (255, 120, 140, 150)
        for s in (-1, 1):
            cv.ellipse((hc[0] + s * hr * 0.5, hc[1] + hr * 0.15), hr * 0.15, hr * 0.08, fill=pink)
    elif kind == "anger":
        red: Color = (220, 30, 40)
        x, y = hc[0] + f * hr * 0.75, hc[1] - hr * 0.8
        s = hr * 0.18
        for ax, ay in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            cv.arc((x + ax * s, y + ay * s), s * 0.8, 0 if ax > 0 else 180, 90 if ax > 0 else 270, red, hr * 0.06)
    else:
        raise ValueError(f"unknown face extra {kind!r}")


# ---------------------------------------------------------- head accessories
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
    cv.bezier((hc[0] + back * hr * 0.9, hc[1] - hr * 0.2), (hc[0] + back * hr * 1.5, hc[1] + hr * 0.8),
              (hc[0] + back * hr * 1.0, hc[1] + hr * 1.6), look.color, w * 1.6)


def _bow(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float) -> None:
    x, y = hc[0] - st.facing * hr * 0.55, hc[1] - hr * 0.95
    s = hr * 0.35
    cv.poly([(x, y), (x - s, y - s * 0.7), (x - s, y + s * 0.7)], fill=look.accent)
    cv.poly([(x, y), (x + s, y - s * 0.7), (x + s, y + s * 0.7)], fill=look.accent)
    cv.circle((x, y), s * 0.3, fill=look.accent)


def _glasses(cv: Canvas, look: Look, st: FigureState, hc: Vec, hr: float, w: float, front: float, dark: bool = False) -> None:
    side = 1 - front
    fx = hc[0] + st.facing * hr * 0.38 * side
    sep = hr * (0.36 * front + 0.2 * side)
    y = hc[1] - hr * 0.12
    r = hr * 0.22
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
