"""stickfig: reusable stick-figure characters, poses, motions and props for Manim CE.

Put this file next to your scene file (Manim adds the scene's folder to sys.path):

    from manim import *
    from stickfig import *
    vertical_9_16()

    class Demo(Scene):
        def construct(self):
            pal = apply_mood(self, "warm")
            mom = mom_figure().move_to(DOWN)
            self.add(mom)
            wave(self, mom)
            walk(self, mom, RIGHT * 2)
            self.play(mom.change(pose="cheer", expression="laugh"))
"""

from copy import deepcopy

import numpy as np
from manim import (
    DOWN, LEFT, ORIGIN, PI, RIGHT, UP, Animation, Arc, Circle, CapStyleType, Dot,
    Ellipse, FadeIn, FadeOut, Line, Polygon, Rectangle, RoundedRectangle, Sector,
    Text, Triangle, VGroup, VMobject, angle_of_vector, config, rate_functions,
)

# ───────────────────────── Format & layout ─────────────────────────

FONT = "Sans"  # override with an installed font, e.g. stickfig.FONT = "Poppins"

# Area that stays visible under the TikTok / Shorts / Reels UI (frame is 9 x 16).
SAFE = dict(left=-3.9, right=3.0, top=6.3, bottom=-4.6)

MOODS = {
    "warm":  dict(bg="#FFF8F0", text="#5A4A4A", accent="#FFB347"),
    "happy": dict(bg="#FFF6D8", text="#4A3B2A", accent="#FF8C42"),
    "calm":  dict(bg="#EAF4FB", text="#2F4858", accent="#5BA7D6"),
    "sad":   dict(bg="#D9DEE6", text="#3D4452", accent="#7A8CA8"),
    "tense": dict(bg="#3B1F24", text="#FCE8E6", accent="#FF5A5F"),
    "night": dict(bg="#1E2340", text="#E8EAF6", accent="#FFD166"),
}

COLORS = dict(
    mom="#E84855", dad="#2E86AB", kid="#F18F01", baby="#5BA7D6", grandma="#8E6C8A",
    hair="#7B4A2D", heart="#E84855", tear="#4A90D9", ink="#222222",
)


def vertical_9_16(fps=30):
    """1080x1920 portrait (TikTok / Shorts / Reels). Call once at module level."""
    config.pixel_width = 1080
    config.pixel_height = 1920
    config.frame_width = 9
    config.frame_height = 16
    config.frame_rate = fps


def apply_mood(scene, mood="warm"):
    """Set the background for a mood and return its palette dict (bg, text, accent)."""
    pal = MOODS[mood]
    scene.camera.background_color = pal["bg"]
    return pal


def caption(text, color="#5A4A4A", size=34, y=None, bold=False, max_width=6.6):
    """Narration text placed in the safe area (top by default), auto-shrunk to fit."""
    t = Text(text, font=FONT, font_size=size, color=color,
             weight="BOLD" if bold else "NORMAL", line_spacing=1.2)
    if t.width > max_width:
        t.scale_to_fit_width(max_width)
    x = (SAFE["left"] + SAFE["right"]) / 2
    t.move_to([x, SAFE["top"] - 0.6 - t.height / 2 if y is None else y, 0])
    return t


# ───────────────────────── Poses ─────────────────────────
# Angles in degrees, measured from straight down. Positive = outward (away from the body
# toward that limb's side), 90 = horizontal, 180 = straight up, negative = across the body.
# "f" = front limb (the side the figure faces), "b" = back limb. Each limb: (upper, lower).

STAND = dict(lean=0, fa=(20, 15), ba=(20, 15), fl=(12, 12), bl=(12, 12))

POSES = {
    "stand":    {},
    "wave":     dict(fa=(110, 160)),
    "wave_b":   dict(fa=(110, 200)),
    "point":    dict(fa=(90, 90)),
    "point_up": dict(fa=(160, 175)),
    "cheer":    dict(fa=(125, 150), ba=(125, 150)),
    "surprised": dict(fa=(115, 140), ba=(115, 140), fl=(22, 22), bl=(22, 22)),
    "shrug":    dict(fa=(45, 130), ba=(45, 130)),
    "think":    dict(fa=(60, 203), ba=(25, -20)),
    "hips":     dict(fa=(50, -25), ba=(50, -25)),
    "carry":    dict(fa=(30, 95), ba=(-25, -95)),
    "hug":      dict(fa=(80, 100), ba=(-60, -100)),
    "sad":      dict(lean=12, fa=(6, 4), ba=(6, 4)),
    "sit":      dict(fa=(20, 80), ba=(-20, -80), fl=(90, 0), bl=(-90, 0)),
    "crouch":   dict(lean=15, fa=(35, 20), ba=(35, 20), fl=(50, -5), bl=(50, -5)),
    "jump":     dict(fa=(125, 150), ba=(125, 150), fl=(30, 5), bl=(30, 5)),
    "walk_a":   dict(fa=(-25, -15), ba=(-25, -40), fl=(25, 10), bl=(20, 40)),
    "walk_b":   dict(fa=(25, 40), ba=(25, 15), fl=(-20, -40), bl=(-25, -10)),
    "run_a":    dict(lean=14, fa=(-40, 50), ba=(-45, -100), fl=(45, -10), bl=(30, 80)),
    "run_b":    dict(lean=14, fa=(45, 100), ba=(40, -50), fl=(-30, -80), bl=(-45, 10)),
}

