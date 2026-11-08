---
name: auto-router
description: "Master router over every installed skill and hub module (Claude Code + Antigravity share one tree). Auto-use at the start of EVERY task, before the first tool call: classify the request, pick the 1-3 best skills/modules from INDEX.md or a playbook, load them, then execute without asking. Also use when the user asks which skill fits, wants skills combined, or adds/changes a skill (re-run scripts/build-index.ps1)."
---

# auto-router

One shared tree: `~/.claude/skills` (Claude Code) = `~/.gemini/config/skills` (Antigravity, junction). `~/.agents/skills/*` are junctions into it. Edit only under `~/.claude/skills`.

## Procedure (every task, silent)

1. Classify the request into one or more lanes from the table below.
2. Multi-step goal matching a playbook -> load the playbook skill; it chains the rest.
3. Otherwise load the lane's hub `SKILL.md`, then exactly the module its table names as best pick. Alternates only when the best pick does not fit.
4. Lane unclear -> grep `INDEX.md` (this folder) for the domain nouns; it lists every skill and module with its description.
5. Always-on layers, no loading needed: `engineering-discipline` baseline rules for code, `delegate` for bulk reading, `task-observer` for lessons.
6. Never ask the user which skill to use; never narrate picks. Platform skills/plugins (science, data-agent-kit, gemini-api) are routed by their own descriptions.

## Lanes

| Signal in request | Load |
|---|---|
| Feature, refactor, bugfix, review, "is it done" | `engineering-discipline` (+ `ship-it` playbook if end-to-end) |
| Bug, failing test, crash, deploy, webhook, Playwright QA | `dev-workflows` |
| Product plan, PRD, architecture, epics, QA pass, ship, retro, token saving | `big-projects` |
| Native code, debugger, profiling, SIMD, Win32, CI | `systems-engineering` |
| Anti-cheat, RE, kernel, DMA, exploit, packets, game engine internals | `game-security` |
| BeamNG, JBeam, vehicle mod | `game-modding-engine` (+ `kinetic-modding` for thermodynamics/powertrain) |
| Vehicle thermodynamics, EA211 powertrain, BeamNG JBeam, vehicle physics | `kinetic-modding` |
| Live web intel, deep recon, code forensics, zero-hallucination fact check | `deep-recon-intel` |
| Autonomous mission-critical delivery from spec to prod | `omni-auto` playbook |
| Stocks, crypto, backtest, screener, sizing, journal | `trading` |
| UI build/polish, design system, diagram, slides, image gen | `design-visuals` |
| Streamlit app | `developing-with-streamlit` |
| Copy, marketing, humanize, emails, ads, video generation, ffmpeg | `writing-video` |
| SEO audit, schema, CWV, GEO | `seo` |
| YouTube anything | `yt-*` skills or `creator-pipeline` playbook |
| Instagram anything | `instagram` or `creator-pipeline` playbook |
| Explain codebase/diff, last-30-days research, jobs/CV | `research-understanding` |
| Repo with `graphify-out/`, or large repo questions / token saving | `graphify` (build once: `/graphify .`, then `graphify query`) |
| Any PDF/Office/HTML/EPUB/audio input | `research-understanding` -> `markitdown` |
| Video series, faceless/explainer video, Remotion | `writing-video` -> `code-video-series` / `remotion` |
| Read Twitter/Reddit/YouTube/Bilibili/XHS/LinkedIn content | `agent-reach` |
| Gemini API code | `gemini` (+ platform `gemini-api-dev`) |
| Antigravity / Claude Code config, new skill, hooks, plugins | `agy-toolkit` (+ `auto-router` maintenance below) |
| Security audit of own code before release | `secure-release` playbook |
| Missing capability | `find-skills` |

## Playbooks (composite skills built from the above)

| Playbook | Chain |
|---|---|
| `omni-auto` | recon -> architecture -> TDD harness -> deterministic loop -> fuzz/fault injection -> zero-trust audit -> canary deploy & telemetry |
| `ship-it` | clarify -> plan -> TDD implement -> debug -> verify -> review + security -> commit/deploy |
| `deep-recon-intel` | surface discovery -> live network scrape -> AST forensics -> multi-source verify -> intelligence dossier |
| `kinetic-modding` | thermodynamics/kinematics -> JBeam structure/powertrain -> 2000Hz VL/GE Lua -> conflict deduplication -> log diagnostics |
| `creator-pipeline` | niche research -> script -> package -> SEO -> chapters -> shorts/reels -> captions -> replies |
| `secure-release` | threat model -> code security review -> deps/supply chain -> hardening -> verification report |

## Maintenance

- After adding, renaming or editing any skill description: `powershell -NoProfile -File ~/.claude/skills/auto-router/scripts/build-index.ps1` (regenerates `INDEX.md`, validates frontmatter, name = folder, description <= 1024 chars, no broken encoding). `-Check` validates without writing.
- New skill: folder `~/.claude/skills/<name>/SKILL.md`, `name` equal to folder, description = what + "Use when / Auto-use for" triggers. Prefer adding a module to an existing hub over a new top-level skill.
- Commit the change in the `~/.claude/skills` git repo (atomic, imperative).
