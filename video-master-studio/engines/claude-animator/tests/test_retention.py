"""Retention engine: hook/script scores, director pass, pacing gate. Run: python -X utf8 tests/test_retention.py"""

from __future__ import annotations

import copy
from itertools import pairwise
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from stickstudio import retention  # noqa: E402
from stickstudio import spec as film_spec  # noqa: E402
from stickstudio.retention import (hook_family, ladder_steps, AMBIENT_GAIN_DB, AMBIENT_SFX, MIN_INTERRUPT_GAP_S, REVEAL_ROLL_DEG,  # noqa: E402
                                   TRANSITION_SFX, SpecTiming, boredom, direct, direct_with_changes, pacing,
                                   score_hook, score_script, spec_timing, strip_hints)

SENTENCES = [
    "A janitor bets his boss 400 dollars he can mop the whole mall in one hour.",
    "The boss laughs and hands him a bucket with exactly 3 holes in it.",
    "\"You could not clean a plate,\" says the manager, pointing at all 90 shops.",
    "The janitor ties two scrubbers to his boots and starts skating down the hall.",
    "The manager clicks his stopwatch and smirks at the dirty first floor.",
    "Then the escalator grabs his boot.",
    "You see, polished floors let a skater glide three times faster than walking.",
    "The stopwatch stops at 58 minutes and the manager drops his coffee.",
    "The janitor folds the 400 dollars into his bucket and skates away whistling.",
]
GOOD_SCRIPT = " ".join(SENTENCES)
REVEAL = 6
TMP = Path(tempfile.mkdtemp(prefix="stickstudio_retention_"))


def _spec(sentences: list[str] = SENTENCES) -> dict[str, object]:
    sets = {"mall": {"items": [{"type": "room"}]},
            "street": {"items": [{"type": "road", "start": [-9, 0], "end": [9, 0]}, {"type": "tree", "at": [2, 5]}]}}
    shots = [{"text": t, "set": "street" if i in (5, 6) else "mall",
              "camera": {"type": "mcu" if i % 3 else "wide"},
              "actors": [{"id": "hero", "at": [0, 0]}]} for i, t in enumerate(sentences)]
    return {"title": "Janitor", "cast": {"hero": {"look": {"style": "cartoon"}}}, "sets": sets, "shots": shots}


def _ff(*args: str) -> None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, timeout=300, check=False)
    assert r.returncode == 0, r.stderr.decode("utf-8", errors="replace")[-600:]


def _accents(shot: dict[str, object]) -> list[str]:
    sfx = shot.get("sfx")
    names = [str(c["name"]) for c in sfx if isinstance(c, dict)] if isinstance(sfx, list) else []
    return [n for n in names if n not in AMBIENT_SFX | TRANSITION_SFX]


def _shots(spec: dict[str, object]) -> list[dict[str, object]]:
    shots = spec["shots"]
    assert isinstance(shots, list)
    return shots


# ---------------------------------------------------------------- hook + script scores

def test_hook_strong_vs_weak() -> None:
    strong = score_hook("A farmer paints 39 signs but never sells a single one.")
    assert strong.total >= 90 and strong.passed, strong
    weak = score_hook("Have you ever wondered why things are so interesting?")
    assert weak.total <= 10 and not weak.passed, weak
    assert weak.parts["question"] < 0 and weak.parts["opener"] < 0 and weak.fixes
    year = score_hook("In 1952 something really amazing happened to a man.")
    assert year.parts["year"] < 0 and year.parts["filler"] < 0 and year.total < 70, year
    assert any("year" in f for f in year.fixes)
    rounded = score_hook("A pilot lands 400 planes but never leaves the airport.")
    assert rounded.parts["number"] == 3 and rounded.parts["family"] == 10, rounded  # numbers are a bonus now
    assert score_hook("").total == 0 and score_hook("").fixes
    # the three hook classes that reached 11-35M views (viral-playbook section 2) all pass without a number
    for hook, fam in (("He put a bronze ball in a dragon's mouth and warned the emperor.", "odd_act"),
                      ("If you plant a tree beside an empty road, cars steer right into it.", "if_you"),
                      ("Gambling is illegal in Japan. Yet there's a gambling hall on every street.", "rule_yet")):
        sc = score_hook(hook)
        assert hook_family(hook) == fam and sc.parts["family"] == 10 and sc.passed, (hook, sc)
    assert hook_family("Things happen sometimes.") is None


def test_ladder_bridge_and_karma() -> None:
    from stickstudio.lint import bridge_index, reveal_index

    sents = ["A farmer paints 39 signs but never sells one.", "You see, the road is empty.",
             "In May one car stops.", "By June three cars stop.", "Then nine cars stop at once.",
             "His neighbour laughs, \"Paint is cheap!\"", "Then the whole town comes.",
             "You see, signs make drivers slow down.", "So the neighbour's barn falls over."]
    assert bridge_index(sents) == 1 and reveal_index(sents) == 7
    assert ladder_steps(sents) >= 3
    sc = score_script(" ".join(sents), 30)
    assert sc.parts["ladder"] == 10 and sc.parts["payoff"] == 10, sc.parts  # rising ladder + karma ending
    assert reveal_index(["A b c d e.", "You see, x y."]) == 1  # too short for a bridge: it is the reveal


