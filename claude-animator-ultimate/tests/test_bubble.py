"""Speech bubble: placement, timing window, and the cases that must draw nothing."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from stickstudio import bubble  # noqa: E402
from stickstudio.captions import CaptionStyle, resolve_font  # noqa: E402

W, H = 1080, 1920
FONT = resolve_font(CaptionStyle())[0]


def _blank() -> Image.Image:
    return Image.new("RGB", (W, H), (40, 90, 140))


def _white_cols(img: Image.Image, y0: float, y1: float) -> np.ndarray:
    a = np.asarray(img)[round(H * y0):round(H * y1)]
    return np.where((a > 245).all(axis=2).any(axis=0))[0]


def test_bubble_sits_in_top_band_and_leaves_caption_band_clear() -> None:
    out = bubble.draw(_blank(), '"Flat tires? You are parking."', FONT, (540, 1000), age=1.0, alpha=1.0)
    a = np.asarray(out)
    white = (a > 245).all(axis=2)
    rows = np.where(white.any(axis=1))[0]
    assert rows.min() >= H * 0.10 and rows.max() <= H * 0.40
    assert not white[round(H * 0.62):round(H * 0.78)].any()


def test_high_subject_moves_bubble_to_far_corner() -> None:
    out = bubble.draw(_blank(), '"Nobody builds like that."', FONT, (800, 500), age=1.0, alpha=1.0)
    cols = _white_cols(out, 0.10, 0.25)
    assert cols.size and cols.mean() < W / 2


def test_nothing_drawn_when_closed_or_too_long() -> None:
    base = _blank()
    assert bubble.draw(base, '"Hi there."', FONT, (540, 960), age=1.0, alpha=0.0) is base
    long_q = '"' + " ".join(["word"] * (bubble.MAX_WORDS + 1)) + '"'
    assert bubble.draw(base, long_q, FONT, (540, 960), age=1.0, alpha=1.0) is base


def test_window_opens_early_and_holds_after_the_quote() -> None:
    assert bubble.alpha_at(0.9, 1.0, 2.0)[1] == 0.0
    assert bubble.alpha_at(1.0 - bubble.LEAD_S / 2, 1.0, 2.0)[1] == 1.0
    assert bubble.alpha_at(2.0 + bubble.HOLD_S / 2, 1.0, 2.0)[1] > 0.0
    assert bubble.alpha_at(2.0 + bubble.HOLD_S + 0.01, 1.0, 2.0)[1] == 0.0


def test_pop_overshoots_then_settles() -> None:
    peak = max(bubble._scale(i / 100 * bubble.POP_S) for i in range(101))
    assert 1.03 < peak < 1.15
    assert bubble._scale(bubble.POP_S) == 1.0
