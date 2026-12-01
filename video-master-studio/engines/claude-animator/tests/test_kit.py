"""Kit props: every procedural set-dressing builder builds and renders. Run: python -X utf8 tests/test_kit.py

Needs Blender (auto-detected, or BLENDER=<exe>). Builds every kit_props builder on a grid in a day world and renders
3 overviews + 6 hero close-ups (960x540) plus a labelled contact sheet of every prop to tests/_out/kit/.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from PIL import Image, ImageDraw, ImageStat
from stickstudio.blender import find_blender

OUT = ROOT / "tests" / "_out" / "kit"
HEROES = ("sofa", "signpost", "truck", "castle_wall", "campfire", "sailboat")
_REPORT: dict[str, object] = {}

# Runs inside Blender: argv after "--" = scripts/blender dir, out dir.
SCENE = r'''
import json, math, sys, time, traceback
from pathlib import Path
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, argv[0])
OUT = Path(argv[1])
HEROES = argv[2].split(",")
import build as api
import kit_props

builders = {}
kit_props.register(builders, api)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
api.setup_world({"preset": "day"})
for n in ("set", "noink", "cards"):
    api.coll(n)
api.ground({"kind": "grass", "size": 500, "blades": False, "flat_radius": 200}, 0.4)

EXTRA = {
    "door": {"open": 0.35}, "window": {"shutters": True}, "crate": {"text": "FRAGILE"},
    "billboard": {"text": "BIG SALE"}, "boat": {"z": 0.15}, "sailboat": {"z": 0.35}, "rocket": {"flame": False},
    "bush": {"berries": "#d9534a"}, "pine_tree": {"snow": False}, "trophy": {"text": "No 1"},
    "bank_vault": {"open": 0.3}, "tower_crane": {"slew": -20}, "wind_turbine": {"spin": 20},
    "bus_stop": {}, "signpost": {}, "tv": {"stand_height": 0.0},
}
GROUPS = [
    ["table", "chair", "sofa", "bed", "desk_lamp", "shelf", "cabinet", "door", "window", "rug", "tv", "laptop",
     "phone_prop", "mug", "bucket", "crate", "barrel", "ladder", "toolbox"],
    ["street_lamp", "traffic_light", "bench", "mailbox", "fire_hydrant", "trash_bin", "crosswalk", "bus_stop",
     "signpost", "billboard", "bush", "flowers", "rock_big", "pond", "palm_tree", "pine_tree", "snowman"],
    ["truck", "bus", "train_car", "locomotive", "boat", "sailboat", "bicycle", "rocket", "river", "bridge",
     "podium", "trophy", "bank_vault", "cannon", "castle_wall", "tent", "campfire", "tower_crane", "wind_turbine"],
]
missing = sorted(set(builders) - {n for g in GROUPS for n in g})
GROUPS[-1] += missing

def descendants(ob):
    out = []
    for c in ob.children:
        out.append(c)
        out += descendants(c)
    return out

def bbox(root):
    bpy.context.view_layer.update()
    pts = []
    for ob in descendants(root):
        if ob.type == "MESH" and ob.data is not None:
            mw = ob.matrix_world
            pts += [mw @ v.co for v in ob.data.vertices]
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

report = {"builders": sorted(builders), "props": {}, "stills": [], "thumbs": []}
roots = {}
origin_y = 0.0
group_boxes = []
for g, names in enumerate(GROUPS):
    x_cursor, row_y, row_depth, row_w = 0.0, origin_y, 0.0, 0.0
    max_row = 30.0 if g < 2 else 70.0
    glo, ghi = None, None
    for i, name in enumerate(names):
        info = {"error": None}
        report["props"][name] = info
        item = {"type": name, "at": [0.0, 0.0], "id": f"kit_{name}"}
        item.update(EXTRA.get(name, {}))
        try:
            root = builders[name](item, 100 + i + 40 * g)
        except Exception:  # record every failing builder, not just the first
            info["error"] = traceback.format_exc()
            continue
        meshes = [o for o in descendants(root) if o.type == "MESH"]
        info["meshes"] = len(meshes)
        bb = bbox(root)
        if bb is None:
            info["error"] = "no mesh vertices"
            continue
        lo, hi = bb
        dims = hi - lo
        info["dims"] = [round(v, 3) for v in dims]
        info["size"] = round(max(dims), 3)
        gap = max(0.8, 0.35 * max(dims.x, dims.y))
        if x_cursor > 0 and x_cursor + dims.x > max_row:
            row_y += row_depth + gap
            x_cursor, row_depth = 0.0, 0.0
        root.location.x += x_cursor - lo.x
        root.location.y += row_y - lo.y
        x_cursor += dims.x + gap
        row_depth = max(row_depth, dims.y)
        roots[name] = root
        bpy.context.view_layer.update()
        lo2, hi2 = bbox(root)
        info["box"] = [list(lo2), list(hi2)]
        glo = lo2.copy() if glo is None else Vector(map(min, glo, lo2))
        ghi = hi2.copy() if ghi is None else Vector(map(max, ghi, hi2))
    group_boxes.append((glo, ghi))
    origin_y = row_y + row_depth + 25.0

W, H = 960, 540
plan = {"width": W, "height": H, "fps": 30, "frame_count": 1, "quality": "preview", "camera": {"motion_blur": 0},
        "world": {}, "ink": False}
api.setup_render(plan, OUT)
cam = api.setup_camera(plan)
sc = bpy.context.scene

def view(lo, hi, az=-28.0, el=22.0, lens=35.0, fill=1.0):
    c = (lo + hi) / 2
    d = hi - lo
    az_r, el_r = math.radians(az), math.radians(el)
    fwd = Vector((math.sin(az_r) * math.cos(el_r), math.cos(az_r) * math.cos(el_r), -math.sin(el_r)))
    hf = math.atan(18.0 / lens)
    vf = math.atan(18.0 * H / W / lens)
    right = Vector((math.cos(az_r), -math.sin(az_r), 0))
    up = right.cross(fwd).normalized()
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    dist = 0.0
    for p in corners:
        q = p - c
        depth_off = q.dot(fwd)
        dist = max(dist, abs(q.dot(right)) / math.tan(hf) - depth_off, abs(q.dot(up)) / math.tan(vf) - depth_off)
    dist = dist * fill + 0.3
    pos = c - fwd * dist
    return pos, c, lens

ink_mat = None
def ink_for(pos, lens):
    global ink_mat
    if ink_mat is None:
        cam_plan = dict(plan, camera={"frames": [[pos.x, pos.y, pos.z, 0, 0, 0, lens]]})
        api.hull_ink(cam_plan)
        ink_mat = True
    for ob in api.coll("set").all_objects:
        mod = ob.modifiers.get("ink") if ob.type == "MESH" else None
        if mod is None:
            continue
        corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        centre = sum(corners, Vector()) / 8
        d = max((centre - pos).length, 0.5)
        mod.thickness = 2.6 * d * 36.0 / (lens * W) / (max(ob.matrix_world.to_scale()) or 1.0)

def shoot(path, pos, tgt, lens):
    q = (tgt - pos).to_track_quat("-Z", "Y")
    cam.matrix_world = __import__("mathutils").Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    cam.data.lens = lens
    ink_for(pos, lens)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    report["stills"].append(str(path))

def isolate(name):
    """Hide every other prop so rows in front never block a close-up (None shows all)."""
    for rname, r in roots.items():
        for ob in [r] + descendants(r):
            ob.hide_render = name is not None and rname != name

t0 = time.time()
sc.frame_set(1)
for g, (lo, hi) in enumerate(group_boxes):
    if lo is None:
        continue
    pos, tgt, lens = view(lo, hi, az=-18.0, el=26.0, lens=35.0, fill=0.92)
    shoot(OUT / f"overview_{g + 1}.png", pos, tgt, lens)
for name in HEROES:
    if name in roots:
        lo, hi = (Vector(v) for v in report["props"][name]["box"])
        pos, tgt, lens = view(lo, hi, az=-32.0, el=16.0, lens=50.0, fill=1.05)
        isolate(name)
        shoot(OUT / f"hero_{name}.png", pos, tgt, lens)
if "--sheet" in argv:
    sc.render.resolution_x, sc.render.resolution_y = 480, 270
    W, H = 480, 270
    (OUT / "thumbs").mkdir(exist_ok=True)
    for name, root in roots.items():
        lo, hi = (Vector(v) for v in report["props"][name]["box"])
        pos, tgt, lens = view(lo, hi, az=-30.0, el=18.0, lens=45.0, fill=1.15)
        isolate(name)
        shoot(OUT / "thumbs" / f"{name}.png", pos, tgt, lens)
        report["thumbs"].append(name)
        report["stills"].pop()
report["render_s"] = round(time.time() - t0, 1)
(OUT / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
print("[kit] done", flush=True)
'''


def _run(sheet: bool = True) -> dict[str, object]:
    if _REPORT:
        return _REPORT
    OUT.mkdir(parents=True, exist_ok=True)
    script = OUT / "_kit_scene.py"
    script.write_text(SCENE, "utf-8")
    rep = OUT / "report.json"
    rep.unlink(missing_ok=True)
    cmd = [str(find_blender()), "-b", "--factory-startup", "-noaudio", "-P", str(script), "--",
           str(ROOT / "scripts" / "blender"), str(OUT), ",".join(HEROES)] + (["--sheet"] if sheet else [])
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500)
    log = proc.stdout + proc.stderr
    (OUT / "blender.log").write_text(log, "utf-8")
    if proc.returncode != 0 or not rep.is_file():
        tail = "\n".join(log.splitlines()[-40:])
        raise AssertionError(f"Blender failed (rc={proc.returncode}):\n{tail}")
    data: dict[str, object] = json.loads(rep.read_text("utf-8"))
    data["wall_s"] = round(time.time() - t0, 1)
    if sheet:
        _contact_sheet([str(n) for n in data.get("thumbs", [])])  # type: ignore[union-attr]
    _REPORT.update(data)
    return _REPORT


def _contact_sheet(names: list[str], cols: int = 5, per_sheet: int = 20) -> None:
    for s in range(math.ceil(len(names) / per_sheet)):
        chunk = names[s * per_sheet:(s + 1) * per_sheet]
        rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * 480, rows * 290), (24, 24, 28))
        draw = ImageDraw.Draw(sheet)
        for i, n in enumerate(chunk):
            x, y = (i % cols) * 480, (i // cols) * 290
            sheet.paste(Image.open(OUT / "thumbs" / f"{n}.png").convert("RGB"), (x, y))
            draw.text((x + 6, y + 272), n, fill=(240, 236, 224))
        sheet.save(OUT / f"sheet_{s + 1}.png")


def test_kit_builds_every_prop() -> None:
    rep = _run()
    props: dict[str, dict] = rep["props"]  # type: ignore[assignment]
    assert len(rep["builders"]) >= 45, rep["builders"]  # type: ignore[arg-type]
    errors = {n: p["error"] for n, p in props.items() if p.get("error")}
    assert not errors, "\n".join(f"{n}: {e}" for n, e in errors.items())
    for n, p in props.items():
        assert p["meshes"] >= 1, n
        assert 0.05 <= p["size"] <= 60.0, (n, p["dims"])


def test_kit_stills_are_not_flat() -> None:
    rep = _run()
    stills = [Path(s) for s in rep["stills"]]  # type: ignore[union-attr]
    assert len(stills) == 3 + len(HEROES), stills
    for s in stills:
        img = Image.open(s).convert("L")
        assert img.size == (960, 540), (s, img.size)
        std = ImageStat.Stat(img).stddev[0]
        assert std > 12.0, (s.name, std)


if __name__ == "__main__":
    t = time.time()
    test_kit_builds_every_prop()
    test_kit_stills_are_not_flat()
    r = _REPORT
    print(f"kit OK: {len(r['builders'])} builders, render {r['render_s']} s, wall {r['wall_s']} s "  # type: ignore[arg-type]
          f"-> {OUT}")
    print(f"total {time.time() - t:.1f} s")
