---
name: token-stack
description: Use when output, files or searches could be large, or when choosing how to read code, run commands or answer tersely. Decides which token-saving tool owns each job (RTK, context-mode, headroom, token-savior, code-review-graph, serena, token-optimizer, caveman) in Claude Code and Antigravity.
---

# Token stack: one owner per job

Keep the same speed: pick the owner below, don't chain two tools on the same output.

| Job | Owner | Rule |
|---|---|---|
| Shell output | RTK hook (auto) | Run commands normally, batch related ones. `rtk bypass <cmd>` only if output is empty/garbled. `rtk gain` = savings. |
| Logs, test/build output, big JSON/CSV, web pages (>20 lines to scan) | context-mode `ctx_execute` / `ctx_batch` | Code prints only the answer. Large file: `file` param. Rest later via `ctx_search`. |
| Read/edit code by symbol | serena (`mcp__serena__*`: `get_symbols_overview`, `find_symbol`, `find_referencing_symbols`, `replace_symbol_body`, `insert_after_symbol`) | Default for code. `serena-hooks` (auto) activate project and deny >2 plain reads in a row. |
| Cross-file call chains, dead code, hotspots | token-savior | Only where serena has no tool. |
| Blast radius, tests for X, what a diff touches, architecture | code-review-graph (`get_impact_radius_tool`, `query_graph_tool`, `detect_changes_tool`) | Graph auto-builds at session start in git repos. |
| Re-reading same file/diff across turns | token-optimizer `smart_*` tools | Cache hits instead of fresh reads. Its hooks are NOT installed on purpose. |
| Big MCP/tool result already in hand | headroom `headroom_compress` / `headroom_retrieve` | |
| Wide multi-file search | code-review-graph / serena `find_symbol` / Grep with tight globs | No subagents unless the user asks. |
| Long command runs (tests, builds) | context-mode `ctx_execute` printing only failures | |
| Bulk reading/drafting >300 lines | `delegate` skill (cheap-llm / FreeLLMAPI) | No secrets to workers. |
| Answer wording | caveman + ponytail (auto) | Answer first, no fluff, exact code/paths/errors. |

## Quality floor (savings never cost correctness)
Compression saves on *transport*, never on *thinking*. Reasoning depth stays at `effort: high`; caveman/ponytail change wording only.
- Code you will edit, debug or review: read the exact current source (serena symbol body or plain Read with offset/limit). Never edit from a summary, digest, `smart_read` excerpt or graph output.
- Errors and failing tests: keep the full decisive error text and stack frame. If RTK/context-mode/headroom dropped it, rerun with `rtk bypass <cmd>` or `ctx_search` / `headroom_retrieve` before concluding.
- Truncated output (MCP 15k / Bash 20k caps) is a partial view, not an answer: narrow the query instead of guessing.
- Security, money, data migrations, concurrency: verify in source and run the test, even if it costs tokens.
- A compressed result looks contradictory, empty or too clean → treat it as unverified and fetch the raw data once.
- Brevity never drops: negations, numbers, units, exact commands/paths, risks the user must know, or what was not verified.

## Hard rules
- Don't re-read unchanged files. Skip files >100KB unless needed; use offset/limit.
- Caps: MAX_MCP_OUTPUT_TOKENS=15000, BASH_MAX_OUTPUT_LENGTH=20000.
- Text search (strings, env names, config keys) → Grep, not the graph.
- Reports: `ccusage daily`, `rtk gain`, `/cco`, `ctx_stats`.

## Maintenance
`scripts/sync.js` runs via `maintenance.sh` (at most daily, on `SessionStart` in Claude Code & Antigravity): repoints Antigravity's `~/.gemini/config/mcp_config.json` to the newest `context-mode`, `claude-mem` (`mcp-search`), and `@ooples/token-optimizer-mcp` JS entrypoint, and verifies `uv` tool venvs (not just `.exe` trampolines). `maintenance.sh` upgrades `uv` tools individually and skips any tool whose MCP process is running on Windows so locked binaries never wipe venvs.

## Shared Hooks (Claude Code + Antigravity)
- Antigravity plugin `~/.gemini/config/plugins/token-stack/` wraps `scripts/agy-hook.mjs` + `block-pipeline/scripts/stop-continue.js`:
  - `SessionStart`: `freellmapi-watchdog.js`, `maintenance.sh`, `project_sync.py`, `code-review-graph build`, `caveman` + ponytail ruleset, `context-mode` resume hint, `serena-hooks activate`.
  - `PreInvocation`: per-turn deduped `/caveman` toggles + `social_reach.py` URL prefetch.
  - `PreToolUse`: `cco` `read-cache.js` (skip duplicate reads + structural digest), `context-mode` `BeforeTool` (block >16KB unbounded reads & raw curl/wget), `serena-hooks remind`.
  - `PostToolUse`: `read-cache.js` invalidation, `code-review-graph hook-update`, `serena-hooks reset`, `context-mode` `AfterTool` journaling.
  - `Stop`: `block-pipeline` (`stop-continue.js --antigravity`) + `project_sync.py`.

## Known pitfalls (audit 2026-11-17)
- claude-mem observer uses FreeLLMAPI (`openai-compatible`, `http://127.0.0.1:3001/v1`, model `auto`, key = `unified_api_key` from `~/freellmapi/server/data/freeapi.db`). No local models. Gemini had an empty key, so nothing was saved before.
- cco prompt-coach muted via `~/.claude-context-optimizer/config.json` `quiet: true` and subagent policy disabled via `orchestrate: false` (matched `CLAUDE.md` no-subagents rule).
- code-review-graph: only `crg-autobuild.sh` / `agy-hook.mjs` builds at SessionStart; its own `status` hook removed (printed noise). PostToolUse `hook-update` keeps graph fresh.
- serena: user-scope MCP with `--project-from-cwd`; plugin version disabled (started without a project, never used).
- gitlab plugin disabled (no auth, never used).
- Windows `uv tool upgrade --all` fails & leaves half-uninstalled venvs if running MCPs lock `.exe`/`.pyd` files; always upgrade idle tools one by one with `UV_LINK_MODE=copy`.