EXPRESSIONS = ("neutral", "happy", "laugh", "sad", "cry", "surprised", "angry",
               "sleep", "talk")

ACCESSORIES = ("bun", "hair_short", "hair_long", "hijab", "peci", "cap", "glasses",
               "bow", "tie", "mustache")


def _pose_dict(pose):
    p = dict(STAND)
    p.update(POSES[pose] if isinstance(pose, str) else pose)
    return p


def _vec(angle_deg, side):
    a = np.radians(angle_deg)
    return np.array([side * np.sin(a), -np.cos(a), 0.0])


def _lerp_pose(p0, p1, t):
    out = {}
    for k in STAND:
        a, b = p0[k], p1[k]
        if k == "lean":
            out[k] = a + (b - a) * t
        else:
            out[k] = tuple(x + (y - x) * t for x, y in zip(a, b))
    return out


# ───────────────────────── Figure ─────────────────────────

class StickFigure(VGroup):
    """A posable stick figure.

    color        line color of body and head outline
    accessories  any of ACCESSORIES, e.g. ["hijab"], ["peci", "mustache"], ["bun"]
    expression   any of EXPRESSIONS
    pose         a POSES name or a dict like {"fa": (90, 90)} merged over STAND
    facing       1 = faces right, -1 = faces left
    scale        overall size (1.0 ≈ 2.5 units tall)

    Instant change: fig.pose(...)      Animated change: self.play(fig.change(...))
    Normal Manim transforms (shift, move_to, scale, rotate, FadeIn, .animate) also work.
    """

    _MARK = 0.1  # size of the invisible marker that tracks position / scale / rotation

    def __init__(self, color=COLORS["mom"], accessories=(), expression="happy",
                 pose="stand", facing=1, scale=1.0, hair_color=COLORS["hair"],
                 hijab_color="#C06C84", face_fill="#FFF8F0", head_scale=1.0,
                 limb_scale=1.0, torso_scale=1.0, stroke=None, **kwargs):
        super().__init__(**kwargs)
        self.state = dict(
            color=color, accessories=tuple(accessories), expression=expression,
            pose=_pose_dict(pose), facing=1 if facing >= 0 else -1,
            hair_color=hair_color, hijab_color=hijab_color, face_fill=face_fill,
            head_scale=head_scale, limb_scale=limb_scale, torso_scale=torso_scale,
            stroke=stroke,
        )
        self._talk_open = None
        self._build(self.state, ORIGIN, scale, 0.0)

    # ---------- geometry (local frame: hip at origin, unit scale, facing right) ----------

    def _dims(self, st):
        hs, ls, ts = st["head_scale"], st["limb_scale"], st["torso_scale"]
        return dict(T=1.1 * ts, R=0.3 * hs, UA=0.42 * ls, LA=0.38 * ls,
                    TH=0.38 * ls, SH=0.38 * ls)

    def _skeleton(self, st):
        d = self._dims(st)
        p = st["pose"]
        up = _vec(180 - p["lean"], 1)  # torso direction, leaning forward
        neck = up * d["T"]
        shoulder = up * d["T"] * 0.85
        head = neck + up * d["R"]
        sk = dict(hip=np.zeros(3), neck=neck, shoulder=shoulder, head=head, R=d["R"])
        for key, side in (("fa", 1), ("ba", -1)):
            e = shoulder + _vec(p[key][0], side) * d["UA"]
            sk[key] = [shoulder, e, e + _vec(p[key][1], side) * d["LA"]]
        for key, side in (("fl", 1), ("bl", -1)):
            k = _vec(p[key][0], side) * d["TH"]
            sk[key] = [np.zeros(3), k, k + _vec(p[key][1], side) * d["SH"]]
        return sk

    def _foot_y(self, st):
        sk = self._skeleton(st)
        return min(sk["fl"][2][1], sk["bl"][2][1], sk["fl"][1][1], sk["bl"][1][1])

    def _frame(self):
        """(hip, scale, rotation) read from the marker, so any Manim transform is respected."""
        pts = self.submobjects[0].get_anchors()
        hip, top = pts[0], pts[1]
        v = top - hip
        return hip.copy(), np.linalg.norm(v) / self._MARK, angle_of_vector(v) - PI / 2

    def _to_world(self, mob, st, hip, s, rot):
        if st["facing"] < 0:
            mob.stretch(-1, 0, about_point=ORIGIN)
        mob.scale(s, about_point=ORIGIN)
        if abs(rot) > 1e-6:
            mob.rotate(rot, about_point=ORIGIN)
        mob.shift(hip)
        return mob

    # ---------- drawing ----------

    def _line(self, pts, color, width):
        m = VMobject(stroke_color=color, stroke_width=width)
        m.set_points_as_corners([np.array(p) for p in pts])
        m.set_cap_style(CapStyleType.ROUND)
        return m

    def _face(self, st, c, R, w):
        expr = "talk" if self._talk_open else st["expression"]
        ink = COLORS["ink"]
        ox = 0.15 * R
        el, er = c + [ox - 0.33 * R, 0.12 * R, 0], c + [ox + 0.33 * R, 0.12 * R, 0]
        mouth = c + [ox, -0.38 * R, 0]
        g = VGroup()

        def dot_eyes(r=0.09):
            g.add(Dot(el, radius=r * R, color=ink), Dot(er, radius=r * R, color=ink))

        def arc_eyes(start):
            for e in (el, er):
                g.add(Arc(radius=0.13 * R, start_angle=start, angle=PI, color=ink,
                          stroke_width=w * 0.5).move_to(e))

        if expr in ("laugh", "cry"):
            arc_eyes(0)
        elif expr == "sleep":
            for e in (el, er):
                g.add(Line(e + LEFT * 0.12 * R, e + RIGHT * 0.12 * R, color=ink,
                           stroke_width=w * 0.5))
        else:
            dot_eyes(0.13 if expr == "surprised" else 0.09)

        if expr == "happy":
            g.add(Arc(radius=0.3 * R, start_angle=-0.8 * PI, angle=0.6 * PI, color=ink,
                      stroke_width=w * 0.5).move_to(mouth))
        elif expr == "laugh":
            g.add(Sector(radius=0.3 * R, start_angle=PI, angle=PI, color=ink,
                         fill_opacity=1, stroke_width=0).move_to(mouth + UP * 0.05 * R))
        elif expr in ("sad", "angry"):
            g.add(Arc(radius=0.25 * R, start_angle=0.2 * PI, angle=0.6 * PI, color=ink,
                      stroke_width=w * 0.5).move_to(mouth + DOWN * 0.05 * R))
        elif expr in ("surprised", "cry", "talk"):
            rx = 0.13 if expr == "talk" else 0.16
            g.add(Ellipse(width=2 * rx * R, height=(0.2 if expr == "talk" else 0.3) * R,
                          color=ink, fill_opacity=1, stroke_width=0).move_to(mouth))
        else:  # neutral, sleep
            g.add(Line(mouth + LEFT * 0.13 * R, mouth + RIGHT * 0.13 * R, color=ink,
                       stroke_width=w * 0.5))

        if expr == "angry":
            for e, sgn in ((el, 1), (er, -1)):
                g.add(Line(e + [-0.14 * R, 0.28 * R + sgn * 0.06 * R, 0],
                           e + [0.14 * R, 0.28 * R - sgn * 0.06 * R, 0],
                           color=ink, stroke_width=w * 0.55))
        if expr == "sad":
            for e, sgn in ((el, -1), (er, 1)):
                g.add(Line(e + [-0.13 * R, 0.27 * R + sgn * 0.05 * R, 0],
                           e + [0.13 * R, 0.27 * R - sgn * 0.05 * R, 0],
                           color=ink, stroke_width=w * 0.45))
        if expr == "cry":
            for e in (el, er):
                g.add(Dot(e + DOWN * 0.28 * R, radius=0.07 * R, color=COLORS["tear"]))
        return g

    def _build(self, st, hip, s, rot):
        sk = self._skeleton(st)
        c, R = sk["head"], sk["R"]
        w = st["stroke"] or max(2.0, 5.0 * min(1.4, s) ** 0.6)
        col, hair, acc = st["color"], st["hair_color"], st["accessories"]

        marker = VMobject(stroke_opacity=0, fill_opacity=0, stroke_width=0)
        marker.set_points_as_corners([ORIGIN, UP * self._MARK, ORIGIN + RIGHT * self._MARK])

        back = VGroup()
        if "hijab" in acc:
            hc = st["hijab_color"]
            back.add(Polygon(c + [-1.2 * R, -0.1 * R, 0], c + [1.2 * R, -0.1 * R, 0],
                             c + [1.05 * R, -1.75 * R, 0], c + [-1.05 * R, -1.75 * R, 0],
                             color=hc, fill_color=hc, fill_opacity=1, stroke_width=0))
            back.add(Circle(radius=1.28 * R, color=hc, fill_color=hc, fill_opacity=1,
                            stroke_width=0).move_to(c + UP * 0.06 * R))
        if "hair_long" in acc:
            for sgn in (-1, 1):
                back.add(self._line([c + [sgn * 1.0 * R, 0.2 * R, 0],
                                     c + [sgn * 1.12 * R, -1.35 * R, 0]], hair, w * 1.3))

        body = VGroup(
            self._line(sk["bl"], col, w), self._line(sk["ba"], col, w),
            self._line([sk["hip"], sk["neck"]], col, w),
            self._line(sk["fl"], col, w), self._line(sk["fa"], col, w),
        )
        head = Circle(radius=R, color=col, stroke_width=w, fill_color=st["face_fill"],
                      fill_opacity=1 if st["face_fill"] else 0).move_to(c)
        face = self._face(st, c, R, w)

        front = VGroup()
        if "bun" in acc or "hair_short" in acc or "hair_long" in acc:
            front.add(Arc(radius=1.12 * R, start_angle=0.12 * PI, angle=0.76 * PI,
                          color=hair, stroke_width=w * 1.2, arc_center=c))
        if "bun" in acc:
            front.add(Circle(radius=0.33 * R, color=hair, stroke_width=w * 0.8,
                             fill_color=hair, fill_opacity=1).move_to(c + UP * 1.35 * R))
        if "peci" in acc:
            front.add(RoundedRectangle(width=1.7 * R, height=0.6 * R, corner_radius=0.08 * R,
                                       color=COLORS["ink"], fill_opacity=1, stroke_width=0)
                      .move_to(c + UP * 0.95 * R))
        if "cap" in acc:
            front.add(Sector(radius=1.08 * R, start_angle=0, angle=PI, color=col,
                             fill_opacity=1, stroke_width=0).move_to(c + UP * 0.55 * R))
            front.add(self._line([c + [0.2 * R, 0.25 * R, 0], c + [1.6 * R, 0.25 * R, 0]],
                                 col, w * 1.1))
        if "bow" in acc:
            b = c + [-0.7 * R, 0.9 * R, 0]
            for sgn in (-1, 1):
                front.add(Triangle(color="#FF6FA5", fill_opacity=1, stroke_width=0)
                          .scale(0.22 * R).rotate(sgn * PI / 2).move_to(b + [sgn * 0.18 * R, 0, 0]))
        if "glasses" in acc:
            ox = 0.15 * R
            for x in (-0.33, 0.33):
                front.add(Circle(radius=0.21 * R, color=COLORS["ink"], stroke_width=w * 0.45)
                          .move_to(c + [ox + x * R, 0.12 * R, 0]))
            front.add(Line(c + [ox - 0.12 * R, 0.14 * R, 0], c + [ox + 0.12 * R, 0.14 * R, 0],
                           color=COLORS["ink"], stroke_width=w * 0.45))
        if "mustache" in acc:
            front.add(Arc(radius=0.22 * R, start_angle=0.15 * PI, angle=0.7 * PI,
                          color=COLORS["ink"], stroke_width=w * 0.7)
                      .move_to(c + [0.15 * R, -0.2 * R, 0]))
        if "tie" in acc:
            n = sk["neck"]
            front.add(Polygon(n + [-0.07, -0.02, 0], n + [0.07, -0.02, 0], n + [0.05, -0.4, 0],
                              n + [0, -0.48, 0], n + [-0.05, -0.4, 0], color="#C0392B",
                              fill_opacity=1, stroke_width=0))

        parts = [marker, back, body, head, face, front]
        for m in parts:
            self._to_world(m, st, hip, s, rot)
        # Cairo keeps drawing the family captured when an animation began, so blank the
        # old parts instead of only detaching them.
        for old in self.get_family()[1:]:
            old.clear_points()
        self.remove(*self.submobjects)
        self.add(*parts)
        return self

    def _rebuild(self):
        hip, s, rot = self._frame()
        return self._build(self.state, hip, s, rot)

    def _target(self, pose=None, expression=None, facing=None, keep_feet=True, **style):
        """Return (new_state, new_hip) for a change, keeping the feet on the ground."""
        hip, s, rot = self._frame()
        st = deepcopy(self.state)
        if pose is not None:
            st["pose"] = _pose_dict(pose)
        if expression is not None:
            st["expression"] = expression
        if facing is not None:
            st["facing"] = 1 if facing >= 0 else -1
        for k, v in style.items():
            st[k] = tuple(v) if k == "accessories" else v
        if keep_feet and abs(rot) < 1e-3:
            hip = hip + UP * (self._foot_y(self.state) - self._foot_y(st)) * s
        return st, hip

    # ---------- public API ----------

    def pose(self, pose=None, expression=None, facing=None, keep_feet=True, **style):
        """Change pose / expression / facing / style instantly. Returns self."""
        st, hip = self._target(pose, expression, facing, keep_feet, **style)
        _, s, rot = self._frame()
        self.state = st
        return self._build(st, hip, s, rot)

    def change(self, pose=None, expression=None, facing=None, shift=None, keep_feet=True,
               **anim_kwargs):
        """Animation that bends the joints into a new pose (use inside self.play)."""
        return FigureChange(self, pose=pose, expression=expression, facing=facing,
                            shift=shift, keep_feet=keep_feet, **anim_kwargs)

    def scale_factor(self):
        return self._frame()[1]

    def _world(self, p):
        hip, s, rot = self._frame()
        m = VMobject().set_points_as_corners([np.array(p), np.array(p) + RIGHT * 1e-3])
        return self._to_world(m, self.state, hip, s, rot).get_anchors()[0]

    def head_center(self):
        return self._world(self._skeleton(self.state)["head"])

    def head_top(self):
        sk = self._skeleton(self.state)
        return self._world(sk["head"] + UP * sk["R"])

    def hand(self, which="front"):
        return self._world(self._skeleton(self.state)["fa" if which == "front" else "ba"][2])

    def carry_point(self):
        """Where a carried baby / object should go (between both hands)."""
        return (self.hand("front") + self.hand("back")) / 2 + UP * 0.12 * self.scale_factor()

    def feet_y(self):
        return min(self.body[0].get_bottom()[1], self.body[3].get_bottom()[1])

    @property
    def body(self):
        return self.submobjects[2]

    def stand_on(self, y):
        """Move vertically so the lowest foot touches y."""
        return self.shift(UP * (y - self.feet_y()))


