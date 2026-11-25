"""Automatic foley from planner data -> ``mix.Cue`` lists (film time, stereo pan from screen x).

Detected per actor and shot:
- footsteps: every gait foot plant (a foot's clearance goes from > 0 to 0), surface-specific sound,
  running steps (swing clearance > 0.11 heights) 2 dB hotter, the back foot 1 dB softer;
- cloth swish: peaks of joint angular speed over ``swish_deg_s`` outside locomotion (fast pose snaps);
- body fall: the whole-body rotation ``rot`` hitting a turning point / abrupt stop while tilted >= 45 deg
  at >= 120 deg/s (first contact full level, out_bounce re-contacts within 0.6 s at -9 dB);
- landing: feet height ``z`` returning to the ground after a jump (both feet, 30 ms apart);
- object hits: explicit ``events`` (hit / thud / clang / glass / splash / fall / land).

Input: one plain dict per actor of the shot (``ActorFoley``); every per-frame list has one entry per
rendered frame of the shot, frame k at ``start + k / fps`` seconds of the film::

    {"id": "hero",
     "x": [0.42, 0.43, ...],          # screen x of the feet, 0 = left edge .. 1 = right edge; None = off screen
     "lift": [[0.0, 0.05], ...],      # front/back foot clearance in character heights (0 = planted);
                                      #   None for frames whose feet are not driven by a gait
     "pose": [{"torso": 4.0, ...}],   # optional: rig Pose per frame (joint angles in degrees, "rot" = body)
     "z": [0.0, ...],                 # optional: feet height above ground, metres (jumps)
     "weight": 1.0,                   # optional: loudness scale (2 = twice as heavy -> +6 dB)
     "surface": "wood",               # optional: per-actor surface override
     "events": [{"t": 1.2, "kind": "hit", "strength": 1.0, "x": 0.5}]}   # optional, t in shot seconds

``tracks_from_plan(shot_plan, width, height)`` builds this from a ``plan.ShotPlan``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import math
from typing import Any, NotRequired, TypedDict
import zlib

from .mix import Cue
from .sfx import SURFACES


class FoleyEvent(TypedDict):
    t: float
    kind: str
    strength: NotRequired[float]
    x: NotRequired[float]


class ActorFoley(TypedDict):
    id: str
    x: list[float | None]
    lift: list[list[float] | None]
    pose: NotRequired[list[dict[str, float]]]
    z: NotRequired[list[float]]
    weight: NotRequired[float]
    surface: NotRequired[str]
    events: NotRequired[list[FoleyEvent]]


EVENT_SOUNDS: dict[str, str] = {"hit": "impact", "thud": "thunk", "clang": "metal_clang", "glass": "glass_crack",
                                "splash": "water_splash_big", "fall": "body_fall", "land": "body_fall"}
SWISH_JOINTS = ("sh_f", "sh_b", "el_f", "el_b", "torso", "head", "hip_f", "hip_b", "kn_f", "kn_b", "rot")
STEP_DB, SWISH_DB, FALL_DB, LAND_DB = -9.0, -12.0, 0.0, -4.0  # relative to the mix's automatic SFX level
PLANT_EPS = 1e-4  # character heights
RUN_LIFT = 0.11  # swing clearance above this = running (actions.GAITS: walk 0.07, run 0.16)


def _seed(*parts: object) -> int:
    return zlib.crc32("/".join(map(str, parts)).encode("utf-8")) & 0x7FFFFFFF


def _pan(x: float | None) -> float:
    return 0.0 if x is None or not math.isfinite(x) else max(-0.8, min(0.8, (x - 0.5) * 1.6))


def _step_sound(surface: str) -> str:
    return "footstep" if surface == "floor" else f"footstep_{surface}"


def _frames(track: Mapping[str, Any], key: str, n: int) -> list[Any] | None:
    v = track.get(key)
    if v is None:
        return None
    if len(v) != n:
        raise ValueError(f"foley track {track.get('id')!r}: '{key}' has {len(v)} frames, 'x' has {n}")
    return list(v)


def _footsteps(tid: str, xs: list[float | None], lift: list[Any], fps: float, start: float, surface: str,
               wdb: float) -> list[Cue]:
    plants: list[tuple[int, int, float]] = []  # (frame, leg, highest clearance of the swing that ended)
    swing = [0.0, 0.0]
    for k in range(1, len(lift)):
        cur, prev = lift[k], lift[k - 1]
        if cur is None or prev is None:
            swing = [0.0, 0.0]
            continue
        for leg in (0, 1):
            swing[leg] = max(swing[leg], prev[leg])
            if cur[leg] <= PLANT_EPS < prev[leg]:
                plants.append((k, leg, swing[leg]))
                swing[leg] = 0.0
    cues: list[Cue] = []
    for k, leg, peak in sorted(plants):
        run = peak > RUN_LIFT
        gain = STEP_DB + wdb + (2.0 if run else 0.0) + (-1.0 if leg else 0.0)
        cues.append(Cue(_step_sound(surface), start + k / fps, gain, _seed(tid, "step", k, leg), None, _pan(xs[k])))
    return cues


def _swishes(tid: str, xs: list[float | None], pose: list[Mapping[str, float]], lift: list[Any] | None, fps: float,
             start: float, thresh: float, wdb: float) -> list[Cue]:
    speed = [0.0] * len(pose)
    for k in range(1, len(pose)):
        if lift is not None and (lift[k] is not None or lift[k - 1] is not None):
            continue  # locomotion arm swing is not a snap
        speed[k] = max(abs(pose[k].get(j, 0.0) - pose[k - 1].get(j, 0.0)) for j in SWISH_JOINTS) * fps
    peaks = [k for k in range(1, len(speed)) if speed[k] >= thresh and speed[k] >= speed[k - 1]
             and (k + 1 == len(speed) or speed[k] > speed[k + 1])]
    cues: list[Cue] = []
    last_t, last_v = -math.inf, 0.0
    for k in peaks:
        t = k / fps
        if t - last_t < 0.25:
            if speed[k] <= last_v:
                continue
            cues.pop()  # a faster peak inside the debounce window replaces the previous one
        gain = SWISH_DB + wdb + 6.0 * min(1.0, math.log2(speed[k] / thresh))
        cues.append(Cue("cloth_swish", start + max(0.0, t - 0.09), gain, _seed(tid, "swish", k), None, _pan(xs[k])))
        last_t, last_v = t, speed[k]
    return cues


def _falls(tid: str, xs: list[float | None], pose: list[Mapping[str, float]], fps: float, start: float,
           wdb: float) -> list[Cue]:
    rot = [p.get("rot", 0.0) for p in pose]
    cues: list[Cue] = []
    first = -math.inf
    last = -math.inf
    for k in range(1, len(rot)):
        w_in = (rot[k] - rot[k - 1]) * fps
        w_out = (rot[k + 1] - rot[k]) * fps if k + 1 < len(rot) else 0.0
        turning = w_in * w_out < 0 or abs(w_out) <= 0.35 * abs(w_in)
        if abs(rot[k]) < 45.0 or abs(w_in) < 120.0 or not turning:
            continue
        t = k / fps
        if t - last < 0.12:
            continue
        bounce = t - first < 0.6
        if not bounce:
            first = t
        last = t
        cues.append(Cue("body_fall", start + t, FALL_DB + wdb - (9.0 if bounce else 0.0), _seed(tid, "fall", k),
                        None, _pan(xs[k])))
    return cues


def _landings(tid: str, xs: list[float | None], z: list[float], fps: float, start: float, surface: str,
              wdb: float) -> list[Cue]:
    cues: list[Cue] = []
    for k in range(1, len(z)):
        if z[k - 1] > 0.01 and z[k] <= 0.005:
            t = start + k / fps
            snd = _step_sound(surface)
            cues += [Cue(snd, t, LAND_DB + wdb, _seed(tid, "land", k, 0), None, _pan(xs[k])),
                     Cue(snd, t + 0.03, LAND_DB - 2 + wdb, _seed(tid, "land", k, 1), None, _pan(xs[k]))]
    return cues


def _events(tid: str, events: Sequence[Mapping[str, Any]], xs: list[float | None], fps: float, start: float,
            wdb: float) -> list[Cue]:
    cues: list[Cue] = []
    for i, ev in enumerate(events):
        kind = str(ev.get("kind", ""))
        snd = EVENT_SOUNDS.get(kind)
        if snd is None:
            raise ValueError(f"foley track {tid!r} event {i}: unknown kind {kind!r}; known: {', '.join(EVENT_SOUNDS)}")
        t = float(ev["t"])
        if not (math.isfinite(t) and t >= 0):
            raise ValueError(f"foley track {tid!r} event {i}: t={t} must be a non-negative time")
        strength = float(ev.get("strength", 1.0))
        if not (math.isfinite(strength) and strength > 0):
            raise ValueError(f"foley track {tid!r} event {i}: strength={strength} must be > 0")
        k = min(len(xs) - 1, max(0, round(t * fps))) if xs else 0
        x = ev.get("x", xs[k] if xs else None)
        cues.append(Cue(snd, start + t, wdb + 20 * math.log10(strength), _seed(tid, "ev", i, kind), None, _pan(x)))
    return cues


def foley_cues(shot_actor_tracks: Sequence[Mapping[str, Any]], fps: float, surface: str = "stone", *,
               start: float = 0.0, swish_deg_s: float = 450.0) -> list[Cue]:
    """All foley cues for one shot's actors (see the module docstring for the input shape), sorted by time.

    ``start`` is the shot's start in film seconds (cue times are film times); ``surface`` is one of
    sfx.SURFACES (floor, grass, stone, wood, metal, water)."""
    if not (math.isfinite(fps) and fps > 0):
        raise ValueError(f"fps must be positive, got {fps}")
    if not (math.isfinite(start) and start >= 0):
        raise ValueError(f"start must be a non-negative film time, got {start}")
    cues: list[Cue] = []
    for i, tr in enumerate(shot_actor_tracks):
        tid = str(tr.get("id", i))
        surf = str(tr.get("surface", surface))
        if surf not in SURFACES:
            raise ValueError(f"foley track {tid!r}: unknown surface {surf!r}; known: {', '.join(SURFACES)}")
        xs = list(tr.get("x") or [])
        n = len(xs)
        weight = float(tr.get("weight", 1.0))
        if not (math.isfinite(weight) and weight > 0):
            raise ValueError(f"foley track {tid!r}: weight={weight} must be > 0")
        wdb = 20 * math.log10(weight)
        lift, pose, z = _frames(tr, "lift", n), _frames(tr, "pose", n), _frames(tr, "z", n)
        if lift is not None:
            cues += _footsteps(tid, xs, lift, fps, start, surf, wdb)
        if pose is not None:
            cues += _swishes(tid, xs, pose, lift, fps, start, swish_deg_s, wdb)
            cues += _falls(tid, xs, pose, fps, start, wdb)
        if z is not None:
            cues += _landings(tid, xs, z, fps, start, surf, wdb)
        cues += _events(tid, tr.get("events") or [], xs, fps, start, wdb)
    return sorted(cues, key=lambda c: c.t)


def tracks_from_plan(shot_plan: Any, width: int, height: int) -> list[ActorFoley]:
    """``ActorFoley`` dicts from a ``plan.ShotPlan`` (screen x via the shot camera, foot lift from each
    card's IK targets: lift = -ik_y - pose['y'], z from the world track)."""
    from .plan import project

    rows = shot_plan.camera.rows
    out: list[ActorFoley] = []
    for a in shot_plan.actors:
        xs: list[float | None] = []
        lifts: list[list[float] | None] = []
        poses: list[dict[str, float]] = []
        zs: list[float] = []
        for row, (gx, gy, gz, vis), card in zip(rows, a.track, a.cards):
            sx = project(row, (gx, gy, gz), width, height)[0]
            xs.append(sx / width if vis and math.isfinite(sx) else None)
            drop = float(card.pose.get("y", 0.0))
            lifts.append([max(0.0, -card.ik[leg][1] - drop) for leg in ("leg_f", "leg_b")] if card.ik else None)
            poses.append({k: float(v) for k, v in card.pose.items()})
            zs.append(float(gz))
        out.append({"id": a.id, "x": xs, "lift": lifts, "pose": poses, "z": zs})
    return out
