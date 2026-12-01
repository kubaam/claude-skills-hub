"""Edge-case tests for the gp-hybrid spec, pose math, captions and routing. Run: python -m pytest -q test_hybrid.py"""
from __future__ import annotations

import pytest

from gp import spec as S
import hybrid as H

BASE = {"duration": 2, "figures": [{"id": "h", "look": "hero"}], "solids": [{"id": "box", "shape": "cube"}]}


def film(**over: object) -> S.Film:
    return S.parse_film({**BASE, **over})


def test_minimal_spec_defaults() -> None:
    f = film()
    assert f.size == (1080, 1920) and f.frames == 60 and f.mode == "3d" and f.lineart


@pytest.mark.parametrize("bad, field", [
    ({"size": [1081, 1920]}, "size"),
    ({"fps": 0}, "fps"),
    ({"mode": "4d"}, "mode"),
    ({"background": "red"}, "background"),
    ({"figures": [{"id": "a"}, {"id": "a"}]}, "duplicate"),
    ({"figures": [{"poses": [{"t": 0, "pose": "moonwalk"}]}]}, "unknown"),
    ({"figures": [{"poses": [{"t": 2, "pose": "stand"}, {"t": 1, "pose": "wave"}]}]}, "sorted"),
    ({"figures": [{"grabs": [{"solid": "nope"}]}]}, "unknown solid"),
    ({"texts": [{"text": "x", "t0": 2, "t1": 1}]}, "after"),
    ({"palette": {"cape": "#000000"}}, "palette"),
])
def test_rejects_bad_specs(bad: dict[str, object], field: str) -> None:
    with pytest.raises(S.SpecError, match=field):
        film(**bad)


def test_duration_from_audio_and_missing() -> None:
    raw = {k: v for k, v in BASE.items() if k != "duration"}
    assert S.parse_film(raw, audio_seconds=7.4).duration == pytest.approx(8.0)
    with pytest.raises(S.SpecError, match="duration"):
        S.parse_film(raw)


def test_blend_weight_holds_then_snaps() -> None:
    assert S.blend_weight(0.0, 0.0, 2.0) == 0.0
    assert S.blend_weight(1.6, 0.0, 2.0) == 0.0          # still holding before the snap window
    assert 0.0 < S.blend_weight(1.85, 0.0, 2.0) < 1.0
    assert S.blend_weight(2.0, 0.0, 2.0) == 1.0
    assert S.blend_weight(0.5, 0.5, 0.5) == 1.0           # zero-length gap never divides by zero


def test_strokes_are_deterministic_and_hero_has_traits() -> None:
    f = film(figures=[{"id": "h", "look": "hero", "poses": [{"t": 0, "pose": "walk"}]}])
    a = S.figure_strokes(f.figures[0], 0.5, 15, f.boil)
    assert a == S.figure_strokes(f.figures[0], 0.5, 15, f.boil)
    assert a != S.figure_strokes(f.figures[0], 0.5, 17, f.boil)   # boil changes per drawing
    mats = {m for _, _, m, _ in a}
    assert {"hair", "glasses", "skin", "outfit"} <= mats


def test_grab_moves_prop_with_hand() -> None:
    f = film(figures=[{"id": "h", "moves": [{"t": 0, "x": 0}, {"t": 2, "x": 3}], "grabs": [{"t0": 0.5, "t1": 1.5, "solid": "box"}]}])
    assert S.held_solid(f, "box", 0.2) is None
    assert S.held_solid(f, "box", 1.0) is f.figures[0]
    assert S.hand_world(f.figures[0], 1.5)[0] > S.hand_world(f.figures[0], 0.5)[0]


def test_caption_chunks_break_on_punctuation_and_hold() -> None:
    words = [{"w": w, "t0": i * 0.3, "t1": i * 0.3 + 0.25} for i, w in enumerate("He found it. Nobody claimed the box".split())]
    ch = H.caption_chunks(words)
    assert ch[0][2] == "He found it."
    assert all(a[1] == b[0] for a, b in zip(ch, ch[1:]))         # no gaps between captions
    assert H.caption_chunks([]) == []
    assert H.ass_time(3661.239) == "1:01:01.24"


def test_text_scale_bounds() -> None:
    assert S.text_scale(0.9, 1.0, 2.0) == 0.0 and S.text_scale(2.1, 1.0, 2.0) == 0.0
    assert S.text_scale(1.5, 1.0, 2.0) == 1.0


def test_pick_routes_by_brief() -> None:
    assert H.pick("long ink paper lesson for learning")[0][1].name == "animator:long2d"
    assert H.pick("hero carries a box 3d stickman short")[0][1].name == "gp-hybrid"
