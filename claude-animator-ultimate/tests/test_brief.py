"""Brief -> compose -> spec: a weak writer fills a form, code does the craft (run: python tests/test_brief.py)."""

from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from stickstudio import brief, compose, spec

EXAMPLE = ROOT / "examples" / "briefs" / "comet.json"
TMP = Path(tempfile.mkdtemp(prefix="brief_"))


def _raw() -> dict[str, object]:
    return json.loads(EXAMPLE.read_text("utf-8"))


def _errors(raw: dict[str, object]) -> list[str]:
    try:
        brief.parse(raw)
    except brief.BriefErrors as exc:
        return exc.errors
    return []


def test_example_parses() -> None:
    b = brief.parse(_raw())
    assert b.beats[0].beat == "hook" and len(b.beats) == 9 and b.cast["eng"] == "engineer"
    assert all(len(f.sources) == 2 for f in b.facts)


def test_errors_name_path_and_fix() -> None:
    raw = _raw()
    beats = raw["beats"]  # type: ignore[index]
    raw["cast"]["eng"] = "wizard"  # type: ignore[index]
    beats[0]["do"] = "dance"  # type: ignore[index]
    beats[3]["prop"]["on_word"] = "million"  # type: ignore[index]
    beats[7]["beat"] = "payoff"  # type: ignore[index]  # no reveal left
    errs = _errors(raw)
    joined = "\n".join(errs)
    assert "cast.eng: role 'wizard' is not allowed; use one of: engineer" in joined, joined
    assert "beats[0].do: 'dance' is not allowed; use one of:" in joined, joined
    assert "beats[3].prop.on_word: 'million' is not a word of this beat's text" in joined, joined
    assert "a story needs one beat \"reveal\"" in joined, joined
    # a crack needs an airliner in that place
    raw = _raw()
    raw["places"]["tank"]["objects"] = ["test_pool"]  # type: ignore[index]
    assert any("a crack grows on an airliner" in e for e in _errors(raw))
    # facts need two sources with real quotes
    raw = _raw()
    raw["facts"][0]["sources"] = [{"url": "wiki", "quote": "tank"}]  # type: ignore[index]
    errs = _errors(raw)
    assert any("needs 2 sources" in e for e in errs) and any("is not a web address" in e for e in errs)
    assert any("at least 4 consecutive words" in e for e in errs), errs
    # long sentences are split, not accepted
    raw = _raw()
    raw["beats"][2]["text"] = " ".join(["word"] * 20)  # type: ignore[index]
    assert any("20 words; one sentence of at most 17" in e for e in _errors(raw))
    assert brief.parse(_raw())  # the untouched example stays valid
    assert "Use ONLY the listed values" in brief.form() and "engineer" in brief.form()


def test_compose_is_a_valid_film() -> None:
    b = brief.parse(_raw())
    d = compose.compose(b)
    assert compose.compose(b) == d  # deterministic
    film = spec.parse(copy.deepcopy(d))
    assert len(film.shots) == 9 and film.format.kind == "short"
    kinds = [s["camera"]["type"] for s in d["shots"]]  # type: ignore[index]
    assert all(a != b_ for a, b_ in zip(kinds, kinds[1:])), kinds  # never the same camera twice in a row
    # the hook opens wide on the person WITH the story object, never on a talking head (owner 2026-11-26)
    assert kinds[0] == "wide" and d["shots"][7]["light"] == "night"  # type: ignore[index]
    for s in d["shots"]:  # type: ignore[union-attr]
        for a in s["actors"]:
            assert a.get("pose") not in (None, "stand") or a.get("action") or a.get("keys") or a.get("to") \
                or s["beat"] in ("doubt", "bridge"), (s["text"], a)  # every actor acts
    ins = [s for s in d["shots"] if s["camera"]["type"] == "insert"]  # type: ignore[union-attr,index]
    assert ins and all(isinstance(s["camera"]["look_at"], list) for s in ins)
    changes = [c for s in d["shots"] for c in s.get("changes", [])]  # type: ignore[union-attr]
    assert {"id": "cycles", "at": "word:thousand", "dur": 1.2, "to": {"value": 1000}} in changes, changes
    assert any(c["to"] == {"rip": 1} and c["at"] == "word:rips" for c in changes), changes
    tank = d["sets"]["tank"]["items"]  # type: ignore[index]
    jet = next(i for i in tank if i["type"] == "airliner")
    tk = next(i for i in tank if i["type"] == "tank")
    assert jet["at"] == tk["at"] and jet["id"] == "testjet" and jet["z"] > 0  # the plane sits in the tank
    assert any(i["type"] == "hand_pump" for i in tank) and any(i["type"] == "counter" for i in tank)
    assert d["sets"]["office"]["items"][0]["type"] == "room"  # type: ignore[index]
    # the whole pre-render gate (schema, references, lint, hook/script score, director) passes
    sys.path.insert(0, str(ROOT / "scripts"))
    import studio

    path = TMP / "comet.json"
    path.write_text(json.dumps(d, indent=2), "utf-8")
    res = studio.validate_spec(path)
    assert res.ok, "\n".join(res.lines)