def test_script_scores_and_gate() -> None:
    good = score_script(GOOD_SCRIPT, 30)
    assert good.total >= 90 and good.passed and good.verdict == "viral", (good.total, good.parts, good.fixes)
    assert len(good.sentences) == 9 and all(s.visual for s in good.sentences)
    bad = score_script("Things happen. Stuff is interesting and amazing in many ways that nobody can really explain "
                       "to anyone here today at all, honestly.", 30)
    assert not bad.passed and bad.verdict == "not viral enough", bad
    assert 1 <= len(bad.fixes) <= 5
    no_reveal = score_script(GOOD_SCRIPT.replace("You see, polished", "Polished"), 30)
    assert no_reveal.parts["reveal"] == 0 and no_reveal.total < good.total
    slow = score_script(GOOD_SCRIPT, 90)  # 1.2 words/s: far under the 2.8-3.8 band
    assert slow.parts["pacing"] == 0 and any("Pacing" in f for f in slow.fixes), slow.parts
    long_sentence = GOOD_SCRIPT.replace("Then the escalator grabs his boot.",
                                        "Then the long shiny escalator grabs his left boot and drags him all the way "
                                        "up to the top floor of the mall.")
    assert any("Split sentence 6" in f for f in score_script(long_sentence, 34).fixes)
    try:
        score_script(GOOD_SCRIPT, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("duration 0 must raise")


# ---------------------------------------------------------------- director pass

def test_direct_is_pure_and_idempotent() -> None:
    spec = _spec()
    before = copy.deepcopy(spec)
    once, changes = direct_with_changes(spec)
    assert spec == before, "direct() mutated its input"
    assert changes and once != spec
    twice, changes2 = direct_with_changes(once)
    assert twice == once == direct(spec)
    assert all(c.startswith(("warn:", "hint:")) for c in changes2), changes2
    film_spec.parse(strip_hints(once))  # everything except the hint keys is schema-valid


def test_direct_never_static_or_repeated() -> None:
    spec = _spec()
    for s in _shots(spec):
        s["camera"] = {"type": "wide", "move": "static"}
    out = direct(spec)
    cams = [s["camera"] for s in _shots(out)]
    assert all(c["move"] != "static" for c in cams), cams
    types = [c["type"] for c in cams]
    assert all(a != b for a, b in pairwise(types)), types
    assert types[0] in ("mcu", "insert", "reaction", "pov")
    first = _shots(out)[0]["actors"][0]
    assert first["action"] != "none", first
    assert cams[-1]["move"] in ("pull_out", "crane_up") and "ding" in _accents(_shots(out)[-1])


def test_direct_reveal_shot() -> None:
    out = direct(_spec())
    reveal = _shots(out)[REVEAL]
    assert "sting" in _accents(reveal), reveal.get("sfx")
    assert reveal["camera"]["roll"] == REVEAL_ROLL_DEG
    assert out["music"]["stop_at_shot"] == REVEAL
    assert "punch_at" not in reveal["camera"]
    rolled = [i for i, s in enumerate(_shots(out)) if "roll" in s["camera"]]
    assert rolled == [REVEAL], rolled


def test_direct_keeps_author_values() -> None:
    spec = _spec()
    shots = _shots(spec)
    shots[2]["camera"] = {"type": "ots", "move": "orbit", "roll": -3}
    shots[4]["sfx"] = [{"name": "camera_shutter", "at": "word:clicks", "gain_db": -2}]
    shots[5]["transition"] = "iris"
    spec["music"] = {"stop_at_shot": 7, "mood": "mystery"}
    spec["captions"] = {"keywords": ["mop"]}
    out = direct(spec)
    o = _shots(out)
    assert {k: o[2]["camera"][k] for k in ("type", "move", "roll")} == {"type": "ots", "move": "orbit", "roll": -3}
    assert o[4]["sfx"][0] == {"name": "camera_shutter", "at": "word:clicks", "gain_db": -2}
    assert _accents(o[4]) == ["camera_shutter"], "an authored accent blocks extra accents"
    assert o[5]["transition"] == "iris"
    assert out["music"] == {"stop_at_shot": 7, "mood": "mystery"}
    kw = out["captions"]["keywords"]
    assert kw[0] == "mop" and "400" not in kw, kw  # sentence 0 already has its highlight


def test_direct_respects_budget() -> None:
    busy = [
        "A baker sells 17 cakes, 23 pies and 41 buns for 3 dollars to 9 kids.",
        "His rival bakes 12 loaves, 77 rolls and 5 tarts in 2 ovens for 8 hours.",
        "The baker adds 19 cherries, 33 nuts and 7 eggs to 4 bowls.",
        "Later the rival drops 6 trays, 88 cups and 13 plates on 1 floor.",
        "You see, 11 warm ovens bake 2 times faster than 1 cold one.",
        "The baker counts 999 coins in 3 jars.",
    ]
    out = direct(_spec(busy))
    shots = _shots(out)
    for i, s in enumerate(shots):
        cam = s["camera"]
        assert isinstance(cam.get("punch_at", ""), str)
        assert len(_accents(s)) <= 1, (i, s.get("sfx"))
        assert "shake_at" not in cam
        ambient = [c for c in s.get("sfx", []) if c["name"] in AMBIENT_SFX]
        assert all(c["gain_db"] == AMBIENT_GAIN_DB for c in ambient)
        assert len(s.get("sfx", [])) <= 3
    t = spec_timing(out).interrupts
    gaps = [b - a for a, b in pairwise(t)]
    assert all(g >= MIN_INTERRUPT_GAP_S - 1e-6 for g in gaps), list(zip(t, gaps))
    kw = out["captions"]["keywords"]
    for text in busy:
        keys = {film_spec.word_key(w) for w in text.split()}
        assert sum(1 for k in kw if film_spec.word_key(k) in keys) <= 1, (text, kw)
    assert shots[3]["transition"] == "flash", "a time jump enters with a flash"
    whooshes = [i for i, s in enumerate(shots) if any(c["name"] == "whoosh" for c in s.get("sfx", []))]
    real_cuts = [i for i in range(1, len(shots)) if shots[i]["set"] != shots[i - 1]["set"]
                 or shots[i].get("transition") in ("flash", "wipe_left")]
    assert set(whooshes) <= set(real_cuts), (whooshes, real_cuts)


# ---------------------------------------------------------------- pacing gate on synthetic videos

def test_pacing_static_clip_fails() -> None:
    clip = TMP / "static.mp4"
    _ff("-f", "lavfi", "-i", "color=c=0x3060a0:s=360x640:r=30:d=6", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
        "-t", "6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip))
    rep = boredom(clip)
    assert not rep.passed, rep.format()
    assert rep.dead_pct > 90 and rep.longest_dead_s >= 5.5 and rep.events_per_10s == 0, rep.format()
    assert not rep.gate("hook_motion").passed and rep.gate("overload").passed


def test_pacing_lively_clip_passes() -> None:
    clip = TMP / "lively.mp4"
    _ff("-f", "lavfi", "-i", "testsrc2=s=360x640:r=30:d=10", "-f", "lavfi", "-i", "sine=f=330:r=48000:d=10",
        "-filter_complex",
        "[0:v]drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='between(mod(t,2),0.3,0.47)'[v];"
        "[1:a]volume='if(between(mod(t,2),0.3,0.45),0.8,0.08)':eval=frame[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip))
    rep = pacing(clip, SpecTiming(10.0, ((0.0, 10.0),), (), (), 6.0))
    assert rep.passed, rep.format()
    assert 4 <= rep.events_per_10s <= 9 and rep.dead_pct < 5 and rep.overload_pct < 3, rep.format()
    assert rep.breathing_room is True and rep.first_second_energy > rep.median_energy


def test_pacing_overedited_clip_fails_as_overload() -> None:
    clip = TMP / "strobe.mp4"
    _ff("-f", "lavfi", "-i", "color=c=gray:s=360x640:r=30:d=6", "-f", "lavfi", "-i",
        "anoisesrc=d=6:c=white:a=0.3:r=48000", "-filter_complex",
        "[0:v]noise=alls=80:allf=t+u,drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='lt(mod(t,0.3),0.1)'[v]",
        "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip))
    rep = pacing(clip)
    assert not rep.passed, rep.format()
    assert rep.overload_pct > 50, rep.format()  # still measured while the gate is warn-only
    assert rep.gate("overload").passed is (not retention.OVERLOAD_BLOCKS), rep.format()
    assert not rep.passed, rep.format()  # the strobe still fails on its event rate
    assert rep.events_per_10s > 9 and not rep.gate("event_rate").passed, rep.format()
    reasons = {r for w in rep.windows for r in w.reasons}
    assert {"close_events", "chaos"} <= reasons, reasons


def test_pacing_flags_planned_sfx_pileup() -> None:
    clip = TMP / "lively.mp4"
    if not clip.is_file():
        test_pacing_lively_clip_passes()
    piled = SpecTiming(10.0, ((0.0, 10.0),), ((3.0, "pop"), (3.05, "ding"), (3.1, "impact")), (), None)
    rep = pacing(clip, piled)
    assert any("sfx_pileup" in w.reasons for w in rep.windows), rep.format()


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
