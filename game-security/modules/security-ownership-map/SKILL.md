---
name: security-ownership-map
description: 'Analyze git repositories to build a security ownership topology (people-to-file), compute bus factor and sensitive-code ownership, and export CSV/JSON for graph databases and visualization. Use when the user explicitly wants a security-oriented ownership or bus-factor analysis grounded in git history (for example: orphaned sensitive code, security maintainers, CODEOWNERS reality checks for risk, sensitive hotspots, or ownership clusters). Do NOT use for general maintainer lists, non-security ownership questions, or threat modeling (use security-threat-model).'
metadata:
  author: github.com/openai/skills
  version: '1.0.0'
---

# Security Ownership Map

## Overview

Build a bipartite graph of people and files from git history, then compute ownership risk and export graph artifacts for Neo4j/Gephi. Also build a file co-change graph (Jaccard similarity on shared commits) to cluster files by how they move together while ignoring large, noisy commits.

## Workflow

The upstream Python scripts (github.com/openai/skills) are not vendored here. Use plain git; it needs no dependencies.

1. Pick the sensitive paths (auth, crypto, secrets, input parsing) and a time window.
2. Ownership per file, most active author first:

```bash
git log --no-merges --since="12 months ago" --format='%ae' -- <path> | sort | uniq -c | sort -rn
```

3. Last touch, to find stale code:

```bash
git log -1 --no-merges --format='%ad %ae' --date=short -- <path>
```

4. Files that change together with a sensitive file:

```bash
git log --no-merges --since="12 months ago" --format='%H' -- <path> |
  while read -r c; do git show --name-only --format= "$c"; done | sort | uniq -c | sort -rn | head -20
```

5. Compare the result with CODEOWNERS to find drift.

## Reading the result

- Bus factor: the smallest number of authors who together made more than half of the commits.
- Orphaned sensitive code: bus factor 1 and no touch inside the window.
- Ignore bot authors and lockfile-only commits.
- Commit counts show activity, not understanding; confirm owners with the team.
