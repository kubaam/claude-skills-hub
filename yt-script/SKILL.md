---
name: yt-script
description: "High-retention YouTube video scriptwriter: 21 neuromarketing hook formulas scored via hookscore.py, swipe-proof first 3 seconds, algorithmic retention pacing, pattern interrupts every 4-6s, and dynamic subtitle formatting. Auto-use whenever scripting a YouTube video, generating hooks, crafting openings, or pacing spoken content."
---

# yt-script: High-Retention Algorithmic Scripting Engine

Transforms raw concepts into high-retention, conversion-engineered YouTube scripts. Built on audience retention telemetry, behavioral economics (loss aversion, curiosity loops), and cognitive pacing.

Two automated validation tools run directly from this directory:
```bash
python hookscore.py hooks.txt              # Rank 5+ hook variants against empirical scoring
python hookscore.py --hook "one line"      # Score a single hook across 5 weighted dimensions
```

---

## 1. Algorithmic Retention Architecture

The first 30 seconds dictate YouTube recommendation velocity. The algorithm pushes videos that maintain $>70\%$ retention at 0:30.

### A. The 0:00 - 0:03 Swipe-Proof Gate
Feed viewers decide whether to stay within **1.5 seconds**. Three synchronized events must occur simultaneously:
1. **Immediate Click Confirmation**: Pay off the title/thumbnail promise immediately. If the thumbnail promised a $10,000 mistake, show the exact mistake or figure on screen at 0:01.
2. **Visual Pattern Interrupt**: Zero static talking heads. Begin with physical movement, an abrupt zoom, an unusual high-contrast prop, or an on-screen kinetic graphic.
3. **Audio / Verbal Stake**: Zero throat-clearing. Banned phrases: *"Hey guys"*, *"Welcome back"*, *"In today's video"*, *"Before we begin"*. Open with high-stakes loss aversion or a bold contrarian assertion.

### B. The 0:03 - 0:15 Tension & Curiosity Loop
Open an urgent cognitive gap that the viewer's brain cannot resolve without watching the entire video. Introduce the asymmetric downside of leaving early.

### C. The 0:15 - 0:45 Structural Turn
Deliver a single-sentence thesis statement and launch straight into Step 1. No animated channel bumpers, logos, or subscribe pleas.

---

## 2. Visual Pacing & Dynamic Subtitle Standards

Every script must be written with dual-track directions: spoken audio and exact on-screen visual choreography.

1. **Pattern Interrupt Frequency (Every 4 to 6 Seconds)**:
   - Mark every single beat with explicit `[ON SCREEN: ...]` instructions.
   - Alternate visual perspectives: A-camera $\to$ punch zoom (1.15x) $\to$ B-roll overlay $\to$ terminal/code capture $\to$ kinetic typography diagram.
   - Punctuate every topic shift with audio sound design (low-pass whoosh, UI tick, paper hit).
2. **Dynamic Subtitle Formatting**:
   - Spoken pacing calibrated to **140 - 160 words per minute**.
   - On-screen captions formatted as **1 to 3 words per frame** in high-contrast bold sans-serif with active word highlighting.
3. **Mid-Video Re-hooks (The Anti-Slide Anchors)**:
   - At **33% runtime**: Introduce a contrarian twist or invalidate the common method.
   - At **50% runtime**: Restate the highest-value payoff still to come (*"In two minutes, I'll reveal the exact script..."*).
   - At **75% runtime**: Tease the unexpected edge case or final warning.

---

## 3. Pre-Writing Protocol

1. **Voice Profile Synchronization**:
   - Inspect `~/.claude/youtube/voice.md` if present. Match cadence, vocabulary, and ideological boundaries.
   - If missing, analyze existing channel transcripts to extract cadence. Never produce generic corporate prose.
2. **Empirical Fact Grounding**:
   - Zero hallucinated data, metrics, or revenue figures. If empirical proof is required, request verified numbers or insert precise placeholders.

---

## 4. Script Output Blueprint

Every script deliverable must include:
1. **Top 2 Scored Hooks**: Evaluated with `hookscore.py` against [the 21 formulas](hooks.json), including numerical scores and named formula classification.
2. **Full Spoken Script**: Beat-by-beat copy with accompanying `[ON SCREEN: visual cue / b-roll / punch zoom / dynamic text]` for every 4-6 seconds.
3. **Runtime & Pacing Metrics**: Word count, estimated spoken runtime at 150 WPM, and marked re-hook timestamps.
4. **The Payoff**: Explicit delivery of the thumbnail/hook promise.
5. **Single Terminal Call to Action**: One frictionless instruction (e.g., link in description, single keyword comment).

Deliver complete, production-ready copy ready for teleprompter or studio recording.
