---
name: yt-retention
description: "Use for diagnose YouTube retention: parse Studio CSV, map drop-offs to transcript, fix hooks and pacing."
---

# yt-retention: YouTube Retention Diagnostics

Diagnose YouTube retention: parse Studio CSV, map drop-offs to transcript, fix hooks and pacing.

**Analysis** (run from this directory):
```bash
python retention.py retention.csv                             # Diagnose hook leak, cliffs, slide
python retention.py retention.csv --transcript transcript.srt # Correlate drops with spoken words
python retention.py retention.csv --duration 600              # Calibrate % axis to video length
python retention.py retention.csv --json                      # Machine-readable output
```

**Export retention**: YT Studio → Content → Video Analytics → Engagement → Audience Retention chart → Download → Audience retention (.csv).

## 1. Retention Mechanics

**0:30 hook retention**:
- >70%: elite. Broad browse (Home, Suggested).
- 50–70%: average. Subscribers + search.
- <50%: fatal hook leak, velocity stalls.

**Relative retention**: "Above Average" in first 25% triggers momentum.

**End-screen**: >35% at final 15s compounds session watch time.

## 2. Three Failures

**A. HOOK LEAK (0:00–0:30, loss >25%)**:
- Cause: no thumbnail promise payoff in 3s, throat-clearing ("Hey guys", intros, logos), no visual dissonance/motion.
- Fix: `yt-script` with Formula 1–5 (high-stakes, zero intro, immediate visual proof).

**B. CLIFFS (vertical drop >3% in 10s)**:
- Cause: sudden topic change, unsignposted sponsor read, dead air >4s (no spoken/visual cut).
- Fix: `--transcript` to cite exact sentence/visual. Cut dead air, verbal bridge, pattern interrupt.

**C. SLIDE (monotonic 30–75% bleed)**:
- Cause: no secondary loops/stakes, flat delivery, talking head >6s, pacing <140 WPM.
- Fix: re-hooks at 33%, 66%. Tighten cuts via `yt-edit`, strip filler.

## 3. Report Protocol

1. Primary leak: Hook Leak vs Worst Cliff vs Mid Slide.
2. Transcript cross-exam (`--transcript`): exact sentence/visual triggering drop.
3. Deterministic fix: specific edit/script adjustment.
4. Handoff:
   - Healthy retention (0:30 >70%, flat slide) + low impressions → `yt-package` (fix title/thumbnail CTR).
   - Lagging pacing → `yt-edit` or `yt-script`.
