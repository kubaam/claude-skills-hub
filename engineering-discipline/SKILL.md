---
name: engineering-discipline
description: "Use for coding discipline and delivery: minimal diffs, planning, PRD, architecture, TDD, debugging, review, security, performance, git/CI and language patterns."
---

# engineering-discipline

Names below are module folders: open `modules/<name>/SKILL.md`, or `modules/<name>/GUIDE.md` when it has no `SKILL.md`. Families (start here): `agents`, `app-platforms`, `architecture`, `business-research`, `data-search`, `debugging`, `delivery`, `docs-skills`, `kiro`, `ml-llm`, `native-langs`, `planning`, `ponytail`, `pptx`, `python`, `review`, `security-payments`, `testing`, `tlc`, `web-js`.

One best module per job. Read `modules/<module>/SKILL.md` (or `GUIDE.md`). Use alternates only when the best pick does not fit.

| Job | Best pick | Alternates |
|---|---|---|
| Every coding task (baseline rules) | `karpathy-guidelines` | ponytail |
| Write less code / cut bloat | `ponytail` | code-simplification |
| Clarify vague idea | `brainstorming` | grilling, idea-refine, interview-me |
| Spec / plan | `writing-plans` | to-spec, spec-driven-development, planning-and-task-breakdown, tlc-spec-driven, kiro-spec-quick (cc-sdd: requirements→design→tasks) |
| Architecture decision record / RFC | `architecture-decision-records` | create-adr, create-rfc |
| Monolith → modules / DDD | `modular-decomposition` | tactical-ddd, coupling-analysis, domain-analysis |
| RAG / embeddings / LLM eval | `rag-implementation` | hybrid-search-implementation, embedding-strategies, llm-evaluation |
| Payments (Stripe/PayPal/PCI) | `stripe-integration` | paypal-integration, pci-compliance, billing-automation |
| Execute a plan | `subagent-driven-development` | executing-plans, implement, incremental-implementation |
| Unattended agent loop | `autonomous-loops` | autoresearch (optimize a measurable metric) |
| TDD | `test-driven-development` | tdd, tdd-workflow |
| Security review of a diff / PR | `security-and-hardening` → references/differential-review | - |
| Is this security finding real? | `security-and-hardening` → references/fp-check | - |
| Property-based tests | `test-driven-development` → references/property-based-testing | - |
| AI agents in GitHub Actions | `security-and-hardening` → references/agentic-actions-auditor | - |
| Debug a bug | `diagnosing-bugs` | debugging-and-error-recovery; deep: dev-workflows/modules/trace/systematic-debugging |
| Done? prove it | `verification-before-completion` | verification-loop |
| Code review | `code-review` | requesting/receiving-code-review, code-review-and-quality, ponytail-review |
| What else a change could break | `blast-radius` | change-impact |
| Report a benchmark or speedup | `benchmark-checklist` | benchmark-methodology |
| Architecture / design | `improve-codebase-architecture` | codebase-design, domain-modeling, api-and-interface-design |
| Security | `security-and-hardening` | security-review |
| Performance | `performance-optimization` | benchmark-methodology |
| Git / PR / ship | `finishing-a-development-branch` | pr, git-workflow-and-versioning, shipping-and-launch |
| Language patterns | `<lang>-patterns` / `<lang>-testing` | python, react, golang, rust, kotlin, django, fastapi, postgres, docker; cpp/java: `<lang>-coding-standards` |
| New skill | `skill-forge` | writing-skills, writing-for-agents, skill-forge-build, skill-forge-eval, skill-forge-review |

Cross-references `engineering-discipline/modules/<x>` point into this bundle.

All other modules (full list with sources): `MODULES.md`. Auto-applies; never wait for a slash command — module docs that mention `/command` mean: run that module's workflow directly.

YT factory use: see ~/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/factory-dev/SKILL.md
