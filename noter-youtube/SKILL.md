---
name: noter-youtube
description: "Use for live noter YouTube channel control: full live YouTube channel control for all 6 noter channels: list uploaded videos, update titles/descriptions/tags live with snapshot backups, run batch SEO/retitle/captions/playlist/branding tools, and fetch or reply to comments while enforcing channel doctrines."
---

# Noter Live YouTube & Channel Control Skill

Control all 6 production channels (`main`, `learning_cz`, `infamous`, `social_cz`, `nightferry`, `redline`), both locally (`channels/<id>/channel.json`) and live via YouTube Data API v3.

## Channel Iron Rules (Always Enforce)
- **`learning_cz` (`@ambryhoprojekt`, CS):** AMBIS university courses (`ambis_*`, Bc./VŠ — NEVER "k maturitě") + Maturita. Strict graphic-art thumbnails without overlaid faces/photos; university framing for AMBIS.
- **`main` (`@ambry`, EN):** Documentaries, mysteries, faceless Shorts (`theory`, `gamestory`, `wyr`, `facts`). Strictly NEVER about specific real living/historical individuals.
- **`infamous` (`@asiandossier`, EN):** Cultured Anime & Otaku Phenomena. Strictly Safe For Work (SFW), creator/lore framing.
- **`social_cz` (`@socialnikod`, CS):** Dating psychology, communication errors, influence defense.
- **`nightferry` (`@TheNightFerry`, EN):** Deep-sea horror & ocean mysteries.
- **`redline` (`@redline`, EN):** Geography explained & geopolitics (and legacy motorsport queue checks).

## Safety Rules
- Never touch or inspect `token*.json*`, `client_secret*`, or `creds_pool/`. `noter_toolkit.py` resolves OAuth tokens internally through `chanident.upload_token(channel)` and `upload.get_service()`.
- Every live mutation should be dry-run checked first (`apply=false`) or backed up automatically under `backups/yt/`.
- Never generate or upscale images for thumbnails or videos.

## Live YouTube & Channel Operations (`noter_toolkit.py`)
0. **Research-First & Deep-Thinking Rule**
   - Always run `deep_research` (`topic="youtube"` and `topic="<channel>"`) PLUS `virality_audit_and_boost(action="audit")` before proposing live title, description, tag, or playlist changes. Take unlimited reasoning time to critique multiple candidate titles and score every option first.

1. **Fleet & Config Control**
   - `fleet_overview`: live status, runway/work remaining, and Pinokio integration status across all 6 channels.
   - `channel_config` (`action="overview"|"update_channel"|"enable_channel"|"disable_channel"`, `channel`, `form`): inspect or mutate non-secret channel schedules, cadences, features, and flags dynamically.

2. **Inspect & Mutate Live YouTube Videos**
   - `yt_list_videos` (`channel`, `limit`): list uploaded `youtube_id`, `yt_title`, status, and timestamps from channel series states, `shorts_state.json`, `teasers_state.json`, `faceless_state.json`, and `video_stats.json`.
   - `yt_update_video_live` (`channel`, `video_id`, `title`, `description`, `tags`, `apply`, `force`):
     - **Gate 1 (Dry-Run First):** ALWAYS call once with `apply=false` to inspect `title_score`, `hard_findings`, and doctrine compliance before touching live YouTube.
     - **Gate 2 (Auto Doctrine & Anti-Regression Guard):** Rejects AMBIS/maturita mixing on `learning_cz`, non-SFW terms on `infamous`, titles > 100 chars, and silent `title_score` drops > 10 points below live title, while saving a full JSON snapshot to `backups/yt/`.
     - **Gate 3 (Post-Update Live Readback):** Re-queries YouTube after `videos().update` and verifies `verified_live=true` in the response. For batch mutators (`yt_batch_optimize`), ALWAYS run once with `apply=false` first, verify output, and only then re-run with `apply=true`.

3. **CEO Diagnostics, Worst Videos, Ideas, Playlists, Thumbnails & Social/Promo**
   - `yt_ceo_and_worst` (`channel="all"`, `limit=8`, `min_age_days=7`): collect CEO scorecards, weakest live titles (with fallback via `posted.json`/`yt_list_videos` + `video_stats.json` and `algo.score_title`), and YouTube API quota pool/rate-limit state.
   - `yt_remake_old_videos` (`channel="all"`, `limit=3`, `min_age_days=3`, `include_playlists_chapters=true`, `apply=false`): fetch LIVE public videos from YouTube (`videos().list`), autosearch competitor niche outliers, remake Title + Description + Tags **LIVE ON YOUTUBE** via `videos().update` (with `.srt` chapters + `NOTER_CTA` preservation, doctrine/regression guards, `backups/yt/` snapshot, and live readback verification), and run `playlist_sorter` + `backfill_chapters`.
   - `yt_playlists_and_chapters` (`channel="main"`, `action="audit"|"sort"|"chapters"|"all"`, `limit=5`, `apply=false`): audit or apply playlist ordering (`playlist_sorter`) and missing YouTube video chapters (`backfill_chapters`).
   - `yt_thumbnail_audit` (`channel="main"`, `action="flagged"|"fix"`, `limit=8`, `apply=false`): inspect flagged thumbnails for spellcheck/doctrine compliance or regenerate local graphic-art thumbnails (no AI image gen or upscaling).
   - `yt_idea_miner` (`channel="main"`, `limit=80`): mine comment/performance ideas (`idea_miner`) and feedback digest for the next topics.
   - `social_and_promo` (`channel="all"`, `action="status"|"run_promo"|"run_link"`, `target="promo"`, `apply=false`): check TikTok/IG promo cooldowns, social slots, Studio `link_related` backlog, or trigger safe `promo`/`link` jobs.

4. **Batch YouTube Channel Mutators**
   - `yt_batch_optimize` (`channel`, `op`, `limit`, `apply`):
     - `retitle` (`retitle_en.py`), `descriptions` (`sync_descriptions.py`), `captions` (`captions.py`), `playlists` (`playlist_sorter.py`), `branding` (`chanbrand.py`), `seo_cz` (`seo_cz.py`), `nightferry` (`optimize_nightferry.py`).
   - `yt_engagement` (`channel`, `action="fetch"|"reply"`, `comment_id`, `text`, `limit_videos`): fetch YouTube comments or publish replies via `engagement.py`.
   - `pinokio_omni` (`action="comments_reply"|"comments_revert"|"ab_titles"`, `channel="all"`, `limit=5`, `since_hours=24`, `apply=false`): unattended YouTube comment auto-replies (doctrine-safe, viewer-language, ledger-tracked and revertible via `comments_revert`) and Studio **3-test-title** experiments keeping **1 single thumbnail** (`single_1_only`, never 3 test thumbnails; Studio Title-only test with 72h sequential `title_1 -> title_2 -> title_3 -> decided` fallback).
