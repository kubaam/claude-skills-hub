"""Captions: word grouping, pop timing, overlay placement, bundled fonts, .ass export + libass burn.

Run: python -X utf8 tests/test_captions.py
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.ndimage import binary_fill_holes  # noqa: E402

from stickstudio.captions import (BUNDLED_FONTS, FONTS_DIR, Caption, CaptionStyle, Word, ass_filter,  # noqa: E402
                                  burn, captions_at, group_words, pop_scale, render_caption_layer, resolve_font,
                                  to_ass)
from stickstudio.draw import FONT_DIRS  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out"
W, H = 540, 960
STYLE = CaptionStyle()


def _raises_value_error(words: list[Word]) -> bool:
    try:
        group_words(words)
    except ValueError:
        return True
    return False


def test_group_validation() -> None:
    assert group_words([]) == []
    assert _raises_value_error([Word("one", 0.0, 0.5), Word("two", 0.4, 0.8)])  # overlap
    assert _raises_value_error([Word("one", 0.5, 0.5)])  # zero length
    assert _raises_value_error([Word("one", 0.6, 0.2)])  # reversed
    assert _raises_value_error([Word("  ", 0.0, 0.2)])  # empty text
    assert not _raises_value_error([Word("a", 0.0, 0.3), Word("b", 0.3, 0.6)])  # touching is fine


def test_group_merging_and_punctuation() -> None:
    caps = group_words([Word("a", 0.0, 0.1), Word("dog", 0.1, 0.5), Word("ate", 0.5, 0.9),
                        Word("it.", 0.9, 1.0), Word("then", 1.0, 1.4)])
    assert [c.text for c in caps] == ["a dog", "ate", "it.", "then"]  # "it." is short but ends a sentence
    long = group_words([Word("the", 0.0, 0.1), Word("extraordinarily", 0.1, 0.9)])
    assert [c.text for c in long] == ["the", "extraordinarily"]  # 19 chars > max_chars
    alone = group_words([Word("incomprehensibilities", 0.0, 1.0)])
    assert alone[0].text == "incomprehensibilities"
    three = group_words([Word("in", 0, 0.1), Word("a", 0.1, 0.15), Word("box", 0.15, 0.5)], max_words=3)
    assert [c.text for c in three] == ["in a box"]
    paused = group_words([Word("so", 0.0, 0.1), Word("what", 0.5, 0.9)])
    assert [c.text for c in paused] == ["so", "what"]  # a real pause blocks merging


def test_gap_handling() -> None:
    caps = group_words([Word("first", 0.0, 0.4), Word("second", 0.5, 0.9), Word("third", 1.5, 1.9)])
    assert caps[0].end == 0.5  # 0.1 s gap bridged
    assert caps[1].end == 0.9  # 0.6 s gap kept empty
    assert captions_at(caps, 0.45) is caps[0]
    assert captions_at(caps, 1.2) is None
    assert captions_at(caps, -0.1) is None
    assert captions_at(caps, 1.9) is None  # end is exclusive
    assert captions_at(caps, 1.5) is caps[2]


def test_keyword_highlight_flag() -> None:
    caps = group_words([Word("The", 0, 0.3), Word("MONEY!", 0.3, 0.7), Word("vanished", 0.7, 1.2)],
                       keywords={"money", "Vanished."})
    assert [c.highlight for c in caps] == [False, True, True]


def test_pop_scale_timing() -> None:
    f = 1 / STYLE.fps
    assert STYLE.pop_frames == 3 and abs(pop_scale(0.0, STYLE) - 0.8) < 1e-9
    samples = [pop_scale(i * f / 10, STYLE) for i in range(31)]
    peak = max(samples)
    assert abs(peak - 1.07) < 0.002, peak
    assert 1.0 <= samples.index(peak) / 10 <= 2.0  # peak lands around frame 1.4 of 3
    assert pop_scale(3 * f, STYLE) == 1.0 and pop_scale(10.0, STYLE) == 1.0
    assert pop_scale(-1.0, STYLE) == 0.8
    assert pop_scale(f, STYLE) > 1.0  # the first frame after the start already overshoots (snappy)


def _alpha(img: Image.Image) -> np.ndarray:
    return np.asarray(img.getchannel("A"))


def test_layer_centred_and_in_band() -> None:
    cap = Caption("wow", 0.0, 1.0)
    layer = render_caption_layer(cap, 0.5, W, H, STYLE)
    assert layer.size == (W, H) and layer.mode == "RGBA"
    a = _alpha(layer)
    ys, xs = np.nonzero(a > 128)
    assert len(xs) > 0
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    assert abs(cx - W / 2) <= 0.02 * W, cx
    assert abs(cy - STYLE.y_frac * H) <= 0.02 * H, cy
    rows = np.nonzero(_alpha(layer).max(axis=1))[0]
    assert rows.min() > 0.6 * H and rows.max() < 0.8 * H, (rows.min(), rows.max())
    glyph_h = ys.max() - ys.min()
    assert 0.03 * H < glyph_h < 0.1 * H, glyph_h
    assert not _alpha(render_caption_layer(None, 0.5, W, H, STYLE)).any()
    # white fill and black outline both present
    rgb = np.asarray(layer.convert("RGB"))[a > 250]
    assert (rgb.min(axis=1) > 240).sum() > 50 and (rgb.max(axis=1) < 15).sum() > 50


def test_pop_grows_and_long_word_fits() -> None:
    cap = Caption("word", 0.0, 1.0)
    widths = []
    for t in (0.0, 2 / STYLE.fps, 0.5):
        xs = np.nonzero(_alpha(render_caption_layer(cap, t, W, H, STYLE)).max(axis=0) > 128)[0]
        widths.append(xs.max() - xs.min())
    assert widths[0] < widths[2] < widths[1], widths
    xs = np.nonzero(_alpha(render_caption_layer(Caption("incomprehensibilities", 0, 1), 0.5, W, H, STYLE))
                    .max(axis=0))[0]
    assert xs.min() > 0 and xs.max() < W - 1  # shrunk to fit, not clipped


def test_highlight_colour_present() -> None:
    hi = np.asarray(render_caption_layer(Caption("cash", 0, 1, True), 0.5, W, H, STYLE).convert("RGB")).astype(int)
    target = np.array([0xFF, 0xD4, 0x3B])
    assert (np.abs(hi - target).max(axis=2) < 12).sum() > 100
    plain = np.asarray(render_caption_layer(Caption("cash", 0, 1), 0.5, W, H, STYLE).convert("RGB")).astype(int)
    assert (np.abs(plain - target).max(axis=2) < 12).sum() == 0


def test_burn_and_determinism() -> None:
    caps = [Caption("hello", 0.0, 0.5), Caption("there.", 0.8, 1.2)]
    bg = Image.new("RGB", (W, H), (40, 120, 200))
    a, b = burn(bg, caps, 0.1, STYLE), burn(bg, caps, 0.1, STYLE)
    assert a.mode == "RGB" and a.tobytes() == b.tobytes()
    assert a.tobytes() != bg.tobytes()
    assert burn(bg, caps, 0.6, STYLE).tobytes() == bg.tobytes()  # gap: untouched
    la = render_caption_layer(caps[1], 0.85, W, H, STYLE)
    lb = render_caption_layer(caps[1], 0.85, W, H, STYLE)
    assert la.tobytes() == lb.tobytes()


def test_ass_export() -> None:
    caps = group_words([Word("this", 0.0, 0.42), Word("man", 0.42, 0.8), Word("found", 1.2, 1.55),
                        Word("$500.", 1.55, 2.0)], keywords={"$500"})
    path = to_ass(caps, 1080, 1920, STYLE, OUT / "captions_test.ass")
    txt = path.read_text(encoding="utf-8")
    dialogue = [ln for ln in txt.splitlines() if ln.startswith("Dialogue:")]
    assert len(dialogue) == 4
    assert dialogue[0].startswith("Dialogue: 0,0:00:00.00,0:00:00.42,Pop,")
    assert dialogue[1].startswith("Dialogue: 0,0:00:00.42,0:00:00.80,Pop,")
    assert dialogue[3].startswith("Dialogue: 0,0:00:01.55,0:00:02.00,Pop,") and dialogue[3].endswith("$500.")
    assert "\\c&H3BD4FF&" in dialogue[3] and "\\c&H" not in dialogue[0]
    assert "\\pos(540,1356)" in dialogue[0] and "\\fscx80" in dialogue[0] and "\\fad" not in txt
    assert "PlayResX: 1080" in txt and "PlayResY: 1920" in txt


def test_sample_strip() -> None:
    """Visual review: several words over a gradient, mid-pop and settled frames side by side."""
    words = [Word("this", 0.0, 0.3), Word("guy", 0.3, 0.6), Word("found", 0.6, 1.0), Word("a", 1.0, 1.1),
             Word("million", 1.1, 1.6), Word("dollars.", 1.6, 2.2), Word("unbelievable", 2.6, 3.4)]
    caps = group_words(words, keywords={"million", "dollars"})
    yy = np.linspace(0, 1, H)[:, None, None]
    grad = (np.array([62, 127, 210]) * (1 - yy) + np.array([255, 208, 138]) * yy).astype(np.uint8)
    bg = Image.fromarray(np.broadcast_to(grad, (H, W, 3)).copy(), "RGB")
    times = [caps[0].start + 0.2, caps[1].start + 1 / STYLE.fps, caps[1].start + 0.25,
             caps[2].start + 0.2, caps[3].start + 0.2, caps[4].start + 0.3]
    frames = [burn(bg, caps, t, STYLE) for t in times]
    strip = Image.new("RGB", (W * len(frames), H))
    for i, fr in enumerate(frames):
        strip.paste(fr, (i * W, 0))
    OUT.mkdir(parents=True, exist_ok=True)
    strip.save(OUT / "captions_sample.png")
    assert (OUT / "captions_sample.png").stat().st_size > 10_000


def _raises(exc: type[BaseException], fn: object, *args: object, **kw: object) -> bool:
    try:
        fn(*args, **kw)  # type: ignore[operator]
    except exc:
        return True
    return False


def test_font_loading_and_fallback() -> None:
    path, scale = resolve_font(STYLE)
    assert path == FONTS_DIR / "Fredoka-Bold.ttf" and scale == 1.0  # bundled default beats system fonts
    for key, (name, _) in BUNDLED_FONTS.items():
        assert (FONTS_DIR / name).is_file(), name
        assert resolve_font(CaptionStyle(font=key))[0] == FONTS_DIR / name
    assert resolve_font(CaptionStyle(font="Nunito-Black.ttf"))[0] == FONTS_DIR / "Nunito-Black.ttf"  # bare file name
    licences = FONTS_DIR / "licenses"
    assert {"Fredoka-OFL.txt", "Nunito-OFL.txt", "LilitaOne-OFL.txt", "LuckiestGuy-LICENSE.txt"} <= \
        {p.name for p in licences.iterdir()}
    assert not [p for p in FONTS_DIR.iterdir() if p.is_file() and p.suffix != ".ttf"]  # libass scans only fonts
    # a bundled file that is missing falls back to the first system font found
    missing = CaptionStyle(font="NotInRepo-Bold.ttf")
    system = [d / n for n in missing.font_files for d in FONT_DIRS if (d / n).is_file()]
    if system:
        assert resolve_font(missing)[0] == system[0]
    else:
        assert _raises(FileNotFoundError, resolve_font, missing)
    assert _raises(FileNotFoundError, resolve_font, CaptionStyle(font="NotInRepo.ttf", font_files=("nope.ttf",)))
    assert _raises(FileNotFoundError, resolve_font, CaptionStyle(font_path=str(OUT / "missing.ttf")))
    assert resolve_font(CaptionStyle(font_path=str(FONTS_DIR / "LilitaOne-Regular.ttf")))[1] == 1.0
    assert _raises(ValueError, CaptionStyle, font="comic-sans")  # unknown key, no font extension
    assert _raises(ValueError, CaptionStyle, font="../fonts/Fredoka-Bold.ttf")  # no path traversal
    assert _raises(ValueError, CaptionStyle, tracking_frac=0.9)


def test_each_bundled_font_renders() -> None:
    seen: set[bytes] = set()
    for key in BUNDLED_FONTS:
        st = CaptionStyle(font=key)
        layer = render_caption_layer(Caption("goodbye 3,057", 0, 1), 0.5, W, H, st)
        a = _alpha(layer)
        ys, xs = np.nonzero(a > 128)
        assert len(xs) > 500, key
        assert abs((xs.min() + xs.max()) / 2 - W / 2) <= 0.02 * W, key
        assert xs.min() > 0 and xs.max() < W - 1, key  # fits the frame
        assert abs((ys.min() + ys.max()) / 2 - st.y_frac * H) <= 0.03 * H, key
        rgb = np.asarray(layer.convert("RGB"))[a > 250]
        assert (rgb.min(axis=1) > 240).sum() > 50 and (rgb.max(axis=1) < 15).sum() > 50, key
        solid = a > 0
        assert (binary_fill_holes(solid) == solid).all(), key  # counters filled with ink, no background specks
        seen.add(layer.tobytes())
    assert len(seen) == len(BUNDLED_FONTS)  # every font really changes the look


def test_tracking_spaces_letters() -> None:
    def width(st: CaptionStyle) -> int:
        xs = np.nonzero(_alpha(render_caption_layer(Caption("nobody", 0, 1), 0.5, W, H, st)).max(axis=0) > 128)[0]
        return int(xs.max() - xs.min())

    tight, wide = width(replace(STYLE, tracking_frac=0.0)), width(STYLE)
    assert wide > tight * 1.03, (tight, wide)


def test_ass_fontsdir_burn() -> None:
    """libass (ffmpeg -vf ass) must load the bundled font through fontsdir and match the Pillow burn."""
    caps = [Caption("airliner", 0.0, 1.0)]
    w, h = 540, 960
    widths: dict[str, int] = {}
    for key in ("fredoka", "luckiest"):
        st = CaptionStyle(font=key)
        ass = to_ass(caps, w, h, st, OUT / "ass fonts" / f"{key}.ass")  # space in the path: escaping check
        filt = ass_filter(ass, st)
        assert "fontsdir=" in filt and "fonts" in filt
        png = OUT / f"ass_burn_{key}.png"
        r = subprocess.run(["ffmpeg", "-v", "verbose", "-y", "-f", "lavfi", "-i", f"color=c=0x3e7fd2:s={w}x{h}:d=1",
                            "-vf", filt, "-ss", "0.5", "-frames:v", "1", str(png)],
                           capture_output=True, text=True, timeout=120, check=False)
        assert r.returncode == 0, r.stderr[-800:]
        name = resolve_font(st)[0].name
        assert f"{name}'" in r.stderr.replace("\\", "/"), f"libass did not load {name}"
        img = np.asarray(Image.open(png).convert("RGB")).astype(int)
        white = np.nonzero((img.min(axis=2) > 235).any(axis=0))[0]
        assert len(white) > 50, key
        widths[key] = int(white.max() - white.min())
        bg = Image.new("RGB", (w, h), (0x3E, 0x7F, 0xD2))
        pil = np.asarray(burn(bg, caps, 0.5, st)).astype(int)
        pil_white = np.nonzero((pil.min(axis=2) > 235).any(axis=0))[0]
        pil_w = int(pil_white.max() - pil_white.min())
        assert abs(widths[key] - pil_w) <= 0.12 * pil_w, (key, widths[key], pil_w)  # same font, same size
    assert widths["fredoka"] != widths["luckiest"]


def test_font_review_strip() -> None:
    """Visual review: every bundled font over a busy two-tone background, plain and highlighted."""
    yy = np.linspace(0, 1, H)[:, None, None]
    grad = (np.array([62, 127, 210]) * (1 - yy) + np.array([255, 208, 138]) * yy).astype(np.uint8)
    bg = np.broadcast_to(grad, (H, W, 3)).copy()
    bg[:, ::40] = (240, 240, 240)  # white stripes: the outline must still separate the letters
    base = Image.fromarray(bg, "RGB")
    cells = [burn(base, [Caption(word, 0, 1, hi)], 0.5, CaptionStyle(font=key)).crop((0, int(0.6 * H), W, int(0.8 * H)))
             for key in BUNDLED_FONTS for word, hi in (("airliner", False), ("3,057", True))]
    strip = Image.new("RGB", (W * 2, cells[0].height * len(BUNDLED_FONTS)))
    for i, c in enumerate(cells):
        strip.paste(c, ((i % 2) * W, (i // 2) * c.height))
    OUT.mkdir(parents=True, exist_ok=True)
    strip.save(OUT / "captions_fonts.png")
    assert (OUT / "captions_fonts.png").stat().st_size > 10_000


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
