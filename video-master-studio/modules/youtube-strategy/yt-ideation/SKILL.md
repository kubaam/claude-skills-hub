---
name: yt-ideation
description: Generate filmable YouTube video ideas, explain their evidence and priority,
  and save user selections for briefing. Use when planning content from research or
  a topic. Trigger with "video ideas", "what should I make next" or "brainstorm videos".
allowed-tools: WebSearch, Read, Write, Task
version: 1.11.0
author: Claude Code Plugins <jeremy@intentsolutions.io>
license: MIT
tags:
  - productivity
  - yt-ideation
  - youtube
  - content-strategy
compatibility: Designed for Claude Code
---

# YouTube Ideation

Moved: canonical rules are in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/ideation/modules/outliers.md.

Non-project content kept: the creator-pipeline artifact contract used by `../SKILL.md` (human checkpoints).

## Output

`validated_ideas.json` is the handoff to briefing. The name is retained for the
existing workflow; each record must distinguish checked evidence from an
unvalidated hypothesis. Include:

- Focus, audience and exact research input paths (or an explicit research gap).
- Each idea's id, working_title, angle, content_type and any user-defined tier.
- evidence_status, source URLs, feasibility, priority rationale and open questions.
- selected and selection_basis, reflecting an actual choice rather than merely
  the assistant's recommendation.

This illustrative record is a hypothesis, not a validated market result:

```json
{
  "focus": "reporting workflows",
  "research_inputs": [],
  "ideas": [
    {
      "id": "mcp-reporting",
      "working_title": "Build a Weekly Report From One CSV",
      "angle": "Show one report outcome for a solo operator",
      "content_type": "practical tutorial",
      "evidence_status": "hypothesis",
      "source_urls": [],
      "feasibility": "demo rehearsal still required",
      "priority_rationale": "fits the proposed audience; demand remains unmeasured",
      "selected": false,
      "selection_basis": "awaiting selection"
    }
  ]
}
```

A recommendation does not set selected to true. If selection is explicitly
delegated, record that basis; if no selection exists, save the shortlist and stop
before drafting briefs for unchosen ideas.

## Error Handling

| Situation                                      | Recovery                                                             |
| ---------------------------------------------- | -------------------------------------------------------------------- |
| Research missing                               | Label hypotheses and identify the most useful verification question. |
| Idea promises an unavailable feature or result | Narrow it to a supported outcome or defer it.                        |
| Demo cannot be filmed within constraints       | Offer a smaller demonstration or explain the dependency.             |
| Several ideas share an ID                      | Assign distinct IDs before saving so later artifacts cannot collide. |
| User has not selected an idea                  | Save the shortlist with selected false and ask for the choice.       |
| Existing file belongs to another project       | Preserve it and choose the intended project directory.               |
