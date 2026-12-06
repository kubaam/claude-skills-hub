---
name: yt-research
description: Analyze competitor YouTube coverage and video opportunities using sourced
  observations with explicit sampling limits. Use when researching channels or a niche
  before ideation. Trigger with "research channels" or "competitive video research".
allowed-tools: WebSearch, Read, Write, Task
version: 1.11.0
author: Claude Code Plugins <jeremy@intentsolutions.io>
license: MIT
tags:
  - productivity
  - yt-research
  - youtube
  - content-strategy
compatibility: Designed for Claude Code
---

# YouTube Research

Moved: canonical rules are in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/ideation/modules/outliers.md.

Non-project content kept: the creator-pipeline artifact contract used by `../SKILL.md` (human checkpoints).

## Output

- `niche-analysis.json`: structured observations and opportunities with provenance,
  coverage and unknowns; use null rather than a guessed metric.
- `niche-report.md`: a readable account of the sample, supported findings,
  hypotheses, missing data and recommended research or video directions.

Both files identify the same focus and input set. Record the exact paths so
ideation can load the selected research, including user-supplied legacy paths.
Do not pad a report to a fixed number of findings when evidence is thin.

## Error Handling

| Situation                                 | Recovery                                                                               |
| ----------------------------------------- | -------------------------------------------------------------------------------------- |
| Channel page or export unavailable        | Record the failed source and proceed with a clearly labeled partial sample.            |
| Views, dates or engagement fields missing | Keep them unknown; skip calculations that require those values.                        |
| Export malformed or truncated             | Preserve it and request a corrected/bounded extract; do not reconstruct missing rows.  |
| Collection run times out                  | Inspect the existing run when permitted; do not assume it failed or launch duplicates. |
| Research question too broad               | Narrow the sample transparently or ask which audience/outcome matters most.            |
| Output belongs to another project         | Choose a separate directory or the user's explicit revision path.                      |
