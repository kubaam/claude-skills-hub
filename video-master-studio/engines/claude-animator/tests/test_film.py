"""B4: film DSL -> planner -> render. Run: python -X utf8 tests/test_film.py

The last test renders examples/test-2shot.json end to end (Blender + ffmpeg, no network: voice disabled).
"""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PIL import Image  # noqa: E402

from stickstudio import plan, render, spec  # noqa: E402
from stickstudio.captions import Word  # noqa: E402
from stickstudio.poses import get_pose  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "test-2shot.json"
OUT = Path(__file__).resolve().parent / "_out" / "film"


def _base() -> dict[str, object]:
    return json.loads(EXAMPLE.read_text("utf-8"))


def _expect_error(d: dict[str, object], path: str) -> None:
    try:
        spec.parse(d)
    except spec.SpecError as exc:
        assert any(p == path for p, _ in exc.errors), (path, exc.errors)
        return
    raise AssertionError(f"no SpecError for {path}")


def test_schema_good_and_bad() -> None:
    film = spec.parse(_base())
    assert film.format.fps == 12 and film.shots[1].transition == "fade" and film.cast["hero"].height == 1.8
    assert film.shots[0].camera.dof is None and film.voice.enabled is False
    bad = _base()
    bad["shots"][1]["camera"]["type"] = "zoomy"  # type: ignore[index]
    bad["shots"][0]["actors"][0]["at"] = [1]  # type: ignore[index]
    bad["format"]["fps"] = 1  # type: ignore[index]
    bad["extra"] = True
    want = {"shots[1].camera.type", "shots[0].actors[0].at", "format.fps", ""}
    assert {p for p, _ in spec.schema_errors(bad)} == want
    schema = spec.load_schema()
    assert {p for p, _ in spec._mini_validate(bad, schema, schema, [])} == want  # fallback validator: same rules
    mutations = {
        "shots[0].set": lambda d: d["shots"][0].__setitem__("set", "nowhere"),
        "shots[0].actors[0].pose": lambda d: d["shots"][0]["actors"][0].__setitem__("pose", "flying"),
        "shots[0].actors[0].keys[0].pose.base": lambda d: d["shots"][0]["actors"][0]["keys"][0].__setitem__(
            "pose", {"base": "nope", "sh_f": 3}),
        "shots[0].actors[0].keys[0].at": lambda d: d["shots"][0]["actors"][0]["keys"][0].__setitem__(
            "at", "word:nothing"),
        "shots[0].actors[0].expr": lambda d: d["shots"][0]["actors"][0].__setitem__("expr", "meh"),
        "shots[1].sfx[0].name": lambda d: d["shots"][1]["sfx"][0].__setitem__("name", "kaboom"),
        "shots[1].camera.look_at": lambda d: d["shots"][1]["camera"].__setitem__("look_at", "villain"),
        "shots[1].actors[0].to": lambda d: d["shots"][1]["actors"][0].pop("to"),
        "shots[1].actors[0].id": lambda d: d["shots"][1]["actors"][0].__setitem__("id", "ghost"),
        "cast.hero.look": lambda d: d["cast"]["hero"]["look"].__setitem__("accessories", ["jetpack"]),
        "music.stop_at_shot": lambda d: d["music"].__setitem__("stop_at_shot", 5),
    }
    for path, mutate in mutations.items():
        d = _base()
        mutate(d)
        _expect_error(d, path)


def _film(n_shots: int = 3, **shot_kw: object) -> spec.Film:
    d = _base()
    d["format"] = {"width": 1080, "height": 1920, "fps": 30}
    texts = ["A farmer paints 39 signs on one road.", "Every driver laughs at him.", "Then the 40th sign glows."]
    proto = d["shots"][0]  # type: ignore[index]
    shots = []
    for i in range(n_shots):
        s = copy.deepcopy(proto)
        s["text"] = texts[i % len(texts)]
        s.pop("duration", None)
        s["actors"][0].pop("keys", None)
        s.update(copy.deepcopy(shot_kw))
        shots.append(s)
    d["shots"] = shots
    return spec.parse(d)


