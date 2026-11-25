"""Foley: footsteps on gait plants, cloth swish on pose snaps, body falls, landings, events, plan adapter.

Run: python -X utf8 tests/test_foley.py
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from stickstudio import actions, foley, plan, sfx, spec  # noqa: E402
from stickstudio.mix import Cue  # noqa: E402

FPS = 30
EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "test-2shot.json"


def _gait_track(kind: str, speed: float, secs: float, x0: float = 0.1, x1: float = 0.9) -> dict[str, object]:
    n = int(secs * FPS)
    lifts, poses, xs = [], [], []
    for k in range(n):
        m = actions.gait(k / FPS, speed, kind)
        assert m.ik is not None
        drop = m.pose["y"]
        lifts.append([max(0.0, -m.ik[leg][1] - drop) for leg in ("leg_f", "leg_b")])
        poses.append(dict(m.pose))
        xs.append(x0 + (x1 - x0) * k / max(1, n - 1))
    return {"id": "hero", "x": xs, "lift": lifts, "pose": poses}


def _expected_plants(lifts: list[list[float]]) -> list[int]:
    return sorted(k for k in range(1, len(lifts)) for leg in (0, 1)
                  if lifts[k][leg] <= foley.PLANT_EPS < lifts[k - 1][leg])


def test_footsteps_land_on_every_plant_frame() -> None:
    tr = _gait_track("walk", 0.75, 4.0)
    cues = foley.foley_cues([tr], FPS, "grass", start=2.0)
    want = _expected_plants(tr["lift"])  # type: ignore[arg-type]
    steps = [c for c in cues if c.sound.startswith("footstep")]
    assert len(want) >= 8, want  # 4 s at 0.75 h/s, 0.31 h per step
    assert [round((c.t - 2.0) * FPS) for c in steps] == want, ([c.t for c in steps], want)
    assert all(c.sound == "footstep_grass" for c in steps)
    assert steps[0].pan < -0.3 and steps[-1].pan > 0.3, (steps[0].pan, steps[-1].pan)  # follows screen x
    assert len({c.seed for c in steps}) == len(steps)  # every step sounds different
    assert not [c for c in cues if c.sound == "cloth_swish"], "arm swing while walking must not swish"
    assert foley.foley_cues([tr], FPS, "grass", start=2.0) == cues  # deterministic


def test_run_steps_are_hotter_than_walk() -> None:
    walk = [c.gain_db for c in foley.foley_cues([_gait_track("walk", 0.75, 3.0)], FPS, "stone")]
    run = [c.gain_db for c in foley.foley_cues([_gait_track("run", 2.0, 3.0)], FPS, "stone")]
    assert walk and run
    assert max(run) - max(walk) == 2.0, (walk, run)


def test_swish_on_fast_snap_only() -> None:
    n = 60
    slow = [{"sh_f": 60.0 * k / FPS} for k in range(n)]  # 60 deg/s drift
    snap = [{"sh_f": 0.0 if k < 20 else min(120.0, (k - 20) * 30.0)} for k in range(n)]  # 900 deg/s for 4 frames
    xs: list[float | None] = [0.5] * n
    assert not foley.foley_cues([{"id": "a", "x": xs, "lift": [None] * n, "pose": slow}], FPS)
    cues = foley.foley_cues([{"id": "a", "x": xs, "lift": [None] * n, "pose": snap}], FPS)
    assert [c.sound for c in cues] == ["cloth_swish"], cues
    assert 20 / FPS - 0.1 <= cues[0].t <= 24 / FPS, cues[0].t


def test_body_fall_thud_and_quieter_bounces() -> None:
    n = 60
    poses = [dict(actions.fall_down(k / FPS, t0=0.3).pose) for k in range(n)]
    cues = [c for c in foley.foley_cues([{"id": "a", "x": [0.3] * n, "lift": [None] * n, "pose": poses}], FPS)
            if c.sound == "body_fall"]
    assert 1 <= len(cues) <= 3, cues
    first = cues[0]
    assert 0.8 <= first.t <= 1.0, first.t  # out_bounce first contact (rot -86 deg at frame 27)
    assert first.gain_db == 0.0 and all(c.gain_db <= -9.0 for c in cues[1:]), cues
    assert first.pan < 0  # actor on the left third


def test_jump_landing_two_feet() -> None:
    n = 50
    z = [max(0.0, -actions.jump(k / FPS, t0=0.3).pose["y"]) * 1.7 for k in range(n)]
    cues = foley.foley_cues([{"id": "a", "x": [0.5] * n, "lift": [None] * n, "z": z}], FPS, "wood")
    land = next(k for k in range(1, n) if z[k - 1] > 0.01 and z[k] <= 0.005)
    assert [c.sound for c in cues] == ["footstep_wood", "footstep_wood"], cues
    assert abs(cues[0].t - land / FPS) < 1e-9 and abs(cues[1].t - cues[0].t - 0.03) < 1e-9


def test_events_weight_surface_and_validation() -> None:
    tr = {"id": "box", "x": [0.9] * 10, "weight": 2.0,
          "events": [{"t": 0.1, "kind": "clang"}, {"t": 0.2, "kind": "hit", "strength": 0.5, "x": 0.0}]}
    cues = foley.foley_cues([tr], FPS, start=1.0)
    assert [(c.sound, round(c.t, 3)) for c in cues] == [("metal_clang", 1.1), ("impact", 1.2)]
    assert abs(cues[0].gain_db - 6.02) < 0.01 and abs(cues[1].gain_db) < 0.01  # +6 dB weight, -6 dB strength
    assert abs(cues[0].pan - 0.64) < 1e-9 and cues[1].pan == -0.8
    for bad, msg in (({"id": "a", "x": [0.5], "surface": "lava"}, "surface"),
                     ({"id": "a", "x": [0.5, 0.5], "lift": [None]}, "frames"),
                     ({"id": "a", "x": [0.5], "events": [{"t": 0.0, "kind": "kaboom"}]}, "kind"),
                     ({"id": "a", "x": [0.5], "weight": 0}, "weight")):
        try:
            foley.foley_cues([bad], FPS)
        except ValueError as e:
            assert msg in str(e), (msg, e)
        else:
            raise AssertionError(f"accepted bad track ({msg})")
    for s in sfx.SURFACES:  # every surface has a sound in the registry
        name = "footstep" if s == "floor" else f"footstep_{s}"
        assert name in sfx.REGISTRY, name


def test_tracks_from_real_plan() -> None:
    film = spec.parse(json.loads(EXAMPLE.read_text("utf-8")))
    prev = None
    walk_cues: list[Cue] = []
    for tm in plan.shot_timings(film):
        sp = plan.plan_shot(film, tm, prev=prev)
        prev = sp
        tracks = foley.tracks_from_plan(sp, film.format.width, film.format.height)
        assert len(tracks) == len(sp.actors) and all(len(t["x"]) == tm.rendered for t in tracks)
        cues = foley.foley_cues(tracks, film.format.fps, "wood", start=tm.start)
        assert all(tm.start <= c.t < tm.start + tm.duration + 0.05 for c in cues), cues
        if any(a.action == "walk" for a in film.shots[tm.index].actors):
            walk_cues += [c for c in cues if c.sound == "footstep_wood"]
    assert len(walk_cues) >= 3, walk_cues


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
