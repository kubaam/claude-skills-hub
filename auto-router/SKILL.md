---
name: auto-router
description: "Use for router over all skills and modules (Claude Code + Antigravity). Use at the start of every task to pick 1-3 skills from the lane table or INDEX.md; also after adding or editing a skill."
---

# auto-router

Shared tree: `~/.claude/skills` (Claude Code) = `~/.gemini/config/skills` (junction). Edit under `~/.claude/skills`.

## Procedure (silent)

1. Classify request into lanes below. Multi-step playbook → load it.
2. Else load hub `SKILL.md` + module from its table. Lane unclear → grep `INDEX.md`.
3. Always-on: `engineering-discipline`, `delegate`, `task-observer`.
4. Always invoke matching specialized subagents (parallel when independent), MCP connectors, and `cli-tools` whenever they fit the task.
5. Never ask user which skill; never narrate.

## Lanes

| Signal | Load |
|---|---|
| Feature/refactor/bug/review | `engineering-discipline` (+`ship-it` if end-to-end) |
| Bug/test/crash/deploy/QA | `dev-workflows` |
| PRD/arch/epics/ship/retro | `big-projects` |
| Native/debugger/SIMD/Win32/CI | `systems-engineering` |
| Anti-cheat/RE/kernel/exploit | `game-security` |
| BeamNG/JBeam | `game-modding-engine` (+`kinetic-modding`) |
| Vehicle thermo/powertrain | `kinetic-modding` |
| Web intel/recon/forensics | `research-understanding` (`modules/deep-recon-intel`) |
| Spec→prod autonomous | `omni-auto` |
| Stocks/crypto/backtest | `trading` |
| UI/design/diagram/slides | `design-visuals` |
| Streamlit | `dev-workflows` (`modules/developing-with-streamlit`) |
| Copy/marketing/video/ffmpeg/animation | `video-master-studio` (`modules/humanizer`, `modules/copywriting`, `engines/*`) |
| SEO/schema/CWV | `seo` |
| YouTube / hooks / retention / packaging | `video-master-studio` (`modules/creator-pipeline`, `modules/yt-*`) |
| YT factory / refill content / fill the runway / /factory-run | `video-master-studio` + `factory-run` (`uzvicneplsnotere\.agents\skills\factory-run\SKILL.md`) |
| Instagram | `instagram` or `video-master-studio` |
| Noter factory (code, live, YT edits, virality, audio) | `noter` |
| Codebase/diff/research | `research-understanding` |
| Large repo/graphify-out | `graphify` |
| PDF/Office/HTML/audio | `research-understanding`→`markitdown` |
| Video series/Remotion/Blender/3D | `video-master-studio` (`modules/code-video-series`, `modules/remotion`, `engines/*`) |
| Social content read | `research-understanding` (`modules/agent-reach`) |
| Gemini API | `gemini` |
| Cross-app bridge / handoff / peer review | `agy-toolkit` (`modules/agy-bridge`) + `agy-bridge` MCP |
| Config/skill/hooks | `agy-toolkit` |
| Security audit pre-release | `secure-release` |
| Missing capability | `agy-toolkit` (`modules/find-skills`) |

## Playbooks

`omni-auto`: recon→arch→TDD→loop→fuzz→audit→canary. `ship-it`: plan→TDD→debug→verify→review→commit. `research-understanding/modules/deep-recon-intel`: discover→scrape→AST→verify→dossier. `kinetic-modding`: thermo→JBeam→Lua→dedupe→diagnostics. `video-master-studio`: research→viral-score→script→VO-align→stills→render→-14LUFS→QA→viral-gate→critic. `secure-release`: threat→review→deps→harden→report.

## Maintenance

After skill edits: `pwsh -NoProfile -File ~/.claude/skills/auto-router/scripts/build-index.ps1` (PowerShell 7, any OS) (regenerates `INDEX.md`, validates). `-Check` validates only. New skill: `~/.claude/skills/<name>/SKILL.md`, name=folder. Commit in repo.
Cross-platform links (Claude Code, Antigravity, Gemini CLI, Codex via `~/.agents/skills`; junctions on Windows, symlinks on macOS/Linux): `python ~/.claude/skills/auto-router/scripts/link_platforms.py` after adding, moving or merging a skill; `--check` only reports.
Plugins: `python ~/.claude/skills/auto-router/scripts/build_marketplace.py` regenerates `.claude-plugin/marketplace.json` (one plugin per hub + `skills-hub-all`); `--check` fails when stale.
