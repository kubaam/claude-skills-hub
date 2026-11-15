---
name: block-pipeline
description: Use for any multi-step change (rename + migration, audit + UI fix, refactors, features with 2+ parts). Runs work as blocks, each with its own test and commit, in fresh subagent contexts so the main context never needs a manual /compact; a Stop hook continues to the next pending block automatically.
---

# Block pipeline

## 1. Plan (main thread, once)
Write `<repo>/.claude/blocks.md`:

```
# Blocks: <goal>
- [ ] B1 <title> | test: <exact command> | files: <paths>
- [ ] B2 <title> | test: <exact command> | files: <paths>
```
Rules: one block = one commit = one test that fails before and passes after. Order by dependency; risky/data-migration blocks first after a backup/migration test. Max ~10 blocks; split bigger ones. Pick the order yourself, never ask.

## 2. Run each block (fresh context = the "compact")
For the first `- [ ]` line, spawn agent `task-runner` with a brief containing ONLY: goal line, this block line, the "Done" notes of earlier blocks, repo path. The brief tells it to:
1. read only the files it needs (serena / code-review-graph first),
2. write or extend the test, implement, run the test + the repo's existing suite/lint/typecheck,
3. fix until green (max 3 loops, else stop and report the exact error),
4. commit atomically (imperative message explaining why, with the session's attribution line),
5. return ≤10 lines: commit hash, test command + result, files touched, notes the next block needs.

Main thread then: verify the hash exists and the test passes (`git show --stat <hash>`, rerun test), mark the line `- [x] B1 ... | commit: <hash>` and append a `  Done: <1-line note>`. Then the next block. Independent blocks (no shared files) may run in parallel agents.

## 3. Failure
Block fails after 3 loops → mark `- [!] B<n> <title> | error: <shortest decisive line>`, stop the pipeline, report to the user. Never skip ahead past a failed block that later blocks depend on.

## 4. Finish
All `[x]`: run the full suite once, then run `code-reviewer` + `security-reviewer` agents on `git diff <first-block-parent>..HEAD`, fix findings as an extra block, delete `.claude/blocks.md` (or leave it if the user wants the log), report hashes.

## Automation
`scripts/stop-continue.js` (Stop hook) blocks stopping while `.claude/blocks.md` in the session cwd has `- [ ]` lines and no `- [!]`, telling the model to run the next block. Cap: 40 continuations per session (state in `~/.claude/state/block-pipeline/`). Context still fills? Auto-compact keeps working; `blocks.md` survives it.
