"""Effects and transitions, all procedural and seeded (same frame -> same pixels).

Canvas effects take `tr` = seconds since the effect started. Image ops work on finished RGB frames.
"""

from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from .draw import Canvas, Color, Vec
from .ease import clamp, hash01, out_cubic

PALETTE: tuple[Color, ...] = ((239, 71, 111), (255, 209, 102), (6, 214, 160), (17, 138, 178), (155, 93, 229),
                              (255, 140, 66))


def impact(cv: Canvas, x: float, y: float, r: float, tr: float, color: Color = (255, 209, 102),
           seed: int | str = 0, dur: float = 0.28) -> None:
    """Comic burst: jagged star that pops out and fades, plus thin speed spokes."""
    if not 0 <= tr < dur:
        return
    q = tr / dur
    k = out_cubic(min(1.0, q * 2.2))
    a = int(255 * (1 - q) ** 0.7)
    n = 12
    pts = []
    for i in range(n * 2):
        rr = r * k * (1.0 if i % 2 == 0 else 0.45 + 0.15 * hash01(seed, i))
        ang = math.pi * i / n + hash01(seed, "rot") * 0.5
        pts.append((x + rr * math.cos(ang), y + rr * math.sin(ang)))
    cv.poly(pts, fill=(color[0], color[1], color[2], a))
    cv.poly([(x + (px - x) * 0.55, y + (py - y) * 0.55) for px, py in pts], fill=(255, 255, 255, a))
    for i in range(8):
        ang = 2 * math.pi * (i + hash01(seed, "sp", i)) / 8
        r0, r1 = r * (0.9 + 0.6 * k), r * (1.2 + 0.9 * k)
        cv.line([(x + r0 * math.cos(ang), y + r0 * math.sin(ang)), (x + r1 * math.cos(ang), y + r1 * math.sin(ang))],
                (20, 20, 24, a), max(1.0, r * 0.04))


def shockwave(cv: Canvas, x: float, y: float, r: float, tr: float, color: Color = (255, 255, 255),
              dur: float = 0.45) -> None:
    if not 0 <= tr < dur:
        return
    q = tr / dur
    cv.ellipse((x, y), r * out_cubic(q), r * out_cubic(q) * 0.35, outline=(color[0], color[1], color[2], int(255 * (1 - q))),
               width=max(1.0, r * 0.06 * (1 - q)))


def dust(cv: Canvas, x: float, y: float, s: float, tr: float, seed: int | str = 0, dur: float = 0.6,
         color: Color = (190, 180, 170)) -> None:
    """Landing/skid puffs at ground point (x, y), s = character height in px."""
    if not 0 <= tr < dur:
        return
    q = tr / dur
    for i in range(7):
        side = -1 if i % 2 else 1
        d = s * (0.08 + 0.22 * hash01(seed, "d", i)) * out_cubic(q)
        r = s * (0.03 + 0.05 * hash01(seed, "r", i)) * (0.6 + 0.8 * q)
        cv.circle((x + side * d, y - r * 0.6 - s * 0.05 * q * hash01(seed, "u", i)), r,
                  fill=(color[0], color[1], color[2], int(200 * (1 - q))))


def speed_lines(cv: Canvas, w: int, h: int, t: float, seed: int | str = 0, density: int = 26,
                color: Color = (20, 20, 24), alpha: int = 90, radial: bool = False) -> None:
    """Screen-space streaks. radial=True gives anime focus lines toward the centre."""
    a = (color[0], color[1], color[2], alpha)
    for i in range(density):
        r1 = hash01(seed, "y", i, int(t * 30))
        r2 = hash01(seed, "l", i, int(t * 30))
        if radial:
            ang = 2 * math.pi * (i + r1 * 0.6) / density
            rad = math.hypot(w, h) / 2
            r0 = rad * (0.62 + 0.25 * r2)
            cx, cy = w / 2, h / 2
            cv.poly([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                     (cx + rad * math.cos(ang - 0.02), cy + rad * math.sin(ang - 0.02)),
                     (cx + rad * math.cos(ang + 0.02), cy + rad * math.sin(ang + 0.02))], fill=a, screen=True)
        else:
            y = r1 * h
            x0 = (r2 * 1.4 - 0.2) * w
            cv.line([(x0, y), (x0 + w * (0.15 + 0.25 * r2), y)], a, 1.5 + 2 * r1, screen=True)


def trail(cv: Canvas, pts: list[Vec], width: float, color: Color = (20, 20, 24)) -> None:
    """Tapered smear behind a fast-moving point (pts oldest -> newest), alpha ramps up toward the head."""
    n = len(pts)
    for i in range(1, n):
        f = i / (n - 1)
        cv.line([pts[i - 1], pts[i]], (color[0], color[1], color[2], int(150 * f)), max(1.0, width * f), cap=False)


