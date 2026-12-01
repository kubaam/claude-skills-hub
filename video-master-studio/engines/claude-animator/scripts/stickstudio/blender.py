"""Host side of the Blender renderer: character card sequences, plan JSON, and the Blender subprocess.

The plan format is consumed by scripts/blender/build.py (runs inside Blender). Coordinates: Blender world metres,
Z up. Camera frames: [x, y, z, tx, ty, tz, lens_mm, roll_deg, fstop (0 = no DOF), focus_m (0 = target distance)].
Character track rows: [x, y, z, visible].
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from functools import lru_cache
import glob
import json
import math
import os
import re
from pathlib import Path
import shutil
import subprocess

from .draw import Canvas
from .figure import FaceState, FigureState, Look, draw_figure
from .rig import Pose, Vec

BUILD_SCRIPT = Path(__file__).resolve().parent.parent / "blender" / "build.py"
CARD_BOX = (-0.75, 0.75, -0.05, 1.25)  # must match build.py: x0, x1, z0, z1 in character heights


class BlenderError(RuntimeError):
    pass


def find_blender() -> Path:
    """BLENDER env var, then PATH, then the newest Program Files install."""
    env = os.environ.get("BLENDER")
    if env and Path(env).is_file():
        return Path(env)
    on_path = shutil.which("blender")
    if on_path:
        return Path(on_path)
    roots = [os.environ.get("ProgramFiles", "C:/Program Files"), os.environ.get("ProgramFiles(x86)", "")]
    found: list[Path] = []
    for r in roots:
        if r:
            found += [Path(p) for p in glob.glob(str(Path(r) / "Blender Foundation" / "Blender*" / "blender.exe"))]
    if not found:
        raise BlenderError("Blender not found: set BLENDER=<path to blender.exe> or install it "
                           "(winget install BlenderFoundation.Blender)")

    def version_key(p: Path) -> tuple[int, ...]:
        digits = p.parent.name.replace("Blender", "").strip()
        return tuple(int(x) for x in digits.split(".") if x.isdigit())

    return max(found, key=version_key)


@dataclass(frozen=True)
class CardFrame:
    """Everything needed to draw one character card for one frame."""

    pose: Pose
    facing: int = 1
    face: FaceState = field(default_factory=FaceState)
    ik: dict[str, Vec] | None = None
    light: Vec | None = (-0.55, -0.83)  # screen-space direction toward the key light
    shade: float = 0.45
    sway: float = 0.0  # secondary motion -1..1 (hair, tie, hat, flag follow-through)
    smear_from: Pose | None = None  # previous frame's pose when this frame smears
    smear: float = 0.0
    t: float = 0.0  # film seconds (prop cycles: flame flicker, flag wave)
    prop: str | None = None  # per-shot held prop ("none" = empty hands); None = the look's prop
    prop_text: str | None = None


def card_size(card_px: int) -> tuple[int, int]:
    """Card image size for a character drawn `card_px` pixels tall."""
    x0, x1, z0, z1 = CARD_BOX
    return int(round(card_px * (x1 - x0))), int(round(card_px * (z1 - z0)))


def render_card(look: Look, fr: CardFrame, card_px: int, ss: int = 2) -> "Canvas":
    w, h = card_size(card_px)
    cv = Canvas(w, h, ss=ss, bg=look.color, transparent=True)
    x0, _, z0, _ = CARD_BOX
    ground_y = h + z0 * card_px  # z0 < 0: ground sits a little above the bottom edge
    draw_figure(cv, look, FigureState(-x0 * card_px, ground_y, card_px, fr.pose, facing=fr.facing, face=fr.face,
                                      ik=fr.ik, light=fr.light, shade=fr.shade, sway=fr.sway,
                                      smear_from=fr.smear_from, smear=fr.smear, t=fr.t, prop=fr.prop,
                                      prop_text=fr.prop_text))
    return cv


def write_card_sequence(out_dir: Path, look: Look, frames: Sequence[CardFrame], card_px: int = 640,
                        progress: Callable[[int], None] | None = None) -> Path:
    """Write card_0001.png ... (RGBA). Identical consecutive frames are copied, not redrawn."""
    out_dir.mkdir(parents=True, exist_ok=True)
    last_key: str | None = None
    last_path: Path | None = None
    for i, fr in enumerate(frames, start=1):
        path = out_dir / f"card_{i:04d}.png"
        key = repr((fr, card_px))
        if key == last_key and last_path is not None:
            shutil.copyfile(last_path, path)
        else:
            render_card(look, fr, card_px).finish().save(path, optimize=False, compress_level=3)
        last_key, last_path = key, path
        if progress:
            progress(i)
    return out_dir


def camera_row(pos: Sequence[float], target: Sequence[float], lens: float = 35.0, roll: float = 0.0,
               fstop: float = 0.0, focus: float = 0.0) -> list[float]:
    return [float(pos[0]), float(pos[1]), float(pos[2]), float(target[0]), float(target[1]), float(target[2]),
            float(lens), float(roll), float(fstop), float(focus)]


def screen_light(sun_az_deg: float, sun_el_deg: float, cam_pos: Sequence[float], cam_target: Sequence[float]) -> Vec:
    """Project the sun direction into the camera's screen plane (x right, y down) for card shading."""
    az, el = math.radians(sun_az_deg), math.radians(sun_el_deg)
    sun = (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
    fx, fy = cam_target[0] - cam_pos[0], cam_target[1] - cam_pos[1]
    n = math.hypot(fx, fy) or 1.0
    right = (fy / n, -fx / n)  # camera right in the ground plane
    sx = sun[0] * right[0] + sun[1] * right[1]
    sy = -sun[2]
    m = math.hypot(sx, sy) or 1.0
    return (sx / m, sy / m)


def facing_on_screen(move_dir: Sequence[float], cam_pos: Sequence[float], cam_target: Sequence[float]) -> int:
    """+1 if a world-space direction points to screen right, else -1 (characters face their movement)."""
    fx, fy = cam_target[0] - cam_pos[0], cam_target[1] - cam_pos[1]
    n = math.hypot(fx, fy) or 1.0
    right = (fy / n, -fx / n)
    return 1 if move_dir[0] * right[0] + move_dir[1] * right[1] >= 0 else -1


def write_plan(plan: dict[str, object], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, separators=(",", ":")), "utf-8")
    return path


