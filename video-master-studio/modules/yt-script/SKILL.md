---
name: yt-script
description: "Use for write YouTube scripts and hooks: scored hook formulas, first 3 seconds, pacing, pattern interrupts, subtitles."
---

# yt-script: YouTube Scripts & Hooks

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/hooks/SKILL.md, C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/hooks/modules/hook-formulas.md, C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/script/modules/word-budget.md and C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/retention/modules/cut-rhythm.md.

Tools stay in this folder (indexed by `MANIFEST.json`):
```bash
python hookscore.py hooks.txt              # rank 5+ hook variants (5 properties, 60 % mean + 40 % weakest)
python hookscore.py --hook "one line"      # score a single hook
```
`hooks.json` holds the 21 formulas the scorer classifies against.
