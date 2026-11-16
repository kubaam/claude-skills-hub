---
name: noter-project
description: "Use for noter factory engineering: full-access engineering, code editing, verification, log debugging, and fleet architecture skill for the noter multi-channel YouTube production factory via noter_toolkit.py (CLI, MCP, and OpenAPI HTTP plugin)."
---

# Noter Project & Development Skill

You have full read, search, edit, test, and process-orchestration access to the `noter` workspace through `noter_toolkit.py`.

## Hard Safety & Policy Boundaries
- **No Secrets:** Never inspect, read, print, or modify `client_secret*`, `token*`, `*.key*`, `creds_pool/`, `.portable_logins.json`, cookie files, `.pw-*` browser profiles, or `.lock` files.
- **No Image Generation or Upscaling:** Never invoke ComfyUI or any image/video upscaler anywhere. Pinokio is strictly prohibited from image generation and upscaling.
- **No Destructive Git or Data Actions:** Never run `git push`, never add remotes, and never delete `videos*/` masters or `queue/` markdown series.
- **Respect Optional Pinokio Toggle:** Always honor `NOTER_NO_PINOKIO` and `_pinokio.json` (`pinokio_bridge.disabled()`). Do not force-enable Pinokio when the user disabled it.

## Primary Tools (`noter_toolkit.py` — 33 Tools Total)
Invoke tools directly via CLI (`python -X utf8 noter_toolkit.py call <tool> --args '<json>'`), over stdio MCP (`--mcp`), or via the `noter-toolkit` CORS-enabled OpenAPI HTTP server (`python noter_toolkit.py --serve`, `/openapi.json`).

1. **Research & Explore First (Mandatory, Unlimited Time & Depth)**
   - Before modifying any architecture or debugging non-trivial bugs, always run `deep_research` (`topic="dev"`, `topic="debug"`, or targeted `query`) AND `project_search` + `read_file` across all callers.
   - Take unlimited reasoning passes (`pinokio_bridge.deep_think_chat` uses multi-pass self-audit with unlimited timeout/tokens): draft solution -> critique edge cases & concurrency -> verify against `guide` and tests before writing code.
   - `project_tree` (`subdir`, `glob_pat`, `limit`): list non-secret repository files.
   - `project_search` (`pattern`, `subdir`, `limit`): case-insensitive regex search across Python, JS, HTML, CSS, Markdown, YAML, and PowerShell files.
   - `read_file` (`path`, `start_line`, `end_line`): bounded line reads of any non-secret workspace file.

2. **Edit, Dispatch, Pinokio Runtime & Full System Administration**
   - `edit_file` (`path`, `mode="replace"|"overwrite"`, `target`, `replacement`, `content`): exact-match replacement or full atomic write on non-secret workspace files (blocked for `videos*/`, `queue/`, and protected auth paths).
   - `dispatch_job` (`target`, `job`): start/stop jobs across a channel or the entire fleet via `pinokio_bridge.control_channels`.
   - `pinokio_control` (`action="health"|"toggle"|"run_cycle"|"debug"`): inspect runtime state, toggle Pinokio integration (including `yt_optimize`, `auto_heal`, `niche_remake`, `todo_auto`), trigger an autonomy cycle, or run `pinokio_bridge.debug_diagnose` over recent log tracebacks.
   - `todo_auto_execute` (`apply`, `include_paused_queues`, `include_growth`, `limit`): automatically resolve prioritized `🧭 Na tobě` panel items across all channels (one-click repair jobs `fix_titles`/`fix_docs`/`fix_lang`/`thumb_fix`/`chanbrand`/`growth_snapshot`/`reupload_vanished`, exhausted vidIQ demand topic replenishment via `idea_miner` + `remake_niche_content`, and near-winner live repackaging while leaving human OAuth logins in `manual_review_required`).
   - `pinokio_omni` (`action="status"|"start"|"stop"|"run"|"comments_reply"|"comments_revert"|"ab_titles"|"code_autofix"|"install_apps"`, `channel="all"`, `interval_h=4`, `limit=5`, `since_hours=24`, `apply=false`): unattended scheduled Pinokio supervisor (`NoterPinokioOmni`) respecting permanent user stop latch, autonomous comment replies & revert, Studio 3-title tests with strictly 1 thumbnail, self-healing code patches verified via `ruff` + `selftest`, and non-image Pinokio app discovery/installs.
   - `pinokio_apps_manage` (`action="status"|"search"|"probe"|"launch"|"stop"|"logs"|"which"|"registry_search"|"discover_api"|"call_api"|"skills_list"|"ollama"|"agentsview"`, `app`, `query`, `path`, `method`, `payload`, `tail`, `command`, `limit`): full `pterm`-first runtime control matching the built-in `pinokio` skill across all permitted non-image apps (ranks `ready -> running -> offline`, resolves executables via `pterm which`, probes endpoints `/openapi.json`, `/gradio_api/info`, `/api/tags`, `/api/v1/health`, inspects `pterm logs` on errors, searches registry read-only, checks Ollama GPU models, and queries AgentsView history).
   - `pinokio_discover_and_use` (`query`, `app`, `operation="discover"|"call"`, `path`, `method`, `payload`, `auto_launch`): end-to-end `pinokio` workflow — search installed non-image apps, launch if offline, discover live HTTP API + `pinokio_agent/skills/api/<app>/` clients, and optionally call an endpoint.
   - `system_admin` (`action="health"|"locks"|"unlock_dead"|"cleanup_preview"`, `apply`): inspect full disk/watchdog/Gemini/hardware health, audit `*.lock` files, safely release dead/stale `>4h` locks (`locks.drop_dead`, `apply=true`), or preview disk cleanup.
   - `git_review` (`action="status"|"diff"|"log"`, `target`, `limit`): read-only secret-redacted Git working tree inspection (never pushes).
   - `run_maintenance_script` (`script`, `args`): run allow-listed read/maintenance scripts (`autopilot.py`, `healthcheck.py`, `chanhome.py`, `guide.py`, `ceo.py`, `quota.py`, `check_yt_status.py`, `verify_posted.py`, `worst_videos.py`, `auto_optimize.py`, `organize_playlists_cz.py`, `playlist_directions.py`).

3. **Mandatory Triple-Verification Protocol (Never Skip)**
   Every code or config change must pass 3 independent checks before finishing:
   - **Pass 1 (Pre-Edit Read & Context):** Read target lines with `read_file`, search all callers with `project_search`, and verify scope.
   - **Pass 2 (Post-Edit Built-In Gate):** `edit_file` automatically creates a timestamped snapshot in `backups/edits/`, runs Python AST + `ruff` / JSON validation, and **auto-rolls back** if any syntax/lint/TODO defect appears.
   - **Pass 3 (Full Verification Gate):** Always run `run_check` with `check="full_verify"` (runs `ruff`, `guide.py`, and core `selftest.py` suites) AND check `git_review(action="status")` / `git_review(action="diff")` after your final edit. If any gate fails, fix or revert before reporting done.
