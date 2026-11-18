---
name: noter-youtube
description: "Use for live noter YouTube channel control: full live YouTube channel control for all 6 noter channels: list uploaded videos, update titles/descriptions/tags live with snapshot backups, run batch SEO/retitle/captions/playlist/branding tools, and fetch or reply to comments while enforcing channel doctrines."
---

# Noter Live YouTube & Channel Control Skill

Control all 6 production channels (`main`, `learning_cz`, `infamous`, `social_cz`, `nightferry`, `redline`), both locally (`channels/<id>/channel.json`) and live via YouTube Data API v3 and YouTube Studio Live Controller.

## Channel Iron Rules (Always Enforce)
- **`learning_cz` (`@ambryhoprojekt`, CS):** AMBIS university courses (`ambis_*`, Bc./VŠ — NEVER "k maturitě") + Maturita. Strict graphic-art thumbnails without overlaid faces/photos; university framing for AMBIS.
- **`main` (`@ambry`, EN):** Documentaries, mysteries, faceless Shorts (`theory`, `gamestory`, `wyr`, `facts`). Strictly NEVER about specific real living/historical individuals.
- **`infamous` (`@asiandossier`, EN):** Cultured Anime & Otaku Phenomena. Strictly Safe For Work (SFW), creator/lore framing.
- **`social_cz` (`@socialnikod`, CS):** Dating psychology, communication errors, influence defense.
- **`nightferry` (`@TheNightFerry`, EN):** Deep-sea horror & ocean mysteries + geography/geopolitics.
- **`redline` (`@redline`, EN):** Cars only: supercars, motorsport records, banned tech. Shorts only.

## Safety Rules
- Never touch or inspect `token*.json*`, `client_secret*`, or `creds_pool/`. `noter_toolkit.py` resolves OAuth tokens internally through `chanident.upload_token(channel)` and `upload.get_service()`.
- Every live mutation should be dry-run checked first (`apply=false`) or backed up automatically under `backups/yt/`.
- Zero local heavy AI models (no Ollama, no Pinokio, no ComfyUI).

## Live YouTube & Channel Operations (`noter_toolkit.py`)
1. **Fleet & Config Control**
   - `fleet_overview`: live status, runway/work remaining across all 6 channels.
   - `channel_config` (`action="overview"|"update_channel"|"enable_channel"|"disable_channel"`, `channel`, `form`): inspect or mutate channel schedules, cadences, features, and flags dynamically.

2. **Inspect & Mutate Live YouTube Videos**
   - `yt_list_videos` (`channel`, `limit`): list uploaded videos and statistics.
   - `yt_update_video_live` (`channel`, `video_id`, `title`, `description`, `tags`, `apply`, `force`): dry-run first, doctrine guard, live readback.

3. **CEO Diagnostics, Worst Videos, Ideas, Playlists & Social/Promo**
   - `yt_ceo_and_worst` (`channel="all"`, `limit=8`, `min_age_days=7`): collect CEO scorecards, weakest live titles, quota status.
   - `yt_remake_old_videos` (`channel="all"`, `limit=3`, `min_age_days=3`, `include_playlists_chapters=true`, `apply=false`): fetch live videos, autosearch competitor niche outliers, remake Title + Description + Tags live on YouTube.
   - `yt_playlists_and_chapters` (`channel="main"`, `action="audit"|"sort"|"chapters"|"all"`, `limit=5`, `apply=false`): audit or apply playlist ordering and missing video chapters.
   - `yt_thumbnail_audit` (`channel="main"`, `action="flagged"|"fix"`, `limit=8`, `apply=false`): inspect flagged thumbnails or regenerate local graphic-art thumbnails.
   - `yt_idea_miner` (`channel="main"`, `limit=80`): mine comment/performance ideas.
   - `social_and_promo` (`channel="all"`, `action="status"|"run_promo"|"run_link"`, `target="promo"`, `apply=false`): check social slots or trigger safe promo jobs.

4. **Batch YouTube Channel Mutators & Studio Live Controller**
   - `yt_batch_optimize` (`channel`, `op`, `limit`, `apply`): retitle, descriptions, captions, playlists, branding, seo_cz.
   - `yt_engagement` (`channel`, `action="fetch"|"reply"`, `comment_id`, `text`, `limit_videos`): fetch comments or publish replies via `engagement.py`.
   - `studio_control` (`action="switch_channel"|"customize_channel"|"video_features"|"test_and_compare"`, `channel`, `synthetic_media=True`, `related_video_id`): direct brand channel switcher with UCID verification, channel customization, A/B Test & Compare thumbnails, and Studio analytics.
