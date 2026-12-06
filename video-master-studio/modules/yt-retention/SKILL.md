---
name: yt-retention
description: "Use for diagnose YouTube retention: parse Studio CSV, map drop-offs to transcript, fix hooks and pacing."
---

# yt-retention: YouTube Retention Diagnostics

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/retention/modules/curve-diagnostics.md (benchmarks, hook leak / cliff / slide, report protocol) and C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/retention/SKILL.md (dips -> lessons).

Tool stays in this folder (indexed by `MANIFEST.json`):
```bash
python retention.py retention.csv                             # hook leak, cliffs, slide
python retention.py retention.csv --transcript transcript.srt # what was said at each drop
python retention.py retention.csv --duration 600              # calibrate the % axis
python retention.py retention.csv --json                      # machine-readable
```
Export: YT Studio -> Content -> video -> Analytics -> Engagement -> Audience retention -> Download (.csv).
