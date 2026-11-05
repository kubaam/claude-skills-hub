---
name: creator-pipeline
description: "End-to-end creator monetization and content production playbook chaining yt-*, instagram, writing-video, and market skills. Injects brutal PAS/AIDA direct-response frameworks, neuromarketing triggers, scarcity, authority matrices, loss aversion, swipe-proof hooks, and algorithmic retention pacing. Auto-use for any video, post, content calendar, or multi-platform repurposing pipeline."
---

# creator-pipeline: Hardened Creator & Neuromarketing Pipeline

Chains specialized creator skills into a high-converting, retention-optimized production pipeline. Every piece of content is engineered as a direct-response vehicle that captures attention within 0.8s, locks algorithmic retention, and drives concrete audience actions.

Execute each named skill directly without slash command dependencies. Paths relative to `~/.claude/skills/`.

---

## 1. Direct Response & Neuromarketing Core

Every asset flowing through this pipeline must satisfy four psychological and mathematical baselines:

1. **Brutal PAS (Problem-Agitate-Solve) / AIDA (Attention-Interest-Desire-Action) Dynamics**:
   - **Problem / Attention**: Pinpoint the visceral, costly pain point immediately. No throat-clearing, greetings, or channel logos.
   - **Agitate / Interest**: Amplify the asymmetric cost of inaction. Loss aversion triggers ($2.25\times$ psychological weight of loss vs gain) force engagement.
   - **Solve / Desire**: Introduce the contrarian, high-leverage mechanism. Prove why standard advice fails.
   - **Action**: A single, low-friction micro-commitment or definitive call to action (CTA).
2. **Neuromarketing Triggers**:
   - **Loss Aversion & Threat Detection**: Highlight unseen risks, wasted capital, algorithmic penalties, or obsolete tactics.
   - **Authority Matrix**: Establish credentials through specific, verifiable receipts, empirical data, or contrarian accuracy—never boastful self-praise.
   - **Scarcity & Exclusivity**: Enforce real temporal, cohort, or tactical scarcity. Information that expires or edges that decay.
   - **Cognitive Ease & Contrast**: Strip jargon. High-contrast binary choices (Old Way vs New Way).
3. **Algorithmic Retention Curve Mechanics**:
   - **0:00 - 0:03 (Swipe-Proof Gate)**: Visual dissonance + verbal stakes + dynamic text overlay. Target: <25% drop-off at 30 seconds.
   - **Pattern Interrupts**: Visual, auditory, or pacing resets every 3.5 to 6 seconds (b-roll, zoom cuts, graphics, sound design).
   - **Open Loops**: Open an urgent question at 0:15 that cannot be resolved until the terminal payoff.
   - **Re-hooks**: Plant dopamine anchors at the 33%, 50%, and 75% marks to arrest mid-video slide.

---

## 2. Inputs to Collect Once

Collect once per campaign or channel profile; reuse across steps without stalling:
- **Niche & Target Persona**: Exact pain points, language patterns, and current frustrations.
- **Channel / Handle & Median Baseline**: Median view counts, retention curves, top converting offers.
- **Voice Profile**: Tone, non-negotiable stances, banned buzzwords (sourced from `~/.claude/youtube/voice.md` if available).
- **Core Conversion Goal**: Lead magnet, subscription, software demo, product checkout, or community join.

---

## 3. The 12-Step Hardened Pipeline

| # | Step | Skill / Module | Neuromarketing & Technical Output |
|---|------|----------------|----------------------------------|
| 1 | **Outlier Mining** | `yt-viral` (YouTube), `instagram/modules/ig-viral` (IG) | Rank niche videos by multiple over channel median ($M \ge 2.0\times$). Extract structural outlier formulas. |
| 2 | **Strategic Plan** | `yt-plan`, `instagram/modules/ig-plan` | Production schedule sized to creator bandwidth with psychological topic pacing. |
| 3 | **High-Tension Scripting** | `yt-script`; Reel: `instagram/modules/ig-reel` | 5 hook variants scored via `hookscore.py`. Spoken script with `[ON SCREEN: ...]` pattern interrupts every 4-6s. |
| 4 | **Packaging & CTR Tension** | `yt-package` | Title & thumbnail pairing linted with `title.py`. CTR tension equation optimization. Max 3 words on thumbnail. |
| 5 | **Search & Semantic Indexing** | `yt-seo`, `seo` | Intent-matched search text, algorithmic tags, schema/metadata alignment. |
| 6 | **Ruthless Edit Cut List** | `yt-edit` (from transcript) | Edit Decision List (EDL) eliminating dead air, fluff pauses, and low-energy pacing cliffs. |
| 7 | **Precision Retention Anchors** | `yt-chapters` | Validated timestamps acting as psychological progress markers and search snippets. |
| 8 | **Short-Form Multi-Cuts** | `yt-shorts`, `instagram/modules/ig-repurpose` | 3-5 standalone short-form clips with swipe-proof 0.8s hooks and fast narrative resolution. |
| 9 | **Conversion Assets** | `instagram/modules/ig-caption`, `ig-carousel`, `ig-story` | High-retention carousels (cover curiosity gap), story funnels, and search-optimized captions. |
| 10 | **Anti-Slop Humanizer** | `writing-video/modules/humanizer`, `instagram/modules/ig-human` | Complete de-AI pass: eliminate corporate filler, robotic cadence, and synthetic syntax. |
| 11 | **Direct-Response Replies** | `yt-comment`, `instagram/modules/ig-reply` | High-value pinned comments, engagement prompts, and conversational DM routing. |
| 12 | **Post-Mortem & Leak Diagnosis** | `yt-retention`, `yt-audit`, `instagram/modules/ig-audit` | Audience retention export analysis: hook leaks, steep cliffs, pacing slides, and corrective SOPs. |

---

## 4. Multi-Platform Hook Conversion Architecture

| Platform | Hook Velocity | Visual Requirement | Psychological Trigger |
|----------|--------------|-------------------|----------------------|
| **YouTube Long-Form** | 0:00 - 0:15 | Immediate title/thumbnail payoff + split-screen/motion proof | Curiosity Gap + Incomplete Narrative |
| **Short-Form (Reels / Shorts / TikTok)** | 0:00 - 0:03 | First frame visual dissonance + punch zoom + dynamic text | Visceral Loss Aversion / Pattern Break |
| **Instagram Carousel** | Slide 1 (Cover) | High-contrast single bold assertion + negative constraint | FOMO / Authority Secret Revelation |
| **Direct Response Ads** | 0:00 - 0:02 | Problem visualization (failed state) + bold audio callout | Direct Pain Agitation + Urgent Remedy |

---

## 5. Execution Rules & Quality Gates

1. **Zero Slash Command Dependencies**: Never wait for or prompt the user with `/command`. Autonomously trigger the corresponding workflow, script, or subagent based on the task context.
2. **Strict Missing Input Protocol**: Skip steps whose inputs do not exist yet (e.g. skip edit cuts if no transcript exists). State clearly which phases are complete and which are awaiting source assets.
3. **No Unconfirmed Publishing**: Never publish, post, comment, or spend ad budget on behalf of the user without explicit confirmation.
4. **Single Deliverable Package**: Deliver all assets in a unified markdown artifact at `content/<slug>.md` structured cleanly in pipeline sequence.
