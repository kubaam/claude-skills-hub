---
name: creator-pipeline
description: "YouTube/Instagram content playbook: niche research, script, packaging, SEO, chapters, shorts/reels, captions, replies. Use for any video/post pipeline or content calendar."
---

# creator-pipeline: YouTube/Instagram Content Playbook

YouTube/Instagram production pipeline: niche research, script, packaging, SEO, chapters, shorts/reels, captions, replies. Execute skills directly without slash commands.

## 1. Core Principles

**PAS/AIDA**:
- Problem/Attention: immediate pain, zero intro.
- Agitate/Interest: cost of inaction (lost money, time, edge).
- Solve/Desire: contrarian mechanism, proof.
- Action: one low-friction CTA.

**Triggers**:
- Authority: specific numbers, verifiable receipts.
- Scarcity: real limits (time, cohort, expiring info).
- Ease: strip jargon, binary choices.

**Retention**:
- 0:00–0:03: visual dissonance + stakes + text. Target <25% drop at 0:30.
- Pattern interrupts every 3.5–6s (b-roll, zoom, graphics, sound).
- Open loop at 0:15, re-hooks at 33%, 50%, 75%.

## 2. Inputs (collect once)

- Niche, persona, pain points, language.
- Channel median views, retention curves, top offers.
- Voice: tone, stances, banned words (`~/.claude/youtube/voice.md`).
- Conversion goal: lead, sub, demo, checkout, join.

## 3. Pipeline Steps

| # | Step | Skill/Module | Output |
|---|------|--------------|--------|
| 1 | Outlier mining | `yt-viral`, `instagram/modules/ig-viral` | Rank videos ≥2× median, extract formulas. |
| 2 | Plan | `yt-plan`, `instagram/modules/ig-plan` | Production schedule, topic pacing. |
| 3 | Script | `yt-script`, `instagram/modules/ig-reel` | 5 hook variants (`hookscore.py`), pattern interrupts every 4–6s. |
| 4 | Packaging | `yt-package` | Title/thumbnail pair (`title.py`), max 3 words on thumbnail. |
| 5 | SEO | `yt-seo`, `seo` | Intent-matched text, tags, schema. |
| 6 | Edit cuts | `yt-edit` | EDL: eliminate dead air, fluff, pacing cliffs. |
| 7 | Chapters | `yt-chapters` | Timestamps for progress markers, search snippets. |
| 8 | Short-form cuts | `yt-shorts`, `instagram/modules/ig-repurpose` | 3–5 clips, 0.8s hooks. |
| 9 | IG assets | `instagram/modules/ig-caption`, `ig-carousel`, `ig-story` | Carousels, story funnels, captions. |
| 10 | De-AI | `writing-video/modules/humanizer`, `instagram/modules/ig-human` | Strip corporate filler, robotic syntax. |
| 11 | Replies | `yt-comment`, `instagram/modules/ig-reply` | Pinned comments, DM routing. |
| 12 | Post-mortem | `yt-retention`, `yt-audit`, `instagram/modules/ig-audit` | Hook leaks, cliffs, slides via retention CSV. |

## 4. Platform Hook Targets

| Platform | Hook Window | Visual | Trigger |
|----------|-------------|--------|---------|
| YouTube long | 0:00–0:15 | Title payoff + motion proof | Curiosity gap |
| Short-form | 0:00–0:03 | Dissonance + zoom + text | Loss aversion |
| IG carousel | Slide 1 | Bold assertion + constraint | FOMO |
| Ads | 0:00–0:02 | Failed state + audio callout | Pain agitation |

## 5. Rules

- Never wait for slash commands—run workflow directly.
- Skip steps awaiting inputs (e.g. no transcript → no edit cuts). State what's complete vs pending.
- No publish/post/comment/spend without explicit confirmation.
- Deliver unified package in `content/<slug>.md`.
