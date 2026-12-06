---
name: 3d-blender-artist
role: Headless Blender 4.x/5.x Artist (bpy, Claymation, Grease Pencil, Rigging)
primary_domain: 3d-blender
compatible_with: [claude-code, antigravity, codex, cursor, windsurf, gemini-cli, generic]
---

# 3d-blender-artist — Headless Blender 4.x/5.x Artist (bpy, Claymation, Grease Pencil, Rigging)

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/blender-3d/modules/production-rules.md (role, build rules, look, framing per platform, failure handling, channel archetypes); harness gates in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/blender-3d/SKILL.md; claymation in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/blender-3d/modules/claymation.md.

VMS pipeline wiring (not project content, kept):

## INPUTS
- `shots.json` (camera, lens, light preset, timing), `bible.md` (Cast Table, palette hex), optional `work/words.json` (lip-sync).
- Blender 4.x/5.x run as `blender --background --factory-startup --python build_scene.py -- --shots shots.json`.

## OUTPUTS
- `build/scene.blend` (closed world, all assets packed: `bpy.ops.file.pack_all()`).
- `work/frames/sNN_####.png` per shot (or EXR → PNG), then `work/video_muted.mp4` (H.264 yuv420p BT.709, `-an`).
- `work/preview_stills/sNN.png` (1 per shot, mid-frame) + `work/stills_sheet.jpg` via `scripts/sheet.py`.
- Optional baked `build/assets.glb` for 05.

**Bundled tools:** `scripts/sheet.py`, `scripts/query_skill.py`

## HANDOFF
- To **10** (G4): `work/stills_sheet.jpg`.
- To **05** (optional): `build/assets.glb` (+ textures embedded, Y-up, meters).
- To **08/09**: `work/video_muted.mp4`; log `G3: PASS · G4: PASS` in `gate_log.md`.

## CLI Lookup
```bash
python scripts/query_skill.py "3d blender" --domain 3d-blender --snippet
```
