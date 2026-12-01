"""Film spec validation and stick-figure pose math for the gp-hybrid engine.

Pure Python (no third-party imports) so both the CLI (system Python) and Blender's bundled Python import it.
Coordinates: Blender world units, x right, y depth (camera looks toward +y), z up. A figure is drawn in the
vertical plane y = figure.y, so it reads as a flat 2D drawing that lives inside the 3D scene.
"""
from __future__ import annotations

import math
import random
import re
import zlib
from dataclasses import dataclass, field
from typing import Any

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
SHAPES = ("cube", "sphere", "cylinder", "cone", "plane", "torus")
MODES = ("flat", "3d")
# Hero colours mirror config/hero_character.yaml; `hybrid.py` overwrites them from that file when it is present.
DEFAULT_PALETTE = {"skin": "#fae0c0", "hair": "#3e2a1e", "glasses": "#121014", "brows": "#302018", "outfit": "#cc282e"}

# Limb angles in degrees, measured from straight down; positive swings toward screen right.
# Each limb is (upper, bend): the lower segment's absolute angle is upper + bend.
Limb = tuple[float, float]
POSES: dict[str, dict[str, Any]] = {
    "stand": {"la": (-10, -5), "ra": (10, 5), "ll": (-6, 0), "rl": (6, 0), "lean": 0, "tilt": 0},
    "wave": {"la": (-10, -5), "ra": (150, 30), "ll": (-6, 0), "rl": (6, 0), "lean": 0, "tilt": 6},
    "point": {"la": (-10, -5), "ra": (92, 0), "ll": (-8, 0), "rl": (8, 0), "lean": 4, "tilt": 0},
    "cheer": {"la": (-155, -15), "ra": (155, 15), "ll": (-12, 0), "rl": (12, 0), "lean": 0, "tilt": 0},
    "shrug": {"la": (-30, -95), "ra": (30, 95), "ll": (-6, 0), "rl": (6, 0), "lean": 0, "tilt": -8},
    "think": {"la": (-10, -5), "ra": (25, 150), "ll": (-6, 0), "rl": (6, 0), "lean": -3, "tilt": 10},
    "surprised": {"la": (-125, -25), "ra": (125, 25), "ll": (-14, 0), "rl": (14, 0), "lean": -6, "tilt": 0},
    "sad": {"la": (-4, 0), "ra": (4, 0), "ll": (-4, 0), "rl": (4, 0), "lean": 8, "tilt": 14},
    "walk": {"cycle": "walk"},
    "run": {"cycle": "run"},
}
LIMBS = ("la", "ra", "ll", "rl")


class SpecError(ValueError):
    """Raised when a film spec is invalid; the message names the field path and the bad value."""


@dataclass(frozen=True)
class PoseKey:
    t: float
    pose: str


@dataclass(frozen=True)
class MoveKey:
    t: float
    x: float
    y: float


@dataclass(frozen=True)
class Grab:
    t0: float
    t1: float
    solid: str


@dataclass(frozen=True)
class Figure:
    id: str
    color: str
    height: float
    poses: tuple[PoseKey, ...]
    moves: tuple[MoveKey, ...]
    look: str = "stick"
    grabs: tuple[Grab, ...] = ()


@dataclass(frozen=True)
class Solid:
    id: str
    shape: str
    loc: tuple[float, float, float]
    scale: tuple[float, float, float]
    color: str
    t_in: float


@dataclass(frozen=True)
class Text:
    text: str
    t0: float
    t1: float
    loc: tuple[float, float, float]
    size: float
    color: str


@dataclass(frozen=True)
class CamKey:
    t: float
    loc: tuple[float, float, float]
    look: tuple[float, float, float]
    lens: float


@dataclass(frozen=True)
class Film:
    mode: str
    fps: int
    size: tuple[int, int]
    duration: float
    background: str
    ground: str | None
    ink: str
    line_width: float
    boil: float
    on_twos: bool
    lineart: bool
    ortho_scale: float
    camera: tuple[CamKey, ...]
    figures: tuple[Figure, ...]
    solids: tuple[Solid, ...]
    texts: tuple[Text, ...]
    audio: str | None
    narration: dict[str, str] | None
    palette: dict[str, str] = field(default_factory=dict)

    @property
    def frames(self) -> int:
        return max(1, round(self.duration * self.fps))


def _num(v: Any, path: str, lo: float = -1e6, hi: float = 1e6) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise SpecError(f"{path}: expected a number, got {v!r}")
    if not lo <= v <= hi:
        raise SpecError(f"{path}: {v} outside [{lo}, {hi}]")
    return float(v)


