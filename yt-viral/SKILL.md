---
name: yt-viral
description: "Algorithmic viral outlier research engine: scrapes and ranks niche YouTube videos by multiple over channel median via swipe.py, deconstructs neuromarketing formulas, and extracts repeatable concepts. Auto-use whenever identifying viral outliers, analyzing competitor breakout hits, or mining high-performing video concepts."
---

# yt-viral: Algorithmic Outlier Mining & Viral Formula Deconstruction

Raw view counts reflect channel subscriber baselines, not concept strength. A 500,000-view video on a 5M-subscriber channel is mediocre performance; a 500,000-view video on a channel whose median is 20,000 views is a **$25.0\times$ breakout outlier** containing proven algorithmic DNA.

Automated analysis runs directly from this directory:
```bash
python swipe.py collected.json              # Rank outliers by multiple over channel median
python swipe.py collected.json --min 2.5    # Filter for high-conviction breakout hits (>=2.5x)
python swipe.py collected.json --json       # Machine-readable output
```

---

## 1. Algorithmic Outlier Tiers

Every analyzed video is classified by its **Multiple over Median ($M$)**:

$$M = \frac{\text{Video Views}}{\text{Channel Median Views}}$$

| Multiple ($M$) | Outlier Classification | Algorithmic Mechanism |
|----------------|------------------------|-----------------------|
| **$M < 1.2\times$** | Baseline / Noise | Standard subscriber consumption; no broad browse push. |
| **$1.5\times \le M < 2.5\times$** | Minor Outlier | Good packaging within existing niche audience. |
| **$2.5\times \le M < 5.0\times$** | High-Conviction Outlier | Algorithm pushed to adjacent audience clusters; strong 0:30 retention. |
| **$M \ge 5.0\times$** | Mega-Breakout Anomaly | Mass-market broad appeal; high CTR tension + $>70\%$ retention velocity. |

---

## 2. Input Collection Standards

- Require at least **4 to 8 recent videos per channel** to compute an accurate median baseline.
- Scrape or fetch public listing data via `yt-dlp`:
  ```bash
  yt-dlp --flat-playlist -J "https://www.youtube.com/@channel/videos" > channel.json
  ```
- Structure items as a JSON list:
  ```json
  [
    {"channel": "DevPro", "title": "I Replaced React With C", "views": 842000, "url": "https://...", "duration": 720}
  ]
  ```
- **Strict Compliance**: Use public metadata only. Never prompt for or use logged-in browser sessions or credentials.

---

## 3. Structural Deconstruction Protocol

For every identified breakout outlier ($M \ge 2.5\times$), extract four structural parameters:

1. **Title Formula Classification**:
   - Automated regex matching against [the 21 proven hook formulas](../yt-script/hooks.json).
2. **CTR Tension Deconstruction**:
   - What is the tension between the title and the thumbnail?
   - Identify the primary neuromarketing trigger:
     - **Visceral Loss Aversion**: *"You are doing X wrong and losing Y"*
     - **Contrarian Authority**: Invalidation of accepted industry best practices.
     - **Curiosity Gap / Incomplete Narrative**: A scenario that defies intuitive common sense.
     - **Taboo / Insider Exposure**: Revealing proprietary or gatekept mechanics.
3. **Broad Appeal vs Niche Tension**:
   - Did the video simplify technical jargon to appeal to adjacent casual viewers without alienating specialists?
4. **Creator Feasibility & Voice Adaptation**:
   - Can this structural formula be adapted to the creator's voice (via `~/.claude/youtube/voice.md`) and technical capacity this week?

---

## 4. Deliverable Format

Deliver the top 5 ranked outliers with:
- Channel name, Title, Views, and exact Multiple over Median ($M$).
- Classified formula name and the underlying psychological driver.
- The single transferable structural pattern shared across the outliers.
- 2 concrete title/concept adaptations ready for `yt-package` and `yt-script`.
