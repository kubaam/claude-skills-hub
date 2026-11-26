"""Integration of the upgraded pieces into finished videos: format/length rules, chapters, the closed world and set
dressing, story states, acting tracks, fitted voice, music decisions, segments. No Blender except the last test
(a few long-form shots as a storyboard). Run: python -X utf8 tests/test_integration.py"""

from __future__ import annotations

import copy
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402

from stickstudio import dress, lint, plan, render, retention, spec  # noqa: E402
from stickstudio.actions import take_timing  # noqa: E402

DEMO = ROOT / "examples" / "demo-short.json"
LONG = ROOT / "examples" / "long-8min.json"
TMP = Path(tempfile.mkdtemp(prefix="integ_"))


def _demo() -> tuple[spec.Film, list[plan.ShotTiming], list[plan.ShotPlan]]:
    film, _, _ = render.directed(DEMO)
    tm = plan.shot_timings(film)
    return film, tm, plan.plan_film(film, tm)


# ---------------------------------------------------------------- formats, lengths, chapters
def test_length_rules() -> None:
    short = lint.lint_format("short", 61.0, [], [], 3)
    assert "length" in {f.rule_id for f in short.errors}  # hard max 60 s
    assert lint.lint_format("short", 35.0, [], [], 3).ok and not lint.lint_format("short", 35.0, [], [], 3).warnings
    assert lint.lint_format("short", 50.0, [], [], 3).warnings  # outside the 25-45 s ideal: warn only
    too_short = lint.lint_format("long", 470.0, [0.0, 80.0, 160.0, 240.0, 320.0, 400.0], [], 5, reveal_at=360.0)
    assert "length" in too_short.rule_ids() and not too_short.ok  # hard min 8 minutes
    ok = lint.lint_format("long", 500.0, [0.0, 80.0, 160.0, 240.0, 320.0, 410.0], [], 5, reveal_at=400.0,
                          voiced_wps=3.0)
    assert ok.ok, lint.format_report(ok)
    gap = lint.lint_format("long", 500.0, [0.0, 200.0, 300.0, 400.0, 450.0], [], 5, reveal_at=420.0)
    assert "rehook" in {f.rule_id for f in gap.errors}  # 200 s without a re-hook
    assert "rehook" not in lint.lint_format("long", 500.0, [0.0, 170.0, 250.0, 330.0, 410.0], [85.0], 5,
                                            reveal_at=420.0).rule_ids()
    assert "chapters" in lint.lint_format("long", 500.0, [], [0.0, 80.0, 160.0, 240.0, 320.0, 400.0], 5,
                                          reveal_at=400.0).rule_ids()
    assert "word_rate" in lint.lint_format("long", 500.0, [0.0], [80.0, 160.0, 240.0, 320.0, 400.0], 5,
                                           reveal_at=400.0, voiced_wps=3.8).rule_ids()


def test_chapters_flatten_and_paths() -> None:
    raw = json.loads(LONG.read_text("utf-8"))
    film = spec.parse(raw)
    assert film.format.kind == "long" and len(film.chapters) == 7
    assert film.chapters[0] == (0, film.shots[0].chapter) and film.shots[0].chapter.card  # type: ignore[union-attr]
    assert all(s.index == i for i, s in enumerate(film.shots))
    bad = copy.deepcopy(raw)
    bad["chapters"][2]["shots"][1]["actors"][0]["pose"] = "pointing"
    try:
        spec.parse(bad)
    except spec.SpecError as exc:
        assert any(p.startswith("chapters[2].shots[1].actors[0].pose") for p, _ in exc.errors), exc.errors
    else:
        raise AssertionError("unknown pose must fail with the chapter path")
    both = copy.deepcopy(raw)
    both["shots"] = both["chapters"][0]["shots"]
    try:
        spec.parse(both)
    except spec.SpecError:
        pass
    else:
        raise AssertionError("shots + chapters together must fail")