class FigureChange(Animation):
    """Interpolates joint angles (not points), so limbs swing instead of shrinking."""

    def __init__(self, fig, pose=None, expression=None, facing=None, shift=None,
                 keep_feet=True, **kwargs):
        self._args = dict(pose=pose, expression=expression, facing=facing, keep_feet=keep_feet)
        self._shift = np.zeros(3) if shift is None else np.array(shift, dtype=float)
        kwargs.setdefault("suspend_mobject_updating", False)  # keep start_talk() flapping
        super().__init__(fig, **kwargs)

    def begin(self):
        fig = self.mobject
        self._s0 = deepcopy(fig.state)
        self._h0, self._scale, self._rot = fig._frame()
        self._s1, h1 = fig._target(**self._args)
        self._h1 = h1 + self._shift
        super().begin()

    def get_all_mobjects_to_update(self):
        # The scene already ticks the figure; ticking the starting copy too would
        # advance the shared start_talk() clock twice.
        return []

    def interpolate_mobject(self, alpha):
        t = self.rate_func(alpha)
        st = deepcopy(self._s1 if t >= 0.5 else self._s0)
        st["pose"] = _lerp_pose(self._s0["pose"], self._s1["pose"], t)
        fig = self.mobject
        fig.state = st
        fig._build(st, self._h0 + (self._h1 - self._h0) * t, self._scale, self._rot)