def _vec(v: Any, path: str, n: int = 3) -> tuple[float, ...]:
    if not isinstance(v, (list, tuple)) or len(v) != n:
        raise SpecError(f"{path}: expected {n} numbers, got {v!r}")
    return tuple(_num(x, f"{path}[{i}]") for i, x in enumerate(v))


def _color(v: Any, path: str) -> str:
    if not isinstance(v, str) or not HEX_RE.match(v):
        raise SpecError(f"{path}: expected '#rrggbb', got {v!r}")
    return v.lower()


def _sorted_t(items: list[Any], path: str) -> None:
    ts = [k.t for k in items]
    if ts != sorted(ts):
        raise SpecError(f"{path}: keys must be sorted by t, got {ts}")


def parse_film(raw: dict[str, Any], audio_seconds: float | None = None) -> Film:
    """Validate a raw JSON dict into a Film. `audio_seconds` fills a missing duration from the narration length."""
    if not isinstance(raw, dict):
        raise SpecError("spec: expected a JSON object")
    mode = raw.get("mode", "3d")
    if mode not in MODES:
        raise SpecError(f"mode: expected one of {MODES}, got {mode!r}")
    fps = int(_num(raw.get("fps", 30), "fps", 12, 60))
    size = _vec(raw.get("size", [1080, 1920]), "size", 2)
    w, h = int(size[0]), int(size[1])
    if w % 2 or h % 2 or not (64 <= w <= 4096 and 64 <= h <= 4096):
        raise SpecError(f"size: need even sides in [64, 4096], got {w}x{h}")
    if "duration" in raw:
        duration = _num(raw["duration"], "duration", 0.5, 3600)
    elif audio_seconds is not None:
        duration = round(audio_seconds + 0.6, 2)
    else:
        raise SpecError("duration: missing (give seconds, or narration/audio so it can be measured)")

    cams_raw = raw.get("camera") or [{"t": 0, "loc": [0, -12, 2.2], "look": [0, 0, 1.2], "lens": 40}]
    cams = [CamKey(_num(c.get("t", 0), f"camera[{i}].t", 0), _vec(c.get("loc"), f"camera[{i}].loc"),  # type: ignore[arg-type]
                   _vec(c.get("look", [0, 0, 1]), f"camera[{i}].look"),  # type: ignore[arg-type]
                   _num(c.get("lens", 40), f"camera[{i}].lens", 8, 300)) for i, c in enumerate(cams_raw)]
    _sorted_t(cams, "camera")

    figures: list[Figure] = []
    seen: set[str] = set()
    for i, f in enumerate(raw.get("figures", [])):
        p = f"figures[{i}]"
        fid = str(f.get("id") or f"fig{i}")
        if fid in seen:
            raise SpecError(f"{p}.id: duplicate {fid!r}")
        seen.add(fid)
        poses = [PoseKey(_num(k.get("t", 0), f"{p}.poses[{j}].t", 0), str(k.get("pose", "stand")))
                 for j, k in enumerate(f.get("poses") or [{"t": 0, "pose": "stand"}])]
        for j, k in enumerate(poses):
            if k.pose not in POSES:
                raise SpecError(f"{p}.poses[{j}].pose: unknown {k.pose!r}; known: {sorted(POSES)}")
        _sorted_t(poses, f"{p}.poses")
        start = f.get("at", [0, 0])
        moves = [MoveKey(_num(k.get("t", 0), f"{p}.moves[{j}].t", 0), _num(k.get("x", start[0]), f"{p}.moves[{j}].x"),
                         _num(k.get("y", start[1]), f"{p}.moves[{j}].y"))
                 for j, k in enumerate(f.get("moves") or [{"t": 0, "x": start[0], "y": start[1]}])]
        _sorted_t(moves, f"{p}.moves")
        look = f.get("look", "stick")
        if look not in ("stick", "hero"):
            raise SpecError(f"{p}.look: expected 'stick' or 'hero', got {look!r}")
        grabs = [Grab(_num(g.get("t0", 0), f"{p}.grabs[{j}].t0", 0), _num(g.get("t1", 1e5), f"{p}.grabs[{j}].t1", 0),
                      str(g.get("solid", ""))) for j, g in enumerate(f.get("grabs", []))]
        figures.append(Figure(fid, _color(f.get("color", raw.get("ink", "#161616")), f"{p}.color"),
                              _num(f.get("height", 1.8), f"{p}.height", 0.1, 50), tuple(poses), tuple(moves),
                              look, tuple(grabs)))

    solids: list[Solid] = []
    for i, s in enumerate(raw.get("solids", [])):
        p = f"solids[{i}]"
        if s.get("shape") not in SHAPES:
            raise SpecError(f"{p}.shape: expected one of {SHAPES}, got {s.get('shape')!r}")
        sc = s.get("scale", [1, 1, 1])
        sc = [sc, sc, sc] if isinstance(sc, (int, float)) else sc
        sid = str(s.get("id") or f"solid{i}")
        if sid in seen:
            raise SpecError(f"{p}.id: duplicate {sid!r}")
        seen.add(sid)
        solids.append(Solid(sid, s["shape"], _vec(s.get("loc", [0, 0, 0]), f"{p}.loc"), _vec(sc, f"{p}.scale"),  # type: ignore[arg-type]
                            _color(s.get("color", "#d9d2c3"), f"{p}.color"), _num(s.get("t_in", 0), f"{p}.t_in", 0)))

    texts: list[Text] = []
    for i, t in enumerate(raw.get("texts", [])):
        p = f"texts[{i}]"
        if not isinstance(t.get("text"), str) or not t["text"].strip():
            raise SpecError(f"{p}.text: expected non-empty string")
        t0 = _num(t.get("t0", 0), f"{p}.t0", 0)
        t1 = _num(t.get("t1", duration), f"{p}.t1", 0)
        if t1 <= t0:
            raise SpecError(f"{p}: t1 ({t1}) must be after t0 ({t0})")
        texts.append(Text(t["text"], t0, t1, _vec(t.get("loc", [0, -0.5, 3.2]), f"{p}.loc"),  # type: ignore[arg-type]
                          _num(t.get("size", 0.5), f"{p}.size", 0.01, 50), _color(t.get("color", "#161616"), f"{p}.color")))

    solid_ids = {s.id for s in solids}
    for fig in figures:
        for g in fig.grabs:
            if g.solid not in solid_ids:
                raise SpecError(f"figures[{fig.id}].grabs: unknown solid {g.solid!r}; known: {sorted(solid_ids)}")
            if g.t1 <= g.t0:
                raise SpecError(f"figures[{fig.id}].grabs: t1 must be after t0 for {g.solid!r}")

    palette = dict(DEFAULT_PALETTE)
    for k, v in (raw.get("palette") or {}).items():
        if k not in DEFAULT_PALETTE:
            raise SpecError(f"palette.{k}: unknown key; known: {sorted(DEFAULT_PALETTE)}")
        palette[k] = _color(v, f"palette.{k}")

    narration = raw.get("narration")
    if narration is not None and (not isinstance(narration, dict) or not str(narration.get("text", "")).strip()):
        raise SpecError("narration: expected {\"text\": ..., \"voice\": optional edge-tts voice}")
    audio = raw.get("audio")
    if audio is not None and not isinstance(audio, str):
        raise SpecError(f"audio: expected a file path, got {audio!r}")

    ground = raw.get("ground", "#cfd8b8" if mode == "3d" else None)
    return Film(
        mode=mode, fps=fps, size=(w, h), duration=duration,
        background=_color(raw.get("background", "#f3eee3"), "background"),
        ground=_color(ground, "ground") if ground else None,
        ink=_color(raw.get("ink", "#161616"), "ink"),
        line_width=_num(raw.get("line_width", 0.022), "line_width", 0.001, 1),
        boil=_num(raw.get("boil", 0.006), "boil", 0, 0.2),
        on_twos=bool(raw.get("on_twos", True)),
        lineart=bool(raw.get("lineart", mode == "3d")),
        ortho_scale=_num(raw.get("ortho_scale", 6), "ortho_scale", 0.1, 1000),
        camera=tuple(cams), figures=tuple(figures), solids=tuple(solids), texts=tuple(texts),
        audio=audio, narration={k: str(v) for k, v in narration.items()} if narration else None,
        palette=palette,
    )