def test_long_example_estimates_over_8_minutes() -> None:
    film, _, _ = render.directed(LONG)
    tm = plan.shot_timings(film)
    assert render.predicted_duration(film, tm) >= 480.0
    script, shots = render.lint_film(film, tm)
    assert script.ok and shots.ok, lint.format_report(script) + lint.format_report(shots)
    sc = retention.score_script(film.narration, render.predicted_duration(film, tm), "long")
    assert sc.passed and sc.hook.total >= 85, (sc.total, sc.hook.total, sc.fixes)
    assert len(render.segments(film)) == 7  # one encode + premix segment per chapter
    mp = render.music_plan(film, tm)
    assert [b["mood"] for b in mp["beds"]][:3] == ["curious", "march", "mystery"]  # type: ignore[index]


# ---------------------------------------------------------------- closed world + dressing
def test_close_world_fills_every_set() -> None:
    outdoor = dress.close_world([{"type": "airliner", "at": [0, 0], "z": 40}])
    types = [i["type"] for i in outdoor]
    assert types[0] == "ground" and outdoor[0]["size"] == [dress.GROUND_SIZE] and "hills" in types
    assert "clouds" in types
    room = dress.close_world([{"type": "room"}], "studio")
    assert room[0]["kind"] == "floor" and "hills" not in [i["type"] for i in room]
    sea = dress.close_world([{"type": "water"}])
    assert sea[0]["kind"] == "sand" and sea[0]["z"] < 0  # under the water's edge, never a void
    authored = [{"type": "ground", "kind": "stone"}, {"type": "mountains"}]
    assert [i["type"] for i in dress.close_world(authored)].count("ground") == 1