# ───────────────────────── Character presets ─────────────────────────

def mom_figure(scale=1.0, **kw):
    kw.setdefault("accessories", ["bun"])
    kw.setdefault("color", COLORS["mom"])
    return StickFigure(scale=scale, **kw)


def mom_hijab_figure(scale=1.0, **kw):
    kw.setdefault("accessories", ["hijab"])
    kw.setdefault("color", COLORS["mom"])
    return StickFigure(scale=scale, **kw)


def dad_figure(scale=1.05, **kw):
    kw.setdefault("accessories", ["hair_short"])
    kw.setdefault("color", COLORS["dad"])
    return StickFigure(scale=scale, **kw)


def kid_figure(scale=0.7, **kw):
    kw.setdefault("accessories", ["hair_short"])
    kw.setdefault("head_scale", 1.2)
    kw.setdefault("color", COLORS["kid"])
    return StickFigure(scale=scale, **kw)


def baby_figure(scale=0.45, **kw):
    kw.setdefault("head_scale", 1.5)
    kw.setdefault("limb_scale", 0.75)
    kw.setdefault("torso_scale", 0.6)
    kw.setdefault("pose", dict(fa=(120, 140), ba=(120, 140), fl=(25, 10), bl=(25, 10)))
    kw.setdefault("color", COLORS["baby"])
    return StickFigure(scale=scale, **kw)