def confetti(cv: Canvas, w: int, h: int, tr: float, seed: int | str = 0, n: int = 70, dur: float = 2.5) -> None:
    if not 0 <= tr < dur:
        return
    fade = clamp((dur - tr) / 0.4)
    for i in range(n):
        x0 = hash01(seed, "x", i) * w
        vy = h * (0.25 + 0.35 * hash01(seed, "v", i))
        y = -h * 0.1 * hash01(seed, "o", i) + vy * tr + h * 0.06 * tr * tr
        if y > h + 20:
            continue
        x = x0 + w * 0.04 * math.sin(tr * (2 + 3 * hash01(seed, "f", i)) + i)
        ang = tr * (4 + 8 * hash01(seed, "r", i)) + i
        sz = 5 + 7 * hash01(seed, "s", i)
        c = PALETTE[i % len(PALETTE)]
        dx, dy = math.cos(ang) * sz, math.sin(ang) * sz * 0.5
        cv.poly([(x - dx, y - dy), (x + dy * 0.6, y - dx * 0.6), (x + dx, y + dy), (x - dy * 0.6, y + dx * 0.6)],
                fill=(c[0], c[1], c[2], int(255 * fade)), screen=True)


def sparkle(cv: Canvas, x: float, y: float, s: float, t: float, color: Color = (255, 230, 120),
            seed: int | str = 0) -> None:
    k = 0.5 + 0.5 * math.sin(t * 9 + hash01(seed) * 6.28)
    r = s * (0.4 + 0.6 * k)
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.22
        a = math.pi / 4 * i
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    cv.poly(pts, fill=color)


def flash(cv: Canvas, tr: float, dur: float = 0.18, color: Color = (255, 255, 255)) -> None:
    if 0 <= tr < dur:
        a = int(230 * (1 - tr / dur) ** 2)
        cv.rect(0, 0, cv.w, cv.h, fill=(color[0], color[1], color[2], a), screen=True)


# ---- finished-frame image ops -------------------------------------------------------------
@lru_cache(maxsize=8)
def _vignette_mask(w: int, h: int, strength: float) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    m = 1 - strength * np.clip(d - 0.35, 0, 1) ** 1.6 / 0.65 ** 1.6
    return Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8), "L").convert("RGB")


def vignette(img: Image.Image, strength: float = 0.35) -> Image.Image:
    return ImageChops.multiply(img, _vignette_mask(img.width, img.height, round(strength, 3)))


def grain(img: Image.Image, amount: float, frame: int, seed: int = 0) -> Image.Image:
    if amount <= 0:
        return img
    rng = np.random.default_rng((seed * 1_000_003 + frame) & 0xFFFFFFFF)
    a = np.asarray(img).astype(np.int16)
    n = rng.normal(0, 255 * amount, a.shape[:2]).astype(np.int16)[..., None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8), "RGB")


TRANSITIONS: tuple[str, ...] = ("cut", "fade", "wipe_left", "wipe_right", "iris", "flash", "slide_left", "zoom",
                                "dip_black")


def transition(a: Image.Image, b: Image.Image, kind: str, p: float) -> Image.Image:
    """Blend finished frame a -> b at progress p in [0,1]."""
    if kind not in TRANSITIONS:
        raise ValueError(f"unknown transition {kind!r}; known: {', '.join(TRANSITIONS)}")
    p = clamp(p)
    if p <= 0:
        return a
    if p >= 1 or kind == "cut":
        return b
    w, h = a.size
    e = 0.5 - 0.5 * math.cos(math.pi * p)
    if kind == "fade":
        return Image.blend(a, b, e)
    if kind == "dip_black":
        black = Image.new("RGB", a.size, (0, 0, 0))
        return Image.blend(a, black, e * 2) if e < 0.5 else Image.blend(black, b, e * 2 - 1)
    if kind == "flash":
        white = Image.new("RGB", a.size, (255, 255, 255))
        return Image.blend(a, white, min(1.0, e * 3)) if e < 0.5 else Image.blend(white, b, min(1.0, (e - 0.5) * 3))
    if kind in ("wipe_left", "wipe_right"):
        edge = int(w * e)
        mask = Image.new("L", a.size, 0)
        d = ImageDraw.Draw(mask)
        if kind == "wipe_left":
            d.rectangle((w - edge, 0, w, h), fill=255)
        else:
            d.rectangle((0, 0, edge, h), fill=255)
        return Image.composite(b, a, mask)
    if kind == "iris":
        r = math.hypot(w, h) / 2 * e
        mask = Image.new("L", a.size, 0)
        ImageDraw.Draw(mask).ellipse((w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), fill=255)
        return Image.composite(b, a, mask)
    if kind == "slide_left":
        out = Image.new("RGB", a.size)
        off = int(w * e)
        out.paste(a, (-off, 0))
        out.paste(b, (w - off, 0))
        return out
    # zoom: a scales up and fades into b
    k = 1 + 0.6 * e
    big = a.resize((int(w * k), int(h * k)), Image.Resampling.BILINEAR)
    crop = big.crop(((big.width - w) // 2, (big.height - h) // 2, (big.width - w) // 2 + w, (big.height - h) // 2 + h))
    return Image.blend(crop, b, e)