def _fake_words(film: spec.Film, gap: float = 0.5) -> list[Word]:
    words: list[Word] = []
    t = 0.3
    for s in film.shots:
        for tok in s.text.split():
            words.append(Word(tok, t, t + 0.25))
            t += 0.28
        t += gap
    return words


def test_timing_from_fake_words() -> None:
    film = _film()
    words = _fake_words(film)
    tms = plan.shot_timings(film, words)
    assert [t.index for t in tms] == [0, 1, 2]
    assert tms[0].first_frame == 0
    for a, b in zip(tms, tms[1:]):
        assert a.first_frame + a.frames == b.first_frame  # shots tile the timeline
    n0 = len(film.shots[0].text.split())
    # shot 1 starts LEAD_S before its first word (the 0.5 s pause is wider than the lead)
    first1 = words[n0]
    assert abs(tms[1].start - (first1.start - plan.LEAD_S)) <= 1 / 30 + 1e-9, (tms[1].start, first1.start)
    assert abs(tms[1].words[0].start - plan.LEAD_S) < 1e-9
    assert len(tms[1].words) == len(film.shots[1].text.split())
    end = words[-1].end + plan.END_TAIL_S
    assert abs(tms[-1].start + tms[-1].duration - end) <= 1 / 30 + 1e-9
    # word anchors resolve to shot-local word starts
    assert abs(plan.resolve_time("word:laughs", tms[1], film.shots[1].text) - tms[1].words[2].start) < 1e-9
    # estimate without words: 3.6 words/s plus padding; a duration override wins
    est = plan.shot_timings(film)
    assert abs(est[1].duration - (plan.LEAD_S + 5 / plan.WORDS_PER_S + plan.TAIL_S)) <= 1 / 30 + 1e-9
    over = _film(duration=2.0)
    assert all(t.frames == 60 for t in plan.shot_timings(over, _fake_words(over)))
    # handles: the next shot's transition length is rendered past the end
    fade = _film(transition="fade")
    assert plan.shot_timings(fade)[0].handle == round(plan.TRANSITION_S["fade"] * 30)


# shot type -> (parts that must be inside the frame, character height / frame height range)
FRAMING: dict[str, tuple[tuple[str, ...], tuple[float, float]]] = {
    "mcu": (("head", "eyes"), (1.25, 2.0)),
    "reaction": (("head", "eyes"), (1.2, 3.0)),  # head with its hat and the shoulders, never a face filling the frame
    "insert": ((), (1.5, 4.0)),
    "two_shot": (("head", "eyes", "feet"), (0.25, 0.5)),
    "ots": (("head", "eyes", "feet"), (0.3, 0.7)),
    "low": (("head", "eyes", "feet"), (0.3, 0.7)),
    "pov": (("head", "eyes", "feet"), (0.3, 0.7)),
    "wide": (("head", "eyes", "feet"), (0.08, 0.2)),
    "env_move": (("head", "eyes", "feet"), (0.12, 0.3)),
    "birdseye": (("head", "eyes", "feet"), (0.06, 0.2)),
}


def _shot_plan(cam: dict[str, object], actor: dict[str, object] | None = None, dur: float = 4.0) -> plan.ShotPlan:
    d = _base()
    d["format"] = {"width": 1080, "height": 1920, "fps": 30}
    s = d["shots"][0]  # type: ignore[index]
    s["camera"] = cam
    s["duration"] = dur
    if actor is not None:
        s["actors"] = [actor]
    film = spec.parse(d)
    return plan.plan_shot(film, plan.shot_timings(film)[0])


