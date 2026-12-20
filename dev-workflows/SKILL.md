---
name: dev-workflows
description: "Delivery: scaffold, deploy, webhooks/APIs/MCP, incidents, systematic debugging, screenshot QA, Playwright testing. Use for bugs, failing tests, deploys, web QA."
---

# dev-workflows

Names below are module folders: open `modules/<name>/SKILL.md`, or `modules/<name>/GUIDE.md` when it has no `SKILL.md`. Families (start here): `browser-qa`, `cloud-infra`, `data-pipelines`, `observability`.

Read `modules/<module>/SKILL.md` (or `GUIDE.md`) for the matching task.

| Module | Use for |
|---|---|
| `always-complete` | Enforce 100% complete, fully implemented code and files without placeholders or ellipses |
| `deploy` | One-command deployment — detect stack, build, ship, verify, report URL |
| `incident` | Production incident response — triage, diagnose, fix, restore, document |
| `scaffold` | Generate complete runnable projects from a description — API, CLI, MCP server, full-stack app |
| `trace` | Evidence-driven tracing lane that orchestrates competing tracer hypotheses in Claude built-in team mode |
| `trace/systematic-debugging` | Any bug/test failure: 4-phase root-cause process before any fix (+ root-cause-tracing, defense-in-depth) |
| `webapp-testing` | Test local web apps with Playwright: screenshots, console logs, UI flows (`scripts/with_server.py`) |
| `visual-verdict` | Structured visual QA verdict for screenshot-to-reference comparisons |
| `wire` | Connect any two services — webhooks, MCP tools, API adapters, data pipelines |

All modules (full list): `MODULES.md`.
