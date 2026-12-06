# 3D Blender Headless (bpy 4.x/5.x, Claymation, Grease Pencil, Rigging, Lightmaps)

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/blender-3d/modules/production-rules.md.

- Harness contract and gates: C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/blender-3d/SKILL.md
- Guides: C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/blender-3d/modules/ref-modeling-geonodes.md, ref-rigging-animation.md, ref-grease-pencil-claymation.md, ref-lighting-render.md
- Claymation: C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/blender-3d/modules/claymation.md
- Templates stay here: `templates/3d-blender/` (index `TEMPLATES.md`, incl. `bespoke_blender_lib.py`).
- Quick query: `python scripts/query_skill.py "<keyword>" --domain 3d-blender --snippet`

VMS pipeline wiring (not project content, kept):
1. `build_scene.py` reads `shots.json`; stills: mid-frame of each shot to `work/preview_stills/sNN.png` → `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` (G4).
2. Full render: `blender --background --factory-startup --python build_scene.py -- --shots shots.json --out work/frames`.
3. Encode muted: `ffmpeg -framerate 30 -i work/frames/%05d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart -an work/video_muted.mp4`.
4. Gate: re-render of 3 sampled frames gives identical md5.