def test_camera_presets_frame_actor() -> None:
    W, H = 1080, 1920
    for typ, (inside, (lo, hi)) in FRAMING.items():
        sp = _shot_plan({"type": typ, "look_at": "hero"})
        for k in range(sp.timing.frames):
            row = sp.camera.rows[k]
            x, y, z = sp.actors[0].track[k][:3]
            pts = {"feet": (x, y, z), "head": (x, y, z + 1.8), "eyes": (x, y, z + 1.8 * plan.EYE)}
            px = {n: plan.project(row, p, W, H) for n, p in pts.items()}
            for n in inside:
                u, v, depth = px[n]
                assert depth > 0 and 0 <= u <= W and 0 <= v <= H, (typ, k, n, px[n])
            size = (px["feet"][1] - px["head"][1]) / H
            if k / sp.timing.fps >= plan.HOOK_ZOOM_S:  # a first shot opens wider and snaps in (hook motion)
                assert lo <= size <= hi, (typ, k, round(size, 3))
            assert (row[8] > 0) == (typ in plan.CLOSE_TYPES), (typ, row[8])
        if typ in ("mcu", "reaction"):
            row = sp.camera.rows[0]
            eye_v = plan.project(row, (0, 0, 1.8 * plan.EYE), W, H)[1] / H
            assert eye_v < 0.55, (typ, eye_v)  # eyes in the upper half
            assert abs(row[9] - math.dist(row[0:3], (0, 0, 1.8 * plan.EYE))) < 1e-6  # focus on the eyes
    d = _base()
    d["format"] = {"width": 1080, "height": 1920, "fps": 30}
    d["cast"]["pal"] = {"look": {"shirt": "#2f9e44"}}  # type: ignore[index]
    s = d["shots"][0]  # type: ignore[index]
    s["actors"].append({"id": "pal", "at": [3.0, 0.5], "pose": "arms_crossed"})
    # demo v2 bug: a push-in two-shot ended with the boss half out of frame; every move must keep both whole
    for move in ("glide_left", "push_in", "static"):
        s["camera"] = {"type": "two_shot", "look_at": "hero", "move": move}
        film = spec.parse(d)
        sp = plan.plan_shot(film, plan.shot_timings(film)[0])
        for k in range(sp.timing.frames):
            row = sp.camera.rows[k]
            _, right, _ = plan.camera_basis(row)
            for a in (a for a in sp.actors if not a.extra):  # both actors fully in frame (extras may be cut)
                x, y, z = a.track[k][:3]
                for zz in (z, z + 1.8):
                    for side in (-0.25 * 1.8, 0.25 * 1.8):
                        u, v, _ = plan.project(row, (x + right[0] * side, y + right[1] * side, zz), W, H)
                        assert 0 <= u <= W and 0 <= v <= H, (move, a.id, k, u, v)
        assert all(b[6] > a_[6] for a_, b in zip(sp.camera.rows, sp.camera.rows[1:])), move  # still creeps
    assert sp.actors[0].cards[0].facing == 1 and sp.actors[1].cards[0].facing == -1  # they face each other
    low = _shot_plan({"type": "low", "look_at": "hero"}).camera.rows[0]
    assert 0.4 <= low[2] <= 0.8 and low[5] > low[2], low  # ~0.6 m high, looking up
    bird = _shot_plan({"type": "birdseye", "look_at": "hero"}).camera.rows[0]
    elev = math.degrees(math.atan2(bird[2] - bird[5], math.hypot(bird[0] - bird[3], bird[1] - bird[4])))
    assert bird[2] > 8 and elev > 45, (bird, elev)


def test_projection_matches_blender_frame() -> None:
    # Blender (sensor_fit VERTICAL, sensor_height 24 mm, lens 36): view_frame half-extents 0.2812 x 0.5 at depth 1.5
    cam = [0.0, -1.5, 0.0, 0.0, 0.0, 0.0, 36.0, 0.0, 0.0, 0.0]
    u, v, _ = plan.project(cam, (0.28125, 0.0, 0.5), 360, 640)
    assert abs(u - 360) < 1e-6 and abs(v) < 1e-6, (u, v)
    rolled = list(cam)
    rolled[7] = 90.0
    u, v, _ = plan.project(rolled, (0.0, 0.0, 0.25), 360, 640)
    assert u > 180 + 1 and abs(v - 320) < 1e-6, (u, v)  # +roll turns the camera counter-clockwise


