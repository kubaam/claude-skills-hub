---
name: ship-it
description: "The one build-to-ship playbook: clarify, plan, TDD, debug, verify, review + security, commit/deploy; mission-critical mode adds recon, fuzzing, hardening and canary. Use when a feature, app or fix must be finished and tested, not for one-line edits."
---

# ship-it

Mission-critical spec-to-production work (recon→arch→TDD→loop→fuzz→audit→canary): also open `ship-it/modules/omni-auto/SKILL.md` and add its fuzz, audit and canary steps to the flow below.

Runs a coding goal from request to verified commit. Each step names the module to read; read it only when the step applies. Paths are relative to `~/.claude/skills/`.

## 0. Size the task

- One file, obvious change -> skip to step 3 with `big-projects/modules/surgical-patch`.
- Multi-file or unclear -> full chain.

## 1. Clarify (only if requirements are genuinely ambiguous)

- `engineering-discipline/modules/brainstorming`. Ask at most the decisions that are the user's; infer the rest from the repo.

## 2. Plan

- `engineering-discipline/modules/writing-plans`: steps, touched files, risks, verification commands. Product-scale work -> `big-projects/modules/autoplan`.
- Read existing code paths before planning; never plan against guessed APIs.

## 3. Implement test-first

- `engineering-discipline/modules/test-driven-development`: failing test -> minimal code -> green -> refactor.
- Baseline style: `engineering-discipline/modules/karpathy-guidelines`; language specifics: `engineering-discipline/modules/<lang>-patterns`.
- No placeholders: `dev-workflows/modules/always-complete`.
- Independent sub-tasks -> parallel subagents (`engineering-discipline/modules/subagent-driven-development`).

## 4. Debug failures

- `dev-workflows/modules/trace/systematic-debugging`: reproduce, root cause, then fix. Native crashes -> `systems-engineering/modules/advanced-debugging`.

## 5. Verify

- `engineering-discipline/modules/verification-before-completion`: run typecheck, lint, full tests, the actual program. Web UI -> `dev-workflows/modules/webapp-testing` + `dev-workflows/modules/visual-verdict`.

## 6. Review

- `engineering-discipline/modules/code-review` on the diff, then `engineering-discipline/modules/security-and-hardening` for anything touching input, auth, files, network, secrets. Bloat pass: `engineering-discipline/modules/ponytail`.

## 7. Ship

- Commit atomically (imperative message, why). Deploy only if the project has a deploy path or the user asked: `dev-workflows/modules/deploy`, then verify the live URL.

## Exit criteria

All verification commands green with output shown, diff reviewed, committed. Report: what changed, files, commands run with results, anything left for the user to decide.
