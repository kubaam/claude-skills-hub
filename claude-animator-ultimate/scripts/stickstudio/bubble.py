"""Speech bubble for a quoted line: the mocking or doubting quote is drawn in a white comic bubble whose tail
points at the shot's subject, while the voice speaks it (the reference Shorts show the rival's jab this way).

The bubble sits in the top band, clear of the caption band (y 0.62-0.78 H) and of the phone UI at the very top.
When the subject's head is itself high in the frame (a close-up), the bubble moves to the top corner away from it.
"""
from __future__ import annotations

import functools
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LEAD_S = 0.06  # the bubble opens just before the first quoted word
HOLD_S = 0.45  # and stays this long after the last one, so a short jab can be read
POP_S = 0.18  # open: scale 0 -> 1.08 -> 1
FADE_S = 0.12
MAX_WORDS = 12  # a longer quote is narration, not a jab: no bubble
TOP_FRAC = 0.115  # bubble top edge (fraction of height), below the Shorts top bar
HIGH_SUBJECT_FRAC = 0.40  # subject above this height: corner placement
INK = (22, 18, 26)


def quote_text(raw: str) -> str:
    return raw.strip().strip("\"“”").strip()


def _wrap(text: str, fnt: ImageFont.FreeTypeFont, max_w: float) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and fnt.getlength(trial) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


@functools.lru_cache(maxsize=32)
def _sprite(text: str, font_path: str, w: int, max_frac: float) -> Image.Image:
    """The bubble body (no tail) with its text, cached per quote and layout width."""
    size = max(14, round(w * 0.05))
    fnt = ImageFont.truetype(font_path, size)
    pad = round(size * 0.7)
    lines = _wrap(text, fnt, w * max_frac - 2 * pad)
    while len(lines) > 3 and size > 18:  # never more than three lines: shrink instead
        size -= 2
        fnt = ImageFont.truetype(font_path, size)
        lines = _wrap(text, fnt, w * max_frac - 2 * pad)
    line_h = round(size * 1.18)
    tw = max(fnt.getlength(ln) for ln in lines)
    bw, bh = round(tw + 2 * pad), round(line_h * len(lines) + 1.4 * pad)
    stroke = max(3, round(w * 0.006))
    im = Image.new("RGBA", (bw + 2 * stroke, bh + 2 * stroke), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((stroke // 2, stroke // 2, bw + stroke * 1.5, bh + stroke * 1.5), radius=round(pad * 1.1),
                        fill=(255, 255, 255, 255), outline=INK + (255,), width=stroke)
    y = stroke + 0.7 * pad
    for ln in lines:
        d.text(((bw + 2 * stroke) / 2, y), ln, font=fnt, anchor="ma", fill=INK + (255,))
        y += line_h
    return im


def _scale(age: float) -> float:
    if age >= POP_S:
        return 1.0
    p = age / POP_S
    c1 = 1.4  # back-out overshoot of about 7 %
    return max(0.0, 1 + (c1 + 1) * (p - 1) ** 3 + c1 * (p - 1) ** 2)


def alpha_at(t: float, start: float, end: float) -> tuple[float, float]:
    """(age since open, opacity) for shot-local time t and a quote window; opacity 0 when closed."""
    t0, t1 = start - LEAD_S, end + HOLD_S
    if t < t0 or t >= t1:
        return 0.0, 0.0
    return t - t0, min(1.0, (t1 - t) / FADE_S)


def draw(img: Image.Image, text: str, font_path: Path, subject: tuple[float, float], age: float,
         alpha: float) -> Image.Image:
    """Composite the bubble for `text` onto `img`, tail toward the subject point (screen px)."""
    text = quote_text(text)
    if alpha <= 0 or not text or len(text.split()) > MAX_WORDS:
        return img
    w, h = img.size
    sx, sy = subject
    high = sy < HIGH_SUBJECT_FRAC * h
    body = _sprite(text, str(font_path), w, 0.46 if high else 0.74)
    s = _scale(age)
    if s <= 0.02:
        return img
    bw, bh = body.size
    if high:  # close-up: the corner away from the face
        cx = w * (0.27 if sx > w / 2 else 0.73)
    else:
        cx = min(max(sx, w * 0.08 + bw / 2), w * 0.92 - bw / 2)
    top = h * TOP_FRAC
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    # tail: from the bubble's lower edge (on the speaker's side) toward the subject, stopping short of it
    half = w * 0.03
    bx, by = min(max(sx, cx - bw / 2 + 2.5 * half), cx + bw / 2 - 2.5 * half), top + bh - 4
    ty = max(by + h * 0.05, sy - h * 0.09)
    tx = bx + min(max(sx - bx, -1.2 * (ty - by)), 1.2 * (ty - by))  # steeper than 40 deg: a tail, not a sliver
    length = math.hypot(tx - bx, ty - by)
    if length > h * 0.11:  # cap the tail; a long spike reads as a pointer, not a voice
        f = h * 0.11 / length
        tx, ty = bx + (tx - bx) * f, by + (ty - by) * f
    d = ImageDraw.Draw(layer)
    stroke = max(3, round(w * 0.006))
    tri = [(bx - half, by - 2), (bx + half, by - 2), (tx, ty)]
    d.polygon(tri, fill=(255, 255, 255, 255), outline=INK + (255,), width=stroke)
    b = body if s == 1.0 else body.resize((max(1, round(bw * s)), max(1, round(bh * s))), Image.LANCZOS)
    layer.alpha_composite(b, (round(cx - b.width / 2), round(top + (bh - b.height) / 2)))
    # cover the tail's base edge so the tail joins the body without a line
    if s >= 0.98:
        d.polygon([(bx - half + stroke, by - stroke * 2.2), (bx + half - stroke, by - stroke * 2.2),
                   (bx + (tx - bx) * 0.12, by + (ty - by) * 0.12)], fill=(255, 255, 255, 255))
    if alpha < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: round(v * alpha)))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
