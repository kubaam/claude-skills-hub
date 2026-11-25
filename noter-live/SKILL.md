---
name: noter-live
description: "Use for live nervous system control of Noter: async task engine, multi-agent lease locking, interactive browser control across all persistent profiles, YouTube Studio switching, channel customization, and deep analytics."
---

# noter-live — Live Nervous System & Omnipresent Control Plane

Unified autonomous operating system for **Claude Code (`[claude]`)** and **Antigravity (`[antigravity]`)** across all 6 YouTube channels, all persistent browser profiles, all 4 Google AI Pro accounts, YouTube Data API v3 & Analytics, and local media production.

---

## 1. Architecture & Protocol Endpoints

### Current `noter2` (`nOTERINO`) Live Control Plane (Primary)
- **MCP Stdio Server:** `uv run noter2 mcp-stdio` (registered globally as `noter2` across Claude Code, Antigravity, Codex, and `.mcp.json` / `.cursor/mcp.json`).
- **Streamable HTTP MCP (`2026-07-28`):** `http://127.0.0.1:8765/mcp` (bearer token in `runtime/control_plane_bridge.json`).
- **REST & OpenAPI 3.1:** `GET /api/live/snapshot`, `GET /api/actions`, `POST /api/actions/<action_id>`, `GET /api/openapi-actions.json`.
- **Live SSE & Operator UI:** `GET /api/events?follow=1` (supports `since_event_id`), `http://127.0.0.1:8765/ui`, `http://127.0.0.1:8765/telemetry/`.
- **Omniscient Read Actions:** `live.full_snapshot`, `live.tail_events`, `live.query_db`, `live.list_files`, `live.read_file`, `config.get_live`, `ops.power_status`, `ops.tail_log`, `maintenance.snapshot`, `supervisor.health`, `channel.status`, `queue.list`.
- **Live Edit Actions:** `config.update_factory`, `channel.pause`, `channel.resume`, `channel.update_style`, `channel.update_prompt`, `strategy.update_playbook`, `queue.enqueue_episode`, `queue.edit_episode`, `ops.set_power`, `live.write_file`, `live.patch_file`.
- **MCP Live JSON Resources:** `noter2://live/snapshot`, `noter2://live/channels`, `noter2://live/queue`, `noter2://live/power`, `noter2://live/config`, `noter2://live/events`, `noter2://live/collab`, `ui://noter2/dashboard`.

### Legacy `noter` Endpoints (Read-Only Reference)
- **MCP Stdio Server:** `python noter_toolkit.py --mcp` (isolated `stdout`, zero JSON-RPC corruption).
- **HTTP / SSE / OpenAPI Node:** `http://127.0.0.1:8779` (`/sse` for live events, `/mcp` for HTTP JSON-RPC, `/tools` and `/call`).
- **Dashboard / GUI Port:** Dynamic in `_gui_port.json` (default `http://127.0.0.1:8770`).
- **Gemini Web Proxy:** `http://127.0.0.1:8771/health`.

---

## 2. MCP Live Resources (`resources/read`)

Inspect factory state in one roundtrip:
- `noter://fleet/overview` — Multi-channel autopilot state, queue depths, runway.
- `noter://quotas` — YouTube Data API quota capacity (`tokens.py`) and 4 Google Pro fleet credits (`pro_fleet.py`).
- `noter://browsers/status` — Persistent browser profile status and active TTL leases.
- `noter://logs/recent-errors` — Recent redacted errors from logs across daemons and workers.
- `noter://bandit/experiments` — Active thumbnail/title experiments and near-winner candidates.
- `noter://opportunities` — Prioritized backlog of repair and growth opportunities.
- `noter://tasks/active` — Running and recent asynchronous background jobs.

---

## 3. Toolkit Tools Reference

### A. Non-Blocking Async Engine
- `async_task_status(task_id)` — Read live progress (0-100%), stage name, logs, artifacts.
- `async_task_list(status, limit)` — List running or completed background tasks.
- `async_task_cancel(task_id)` — Safely cancel a running task.

