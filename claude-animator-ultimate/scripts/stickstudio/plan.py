"""Film planner: shot timing from word timings, camera presets + moves, actor pose tracks, and per-shot Blender plans.

Pure functions of (film, word timings, voice envelope) up to `write_shot`, which writes the card PNG sequences and
the plan JSON consumed by scripts/blender/build.py. Camera rules follow references/look-research.md: glides are
smootherstep over the whole shot plus a CUT_MOTION linear share (the camera still moves at the cut), every frame
creeps in (lens zoom 0.15-0.25 %/frame), reveal/twist shots roll 4.5 deg, impact shakes flip sign every frame
and decay over 7 frames, DOF only on close shots.
"""

from __future__ import annotations

import math
import os
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

from .actions import (
    apply_layers,
    blink_at,
    breathe,
    brow_raise_at,
    eye_darts,
    fall_down,
    follow_through,
    gait,
    jump,
    mouth_at,
    moving_hold,
    nod_layer,
    pose_at,
    pose_key,
    smear_amount,
    take,
    take_timing,
    talk_gesture,
    viseme_at,
    wave_layer,
)
from .blender import CardFrame, camera_row, facing_on_screen, screen_light, write_card_sequence, write_plan
from .captions import Word
from .dress import Dressing, ShotView, dress_film, vehicle_frames
from .ease import hash01
from .figure import FaceState, Look
from .lint import QUOTED_RE, reveal_index
from .poses import resolve_pose
from .retention import PUNCH_FRAMES, PUNCH_SCALE
from .rig import Pose, Proportions
from .spec import WORD_PREFIX, ActorShot, CastMember, Film, Shot, Time, word_key

Vec = tuple[float, float, float]

# build.py sets sensor_fit VERTICAL for portrait frames, which uses Blender's default sensor_height of 24 mm
# (checked with Camera.view_frame in Blender 5.3); landscape frames fit the 36 mm sensor_width.
SENSOR_V_MM = 24.0
SENSOR_H_MM = 36.0
# sun azimuth/elevation per light preset; must match PRESETS in scripts/blender/build.py
SUN: dict[str, tuple[float, float]] = {"day": (75.0, 48.0), "golden": (6.0, 7.0), "overcast": (60.0, 60.0),
                                       "night": (220.0, 35.0), "studio": (40.0, 50.0), "underwater": (75.0, 80.0)}
LEAD_S = 0.05  # the cut lands on the first spoken word, so cut + voice onset read as one beat (pacing gate)
TAIL_S = 0.2
END_TAIL_S = 0.2  # cut on impact: the film ends <= 6 frames after the last word (viral-playbook section 2)
WORDS_PER_S = 3.6  # timing estimate without a voice track (short scripts are written at 3.5-3.7 words/s)
EST_WORDS_PER_S: dict[str, float] = {"short": WORDS_PER_S, "long": 3.0}  # long form is written at the voice rate
REAL_WORDS_PER_S = 3.0  # what edge-tts actually reads (fitted rate, sentence pauses): the length budget
SNAP_FRAMES = 5  # arrival snap after a walk
EXPR_LEAD_FRAMES = 2  # expressions change 2 frames before the key word (brows lead the mouth)
LIP_LEAD_FRAMES = 2  # mouth shapes lead the audio by 2 frames (67 ms)
DART_GAP_S = 1.6  # eye darts every ~1-3 s during holds
DART_AMP = 0.28
SWAY_GAIN = 9.0  # secondary motion: FigureState.sway per character height of spring lag
SMEAR_MIN = 0.15  # smear strength below this is not drawn
EYE = 0.87  # eye height / character height (cartoon proportions)
AIRBORNE_Z = 3.0  # an aim point higher than this (a flying plane) is framed from above: land under it, never sky
AIRBORNE_LOOK_DOWN = 0.38  # camera height above the aim, per metre of distance (~21 deg down)
CAM_MIN_Z = 0.15  # never below the ground
MOTION_BLUR = float(os.environ.get("STICKSTUDIO_MOTION_BLUR", "0"))
WORK_HZ = {"pump": 1.1, "work": 1.6}  # strokes per second of the pump / work actions
CREEP_HOLD = 0.0025  # lens zoom per frame on static shots
CREEP_MOVE = 0.0015  # on top of a camera move
ROLL_DEG = 4.5
SHAKE_FRAMES = 7
SHAKE_AMP = 0.02  # screen jump as a fraction of the frame height (same at every depth: the lens rotates)
SHAKE_ROLL_DEG = 1.0  # roll kick on the first shake frame, decaying with the jolt
FULL_BODY_TYPES: tuple[str, ...] = ("two_shot", "wide")  # every acting character stays whole in these framings
FRAME_SAFE = 0.92  # body extents must stay inside this share of the half-frame (normalised screen units)
BODY_HALF_W = 0.28  # card half-width per character height (arms out), for the framing guard
MIN_WIDEN = 0.6  # the framing guard never widens a lens by more than 1/0.6 (a bigger miss is a planning bug)
DOF_FSTOP = 2.0
HOOK_ZOOM_FROM = 0.86  # the hook opens 14 % wider and snaps in over HOOK_ZOOM_S: the first second moves
HOOK_ZOOM_S = 0.7
SPLIT_ZOOM = 1.35  # split_at_word: a cut-in on the same framing (lens x1.35) gives a long sentence a second beat
SPLIT_MIN_S = 3.5  # only shots longer than the pacing gate's max event gap get the cut-in
SPLIT_EDGE_S = 1.2  # ... and only when the cut lands >= this far from both shot ends (pacing min event gap)
CONTINUE_GLIDE_S = 1.0  # camera.continue: glide from the previous camera into this shot's framing
TRANSITION_S: dict[str, float] = {"cut": 0.0, "fade": 0.4, "flash": 0.2, "wipe_left": 0.35, "iris": 0.45}
CLOSE_TYPES: tuple[str, ...] = ("mcu", "reaction", "insert")
GAIT_SPEED: dict[str, float] = {"walk": 0.75, "run": 2.0, "sneak": 0.4}  # character heights / second


@dataclass(frozen=True)
class Preset:
    """Camera placement relative to the subject, in character heights (H)."""

    dist: float      # horizontal distance from the aim point
    height: float    # camera z
    aim: float       # aim-point z
    lens: float
    side: float      # lateral offset as a fraction of dist (+ = camera to the right)
    move: str        # default move


PRESETS: dict[str, Preset] = {
    # vertical-frame sizes at the first frame (frame height = dist * 24 mm / lens, in H): MCU ~0.74 H (head to
    # belt), reaction CU ~0.5 H (head and shoulders); push-in + creep tighten both ~1.4x by the end of a 4 s hold
    "mcu": Preset(1.55, 0.86, 0.8, 50, 0.12, "push_in"),
    # 0.77 H frame: head with its hat and the shoulders (at 1.15 H / 55 mm a hard hat was cut off and the face
    # filled the frame, which the picture critic called senseless)
    "reaction": Preset(1.6, 0.88, 0.85, 50, -0.25, "push_in"),
    "insert": Preset(1.0, 0.75, 0.55, 60, 0.2, "push_in"),
    "two_shot": Preset(4.0, 0.85, 0.75, 35, 0.15, "glide_left"),
    "ots": Preset(3.2, 0.95, 0.75, 40, 0.3, "glide_right"),
    "low": Preset(2.2, 0.33, 0.7, 24, 0.15, "crane_up"),
    "wide": Preset(8.0, 1.4, 0.6, 24, 0.1, "glide_right"),
    "env_move": Preset(6.0, 1.7, 0.7, 28, 0.2, "glide_right"),
    "birdseye": Preset(4.5, 6.5, 0.3, 30, 0.1, "orbit"),
    "pov": Preset(3.0, EYE, 0.6, 28, 0.0, "push_in"),
}


