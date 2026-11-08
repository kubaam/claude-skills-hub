---
name: "task-observer"
core_max_lines: 678
version: "3.8.0"
description: "Capture lessons, corrections and repeated friction during work and persist them to CLAUDE.md or skill rules. Always-on background layer; use when the user corrects you or a non-obvious lesson appears."
license: CC-BY-4.0
disable-model-invocation: true
metadata:
  author: Eoghan Henn and contributors
  source: github.com/rebelytics/one-skill-to-rule-them-all
---

# Task Observer — Continuous Skill Discovery

Capture lessons, corrections and friction during work; persist to CLAUDE.md or skill rules. Always-on background layer. Detailed reference: `REFERENCE.md` beside this file.

Workspace = `[workspace folder]`, one stable absolute path (e.g. `~/.claude/projects/<id>/`, NOT cwd or ephemeral worktree). Observation log: `[workspace]/skill-observations/observation-log/`, one `.md` file per observation, resolved entries in `archive/`.

## Reference Files

Load on demand: `weekly-review` (review triggers), `skill-authoring` (writing SKILL.md), `observation-log` (setup/archival), `signals` (what to log), `environments` (activation/no-filesystem), `migration` (legacy log), `starter-principles` (reconciliation due).

## Session Start

1. Probe `skill-observations/`, create workspace if first run. Run `bash scripts/session-start-scan.sh "[PATH]"` (frontmatter only).
2. Check `last-review-date.txt`: if ≥7 days + open observations → offer review (interactive).
3. Check CLAUDE.md activation, resolve scanned skills, reconcile `skill-updates/`.

## When to Observe

Active for entire session: execution, feedback, review discussion, methodology talk. Inactive only for casual conversation and tool-free questions.

## What to Log

**New skill**: reusable workflow. **Improve**: rule violation (enforcement issue), missing rule, better workflow. **Simplify**: irrelevant section, contradictory/failing rules. **Don't**: one-offs, duplicates, tool bugs, proprietary-dependent.

**Before write**: check restatement, validate target, check siblings (record in `siblings_checked:`), log own violations. Second violation → structural barrier, not rewording.

## How to Log

Write observation within same or next turn without interrupting work.

**Enforcement checkpoints**:
1. After 3rd, 6th, 9th todo complete: write pending observations OR append `no observations` to `checkpoints.log`.
2. Deliverable-event flush: when unit of work declared complete to human.
3. Failed external write: on permission denial, stream closed, harness interrupt.

**Failed write**: transient error → one retry. Permission/classifier denial → tell user, carry in report-back mode.

**Id derivation**: `NNNN-slug.md`, id = max(active, archive, .id-floor) + 1. Helper: `bash scripts/new-observation.sh --body <file> <slug> "[ABSOLUTE PATH]"`. See `REFERENCE.md` for full command.

**File format**: YAML frontmatter + Issue/Improvement/Principle body. Always write `status: open` and non-empty `siblings_checked:` at creation.

Required fields: `id`, `title`, `status` (open/actioned/declined/superseded/parked), `type` (open-source/internal), `skill` (list), `proposes_skill` (list), `target_file` (list), `siblings_checked` (mandatory), `area`, `date`, `session_context`. When parked: `parked_until` (mandatory). When resolved: `resolved`, `resolution`. Optional: `reference`, `commands_verified`.

Double-quote prose values and list entries with colons. `parked` = decided but blocked, stays in queue, never archives. Open-source: Principle must be fully generalized.

**Change existing**: re-read file, edit only changed frontmatter fields.

## Surfacing and Acting

**Default**: log-and-defer. Surface at end of session as grouped summary. State logged for next review, stop. Surface earlier only when: observation needs user input, skill producing wrong output, or observations cluster on one skill.

**Log-and-defer**: observation is sole carrier. Applying insight to current work ≠ acting on observation. Writing rule anywhere skill/harness loads = acting. Harness skill-save control installs copy, possibly over staged work.

**Self-check before surfacing**: each follows Issue/Improvement/Principle, typed, carries `status:` and `siblings_checked:`.

## Acting on Observations

Act only when: (1) comprehensive review; (2) explicit user request naming the artefact; (3) in-session correction of wrong output. Otherwise log, don't act.

**Explicit request**: names artefact ("update X skill", "act on #N"), not behavior ("from now on", "always do Y"). Outcome-only → log.

**Before acting**: check `skill-updates/PENDING.md` and today's folder. Read full observation body before resolving. Small additive changes → stage and hand to user. Substantial → load `references/skill-authoring.md`.

**Set status same turn**: update to `actioned`, `resolved: DATE`, `resolution: what done`. Partial act → carrier pattern (mark actioned, log remainder).

---

Task Observer: Eoghan Henn and contributors | CC BY 4.0
