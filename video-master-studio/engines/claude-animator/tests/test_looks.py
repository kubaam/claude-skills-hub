"""Designed place looks, the asset library and the early script check (run: python -m pytest tests/test_looks.py)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from stickstudio import auto, brief, compose, retention

LOOK = {"sky_top": "#02060f", "sky_horizon": "#0a2a4a", "ground": "#3c5a5e", "ground2": "#4a6c70", "light": 0.3,
        "haze_m": 40, "sun_height": 85, "hills": False, "clouds": False, "scenery": False, "people": False,
        "floating": True}


def _raw() -> dict[str, object]:
    raw = json.loads((ROOT / "examples" / "briefs").glob("*.json").__next__().read_text("utf-8"))
    assert isinstance(raw, dict)
    return raw


def test_clean_look_clamps_and_rejects() -> None:
    assert brief.clean_look({**LOOK, "light": 9, "haze_m": 1})["light"] == 1.0  # type: ignore[index]
    assert brief.clean_look({**LOOK, "haze_m": 1})["haze_m"] == 60.0  # type: ignore[index]
    assert brief.clean_look({**LOOK, "light": 0.1})["light"] == 0.5  # type: ignore[index]  # the subject stays lit
    assert brief.clean_look({**LOOK, "ground": "blue"}) is None
    assert brief.clean_look("deep sea") is None
    partial = brief.clean_look({k: LOOK[k] for k in brief.LOOK_COLORS})
    assert partial is not None and partial["people"] is True and partial["scenery"] is False


def test_a_designed_place_composes_its_own_world() -> None:
    raw = _raw()
    places = raw["places"]
    assert isinstance(places, dict)
    pid = next(p for p, spec in places.items()
               if (spec.get("kind") if isinstance(spec, dict) else spec) not in auto.INDOOR_KINDS)
    spec = places[pid] if isinstance(places[pid], dict) else {"kind": places[pid]}
    places[pid] = {**spec, "look": LOOK}
    film = compose.compose(brief.parse(raw, repair=True))
    world = film["sets"][pid]["world"]
    assert world["top"] == LOOK["sky_top"] and world["fog"][1] == 60.0
    assert 0.6 < max(world["lit"]) < 1.1  # a dark place: dark sky, a subject that can still be seen
    assert film["sets"][pid]["dress"] == "none"  # nothing the script does not name is added
    ground = next(it for it in film["sets"][pid]["items"] if it["type"] == "ground")
    assert ground["colors"] == [LOOK["ground"], LOOK["ground2"]] and ground["horizon"] is False


def test_library_name_reuses_a_stored_asset(tmp_path: Path) -> None:
    (tmp_path / "bathyscaphe.json").write_text(json.dumps({"words": ["vessel", "trieste"], "parts": []}), "utf-8")
    index = auto.library_index(tmp_path)
    assert auto.library_name("bathyscaphe", [], index) == "bathyscaphe"
    assert auto.library_name("deep_vessel", ["bathyscaphe", "hull"], index) == "bathyscaphe"
    assert auto.library_name("steam_locomotive", ["train"], index) is None


def test_a_thousand_is_a_count_not_a_year() -> None:
    lines = ["A diver bolts a steel ball under a tank, but nobody trusts it.",
             "\"That tank will sink,\" laughs a sailor.", "Then the ball drops 1,000 meters.",
             "Now it passes 5,000 meters.", "Finally it lands at 10,916 meters.",
             "You see, the petrol in the tank floats on water.", "The window cracks."]
    assert retention.ladder_steps(lines) == 3
    assert auto.fix_years({"beats": [{"text": "The ball drops 2000 meters."}]}) == []


def test_script_problems_name_the_missing_parts() -> None:
    proven = [brief.Fact("The ball reached 10,916 meters.", ())]
    weak = [{"beat": "hook", "text": "A diver bolts a steel ball under a tank, but nobody trusts it."},
            {"beat": "setup", "text": "The diver wants to go deep."},
            {"beat": "payoff", "text": "It reached 12,000 meters in the end."}]
    found = auto.script_problems(weak, proven, "short")
    assert any("12000" in f for f in found)  # an unproven number
    assert any(f.startswith("script:") for f in found)  # the word budget
    assert any("reveal" in f.lower() for f in found)  # the scorer's own fix


def test_lessons_come_back_after_three_films(tmp_path: Path) -> None:
    work = tmp_path / "film"
    work.mkdir()
    for _ in range(auto.LESSONS_MIN):
        auto.learn(work, ["beats[3].text: names nothing visible; add a concrete object or number"])
    got = auto.lessons(work)
    assert len(got) == 1 and got[0].startswith(auto.AVOID) and "nothing visible" in got[0]
    assert "Mistakes earlier scripts made" in auto._fb(got) and "previous answer" not in auto._fb(got)


def test_topic_queries_fall_back_to_the_subject() -> None:
    got = auto.topic_queries("Why you could not survive inside a whale: what a sperm whale throat can")
    assert got[0].startswith("Why you could") and got[1] == "Why you could not survive inside a whale"
    assert "survive whale" in got and auto.topic_queries("Bathyscaphe Trieste")[0] == "Bathyscaphe Trieste"


def test_sense_critic_turns_a_low_score_into_line_fixes() -> None:
    raw = {"title": "T", "beats": [{"beat": "hook", "text": "A."}, {"beat": "setup", "text": "The whale weighs 170 g."}]}
    low = lambda _p: '{"score": 3, "problems": [{"line": 1, "why": "a whale cannot weigh grams", "fix": "drop it"}]}'
    got = auto.sense("whales", raw, [], low)
    assert len(got) == 1 and got[0].startswith("beats[1].text:") and "grams" in got[0]
    assert auto.sense("whales", raw, [], lambda _p: '{"score": 9, "problems": []}') == []
    assert auto.sense("whales", raw, [], lambda _p: "no json") == []


def test_a_sentence_without_its_subject_is_no_fact() -> None:
    m = auto.Material("Sperm whale", "https://en.wikipedia.org/wiki/Sperm_whale",
                      "It is the largest among the toothed whales, weighing about 170 g in that sample. "
                      "The sperm whale eats around 3 percent of its body weight per day in cold water.", [])
    page = ("Field notes say it is the largest among the toothed whales, weighing about 170 g in that sample. "
            "A sperm whale eats around 3 percent of its body weight per day in cold water, researchers found. ") * 3
    got = [s for s, _ in auto.confirmable(m, {"https://example.org/whales": page})]
    assert len(got) == 1 and got[0].startswith("The sperm whale eats")


def test_one_exact_encyclopedia_quote_is_a_fact() -> None:
    raw = _raw()
    raw["facts"] = [{"claim": "The whale dives 2,250 metres.",
                     "sources": [{"url": "https://en.wikipedia.org/wiki/Sperm_whale", "quote": "dives to 2,250 metres deep"}]}]
    assert len(brief.parse(raw, repair=True).facts[0].sources) == 1
    raw["facts"][0]["sources"][0]["url"] = "https://example.org/whales"
    try:
        brief.parse(raw, repair=True)
    except brief.BriefErrors as exc:
        assert any("needs 2 sources" in e for e in exc.errors)
    else:
        raise AssertionError("a single ordinary website must not prove a fact")