def test_compose_handles_roles_places_and_long() -> None:
    raw = _raw()
    raw["cast"] = {"hero": "kid", "rival": "king"}
    raw["places"] = {"park": {"kind": "nature", "objects": ["tent"]}, "hall": {"kind": "home"}}
    for i, bt in enumerate(raw["beats"]):  # type: ignore[union-attr]
        bt["place"] = "park" if i % 2 == 0 else "hall"
        bt["who"] = ["hero", "rival"][: len(bt["who"])]
        bt.pop("prop", None)
    d = compose.compose(brief.parse(raw))
    film = spec.parse(copy.deepcopy(d))
    assert film.cast["hero"].height == 1.2 and d["cast"]["rival"]["look"]["headwear"] == "crown"  # type: ignore[index]
    assert d["sets"]["hall"]["world"]["preset"] == "studio"  # type: ignore[index]
    # live Gemini Emu War run: a counter reused for another quantity (10000 -> 9860 -> 986), the second actor on the
    # insert line, and a 600 m ground that left a hole far out
    raw = _raw()
    raw["beats"][4]["prop"]["value"] = 500  # type: ignore[index]  # 1000 -> 500
    assert any("counter 'cycles' goes down to 500" in e for e in _errors(raw)), _errors(raw)
    raw = _raw()
    raw["beats"][3]["who"] = ["eng", "boss"]  # type: ignore[index]  # the counter insert, now with two actors
    d = compose.compose(brief.parse(raw))
    ins = d["shots"][3]  # type: ignore[index]
    assert ins["camera"]["type"] == "insert" and ins["actors"][1]["at"][0] < 0, ins  # type: ignore[index]
    assert d["sets"]["tank"]["items"][0]["size"] == [compose.GROUND_SIZE]  # type: ignore[index]
    # a beat with nobody in a place with no story object must not render an empty room (live Emu War run)
    raw = _raw()
    raw["beats"][1]["place"] = "office"  # type: ignore[index]
    shot = compose.compose(brief.parse(raw))["shots"][1]  # type: ignore[index]
    assert [a["id"] for a in shot["actors"]] == ["eng"], shot
    raw = _raw()
    raw["format"] = "long"
    errs = _errors(raw)
    assert any("needs >= 60 beats" in e for e in errs) and any("opens a chapter" in e for e in errs), errs

def test_fact_gate() -> None:
    from stickstudio import facts

    pages = {
        "https://en.wikipedia.org/wiki/Comet": "<p>In water-tank testing ... after 3,057 flight cycles (1,221 actual)"
        " G-ALYU burst open. The entire fuselage was tested in a dedicated water tank. It broke up in mid-air while"
        " operating BOAC Flight 781.</p><script>var x='after 9 cycles'</script>",
        "https://www.aircraftinvestigation.info/a.html": "There it was submerged in a special built water tank. On 24"
        " June 1954 after 3057 flight cycles G-ALYU burst open.",
        "https://travelandtannins.com/t/": "&ldquo;Two of them broke apart in mid-air over the Mediterranean&rdquo;",
    }
    url = {"W": "https://en.wikipedia.org/wiki/Comet", "A": "https://www.aircraftinvestigation.info/a.html",
           "T": "https://travelandtannins.com/t/"}

    def fetch(u: str) -> str:
        if u not in pages:
            raise OSError(f"404 {u}")
        return facts.page_text(pages[u])

    raw = _raw()
    for f in raw["facts"]:  # type: ignore[union-attr]
        for s in f["sources"]:
            s["url"] = url["W"] if "wikipedia" in s["url"] else url["A"] if "aircraft" in s["url"] else url["T"]
    rep = facts.check(brief.parse(raw), fetch)
    assert rep.ok, rep.errors
    bad = copy.deepcopy(raw)
    bad["facts"][1]["claim"] = "The test fuselage burst open after 4,000 flight cycles"  # type: ignore[index]
    bad["facts"][0]["sources"][1]["quote"] = "submerged in a giant golden water tank"  # type: ignore[index]
    bad["facts"][2]["sources"][1]["url"] = "https://travelandtannins.com/missing/"  # type: ignore[index]
    bad["beats"][5]["text"] = "On squeeze 4,000, a crack creeps from one sharp square window corner."  # type: ignore[index]
    rep = facts.check(brief.parse(bad), fetch)
    joined = "\n".join(rep.errors)
    assert not rep.ok
    assert "the number 4000 is not on any page" in joined, joined
    assert "facts[0].sources[1].quote: 'submerged in a giant golden water tank' is not on" in joined, joined
    assert "facts[2].sources[1].url: https://travelandtannins.com/missing/ cannot be opened" in joined, joined
    assert "facts[0]: proven by 1 website(s)" in joined and "facts[2]: proven by 1 website(s)" in joined, joined
    assert "beats[5].text: says 4000, but no proven fact states 4000" in joined, joined
    # two pages of one site are one website; years are not "numbers" a fact must carry
    assert facts.domain("https://de.wikipedia.org/x") == facts.domain("https://en.wikipedia.org/y") == "wikipedia.org"
    assert facts.numbers("In 1954, after 3,057 cycles and 1.5 years") == {"3057", "1 5"}
    # Wikipedia HTML puts citation markers between sentences; the API text (used by research) has none
    html_text = facts.page_text("<p>2,500 rounds had been fired.<sup>[ 12 ]</sup> The number of birds killed is"
                                " uncertain[citation needed]: about 50.</p>")
    assert facts.norm("2,500 rounds had been fired. The number of birds killed is uncertain: about 50") \
        in facts.norm(html_text)

