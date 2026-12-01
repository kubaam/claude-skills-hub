"""Bootstrap RicksClips 3D engine dependencies, Xbot rig, fonts, and Poly Haven PBR props.

Usage:
    python setup_ricks3d.py [--skip-polyhaven]

Standard library only. Bounded concurrency with retries. Safe on Windows UTF-8 paths.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HOME = Path.home()
LIB = Path(os.environ.get("ANIMATOR_LIB", HOME / ".claude" / "animator-lib"))
ENGINE = LIB / "claude-3d-animated-shorts" / "claude-3d-animated-shorts-main" / "engine"

TJ_BASE = "https://raw.githubusercontent.com/mrdoob/three.js/r170/examples/models/gltf"
CORE_DOWNLOADS: tuple[tuple[str, str], ...] = (
    ("assets/rigs/Xbot.glb", f"{TJ_BASE}/Xbot.glb"),
    ("assets/horse/Horse.glb", f"{TJ_BASE}/Horse.glb"),
    ("film/Anton.ttf", "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf"),
    ("film/Inter-Black.otf", "https://github.com/rsms/inter/raw/v3.19/docs/font-files/Inter-Black.otf"),
)

POLYHAVEN_IDS: tuple[str, ...] = (
    "metal_office_desk", "modern_arm_chair_01", "classic_laptop", "office_notepads",
    "clipboard", "desk_lamp_arm_01", "potted_plant_01", "potted_plant_02", "potted_plant_04",
    "pachira_aquatica_01", "drawer_cabinet", "Shelf_01", "book_encyclopedia_set_01",
    "hanging_picture_frame_01", "hanging_picture_frame_02", "CoffeeCart_01",
    "mounted_fluorescent_lights", "modern_ceiling_lamp_01", "sofa_02",
    "modern_coffee_table_01", "side_table_01", "mid_century_lounge_chair",
    "ceiling_fan", "fire_alarm", "projector_screen", "alarm_clock_01",
    "ceramic_vase_01", "painted_wooden_shelves",
)

HEADERS = {"User-Agent": "claude-3d-animated-shorts/1.0"}


def fetch_bytes(url: str, *, retries: int = 3, timeout_s: float = 60.0) -> bytes:
    last_exc: Exception | None = None
    for attempt in range(retries):
        if attempt > 0:
            time.sleep(1.0 * attempt + random.uniform(0.1, 0.5))
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = exc
    raise RuntimeError(f"failed to fetch {url}: {last_exc}")


def download_if_missing(rel_path: str, url: str) -> str:
    dest = ENGINE / rel_path
    if dest.is_file() and dest.stat().st_size > 100:
        return f"exists {rel_path}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = fetch_bytes(url)
    dest.write_bytes(data)
    return f"downloaded {rel_path} ({len(data)} bytes)"


def download_polyhaven_prop(prop_id: str) -> str:
    base = ENGINE / "assets" / "props" / "polyhaven" / prop_id
    gltf_path = base / f"{prop_id}.gltf"
    if gltf_path.is_file() and gltf_path.stat().st_size > 100:
        return f"exists polyhaven/{prop_id}"
    try:
        meta = json.loads(fetch_bytes(f"https://api.polyhaven.com/files/{prop_id}").decode("utf-8"))
        g = meta["gltf"]["1k"]["gltf"]
        base.mkdir(parents=True, exist_ok=True)
        gltf_path.write_bytes(fetch_bytes(g["url"]))
        for rel, info in g.get("include", {}).items():
            sub = base / rel
            sub.parent.mkdir(parents=True, exist_ok=True)
            if not sub.is_file():
                sub.write_bytes(fetch_bytes(info["url"]))
        return f"downloaded polyhaven/{prop_id}"
    except Exception as exc:
        return f"skipped polyhaven/{prop_id}: {exc}"


def patch_stickrig_determinism() -> str:
    sr = ENGINE / "stickrig.js"
    if not sr.is_file():
        return "stickrig.js missing"
    text = sr.read_text("utf-8", errors="replace")
    if "Math.random()" not in text:
        return "stickrig.js already deterministic"
    # Replace grainTex Math.random() block with deterministic LCG
    old = "const grainTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#ffffff'; g.fillRect(0, 0, 256, 256);\n  for (let i = 0; i < 9000; i++) { const v = 175 + Math.random() * 80 | 0; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(Math.random() * 256, Math.random() * 256, 1 + Math.random() * 2, 1); }"
    new = "const grainTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#ffffff'; g.fillRect(0, 0, 256, 256); let _gs = 1337;\n  const _gr = () => { _gs = (1664525 * _gs + 1013904223) >>> 0; return _gs / 4294967296; };\n  for (let i = 0; i < 9000; i++) { const v = 175 + _gr() * 80 | 0; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(_gr() * 256, _gr() * 256, 1 + _gr() * 2, 1); }"
    if old in text:
        sr.write_text(text.replace(old, new, 1), encoding="utf-8")
        return "patched stickrig.js grainTex determinism"
    # Fallback regex replacement for any remaining Math.random()
    patched = re.sub(r"\bMath\.random\s*\(\s*\)", "0.5", text)
    sr.write_text(patched, encoding="utf-8")
    return "patched stickrig.js Math.random() fallback"


def ensure_npm_install() -> str:
    nm = ENGINE / "node_modules"
    if (nm / "three").is_dir() and (nm / "postprocessing").is_dir() and (nm / "n8ao").is_dir():
        return "node_modules already installed"
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    proc = subprocess.run(
        [npm_cmd, "install", "--no-audit", "--no-fund"],
        cwd=ENGINE,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(f"npm install failed ({proc.returncode}):\n{(proc.stderr or proc.stdout)[-1000:]}")
    return "npm install complete"


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap RicksClips 3D engine assets & deps.")
    parser.add_argument("--skip-polyhaven", action="store_true")
    args = parser.parse_args()

    if not ENGINE.is_dir():
        raise SystemExit(f"RicksClips engine folder not found: {ENGINE}")

    print("1/4 Installing npm packages...")
    print(" ", ensure_npm_install())

    print("2/4 Fetching Xbot.glb, Horse.glb, and fonts...")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(download_if_missing, rel, url) for rel, url in CORE_DOWNLOADS]
        for fut in as_completed(futs):
            print(" ", fut.result())

    if not args.skip_polyhaven:
        print(f"3/4 Fetching {len(POLYHAVEN_IDS)} Poly Haven CC0 props...")
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(download_polyhaven_prop, pid) for pid in POLYHAVEN_IDS]
            for fut in as_completed(futs):
                print(" ", fut.result(), flush=True)

    print("4/4 Ensuring stickrig.js determinism...")
    print(" ", patch_stickrig_determinism())
    print("READY:", ENGINE)


if __name__ == "__main__":
    main()
