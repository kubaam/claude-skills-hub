"""One-word pop captions for narrated-cartoon Shorts (Pillow overlay + .ass export).

Look (RicksClips3000-style Shorts, tuned on rendered toon frames): one word at a time (sometimes two short
ones), centred, centre ~70.6 % of frame height, white heavy rounded sans (bundled Fredoka Bold) ~6.2 % of
frame height, +0.04 em letter spacing so the thick black outline (13 % of the font size) separates the
letters, plus a soft dark drop shadow; one key word per sentence in yellow. Each word pops
0.8 -> 1.07 -> 1.0 over 3 frames (out_back), then hard-swaps to the next word (no fade).
Fonts load from the repo's fonts/ directory first (BUNDLED_FONTS), then fall back to system fonts.
Everything is a pure function of its inputs.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import binary_fill_holes

from .draw import FONT_DIRS, Color, hex_color
from .ease import clamp

GAP_FILL_S = 0.25  # gaps shorter than this are bridged; longer gaps leave the screen empty
FIT_WIDTH_FRAC = 0.9  # a word wider than this fraction of the frame is shrunk to fit
FONTS_DIR = Path(__file__).resolve().parents[2] / "fonts"
# name -> (file in FONTS_DIR, size scale that evens out x-height against Fredoka)
BUNDLED_FONTS: dict[str, tuple[str, float]] = {
    "fredoka": ("Fredoka-Bold.ttf", 1.0),  # default: rounded, heavy, open counters at phone size
    "nunito": ("Nunito-Black.ttf", 1.0),  # rounded, a bit narrower and darker
    "lilita": ("LilitaOne-Regular.ttf", 1.0),  # condensed display: long words stay big
    "luckiest": ("LuckiestGuy-Regular.ttf", 0.9),  # comic all-caps (x-height = cap height, so smaller)
}


@dataclass(frozen=True)
class Word:
    """One spoken word with its timing in seconds (same shape as voice word timings)."""

    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Caption:
    text: str
    start: float
    end: float
    highlight: bool = False


@dataclass(frozen=True)
class CaptionStyle:
    font: str = "fredoka"  # BUNDLED_FONTS key or a .ttf/.otf file name inside FONTS_DIR
    font_files: tuple[str, ...] = ("arlrdbd.ttf", "seguibl.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf")  # fallback
    font_path: str | None = None  # explicit .ttf/.otf; overrides font and font_files
    size_frac: float = 0.062  # font size / frame height (119 px at 1920)
    y_frac: float = 0.706  # caption centre / frame height
    fill: str = "#ffffff"
    stroke_frac: float = 0.13  # outline width / font size (0.16 starts closing the dot of the i)
    stroke: str = "#000000"
    tracking_frac: float = 0.04  # extra letter spacing / font size
    shadow: str = "#000000"
    shadow_offset_frac: float = 0.05  # down-right shadow offset / font size
    shadow_blur_frac: float = 0.07  # Gaussian radius / font size
    shadow_alpha: float = 0.6
    highlight: str = "#ffd43b"
    pop_frames: float = 3.0
    pop_from: float = 0.8
    pop_peak: float = 1.07
    fps: float = 30.0
    uppercase: bool = False
    ss: int = 2  # supersampling factor

    def __post_init__(self) -> None:
        if self.font not in BUNDLED_FONTS and Path(self.font).suffix.lower() not in (".ttf", ".otf"):
            raise ValueError(f"unknown caption font {self.font!r}; use one of {sorted(BUNDLED_FONTS)} or a .ttf/.otf name")
        if Path(self.font).name != self.font:
            raise ValueError(f"caption font must be a bare name inside {FONTS_DIR}, got {self.font!r}")
        if not -0.1 <= self.tracking_frac <= 0.5 or not 0 <= self.stroke_frac <= 0.3:
            raise ValueError(f"bad tracking_frac={self.tracking_frac} / stroke_frac={self.stroke_frac}")
        if self.size_frac <= 0 or not 0 <= self.y_frac <= 1:
            raise ValueError(f"bad size_frac={self.size_frac} / y_frac={self.y_frac}")
        if self.pop_frames <= 0 or self.fps <= 0 or self.ss < 1:
            raise ValueError(f"bad pop_frames={self.pop_frames} fps={self.fps} ss={self.ss}")
        if not 0 < self.pop_from <= 1 <= self.pop_peak:
            raise ValueError(f"need 0 < pop_from <= 1 <= pop_peak, got {self.pop_from}, {self.pop_peak}")
        if not 0 <= self.shadow_alpha <= 1:
            raise ValueError(f"shadow_alpha must be in [0,1], got {self.shadow_alpha}")


DEFAULT_STYLE = CaptionStyle()


def _norm(token: str) -> str:
    """Keyword-match form: lowercase, surrounding punctuation stripped."""
    return "".join(ch for ch in token.lower() if ch.isalnum() or ch in "'-").strip("'-")


def group_words(words: Sequence[Word], max_chars: int = 14, max_words: int = 2, min_dur: float = 0.18,
                keywords: Iterable[str] = ()) -> list[Caption]:
    """Turn word timings into on-screen captions (mostly one word each).

    A word shorter than `min_dur` is merged with the following word(s) while the joined text fits
    `max_chars`, the group stays within `max_words`, the pause between them is < GAP_FILL_S and the
    word does not end a sentence. Ends then stretch to the next start when the gap is < GAP_FILL_S.
    """
    if max_chars < 1 or max_words < 1 or min_dur < 0:
        raise ValueError(f"bad grouping params max_chars={max_chars} max_words={max_words} min_dur={min_dur}")
    keys = {_norm(k) for k in keywords} - {""}
    prev_end = -math.inf
    for i, w in enumerate(words):
        if not w.text.strip():
            raise ValueError(f"word {i} is empty")
        if not (math.isfinite(w.start) and math.isfinite(w.end)) or w.end <= w.start or w.start < 0:
            raise ValueError(f"word {i} {w.text!r} has bad timing {w.start}..{w.end}")
        if w.start < prev_end - 1e-6:
            raise ValueError(f"word {i} {w.text!r} starts at {w.start} before previous word ends at {prev_end}")
        prev_end = w.end

    groups: list[list[Word]] = []
    i = 0
    while i < len(words):
        group = [words[i]]
        i += 1
        while i < len(words) and len(group) < max_words:
            last, nxt = group[-1], words[i]
            text = " ".join(x.text.strip() for x in group) + " " + nxt.text.strip()
            if (last.end - last.start >= min_dur or len(text) > max_chars or nxt.start - last.end >= GAP_FILL_S
                    or last.text.strip()[-1] in ".!?…,;:"):
                break
            group.append(nxt)
            i += 1
        groups.append(group)

    caps = [Caption(" ".join(x.text.strip() for x in g), g[0].start, g[-1].end,
                    any(_norm(t) in keys for x in g for t in x.text.split())) for g in groups]
    for j in range(len(caps) - 1):
        if caps[j + 1].start - caps[j].end < GAP_FILL_S:
            c = caps[j]
            caps[j] = Caption(c.text, c.start, caps[j + 1].start, c.highlight)
    return caps


def captions_at(captions: Sequence[Caption], t: float) -> Caption | None:
    """Caption on screen at time t (start <= t < end); captions must be sorted and non-overlapping."""
    j = bisect_right(captions, t, key=lambda c: c.start) - 1
    return captions[j] if j >= 0 and t < captions[j].end else None


@lru_cache(maxsize=8)
def _back_c1(overshoot: float) -> float:
    """out_back constant whose peak overshoot equals `overshoot` (peak = 4c^3 / (27 (c+1)^2))."""
    lo, hi = 0.0, 100.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if 4 * mid ** 3 / (27 * (mid + 1) ** 2) < overshoot:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def pop_scale(age: float, style: CaptionStyle) -> float:
    """Scale of a caption `age` seconds after it appeared: pop_from -> pop_peak -> 1.0 (out_back)."""
    p = clamp(age * style.fps / style.pop_frames)
    span = 1.0 - style.pop_from
    if p >= 1.0 or span <= 0:
        return 1.0
    c1 = _back_c1((style.pop_peak - 1.0) / span)
    u = p - 1.0
    return style.pop_from + span * (1 + (c1 + 1) * u ** 3 + c1 * u ** 2)


@lru_cache(maxsize=16)
def _resolve(font_path: str | None, font: str, font_files: tuple[str, ...]) -> tuple[Path, float]:
    if font_path is not None:
        p = Path(font_path)
        if not p.is_file():
            raise FileNotFoundError(f"caption font_path not found: {p}")
        return p, 1.0
    name, scale = BUNDLED_FONTS.get(font, (font, 1.0))
    if (FONTS_DIR / name).is_file():
        return FONTS_DIR / name, scale
    for name in font_files:  # system fallback: first name found in any font dir wins (font_files order)
        for d in FONT_DIRS:
            if (d / name).is_file():
                return d / name, 1.0
    raise FileNotFoundError(f"no caption font found; tried {font!r} in {FONTS_DIR} and {font_files} in "
                            f"{[str(d) for d in FONT_DIRS]}")


def resolve_font(style: CaptionStyle) -> tuple[Path, float]:
    """Font file the style renders with and its size scale: font_path, else fonts/<font>, else a system font."""
    return _resolve(style.font_path, style.font, style.font_files)


@lru_cache(maxsize=64)
def _font(path: Path, size_px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), max(1, size_px))


def _runs(text: str, fnt: ImageFont.FreeTypeFont, stroke: int,
          track: float) -> tuple[list[tuple[float, str]], tuple[float, float, float, float]]:
    """Per-character x offsets (left/baseline origin, `track` px extra spacing) and the inked bbox with stroke."""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    runs = [(fnt.getlength(text[:i]) + i * track, ch) for i, ch in enumerate(text)]
    boxes = [probe.textbbox((x, 0), ch, font=fnt, anchor="ls", stroke_width=stroke) for x, ch in runs
             if not ch.isspace()]
    if not boxes:
        return runs, (0.0, 0.0, 0.0, 0.0)
    return runs, (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes),
                  max(b[3] for b in boxes))


def _tile(caption: Caption, t: float, w: int, h: int, style: CaptionStyle) -> tuple[Image.Image, int, int]:
    """Caption sprite at final resolution plus the top-left frame position where it goes."""
    text = caption.text.upper() if style.uppercase else caption.text
    return _sprite(text, caption.highlight, pop_scale(t - caption.start, style), w, h, style)


@lru_cache(maxsize=64)  # a settled word (pop == 1.0) is drawn once, not once per frame
def _sprite(text: str, highlight: bool, pop: float, w: int, h: int,
            style: CaptionStyle) -> tuple[Image.Image, int, int]:
    ss = style.ss
    path, scale = resolve_font(style)
    base = style.size_frac * h * ss * scale
    _, (l0, _, r0, _) = _runs(text, _font(path, round(base)), round(base * style.stroke_frac),
                              base * style.tracking_frac)
    fit = min(1.0, FIT_WIDTH_FRAC * w * ss / max(1.0, r0 - l0))
    size = base * fit * pop

    fnt = _font(path, round(size))
    stroke = max(1, round(size * style.stroke_frac))
    off = round(size * style.shadow_offset_frac)
    blur = size * style.shadow_blur_frac
    runs, (l, tp, r, b) = _runs(text, fnt, stroke, size * style.tracking_frac)
    pad = off + math.ceil(blur * 3) + 2
    ax = math.ceil((pad - l) / ss) * ss  # origin on a multiple of ss so it maps to a whole output pixel
    ay = math.ceil((pad - tp) / ss) * ss
    tw = math.ceil((ax + r + pad) / ss) * ss
    th = math.ceil((ay + b + pad) / ss) * ss

    colour = hex_color(style.highlight if highlight else style.fill, 255)
    outline = Image.new("L", (tw, th), 0)
    d = ImageDraw.Draw(outline)
    for x, ch in runs:  # all outlines first, then all fills: a letter's outline never covers its neighbour
        d.text((ax + x, ay), ch, font=fnt, fill=255, anchor="ls", stroke_width=stroke, stroke_fill=255)
    # counters enclosed by the outline become solid ink (as libass draws them), never background specks
    alpha = np.asarray(outline)
    outline = Image.fromarray(np.where(binary_fill_holes(alpha > 127), np.uint8(255), alpha))
    glyphs = Image.new("RGBA", (tw, th), hex_color(style.stroke, 0))
    glyphs.putalpha(outline)
    d = ImageDraw.Draw(glyphs)
    for x, ch in runs:
        d.text((ax + x, ay), ch, font=fnt, fill=colour, anchor="ls")
    mask = Image.new("L", (tw, th), 0)
    mask.paste(glyphs.getchannel("A"), (off, off))
    mask = mask.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: round(v * style.shadow_alpha))
    out = Image.new("RGBA", (tw, th), hex_color(style.shadow, 0))
    out.putalpha(mask)
    out = Image.alpha_composite(out, glyphs).resize((tw // ss, th // ss), Image.Resampling.BOX)
    asc, desc = fnt.getmetrics()  # centre the ascender..descender box (stable height across words)
    return (out, round(w / 2 - (ax + (l + r) / 2) / ss),
            round(style.y_frac * h - (ay - (asc - desc) / 2) / ss))


def render_caption_layer(caption: Caption | None, t: float, w: int, h: int,
                         style: CaptionStyle = DEFAULT_STYLE) -> Image.Image:
    """Transparent w x h RGBA overlay with `caption` as it looks at time t (empty when None)."""
    if w <= 0 or h <= 0:
        raise ValueError(f"bad layer size {w}x{h}")
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if caption is not None:
        tile, x, y = _tile(caption, t, w, h, style)
        layer.paste(tile, (x, y))  # layer is empty, so a plain paste equals alpha compositing (and clips)
    return layer


def burn(frame: Image.Image, captions: Sequence[Caption], t: float,
         style: CaptionStyle = DEFAULT_STYLE) -> Image.Image:
    """Frame with the caption active at time t composited on top (same mode as the input)."""
    cap = captions_at(captions, t)
    if cap is None:
        return frame.copy()
    layer = render_caption_layer(cap, t, frame.width, frame.height, style)
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert(frame.mode)


@lru_cache(maxsize=16)
def _line_height_em(path: Path) -> float:
    """(OS/2 usWinAscent + usWinDescent) / unitsPerEm, the height libass scales Fontsize to (VSFilter rule).

    Falls back to FreeType's ascender + descender for a font without a readable OS/2 table.
    """
    data = path.read_bytes()
    tables: dict[bytes, int] = {}
    if len(data) >= 12:
        n = struct.unpack_from(">H", data, 4)[0]
        for i in range(n):
            rec = 12 + 16 * i
            if rec + 16 <= len(data):
                tag, _, off, _ = struct.unpack_from(">4sIII", data, rec)
                tables[tag] = off
    os2, head = tables.get(b"OS/2"), tables.get(b"head")
    if os2 is not None and head is not None and os2 + 78 <= len(data) and head + 20 <= len(data):
        win_ascent, win_descent = struct.unpack_from(">HH", data, os2 + 74)
        units = struct.unpack_from(">H", data, head + 18)[0]
        if units and win_ascent + win_descent:
            return (win_ascent + win_descent) / units
    return sum(_font(path, 1000).getmetrics()) / 1000


def _ass_time(s: float) -> str:
    cs = max(0, round(s * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _ass_colour(c: Color | str, alpha: float = 1.0) -> str:
    r, g, b = hex_color(c)[:3]
    return f"&H{round((1 - alpha) * 255):02X}{b:02X}{g:02X}{r:02X}"


def to_ass(captions: Sequence[Caption], w: int, h: int, style: CaptionStyle, out_path: str | Path) -> Path:
    """Write an .ass subtitle file with the same look, for `ffmpeg -vf ass=file.ass` burn-in.

    Burn it with `ffmpeg -vf <ass_filter(path)>` so libass loads the same bundled font from FONTS_DIR.
    shortcut: no shadow blur (libass \\blur would soften the outline too) and the font size is converted from
    Pillow em px to libass units by the font's ascender+descender; render with burn() when pixel-exact
    matching matters.
    """
    if w <= 0 or h <= 0:
        raise ValueError(f"bad video size {w}x{h}")
    out = Path(out_path)
    path, scale = resolve_font(style)
    probe = _font(path, 1000)
    family, sub = probe.getname()
    name = family if sub in ("Regular", "Bold") or not sub else f"{family} {sub}"
    bold = -1 if sub and "Bold" in sub and "Bold" not in family else 0
    em = style.size_frac * h * scale
    size = em * _line_height_em(path)  # libass Fontsize = OS/2 winAscent + winDescent, not the em
    head = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}", "WrapStyle: 2",
        "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
         "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
         "MarginR, MarginV, Encoding"),
        (f"Style: Pop,{name},{round(size)},{_ass_colour(style.fill)},{_ass_colour(style.fill)},"
         f"{_ass_colour(style.stroke)},{_ass_colour(style.shadow, style.shadow_alpha)},{bold},0,0,0,100,100,"
         f"{em * style.tracking_frac:.1f},0,1,{em * style.stroke_frac:.1f},{em * style.shadow_offset_frac:.1f},"
         f"5,0,0,0,1"),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    c1 = _back_c1((style.pop_peak - 1.0) / max(1e-9, 1.0 - style.pop_from))
    peak_p = 1 - 2 * c1 / (3 * (c1 + 1))  # progress where out_back peaks
    t_peak = round(peak_p * style.pop_frames / style.fps * 1000)
    t_end = round(style.pop_frames / style.fps * 1000)
    s0, s1 = round(style.pop_from * 100), round(style.pop_peak * 100)
    pos = f"\\pos({round(w / 2)},{round(style.y_frac * h)})"
    lines: list[str] = []
    for c in captions:
        text = c.text.upper() if style.uppercase else c.text
        text = text.replace("\\", "/").replace("{", "(").replace("}", ")")
        colour = f"\\c&H{_ass_colour(style.highlight)[4:]}&" if c.highlight else ""
        tags = (f"{{{pos}{colour}\\fscx{s0}\\fscy{s0}\\t(0,{t_peak},\\fscx{s1}\\fscy{s1})"
                f"\\t({t_peak},{t_end},\\fscx100\\fscy100)}}")
        lines.append(f"Dialogue: 0,{_ass_time(c.start)},{_ass_time(c.end)},Pop,,0,0,0,,{tags}{text}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(head + lines) + "\n", encoding="utf-8", newline="\n")
    return out


def _ff_arg(p: Path) -> str:
    """A path as an ffmpeg filter option value: escaped once for the option parser, then for the filtergraph."""
    s = str(p.resolve()).replace("\\", "/")
    for specials in ("\\':", "\\',;[]"):
        s = "".join("\\" + ch if ch in specials else ch for ch in s)
    return s


def ass_filter(ass_path: str | Path, style: CaptionStyle = DEFAULT_STYLE) -> str:
    """ffmpeg -vf value that burns `ass_path` with libass reading fonts from the style's font folder."""
    return f"ass=filename={_ff_arg(Path(ass_path))}:fontsdir={_ff_arg(resolve_font(style)[0].parent)}"
