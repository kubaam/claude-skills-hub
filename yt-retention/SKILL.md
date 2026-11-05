---
name: yt-retention
description: "Audience retention diagnostic engine: parses YouTube Studio retention CSVs via retention.py, correlates steep cliffs with transcripts, isolates hook leaks, mid-video slide, and prescribes algorithmic pacing fixes. Auto-use whenever analyzing retention charts, diagnosing viewer drop-offs, fixing pacing, or conducting post-mortems."
---

# yt-retention: Algorithmic Retention Diagnostics & Curve Engineering

Analyzes empirical YouTube Studio audience-retention CSV exports to pinpoint exact viewer drop-offs, diagnose psychological pacing failures, and prescribe algorithmic fixes.

Automated analysis runs directly from this directory:
```bash
python retention.py retention.csv                             # Diagnose hook leak, cliffs, and slide
python retention.py retention.csv --transcript transcript.srt # Correlates drop points with spoken words
python retention.py retention.csv --duration 600              # Calibrate percentage axis to video length
python retention.py retention.csv --json                      # Machine-readable output
```

To export the retention dataset: YouTube Studio $\to$ Content $\to$ Video Analytics $\to$ Engagement $\to$ Audience Retention chart $\to$ Download icon $\to$ **Audience retention (.csv)**.

---

## 1. Algorithmic Retention Curve Mechanics

YouTube's recommendation algorithm evaluates retention curves against three benchmark thresholds:

1. **The 0:30 Hook Retention Benchmark**:
   - **$>70\%$ retention at 0:30**: Elite algorithmic tier. YouTube triggers broad browse features (Home feed, Suggested videos).
   - **$50\% - 70\%$**: Average performance. Distribution relies on existing subscribers and direct search.
   - **$<50\%$**: Fatal hook leak. Recommendation velocity stalls immediately.
2. **Relative Retention Score**:
   - Performance compared to all videos of similar length across YouTube. Sustaining "Above Average" in the first 25% of runtime triggers algorithmic momentum.
3. **End-Screen Conversion Rate**:
   - Maintaining $>35\%$ audience until the final 15 seconds allows end-screen cards to compound session watch time.

---

## 2. Forensic Diagnosis: The Three Curve Failures

### A. HOOK LEAK (0:00 - 0:30 Drop-Off)
- **Symptom**: Retention plunges steeply in the opening 30 seconds (loss $>25\%$).
- **Root Cause**:
  - Failure to confirm the thumbnail promise within 3 seconds.
  - Throat-clearing intro (*"Hey guys", channel intros, logos, subscribe pleas*).
  - Lack of immediate visual dissonance or motion.
- **Remedy**: Re-script the opening using `yt-script` with Formula 1-5 (direct high-stakes assertion, zero intro, immediate visual proof).

### B. CLIFFS (Single Steep Drop Points $>3\%$ within 10s)
- **Symptom**: Vertical drop-offs appearing at discrete timestamps along the curve.
- **Root Cause**:
  - Sudden unannounced topic change without a cognitive bridge.
  - Unsignposted sponsor reads or prolonged promo pitches.
  - Long static screen or dead air (>4 seconds without spoken momentum or visual cut).
- **Remedy**: Cross-reference the cliff timestamp against the spoken script via `--transcript`. Cut the dead air, insert an explicit verbal bridge, or introduce a visual pattern interrupt.

### C. SLIDE (Steady Mid-Video Bleed)
- **Symptom**: Monotonic downward slope throughout the 30% to 75% runtime interval.
- **Root Cause**:
  - Lack of secondary curiosity loops or stakes escalation.
  - Predictable, flat delivery without visual pattern interrupts (talking head exceeding 6 seconds).
  - Pacing dragging below 140 WPM.
- **Remedy**: Inject dopamine re-hooks at 33% and 66% marks. Tighten cuts using `yt-edit` to strip filler pauses.

---

## 3. Diagnostic Report Protocol

Deliver a clear, actionable post-mortem:
1. **Primary Leak Identification**: Identify the single biggest leak destroying the video's algorithmic velocity (Hook Leak vs Worst Cliff vs Mid Slide).
2. **Transcript Cross-Examination**: When `--transcript` is provided, cite the exact sentence or visual sequence that triggered the drop.
3. **Deterministic Fix**: Provide a specific, ready-to-implement edit or script adjustment.
4. **Autonomous Handoff**:
   - If the retention curve is healthy (0:30 $>70\%$ and flat slide) but impressions are low, route directly to `yt-package` to fix title/thumbnail CTR tension.
   - If pacing is lagging, route directly to `yt-edit` or `yt-script`.
