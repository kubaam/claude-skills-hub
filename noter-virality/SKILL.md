---
name: noter-virality
description: "Use for noter virality work: audit hook and packaging scores across noter channels, research web trends, optimize hooks, refill faceless packs, and enqueue viral Markdown series while preserving anti-slop doctrine."
---

# Noter Virality & Growth Optimization Skill

Maximize CTR, 3-second hold rate, and queue depth across all 6 `noter` channels without violating content doctrines or using paid APIs.

## Operating Principles
- Zero paid APIs: use free web radar (`evolution_scout`, `omni_competitor_intel`), free Gemini Web Proxy (`:8771`), `guide.py` heuristics, and `ytskill/hookscore.py`.
- Zero local AI models (no Ollama, no Pinokio, no ComfyUI).
- Respect channel language & framing: CS (`learning_cz`, `social_cz`) vs EN (`main`, `infamous`, `nightferry`, `redline`).
- Cut filler openers ("Wait until...", "Did you know...", "Let's explore...") and generic metadata leaks in hooks/captions.

## Tools (`noter_toolkit.py` & `omni_evolution.py`)
1. **Audit & Score**
   - `virality_audit_and_boost` (`action="audit"`): inspects pack hookscores (`ytskill.hookscore`), weak samples, and filler counts across channels.
   - `virality_audit_and_boost` (`action="score"`, `channel`, `title`, `hook`, `lang`): evaluates `guide.title_score`, `guide.detect_mechanics`, `guide.check_title`, and 5-axis `hookscore` (`SPECIFICITY`, `ADDRESS`, `STAKES`, `CURIOSITY`, `BREVITY`).

2. **Deep Research & Optimization**
   - `omni_competitor_intel` (`channel_id`, `limit`): map top viral outlier formats, CTR title psychology, and 3-second retention patterns for the channel.
   - `omni_develop_channel` (`channel_id`, `generate_ideas`): adapt competitor viral mechanics into channel doctrine and generate proposed topics.
   - `virality_audit_and_boost` (`action="optimize_hooks"`, `apply`): preview with `apply=false` first. When `apply=true`, upgrades are accepted if `after_score >= before_score + 3.0`, zero filler openers, zero placeholders, backed up under `backups/virality/`, and reverified.

3. **Complete Niche Auto-Search & Multi-Layer Remake**
   - `remake_niche_content` (`channel="all"`, `mode="all"|"shorts"|"queue"`, `limit=3`, `min_queue=3`, `apply`): autosearches real YouTube outlier videos/transcripts (`yt-dlp` + `youtube_transcript_api`) and full web articles across channel niches, then remakes complete Shorts packs or enqueues validated series into `queue/<channel>/`.
   - `queue_manage` (`action="list"|"add"`, `channel`, `filename`, `markdown`): list existing `.md` series or atomically enqueue validated new series into `queue/<channel>/`.
   - `dispatch_job` (`target`, `job="faceless"|"ideation"|"auto"`): trigger faceless Short generation or ideation refills after updating packs or queues.