def test_dressing_is_rich_seeded_and_clear() -> None:
    film, tm, plans = _demo()
    again = plan.plan_film(film, tm)
    assert [p.items for p in plans] == [p.items for p in again]  # deterministic
    gate = plans[-1]
    dressed = [i for i in gate.items if i.get("dressed")]
    assert len(dressed) >= 8 and any(i["type"] in ("hangar", "control_tower") for i in dressed)
    for p in plans:  # no dressed prop where a camera of its set stands, or on an actor
        cam_xy = [(r[0], r[1]) for q in plans if q.shot.set == p.shot.set for r in q.camera.rows]
        for it in p.items:
            a = dress._anchor(it)
            if not it.get("dressed") or a is None or it["type"] in dress.NO_FOOTPRINT:
                continue
            r = dress.RADIUS.get(str(it["type"]), 0.8) * float(it.get("scale", 1.0))
            clear = 0.9 if str(it.get("id", "")).startswith("fg_") else dress.ACTOR_CLEAR + r
            for at in (a_.track[len(a_.track) // 2] for a_ in p.actors if not a_.extra):
                assert math.hypot(a[0] - at[0], a[1] - at[1]) >= clear - 1e-6, (it, at)
            if str(it.get("id", "")).startswith("fg_"):
                continue
            assert all(math.hypot(a[0] - x, a[1] - y) >= r + 1.0 - 1e-6 for x, y in cam_xy), it
    assert any(p.meta["extras"] for p in plans)  # background people
    assert any(p.movers for p in plans)  # a vehicle crosses the background
    assert any(any(str(i.get("id", "")).startswith("fg_") for i in p.items) for p in plans)  # parallax


def test_story_states_follow_words() -> None:
    film, tm, plans = _demo()
    rip = next(p for p in plans if any(c.id == "testjet" and dict(c.to).get("rip") for c in p.shot.changes))
    row = next(st for st in rip.states if st["channel"] == "rip")
    t_word = plan.resolve_time("word:rips", rip.timing, rip.shot.text)
    k = round(t_word * rip.timing.fps)
    assert row["frames"][k - 1] == 0.0 and row["frames"][k + 1] == 1.0  # torn ON the word, not before
    later = plans[rip.timing.index + 1]
    assert next(st for st in later.states if st["channel"] == "rip")["frames"][0] == 1.0  # stays torn
    cnt = next(p for p in plans if p.timing.index == 3)
    vals = next(st for st in cnt.states if st["id"] == "cycles")["frames"]
    assert vals[0] == 1.0 and vals[-1] == 1000.0 and vals == sorted(vals)  # digits roll up, never back


def test_acting_tracks() -> None:
    film, tm, plans = _demo()
    boss = next(a for a in plans[2].actors if a.id == "boss")
    assert not any(c.face.viseme for c in boss.cards)  # no voice envelope here: mouth only, no visemes
    assert any(c.face.mouth > 0 for c in boss.cards)  # the doubter lip-syncs his quote
    eng = next(a for a in plans[2].actors if a.id == "eng")
    assert eng.cards[0].face.mix and all(c.face.mouth == 0 for c in eng.cards)  # blended face, silent listener
    assert any(abs(c.face.look_x) > 0.05 for c in eng.cards)  # eye darts in the hold
    hook = plans[0].actors[0]
    kid = plans[8].actors[0]
    assert any(c.face.brow > 0.5 for c in kid.cards)  # brows pop on the caption keyword "round"
    poses = [c.pose["sh_f"] for c in hook.cards]
    assert max(poses) - min(poses) > 20  # the pump action works the arms
    shock = next(a for a in plans[6].actors if a.id == "eng")
    assert any(abs(c.sway) > 0.02 for c in shock.cards)  # double take drives follow-through
    tt = take_timing("double_take", 30.0)
    assert tt["action"] > take_timing("snap", 30.0)["action"]


def test_sfx_on_action_frame_and_pan() -> None:
    film, tm, plans = _demo()
    cues = render.spec_cues(film, plans)
    assert all(-0.6 <= c[4] <= 0.6 for c in cues)
    music = render.music_plan(film, tm)
    gaps = music["gaps"]
    assert gaps and all(0.29 <= b - a <= 0.81 for a, b in gaps), gaps  # silence around punchlines
    assert music["stop_at"] is not None
    assert music["stingers"], music  # escalation hit (ESC_SHOT_WORDS must keep its word boundaries)
    rip = next(p for p in plans if any(c.id == "testjet" and dict(c.to).get("rip") for c in p.shot.changes))
    t_rip = rip.timing.start + plan.resolve_time("word:rips", rip.timing, rip.shot.text)
    assert any(n == "crash" and abs(t - t_rip) < 0.05 for t, n, *_ in cues), cues  # the tear is heard ON the word
    counter = sum(1 for _, n, *_ in cues if n == "click")
    assert counter >= 2, cues  # every counter roll ticks


def test_glides_cut_on_motion() -> None:
    v0 = plan.glide_ease(0.02) / 0.02
    assert 0.2 <= v0 <= 0.3 and plan.glide_ease(0.5) == 0.5  # still moving at the cut, centred mid-shot
    assert plan.glide_ease(-1) == 0.0 and plan.glide_ease(2) == 1.0


def test_music_bed_crossfades_and_gaps() -> None:
    from stickstudio.sfx import SR

    film, _, _ = render.directed(LONG)
    tm = plan.shot_timings(film)[:24]  # two chapters are enough
    from dataclasses import replace

    film = replace(film, shots=film.shots[:24], music=replace(film.music, stop_at_shot=None))
    mp = render.music_plan(film, tm)
    mp["gaps"] = [(5.0, 5.5)]
    bed = render.music_bed(film, tm, mp)
    assert bed.ndim == 2 and bed.shape[1] == 2
    seg = bed[round(5.1 * SR):round(5.4 * SR)]
    assert float(np.max(np.abs(seg))) < 1e-6  # the punchline gap is silent
    b = round(float(mp["beds"][1]["start"]) * SR)  # type: ignore[index]
    around = bed[b - SR: b + SR]
    assert float(np.sqrt(np.mean(around ** 2))) > 1e-3  # the crossfade never drops out


def test_fitted_voice_is_used() -> None:
    from stickstudio import voice

    film, _, _ = render.directed(DEMO)
    calls: list[float] = []

    def fake_fit(text: str, target: float, v: str, **kw: object) -> voice.RateFit:
        calls.append(target)
        out = Path(str(kw["out_path"]))
        out.parent.mkdir(parents=True, exist_ok=True)
        from stickstudio.mix import write_wav

        write_wav(out, np.zeros(48000))
        words = [voice.Word(w, i * 0.33, i * 0.33 + 0.3) for i, w in enumerate(text.split())]
        res = voice.VoiceResult(out, words, 1.0, True)
        return voice.RateFit("+7%", target - 0.5, res, {"+0%": target + 2, "+7%": target - 0.5})

    real = voice.fit_rate
    voice.fit_rate = fake_fit  # type: ignore[assignment]
    try:
        out = TMP / "fit"
        words, wav = render.narrate(film, out / "audio")  # type: ignore[misc]
    finally:
        voice.fit_rate = real  # type: ignore[assignment]
    n = lint.count_words(film.narration)
    assert calls and abs(calls[0] - (n / plan.REAL_WORDS_PER_S - 0.25)) < 1e-6  # the 3.0 words/s budget
    info = json.loads((out / "audio" / "voice_fit.json").read_text("utf-8"))
    assert info["rate"] == "+7%" and info["fits"] and (out / "audio" / "voice_rate.txt").read_text() == "+7%"
    assert -5 <= int(info["rate"].rstrip("%")) <= 15


def test_plans_are_identical_across_processes() -> None:
    # the shot cache keys on a plan fingerprint: salted hash() or set order would re-render every shot every run
    import subprocess

    code = ("import sys; sys.path.insert(0, r'%s'); from stickstudio import plan, render; "
            "f, _, _ = render.directed(r'%s'); tm = plan.shot_timings(f); "
            "print(','.join(render._fingerprint(p, f)[:12] for p in plan.plan_film(f, tm)))") % (ROOT / "scripts", DEMO)
    runs = [subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True, text=True, timeout=300,
                           check=True, env={**__import__("os").environ, "PYTHONHASHSEED": str(seed)}).stdout.strip()
            for seed in (1, 2)]
    assert runs[0] == runs[1] and runs[0], runs


def test_long_narration_reads_in_blocks() -> None:
    from stickstudio import voice

    film = spec.load(LONG)
    blocks = voice._chunks(film.narration)
    assert len(blocks) >= 5 and all(len(b.split()) <= voice.CHUNK_WORDS for b in blocks)
    assert " ".join(blocks).split() == film.narration.split()  # nothing lost or reordered
    assert voice._chunks("A short line. Another one.") == ["A short line. Another one."]


def test_world_gates() -> None:
    ok = render.world_gates({0: {"1": [0.0, 0.5, 0.2, 2.0]}, 1: {"1": [0.0, 0.3, 0.3, 40.0]}})
    assert all(g["passed"] for g in ok), ok
    hole = render.world_gates({0: {"1": [0.02, 0.5, 0.2, 2.0], "2": [0.0, 0.5, 0.2, 2.0]}})
    assert not next(g for g in hole if g["name"] == "closed_world")["passed"]
    sky = render.world_gates({3: {str(k): [0.0, 0.02, 0.9, 30.0] for k in range(1, 9)}})
    assert not next(g for g in sky if g["name"] == "ground_visible")["passed"]
    # demo v2: the widened office two-shot showed sky above the room walls (no ceiling)
    room = {0: {"1": [0.0, 0.6, 0.25, 1.5]}}
    assert next(g for g in render.world_gates(room) if g["name"] == "indoor_closed")["passed"]  # outdoors: fine
    assert not next(g for g in render.world_gates(room, {0}) if g["name"] == "indoor_closed")["passed"]
    assert next(g for g in render.world_gates({0: {"1": [0.0, 0.6, 0.0, 1.5]}}, {0})
                if g["name"] == "indoor_closed")["passed"]


def test_long_storyboard_first_shots() -> None:
    from stickstudio.blender import find_blender

    try:
        find_blender()
    except Exception:  # noqa: BLE001 - no Blender here: the rest of the file covers the logic
        print("   (skipped: no Blender)")
        return
    sheet = render.storyboard(LONG, TMP / "long_sb.png", shots=[0, 1, 2], estimate=True)
    gates = json.loads((TMP / "long_sb" / "world_check.json").read_text("utf-8"))
    assert sheet.is_file() and all(g["passed"] for g in gates), gates

def test_fingerprint_tracks_builder_code() -> None:
    # a Blender scene-code change (build.py) must invalidate cached shots and their encoded segments
    d = json.loads((ROOT / "examples" / "test-2shot.json").read_text("utf-8"))
    film = spec.parse(d)
    sp = plan.plan_shot(film, plan.shot_timings(film)[0])
    a = render._fingerprint(sp, film)
    assert render._fingerprint(sp, film) == a  # deterministic
    real = render.builder_hash
    try:
        render.builder_hash = lambda: "changed"  # type: ignore[assignment]
        assert render._fingerprint(sp, film) != a
    finally:
        render.builder_hash = real  # type: ignore[assignment]

def test_sky_lookalike_gate() -> None:
    # demo v3: pale cyan tank water under the plane read as sky although every ray hit geometry
    from PIL import Image
    assert render.sky_like((166, 232, 252)) and not render.sky_like((52, 160, 198))  # old vs new tank water
    assert not render.sky_like((203, 192, 172)) and not render.sky_like((255, 255, 255))  # concrete, fuselage
    assert render.sky_like((140, 160, 185), [(142, 163, 184)])  # bluish and matches this frame's own sky
    assert not render.sky_like((205, 199, 187), [(208, 200, 190)])  # grey concrete under an overcast horizon
    assert not render.sky_like((59, 63, 83), [(40, 45, 70)])  # night ground under a night sky (demo v4 shot 7)
    rows, cols = 6, render.MASK_COLS
    mask = "s" * cols * 2 + "n" * cols * 4
    d = TMP / "skyalike"
    d.mkdir(parents=True, exist_ok=True)
    for name, water in (("bad", (166, 232, 252)), ("good", (30, 110, 135))):
        img = Image.new("RGB", (cols * 10, rows * 10), (142, 163, 184))
        img.paste(water, (0, 20, cols * 10, rows * 10))
        still = d / f"{name}.png"
        img.save(still)
        gate = render.sky_lookalike({0: {"1": (still, mask)}})
        assert gate["passed"] is (name == "good"), (name, gate)

def test_continue_into_wide_keeps_a_sane_lens() -> None:
    # regression: the framing guard judged a camera.continue glide's first frames (still on the previous MCU) and
    # widened the long example's farm wide to a 1.9 mm lens: an empty field, the farmer a dot
    film, _, _ = render.directed(ROOT / "examples" / "long-8min.json")
    plans = plan.plan_film(film, plan.shot_timings(film)[:3])
    rows = plans[1].camera.rows
    assert min(r[6] for r in rows[len(rows) // 3:]) >= 0.6 * plan.PRESETS["wide"].lens, [round(r[6], 1) for r in rows[::10]]

def test_logic_gates() -> None:
    # animated-shorts-kit check list: nobody stands inside a prop or another actor; the subject's head stays in frame
    film, _, _ = render.directed(ROOT / "examples" / "demo-short.json")
    plans = plan.plan_film(film, plan.shot_timings(film))
    assert all(g["passed"] for g in render.logic_gates(plans, 1080, 1920)), render.logic_gates(plans, 1080, 1920)
    d = json.loads((ROOT / "examples" / "test-2shot.json").read_text("utf-8"))
    a = d["shots"][0]["actors"][0]
    d["sets"][d["shots"][0]["set"]]["items"].append({"type": "box", "at": a["at"], "size": [1.2, 1.2, 1.5]})
    film2 = spec.parse(d)
    plans2 = plan.plan_film(film2, plan.shot_timings(film2))
    gates = {g["name"]: g for g in render.logic_gates(plans2, 1080, 1920)}
    assert not gates["bodies_clear"]["passed"], gates



if __name__ == "__main__":
    n = 0
    try:
        for k, fn in list(globals().items()):
            if k.startswith("test_") and callable(fn):
                fn()
                n += 1
                print("ok", k)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"{n} tests passed")