WINDMILL = {"parts": [
    {"shape": "cylinder", "size": [4, 4, 9], "at": [0, 0, 0], "color": "#d9c8a4"},
    {"shape": "cone", "size": [4.6, 4.6, 2.5], "at": [0, 0, 9], "color": "#8a3b2e"},
    {"shape": "box", "size": [0.4, 0.3, 10], "at": [0, -2.3, 4.5], "color": "#5a4636", "rot": [0, 45, 0]},
    {"shape": "box", "size": [0.4, 0.3, 10], "at": [0, -2.3, 4.5], "color": "#5a4636", "rot": [0, -45, 0]},
    {"shape": "ball", "size": [0.8, 0.8, 0.8], "at": [0, -2.4, 9.1], "color": "#3b3f45"},
]}


def test_custom_objects_cover_any_story() -> None:
    # user rule 2026-11-26: a story about anything must show its object; the writer designs what the kit lacks
    raw = _raw()
    raw["custom"] = {"windmill": WINDMILL}
    raw["places"]["gate"]["objects"] = ["windmill"]  # type: ignore[index]
    assert any("shape: 'ball' is not allowed" in e for e in _errors(raw))  # strict mode names the fix
    b = brief.parse(raw, repair=True)
    assert b.custom["windmill"][4]["shape"] == "sphere" and b.objects["gate"] == ("windmill",)
    d = compose.compose(b)
    item = next(i for i in d["sets"]["gate"]["items"] if i["type"] == "custom")  # type: ignore[index]
    assert item["id"] == "windmill" and len(item["parts"]) == 5 and item["footprint"] >= 2.3
    assert item["at"][1] >= 3.5 + item["footprint"] * 0.9  # behind the stage, clear of the actors
    spec.parse(copy.deepcopy(d))
    from stickstudio import plan

    assert plan.custom_extent(item["parts"]) == (2.8, 14.5)
    boxes = plan.set_obstacles([item])
    assert boxes and boxes[0][1][2] == 14.5  # lenses stay out of it
    bad = _raw()
    bad["custom"] = {"tiny": {"parts": [{"shape": "box", "size": [0.1, 0.1, 0.1], "at": [0, 0, 0]}]},
                     "huge": {"parts": [{"shape": "box", "size": [900, 1, 1], "at": [0, 0, 0]}]}}
    errs = _errors(bad)
    assert any("custom.tiny: the object is 0.10 m tall" in e for e in errs), errs
    assert any("custom.huge.parts[0].size: each side is 0.02-40 metres" in e for e in errs), errs
    # the hook's place must show something; the error offers the custom route
    empty = _raw()
    empty["places"]["tank"]["objects"] = []  # type: ignore[index]
    empty["beats"][5].pop("prop")  # type: ignore[index]
    empty["beats"][6].pop("prop")  # type: ignore[index]
    assert any("design it under \"custom\"" in e for e in _errors(empty)), _errors(empty)