def grandma_figure(scale=0.95, **kw):
    kw.setdefault("accessories", ["hijab", "glasses"])
    kw.setdefault("hijab_color", "#9B8AA6")
    kw.setdefault("pose", "sad")
    kw.setdefault("expression", "happy")
    kw.setdefault("color", COLORS["grandma"])
    return StickFigure(scale=scale, **kw)


# ───────────────────────── Motions (call with the scene) ─────────────────────────

def wave(scene, fig, times=2, speed=0.22):
    base = deepcopy(fig.state["pose"])
    scene.play(fig.change(pose="wave"), run_time=0.3)
    for _ in range(times):
        scene.play(fig.change(pose="wave_b"), run_time=speed)
        scene.play(fig.change(pose="wave"), run_time=speed)
    scene.play(fig.change(pose=base), run_time=0.3)


def walk(scene, fig, shift, step_time=0.28, run=False):
    """Walk (or run) by `shift`, turning to face the direction of travel."""
    shift = np.array(shift, dtype=float)
    if abs(shift[0]) > 1e-6:
        fig.pose(facing=1 if shift[0] > 0 else -1)
    stride = (0.85 if run else 0.5) * fig.scale_factor()
    steps = max(2, int(round(np.linalg.norm(shift) / stride)))
    a, b = ("run_a", "run_b") if run else ("walk_a", "walk_b")
    for i in range(steps):
        scene.play(fig.change(pose=a if i % 2 == 0 else b, shift=shift / steps),
                   run_time=step_time * (0.75 if run else 1), rate_func=rate_functions.linear)
    scene.play(fig.change(pose="stand"), run_time=0.2)


