---
name: agy-bridge
description: "Use for cross-app delegation, shared blackboard context, cross-family peer review, conversation management, and health checks between Claude Code and Antigravity via agy-bridge MCP."
---

# agy-bridge: Claude Code <-> Antigravity Bridge

`antigravity-switcher.exe mcp` exposes the shared `agy-bridge` MCP server to both Claude Code (`AGY_BRIDGE_ORIGIN=claude`) and Antigravity (`AGY_BRIDGE_ORIGIN=antigravity`), backed by the local switcher proxy (`127.0.0.1:1831`) and shared blackboard (`~/.agy-bridge/`).

## Tools & When to Use

| Tool | Purpose |
|---|---|
| `bridge_doctor` | Inspect live health across both apps: proxy (`:1831`), FreeLLMAPI (`:3001`), Hub RPC, Claude CLI, MCP config parity, synced agents/skills, blackboard/handoff counts. |
| `switcher_status` | Live 4-account Google pool quotas (`gemini_5h`, `argon_weekly`, `claude_weekly`), active email, and IDE status. |
| `switcher_switch_account` | Switch active Google account and hot-swap running Antigravity IDE instances. |
| `list_models` | List every reachable model across Antigravity pool and competitor providers (`openai/*`, `xai/*`, `deepseek/*`, etc.). |
| `ask_model` | One-shot model query without spawning a full tool-using agent. |
| `smart_delegate` | Auto-pick best model/app for a complexity tier (`trivial`..`orchestrator`) and live pool quotas. |
| `claude_agent` / `antigravity_agent` | Spawn a full headless Claude Code agent or Antigravity IDE conversation registered in the shared list. |
| `list_agents` / `agent_output` / `agent_send` / `agent_stop` | Track, inspect, message, or stop delegated agents from either app. |
| `cross_handoff` | Package git status/diff, shared blackboard entries, and transcript excerpt into `~/.agy-bridge/handoffs/` and launch the peer app. |
| `shared_context` | Read/write/append/delete keys in the shared `~/.agy-bridge/context.json` blackboard (`list`, `get`, `set`, `append`, `delete`). |
| `peer_review` | Run an independent cross-family senior review of current `git diff` and/or files (Antigravity -> Claude Opus/Sonnet; Claude -> Gemini 4 Neon/Argon). |
| `antigravity_conversations` | List, inspect, create, pin/star/archive, delete, or read transcripts of Antigravity IDE conversations. |

## Maintenance

- Rebuild & re-register after edits in `c:\Users\jakub\Desktop\New folder (2)`:
  `go test ./... && go build -o antigravity-switcher.exe . && .\antigravity-switcher.exe bridge-install`
- Sync shared MCP configs & 72 Antigravity agents:
  `node ~/.claude/skills/token-stack/scripts/sync.js`