def test_hold_creep_never_static() -> None:
    for move in ("static", "push_in", "glide_left", "orbit"):
        sp0 = _shot_plan({"type": "two_shot", "look_at": "hero", "move": move})
        rows = sp0.camera.rows
        for k, (a, b) in enumerate(zip(rows, rows[1:])):
            assert a != b, move
            zoom = b[6] / a[6] - 1
            assert zoom >= 0.0015 - 1e-9, (move, k, zoom)  # every hold creeps (hard rule)
            if (k + 1) / sp0.timing.fps > plan.HOOK_ZOOM_S:  # a first shot snaps in faster over its opening
                assert zoom <= 0.0035, (move, k, zoom)
    sp = _shot_plan({"type": "wide", "look_at": "hero", "shake_at": 1.0, "move": "static"})
    k0 = 30
    base = _shot_plan({"type": "wide", "look_at": "hero", "move": "static"}).camera.rows
    dz = [sp.camera.rows[k][5] - base[k][5] for k in range(k0 - 1, k0 + plan.SHAKE_FRAMES + 2)]
    assert abs(dz[0]) < 1e-9 and abs(dz[-1]) < 1e-9 and abs(dz[-2]) < 1e-9  # only inside the 7-frame window
    jolts = dz[1:1 + plan.SHAKE_FRAMES]
    assert all(x * y < 0 for x, y in zip(jolts, jolts[1:])), jolts  # sign flips every frame
    assert all(abs(x) > abs(y) for x, y in zip(jolts, jolts[1:])), jolts  # decays
    # the lens rotates: a far background point jumps as far on screen as the subject (wide shots read the shake)
    row, row0 = sp.camera.rows[k0], base[k0]
    f, _, _ = plan.camera_basis(row0)
    far = tuple(row0[i] + f[i] * 300.0 for i in range(3))
    jump = math.dist(plan.project(row, far, 1080, 1920)[:2], plan.project(row0, far, 1080, 1920)[:2]) / 1920
    assert jump >= 0.8 * plan.SHAKE_AMP, jump
    reveal = _shot_plan({"type": "mcu", "look_at": "hero"})
    assert reveal.camera.rows[-1][7] == 0.0
    d = _base()
    d["shots"][0]["text"] = "You see, the 39 signs spell a name."  # type: ignore[index]
    d["shots"][0]["actors"][0].pop("keys")  # type: ignore[index]
    film = spec.parse(d)
    rows = plan.plan_shot(film, plan.shot_timings(film)[0]).camera.rows
    assert rows[0][7] == 0.0 and 4.0 <= rows[-1][7] <= 5.0  # reveal shot rolls 4-5 deg


def test_punch_and_continue() -> None:
    base = _shot_plan({"type": "two_shot", "look_at": "hero", "move": "static"}).camera.rows
    punch = _shot_plan({"type": "two_shot", "look_at": "hero", "move": "static", "punch_at": 1.0}).camera.rows
    k0 = 30
    ratios = [punch[k][6] / base[k][6] for k in range(k0 - 1, k0 + plan.PUNCH_FRAMES + 2)]
    assert abs(ratios[0] - 1) < 1e-12 and abs(ratios[-1] - 1) < 1e-12, ratios  # only inside the punch window
    assert abs(max(ratios) - (1 + plan.PUNCH_SCALE)) < 1e-9, ratios  # +4 % at the peak
    d = _base()
    d["shots"][1]["camera"] = {"type": "wide", "look_at": "hero", "continue": True}  # type: ignore[index]
    d["shots"][1]["transition"] = "cut"  # type: ignore[index]
    film = spec.parse(d)
    tms = plan.shot_timings(film)
    a, b = plan.plan_film(film, tms)
    assert a.timing.handle == 1  # one extra camera row: shot 1 starts on shot 0's next frame
    start = a.camera.rows[a.timing.frames]
    assert all(abs(x - y) < 1e-9 for x, y in zip(b.camera.rows[0][:8], start[:8]))  # no visual jump
    try:
        plan.plan_shot(film, tms[1])
    except ValueError as exc:
        assert "continue" in str(exc)
    else:
        raise AssertionError("continue without the previous plan must fail")
    bad = _base()
    bad["shots"][0]["camera"]["continue"] = True  # type: ignore[index]
    _expect_error(bad, "shots[0].camera.continue")
    bad = _base()
    bad["shots"][1]["camera"]["punch_at"] = "word:nope"  # type: ignore[index]
    _expect_error(bad, "shots[1].camera.punch_at")
    hint = _base()
    hint["shots"][0]["split_at_word"] = "paints"  # type: ignore[index]
    assert spec.parse(hint).shots[0].split_at_word == "paints"


