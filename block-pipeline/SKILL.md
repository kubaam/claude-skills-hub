---
name: block-pipeline
description: Use for any multi-step change (rename + migration, audit + UI fix, refactors, features with 2+ parts). Coordinates block tracking and commits in .claude/blocks.md so state survives auto-compact; a Stop hook continues to the next pending block automatically. Use specialized subagents, MCP connectors, and CLI tools inside blocks whenever they fit.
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

## 2. Run each block (coordinate in `.claude/blocks.md`; use subagents, MCP connectors & CLI tools when helpful)
For the first `- [ ]` line:
1. Read only what the block needs (serena symbols / code-review-graph first, offset/limit reads, RTK-compressed shell).
2. Write or extend the test, implement, run the test + the repo's existing suite/lint/typecheck.
3. Fix until green (max 3 loops, else go to Failure).
4. Commit atomically (imperative message explaining why, with the session's attribution line).
5. Mark `- [x] B1 ... | commit: <hash>` and append `  Done: <1-line note the next block needs>`.

Context between blocks: `blocks.md` is the only state the next block relies on, so auto-compact can drop everything else safely. Don't re-read files from earlier blocks unless the next block touches them.

## 3. Failure
Block fails after 3 loops → mark `- [!] B<n> <title> | error: <shortest decisive line>`, stop the pipeline, report to the user. Never skip ahead past a failed block that later blocks depend on.

## 4. Finish
All `[x]`: run the full suite once, then review it yourself (correctness + security checklist) on `git diff <first-block-parent>..HEAD`, fix findings as an extra block, delete `.claude/blocks.md` (or leave it if the user wants the log), report hashes.

## Automation
`scripts/stop-continue.js` (Stop hook) scopes continuations to the owning session automatically via `PostToolUse` (`--claim` on `Write`/`Edit`, stored as `owner-<hash>.json` in `~/.claude/state/block-pipeline/`): it blocks stopping only for the session that owns `.claude/blocks.md` while pending `- [ ]` lines exist and no `- [!]` is present. Parallel sessions in the same repo are never blocked by another session's `.claude/blocks.md`. Editing `.claude/blocks.md` transfers ownership automatically, or `<!-- owner: any -->` / `<!-- owner: <sid> -->` inside the file overrides ownership explicitly. Cap: 40 continuations per session (state in `~/.claude/state/block-pipeline/`), unless `<!-- loop: infinite -->` is present in `.claude/blocks.md` — which unlocks an unlimited session-owned evolution loop that keeps prompting to invent and append a new `- [ ]` block even after `[x]`, while still stopping cleanly on `- [!]`, cancel/error, or removing the tag. Context still fills? Auto-compact keeps working; `blocks.md` survives it.
