---
name: noter-virality
description: "Use for noter virality work: audit hook and packaging scores across noter channels, research web trends, rewrite weak Shorts hooks with Open WebUI/Ollama, refill faceless packs, and enqueue viral Markdown series while preserving anti-slop doctrine."
---

# Noter Virality & Growth Optimization Skill

Maximize CTR, 3-second hold rate, and queue depth across all 6 `noter` channels without violating content doctrines or using paid APIs/image generators.

## Operating Principles
- Zero paid APIs: use free DuckDuckGo web research (`pinokio_bridge.web_research_trends`), local Open WebUI/Ollama (`pinokio_bridge.local_llm_chat`), `guide.py` heuristics, and `ytskill/hookscore.py`.
- Never generate or upscale images via Pinokio.
- Respect channel language & framing: CS (`learning_cz`, `social_cz`) vs EN (`main`, `infamous`, `nightferry`, `redline`).
- Cut filler openers ("Wait until...", "Did you know...", "Let's explore...") and generic metadata leaks in hooks/captions.

## Tools (`noter_toolkit.py`)
1. **Audit & Score**
   - `virality_audit_and_boost` (`action="audit"`): inspects pack hookscores (`ytskill.hookscore`), weak samples, and filler counts across channels.
   - `virality_audit_and_boost` (`action="score"`, `channel`, `title`, `hook`, `lang`): evaluates `guide.title_score`, `guide.detect_mechanics`, `guide.check_title`, and 5-axis `hookscore` (`SPECIFICITY`, `ADDRESS`, `STAKES`, `CURIOSITY`, `BREVITY`).

2. **Deep Research & Triple-Checked Optimization**
   - `deep_research` (`topic="virality"` / `topic="all"` / `topic="<channel>"`, `query`, `limit_per_query`, `apply`): always run deep live web + local-LLM research BEFORE rewriting hooks or drafting new series. Explore outlier formats, CTR title psychology, 3-second retention patterns, and channel niches exhaustively with zero rush or token limits.
   - `virality_audit_and_boost` (`action="web_research"`, `channel`, `apply`): fetches live topic/trend angles per channel + virality/dev engineering findings into `_pinokio_research.json` (when `apply=true`).
   - `virality_audit_and_boost` (`action="optimize_hooks"`, `apply`): ALWAYS preview with `apply=false` first. When `apply=true`, upgrades are only accepted if `after_score >= before_score + 3.0`, zero filler openers, zero placeholders, backed up under `backups/pinokio/`, and JSON-reverified (auto-rollback on parse failure).
   - After modifying packs or enqueuing series via `queue_manage`, re-run `virality_audit_and_boost(action="audit")` and `run_check(check="guide")` to double-verify zero regressions.

3. **Complete Niche Auto-Search & Multi-Layer Remake**
   - `remake_niche_content` (`channel="all"`, `mode="all"|"shorts"|"queue"`, `limit=3`, `min_queue=3`, `apply`): autosearches real YouTube outlier videos/transcripts (`yt-dlp` + `youtube_transcript_api`) and full web articles across channel niches, then remakes: (a) complete Shorts packs (`title` + all 3 ASCII `lines` + 3 concrete `imgs` queries), (b) weak pending `queue/<channel>/*.md` series with competitor hooks/research, and (c) low queues (`< min_queue`). Preview with `apply=false`, write atomically with backups under `backups/remakes/` when `apply=true`.
   - `queue_manage` (`action="list"|"add"`, `channel`, `filename`, `markdown`): list existing `.md` series or atomically enqueue validated new series into `queue/<channel>/`.
   - `dispatch_job` (`target`, `job="faceless"|"ideation"|"auto"`): trigger faceless Short generation or ideation refills after updating packs or queues.
