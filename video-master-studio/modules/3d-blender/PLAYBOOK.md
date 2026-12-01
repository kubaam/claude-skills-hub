# 3D Blender Headless (bpy 4.x/5.x, Claymation, Grease Pencil, Rigging, Lightmaps)

- **Domain ID**: `3d-blender`
- **Consolidated Guides**: `4` focused markdown guides (distilled from `992` raw docs across `61` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/3d-blender/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain 3d-blender --snippet
```

## Consolidated Domain Guides
- [`modeling-and-geonodes.md`](modeling-and-geonodes.md) — 11 top-scored deduplicated sections (45 KB)
- [`rigging-and-animation.md`](rigging-and-animation.md) — 11 top-scored deduplicated sections (45 KB)
- [`grease-pencil-and-claymation.md`](grease-pencil-and-claymation.md) — 21 top-scored deduplicated sections (45 KB)
- [`lighting-and-render.md`](lighting-and-render.md) — 10 top-scored deduplicated sections (43 KB)

## Top Curated Templates & Code Recipes
- [`templates/3d-blender/01_bpy_lint.py`](../../templates/3d-blender/01_bpy_lint.py) — usr/bin/env python3 (`398 lines`, from `TMHSDigital`)
- [`templates/3d-blender/02_grease_pencil_rosette.py`](../../templates/3d-blender/02_grease_pencil_rosette.py) — """A neon rose-curve set drawn with GPv3 strokes — a runnable example. (`406 lines`, from `TMHSDigital`)
- [`templates/3d-blender/03_test_qa.py`](../../templates/3d-blender/03_test_qa.py) — return skill_module("blender-asset-qa", "qa_check") (`180 lines`, from `EL4CTEO`)
- [`templates/3d-blender/04_common.py`](../../templates/3d-blender/04_common.py) — Shared helpers for the procedural Blender models in this folder. (`239 lines`, from `howznguyen`)
- [`templates/3d-blender/05_build_rig.py`](../../templates/3d-blender/05_build_rig.py) — Exit 1 nếu cửa trượt.""" (`293 lines`, from `HUNGPHAM789`)
- [`templates/3d-blender/06_fixtures.py`](../../templates/3d-blender/06_fixtures.py) — """Procedural test fixtures (no binary .blend files in the repo).""" (`121 lines`, from `EL4CTEO`)
- [`templates/3d-blender/07_build.py`](../../templates/3d-blender/07_build.py) — """Rebuild the floating forest example inside the official Blender MCP session. (`388 lines`, from `SamuelAsherRivello`)
- [`templates/3d-blender/08_build_rig.py`](../../templates/3d-blender/08_build_rig.py) — """Rig + animate the static low-poly rabbit (rabbit_v1/rabbit.glb). (`519 lines`, from `HUNGPHAM789`)
- [`templates/3d-blender/09_test_intersections.py`](../../templates/3d-blender/09_test_intersections.py) — usr/bin/env python3 (`280 lines`, from `new-experement`)
- [`templates/3d-blender/10_bl_motion.py`](../../templates/3d-blender/10_bl_motion.py) — """Blender side of the SMPL-X retarget — runs HEADLESS (no MCP, no UI). (`361 lines`, from `squall01337`)
- [`templates/3d-blender/11_shot.py`](../../templates/3d-blender/11_shot.py) — blender -b blender/pisa_base.blend -P blender/shot.py -- <prj> <shot id> [render|stills:f1,f2,..] [percent] (`377 lines`, from `kumikilongyeyo`)
- [`templates/3d-blender/12_core.py`](../../templates/3d-blender/12_core.py) — """Scene, material, primitive, keyframe and camera helpers.""" (`692 lines`, from `Harishisonline`)


## Production Recipe (agent 04)
1. Write `build_scene.py` that reads `shots.json` and builds the world with `bpy.data` + `bmesh` (no `bpy.ops` in loops; `bm.free()` in `finally`).
2. Model in meters (1 BU = 1 m), close every visible horizon, apply textured materials to 100 % of visible surfaces.
3. Light: key + fill + rim (key:fill 2:1-4:1) or HDRI + key; view transform AgX/Filmic.
4. Stills: render the mid-frame of each shot to `work/preview_stills/sNN.png` → `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` (G4).
5. Full render headless: `blender --background --factory-startup --python build_scene.py -- --shots shots.json --out work/frames`.
6. Encode muted: `ffmpeg -framerate 30 -i work/frames/%05d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart -an work/video_muted.mp4`.

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | Headless run with `--factory-startup` | exit 0, 0 tracebacks |
| 2 | Re-render of 3 sampled frames | md5 identical |
| 3 | Cycles samples (or EEVEE soft shadows + AO) | ≥ 64 + denoise |
| 4 | Black (RGB < 5) area, non-night shots | ≤ 10 % of frame |
| 5 | Hero size per still | ≥ 15 % of frame |
| 6 | Claymation timing | 12 fps on twos, `CONSTANT` keys |
| 7 | `ffprobe work/video_muted.mp4` | duration = `shots[-1].end` ± 1 frame, 0 audio streams |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- Open on motion: camera already moving or the object mid-action at frame 0 (VIRAL.md §2 C0).
- Camera move or cut at least every 4 s on vertical; use push-in/crash-zoom as interrupts (§3).
- Keep 10 % render headroom so the editor can punch in 1.08-1.15× for extra interrupts.
- End shot mirrors shot 1 composition for the loop (§5 Recipe 2).

## Anti-Patterns — NEVER
1. `bpy.context.copy()` (removed in 4.0) or `bpy.ops` inside loops.
2. Default grey material, default cube/lamp, or "Standard" view transform.
3. Unpacked external textures/add-ons (breaks `--factory-startup`).
4. Bezier-eased claymation keys.
5. Open horizons / visible void behind the set.

## Worked Example
*Claymation Short "The 3-second rule is a lie", 24 s.*
- 7 shots, 35 mm vertical camera, key:fill 3:1 warm kitchen preset; puppets keyed on twos at 12 fps, conformed to 30 fps.
- G4 sheet: 7 stills, hero 18-35 %, AgX, 0 fireflies → PASS. Render 64 samples + OIDN → `work/video_muted.mp4` 24.0 s.