# ---------------------------------------------------------------- vectors / projection
def _sub(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a: Sequence[float], b: Sequence[float], k: float = 1.0) -> Vec:
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Sequence[float], b: Sequence[float]) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a: Sequence[float]) -> Vec:
    n = math.sqrt(_dot(a, a))
    if n < 1e-12:
        raise ValueError(f"zero-length vector {tuple(a)}")
    return (a[0] / n, a[1] / n, a[2] / n)


def camera_basis(cam: Sequence[float]) -> tuple[Vec, Vec, Vec]:
    """(forward, right, up) of a camera row, matching build.py: to_track_quat('-Z', 'Y') then roll about local Z."""
    f = _norm(_sub(cam[3:6], cam[0:3]))
    side = _cross(f, (0.0, 0.0, 1.0))
    r = _norm(side) if _dot(side, side) > 1e-10 else (1.0, 0.0, 0.0)
    u = _cross(r, f)
    roll = math.radians(cam[7]) if len(cam) > 7 else 0.0
    c, s = math.cos(roll), math.sin(roll)
    return f, _add(_add((0, 0, 0), r, c), u, s), _add(_add((0, 0, 0), r, -s), u, c)


def project(cam: Sequence[float], point: Sequence[float], width: int, height: int) -> tuple[float, float, float]:
    """World point -> (pixel x, pixel y, depth m) for a camera row, with Blender's sensor-fit math."""
    f, r, u = camera_basis(cam)
    v = _sub(point, cam[0:3])
    depth = _dot(v, f)
    if depth <= 1e-6:
        return (math.nan, math.nan, depth)
    lens = cam[6]
    if height > width:
        half_h = SENSOR_V_MM / 2 / lens
        half_w = half_h * width / height
    else:
        half_w = SENSOR_H_MM / 2 / lens
        half_h = half_w * height / width
    xn = _dot(v, r) / depth / half_w
    yn = _dot(v, u) / depth / half_h
    return ((1 + xn) / 2 * width, (1 - yn) / 2 * height, depth)


def frame_height_at(lens: float, depth: float, width: int, height: int) -> float:
    """Height in metres that the frame covers at `depth` for a lens (mm)."""
    if height > width:
        return depth * SENSOR_V_MM / lens
    return depth * SENSOR_H_MM / lens * height / width


