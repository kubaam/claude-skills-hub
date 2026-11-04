---
name: dev-workflows
description: "Delivery: scaffold projects, deploy and verify, wire webhooks/APIs/MCP, incident response, causal bug tracing, systematic debugging, screenshot-vs-reference QA, Playwright web testing. Auto-use for any bug, test failure, deploy or web QA. Read SKILL.md table."
---

# dev-workflows

Read `modules/<module>/SKILL.md` for the matching task.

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