def test_facing_follows_movement() -> None:
    def facing(at: list[float], to: list[float] | None, f: str = "auto", action: str = "walk") -> int:
        actor: dict[str, object] = {"id": "hero", "at": at, "action": action, "facing": f}
        if to is not None:
            actor["to"] = to
        sp = _shot_plan({"type": "wide", "look_at": "hero", "move": "static"}, actor, 3.0)
        return sp.actors[0].cards[0].facing

    assert facing([-2, 0], [2, 0]) == 1  # camera looks +Y: +X is screen right
    assert facing([2, 0], [-2, 0]) == -1
    assert facing([0, 0], None, "left", "none") == -1
    sp = _shot_plan({"type": "wide", "look_at": "hero", "move": "static"},
                    {"id": "hero", "at": [-2, 0], "to": [2, 0], "action": "run"}, 3.0)
    xs = [r[0] for r in sp.actors[0].track]
    assert all(b >= a for a, b in zip(xs, xs[1:])) and xs[-1] > xs[0] + 2  # travels toward `to`
    assert max(xs) <= 2.0 + 1e-9


def test_snap_timing() -> None:
    # a pose key is an actions.take(): anticipation before the key word, overshoot, settle, then a moving hold
    from stickstudio.actions import take_timing

    d = _base()
    film = spec.parse(d)
    tm = plan.shot_timings(film)[0]
    a = film.shots[0].actors[0]
    track, faces = plan._pose_track(a, tm, film.shots[0].text)
    tk = plan.resolve_time("word:signs", tm, film.shots[0].text)
    tt = take_timing("snap", film.format.fps)
    old, new = get_pose("explain"), get_pose("point_viewer")
    move = new["sh_f"] - old["sh_f"]
    t0 = tk - tt["action"]
    assert track.takes[0].t0 == t0 and track.at(t0 - 0.01, drift=False) == old  # holds until the wind-up
    wind = track.at(tk, drift=False)["sh_f"]  # anticipation: moved slightly against the snap
    assert (wind - old["sh_f"]) / move < -0.05, wind
    over = track.at(t0 + tt["settle"], drift=False)["sh_f"]  # overshoot past the target on the contact frame
    assert (over - old["sh_f"]) / move > 1.05, over
    assert track.at(t0 + tt["hold"] + 0.01, drift=False) == new  # settled into the hold
    held = [track.at(t0 + tt["hold"] + 0.5 + k / 30)["sh_f"] for k in range(10)]
    assert max(held) - min(held) > 1e-4  # moving hold: never a frozen pose
    lead = plan.EXPR_LEAD_FRAMES / film.format.fps
    assert [(round(t, 4), e) for t, (e, _) in faces] == [(0.0, "happy"), (round(tk - lead, 4), "joy")]


