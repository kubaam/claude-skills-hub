---
name: secure-release
description: "Use for pre-release security playbook: threat model, code review, dependency audit, hardening, report. Use before shipping code that touches input, auth, files, network, secrets or payments."
---

# secure-release

Defensive review of the user's own code before release. Fix what is found, re-verify, report. Paths relative to `~/.claude/skills/`.

## 1. Threat model (15 min max)

- List entry points (CLI args, HTTP routes, IPC, files read, env, deserialization, plugins/mods), assets (secrets, money, user data), trust boundaries.
- Rank by impact x reachability. Output a short table in the report.

## 2. Code review against the model

- `engineering-discipline/modules/security-review` (checklist) + `engineering-discipline/modules/security-and-hardening` (fix patterns).
- Framework-specific: `django-security`, `springboot-security` in the same bundle.
- Native code / memory safety: `game-security/modules/vulnerability-research` and rules `game-security/rules/15-vulnerability-research-and-memory-safety.md`.
- Game client/server: `game-security/modules/game-server-security` (authority, RPC validation), `game-security/modules/anti-cheat` (integrity design).
- Network protocol code: `game-security/modules/packet-network-analysis`.

## 3. Dependencies and supply chain

- Run the ecosystem auditor that exists in the repo: `npm audit --omit=dev`, `pip-audit`, `cargo audit`, `dotnet list package --vulnerable`, `govulncheck ./...`. Missing tool -> install into the project env, not globally.
- MCP servers / agent tools: `engineering-discipline/modules/mcp-dependency-review`.
- Build/sign/update pipeline: `game-security/modules/game-supply-chain-security`; CI hardening: `systems-engineering/modules/automated-ci-cd`.
- Secrets: grep history and tree for keys (`git log -p | Select-String` for key patterns, or `gitleaks detect` if installed).

## 4. Fix

- Fix every High/Critical in code, smallest correct diff, with a regression test per fix (`engineering-discipline/modules/test-driven-development`).
- Medium/Low: fix if cheap, else list with rationale.

## 5. Verify and report

- Re-run tests, auditors and any PoC input from step 2; all green.
- Report: threat table, findings (severity, file:line, fix commit), residual risks, commands run with results. Commit fixes atomically.
