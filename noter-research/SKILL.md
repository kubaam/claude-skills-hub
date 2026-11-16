---
name: noter-research
description: "Use for noter research: exhaustive multi-source web, YouTube outlier transcript, RSS trend, codebase, and unlimited-thinking synthesis skill for dev, virality, and channel growth."
---

# Noter Exhaustive Deep Research & Thinking Skill

Always gather primary evidence across web docs, live YouTube outlier transcripts, RSS feeds, and workspace code before designing changes, hooks, titles, or fixes.

## Hard Boundaries
- Zero paid APIs. Use only free DuckDuckGo search (`ddgs` / HTML), public `https://` pages via `trafilatura`, `yt-dlp`, `youtube-transcript-api`, RSS feeds (`feedparser`), `agentsview`, and local LLMs (`open-webui` / Ollama).
- SSRF guard: never fetch internal/private/loopback URLs through web fetchers.
- Never generate or upscale images. Never inspect or expose secrets (`client_secret*`, `token*`, `*.key*`, `creds_pool/`).

## Research & Thinking Stack (`noter_toolkit.py` & `pinokio_bridge.py`)
1. **Multi-Domain Deep Research (`deep_research`)**
   - `topic="all"|"virality"|"youtube"|"dev"|"debug"|<channel_id>` + custom `query` + `limit_per_query`:
   - Queries DuckDuckGo across channel niches, YouTube CTR/retention formulas, Python/Whisper/FFmpeg optimization, and error diagnostics.
   - Extracts clean article text from public URLs (`research_fetch_article`), inspects public YouTube outlier videos & opening transcripts (`research_youtube_outliers`) without burning YouTube Data API quota, and stores structured briefs in `_pinokio_research.json` (`apply=true`).

2. **Public Web & YouTube Outlier Tools (`noter_toolkit.py`)**
   - `research_web_article` (`url`): extracts clean readable Markdown/text from a public `https://` documentation page, paper, or article via `trafilatura`.
   - `research_youtube_outliers` (`query`, `limit`): uses `yt-dlp` + `youtube-transcript-api` to find top-performing public videos for a query, read their view counts/titles, and inspect the first ~30 seconds of real transcripts so you can model winning hook structures (never plagiarize, never target real individuals on `main`).

3. **Unlimited Time & Token Reasoning (`deep_think_chat`)**
   - Uses unlimited generation tokens (`num_predict: -1`, `num_ctx: 32768`, `timeout: None`) and two-pass self-audit (Initial Deep Synthesis -> Critical Audit against edge cases, repo rules, and channel doctrines -> Verified Final Output).
   - Never truncate thinking or guess unverified APIs when you can research and double-check first.