def smootherstep(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


CUT_MOTION = 0.25  # linear share of a glide: the camera still moves at both cuts (cut on motion, no dead frames)


def glide_ease(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return (1 - CUT_MOTION) * smootherstep(t) + CUT_MOTION * t


# ---------------------------------------------------------------- timing
def hook_ease(t: float) -> float:
    """Ease-out cubic: full speed at frame 0, settling into the hold."""
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


@dataclass(frozen=True)
class ShotTiming:
    index: int
    first_frame: int  # 0-based film frame where the shot starts
    frames: int  # frames on the film timeline
    fps: int
    words: tuple[Word, ...]  # shot-local times (seconds from the shot start)
    voice_src: tuple[float, float] | None = None  # window of the narration wav placed at `start`
    handle: int = 0  # extra frames rendered past the end, used by the next shot's transition

    @property
    def start(self) -> float:
        return self.first_frame / self.fps

    @property
    def duration(self) -> float:
        return self.frames / self.fps

    @property
    def rendered(self) -> int:
        return self.frames + self.handle


def assign_words(words: Sequence[Word], texts: Sequence[str]) -> list[list[Word]]:
    """Split narration word timings into per-sentence lists (via voice.sentence_spans alignment)."""
    from .voice import Word as VoiceWord
    from .voice import sentence_spans

    spans = sentence_spans([VoiceWord(w.text, w.start, w.end) for w in words], list(texts))
    out: list[list[Word]] = [[] for _ in texts]
    for w in words:
        i = max((k for k, (a, _) in enumerate(spans) if w.start >= a - 1e-9), default=0)
        out[i].append(w)
    return out


def shot_timings(film: Film, words: Sequence[Word] | None = None) -> list[ShotTiming]:
    """One timing per shot. With narration word timings (film-absolute seconds) each shot spans its sentence plus
    lead/tail padding; without them words are estimated at WORDS_PER_S. A shot's `duration` always wins."""
    fps = film.format.fps
    shots = film.shots
    est_wps = EST_WORDS_PER_S.get(film.format.kind, WORDS_PER_S)
    local: list[tuple[Word, ...]] = []
    natural: list[float] = []
    src: list[tuple[float, float] | None] = []
    if words:
        groups = assign_words(words, [s.text for s in shots])
        starts = []
        for i, g in enumerate(groups):
            if not g:
                raise ValueError(f"shot {i}: no narration words were aligned to {shots[i].text[:40]!r}")
            if i == 0:
                starts.append(0.0)
            else:
                prev_end = groups[i - 1][-1].end
                starts.append(max(g[0].start - LEAD_S, (prev_end + g[0].start) / 2))
        ends = starts[1:] + [groups[-1][-1].end + END_TAIL_S]
        for g, a, b in zip(groups, starts, ends):
            local.append(tuple(Word(w.text, w.start - a, w.end - a) for w in g))
            natural.append(b - a)
            src.append((a, b))
    else:
        for i, s in enumerate(shots):
            toks = s.text.split()
            step = 1.0 / est_wps
            local.append(tuple(Word(t, LEAD_S + k * step, LEAD_S + (k + 1) * step - 0.02) for k, t in enumerate(toks)))
            natural.append(LEAD_S + len(toks) * step + (END_TAIL_S if i == len(shots) - 1 else TAIL_S))
            src.append(None)
    out: list[ShotTiming] = []
    t = 0.0
    for i, s in enumerate(shots):
        dur = s.duration if s.duration is not None else natural[i]
        f0, f1 = round(t * fps), round((t + dur) * fps)
        if f1 - f0 < 2:
            raise ValueError(f"shot {i}: duration {dur:.3f} s is under 2 frames at {fps} fps")
        nxt = shots[i + 1].transition if i + 1 < len(shots) else "cut"
        cont = i + 1 < len(shots) and shots[i + 1].camera.continue_  # next camera starts on our next frame
        window = src[i]
        if window is not None:
            window = (window[0], window[0] + min(natural[i], dur))
        out.append(ShotTiming(i, f0, f1 - f0, fps, tuple(w for w in local[i] if w.start < dur), window,
                              max(round(TRANSITION_S[nxt] * fps), 1 if cont else 0)))
        t += dur
    return out


def resolve_time(at: Time, timing: ShotTiming, text: str) -> float:
    """Shot-local seconds of a spec time: a number, or 'word:<text>' = start of that word."""
    if isinstance(at, (int, float)):
        return float(at)
    key = word_key(at.removeprefix(WORD_PREFIX))
    for w in timing.words:
        if word_key(w.text) == key:
            return w.start
    toks = [word_key(t) for t in text.split()]
    if key not in toks:
        raise ValueError(f"shot {timing.index}: anchor {at!r} names no word of {text[:40]!r}")
    if not timing.words:
        return 0.0
    k = toks.index(key)  # TTS tokenised differently: place proportionally along the spoken words
    a, b = timing.words[0].start, timing.words[-1].end
    return a + (b - a) * k / len(toks)


# ---------------------------------------------------------------- actors (ground paths)
@dataclass(frozen=True)
class ActorPath:
    start: tuple[float, float]
    dir: tuple[float, float]
    dist: float  # metres
    speed: float  # character heights / second (0 = stays put)
    height: float

    def ground(self, t: float) -> tuple[float, float]:
        d = min(self.dist, max(0.0, t) * self.speed * self.height) if self.speed > 0 else 0.0
        return (self.start[0] + self.dir[0] * d, self.start[1] + self.dir[1] * d)

    @property
    def arrive(self) -> float:
        return self.dist / (self.speed * self.height) if self.speed > 0 else 0.0


def actor_path(a: ActorShot, height: float, dur: float) -> ActorPath:
    if a.action not in GAIT_SPEED or a.to is None:
        return ActorPath(a.at, (1.0, 0.0), 0.0, 0.0, height)
    dx, dy = a.to[0] - a.at[0], a.to[1] - a.at[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return ActorPath(a.at, (1.0, 0.0), 0.0, 0.0, height)
    base = GAIT_SPEED[a.action]
    speed = min(base * 1.6, max(base * 0.6, dist / (0.85 * dur) / height))  # arrive near the end of the shot
    return ActorPath(a.at, (dx / dist, dy / dist), dist, speed, height)


# ---------------------------------------------------------------- camera
@dataclass(frozen=True)
class CameraTrack:
    rows: list[list[float]]
    aim: list[Vec]  # subject aim point per frame
    subject: str | None


def _apply_move(pos: Vec, tgt: Vec, move: str, s: float) -> tuple[Vec, Vec]:
    """Camera move at eased progress s (0..1); glides/orbits are centred so mid-shot matches the preset."""
    off = _sub(pos, tgt)
    hd = math.hypot(off[0], off[1])
    right = _norm((-off[1], off[0], 0.0)) if hd > 1e-6 else (1.0, 0.0, 0.0)
    if move == "push_in":
        return _add(tgt, off, 1 - 0.15 * s), tgt
    if move == "pull_out":
        return _add(tgt, off, 1 + 0.3 * s), tgt
    if move in ("glide_left", "glide_right"):
        k = (1 if move == "glide_right" else -1) * min(6.0, max(0.4, 0.2 * hd)) * (s - 0.5)
        return _add(pos, right, k), _add(tgt, right, 0.35 * k)
    if move in ("crane_up", "crane_down"):  # rises from / settles onto the preset height
        k = min(3.0, max(0.4, 0.15 * hd)) * (s if move == "crane_up" else 1 - s)
        return (pos[0], pos[1], pos[2] + k), tgt
    if move == "orbit":
        a = math.radians(24.0 * (s - 0.5))
        c, sn = math.cos(a), math.sin(a)
        return (tgt[0] + off[0] * c - off[1] * sn, tgt[1] + off[0] * sn + off[1] * c, pos[2]), tgt
    if move == "static":
        return pos, tgt
    raise ValueError(f"unknown camera move {move!r}")


def shot_move(film: Film, shot: Shot) -> str:
    if shot.camera.move:
        return shot.camera.move
    if film.music.stop_at_shot == shot.index:
        return "push_in"  # twist line: push-in with roll
    return PRESETS[shot.camera.type].move


def shot_roll(film: Film, shot: Shot) -> float:
    if shot.camera.roll is not None:
        return shot.camera.roll
    twist = film.music.stop_at_shot == shot.index or reveal_index([s.text for s in film.shots]) == shot.index
    return ROLL_DEG if twist else 0.0


# ---------------------------------------------------------------- obstacles
Box = tuple[Vec, Vec]  # axis-aligned (min corner, max corner)
CAM_CLEARANCE = 0.35  # metres kept between the lens and a solid
TANK_WALL = 0.5  # build.py tank wall thickness


def _yawed_box(item: dict[str, object], lo: Sequence[float], hi: Sequence[float]) -> Box:
    """World AABB of a local box (item origin at `at`, z from `z`, rotated by `yaw` degrees)."""
    x, y = (float(v) for v in item["at"])  # type: ignore[union-attr]
    z = float(item.get("z", 0.0))  # type: ignore[arg-type]
    a = math.radians(float(item.get("yaw", 0.0)))  # type: ignore[arg-type]
    c, sn = math.cos(a), math.sin(a)
    xs, ys = [], []
    for px in (lo[0], hi[0]):
        for py in (lo[1], hi[1]):
            xs.append(x + px * c - py * sn)
            ys.append(y + px * sn + py * c)
    return (min(xs), min(ys), z + lo[2]), (max(xs), max(ys), z + hi[2])


def custom_extent(parts: object) -> tuple[float, float]:
    """(footprint radius, height) in metres of a custom object's parts list (0, 0 when it has none)."""
    radius = top = 0.0
    for part in parts if isinstance(parts, list) else []:
        if not isinstance(part, dict):
            continue
        size = part.get("size", [1, 1, 1])
        at = part.get("at", [0, 0, 0])
        try:
            sx, sy, sz = (float(v) for v in size)
            x, y, z = (float(v) for v in at)
        except (TypeError, ValueError):
            continue
        radius = max(radius, abs(x) + sx / 2, abs(y) + sy / 2)
        top = max(top, z + sz)
    return radius, top


def _kit_box(item: dict[str, object]) -> tuple[Vec, Vec] | None:
    """Local bounding box of the big solid kit props (scripts/blender/kit_props.py geometry), before `scale`.

    shortcut: only props a lens can end up inside are listed; small furniture and thin signs are left out."""
    kind = item.get("type")

    def f(key: str, default: float) -> float:
        v = item.get(key, default)
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else default

    if kind == "storage_tank":
        r = f("radius", 9.0)
        return (-r, -r, 0.0), (r, r, f("height", 15.0))
    if kind == "custom":
        ext = custom_extent(item.get("parts"))
        return ((-ext[0], -ext[0], 0.0), (ext[0], ext[0], ext[1])) if ext[0] > 0.6 else None
    if kind == "truck":
        return (-3.6, -1.2, 0.0), (3.45, 1.2, 3.45)
    if kind in ("bus", "train_car"):
        L, W = f("length", 11.0 if kind == "bus" else 12.0), 2.5 if kind == "bus" else 2.8
        return (-L / 2, -W / 2, 0.0), (L / 2, W / 2, 3.4)
    if kind == "locomotive":
        return (-4.2, -1.0, 0.0), (4.6, 1.0, 4.0)
    if kind == "bank_vault":
        return (-1.7, 0.0, 0.0), (1.7, 0.8, 3.4)
    if kind == "castle_wall":
        L, H = f("length", 10.0), f("height", 4.5)
        return (-L / 2, -0.8, 0.0), (L / 2, 0.8, H)
    if kind == "tent":
        w, L, h = f("width", 1.9), f("length", 2.3), f("height", 1.35)
        return (-w / 2, -L / 2, 0.0), (w / 2, L / 2, h)
    return None


def set_obstacles(items: Sequence[dict[str, object]]) -> list[Box]:
    """Solids a camera must not sit inside or look through, mirroring scripts/blender/build.py geometry."""
    boxes: list[Box] = []
    for it in items:
        kind = it.get("type")
        kb = _kit_box(it)
        if kb is not None:
            sc = float(it.get("scale", 1.0))  # type: ignore[arg-type]
            boxes.append(_yawed_box(it, tuple(v * sc for v in kb[0]), tuple(v * sc for v in kb[1])))
            continue
        if kind in ("building", "box"):
            w, d, h = (float(v) for v in it.get("size", [10, 10, 9] if kind == "building" else [1, 1, 1]))  # type: ignore[union-attr]
            boxes.append(_yawed_box(it, (-w / 2, -d / 2, 0.0), (w / 2, d / 2, h)))
        elif kind == "tank":
            w, d, h = (float(v) for v in it.get("size", [36, 10, 5]))  # type: ignore[union-attr]
            t = TANK_WALL
            for lo, hi in (((-w / 2 - t, d / 2, 0), (w / 2 + t, d / 2 + t, h)),
                           ((-w / 2 - t, -d / 2 - t, 0), (w / 2 + t, -d / 2, h)),
                           ((w / 2, -d / 2, 0), (w / 2 + t, d / 2, h)), ((-w / 2 - t, -d / 2, 0), (-w / 2, d / 2, h))):
                boxes.append(_yawed_box({"at": it["at"]}, lo, hi))
        elif kind == "airliner":
            L = float(it.get("length", 28.0))  # type: ignore[arg-type]
            r = L * 0.06
            boxes.append(_yawed_box(it, (-0.52 * L, -r, 0.0), (0.48 * L, r, 2 * r)))  # fuselage
            boxes.append(_yawed_box(it, (-0.47 * L, -0.1 * r, 1.7 * r), (-0.32 * L, 0.1 * r, 1.7 * r + 0.17 * L)))  # fin
            for side in (-1, 1):  # wings
                boxes.append(_yawed_box(it, (-0.2 * L, min(0.0, side * 0.42 * L), 0.4 * r),
                                        (0.08 * L, max(0.0, side * 0.42 * L), 0.8 * r)))
    return boxes


def _ray_span(origin: Sequence[float], d: Sequence[float], box: Box) -> tuple[float, float] | None:
    """[enter, exit] distances (enter clipped to 0) of the ray from origin along unit d through box; None on a miss."""
    t0, t1 = 0.0, math.inf
    for o, v, lo, hi in zip(origin, d, box[0], box[1]):
        if abs(v) < 1e-12:
            if not lo <= o <= hi:
                return None
            continue
        a, b = (lo - o) / v, (hi - o) / v
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        if t0 > t1:
            return None
    return t0, t1


def clear_ratio(pos: Sequence[float], target: Sequence[float], boxes: Sequence[Box]) -> float:
    """Factor for the camera-target distance so the lens sits in open air on the view ray.

    < 1 pulls the lens in front of the first solid between it and the target; > 1 pushes it out when the target
    sits inside a solid (the lens must leave that solid, and every solid overlapping it, before it can see)."""
    off = _sub(pos, target)
    dist = math.sqrt(_dot(off, off))
    if dist < 1e-6:
        return 1.0
    d = (off[0] / dist, off[1] / dist, off[2] / dist)
    spans = sorted(sp for b in boxes if (sp := _ray_span(target, d, b)) is not None)
    t_out = 0.0  # the ray leaves the solid cluster around the target here
    first_hit = math.inf
    for enter, exit_ in spans:
        if enter <= t_out + 1e-9:
            t_out = max(t_out, exit_)
        else:
            first_hit = enter
            break
    need = t_out + CAM_CLEARANCE if t_out > 0 else 0.0
    if dist < need:
        return need / dist
    if first_hit < dist + CAM_CLEARANCE:
        return max(need, 0.3, first_hit - CAM_CLEARANCE) / dist
    return 1.0


def split_frame(shot: Shot, timing: ShotTiming) -> int | None:
    """Rendered frame of the split_at_word cut-in, or None when the shot is short or the word sits near an end."""
    if not shot.split_at_word or timing.duration <= SPLIT_MIN_S:
        return None
    w = shot.split_at_word
    t = resolve_time(w if w.startswith(WORD_PREFIX) else WORD_PREFIX + w, timing, shot.text)
    lo, hi = SPLIT_EDGE_S, timing.duration - SPLIT_EDGE_S
    if not lo <= t <= hi:
        # the hint named a word that also stands near an end ("the" at 0.8 s of a 6.3 s line left the whole line
        # as one hold): cut on the spoken word nearest the middle instead
        mid = timing.duration / 2
        starts = [x.start for x in timing.words if lo <= x.start <= hi]
        if not starts and not lo <= mid <= hi:
            return None
        t = min(starts, key=lambda v: abs(v - mid)) if starts else mid
    return round(t * timing.fps)


# measured on the most-watched narrated cartoon Shorts (2026-11-26, 4 films sampled every 0.75 s): the picture
# changes strongly in 50-64 % of the samples, a new view about every 1.3 s. One camera per spoken line gave this
# studio one view per 3-5 s. Every line is now cut on its words into holds of about CUT_EVERY_S, each hold a
# different lens on the same axis (a punch-in is the cheapest new view and keeps the subject large).
CUT_EVERY_S = 1.7
CUT_EDGE_S = 1.2  # no cut this close to the shot's end (the pacing gate's minimum event gap)
# (lens factor, degrees the camera swings around its target, lift as a share of the lens distance) of each hold:
# straight, closer from the left, from above on the right, close from below (the references change the angle,
# not only the size)
CUT_VIEWS: tuple[tuple[float, float, float], ...] = (
    (1.0, 0.0, 0.0), (1.3, -9.0, 0.0), (1.12, 8.0, 0.3), (1.45, -4.0, -0.12))
# frame-by-frame reading of two reference films (0.1 s steps, 2026-11-26): one changes view by a blurred camera
# flight of about 1 s between sharp holds and has no hard cut in 11 s; the other mixes hard cuts with moves. So
# the views alternate: a fast move into every odd hold (motion blur on), a hard cut into every even one.
WHIP_S = 0.4


def cut_view(cuts: Sequence[int], k: int, fps: float) -> tuple[float, float, float]:
    """(lens factor, swing in degrees, lift) of rendered frame k of a shot cut at `cuts`."""
    i = sum(1 for c in cuts if k >= c)
    now = CUT_VIEWS[i % len(CUT_VIEWS)]
    if i == 0 or i % 2 == 0:
        return now
    w = smootherstep(min(1.0, (k - cuts[i - 1]) / max(1.0, WHIP_S * fps)))
    was = CUT_VIEWS[(i - 1) % len(CUT_VIEWS)]
    return (was[0] + (now[0] - was[0]) * w, was[1] + (now[1] - was[1]) * w, was[2] + (now[2] - was[2]) * w)


def cut_frames(shot: Shot, timing: ShotTiming) -> list[int]:
    """Rendered frames where this shot cuts to its next lens: on spoken word starts, about every CUT_EVERY_S."""
    starts = [x.start for x in timing.words] or \
        [CUT_EVERY_S * i for i in range(1, int(timing.duration / CUT_EVERY_S) + 1)]
    out: list[int] = []
    last = 0.0
    for t in starts:
        if t - last >= CUT_EVERY_S and timing.duration - t >= CUT_EDGE_S:
            out.append(round(t * timing.fps))
            last = t
    return out


def longest_hold(shot: Shot, timing: ShotTiming) -> float:
    """Seconds of the longest stretch of this shot without a cut."""
    edges = [0.0, *[k / timing.fps for k in cut_frames(shot, timing)], timing.duration]
    return max(b - a for a, b in zip(edges, edges[1:]))


def camera_track(film: Film, shot: Shot, timing: ShotTiming, paths: dict[str, ActorPath],
                 start: Sequence[float] | None = None) -> CameraTrack:
    """Per rendered frame camera rows. `start`: the previous shot's next camera row, for camera.continue."""
    cam = shot.camera
    pr = PRESETS[cam.type]
    fps = film.format.fps
    n = timing.rendered
    dur = timing.duration
    ids = [a.id for a in shot.actors]
    subject = cam.look_at if isinstance(cam.look_at, str) else (ids[0] if ids and cam.look_at is None else None)
    others = [i for i in ids if i != subject]
    unit = paths[subject].height if subject else 1.8
    move = shot_move(film, shot)
    roll_to = shot_roll(film, shot)
    lens0 = cam.lens if cam.lens is not None else float(pr.lens)
    creep = CREEP_HOLD if move == "static" else CREEP_MOVE
    dof = cam.dof if cam.dof is not None else cam.type in CLOSE_TYPES
    shake_k = round(resolve_time(cam.shake_at, timing, shot.text) * fps) if cam.shake_at is not None else None
    punch_k = round(resolve_time(cam.punch_at, timing, shot.text) * fps) if cam.punch_at is not None else None
    glide_n = max(1.0, CONTINUE_GLIDE_S * fps)
    cuts = cut_frames(shot, timing)
    width, height = film.format.width, film.format.height
    obstacles = set_obstacles(film.sets[shot.set].items)
    # the hook moves from frame 0 (pacing: first-second energy); later shots ease in and out
    ease = hook_ease if shot.index == 0 and start is None else glide_ease

    def base(k: int) -> tuple[Vec, Vec, Vec]:
        """Preset (or authored) camera position, target and subject aim at rendered frame k, before effects."""
        t = k / fps
        if subject:
            gx, gy = paths[subject].ground(t)
            aim: Vec = (gx, gy, pr.aim * unit)
        elif isinstance(cam.look_at, tuple):
            aim = cam.look_at
        else:
            aim = (0.0, 0.0, 1.2)
        dist = pr.dist * unit
        base_dir = (pr.side, -1.0)
        if cam.type == "two_shot" and others:
            ox, oy = paths[others[0]].ground(t)
            sep = math.hypot(ox - aim[0], oy - aim[1])
            aim = ((aim[0] + ox) / 2, (aim[1] + oy) / 2, aim[2])
            dist = max(dist, (sep + unit) / (frame_height_at(lens0, 1.0, width, height) * width / height))
        if cam.type in ("ots", "pov") and others:
            ox, oy = paths[others[0]].ground(t)
            away = (ox - aim[0], oy - aim[1])
            gap = math.hypot(*away) or 1.0
            away = (away[0] / gap, away[1] / gap)
            if cam.type == "pov":  # from the other actor's eyes
                pos: Vec = (ox - away[0] * 0.15, oy - away[1] * 0.15, EYE * paths[others[0]].height)
            else:  # behind and beside the other actor's shoulder
                side = (-away[1], away[0])
                pos = (ox + away[0] * 0.9 * unit + side[0] * 0.35 * unit,
                       oy + away[1] * 0.9 * unit + side[1] * 0.35 * unit, pr.height * unit)
        else:
            dl = math.hypot(*base_dir)
            z = aim[2] + (pr.height - pr.aim) * unit if not subject else pr.height * unit
            pos = (aim[0] + base_dir[0] / dl * dist, aim[1] + base_dir[1] / dl * dist, z)
        if cam.from_ is not None:
            pos = cam.from_
        elif not subject and aim[2] > AIRBORNE_Z:  # flying subject: look down on it so land fills the frame below
            pos = (pos[0], pos[1], max(pos[2], aim[2] + AIRBORNE_LOOK_DOWN * math.hypot(pos[0] - aim[0], pos[1] - aim[1])))
        s = ease(t / dur) if dur > 0 else 1.0
        p, tg = _apply_move(pos, aim, move, s)
        if p[2] < CAM_MIN_Z:
            p = (p[0], p[1], CAM_MIN_Z)
        return p, tg, aim

    bases = [base(k) for k in range(n)]
    # one shared pull-in for the whole shot keeps the glide smooth while no frame looks through a solid
    ratios = [clear_ratio(p, tg, obstacles) for p, tg, _ in bases]
    push = max((r for r in ratios if r > 1.0), default=1.0)  # leaving a solid wins over keeping the full distance
    clear = push if push > 1.0 else min(ratios, default=1.0)
    rows: list[list[float]] = []
    aims: list[Vec] = []
    for k, (p, tg, aim) in enumerate(bases):
        t = k / fps
        s = ease(t / dur) if dur > 0 else 1.0
        p = _add(tg, _sub(p, tg), clear)
        zoom, swing, lift = cut_view(cuts, k, fps)
        if swing or lift:
            dx, dy, dz = _sub(p, tg)
            ca, sa = math.cos(math.radians(swing)), math.sin(math.radians(swing))
            dz += lift * math.hypot(dx, dy)
            p = (tg[0] + dx * ca - dy * sa, tg[1] + dx * sa + dy * ca, max(CAM_MIN_Z, tg[2] + dz))
        lens = lens0 * (1 + creep) ** k * zoom
        roll = roll_to * s
        if start is not None:  # continue: begin exactly on the previous camera, glide into this framing
            w = 1 - smootherstep(k / glide_n)
            p, tg = _add(p, _sub(start[0:3], p), w), _add(tg, _sub(start[3:6], tg), w)
            lens += (start[6] - lens) * w
            roll += (start[7] - roll) * w
        if ease is hook_ease:
            lens *= HOOK_ZOOM_FROM + (1 - HOOK_ZOOM_FROM) * hook_ease(t / HOOK_ZOOM_S)
        if punch_k is not None and 0 <= k - punch_k <= PUNCH_FRAMES:
            lens *= 1 + PUNCH_SCALE * math.sin(math.pi * (k - punch_k) / PUNCH_FRAMES)
        if shake_k is not None and 0 <= k - shake_k < SHAKE_FRAMES:
            # rotate the lens (move only the target) so near and far layers jump by the same screen distance;
            # translating the camera left a wide shot's distant background almost still
            j = k - shake_k
            decay = 1 - j / SHAKE_FRAMES
            depth = math.dist(p, tg)
            amp = SHAKE_AMP * frame_height_at(lens, depth, width, height) * decay
            sign = 1.0 if j % 2 == 0 else -1.0
            _, right, up = camera_basis(camera_row(p, tg, lens, roll))
            tg = _add(_add(tg, up, sign * amp), right, sign * amp * 0.6)
            roll += sign * SHAKE_ROLL_DEG * decay
        if dof and subject:
            ex, ey = paths[subject].ground(t)
            focus = math.dist(p, (ex, ey, EYE * unit))
        else:
            focus = 0.0
        rows.append(camera_row(p, tg, lens, roll, DOF_FSTOP if dof else 0.0, focus))
        aims.append(aim)
    if cam.type in FULL_BODY_TYPES and ids:
        # judge only the shot's own framing: a camera.continue glide starts on the previous shot's lens (a long-form
        # MCU at 87 mm sees the next wide's farmer far off-frame), which once "widened" a wide shot to a 1.9 mm lens
        own = rows[math.ceil(glide_n):] if start is not None else rows
        widen = max(MIN_WIDEN, fit_bodies(own or rows[-1:], [paths[i] for i in ids], fps, width, height,
                                          k0=len(rows) - len(own or rows[-1:])))
        for k, row in enumerate(rows):
            # camera.continue starts exactly on the previous lens and eases into the widened framing
            row[6] *= widen ** (smootherstep(k / glide_n) if start is not None else 1.0)
    return CameraTrack(rows, aims, subject)


def fit_bodies(rows: Sequence[Sequence[float]], bodies: Sequence[ActorPath], fps: int, width: int,
               height: int, k0: int = 0) -> float:
    """Lens factor (<= 1) that keeps every body whole on every frame of a shot.

    One factor for the whole shot: a per-frame factor would fight the creep and the push-in (holds must still zoom)."""
    worst = 0.0
    for k, row in enumerate(rows):
        _, right, _ = camera_basis(row)
        for body in bodies:
            gx, gy = body.ground((k0 + k) / fps)
            half = BODY_HALF_W * body.height
            for z in (0.0, body.height):
                for side in (-half, half):
                    u, v, depth = project(row, (gx + right[0] * side, gy + right[1] * side, z), width, height)
                    if depth <= 0:
                        continue
                    worst = max(worst, abs(2 * u / width - 1), abs(2 * v / height - 1))
    return min(1.0, FRAME_SAFE / worst) if worst > 0 else 1.0


# ---------------------------------------------------------------- actor frames
@dataclass(frozen=True)
class ActorTrack:
    id: str
    height: float
    card_px: int
    track: list[list[float]]  # [x, y, z, visible] per rendered frame
    cards: list[CardFrame]
    look: Look | None = None  # set for dressing extras (not in the film's cast)
    extra: bool = False


def _facing(a: ActorShot, shot: Shot, cam: Sequence[float], paths: dict[str, ActorPath], t: float,
            width: int, height: int) -> int:
    if a.facing == "left":
        return -1
    if a.facing in ("right", "camera"):
        return 1
    path = paths[a.id]
    if path.speed > 0:
        return facing_on_screen(path.dir, cam[0:3], cam[3:6])
    look = shot.camera.look_at
    target: str | None = look if isinstance(look, str) and look != a.id else None
    if target is None:
        target = next((o.id for o in shot.actors if o.id != a.id), None)
    if target is None:
        return 1
    me, other = path.ground(t), paths[target].ground(t)
    x0 = project(cam, (me[0], me[1], 0.0), width, height)[0]
    x1 = project(cam, (other[0], other[1], 0.0), width, height)[0]
    return 1 if not math.isfinite(x0 - x1) or x1 >= x0 else -1


Face = tuple[str, tuple[tuple[str, float], ...] | None]  # (expression, blend or None)


@dataclass(frozen=True)
class Take:
    t0: float  # take start (anticipation); the main move starts at the key time
    key_t: float
    to: Pose
    kind: str


@dataclass(frozen=True)
class PoseTrack:
    """An actor's authored acting: the base pose held (moving hold) and every key as an actions.take()."""

    base: Pose
    takes: tuple[Take, ...]
    seed: str
    fps: int

    def _start(self, i: int, drift: bool) -> Pose:
        """Pose at the moment take i starts (continuous with whatever played before it)."""
        t0 = self.takes[i].t0
        if i == 0:
            return apply_layers(self.base, moving_hold(t0, 0.0, self.seed)) if drift else dict(self.base)
        p = self.takes[i - 1]
        return take(t0, p.t0, self._start(i - 1, drift), p.to, p.kind, self.fps, hold_drift=1.0 if drift else 0.0,
                    seed=self.seed)

    def at(self, t: float, drift: bool = True) -> Pose:
        """Pose at shot time t; drift=False gives the authored pose without the moving-hold noise."""
        i = max((j for j, tk in enumerate(self.takes) if tk.t0 <= t), default=None)
        if i is None:
            return apply_layers(self.base, moving_hold(t, 0.0, self.seed)) if drift else dict(self.base)
        tk = self.takes[i]
        return take(t, tk.t0, self._start(i, drift), tk.to, tk.kind, self.fps, hold_drift=1.0 if drift else 0.0,
                    seed=self.seed)

    def busy(self, t: float) -> bool:
        """True while a take is moving (eye darts wait for the hold)."""
        return any(tk.t0 <= t < tk.t0 + take_timing(tk.kind, self.fps)["hold"] for tk in self.takes)


def _pose_track(a: ActorShot, timing: ShotTiming, text: str) -> tuple[PoseTrack, list[tuple[float, Face]]]:
    """Pose takes and the face track (expression / blend changes) of one actor in one shot."""
    base = "wave" if a.action == "wave" and a.pose == "stand" else a.pose
    fps = timing.fps
    seed = f"{a.id}:{timing.index}"
    takes: list[Take] = []
    faces: list[tuple[float, Face]] = [(0.0, (a.expr, a.mix))]
    lead = EXPR_LEAD_FRAMES / fps
    for k in sorted(a.keys, key=lambda key: resolve_time(key.at, timing, text)):
        tk = resolve_time(k.at, timing, text)
        if k.pose is not None:
            # the key word lands on the take's main move: anticipation (and a double take's glance) come before it
            takes.append(Take(max(0.0, tk - take_timing(k.take, fps)["action"]), tk, resolve_pose(k.pose), k.take))
        if k.expr is not None or k.mix is not None:
            faces.append((max(0.0, tk - lead), (k.expr or faces[-1][1][0], k.mix)))
    return PoseTrack(resolve_pose(base), tuple(takes), seed, fps), sorted(faces, key=lambda f: f[0])  # type: ignore[arg-type]


def speaker_ids(shot: Shot) -> set[str]:
    """Actors whose mouth is lip-synced: `speaks: true`, every `talk` actor, else the first actor of a shot that
    quotes a line (the doubter / the hero saying it); `speaks: false` always mutes."""
    out = {a.id for a in shot.actors if a.speaks or (a.speaks is None and a.action == "talk")}
    if not out and shot.actors and QUOTED_RE.search(shot.text) and shot.actors[0].speaks is None:
        out.add(shot.actors[0].id)
    return out


def quote_windows(shot: Shot, words: Sequence[Word]) -> list[tuple[float, float]]:
    """Shot-local (start, end) of each quoted line, from the spoken words (TTS tokens mapped onto the text)."""
    spans = [m.span() for m in QUOTED_RE.finditer(shot.text)]
    toks = list(re.finditer(r"\S+", shot.text))
    if not spans or not words or not toks:
        return []
    n, m = len(toks), len(words)
    out: list[tuple[float, float]] = []
    for a, b in spans:
        idx = [i for i, t in enumerate(toks) if t.start() < b and t.end() > a]
        if idx:
            i, j = idx[0], idx[-1]
            out.append((words[min(m - 1, i * m // n)].start, words[min(m - 1, max(i * m // n, (j + 1) * m // n - 1))].end))
    return out


def emphasis_times(film: Film, timing: ShotTiming) -> list[float]:
    """Shot-local start times of the caption keywords and numbers spoken in this shot (brow raises)."""
    keys = {word_key(k) for k in film.captions.keywords}
    return [w.start for w in timing.words
            if word_key(w.text) in keys or any(c.isdigit() for c in w.text)]


def _speaking(words: Sequence[Word], t: float) -> float:
    for w in words:
        if w.start <= t < w.end:
            return 0.45 + 0.4 * abs(math.sin((t - w.start) * 19.0))
    return 0.0


def work_layer(t: float, kind: str, seed: str) -> Pose:
    """Additive arm cycle: 'pump' = both hands push a lever down and up; 'work' = the near arm hammers/turns."""
    ph = hash01(seed, "work") * 2.1  # stable across processes (str hash() is salted: renders would never cache)
    s = 0.5 + 0.5 * math.sin(2 * math.pi * WORK_HZ[kind] * t + ph)
    if kind == "pump":
        return {"sh_f": 38 * s - 10, "sh_b": 38 * s - 10, "el_f": 30 * (1 - s), "el_b": 30 * (1 - s),
                "torso": 7 * s, "y": 0.012 * s}
    return {"sh_f": 70 * s - 20, "el_f": 55 * s, "torso": 3 * s, "head": 4 * s}


def actor_track(film: Film, shot: Shot, a: ActorShot, timing: ShotTiming, cam: CameraTrack,
                paths: dict[str, ActorPath], envelope: Sequence[float] | None = None) -> ActorTrack:
    fps = film.format.fps
    member = film.cast[a.id]
    H = member.height
    prop = Proportions.preset(member.look.proportions)
    path = paths[a.id]
    track_p, faces = _pose_track(a, timing, shot.text)
    style = a.gait or member.gait
    speaking = a.id in speaker_ids(shot)
    quotes = quote_windows(shot, timing.words)
    talking = a.action == "talk"
    lip_windows = [(w.start, w.end) for w in timing.words] if talking else quotes
    emph = emphasis_times(film, timing)
    width, height = film.format.width, film.format.height
    mid = cam.rows[min(len(cam.rows) - 1, timing.frames // 2)]
    facing = _facing(a, shot, mid, paths, (timing.frames // 2) / fps, width, height)
    world = film.sets[shot.set].world
    preset = shot.light or str(world.get("preset", "day"))
    az = float(world.get("sun_azimuth", SUN[preset][0]))  # type: ignore[arg-type]
    el = float(world.get("sun_elevation", SUN[preset][1]))  # type: ignore[arg-type]
    seed = f"{a.id}:{shot.index}"
    track: list[list[float]] = []
    cards: list[CardFrame] = []
    max_px = 0.0
    arrive = path.arrive
    snap = SNAP_FRAMES / fps

    def travel(t: float) -> float:
        """Signed travel along screen x in character heights + body lean (drives the sway spring)."""
        gx, gy = path.ground(t)
        d = math.hypot(gx - path.start[0], gy - path.start[1]) / H
        extra = 0.0
        if path.speed <= 0 and track_p.takes:
            pz = track_p.at(t, False)
            extra = 0.012 * pz.get("torso", 0.0) + 0.6 * pz.get("x", 0.0)
        return facing * d + extra

    prev_pose: Pose | None = None
    for k in range(timing.rendered):
        t = k / fps
        gx, gy = path.ground(t)
        z = 0.0
        ik = None
        moving = path.speed > 0 and t < arrive
        if moving:
            m = gait(t, path.speed, a.action, prop, style=style)
            pose, ik = m.pose, m.ik
        elif path.speed > 0:
            pose = pose_at([pose_key(arrive, gait(arrive, path.speed, a.action, prop, style=style).pose, "linear"),
                            pose_key(arrive + snap, track_p.at(t), "out_back")], t)
            pose = apply_layers(pose, breathe(t, seed))
        elif a.action == "jump":
            pose = dict(jump(t, t0=0.3).pose)
            z = -pose["y"] * H  # lift the card in the world instead of drawing outside its box
            pose["y"] = 0.0
        elif a.action == "fall":
            pose = fall_down(t, t0=0.3).pose
        else:
            pose = apply_layers(track_p.at(t), breathe(t, seed))
        if a.action == "talk":
            pose = apply_layers(pose, talk_gesture(t, seed))
        elif a.action == "wave":
            pose = apply_layers(pose, wave_layer(t))
        elif a.action == "nod":
            pose = apply_layers(pose, nod_layer(t, 0.3), nod_layer(t, timing.duration * 0.55))
        elif a.action in WORK_HZ:
            pose = apply_layers(pose, work_layer(t, a.action, seed))
        if a.facing == "camera":
            pose = dict(pose) | {"front": 1.0}
        film_t = timing.start + t
        lead = LIP_LEAD_FRAMES / fps
        mouth, viseme = 0.0, None
        if speaking and any(w0 - lead <= t < w1 for w0, w1 in lip_windows):
            if envelope:
                viseme = viseme_at(film_t + lead, list(envelope), fps)
                mouth = mouth_at(film_t + lead, list(envelope), fps)
            else:
                mouth = _speaking(timing.words, t + lead)
        expr, mix = [f for tk, f in faces if tk <= t + 1e-9][-1]  # faces[0] sits at t=0
        look = (0.0, 0.0)
        if not moving and not track_p.busy(t) and a.action not in ("jump", "fall"):
            look = eye_darts(film_t, seed, DART_GAP_S, DART_AMP, fps)  # saccades in holds, never mid-move
        row = cam.rows[k]
        face = FaceState(expr, look_x=look[0], look_y=look[1], blink=blink_at(film_t, a.id, 1.4, 4 / fps),
                         mouth=mouth, mix=mix, brow=brow_raise_at(t, emph), viseme=viseme)
        sway = follow_through(travel, t, SWAY_GAIN) if (path.speed > 0 or track_p.takes) else 0.0
        smear = smear_amount(prev_pose, pose, prop) if prev_pose is not None and ik is None else 0.0
        smear = smear if smear >= SMEAR_MIN else 0.0
        cards.append(CardFrame(pose=pose, facing=facing, face=face, ik=ik,
                               light=screen_light(az, el, row[0:3], row[3:6]), shade=0.45, sway=round(sway, 4),
                               smear_from=prev_pose if smear else None, smear=round(smear, 3), t=round(film_t, 4),
                               prop=a.prop, prop_text=a.prop_text))
        prev_pose = pose
        track.append([gx, gy, z, 1.0])
        feet = project(row, (gx, gy, z), width, height)
        head = project(row, (gx, gy, z + H), width, height)
        if math.isfinite(feet[1]) and math.isfinite(head[1]):
            max_px = max(max_px, abs(feet[1] - head[1]))
    card_px = int(min(1400, max(256, round(max_px * 1.15))))
    return ActorTrack(a.id, H, card_px, track, cards)


# ---------------------------------------------------------------- shot plans
@dataclass
class ShotPlan:
    shot: Shot
    timing: ShotTiming
    camera: CameraTrack
    actors: list[ActorTrack]
    world: dict[str, object]
    items: list[dict[str, object]]
    meta: dict[str, object] = field(default_factory=dict)
    states: list[dict[str, object]] = field(default_factory=list)  # [{id, channel, frames}] story props
    movers: list[dict[str, object]] = field(default_factory=list)  # [{id, frames: [[x, y, z, yaw]]}]

    def subject_px(self, k: int, width: int, height: int) -> tuple[float, float]:
        """Screen position of the camera's aim point at rendered frame k (fx anchor)."""
        x, y, _ = project(self.camera.rows[k], self.camera.aim[k], width, height)
        return (x, y) if math.isfinite(x) and math.isfinite(y) else (width / 2, height / 2)

    def plan_dict(self, film: Film, card_dirs: dict[str, Path], frames: Sequence[int] | None = None,
                  width: int | None = None, height: int | None = None) -> dict[str, object]:
        """build.py plan; `frames` limits it to those rendered frames (0-based), e.g. one still."""
        ks = list(frames) if frames is not None else list(range(self.timing.rendered))
        return {
            "fps": film.format.fps, "frame_count": len(ks),
            "width": width or film.format.width, "height": height or film.format.height,
            "quality": film.quality, "world": self.world, "set": self.items,
            "frame_offset": self.timing.first_frame + (ks[0] if ks else 0),
            "states": [st | {"frames": [st["frames"][k] for k in ks]} for st in self.states],  # type: ignore[index]
            "movers": [mv | {"frames": [mv["frames"][k] for k in ks]} for mv in self.movers],  # type: ignore[index]
            "characters": [{"id": a.id, "card_dir": str(card_dirs[a.id]), "frames": len(ks), "height": a.height,
                            "track": [a.track[k] for k in ks]} for a in self.actors],
            # no EEVEE motion blur: with a dressed set (100+ objects) Blender 5.3 crashed in render_read_result on most
            # launches with blur on and never with it off (bisected 2026-11-25: no single prop type, it scales with
            # the object count); STICKSTUDIO_MOTION_BLUR=0.35 opts back in
            "camera": {"frames": [self.camera.rows[k] for k in ks], "motion_blur": MOTION_BLUR if len(ks) > 1 else 0.0},
        }


def _cameras(film: Film, timings: Sequence[ShotTiming]) -> list[tuple[dict[str, ActorPath], CameraTrack]]:
    out: list[tuple[dict[str, ActorPath], CameraTrack]] = []
    for tm in timings:
        shot = film.shots[tm.index]
        paths = {a.id: actor_path(a, film.cast[a.id].height, tm.duration) for a in shot.actors}
        start = None
        if shot.camera.continue_:
            if not out or timings[len(out) - 1].index != tm.index - 1:
                raise ValueError(f"shot {tm.index}: camera.continue needs the plan of shot {tm.index - 1}")
            prev_tm, (_, prev_cam) = timings[len(out) - 1], out[-1]
            start = prev_cam.rows[min(prev_tm.frames, len(prev_cam.rows) - 1)]
        out.append((paths, camera_track(film, shot, tm, paths, start)))
    return out


def dress(film: Film, timings: Sequence[ShotTiming],
          cams: Sequence[tuple[dict[str, ActorPath], CameraTrack]]) -> Dressing:
    """Closed world + set dressing + extras for every set (stickstudio/dress.py), from the planned cameras."""
    views = []
    for tm, (paths, cam) in zip(timings, cams):
        shot = film.shots[tm.index]
        pts = [p.ground(tm.duration * q) for p in paths.values() for q in (0.0, 0.5, 1.0)]
        views.append(ShotView(tm.index, shot.set, shot.camera.type, cam.rows, cam.aim, pts, film.format.width,
                              film.format.height))
    sets = {sid: ([dict(i) for i in st.items], st.dress, st.density) for sid, st in film.sets.items()
            if any(film.shots[tm.index].set == sid for tm in timings)}
    presets = {sid: str(st.world.get("preset", "day")) for sid, st in film.sets.items()}
    return dress_film(sets, views, presets)


def _state_tracks(film: Film, timings: Sequence[ShotTiming],
                  dressing: Dressing) -> tuple[dict[int, list[dict[str, object]]], dict[int, list[dict[str, object]]]]:
    """Per shot: story-state frame arrays (spec 'changes', carried across shots of the same set) and movers."""
    from .actions import get_ease

    ease = get_ease("in_out_cubic")
    used = {(film.shots[tm.index].set, c.id, ch) for tm in timings for c in film.shots[tm.index].changes
            for ch, _ in c.to}
    state: dict[tuple[str, str, str], object] = {}
    for sid, iid, ch in sorted(used):  # set order is salted per process: sort so plans (and caches) are stable
        item = next(it for it in film.sets[sid].items if str(it.get("id")) == iid)
        default = {"value": 0.15 if item.get("type") == "gauge" else 0.0,
                   "crack_len": 1.0 if "crack" in item else 0.0, "rip": 1.0 if item.get("rip") else 0.0,
                   "yaw": 0.0, "z": 0.0}.get(ch)
        state[(sid, iid, ch)] = list(item["at"]) if ch == "at" else float(item.get(ch, default))  # type: ignore[arg-type]
    states: dict[int, list[dict[str, object]]] = {}
    movers: dict[int, list[dict[str, object]]] = {}
    for tm in timings:
        shot = film.shots[tm.index]
        n = tm.rendered
        chans: dict[tuple[str, str], list[object]] = {}
        for (sid, iid, ch), v in state.items():
            if sid == shot.set:
                chans[(iid, ch)] = [v] * n
        for c in sorted(shot.changes, key=lambda c: resolve_time(c.at, tm, shot.text)):
            t0 = resolve_time(c.at, tm, shot.text)
            for ch, target in c.to:
                arr = chans[(c.id, ch)]
                v0 = arr[min(n - 1, max(0, round(t0 * tm.fps)))]
                for k in range(n):
                    q = 1.0 if c.dur <= 0 else ease(max(0.0, min(1.0, (k / tm.fps - t0) / c.dur)))
                    if k / tm.fps < t0:
                        continue
                    if ch == "at":
                        arr[k] = [float(a) + (float(b) - float(a)) * q for a, b in zip(v0, target)]  # type: ignore[arg-type, call-overload]
                    else:
                        arr[k] = float(v0) + (float(target) - float(v0)) * q  # type: ignore[arg-type]
                if tm.frames - 1 < n:
                    state[(shot.set, c.id, ch)] = arr[min(n - 1, tm.frames - 1)]
        rows: list[dict[str, object]] = []
        mv: dict[str, list[list[float]]] = {}
        for (iid, ch), arr in chans.items():
            if ch in ("at", "yaw", "z"):
                item = next(it for it in film.sets[shot.set].items if str(it.get("id")) == iid)
                base = mv.setdefault(iid, [[float(item["at"][0]), float(item["at"][1]),  # type: ignore[index]
                                            float(item.get("z", 0.0)), float(item.get("yaw", 0.0))]  # type: ignore[arg-type]
                                           for _ in range(n)])
                for k in range(n):
                    if ch == "at":
                        base[k][0], base[k][1] = (float(v) for v in arr[k])  # type: ignore[union-attr]
                    elif ch == "z":
                        base[k][2] = float(arr[k])  # type: ignore[arg-type]
                    else:
                        base[k][3] = float(arr[k])  # type: ignore[arg-type]
            else:
                rows.append({"id": iid, "channel": ch, "frames": [round(float(v), 4) for v in arr]})  # type: ignore[arg-type]
        veh = dressing.vehicles.get(shot.set)
        if veh is not None:
            mv[str(veh["id"])] = vehicle_frames(veh, tm.start, n, tm.fps)
        states[tm.index] = rows
        movers[tm.index] = [{"id": iid, "frames": fr} for iid, fr in mv.items()]
    return states, movers


def plan_film(film: Film, timings: Sequence[ShotTiming], envelope: Sequence[float] | None = None,
              dressing: Dressing | None = None) -> list[ShotPlan]:
    """Plan every shot in order: cameras, then the closed, dressed world, then acting (actors + extras), story
    states and movers. `dressing` reuses an earlier dress() result (storyboard subsets)."""
    cams = _cameras(film, timings)
    dz = dressing if dressing is not None else dress(film, timings, cams)
    states, movers = _state_tracks(film, timings, dz)
    plans: list[ShotPlan] = []
    for tm, (paths, cam) in zip(timings, cams):
        shot = film.shots[tm.index]
        extras = dz.extras.get(tm.index, [])
        xfilm = film
        ex_shots: list[ActorShot] = []
        if extras:
            cast = dict(film.cast)
            for e in extras:
                cast[e.id] = CastMember(e.id, Look.from_spec(e.look), e.height)
                ex_shots.append(ActorShot(e.id, e.at, e.facing, e.pose, "neutral", e.action, speaks=False))
            xfilm = replace(film, cast=cast)
            paths = paths | {a.id: actor_path(a, e.height, tm.duration) for a, e in zip(ex_shots, extras)}
            xshot = replace(shot, actors=shot.actors + tuple(ex_shots))
        else:
            xshot = shot
        actors = [actor_track(xfilm, xshot, a, tm, cam, paths, envelope) for a in shot.actors]
        for a in ex_shots:
            tr = actor_track(xfilm, xshot, a, tm, cam, paths, None)
            actors.append(replace(tr, look=xfilm.cast[a.id].look, extra=True))
        st = film.sets[shot.set]
        world = dict(st.world)
        world["preset"] = shot.light or str(world.get("preset", "day"))
        items = [dict(i) for i in dz.items.get(shot.set, st.items)] + [dict(i) for i in dz.fg.get(tm.index, [])]
        plans.append(ShotPlan(shot, tm, cam, actors, world, items,
                              {"camera": shot.camera.type, "move": shot_move(film, shot),
                               "roll": shot_roll(film, shot), "card_px": {a.id: a.card_px for a in actors},
                               "extras": [a.id for a in actors if a.extra],
                               "props": sum(1 for i in items if i.get("dressed"))},
                              states.get(tm.index, []), movers.get(tm.index, [])))
    return plans


def plan_shot(film: Film, timing: ShotTiming, envelope: Sequence[float] | None = None,
              prev: ShotPlan | None = None) -> ShotPlan:
    """Plan one shot alone (no other shots: the dresser sees only this one). Prefer plan_film."""
    sub = replace(film, shots=tuple(replace(s, camera=replace(s.camera, continue_=False)) if s.index == timing.index
                                    else s for s in film.shots))
    if film.shots[timing.index].camera.continue_ and (prev is None or prev.timing.index != timing.index - 1):
        raise ValueError(f"shot {timing.index}: camera.continue needs the plan of shot {timing.index - 1}")
    if prev is not None and film.shots[timing.index].camera.continue_:
        return plan_film(film, [prev.timing, timing], None if envelope is None else envelope)[-1]
    return plan_film(sub, [timing], envelope)[0]


def look_of(film: Film, a: ActorTrack) -> Look:
    return a.look if a.look is not None else film.cast[a.id].look


def write_shot(sp: ShotPlan, film: Film, shot_dir: Path, frames: Sequence[int] | None = None,
               width: int | None = None, height: int | None = None) -> Path:
    """Write card sequences + plan.json for a shot (or for a subset of its frames); returns the plan path."""
    shot_dir = shot_dir.resolve()  # Blender runs with its own working directory
    ks = list(frames) if frames is not None else list(range(sp.timing.rendered))
    scale = (height or film.format.height) / film.format.height
    dirs: dict[str, Path] = {}
    for a in sp.actors:
        px = int(min(1400, max(256, round(a.card_px * scale)))) if scale != 1 else a.card_px
        if a.extra:
            px = int(min(px, 512))  # background extras are small and often blurred
        dirs[a.id] = write_card_sequence(shot_dir / "cards" / a.id, look_of(film, a), [a.cards[k] for k in ks],
                                         card_px=px)
    return write_plan(sp.plan_dict(film, dirs, frames, width, height), shot_dir / "plan.json")