def jump(scene, fig, height=1.0, times=1):
    base = deepcopy(fig.state["pose"])
    h = UP * height * fig.scale_factor()
    for _ in range(times):
        scene.play(fig.change(pose="crouch"), run_time=0.15)
        scene.play(fig.change(pose="jump", shift=h), run_time=0.3,
                   rate_func=rate_functions.ease_out_quad)
        scene.play(fig.change(pose="stand", shift=-h), run_time=0.28,
                   rate_func=rate_functions.ease_in_quad)
        scene.play(fig.change(pose="crouch"), run_time=0.1)
    scene.play(fig.change(pose=base), run_time=0.15)


def start_talk(fig, interval=0.13):
    """Mouth flaps until stop_talk(fig); works while other animations play."""
    clock = {"t": 0.0}

    def flap(mob, dt):
        clock["t"] += dt
        is_open = int(clock["t"] / interval) % 2 == 0
        if is_open != mob._talk_open:
            mob._talk_open = is_open
            mob._rebuild()

    fig._talk_updater = flap
    fig.add_updater(flap)


def stop_talk(fig):
    if getattr(fig, "_talk_updater", None):
        fig.remove_updater(fig._talk_updater)
        fig._talk_updater = None
    fig._talk_open = None
    fig._rebuild()


def talk(scene, fig, duration=1.5):
    start_talk(fig)
    scene.wait(duration)
    stop_talk(fig)


def tremble(scene, fig, duration=0.8, amount=0.06):
    scene.play(fig.animate.shift(RIGHT * amount), run_time=duration,
               rate_func=lambda t: rate_functions.wiggle(t, int(duration * 12)))


def cry(scene, fig, duration=1.5, drops=3):
    """Switch to crying and let tears fall from both eyes."""
    old = fig.state["expression"]
    fig.pose(expression="cry")
    c = fig.head_center()
    R = 0.3 * fig.state["head_scale"] * fig.scale_factor()
    f = fig.state["facing"]
    eyes = [c + [f * (0.15 - 0.33) * R, -0.1 * R, 0], c + [f * (0.15 + 0.33) * R, -0.1 * R, 0]]
    for _ in range(drops):
        tears = VGroup(*[Dot(e, radius=0.06 * R, color=COLORS["tear"]) for e in eyes])
        scene.add(tears)
        scene.play(tears.animate.shift(DOWN * 1.2 * R).set_opacity(0),
                   run_time=duration / drops)
        scene.remove(tears)
    fig.pose(expression=old)


def float_hearts(scene, n=8, y_from=-3.0, rise=5.0, spread=3.0, run_time=2.0, seed=1):
    rng = np.random.default_rng(seed)
    hearts = VGroup(*[heart([rng.uniform(-spread, spread), y_from, 0],
                            rng.uniform(0.4, 0.9)) for _ in range(n)])
    scene.play(FadeIn(hearts), run_time=0.4)
    scene.play(hearts.animate.shift(UP * rise), run_time=run_time)
    scene.play(FadeOut(hearts), run_time=0.4)