def test_camera_avoids_solids() -> None:
    # a camera behind a wall/fuselage is pulled in front of it; a clear view is left alone
    jet = plan.set_obstacles([{"type": "airliner", "at": [0, 0], "length": 30}])
    tgt = (0.0, -6.0, 1.5)
    k = plan.clear_ratio((0.0, 4.0, 3.0), tgt, jet)  # lens on the far side of the fuselage
    assert 0.3 <= k < 0.5, k
    assert plan.clear_ratio((0.0, -12.0, 1.5), tgt, jet) == 1.0
    # look_at inside the fuselage: the lens is pushed OUT along the view ray, never left inside (white frame)
    inside = (0.0, 0.0, 2.0)
    k = plan.clear_ratio((0.0, -1.0, 2.0), inside, jet)
    assert abs(k * 1.0 - (30 * 0.06 + plan.CAM_CLEARANCE)) < 1e-6, k
    assert plan.clear_ratio((0.0, -12.0, 2.0), inside, jet) == 1.0
    tank = plan.set_obstacles([{"type": "tank", "at": [0, 0], "size": [10, 6, 2]}])
    assert plan.clear_ratio((0.0, 0.0, 1.0), (0.0, -9.0, 1.0), tank) < 1.0  # lens inside the tank wall line
    assert plan.clear_ratio((0.0, -20.0, 1.0), (0.0, -9.0, 1.0), tank) == 1.0


def test_voice_rate_auto_raise() -> None:
    # a slow TTS read is re-synthesized faster (never slower), capped at VOICE_RATE_MAX
    from stickstudio import voice

    d = _base()
    d["voice"] = {"enabled": True, "rate": "+6%"}
    film = spec.parse(d)
    n = len(film.narration.split())
    calls: list[str] = []

    def fake(text: str, out_path: Path, v: str, rate: str) -> voice.VoiceResult:
        calls.append(rate)
        wps = 2.6 * (1 + int(rate.rstrip("%")) / 100) ** 1.2  # roughly edge-tts: faster than linear
        words = [voice.Word(f"w{i}", i / wps, (i + 0.8) / wps) for i in range(n)]
        return voice.VoiceResult(Path(out_path), words, n / wps, True)

    real = voice.synthesize
    voice.synthesize = fake  # type: ignore[assignment]
    try:
        out = OUT / "voice_rate"
        out.mkdir(parents=True, exist_ok=True)
        render.narrate(film, out)
    finally:
        voice.synthesize = real  # type: ignore[assignment]
    rates = [int(r.rstrip("%")) for r in calls]
    assert rates[0] == int(film.voice.rate.rstrip("%")) and rates == sorted(rates) and len(rates) >= 2, rates
    assert rates[-1] <= render.VOICE_RATE_MAX
    assert (out / "voice_rate.txt").read_text("utf-8") == calls[-1]


def test_gpu_device_rows() -> None:
    # `blender --gpu-device help` rows parse; a discrete GPU name is preferred
    from stickstudio import blender as bl

    out = ("Blender GPU Device Listing (Vulkan):\n  Index  Device-ID    Name\n"
           "  0      8086/4680/0  Intel(R) UHD Graphics 770\n  1      10de/2208/1  NVIDIA GeForce RTX 3080 Ti\n")
    rows = [m.groups() for m in map(bl._GPU_ROW.match, out.splitlines()) if m]
    assert rows == [("0", "8086/4680/0", "Intel(R) UHD Graphics 770"), ("1", "10de/2208/1", "NVIDIA GeForce RTX 3080 Ti")]
    rows.insert(0, ("2", "1002/67ff/0", "Radeon RX 560 Series"))
    assert next(r for pat in bl.GPU_PREFER for r in rows if pat.search(r[2]))[0] == "1"  # NVIDIA before Radeon


