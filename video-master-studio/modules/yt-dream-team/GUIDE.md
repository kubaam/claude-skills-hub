---
name: yt-dream-team
description: "Reference SOPs and role prompts for 30 YouTube jobs (strategy, SEO, scripts, retention, Shorts, analytics, monetization). Use when the user wants an SOP or checklist."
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