# ───────────────────────── Props ─────────────────────────

def heart(pos=ORIGIN, s=1.0, color=COLORS["heart"]):
    lft = Circle(radius=0.13 * s, color=color, fill_opacity=1, stroke_width=0).shift([-0.1 * s, 0.06 * s, 0])
    rgt = Circle(radius=0.13 * s, color=color, fill_opacity=1, stroke_width=0).shift([0.1 * s, 0.06 * s, 0])
    tri = Polygon([-0.23 * s, 0.07 * s, 0], [0.23 * s, 0.07 * s, 0], [0, -0.28 * s, 0],
                  color=color, fill_opacity=1, stroke_width=0)
    return VGroup(lft, rgt, tri).move_to(pos)


def speech_bubble(text, fig=None, size=26, color="#222222", fill="#FFFFFF", max_width=4.5):
    """Rounded speech bubble; if `fig` is given it sits above the head, tail to the mouth."""
    t = Text(text, font=FONT, font_size=size, color=color, line_spacing=1.1)
    if t.width > max_width:
        t.scale_to_fit_width(max_width)
    box = RoundedRectangle(width=t.width + 0.5, height=t.height + 0.4, corner_radius=0.2,
                           color=color, stroke_width=3, fill_color=fill, fill_opacity=1)
    tail = Polygon([-0.15, 0, 0], [0.15, 0, 0], [-0.25, -0.35, 0], color=color,
                   stroke_width=3, fill_color=fill, fill_opacity=1)
    tail.next_to(box, DOWN, buff=-0.03).shift(LEFT * box.width * 0.2)
    g = VGroup(tail, box, t.move_to(box))
    if fig is not None:
        g.next_to(fig.head_top(), UP, buff=0.25).shift(RIGHT * 0.4 * fig.state["facing"])
        g.shift(RIGHT * min(0, SAFE["right"] - g.get_right()[0]))
        g.shift(RIGHT * max(0, SAFE["left"] - g.get_left()[0]))
    return g


def thought_bubble(text, fig=None, size=24, color="#222222", fill="#FFFFFF"):
    t = Text(text, font=FONT, font_size=size, color=color)
    cloud = Ellipse(width=t.width + 0.9, height=t.height + 0.7, color=color, stroke_width=3,
                    fill_color=fill, fill_opacity=1)
    dots = VGroup(*[Circle(radius=r, color=color, stroke_width=3, fill_color=fill,
                           fill_opacity=1) for r in (0.12, 0.08)])
    dots[0].next_to(cloud, DOWN, buff=0.08).shift(LEFT * 0.3)
    dots[1].next_to(dots[0], DOWN + LEFT, buff=0.05)
    g = VGroup(dots, cloud, t.move_to(cloud))
    if fig is not None:
        g.next_to(fig.head_top(), UP, buff=0.2).shift(RIGHT * 0.5 * fig.state["facing"])
    return g


def emote(symbol, fig, color="#FFB347", size=48):
    """Symbol above the head: "?", "!", "...", "zzz", "sweat" or "anger"."""
    top = fig.head_top()
    s = fig.scale_factor()
    if symbol == "sweat":
        drop = VGroup(Circle(radius=0.08 * s, color="#4A90D9", fill_opacity=1, stroke_width=0),
                      Triangle(color="#4A90D9", fill_opacity=1, stroke_width=0).scale(0.09 * s))
        drop[1].next_to(drop[0], UP, buff=-0.05 * s)
        return drop.move_to(top + [0.4 * s * fig.state["facing"], -0.15 * s, 0])
    if symbol == "anger":
        g = VGroup(*[Line(ORIGIN, RIGHT * 0.18 * s, color="#E84855", stroke_width=5)
                     .rotate(a, about_point=ORIGIN) for a in (0, PI / 2, PI, 3 * PI / 2)])
        return g.move_to(top + [0.35 * s * fig.state["facing"], 0.1 * s, 0])
    t = Text(symbol, font=FONT, font_size=size, color=color, weight="BOLD")
    return t.next_to(top, UP, buff=0.15)


def ground(y=-3.0, color="#C9B79C", width=9.0):
    return Line([-width / 2, y, 0], [width / 2, y, 0], color=color, stroke_width=4)


