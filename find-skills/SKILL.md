---
name: find-skills
description: "Use for find and install skills from the open ecosystem when no installed skill or router lane covers the task."
---

# Find Skills

Discover and install skills from the open ecosystem.

## When

User asks "how/can you do X", "find a skill for X", wants tools/templates, or needs domain help (design, testing, etc).

## Skills CLI

`npx skills` = package manager for skills.

`npx skills find [query] [--owner <owner>]` — search.
`npx skills add <package>` — install.
`npx skills update` — update all.

Browse: https://skills.sh/

## How

1. **Understand**: domain, task, likelihood skill exists.
2. **Check leaderboard** (https://skills.sh/) first. Top: `vercel-labs/agent-skills` (React/Next/design 100K+), `anthropics/skills` (frontend/docs 100K+).
3. **Search**: `npx skills find [query]`. E.g. "React faster" → `find react performance`.
4. **Verify**: Install count 1K+ (caution <100), official sources (`vercel-labs`, `anthropics`, `microsoft`), GitHub stars (skeptical <100).
5. **Present**: name, what, installs, source, command, link.
6. **Install** if approved: `npx skills add <owner/repo@skill> -g -y` (`-g` global, `-y` skip confirm).

Categories: Web (react/nextjs/ts), Testing (jest/playwright/e2e), DevOps (deploy/docker/ci-cd), Docs (readme/changelog), Quality (review/lint), Design (ui/ux/a11y), Productivity (workflow/git).

Tips: specific keywords, try alternates, check popular sources.

None found: say so, offer direct help, suggest `npx skills init my-xyz-skill`.
