# claude-skills-hub

**801 routed agent skills, 24 hubs and 13 standalone workflow commands. One folder, four agents: Claude Code, Codex, Gemini CLI and Antigravity.**

[![License: MIT](https://img.shields.io/github/license/kubaam/claude-skills-hub)](LICENSE)
[![Stars](https://img.shields.io/github/stars/kubaam/claude-skills-hub?style=flat)](https://github.com/kubaam/claude-skills-hub/stargazers)

Most skill collections dump hundreds of `SKILL.md` files into your agent. Every one of them costs context on every session, and the agent picks the wrong one half the time. This repo does it differently:

- **24 hubs route 801 skills; 13 additional workflow commands are available directly.** A hub's `SKILL.md` is a short routing table; the agent opens a module (`SKILL.md`, a family index, or `GUIDE.md`) only when the task needs it. You load hub descriptions and the standalone commands, not every routed module.
- **One router.** `auto-router` maps a task to 1–3 hubs, and a generated `INDEX.md` lists every module with a one-line "use for".
- **One tree, every agent.** `link_platforms.py` points Claude Code, Codex (`~/.agents/skills`), Gemini CLI and Antigravity at the same folder: junctions on Windows, symlinks on macOS/Linux. Edit a skill once, every agent sees it.

## Install

### As Claude Code plugins

Every hub and standalone workflow command is its own plugin; `skills-hub-all` installs all 37 entries.

```
/plugin marketplace add kubaam/claude-skills-hub
/plugin install skills-hub-all@claude-skills-hub
```

Or pick hubs: `/plugin install engineering-discipline@claude-skills-hub`, `/plugin install video-master-studio@claude-skills-hub`, … (plugin name = hub name in the table below).

### As one shared folder (Claude Code, Codex, Gemini CLI, Antigravity)

```bash
git clone https://github.com/kubaam/claude-skills-hub ~/.claude/skills
python ~/.claude/skills/auto-router/scripts/link_platforms.py
```

Already have `~/.claude/skills`? Clone elsewhere and copy the hubs you want. Check links any time:

```bash
python ~/.claude/skills/auto-router/scripts/link_platforms.py --check
```

After adding or editing a skill, rebuild the index (PowerShell 7, any OS):

```bash
pwsh -NoProfile -File ~/.claude/skills/auto-router/scripts/build-index.ps1
```

## What's inside

| Hub | Modules | Use for |
|---|---:|---|
| `engineering-discipline` | 349 | Minimal diffs, TDD, debugging, review, architecture, security, performance |
| `video-master-studio` | 219 + 3 engines | Video and animation: Blender, Three.js, Remotion, Manim, FFmpeg; YouTube hooks, retention, packaging |
| `design-visuals` | 53 | Web UI, design systems, brand, diagrams, slide decks |
| `dev-workflows` | 45 | Scaffold, deploy, webhooks/APIs/MCP, incidents, Playwright QA, Streamlit |
| `seo` | 33 | Technical SEO, Core Web Vitals, schema, GEO/AI citability, backlinks |
| `game-security` | 31 | Anti-cheat, anti-tamper, binary analysis, kernel telemetry (defensive research) |
| `agy-toolkit` | 19 | Configure Claude Code / Antigravity: skills, hooks, MCP, plugins; find new skills |
| `research-understanding` | 15 | Codebase tours, doc-to-markdown, web recon, social platform reading |
| `instagram` | 13 | Reels, carousels, captions, profile audits, outliers |
| `systems-engineering` | 10 | C/C++/Rust, Win32/NT, SIMD, lock-free, WinDbg/GDB, profiling |
| `noter` | 6 | Author's YouTube factory (example of a project hub) |
| `gemini` | 4 | Google Gemini API code |
| `cli-tools` | 1 | Pick the right CLI: ffmpeg, yt-dlp, pandoc, ast-grep, duckdb… |
| `humanizer` | 2 | Rewrite prose without AI tells (CZ + EN) |
| `auto-router`, `block-pipeline`, `delegate`, `graphify`, `secure-release`, `ship-it`, `task-observer`, `token-stack`, `game-modding-engine`, `unity-csharp-scripting` | — | Playbooks and single-purpose skills |

Full list: [`INDEX.md`](auto-router/INDEX.md). Each hub's `MODULES.md` names every module and where it came from.

### Workflow commands

The marketplace also exposes 13 standalone skills. Install them individually (for example, `/plugin install bug-hunt@claude-skills-hub`) or get all of them with `skills-hub-all`. These sit alongside the 24 routing hubs, not inside their module count.

| Use for | Skills |
|---|---|
| Build and explain | [`new-app`](new-app/SKILL.md), [`explain-repo`](explain-repo/SKILL.md), [`own-mcp`](own-mcp/SKILL.md) |
| Debug and ship | [`bug-hunt`](bug-hunt/SKILL.md), [`ship-check`](ship-check/SKILL.md), [`night-shift`](night-shift/SKILL.md) |
| Product and marketing | [`landing`](landing/SKILL.md), [`remake`](remake/SKILL.md), [`get-paid`](get-paid/SKILL.md), [`promo-video`](promo-video/SKILL.md) |
| Response refinement | [`rescue`](rescue/SKILL.md), [`reveal`](reveal/SKILL.md), [`trim`](trim/SKILL.md) |

## How a hub works

```
engineering-discipline/
├── SKILL.md        # ~30-line routing table: task → best module + alternates
├── MODULES.md      # every module, with source
└── modules/
    ├── diagnosing-bugs/SKILL.md
    ├── grilling/GUIDE.md
    └── … 343 more
```

The agent loads the hub description at startup, reads `SKILL.md` when the task matches, then opens exactly one module. Merging rule used here: exact duplicates are collapsed into one module; near-duplicates stay as alternates in the routing table.

## Licenses

Original routing, hubs and scripts: MIT (see [`LICENSE`](LICENSE)). Many modules are collected from open-source skill repos and keep their own license files and terms; see [`NOTICE.md`](NOTICE.md). If you own a module and want it credited differently or removed, open an issue.

## Contributing

PRs welcome: new modules go into the hub that fits, with a one-line `description:` starting "Use for …". Before opening the PR run `build-index.ps1 -Check`, and after adding a hub run `python auto-router/scripts/build_marketplace.py` to regenerate the plugin list.