def test_character_voices() -> None:
    # quoted lines are read by the speaking character's voice; one voice per cast member, never the narrator's
    from stickstudio import render, voice

    film = spec.parse(compose.compose(brief.parse(_raw())))
    casting = render.character_voices(film)
    assert casting == {"Planes fly in air, kid, not in bathwater!": "en-GB-RyanNeural"}, casting  # boss = 2nd male
    assert film.voice.voice not in casting.values()
    voice.set_quote_voices(casting)
    try:
        segs = voice.voice_segments('His boss laughs, "Planes fly in air, kid, not in bathwater!"', film.voice.voice)
        assert segs == [("His boss laughs,", film.voice.voice),
                        ("Planes fly in air, kid, not in bathwater!", "en-GB-RyanNeural")], segs
        assert voice.voice_segments("No quote.", film.voice.voice) == [("No quote.", film.voice.voice)]
        assert voice.voice_segments('He says "something else".', film.voice.voice)[0][1] == film.voice.voice
    finally:
        voice.set_quote_voices({})


def test_lyria_bed_loops_and_takes_the_synth_shape() -> None:
    # optional Lyria music: a cached track loops without a hole and inherits the synth bed's level and silences
    import math
    import wave

    import numpy as np

    from stickstudio import lyria
    from stickstudio.sfx import SR

    old = lyria.CACHE
    lyria.CACHE = TMP / "lyria"
    lyria.CACHE.mkdir(parents=True, exist_ok=True)
    try:
        t = np.arange(3 * SR) / SR
        tone = (0.3 * np.sin(2 * math.pi * 220 * t) * 32767).astype("<i2")
        with wave.open(str(lyria.track_path("curious")), "wb") as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
            w.writeframes(np.repeat(tone, 2).tobytes())
        n = 8 * SR  # longer than the 3 s track: it must loop
        bed = lyria.bed("curious", n)
        assert bed.shape == (n, 2)
        rms = np.sqrt((bed.reshape(-1, SR // 10, 2) ** 2).mean(axis=(1, 2)))
        assert rms.min() > 0.5 * rms.max(), (rms.min(), rms.max())  # no hole at the loop points
        synth = np.full((n, 2), 0.1)
        synth[3 * SR:4 * SR] = 0.0  # a gap before a punchline
        shaped = lyria.shape_like(bed, synth)
        assert np.abs(shaped[int(3.3 * SR):int(3.7 * SR)]).max() < 1e-3  # the gap is kept
        assert abs(np.sqrt((shaped ** 2).mean()) / np.sqrt((synth ** 2).mean()) - 1) < 0.05  # same level
        assert not lyria.enabled()  # off unless STICKSTUDIO_MUSIC=lyria
    finally:
        lyria.CACHE = old


def test_real_read_counts_spoken_words() -> None:
    # live Emu War run: 111 written words "read too slow" because 57,034 / 9,860 / 2,500 are 14 spoken words
    from stickstudio import lint

    assert [lint.count_spoken_words(t) for t in ("57,034", "3,057", "2,500", "1.5", "100", "1,000,000")] == \
        [5, 4, 4, 3, 2, 2]
    text = "So the soldiers fire 9,860 rounds. Then 57,034 bounties are paid. You see, emus run fast."
    rep = lint.lint_script(text, duration_s=7.0, wps_band=(2.6, 3.9))
    assert "word_count" not in rep.rule_ids(), rep.findings  # 15 written / 7 s = 2.1 w/s, but 23 spoken = 3.3


def test_repair_maps_wrong_choices() -> None:
    # small models write "building" or "watch"; repair mode maps them instead of spending a model round
    raw = _raw()
    raw["places"]["office"] = {"kind": "building"}  # type: ignore[index]
    raw["cast"]["boss"] = "CEO"  # type: ignore[index]
    raw["beats"][2]["do"] = "watch"  # type: ignore[index]
    raw["beats"][2]["feel"] = "smug"  # type: ignore[index]
    raw["beats"][2]["who"] = ["boss", "ghost"]  # type: ignore[index]
    raw["places"]["gate"]["objects"] = ["airliner", "spaceship"]  # type: ignore[index]
    assert _errors(raw)  # strict mode still reports them
    b = brief.parse(raw, repair=True)
    assert b.places["office"] == "town" and b.cast["boss"] == "boss" and b.beats[2].do == "stand"
    assert b.beats[2].feel == "smirk" and b.beats[2].who == ("boss",) and b.objects["gate"] == ("airliner",)
    assert len(b.repairs) == 6, b.repairs
    raw["beats"][0]["text"] = "What if?"  # type: ignore[index]
    raw["beats"][3]["text"] = " ".join(["x"] * 18)  # type: ignore[index]
    try:
        brief.parse(raw, repair=True)
        raise AssertionError("text errors must still fail in repair mode")
    except brief.BriefErrors as exc:
        assert any("18 words" in e for e in exc.errors), exc.errors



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
