---
name: noter-project
description: "Use for noter factory engineering: full-access engineering, code editing, verification, log debugging, and fleet architecture skill for the noter multi-channel YouTube production factory via noter_toolkit.py (CLI, MCP, and OpenAPI HTTP plugin)."
---

# Noter Project & Development Skill

You have full read, search, edit, test, and process-orchestration access to the `noter` workspace through `noter_toolkit.py`.

## Hard Safety & Policy Boundaries
- **No Secrets:** Never inspect, read, print, or modify `client_secret*`, `token*`, `*.key*`, `creds_pool/`, `.portable_logins.json`, cookie files, `.pw-*` browser profiles, or `.lock` files.
- **No Local Heavy AI Models:** Never invoke local AI models, Ollama, Whisper-WebUI, ComfyUI or Pinokio. All AI is 100% free via Gemini Web Proxy (`:8771`), local Kokoro TTS, and free YouTube quotas.
- **No Destructive Git or Data Actions:** Never raw `git push` (only `python safe_push.py`), never add remotes, and never delete `videos*/` masters or `queue/` markdown series.

## Primary Tools (`noter_toolkit.py` — Live Nervous System)
Invoke tools directly via CLI (`python -X utf8 noter_toolkit.py call <tool> --args '<json>'`), over stdio MCP (`--mcp`), or via the HTTP server (`http://127.0.0.1:8772/mcp`).

1. **Research & Explore First**
   - Before modifying architecture or fixing non-trivial bugs, always run `project_search` + `read_file` across all callers.
   - `project_tree` (`subdir`, `glob_pat`, `limit`): list non-secret repository files.
   - `project_search` (`pattern`, `subdir`, `limit`): case-insensitive regex search across workspace.
   - `read_file` (`path`, `start_line`, `end_line`): bounded line reads of any non-secret workspace file.

2. **Omni Evolution & Autonomous R&D**
   - `omni_scout_projects` (`domain`, `limit`): search top GitHub open-source repositories and extract technical blueprints.
   - `omni_competitor_intel` (`channel_id`, `limit`): map viral competitor outliers on YouTube and deconstruct M1–M8 hook triggers.
   - `omni_self_evolve` (`apply_safe`): audit codebase, detect bottlenecks/gaps, and apply verified improvements with automatic 4-pass test gate and instant rollback.
   - `omni_develop_channel` (`channel_id`, `generate_ideas`): adapt competitor viral mechanics into channel doctrine and proposed topics.
   - `omni_continuous_loop` (`channel_filter`, `dry_run`, `async_mode`): end-to-end continuous iteration loop.

3. **System Administration & Maintenance**
   - `system_admin` (`action="health"|"locks"|"unlock_dead"|"cleanup_preview"`, `apply`): inspect disk/watchdog/hardware health, audit `*.lock` files, safely release dead/stale locks.
   - `git_review` (`action="status"|"diff"|"log"`, `target`, `limit`): read-only secret-redacted Git working tree inspection.
   - `run_maintenance_script` (`script`, `args`): run allow-listed maintenance scripts (`autopilot.py`, `healthcheck.py`, `chanhome.py`, `guide.py`, `selftest.py`).

4. **Mandatory Triple-Verification Protocol**
   Every code or config change must pass 3 independent checks:
   - **Pass 1 (Pre-Edit Read & Context):** Read target lines with `read_file`, search callers with `project_search`.
   - **Pass 2 (Post-Edit Gate):** Create timestamped snapshot in `backups/`, run AST + `ruff` validation, auto-rollback on defect.
   - **Pass 3 (Full Verification Gate):** Run `run_check` with `check="full_verify"` (`ruff`, `guide.py`, core `selftest.py`).
