---
name: tweakcc
description: Customize and patch Claude Code CLI settings, prompts, themes, thinking verbs, and MCP configurations.
---

# tweakcc: Claude Code Customization & Binary Patching

`tweakcc` is a CLI tool and patching framework that customizes and upgrades Claude Code across both npm and native Bun binary installations.

## CLI Commands & Quick Reference

```bash
# Non-interactive apply all saved/default customizations:
tweakcc --apply -y

# Apply specific patches by ID:
tweakcc --apply -y --patches "mcp-non-blocking,agents-md,session-memory,opusplan1m,context-limit"

# Restore Claude Code to original unpatched state:
tweakcc --restore

# List all available patches and IDs:
tweakcc --list-patches

# List available system prompts for a CC version:
tweakcc --list-system-prompts [version]

# Unpack JavaScript modules from native Claude Code binary:
tweakcc unpack <output-js-path> [binary-path]

# Repack modified JavaScript back into native Claude Code binary:
tweakcc repack <input-js-path> [binary-path]

# Apply an ad-hoc custom script patch:
tweakcc adhoc-patch --script <path-or-url>
```

---

## High-Value Patches & Capabilities

| Patch ID | Name | Description |
| :--- | :--- | :--- |
| `mcp-non-blocking` | MCP Non-Blocking Startup | Connects to configured MCP servers asynchronously in parallel batches, reducing Claude Code startup time by ~50%. |
| `opusplan1m` | Opus Plan 1M Alias | Enables the `opusplan[1m]` model alias: uses Opus for plan generation and Sonnet 1M context for build execution. |
| `agents-md` | AGENTS.md Support | Adds native parsing and injection for `AGENTS.md` (and related configuration formats) alongside `CLAUDE.md`. |
| `session-memory` | Session Memory | Unlocks automated session memory extraction and past session context search. |
| `remember-skill` | `/remember` Skill | Registers the `/remember` command to review session memories and update local instructions. |
| `context-limit` | Context Limit Override | Allows overriding the 200K token context limit via the `CLAUDE_CODE_CONTEXT_LIMIT` environment variable. |
| `allow-custom-agent-models` | Custom Agent Models | Permits arbitrary model strings (e.g. `gemini-2.5-flash`, `deepseek-chat`) in custom agent frontmatter. |
| `increase-file-read-limit` | File Read Limit Increase | Raises the maximum token read threshold per file read operation. |
| `statusline-update-throttle` | Statusline Throttling | Fixes statusline queue contention and pacing under heavy output streams. |
| `auto-accept-plan-mode` | Auto-Accept Plan Mode | Automatically accepts generated plans without requiring interactive confirmation prompts. |

---

## Environment Variables

- `CLAUDE_CODE_CONTEXT_LIMIT`: Set integer token limit (e.g. `500000`) when `context-limit` patch is active.
- `TWEAKCC_SESSION_COLOR`: Custom hex or ANSI color for the prompt bar.
- `TWEAKCC_AUTO_ACCEPT_PLAN`: Set to `1` to auto-accept plans conditionally when `auto-accept-plan-env` is active.

---

## Backup & Recovery

`tweakcc` automatically maintains backups before modifying target modules or native binaries:
- To revert all patches and return to clean stock Claude Code: `tweakcc --restore`
