---
name: anim-hybrid
description: "Use for Blender Grease Pencil 2D-in-3D hero animation (gp-hybrid), engine selection (hybrid.py pick), and Noterino shipping."
---

# anim-hybrid (`engines/anim-hybrid`)

Unified CLI (`scripts/hybrid.py`) for Blender Grease Pencil 2D-in-3D hero animation (`gp-hybrid`), engine ranking across all Video Master Studio renderers, `-14 LUFS` two-pass mastering, burned ASS captions, QA sheet generation, and Noterino factory shipping.

## Quick Commands
```bash
python -X utf8 engines/anim-hybrid/scripts/hybrid.py doctor
python -X utf8 engines/anim-hybrid/scripts/hybrid.py engines
python -X utf8 engines/anim-hybrid/scripts/hybrid.py pick "<brief>"
python -X utf8 engines/anim-hybrid/scripts/hybrid.py new spec.json [--flat]
python -X utf8 engines/anim-hybrid/scripts/hybrid.py validate spec.json
python -X utf8 engines/anim-hybrid/scripts/hybrid.py render spec.json --out out_dir [--stills 1,60,120]
python -X utf8 engines/anim-hybrid/scripts/hybrid.py qa out_dir/final.mp4
python -X utf8 engines/anim-hybrid/scripts/hybrid.py ship out_dir/final.mp4 --channel main --title "..." --description "..." --spoken "..." --hook "..." [--go]
```
