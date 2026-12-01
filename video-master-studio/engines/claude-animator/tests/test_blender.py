"""B3: Blender builder renders a toon world with a walking character card. Run: python -X utf8 tests/test_blender.py

Needs Blender (auto-detected, or BLENDER=<exe>). Renders 3 preview stills (540x960) to tests/_out/blender/.
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PIL import Image, ImageStat  # noqa: E402

from stickstudio.actions import apply_layers, blink_at, breathe, gait  # noqa: E402
from stickstudio.blender import (CardFrame, camera_row, card_size, facing_on_screen, render_card,  # noqa: E402
                                 run_blender, screen_light, write_card_sequence, write_plan)
from stickstudio.figure import FaceState, Look  # noqa: E402
from stickstudio.rig import Proportions  # noqa: E402

OUT = Path(__file__).resolve().parent / "_out" / "blender"
FPS = 30
FRAMES = 45
H = 1.8  # character height, metres


def test_card_is_rgba_and_grounded() -> None:
    look = Look.from_spec({"style": "cartoon", "shirt": "#d9482f", "accessories": ["cap"], "accent": "#2d6cdf"})
    m = gait(0.3, 1.2, "walk", Proportions.preset("cartoon"))
    cv = render_card(look, CardFrame(pose=m.pose, ik=m.ik), 200)
    img = cv.finish()
    assert img.mode == "RGBA" and img.size == card_size(200)
    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    assert bbox is not None
    ground_px = img.height + (-0.05) * 200
    assert abs(bbox[3] - ground_px) < 6, (bbox, ground_px)  # feet touch the ground line
    assert alpha.getpixel((0, 0)) == 0


def test_screen_helpers() -> None:
    assert facing_on_screen((1, 0), (0, -10, 1), (0, 0, 1)) == 1
    assert facing_on_screen((-1, 0), (0, -10, 1), (0, 0, 1)) == -1
    lx, ly = screen_light(90, 45, (0, -10, 1), (0, 0, 1))  # sun to the +X side, camera looks +Y
    assert lx > 0.5 and ly < 0


def _plan() -> dict[str, object]:
    pr = Proportions.preset("cartoon")
    look = Look.from_spec({"style": "cartoon", "shirt": "#d9482f", "accessories": ["cap"], "accent": "#2d6cdf",
                           "seed": 3})
    speed = 0.9  # character heights per second
    cards: list[CardFrame] = []
    track: list[list[float]] = []
    cams: list[list[float]] = []
    for i in range(FRAMES):
        t = i / FPS
        m = gait(t, speed, "walk", pr)
        x = -2.0 + m.dx * H
        target = (x + 0.4, 0.0, 1.1)
        cam = (x - 1.2 + 0.6 * t, -6.5 + 0.4 * t, 1.5)  # glide + slow push-in
        cams.append(camera_row(cam, target, lens=32, roll=0.0, fstop=2.8))
        track.append([x, 0.0, 0.0, 1.0])
        pose = apply_layers(m.pose, breathe(t, 3))
        cards.append(CardFrame(pose=pose, ik=m.ik, facing=facing_on_screen((1, 0), cam, target),
                               face=FaceState("happy", blink=blink_at(t, "hero", 1.4, 4 / FPS)),
                               light=screen_light(75, 48, cam, target), shade=0.45))
    card_dir = write_card_sequence(OUT / "cards" / "hero", look, cards, card_px=520)
    return {
        "fps": FPS, "frame_count": FRAMES, "width": 540, "height": 960, "quality": "preview",
        "world": {"preset": "day"},
        "set": [
            {"type": "ground", "kind": "grass", "blade_area": [-8, -4, 8, 6], "density": 40},
            {"type": "road", "start": [-60, 3.2], "end": [60, 3.2], "width": 6.5},
            {"type": "fence", "start": [-12, -1.4], "end": [12, -1.4]},
            {"type": "tree", "at": [3.5, 7.5], "height": 6.5, "seed": 4},
            {"type": "tree", "at": [-6, 9], "height": 5.5, "seed": 9},
            {"type": "sign", "at": [1.5, 1.2], "text": "EVERY\n39 FT", "size": [1.8, 1.0], "yaw": 0},
            {"type": "building", "at": [-14, 22], "size": [9, 8, 7]},
            {"type": "building", "at": [12, 26], "size": [8, 8, 9]},
            {"type": "hills", "distance": 150},
            {"type": "mountains", "distance": 380, "arc_from": -50, "arc_span": 100},
            {"type": "clouds", "count": 6},
            {"type": "car", "id": "car1", "at": [-30, 4.4], "yaw": 0, "color": "#2d6cdf"},
        ],
        "movers": [{"id": "car1", "frames": [[-30 + 12 * i / FPS, 4.4, 0.0, 0.0] for i in range(FRAMES)]}],
        "characters": [{"id": "hero", "card_dir": str(card_dir), "frames": FRAMES, "height": H, "track": track}],
        "camera": {"frames": cams, "motion_blur": 0.35},
    }


def test_blender_render_stills() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    plan_path = write_plan(_plan(), OUT / "plan.json")
    t0 = time.monotonic()
    files = run_blender(plan_path, OUT, stills=[1, 23, 45], timeout=900, log=OUT / "blender.log")
    print(f"   rendered {len(files)} stills in {time.monotonic() - t0:.1f}s")
    for f in files:
        img = Image.open(f).convert("RGB")
        assert img.size == (540, 960), img.size
        stat = ImageStat.Stat(img)
        assert max(stat.stddev) > 20, f"{f.name} looks flat: {stat.stddev}"
        patches = [img.crop((x, 0, x + 60, 60)).resize((1, 1)).getpixel((0, 0)) for x in range(0, 480, 60)]
        assert any(c[2] >= c[0] + 25 for c in patches), f"{f.name}: no blue sky patch {patches}"  # clouds/trees may cover some
        # the white head card should be in the middle third
        mid = img.crop((90, 200, 450, 760))
        whites = sum(1 for px in mid.getdata() if min(px) > 225)
        assert whites > 150, f"{f.name}: no character head found ({whites} white px)"
    a, b = Image.open(files[0]), Image.open(files[-1])
    diff = sum(abs(x - y) for x, y in zip(a.resize((54, 96)).convert("L").getdata(),
                                          b.resize((54, 96)).convert("L").getdata()))
    assert diff > 54 * 96 * 2, "camera/character did not move between first and last frame"
    sheet = Image.new("RGB", (540 * len(files), 960))
    for i, f in enumerate(files):
        sheet.paste(Image.open(f).convert("RGB"), (540 * i, 0))
    sheet.save(OUT / "stills_sheet.png")
    _ = math


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", k)
    print(f"{n} tests passed")