def bottle(s=1.0):
    body = RoundedRectangle(width=0.25 * s, height=0.5 * s, corner_radius=0.08 * s,
                            color="#9DB4C0", fill_color=WHITE_, fill_opacity=0.95, stroke_width=3)
    nip = Triangle(color="#FFB347", fill_opacity=1, stroke_width=0).scale(0.08 * s)
    nip.next_to(body, UP, buff=0)
    return VGroup(body, nip)


WHITE_ = "#FFFFFF"


def phone(s=1.0, color="#333333"):
    body = RoundedRectangle(width=0.32 * s, height=0.58 * s, corner_radius=0.06 * s,
                            color=color, fill_color=color, fill_opacity=1, stroke_width=2)
    screen = Rectangle(width=0.25 * s, height=0.44 * s, color="#7FC8F8", fill_opacity=1,
                       stroke_width=0)
    return VGroup(body, screen.move_to(body))


def house(s=1.0, wall="#F4D35E", roof="#EE964B"):
    w = Rectangle(width=2.0 * s, height=1.5 * s, color="#5A4A4A", fill_color=wall,
                  fill_opacity=1, stroke_width=4)
    r = Polygon([-1.25 * s, 0, 0], [1.25 * s, 0, 0], [0, 1.0 * s, 0], color="#5A4A4A",
                fill_color=roof, fill_opacity=1, stroke_width=4).next_to(w, UP, buff=0)
    d = Rectangle(width=0.5 * s, height=0.8 * s, color="#5A4A4A", fill_color="#8D6346",
                  fill_opacity=1, stroke_width=3).align_to(w, DOWN)
    return VGroup(w, r, d)


def tree(s=1.0):
    trunk = Rectangle(width=0.3 * s, height=1.2 * s, color="#7B4A2D", fill_opacity=1,
                      stroke_width=0)
    crown = Circle(radius=0.8 * s, color="#5FAD56", fill_opacity=1, stroke_width=0)
    crown.next_to(trunk, UP, buff=-0.3 * s)
    return VGroup(trunk, crown)


def sun(s=1.0, color="#FFD166"):
    core = Circle(radius=0.5 * s, color=color, fill_opacity=1, stroke_width=0)
    rays = VGroup(*[Line(UP * 0.65 * s, UP * 0.9 * s, color=color, stroke_width=5)
                    .rotate(i * PI / 4, about_point=ORIGIN) for i in range(8)])
    return VGroup(rays, core)


def cloud(s=1.0, color="#FFFFFF"):
    return VGroup(*[Circle(radius=r * s, color=color, fill_opacity=1, stroke_width=0)
                    .shift([x * s, y * s, 0])
                    for r, x, y in ((0.4, 0, 0.1), (0.3, -0.45, -0.05), (0.32, 0.45, -0.05))])


def table(s=1.0, color="#8D6346"):
    top = Rectangle(width=1.8 * s, height=0.12 * s, color=color, fill_opacity=1, stroke_width=0)
    legs = VGroup(*[Rectangle(width=0.1 * s, height=0.8 * s, color=color, fill_opacity=1,
                              stroke_width=0).next_to(top, DOWN, buff=0).shift(RIGHT * x * s)
                    for x in (-0.75, 0.75)])
    return VGroup(top, legs)


def chair(s=1.0, color="#8D6346"):
    seat = Rectangle(width=0.7 * s, height=0.1 * s, color=color, fill_opacity=1, stroke_width=0)
    back = Rectangle(width=0.1 * s, height=0.8 * s, color=color, fill_opacity=1, stroke_width=0)
    back.next_to(seat, UP, buff=0).align_to(seat, LEFT)
    legs = VGroup(*[Rectangle(width=0.08 * s, height=0.55 * s, color=color, fill_opacity=1,
                              stroke_width=0).next_to(seat, DOWN, buff=0).shift(RIGHT * x * s)
                    for x in (-0.3, 0.3)])
    return VGroup(seat, back, legs)


def sit_on(fig, chair_mob):
    """Pose `fig` sitting with its hip on the chair seat (fig faces away from the backrest)."""
    fig.pose(pose="sit", keep_feet=False)
    hip = fig._frame()[0]
    seat = chair_mob[0]
    return fig.shift(seat.get_top() - hip + LEFT * 0.1 * fig.scale_factor() * fig.state["facing"])


__all__ = [n for n in dir() if not n.startswith("_") and n not in (
    "deepcopy", "np", "DOWN", "LEFT", "ORIGIN", "PI", "RIGHT", "UP", "Animation", "Arc",
    "Circle", "CapStyleType", "Dot", "Ellipse", "FadeIn", "FadeOut", "Line", "Polygon",
    "Rectangle", "RoundedRectangle", "Sector", "Text", "Triangle", "VGroup", "VMobject",
    "angle_of_vector", "config", "rate_functions", "WHITE_")]
