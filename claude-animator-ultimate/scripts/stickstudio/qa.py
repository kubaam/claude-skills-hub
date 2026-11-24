"""Video QA gates for a rendered MP4 (ffprobe/ffmpeg filters + scripts/qa/flicker.py).

Gates follow references/look-research.md: 1080x1920 @ 30 fps, -14 LUFS +-1, true peak <= -1 dBTP,
no black frames, no frozen span >= 0.4 s, no one-frame flicker stride.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

TIMEOUT_S = 600
FLICKER_SCRIPT = Path(__file__).resolve().parents[1] / "qa" / "flicker.py"
FLICKER_STRIDE_EXIT = 3

# YouTube Shorts UI covers the top bar, the right action column and the bottom title block (fractions of the frame).
SAFE_LEFT, SAFE_RIGHT, SAFE_TOP, SAFE_BOTTOM = 0.06, 0.13, 0.08, 0.20



@dataclass(frozen=True)
class Expect:
    """Gate targets; run_gates() builds one from its `expect` dict (unknown keys are rejected)."""
    width: int = 1080
    height: int = 1920
    fps: float = 30.0
    duration: float | None = None
    duration_tol: float = 0.5
    lufs: float = -14.0
    lufs_tol: float = 1.0
    true_peak_max: float = -1.0
    black_max_s: float = 0.1
    allow_black: tuple[tuple[float, float], ...] = ()  # intentional black ranges (start, end) in seconds
    freeze_min_s: float = 0.4
    flicker: bool = True


class QAError(RuntimeError):
    """ffmpeg/ffprobe failed or returned output we could not parse."""


@dataclass(frozen=True)
class ProbeInfo:
    width: int
    height: int
    fps: float
    duration: float
    vcodec: str
    acodec: str | None

    @property
    def has_audio(self) -> bool:
        return self.acodec is not None


@dataclass(frozen=True)
class Span:
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class Loudness:
    integrated_lufs: float
    true_peak_dbtp: float


@dataclass(frozen=True)
class FlickerResult:
    stride: bool
    output: str


@dataclass(frozen=True)
class Gate:
    name: str
    passed: bool
    detail: str


@dataclass
class QAReport:
    path: str
    gates: list[Gate] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(g.passed for g in self.gates)

    def gate(self, name: str) -> Gate:
        for g in self.gates:
            if g.name == name:
                return g
        raise KeyError(f"no gate {name!r} in report for {self.path}")

    def format(self) -> str:
        lines = [f"QA {self.path}"]
        lines += [f"  {'PASS' if g.passed else 'FAIL'} {g.name}: {g.detail}" for g in self.gates]
        lines.append(f"  => {'PASS' if self.passed else 'FAIL'}")
        return "\n".join(lines)


def _video(path: str | Path) -> Path:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"video not found: {p}")
    return p


def _run(cmd: list[str], what: str, ok_codes: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess[bytes]:
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=TIMEOUT_S, check=False)
    except subprocess.TimeoutExpired as e:
        raise QAError(f"{what}: timed out after {TIMEOUT_S} s") from e
    except FileNotFoundError as e:
        raise QAError(f"{what}: {cmd[0]!r} not found on PATH") from e
    if r.returncode not in ok_codes:
        tail = r.stderr.decode("utf-8", errors="replace").strip()[-400:]
        raise QAError(f"{what}: exit {r.returncode}: {tail}")
    return r


def _filter_log(path: Path, vf: str | None, af: str | None, what: str) -> str:
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path)]
    cmd += ["-vf", vf] if vf else ["-vn"]
    cmd += ["-af", af] if af else ["-an"]
    cmd += ["-f", "null", "-"]
    return _run(cmd, f"{what} {path}").stderr.decode("utf-8", errors="replace")


def probe(path: str | Path) -> ProbeInfo:
    p = _video(path)
    r = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)], f"ffprobe {p}")
    try:
        data = json.loads(r.stdout.decode("utf-8"))
        streams = data["streams"]
        v = next(s for s in streams if s.get("codec_type") == "video")
        a = next((s for s in streams if s.get("codec_type") == "audio"), None)
        rate = v.get("avg_frame_rate", "0/0")
        if rate in ("0/0", "0/1"):
            rate = v["r_frame_rate"]
        return ProbeInfo(int(v["width"]), int(v["height"]), float(Fraction(rate)), float(data["format"]["duration"]),
                         str(v["codec_name"]), str(a["codec_name"]) if a else None)
    except (json.JSONDecodeError, KeyError, StopIteration, ValueError, ZeroDivisionError) as e:
        raise QAError(f"ffprobe {p}: unexpected output ({type(e).__name__}: {e})") from e


def black_frames(path: str | Path, pix_th: float = 0.10) -> list[Span]:
    p = _video(path)
    log = _filter_log(p, f"blackdetect=d=0.03:pix_th={pix_th}", None, "blackdetect")
    return [Span(float(a), float(b)) for a, b in re.findall(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", log)]


def frozen_spans(path: str | Path, min_s: float = 0.4) -> list[Span]:
    p = _video(path)
    log = _filter_log(p, f"freezedetect=n=0.003:d={min_s}", None, "freezedetect")
    spans: list[Span] = []
    start: float | None = None
    for key, val in re.findall(r"lavfi\.freezedetect\.freeze_(start|end):\s*([\d.]+)", log):
        if key == "start":
            start = float(val)
        elif start is not None:
            spans.append(Span(start, float(val)))
            start = None
    if start is not None:  # freeze runs to the last frame, so ffmpeg never logs its end
        spans.append(Span(start, probe(p).duration))
    return spans


def _db(text: str) -> float:
    return -math.inf if text.lstrip("-") == "inf" else float(text)


def loudness(path: str | Path) -> Loudness:
    p = _video(path)
    log = _filter_log(p, None, "ebur128=peak=true:framelog=quiet", "ebur128")
    summary = log.rsplit("Summary:", 1)[-1]
    i = re.search(r"I:\s*(-?[\d.]+|-?inf)\s*LUFS", summary)
    tp = re.search(r"True peak:\s*Peak:\s*(-?[\d.]+|-?inf)\s*dBFS", summary)
    if not (i and tp) or "Summary:" not in log:
        raise QAError(f"ebur128 {p}: no loudness summary (does the file have audio?)")
    return Loudness(_db(i.group(1)), _db(tp.group(1)))


def flicker(path: str | Path) -> FlickerResult:
    p = _video(path)
    r = _run([sys.executable, "-X", "utf8", str(FLICKER_SCRIPT), str(p)], f"flicker {p}", (0, FLICKER_STRIDE_EXIT))
    return FlickerResult(r.returncode == FLICKER_STRIDE_EXIT, r.stdout.decode("utf-8", errors="replace").strip())


def safe_zone(frame_png: str | Path, caption_box: tuple[int, int, int, int]) -> list[str]:
    """Problems with a caption box (x0, y0, x1, y1 in frame pixels) against the Shorts UI safe area; [] = fine."""
    x0, y0, x1, y1 = caption_box
    if x1 <= x0 or y1 <= y0:
        raise ValueError(f"caption_box {caption_box} must have x1 > x0 and y1 > y0")
    with Image.open(frame_png) as im:
        w, h = im.size
    left, right, top, bottom = round(w * SAFE_LEFT), round(w * (1 - SAFE_RIGHT)), round(h * SAFE_TOP), round(
        h * (1 - SAFE_BOTTOM))
    problems = []
    if x0 < 0 or y0 < 0 or x1 > w or y1 > h:
        problems.append(f"box {caption_box} leaves the {w}x{h} frame")
    if x0 < left:
        problems.append(f"left edge {x0} < safe {left}")
    if x1 > right:
        problems.append(f"right edge {x1} > safe {right} (action buttons)")
    if y0 < top:
        problems.append(f"top edge {y0} < safe {top}")
    if y1 > bottom:
        problems.append(f"bottom edge {y1} > safe {bottom} (title block)")
    return problems


def _grab(path: Path, t: float, args: list[str]) -> bytes:
    r = _run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", str(path), "-frames:v", "1", *args, "-"],
             f"grab frame at {t:.3f} s from {path}")
    if not r.stdout:
        raise QAError(f"grab frame at {t:.3f} s from {path}: no frame decoded")
    return r.stdout


def frame_hash(path: str | Path, t: float) -> str:
    """SHA-256 of the decoded RGB frame at time t (determinism check between two renders)."""
    p = _video(path)
    return hashlib.sha256(_grab(p, t, ["-f", "rawvideo", "-pix_fmt", "rgb24"])).hexdigest()


def contact_sheet(path: str | Path, out_png: str | Path, n: int = 12, cols: int = 4, thumb_w: int = 270) -> Path:
    if n < 1 or cols < 1:
        raise ValueError(f"n and cols must be >= 1, got n={n}, cols={cols}")
    p = _video(path)
    info = probe(p)
    thumb_h = max(2, round(thumb_w * info.height / info.width / 2) * 2)
    rows = math.ceil(n / cols)
    sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (16, 16, 16))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=max(12, thumb_w // 12))
    for i in range(n):
        t = (i + 0.5) * info.duration / n
        png = _grab(p, t, ["-vf", f"scale={thumb_w}:{thumb_h}", "-f", "image2pipe", "-vcodec", "png"])
        with Image.open(io.BytesIO(png)) as thumb:
            x, y = (i % cols) * thumb_w, (i // cols) * thumb_h
            sheet.paste(thumb.convert("RGB"), (x, y))
        label = f"{t:.2f}s"
        box = draw.textbbox((x + 6, y + 6), label, font=font)
        draw.rectangle((box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3), fill=(0, 0, 0))
        draw.text((x + 6, y + 6), label, fill=(255, 255, 255), font=font)
    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def _inside(span: Span, allowed: list[Span], slack: float = 0.05) -> bool:
    return any(a.start - slack <= span.start and span.end <= a.end + slack for a in allowed)


def run_gates(path: str | Path, expect: dict[str, object] | Expect | None = None) -> QAReport:
    """Run every gate; `expect` overrides Expect defaults, e.g. {"duration": 30, "allow_black": [(0, 0.2)]}."""
    if isinstance(expect, Expect):
        e = expect
    else:
        try:
            e = Expect(**(expect or {}))  # type: ignore[arg-type]
        except TypeError as err:
            raise ValueError(f"bad expect {expect!r}: {err}") from err
    p = _video(path)
    rep = QAReport(str(p))
    info = probe(p)
    rep.gates.append(Gate("resolution", (info.width, info.height) == (e.width, e.height),
                          f"{info.width}x{info.height}, want {e.width}x{e.height}"))
    rep.gates.append(Gate("fps", abs(info.fps - e.fps) < 0.01, f"{info.fps:.3f}, want {e.fps:g}"))
    if e.duration is not None:
        rep.gates.append(Gate("duration", abs(info.duration - e.duration) <= e.duration_tol,
                              f"{info.duration:.3f} s, want {e.duration:g} +-{e.duration_tol:g}"))
    rep.gates.append(Gate("audio", info.has_audio, f"audio codec {info.acodec}"))
    if info.has_audio:
        ld = loudness(p)
        rep.gates.append(Gate("loudness", abs(ld.integrated_lufs - e.lufs) <= e.lufs_tol,
                              f"{ld.integrated_lufs:.1f} LUFS, want {e.lufs:g} +-{e.lufs_tol:g}"))
        rep.gates.append(Gate("true_peak", ld.true_peak_dbtp <= e.true_peak_max,
                              f"{ld.true_peak_dbtp:.1f} dBTP, max {e.true_peak_max:g}"))
    else:
        rep.gates.append(Gate("loudness", False, "no audio stream"))
        rep.gates.append(Gate("true_peak", False, "no audio stream"))
    allowed = [Span(float(a), float(b)) for a, b in e.allow_black]
    bad_black = [s for s in black_frames(p) if s.duration > e.black_max_s and not _inside(s, allowed)]
    rep.gates.append(Gate("black_frames", not bad_black,
                          "none" if not bad_black else ", ".join(f"{s.start:.2f}-{s.end:.2f} s" for s in bad_black)))
    frozen = frozen_spans(p, e.freeze_min_s)
    rep.gates.append(Gate("frozen", not frozen,
                          "none" if not frozen else ", ".join(f"{s.start:.2f}-{s.end:.2f} s" for s in frozen)))
    if e.flicker:
        fl = flicker(p)
        rep.gates.append(Gate("flicker", not fl.stride, fl.output.splitlines()[0] if fl.output else "no output"))
    return rep
