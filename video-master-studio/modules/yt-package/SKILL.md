---
name: yt-package
description: "Use for YouTube titles and thumbnail briefs: CTR packaging, repackaging, duplicate-title lint."
---

# yt-package: YouTube Titles & Thumbnail Briefs

YouTube titles and thumbnail briefs: CTR packaging, repackaging, duplicate-title lint. Title + thumbnail = single cognitive unit. Generated independently → redundant click surfaces, diluted CTR.

**Linting** (run from this directory):
```bash
python title.py --title "..." --thumb "AI RAN IT"
python title.py titles.txt                     # Rank 10+ titles per line
python title.py --title "..." --json           # Machine-readable output
```

## 1. CTR Tension

**Visual Curiosity Gap**: incomplete scenario, tension state, visual anomaly unresolved without watching.
**Emotional Voltage**: threat, loss aversion, contrarian disbelief, asymmetric upside.
**Title Complementarity**: title + thumbnail = two distinct narrative pieces. Zero repeated words. Thumbnail asks question; title frames stakes (or reverse).
**Cognitive Friction**: clutter, low contrast, illegible fonts, >3 words on screen.

## 2. Feed Glance & Truncation

**0.4s glance**: eye scan: visual focal element → thumbnail text (1–3 words) → first 4 title words.

**Truncation**:
- 40 chars: mobile home feed. Core subject/villain/stakes in first 40.
- 60 chars: desktop search.
- Hard cap: 100 chars.

**3-word thumbnail rule**: max 3 words on graphic. 4th word illegible at mobile res (<300px).

**Concrete > adjectives**: $14,200, 2026, Python 3.14 outperform "insane", "massive", "ultimate".

**Casing**: max 2 all-caps words. More triggers spam filters.

## 3. Production

1. **Title gen + lint**:
   - 10 distinct candidates: loss aversion, curiosity, contrarian, insider teardown.
   - Run through `title.py`.
   - Top 3 with clean mobile truncation.

2. **Thumbnail brief** (winner):
   - Subject/framing: exact expression (focus, shock, disbelief, looking at focal object), framing (medium close-up vs macro).
   - Visual anomaly/prop: creates curiosity gap.
   - Copy (1–3 words): high-contrast, complements title.
   - Color/contrast: foreground luminance from background (min 3:1).

Top 3 ranked pairs with briefs, ready for design/upload.
