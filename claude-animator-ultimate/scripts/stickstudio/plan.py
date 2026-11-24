"""Film planner: shot timing from word timings, camera presets + moves, actor pose tracks, and per-shot Blender plans.

Pure functions of (film, word timings, voice envelope) up to `write_shot`, which writes the card PNG sequences and
the plan JSON consumed by scripts/blender/build.py. Camera rules follow references/look-research.md: glides are
smootherstep over the whole shot, every frame creeps in (lens zoom 0.15-0.25 %/frame), reveal/twist shots roll
4.5 deg, impact shakes flip sign every frame and decay over 7 frames, DOF only on close shots.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from .actions import (
    PoseKey,
    apply_layers,
    blink_at,
    breathe,
    fall_down,
    gait,
    jump,
    mouth_at,
    nod_layer,
    pose_at,
    pose_key,
    talk_gesture,
    wave_layer,
)
from .blender import CardFrame, camera_row, facing_on_screen, screen_light, write_card_sequence, write_plan
from .captions import Word
from .figure import FaceState
from .lint import REVEAL_RE
from .poses import resolve_pose
from .retention import PUNCH_FRAMES, PUNCH_SCALE
from .rig import Pose, Proportions
from .spec import WORD_PREFIX, ActorShot, Film, Shot, Time, word_key

Vec = tuple[float, float, float]

# build.py sets sensor_fit VERTICAL for portrait frames, which uses Blender's default sensor_height of 24 mm
# (checked with Camera.view_frame in Blender 5.3); landscape frames fit the 36 mm sensor_width.
SENSOR_V_MM = 24.0
SENSOR_H_MM = 36.0
# sun azimuth/elevation per light preset; must match PRESETS in scripts/blender/build.py
SUN: dict[str, tuple[float, float]] = {"day": (75.0, 48.0), "golden": (6.0, 7.0), "overcast": (60.0, 60.0),
                                       "night": (220.0, 35.0), "studio": (40.0, 50.0)}
LEAD_S = 0.15  # silence before a sentence's first word inside its shot
TAIL_S = 0.2
END_TAIL_S = 0.6  # the last shot holds a little longer (payoff image)
WORDS_PER_S = 3.6  # timing estimate without a voice track
SNAP_FRAMES = 5
EYE = 0.87  # eye height / character height (cartoon proportions)
CREEP_HOLD = 0.0025  # lens zoom per frame on static shots
CREEP_MOVE = 0.0015  # on top of a camera move
ROLL_DEG = 4.5
SHAKE_FRAMES = 7
SHAKE_AMP = 0.015  # fraction of the frame height at the subject
DOF_FSTOP = 2.0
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
    "mcu": Preset(2.1, 0.86, 0.8, 50, 0.12, "push_in"),
    "reaction": Preset(1.85, 0.88, 0.82, 55, -0.25, "push_in"),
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


# ---------------------------------------------------------------- timing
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
            step = 1.0 / WORDS_PER_S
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
    twist = film.music.stop_at_shot == shot.index or REVEAL_RE.search(shot.text) is not None
    return ROLL_DEG if twist else 0.0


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
    width, height = film.format.width, film.format.height
    rows: list[list[float]] = []
    aims: list[Vec] = []
    for k in range(n):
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
        s = smootherstep(t / dur) if dur > 0 else 1.0
        p, tg = _apply_move(pos, aim, move, s)
        lens = lens0 * (1 + creep) ** k
        roll = roll_to * s
        if start is not None:  # continue: begin exactly on the previous camera, glide into this framing
            w = 1 - smootherstep(k / glide_n)
            p, tg = _add(p, _sub(start[0:3], p), w), _add(tg, _sub(start[3:6], tg), w)
            lens += (start[6] - lens) * w
            roll += (start[7] - roll) * w
        if punch_k is not None and 0 <= k - punch_k <= PUNCH_FRAMES:
            lens *= 1 + PUNCH_SCALE * math.sin(math.pi * (k - punch_k) / PUNCH_FRAMES)
        if shake_k is not None and 0 <= k - shake_k < SHAKE_FRAMES:
            j = k - shake_k
            depth = math.dist(p, tg)
            amp = SHAKE_AMP * frame_height_at(lens, depth, width, height) * (1 - j / SHAKE_FRAMES)
            sign = 1.0 if j % 2 == 0 else -1.0
            _, right, up = camera_basis(camera_row(p, tg, lens, roll))
            jolt = _add(_add((0, 0, 0), up, sign * amp), right, sign * amp * 0.6)
            p, tg = _add(p, jolt), _add(tg, jolt)
        if dof and subject:
            ex, ey = paths[subject].ground(t)
            focus = math.dist(p, (ex, ey, EYE * unit))
        else:
            focus = 0.0
        rows.append(camera_row(p, tg, lens, roll, DOF_FSTOP if dof else 0.0, focus))
        aims.append(aim)
    return CameraTrack(rows, aims, subject)


# ---------------------------------------------------------------- actor frames
@dataclass(frozen=True)
class ActorTrack:
    id: str
    height: float
    card_px: int
    track: list[list[float]]  # [x, y, z, visible] per rendered frame
    cards: list[CardFrame]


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


def _pose_track(a: ActorShot, timing: ShotTiming, text: str) -> tuple[list[PoseKey], list[tuple[float, str]]]:
    base = "wave" if a.action == "wave" and a.pose == "stand" else a.pose
    keys = [pose_key(0.0, base)]  # type: ignore[arg-type]
    exprs: list[tuple[float, str]] = [(0.0, a.expr)]
    snap = SNAP_FRAMES / timing.fps
    prev: Pose = resolve_pose(base)  # type: ignore[arg-type]
    for k in sorted(a.keys, key=lambda key: resolve_time(key.at, timing, text)):
        tk = resolve_time(k.at, timing, text)
        if k.pose is not None:
            nxt = resolve_pose(k.pose)  # type: ignore[arg-type]
            keys += [pose_key(tk, prev, "linear"), pose_key(tk + snap, nxt, "out_back")]
            prev = nxt
        if k.expr is not None:
            exprs.append((tk, k.expr))
    return keys, sorted(exprs)


def _speaking(words: Sequence[Word], t: float) -> float:
    for w in words:
        if w.start <= t < w.end:
            return 0.45 + 0.4 * abs(math.sin((t - w.start) * 19.0))
    return 0.0


def actor_track(film: Film, shot: Shot, a: ActorShot, timing: ShotTiming, cam: CameraTrack,
                paths: dict[str, ActorPath], envelope: Sequence[float] | None = None) -> ActorTrack:
    fps = film.format.fps
    member = film.cast[a.id]
    H = member.height
    prop = Proportions.preset(member.look.proportions)
    path = paths[a.id]
    keys, exprs = _pose_track(a, timing, shot.text)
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
    for k in range(timing.rendered):
        t = k / fps
        gx, gy = path.ground(t)
        z = 0.0
        ik = None
        if path.speed > 0 and t < arrive:
            m = gait(t, path.speed, a.action, prop)
            pose, ik = m.pose, m.ik
        elif path.speed > 0:
            pose = pose_at([pose_key(arrive, gait(arrive, path.speed, a.action, prop).pose, "linear"),
                            pose_key(arrive + snap, pose_at(keys, t), "out_back")], t)
            pose = apply_layers(pose, breathe(t, seed))
        elif a.action == "jump":
            pose = dict(jump(t, t0=0.3).pose)
            z = -pose["y"] * H  # lift the card in the world instead of drawing outside its box
            pose["y"] = 0.0
        elif a.action == "fall":
            pose = fall_down(t, t0=0.3).pose
        else:
            pose = apply_layers(pose_at(keys, t), breathe(t, seed))
        if a.action == "talk":
            pose = apply_layers(pose, talk_gesture(t, seed))
        elif a.action == "wave":
            pose = apply_layers(pose, wave_layer(t))
        elif a.action == "nod":
            pose = apply_layers(pose, nod_layer(t, 0.3), nod_layer(t, timing.duration * 0.55))
        if a.facing == "camera":
            pose = dict(pose) | {"front": 1.0}
        film_t = timing.start + t
        if a.action == "talk":
            mouth = mouth_at(film_t, list(envelope), fps) if envelope else _speaking(timing.words, t)
        else:
            mouth = 0.0
        expr = [e for tk, e in exprs if tk <= t + 1e-9][-1]  # exprs[0] sits at t=0
        row = cam.rows[k]
        face = FaceState(expr, blink=blink_at(film_t, a.id, 1.4, 4 / fps), mouth=mouth)
        cards.append(CardFrame(pose=pose, facing=facing, face=face, ik=ik,
                               light=screen_light(az, el, row[0:3], row[3:6]), shade=0.45))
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
            "characters": [{"id": a.id, "card_dir": str(card_dirs[a.id]), "frames": len(ks), "height": a.height,
                            "track": [a.track[k] for k in ks]} for a in self.actors],
            "camera": {"frames": [self.camera.rows[k] for k in ks], "motion_blur": 0.35},
        }


def plan_shot(film: Film, timing: ShotTiming, envelope: Sequence[float] | None = None,
              prev: ShotPlan | None = None) -> ShotPlan:
    """Plan one shot; `prev` (the previous shot's plan) is needed when its camera has `continue`."""
    shot = film.shots[timing.index]
    paths = {a.id: actor_path(a, film.cast[a.id].height, timing.duration) for a in shot.actors}
    start = None
    if shot.camera.continue_:
        if prev is None or prev.timing.index != timing.index - 1:
            raise ValueError(f"shot {timing.index}: camera.continue needs the plan of shot {timing.index - 1}")
        start = prev.camera.rows[min(prev.timing.frames, len(prev.camera.rows) - 1)]
    cam = camera_track(film, shot, timing, paths, start)
    actors = [actor_track(film, shot, a, timing, cam, paths, envelope) for a in shot.actors]
    st = film.sets[shot.set]
    world = dict(st.world)
    world["preset"] = shot.light or str(world.get("preset", "day"))
    return ShotPlan(shot, timing, cam, actors, world, [dict(i) for i in st.items],
                    {"camera": shot.camera.type, "move": shot_move(film, shot), "roll": shot_roll(film, shot),
                     "card_px": {a.id: a.card_px for a in actors}})


def plan_film(film: Film, timings: Sequence[ShotTiming], envelope: Sequence[float] | None = None) -> list[ShotPlan]:
    """Plan every shot in order (camera.continue reads the previous shot's camera)."""
    plans: list[ShotPlan] = []
    for tm in timings:
        plans.append(plan_shot(film, tm, envelope, plans[-1] if plans else None))
    return plans


def write_shot(sp: ShotPlan, film: Film, shot_dir: Path, frames: Sequence[int] | None = None,
               width: int | None = None, height: int | None = None) -> Path:
    """Write card sequences + plan.json for a shot (or for a subset of its frames); returns the plan path."""
    shot_dir = shot_dir.resolve()  # Blender runs with its own working directory
    ks = list(frames) if frames is not None else list(range(sp.timing.rendered))
    scale = (height or film.format.height) / film.format.height
    dirs: dict[str, Path] = {}
    for a in sp.actors:
        px = int(min(1400, max(256, round(a.card_px * scale)))) if scale != 1 else a.card_px
        dirs[a.id] = write_card_sequence(shot_dir / "cards" / a.id, film.cast[a.id].look, [a.cards[k] for k in ks],
                                         card_px=px)
    return write_plan(sp.plan_dict(film, dirs, frames, width, height), shot_dir / "plan.json")
