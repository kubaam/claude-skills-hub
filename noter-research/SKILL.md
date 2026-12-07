---
name: noter-research
description: "Use for noter research: exhaustive multi-source web, YouTube outlier transcript, RSS trend, codebase, and unlimited-thinking synthesis skill for dev, virality, and channel growth."
---

# Noter Exhaustive Deep Research & Thinking Skill

YT factory use: see C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/ideation/SKILL.md

Always gather primary evidence across web docs, live YouTube outlier transcripts, RSS feeds, and workspace code before designing changes, hooks, titles, or fixes.

## Hard Boundaries
- Zero paid APIs. Use only free DuckDuckGo search (`ddgs` / HTML), public `https://` pages via `trafilatura`, `yt-dlp`, `youtube-transcript-api`, RSS feeds (`feedparser`), and free Gemini Web Proxy (`:8771`).
- Zero local AI models (no Ollama, no Pinokio, no ComfyUI).
- SSRF guard: never fetch internal/private/loopback URLs through web fetchers.
- Never inspect or expose secrets (`client_secret*`, `token*`, `*.key*`, `creds_pool/`).

## Research & Thinking Stack (`noter_toolkit.py` & `omni_evolution.py`)
1. **Multi-Domain Deep Research & Radar (`omni_scout_projects`, `omni_competitor_intel`, `evolution_scout`)**
   - Queries open-source repositories (GitHub, HuggingFace, arXiv), channel niches, and YouTube CTR/retention patterns.
   - Extracts clean technical blueprints into `runtime/project_blueprints.json`.
   - Inspects public YouTube outlier videos & opening transcripts without burning YouTube Data API quota, storing structured briefs in `runtime/competitor_intelligence.json`.

2. **Public Web & YouTube Outlier Tools (`noter_toolkit.py`)**
   - `research_web_article` (`url`): extracts clean readable Markdown/text from a public `https://` documentation page, paper, or article via `trafilatura`.
   - `research_youtube_outliers` (`query`, `limit`): uses `yt-dlp` + `youtube-transcript-api` to find top-performing public videos for a query, read view counts/titles, and inspect the first ~30 seconds of real transcripts to model winning hook structures (never plagiarize, never target real individuals on `main`).

3. **High-Signal Reasoning**
   - Two-pass self-audit: Initial Deep Synthesis -> Critical Audit against edge cases, repo rules, and channel doctrines -> Verified Final Output.
   - Never truncate thinking or guess unverified APIs when you can research and double-check first.
