# Skills tree rules

This repo is public and is the live tree every agent reads. It must get better, not bigger.

## Adding or changing a skill
1. Search `auto-router/INDEX.md` first. If a module already covers the topic, merge the unique part into it.
2. A new module needs a real gap. Put it in an existing hub's `modules/`, never a new hub.
3. The tree is at its budget: adding one means merging or removing a weaker one in the same commit.
4. Take only the text and code the skill needs: no asset libraries, demo media or whole upstream packs.
5. Related modules share one family entry (`family: true`): its `SKILL.md` lists members, each member keeps
   its folder with `GUIDE.md`. A new topic inside a family is a new `GUIDE.md` plus one table row.
6. No pointer stubs. Record source, commit and licence in `UPSTREAM.md`.

## Before every commit
- `python -X utf8 auto-router/scripts/check_budget.py` must print `budget: OK`.
- `powershell -NoProfile -ExecutionPolicy Bypass -File auto-router/scripts/build-index.ps1`
- Keep each file's line endings (CRLF or LF).

Limits live in `auto-router/budget.json`; only the owner raises them.
