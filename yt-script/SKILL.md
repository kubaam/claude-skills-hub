---
name: yt-script
description: "Use for write YouTube scripts and hooks: scored hook formulas, first 3 seconds, pacing, pattern interrupts, subtitles."
---

# yt-script: YouTube Scripts & Hooks

Write YouTube scripts and hooks: scored hook formulas, first 3 seconds, pacing, pattern interrupts, subtitles. Built on retention telemetry, loss aversion, curiosity loops, cognitive pacing.

**Validation tools** (run from this directory):
```bash
python hookscore.py hooks.txt              # Rank 5+ hook variants against empirical scoring
python hookscore.py --hook "one line"      # Score a single hook across 5 weighted dimensions
```

## 1. Retention Architecture

First 30s dictates recommendation velocity. Algorithm pushes videos with >70% retention at 0:30.

**0:00–0:03 (1.5s decision window)** — three simultaneous:
1. Click confirmation: pay off title/thumbnail promise immediately. $10k mistake promised → show exact mistake at 0:01.
2. Visual interrupt: movement, zoom, high-contrast prop, kinetic graphic. Zero static talking head.
3. Audio stake: zero throat-clearing. Ban: "Hey guys", "Welcome back", "In today's video", "Before we begin". High-stakes loss aversion or bold contrarian.

**0:03–0:15**: open urgent cognitive gap viewer cannot close without watching full video. Asymmetric downside of leaving.

**0:15–0:45**: one-sentence thesis, launch into Step 1. No bumpers, logos, subscribe pleas.

## 2. Pacing & Subtitles

**Pattern interrupt every 4–6s**: mark with `[ON SCREEN: ...]`. A-camera → punch zoom (1.15×) → b-roll → terminal/code → kinetic diagram. Audio sound (whoosh, tick, paper hit) on topic shift.

**Subtitles**: 140–160 WPM spoken. 1–3 words/frame, high-contrast bold sans-serif, active word highlight.

**Re-hooks**: 33% (contrarian twist, invalidate common method), 50% (restate payoff: "In 2min I'll reveal..."), 75% (edge case, final warning).

## 3. Pre-Write

- Voice: inspect `~/.claude/youtube/voice.md`; match cadence, vocab, boundaries. If missing, analyze channel transcripts. Never generic corporate.
- Empirical: zero hallucinated data/metrics/revenue. Request verified numbers or insert placeholders.

## 4. Output

1. Top 2 scored hooks: `hookscore.py` against [21 formulas](hooks.json), scores + formula names.
2. Full script: beat-by-beat spoken + `[ON SCREEN: ...]` every 4–6s.
3. Metrics: word count, runtime @150 WPM, re-hook timestamps.
4. Payoff: explicit delivery of thumbnail/hook promise.
5. CTA: one frictionless instruction (link, keyword comment).

Production-ready for teleprompter/recording.
