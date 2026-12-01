"""A film without researched facts: an invented story around one real mechanism."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from stickstudio import auto, brief, compose  # noqa: E402

DEMO = Path(__file__).resolve().parents[1] / "examples"


def _raw() -> dict[str, object]:
    return json.loads(auto.EXAMPLE_BRIEF.read_text("utf-8"))


def test_prompts_without_facts_ask_for_an_invented_story() -> None:
    assert auto.facts_text([]) == auto.PARABLE
    assert "REAL MECHANISM" in auto.hook_prompt("why trains carry sand", [], [])
    assert "invented cartoon parable" in auto.critic_prompt(_raw(), [])


def test_an_invented_story_counts_its_own_things() -> None:
    lines = [{"beat": "escalate", "text": "Then 300 hens crowd the small yard."}]
    assert not [p for p in auto.script_problems(lines, [], "short") if "no proven fact" in p]


def test_a_fiction_brief_needs_no_facts() -> None:
    raw = _raw()
    raw["facts"], raw["fiction"] = [], True
    assert brief.parse(raw, repair=True).facts == ()
    raw["fiction"] = False
    try:
        brief.parse(raw, repair=True)
    except brief.BriefErrors as exc:
        assert any(e.startswith("facts") for e in exc.errors)
    else:
        raise AssertionError("a brief without facts passed")


def test_the_named_object_is_framed_with_the_hero() -> None:
    b = brief.parse(_raw(), repair=True)
    place = next(p for p, objs in b.objects.items() if objs)
    spec = compose.compose(b)
    hook = spec["shots"][0]
    assert "from" in hook["camera"] and "look_at" in hook["camera"]  # the hook shows the place's story object
    item = compose._object_items(place, b.objects[place], {}, b.custom)[0]
    view = compose.subject_view(b, item)
    assert view is not None and view["from"][1] <= -2.6  # the actor at the origin stays whole in the frame


def test_a_small_object_stands_beside_the_hero() -> None:
    items = compose._object_items("p", ("crate", "car"), {}, None)
    at = {i["type"]: i["at"] for i in items}
    assert at["crate"] == list(compose.NEAR_SPOTS[0]) and at["car"][1] > 3.0


def test_a_line_is_cut_on_its_words_into_short_holds() -> None:
    from types import SimpleNamespace

    from stickstudio import plan

    words = [SimpleNamespace(start=0.4 * i) for i in range(15)]  # a 6 s line
    timing = SimpleNamespace(words=words, duration=6.0, fps=30)
    cuts = plan.cut_frames(SimpleNamespace(), timing)  # type: ignore[arg-type]
    assert len(cuts) >= 2 and cuts == sorted(cuts)
    assert plan.longest_hold(SimpleNamespace(), timing) <= 2.6  # type: ignore[arg-type]
    assert cuts[-1] / 30 <= 6.0 - plan.CUT_EDGE_S


def test_one_film_one_palette() -> None:
    assert auto.film_palette("Why trains carry sand") == auto.film_palette("Why trains carry sand")
    assert auto.film_palette("x") in auto.PALETTES


def test_views_alternate_between_a_fast_move_and_a_hard_cut() -> None:
    from stickstudio import plan

    cuts = [30, 80]
    assert plan.cut_view(cuts, 0, 30) == plan.CUT_VIEWS[0]
    mid = plan.cut_view(cuts, 33, 30)  # 0.1 s into a 0.4 s move: between the two views
    assert plan.CUT_VIEWS[0][0] < mid[0] < plan.CUT_VIEWS[1][0]
    assert plan.cut_view(cuts, 50, 30) == plan.CUT_VIEWS[1]
    assert plan.cut_view(cuts, 80, 30) == plan.CUT_VIEWS[2]  # a hard cut: the new view on its first frame


def test_the_line_picks_the_object_it_names_best() -> None:
    raw = _raw()
    b = brief.parse(raw, repair=True)
    place = next(p for p, objs in b.objects.items() if objs)
    from dataclasses import replace

    b = replace(b, objects={**b.objects, place: ("crate", "barrel")})
    beat = replace(b.beats[0], place=place, text="He rolls the barrel past a crate.")
    item = compose.named_object(b, beat)
    assert item is not None and item["type"] == "barrel"  # both named: the more specific match, then the first
