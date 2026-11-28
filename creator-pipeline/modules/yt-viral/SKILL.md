---
name: yt-viral
description: "Use for find viral outlier videos in a niche (views vs channel median) and extract repeatable formats."
---

# yt-viral: Find Viral Outliers in a Niche

Find viral outlier videos in a niche (views vs channel median) and extract repeatable formats. Raw view counts reflect subscriber baseline, not concept strength. 500k views on 5M-sub channel is mediocre; 500k on 20k median is 25× breakout outlier containing proven formula.

**Analysis** (run from this directory):
```bash
python swipe.py collected.json              # Rank outliers by multiple over channel median
python swipe.py collected.json --min 2.5    # Filter for high-conviction (≥2.5×)
python swipe.py collected.json --json       # Machine-readable output
```

## 1. Outlier Tiers

**Multiple over Median** (M = Video Views / Channel Median Views):

| M | Classification | Mechanism |
|---|----------------|-----------|
| <1.2× | Baseline / Noise | Standard subscriber, no broad browse. |
| 1.5–2.5× | Minor Outlier | Good packaging, existing niche. |
| 2.5–5× | High-Conviction | Algorithm → adjacent clusters, strong 0:30 retention. |
| ≥5× | Mega-Breakout | Mass-market, high CTR + >70% retention. |

## 2. Input Collection

- 4–8 recent videos/channel for accurate median.
- Fetch via `yt-dlp --flat-playlist -J "https://www.youtube.com/@channel/videos" > channel.json`.
- JSON list: `[{"channel": "...", "title": "...", "views": N, "url": "...", "duration": N}]`.
- **Public metadata only**—never use logged-in sessions/credentials.

## 3. Deconstruction (M ≥2.5×)

1. **Title formula**: regex match [21 formulas](../yt-script/hooks.json).
2. **CTR tension**: title/thumbnail tension. Primary trigger:
   - Loss aversion: "You're doing X wrong, losing Y".
   - Contrarian authority: invalidate accepted practice.
   - Curiosity gap: scenario defying common sense.
   - Taboo/insider: gatekept mechanics.
3. **Broad vs niche**: simplify jargon for casual without alienating specialists?
4. **Feasibility**: adapt to creator voice (`~/.claude/youtube/voice.md`) + this week's capacity?

## 4. Output

Top 5 outliers:
- Channel, Title, Views, exact M.
- Formula name + psychological driver.
- Single transferable pattern.
- 2 concrete adaptations for `yt-package` + `yt-script`.
