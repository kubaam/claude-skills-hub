"""Supersampled Pillow canvas with a 2D camera (world px -> screen px).

World coordinates equal output pixels when the camera sits at the frame centre with zoom 1.
Everything is drawn at `ss`x resolution and box-downsampled in finish() for clean anti-aliasing.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

Color = tuple[int, int, int] | tuple[int, int, int, int]
Vec = tuple[float, float]

FONT_DIRS: tuple[Path, ...] = (
    Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/Library/Fonts"),
)
FONT_FAMILIES: dict[str, tuple[str, ...]] = {
    # first file found wins
    "impact": ("impact.ttf", "Impact.ttf", "DejaVuSans-Bold.ttf"),
    "bold": ("seguibl.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
    "sans": ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"),
    "hand": ("comicbd.ttf", "comic.ttf", "segoepr.ttf", "DejaVuSans-Bold.ttf"),
    "mono": ("consolab.ttf", "consola.ttf", "DejaVuSansMono-Bold.ttf"),
    "serif": ("georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf"),
}


@lru_cache(maxsize=256)
def font(family: str, size_px: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names = FONT_FAMILIES.get(family, (family,))
    for d in FONT_DIRS:
        for n in names:
            p = d / n
            if p.is_file():
                return ImageFont.truetype(str(p), max(1, size_px))
    return ImageFont.load_default(size=max(1, size_px))


def hex_color(c: str | Color, alpha: int | None = None) -> Color:
    """'#rrggbb' / '#rrggbbaa' / tuple -> RGB(A) tuple."""
    if isinstance(c, tuple):
        rgb = c
    else:
        s = c.lstrip("#")
        if len(s) not in (6, 8) or any(ch not in "0123456789abcdefABCDEF" for ch in s):
            raise ValueError(f"bad colour {c!r}; use #rrggbb or #rrggbbaa")
        rgb = tuple(int(s[i:i + 2], 16) for i in range(0, len(s), 2))  # type: ignore[assignment]
    if alpha is not None:
        return (rgb[0], rgb[1], rgb[2], max(0, min(255, alpha)))
    return rgb


def mix(a: Color, b: Color, t: float) -> Color:
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))  # type: ignore[return-value]


@dataclass
class Camera:
    x: float
    y: float
    zoom: float = 1.0
    rot: float = 0.0  # degrees, small dutch tilt / shake


class Canvas:
    def __init__(self, w: int, h: int, ss: int = 2, bg: Color = (255, 255, 255), transparent: bool = False) -> None:
        """transparent=True gives an RGBA canvas whose clear pixels carry bg's RGB at alpha 0, so the
        box-filter downsample fringes toward bg (use the ink colour) instead of toward black."""
        if w <= 0 or h <= 0 or ss < 1:
            raise ValueError(f"bad canvas size {w}x{h} ss={ss}")
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new("RGBA", (w * ss, h * ss), (*bg[:3], 0)) if transparent \
            else Image.new("RGB", (w * ss, h * ss), bg[:3])
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.cam = Camera(w / 2, h / 2)
        self._parallax = 1.0

    # ---- transforms -----------------------------------------------------
    def set_parallax(self, f: float) -> None:
        """1 = world layer, 0 = locked to screen, 0.3 = far background."""
        self._parallax = f

    @property
    def scale(self) -> float:
        return (1 + (self.cam.zoom - 1) * self._parallax) * self.ss

    def px(self, p: Vec, screen: bool = False) -> Vec:
        if screen:
            return (p[0] * self.ss, p[1] * self.ss)
        f = self._parallax
        cx = self.w / 2 + (self.cam.x - self.w / 2) * f
        cy = self.h / 2 + (self.cam.y - self.h / 2) * f
        z = 1 + (self.cam.zoom - 1) * f
        x, y = (p[0] - cx) * z, (p[1] - cy) * z
        if self.cam.rot:
            r = math.radians(self.cam.rot * f)
            x, y = x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)
        return ((x + self.w / 2) * self.ss, (y + self.h / 2) * self.ss)

    def sz(self, v: float, screen: bool = False) -> float:
        return v * (self.ss if screen else self.scale)

    # ---- primitives -----------------------------------------------------
    def line(self, pts: list[Vec], color: Color, width: float, screen: bool = False, cap: bool = True) -> None:
        if len(pts) < 2:
            return
        q = [self.px(p, screen) for p in pts]
        wpx = max(1, int(round(self.sz(width, screen))))
        self.d.line(q, fill=color, width=wpx, joint="curve")
        if cap:
            r = wpx / 2
            for x, y in (q[0], q[-1]):
                self.d.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def circle(self, c: Vec, r: float, fill: Color | None = None, outline: Color | None = None,
               width: float = 0, screen: bool = False) -> None:
        x, y = self.px(c, screen)
        rp = self.sz(r, screen)
        self.d.ellipse((x - rp, y - rp, x + rp, y + rp), fill=fill, outline=outline,
                       width=max(0, int(round(self.sz(width, screen)))) if outline else 0)

    def ellipse(self, c: Vec, rx: float, ry: float, fill: Color | None = None, outline: Color | None = None,
                width: float = 0, screen: bool = False) -> None:
        x, y = self.px(c, screen)
        a, b = self.sz(rx, screen), self.sz(ry, screen)
        self.d.ellipse((x - a, y - b, x + a, y + b), fill=fill, outline=outline,
                       width=max(0, int(round(self.sz(width, screen)))) if outline else 0)

    def poly(self, pts: list[Vec], fill: Color | None = None, outline: Color | None = None,
             width: float = 0, screen: bool = False) -> None:
        q = [self.px(p, screen) for p in pts]
        self.d.polygon(q, fill=fill)
        if outline is not None and width > 0:
            self.line(pts + [pts[0]], outline, width, screen=screen, cap=False)

    def rect(self, x0: float, y0: float, x1: float, y1: float, fill: Color | None = None,
             outline: Color | None = None, width: float = 0, radius: float = 0, screen: bool = False) -> None:
        a = self.px((x0, y0), screen)
        b = self.px((x1, y1), screen)
        box = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        self.d.rounded_rectangle(box, radius=self.sz(radius, screen), fill=fill, outline=outline,
                                 width=max(0, int(round(self.sz(width, screen)))) if outline else 0)

    def arc(self, c: Vec, r: float, a0: float, a1: float, color: Color, width: float, screen: bool = False) -> None:
        """Arc in degrees, 0 = +x, clockwise on screen (Pillow convention)."""
        n = max(6, int(abs(a1 - a0) / 6))
        pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.line(pts, color, width, screen=screen)

    def bezier(self, p0: Vec, p1: Vec, p2: Vec, color: Color, width: float, screen: bool = False, n: int = 16) -> None:
        pts = [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
               for t in (i / n for i in range(n + 1))]
        self.line(pts, color, width, screen=screen)

    def text(self, p: Vec, s: str, size: float, color: Color, family: str = "bold", anchor: str = "mm",
             stroke: float = 0, stroke_color: Color = (0, 0, 0), screen: bool = False) -> None:
        f = font(family, int(round(self.sz(size, screen))))
        self.d.text(self.px(p, screen), s, font=f, fill=color, anchor=anchor,
                    stroke_width=int(round(self.sz(stroke, screen))), stroke_fill=stroke_color)

    def text_width(self, s: str, size: float, family: str = "bold", screen: bool = True) -> float:
        f = font(family, int(round(self.sz(size, screen))))
        x0, _, x1, _ = self.d.textbbox((0, 0), s, font=f)
        return (x1 - x0) / (self.ss if screen else self.scale)

    def paste(self, im: Image.Image, xy: Vec = (0, 0), screen: bool = True) -> None:
        """Paste a full-res (ss-scaled) RGBA/RGB layer at screen position."""
        x, y = self.px(xy, screen)
        if im.mode == "RGBA":
            self.img.paste(im, (int(x), int(y)), im)
        else:
            self.img.paste(im, (int(x), int(y)))

    def finish(self) -> Image.Image:
        return self.img.reduce(self.ss) if self.ss > 1 else self.img.copy()
