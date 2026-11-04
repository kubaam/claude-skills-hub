---
name: yt-dream-team
description: >-
  Reference kit of 30 YouTube specialist-agent SOPs (Augmented AI, "YouTube AI Dream Team"):
  channel strategy, ideation, SEO, titles/thumbnails, hooks, scripts, retention, Shorts,
  community, comments, analytics, A/B tests, monetization. Use when the user asks for an SOP,
  a role prompt template or a checklist for one of these YouTube jobs.
---

# yt-dream-team

30 SOP files in `sops/`, one per role. Start at `sops/youtube_30_agents_roster.md`.
Each file: profile, Phase 1-3 workflow, 3 prompt templates, KPI table.

Rules when using this in noter:
- The SOPs list paid APIs (OpenAI, Apify, SerpAPI, AssemblyAI). noter bans paid APIs: use the
  Gemini web proxy, local tools, TubeLab/vidIQ connectors and `ytskill/` instead.
- Hooks and titles: the measurable gate is `guide.py` (`hook_score`, `thumb_repeats`) plus the
  `/yt-script` and `/yt-package` skills; these SOPs only supply the prompt framing.
- Content is (c) Augmented AI, all rights reserved: keep it local, never commit it to a repo.