GPU_PREFER = (re.compile(r"nvidia|geforce|rtx|quadro", re.IGNORECASE),  # best first
              re.compile(r"radeon rx|radeon pro|\barc\b", re.IGNORECASE))
_GPU_ROW = re.compile(r"^\s*(\d+)\s+([0-9a-f]+/[0-9a-f]+/[0-9a-f]+)\s+(.+?)\s*$", re.IGNORECASE)


@lru_cache(maxsize=1)
def gpu_device() -> tuple[str | None, str] | None:
    """(--gpu-device value or None, device name) for Blender renders; None when nothing could be listed.

    $BLENDER_GPU_DEVICE (an index or vendor/device/index id) wins; else, with several Vulkan devices, the first
    discrete-looking one, NVIDIA first (--factory-startup ignores the saved GPU preference). With a single device
    no flag is passed: forcing Vulkan on a weak card (RX 560) measured 1.7x slower than Blender's default and crashed
    in eevee::Instance::render_read_result; the RTX 3080 Ti renders at the default's speed (CPU-bound per frame)."""
    want = os.environ.get("BLENDER_GPU_DEVICE")
    try:
        out = subprocess.run([str(find_blender()), "-b", "--factory-startup", "--gpu-device", "help"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
    except (subprocess.TimeoutExpired, OSError):
        return (want, want) if want else None
    rows = [(m.group(1), m.group(2), m.group(3)) for m in map(_GPU_ROW.match, out.splitlines()) if m]
    if want:
        hit = next((r for r in rows if want in (r[0], r[1])), None)
        return (want, hit[2] if hit else want)
    if not rows:
        return None
    if len(rows) == 1:
        return None, rows[0][2]
    best = next((r for pat in GPU_PREFER for r in rows if pat.search(r[2])), rows[0])
    return best[0], best[2]


def run_blender(plan_path: Path, out_dir: Path, stills: Sequence[int] | None = None, blend: Path | None = None,
                timeout: float = 3600.0, log: Path | None = None, check_only: bool = False) -> list[Path]:
    """Render stills (1-based frame numbers) or the full animation. Returns the written PNG paths.

    check_only: no rendering, only build.py's closed-world ray check of `stills` (-> OUT_DIR/world_check.json)."""
    exe = find_blender()
    out_dir = Path(out_dir).resolve()  # Blender resolves relative paths against its own cwd
    plan_path = Path(plan_path).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    dev = gpu_device()
    gpu_args = ["--gpu-device", dev[0], "--gpu-device-no-fallback"] if dev and dev[0] else []
    cmd = [str(exe), "-b", "--factory-startup", *gpu_args, "-noaudio", "-P", str(BUILD_SCRIPT), "--", str(plan_path),
           str(out_dir)]
    if stills:
        cmd += ["--stills", ",".join(str(int(s)) for s in stills)]
    if blend:
        cmd += ["--blend", str(blend)]
    if check_only:
        cmd += ["--check"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise BlenderError(f"Blender timed out after {timeout:.0f}s rendering {plan_path}") from exc
    out = f"[gpu] {dev[1] if dev else 'Blender default'}\n" + proc.stdout + "\n" + proc.stderr
    if log:
        log.write_text(out, "utf-8")
    if proc.returncode != 0 or "[build] done" not in proc.stdout:
        tail = "\n".join(line for line in out.splitlines() if line.strip())[-2500:]
        raise BlenderError(f"Blender failed (exit {proc.returncode}) for {plan_path}:\n{tail}")
    if check_only:
        return []
    if stills:
        files = [out_dir / f"still_{int(s):04d}.png" for s in stills]
    else:
        files = sorted(out_dir.glob("frame_*.png"))
    missing = [str(f) for f in files if not f.is_file()]
    if missing or not files:
        raise BlenderError(f"Blender reported success but frames are missing: {missing[:5]}")
    return files
