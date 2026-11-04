---
name: big-projects
description: "Multi-phase projects with fewer tokens (gstack/BMAD/Caveman): product plans, CEO/eng reviews, PRD/architecture/epics, QA, ship/deploy, retro, terse mode, context save. Auto-use for big projects, QA, shipping. Read SKILL.md table."
---

# big-projects

One best module per job. Read `modules/<module>/SKILL.md`. Use alternates only when the best pick does not fit.

| Job | Best pick | Alternates |
|---|---|---|
| Plan a product/feature end-to-end | `autoplan` | plan-ceo-review, plan-eng-review, bmad-prd, bmad-architecture |
| Full agile team flow | `bmad` | bmad-agent-* |
| QA a web app | `qa` | qa-only, bmad-qa-generate-e2e-tests |
| Investigate root cause | `investigate` | investigate-first, caveman-explore |
| Ship / deploy | `ship` | land-and-deploy, canary |
| Safe small change | `surgical-patch` | safe-refactor, careful, freeze, guard |
| Save tokens / terse mode | `caveman` | caveman-compress, ultracave, lean-build |
| Save/restore context | `context-save` | context-restore, handoff (engineering-discipline) |
| Retro | `retro` | bmad-retrospective |


All other modules (full list with sources): `MODULES.md`. Auto-applies; never wait for a slash command — module docs that mention `/command` mean: run that module's workflow directly.