def smoothstep(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


SNAP_SECONDS = 0.3  # hold-and-snap acting: a pose holds, then eases into the next key over this window


def blend_weight(t: float, t_a: float, t_b: float) -> float:
    """Weight of key b at time t between pose keys a (at t_a) and b (at t_b): 0 while holding a, 1 at t_b.

    The pose holds until shortly before the next key, then eases in, so acting reads as clear 2D poses rather than
    constant drifting. The ease window is SNAP_SECONDS, shrunk for keys closer together than that.
    """
    if t >= t_b:
        return 1.0
    window = min(SNAP_SECONDS, t_b - t_a)
    if window <= 0:
        return 1.0
    return smoothstep((t - (t_b - window)) / window)


def _cycle_pose(kind: str, t: float) -> dict[str, Any]:
    swing, knee, hz, bob_lean = (24.0, 22.0, 1.8, 3.0) if kind == "walk" else (42.0, 55.0, 2.8, 12.0)
    ph = math.sin(2 * math.pi * hz * t)
    return {
        "ll": (-swing * ph, max(0.0, knee * -ph)), "rl": (swing * ph, max(0.0, knee * ph)),
        "la": (swing * 0.8 * ph, -10 - (30 if kind == "run" else 0)), "ra": (-swing * 0.8 * ph, 10 + (30 if kind == "run" else 0)),
        "lean": bob_lean, "tilt": 0, "bob": abs(math.cos(2 * math.pi * hz * t)) * (0.02 if kind == "walk" else 0.05),
    }


def pose_at(name: str, t: float) -> dict[str, Any]:
    p = POSES[name]
    if "cycle" in p:
        return _cycle_pose(p["cycle"], t)
    out = dict(p)
    if name == "wave":  # forearm waves at 3 Hz
        out["ra"] = (p["ra"][0], p["ra"][1] + 28 * math.sin(2 * math.pi * 3 * t))
    out["bob"] = 0.008 * math.sin(2 * math.pi * 0.5 * t)  # idle breathing keeps holds alive
    return out


def _lerp(a: float, b: float, w: float) -> float:
    return a + (b - a) * w


def mix_pose(a: dict[str, Any], b: dict[str, Any], w: float) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k in LIMBS:
        out[k] = (_lerp(a[k][0], b[k][0], w), _lerp(a[k][1], b[k][1], w))
    for k in ("lean", "tilt", "bob"):
        out[k] = _lerp(a.get(k, 0.0), b.get(k, 0.0), w)
    return out


def figure_pose(fig: Figure, t: float) -> dict[str, Any]:
    keys = fig.poses
    if t <= keys[0].t or len(keys) == 1:
        return pose_at(keys[0].pose, t)
    for a, b in zip(keys, keys[1:]):
        if t < b.t:
            return mix_pose(pose_at(a.pose, t), pose_at(b.pose, t), blend_weight(t, a.t, b.t))
    return pose_at(keys[-1].pose, t)


def figure_pos(fig: Figure, t: float) -> tuple[float, float]:
    keys = fig.moves
    if t <= keys[0].t or len(keys) == 1:
        return keys[0].x, keys[0].y
    for a, b in zip(keys, keys[1:]):
        if t < b.t:
            w = smoothstep((t - a.t) / (b.t - a.t))
            return _lerp(a.x, b.x, w), _lerp(a.y, b.y, w)
    return keys[-1].x, keys[-1].y


def _seg(origin: tuple[float, float], angle_deg: float, length: float) -> tuple[float, float]:
    a = math.radians(angle_deg)
    return origin[0] + math.sin(a) * length, origin[1] - math.cos(a) * length


Pt = tuple[float, float]


def skeleton(fig: Figure, t: float) -> dict[str, Any]:
    """Joint positions (figure-local x, z) and head geometry for a figure at time t, without boil jitter."""
    h = fig.height
    pose = figure_pose(fig, t)
    lean = math.radians(pose["lean"])
    hip = (0.0, 0.48 * h + pose["bob"] * h)
    neck = (hip[0] + math.sin(lean) * 0.34 * h, hip[1] + math.cos(lean) * 0.34 * h)
    shoulder = (hip[0] + math.sin(lean) * 0.30 * h, hip[1] + math.cos(lean) * 0.30 * h)
    r = 0.095 * h
    head_c = (neck[0] + math.sin(lean) * r * 1.05, neck[1] + math.cos(lean) * r * 1.05)

    def limb(origin: Pt, lb: Limb, l1: float, l2: float) -> list[Pt]:
        mid = _seg(origin, lb[0], l1)
        return [origin, mid, _seg(mid, lb[0] + lb[1], l2)]

    return {
        "hip": hip, "neck": neck, "head_c": head_c, "r": r, "tilt": math.radians(pose["tilt"]),
        "la": limb(shoulder, pose["la"], 0.17 * h, 0.16 * h), "ra": limb(shoulder, pose["ra"], 0.17 * h, 0.16 * h),
        "ll": limb(hip, pose["ll"], 0.24 * h, 0.24 * h), "rl": limb(hip, pose["rl"], 0.24 * h, 0.24 * h),
    }


def hand_world(fig: Figure, t: float) -> tuple[float, float, float]:
    """World position of the right hand (where a held prop sits)."""
    sk = skeleton(fig, t)
    x, y = figure_pos(fig, t)
    hx, hz = sk["ra"][-1]
    return x + hx, y - 0.02, hz


def _hero_head(c: Pt, r: float, tilt: float) -> list[tuple[list[Pt], bool, str, float]]:
    """Hero traits from config/hero_character.yaml: wavy dark-brown hair longer on top, black rectangular glasses,
    bold brows. A stylised likeness through fixed traits, never a portrait."""
    cx, cz = c
    look = math.sin(tilt) * 0.18 * r
    # hair: wavy crown from ear to ear, closed along the forehead line
    crown = [(cx + 1.1 * r * math.cos(a), cz + (1.1 * r + 0.16 * r * abs(math.sin(5 * a))) * math.sin(a) + 0.08 * r)
             for a in (math.pi * (1.05 - 1.1 * i / 22) for i in range(23))]
    hair = crown + [(cx + 0.95 * r, cz + 0.2 * r), (cx + 0.2 * r, cz + 0.42 * r), (cx - 0.5 * r, cz + 0.3 * r), (cx - 0.95 * r, cz + 0.2 * r)]
    out: list[tuple[list[Pt], bool, str, float]] = [(hair, True, "hair", 1.0)]
    for dx in (-0.34, 0.34):
        gx, gz, w2, h2 = cx + dx * r + look, cz + 0.02 * r, 0.25 * r, 0.17 * r
        out.append(([(gx - w2, gz - h2), (gx + w2, gz - h2), (gx + w2, gz + h2), (gx - w2, gz + h2)], True, "glasses", 0.8))
        out.append(([(gx - 0.18 * r, gz + 0.33 * r), (gx + 0.2 * r, gz + 0.37 * r)], False, "brows", 1.0))
        out.append(([(gx, gz - 0.05 * r), (gx, gz + 0.07 * r)], False, "ink", 1.0))
    out.append(([(cx - 0.09 * r + look, cz + 0.02 * r), (cx + 0.09 * r + look, cz + 0.02 * r)], False, "glasses", 0.7))
    return out


def figure_strokes(fig: Figure, t: float, frame: int, boil: float) -> list[tuple[list[Pt], bool, str, float]]:
    """2D strokes (figure-local x, z) for one drawing: (points, cyclic, material, width multiplier).

    Materials: ink, skin, hair, glasses, brows, outfit. Boil jitter is seeded by (figure id, frame), so the same
    frame always draws the same lines and renders stay deterministic.
    """
    sk = skeleton(fig, t)
    c, r, tilt = sk["head_c"], sk["r"], sk["tilt"]
    hero = fig.look == "hero"
    head = [(c[0] + r * math.cos(2 * math.pi * i / 24), c[1] + r * math.sin(2 * math.pi * i / 24)) for i in range(24)]
    body = "outfit" if hero else "ink"
    strokes: list[tuple[list[Pt], bool, str, float]] = [
        ([sk["neck"], sk["hip"]], False, body, 2.6 if hero else 1.0),
        (sk["la"], False, body if hero else "ink", 1.3 if hero else 1.0), (sk["ra"], False, body if hero else "ink", 1.3 if hero else 1.0),
        (sk["ll"], False, "ink", 1.0), (sk["rl"], False, "ink", 1.0),
        (head, True, "skin" if hero else "ink", 1.0),
    ]
    if hero:
        strokes += _hero_head(c, r, tilt)
    else:
        for dx in (-0.35, 0.35):
            ex = c[0] + dx * r + math.sin(tilt) * 0.2 * r
            strokes.append(([(ex, c[1] + 0.02 * r), (ex, c[1] + 0.22 * r)], False, "ink", 1.0))
    rng = random.Random(zlib.crc32(f"{fig.id}:{frame}".encode()))
    j = boil * fig.height
    return [([(x + rng.uniform(-j, j), z + rng.uniform(-j, j)) for x, z in pts], cyc, mat, wm) for pts, cyc, mat, wm in strokes]


def held_solid(film: Film, solid_id: str, t: float) -> Figure | None:
    """The figure holding solid `solid_id` at time t, if any."""
    for fig in film.figures:
        for g in fig.grabs:
            if g.solid == solid_id and g.t0 <= t <= g.t1:
                return fig
    return None


def text_scale(t: float, t0: float, t1: float, pop: float = 0.18) -> float:
    """Pop-in/pop-out scale with a small overshoot; 0 outside [t0, t1]."""
    if t < t0 or t > t1:
        return 0.0
    if t < t0 + pop:
        x = (t - t0) / pop
        return 1 + 0.12 * math.sin(math.pi * x) if x > 0.5 else smoothstep(x * 2)
    if t > t1 - pop:
        return smoothstep((t1 - t) / pop)
    return 1.0
