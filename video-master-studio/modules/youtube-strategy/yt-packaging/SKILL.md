---
name: yt-packaging
description: Develop title and thumbnail concept pairs from an approved YouTube brief
  and record the user selection. Use when preparing packaging before outlining. Trigger
  with "package this video", "title ideas" or "thumbnail concepts".
allowed-tools: WebSearch, Read, Write
version: 1.11.0
author: Claude Code Plugins <jeremy@intentsolutions.io>
license: MIT
tags:
  - productivity
  - yt-packaging
compatibility: Designed for Claude Code
---

# YouTube Packaging

Moved: canonical rules are in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/packaging-seo/SKILL.md.

Non-project content kept: the creator-pipeline artifact contract used by `../SKILL.md` (human checkpoints).

## Output

A packaging document containing:

- Video ID, approval status and the exact source brief path.
- Title options with the promise, intended viewer and tradeoffs for each.
- Thumbnail concepts with layout, text and asset needs.
- Recommended pair, the user's actual selection, and any unresolved decisions.
- Research links and any proposed test, with assumptions clearly labeled.

Use the recorded output path for an existing selected artifact. If the standard
filename belongs to another video, choose a different ID; do not overwrite it.
Do not describe a draft concept as a finished thumbnail or publish the video.

## Error Handling

| Situation                                    | Recovery                                                                                          |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Brief missing or not approved                | Request the correct brief or approved details before selecting packaging.                         |
| Competitive research unavailable             | Develop options from the brief and disclose the research gap.                                     |
| A title promises more than the demo delivers | Narrow the title or send the scope change back for brief approval.                                |
| User mixes options                           | Record the chosen title and thumbnail together; do not infer a selection from the recommendation. |
| Video IDs or source paths disagree           | Resolve which brief the packaging belongs to before saving or handing off.                        |
