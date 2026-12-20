---
name: creator-pipeline
description: "Use for any YouTube or Instagram task: outliers, upload plan, scripts and hooks, titles/thumbnails, SEO, edit cuts, chapters, Shorts, comment replies, retention, channel audit, role SOPs."
---

# creator-pipeline: YouTube/Instagram Content Playbook

One hub for every YouTube job. Single task → open only that module's `SKILL.md` from the table below (`modules/yt-*`, scripts run from their own folder). Full video → run the steps in order. Instagram-only work → `instagram` skill. Execute directly without slash commands.

Rows marked `factory` live in `~/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/`. Personal creator use: read `~/.claude/youtube/voice.md` first (infer it from three videos and write it if missing), never invent a number, result or source, and publish nothing: end in a copy block with **ship it, or change it?**

| Job | Module |
|---|---|
| Viral outliers in a niche | `modules/yt-viral` |
| Week/month upload plan | factory `youtube-growth/modules/channel-audit.md` |
| Script + scored hooks | `modules/yt-script` |
| Titles + thumbnail briefs | `modules/yt-package` |
| Description, tags, search text | factory `packaging-seo/modules/description-chapters-comments.md` |
| Edit decision list from raw transcript | `modules/yt-edit` |
| Chapters from transcript | `modules/yt-chapters` |
| Shorts from a long video | factory `youtube-growth/modules/shorts-from-long.md` |
| Comment triage + replies | factory `packaging-seo/modules/description-chapters-comments.md` |
| Retention CSV diagnosis | `modules/yt-retention` |
| Channel audit | factory `youtube-growth/modules/channel-audit.md` |
| Role SOPs/checklists (30 jobs) | `modules/yt-dream-team` |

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
| 1 | Outlier mining | `modules/yt-viral`, `instagram/modules/ig-viral` | Rank videos ≥2× median, extract formulas. |
| 2 | Plan | factory `youtube-growth/modules/channel-audit.md`, `instagram/modules/ig-plan` | Production schedule, topic pacing. |
| 3 | Script | `modules/yt-script`, `instagram/modules/ig-reel` | 5 hook variants (`hookscore.py`), pattern interrupts every 4–6s. |
| 4 | Packaging | `modules/yt-package` | Title/thumbnail pair (`title.py`), max 3 words on thumbnail. |
| 5 | SEO | factory `packaging-seo/modules/description-chapters-comments.md`, `seo` | Intent-matched text, tags, schema. |
| 6 | Edit cuts | `modules/yt-edit` | EDL: eliminate dead air, fluff, pacing cliffs. |
| 7 | Chapters | `modules/yt-chapters` | Timestamps for progress markers, search snippets. |
| 8 | Short-form cuts | factory `youtube-growth/modules/shorts-from-long.md`, `instagram/modules/ig-repurpose` | 3–5 clips, 0.8s hooks. |
| 9 | IG assets | `instagram/modules/ig-caption`, `ig-carousel`, `ig-story` | Carousels, story funnels, captions. |
| 10 | De-AI | `video-master-studio/modules/humanizer`, `instagram/modules/ig-human` | Strip corporate filler, robotic syntax. |
| 11 | Replies | factory `packaging-seo/modules/description-chapters-comments.md`, `instagram/modules/ig-reply` | Pinned comments, DM routing. |
| 12 | Post-mortem | `modules/yt-retention`, factory `youtube-growth/modules/channel-audit.md`, `instagram/modules/ig-audit` | Hook leaks, cliffs, slides via retention CSV. |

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
