---
name: yt-package
description: "YouTube packaging engine: title and thumbnail CTR tension equations, non-duplication linting via title.py, cognitive glance mechanics, and neuromarketing packaging triggers. Auto-use whenever generating video titles, thumbnail briefs, repackaging existing videos, or optimizing click-through rate (CTR)."
---

# yt-package: YouTube Packaging & CTR Tension Engine

The title and thumbnail form a single, unified cognitive unit. Generating them independently produces redundant click surfaces where the thumbnail merely repeats the title words, diluting click-through rate (CTR).

Automated linting runs directly from this directory:
```bash
python title.py --title "..." --thumb "AI RAN IT"
python title.py titles.txt                     # Rank 10+ titles per line
python title.py --title "..." --json           # Machine-readable output
```

---

## 1. The CTR Tension Equation

High-performing YouTube packaging operates on the mathematical tension between image and text:

$$\text{CTR Tension} = \frac{\text{Visual Curiosity Gap} \times \text{Emotional Voltage} \times \text{Title Complementarity}}{\text{Cognitive Friction}}$$

Where:
- **Visual Curiosity Gap**: The thumbnail image depicts an incomplete scenario, tension state, or visual anomaly that cannot be resolved without watching.
- **Emotional Voltage**: Strong neuromarketing stimuli—threat detection, loss aversion, contrarian disbelief, or asymmetric upside.
- **Title Complementarity**: The title and thumbnail present two distinct pieces of a narrative puzzle. **Zero repeated words**. The thumbnail asks the question; the title frames the stakes (or vice-versa).
- **Cognitive Friction**: Cluttered compositions, low visual contrast, illegible fonts, or exceeding 3 words on screen.

---

## 2. Feed Glance Mechanics & Truncation Rules

1. **The 0.4-Second Glance Window**:
   - Mobile feed scrollers evaluate an impression in **300 - 400 milliseconds**.
   - Eye scan sequence: Visual focal element $\to$ Thumbnail text (1-3 words) $\to$ First 4 words of the Title.
2. **Strict Truncation Thresholds**:
   - **40 Characters**: Mobile home feed truncation threshold. The core subject, villain, or high-stakes figure MUST appear within the first 40 characters.
   - **60 Characters**: Desktop search truncation threshold.
   - Hard cap at 100 characters.
3. **The 3-Word Thumbnail Rule**:
   - Maximum 3 words on the thumbnail graphic. At mobile feed resolution (under 300px wide), a 4th word becomes illegible noise.
4. **Concrete Figures Beat Adjectives**:
   - Specific numbers, dates, dollar amounts, or proper nouns ($14,200, 2026, Python 3.14) consistently outperform vague superlatives ("insane", "massive", "ultimate").
5. **Casing & Spam Gates**:
   - Maximum 2 all-caps words in a title. More than two triggers spam filters and algorithmic suppression.

---

## 3. Production Protocol: Generate Ten, Select Two

1. **Title Generation & Linting**:
   - Formulate 10 distinct title candidates attacking different psychological angles (loss aversion, curiosity gap, contrarian stance, insider teardown).
   - Run all candidates through `title.py`.
   - Select the top 3 scoring variants with clean mobile truncation profiles.
2. **Thumbnail Production Brief for the Winner**:
   - **Subject & Framing**: Exact facial expression (intense focus, shock, disbelief, looking toward the focal object), framing (medium close-up vs macro crop).
   - **Visual Anomaly / Prop**: What visual element creates the curiosity gap.
   - **Thumbnail Copy (1-3 Words)**: High-contrast typography complementary to the title.
   - **Color Palette & Contrast**: Foreground subject luminance separated from background (minimum 3:1 luminance contrast ratio).

Deliver the top 3 ranked pairs with complete thumbnail briefs, ready for immediate design and upload.