### B. Multi-Agent Coordination & TTL Leases
- `multiagent_lease_manage(action, resource_type, resource_id, owner, ttl_seconds, reason)` — Acquire, renew, release, or list leases (`channel:<cid>`, `browser:<profile>`, `video:<path>`, `file:<path>`).
- `multiagent_handoff(action, agent_tag, summary, details, next_steps)` — Persistent handoff ledger across agent invocations.

### C. Interactive Browser Engine (.pw-* Profiles)
Profiles supported: `.pw-studio`, `.pw-flow-1..4`, `.pw-gemini-1..4`, `.pw-social`, `.pw-gcp`, `nlm-default..ucet4`.
- `browser_session_control(action, profile_name, session_id, url, headless, format_type, screenshot_name, interact_action, selector, coords, text, key, file_path)`:
  - `start` / `stop`: Open/close browser session under atomic lease.
  - `navigate`: Open URL with `domcontentloaded`.
  - `snapshot`: Extract clean text, structural DOM with interactive elements and coordinates, or accessibility tree.
  - `screenshot`: Save viewport/fullpage image to `assets/screenshots/` and return path.
  - `interact`: Click (selector or `coords=[x, y]`), hover, fill, select, check/uncheck, press key, scroll, upload file, or evaluate JS.

### D. YouTube Studio Automation
- `studio_control(action, channel, video_id, session_id, headless, description, keywords, banner_path, avatar_path, watermark_path, synthetic_media, related_video_id, thumb_variants)`:
  - `switch_channel`: Reliable brand channel switching across all 6 channels with mandatory UCID/name verification.
  - `customize_channel`: Update channel description, keywords, banner, avatar, watermark.
  - `video_features`: Set AI synthetic media disclosure checkbox, link related Short video, end screens.
  - `test_and_compare`: Inspect or start thumbnail A/B testing with up to 3 variants.
  - `analytics_deep`: Query retention drop-offs, CTR %, impressions, and viewer online heatmap.

### E. Content Production, Upload & Live APIs
- `yt_direct_upload(channel, video_path, title, description, tags, category, is_short, synthetic_media, schedule_slot, async_mode)` — Resumable upload with quota rotation and duplicate check.
- `yt_metadata_editor(channel, video_id, title, description, tags, category_id, contains_synthetic_media, thumbnail_path, caption_path, playlist_ids, apply)` — Live YouTube metadata update.
- `pro_fleet_media(action, surface, channel, prompt, duration_s, aspect, model, audio_path, async_mode)` — Google Flow clips, Lyria music, Gemini research, NLM overviews across 4 Pro accounts.
- `media_production(action, channel, video_path, image_path, format_type, title, hook, voice, async_mode)` — Visual/audio QC, Gemini thumbnail generator, EN/CZ stickman, faceless Shorts.
- `channel_admin_live(action, channel, patch)` — Live edit and hot-reload of channel configs, Bandit weights, priorities.

---

## 4. Continuous Autonomous Loop Playbook

When starting a continuous autonomous shift:
1. **Context & Health:** Read `noter://fleet/overview` and `noter://logs/recent-errors`. If errors exist, diagnose and fix them first.
2. **Lease Guard:** Acquire lease `multiagent_lease_manage(action="acquire", resource_type="channel", resource_id=cid, owner=your_tag)`.
3. **Bandit & Demand:** Check `noter://bandit/experiments` and `virality_audit_and_boost`. Identify high-lift angles.
4. **Produce Media:** Run `media_production` or `pro_fleet_media` (synchronous or `async_mode=True`).
5. **Quality Control:** Run `media_production(action="qc_check", video_path=..., image_path=...)` to ensure zero watermarks, crystal audio, and correct safe zones.
6. **Upload & Compliance:** Upload via `yt_direct_upload` with correct `synthetic_media` classification.
7. **Studio Polish:** Use `studio_control` to verify thumbnail, link related long-form video to Short, or initiate A/B Test & Compare.
8. **Handoff:** Log summary in `multiagent_handoff(action="log", agent_tag=your_tag, summary=...)` and append to `COLLAB.md`.