def test_storyboard_grid() -> None:
    # grid layout only: stills come from a stub (the Blender path is covered by test_render_e2e)
    d = _base()
    d["shots"] = [copy.deepcopy(d["shots"][0]) for _ in range(9)]  # type: ignore[index]
    for i, s in enumerate(d["shots"]):  # type: ignore[union-attr]
        s["camera"] = {"type": "mcu" if i % 2 else "wide", "look_at": "hero"}
    spec_path = OUT / "storyboard" / "nine.json"
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(json.dumps(d), "utf-8")
    seen: list[tuple[int, int]] = []

    def fake_stills(film: spec.Film, plans: list[plan.ShotPlan], out_dir: Path) -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        seen.append((film.format.width, film.format.height))
        paths = []
        for p in plans:
            path = out_dir / f"shot_{p.timing.index:02d}.png"
            Image.new("RGB", (film.format.width, film.format.height), (40 * p.timing.index % 255, 90, 160)).save(path)
            paths.append(path)
        return paths

    real = render.render_stills
    render.render_stills = fake_stills  # type: ignore[assignment]
    try:
        sheet = render.storyboard(spec_path, OUT / "storyboard" / "sheet.png")
    finally:
        render.render_stills = real  # type: ignore[assignment]
    img = Image.open(sheet)
    assert seen == [(360, 640)]  # already preview-sized
    # 7 columns with 4 px gutters, 2 rows + a 2-line label (type/keyword, narration) under each thumbnail
    assert img.width == 7 * 180 + 6 * 4 and img.height == 2 * (320 + 3 * 12 + 8), img.size


def _ffprobe(path: Path) -> dict[str, object]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=width,height,r_frame_rate,nb_read_frames", "-of", "json", str(path)],
                         capture_output=True, text=True, encoding="utf-8", timeout=120, check=True)
    return json.loads(out.stdout)["streams"][0]


def _frame_at(path: Path, t: float, out_png: Path) -> Image.Image:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1",
                    str(out_png)], capture_output=True, timeout=120, check=True)
    return Image.open(out_png).convert("RGB")


def test_render_e2e() -> None:
    t0 = time.monotonic()
    res = render.make(EXAMPLE, OUT, force=True)  # the 2-sentence test script cannot pass the story lint
    print(f"   rendered + encoded in {time.monotonic() - t0:.1f}s -> {res.video}")
    assert res.video is not None and res.video.is_file()
    info = _ffprobe(res.video)
    assert (info["width"], info["height"]) == (360, 640), info
    assert info["r_frame_rate"] == "12/1", info
    assert int(info["nb_read_frames"]) == 36, info  # 2 shots x 1.5 s x 12 fps
    report = json.loads(res.report.read_text("utf-8"))
    assert report["lint"]["ok"] is False and report["shots"][1]["camera"] == "wide"
    assert {g["name"] for g in report["qa"]["gates"]} >= {"resolution", "fps", "duration", "audio", "frozen"}
    gates = {g["name"]: g["passed"] for g in report["qa"]["gates"]}
    assert gates["resolution"] and gates["fps"] and gates["duration"] and gates["audio"], report["qa"]
    # captions: white glyph pixels appear around 70 % height that the raw Blender frame does not have
    k = 6  # shot 0, t = 0.5 s: the word "farmer" is on screen
    raw = Image.open(OUT / "shots" / "00" / f"still_{k + 1:04d}.png").convert("RGB")
    vid = _frame_at(res.video, k / 12, OUT / "probe.png")
    band = range(int(640 * 0.64), int(640 * 0.77))
    new_white = sum(1 for y in band for x in range(360)
                    if min(vid.getpixel((x, y))) > 225 and min(raw.getpixel((x, y))) < 200)
    assert new_white > 60, new_white
    top = sum(1 for y in range(0, int(640 * 0.4)) for x in range(0, 360, 2)
              if min(vid.getpixel((x, y))) > 225 and min(raw.getpixel((x, y))) < 200)
    assert top < new_white, (top, new_white)
    assert res.contact is not None and res.contact.is_file()
    assert report["retention"]["script"]["verdict"] in ("viral", "not viral enough")
    assert "dead_pct" in report["pacing"] and (OUT / "directed.json").is_file()
    again = render.make(EXAMPLE, OUT, force=True)  # unchanged plans reuse the cached Blender frames
    assert all(s["cached"] for s in json.loads(again.report.read_text("utf-8"))["shots"])


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
