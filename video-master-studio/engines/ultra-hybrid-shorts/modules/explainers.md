# Module: explainers, documentaries, long-form 2D

Sources merged: `RobbiSkill` (no licence; "Paper Billions" diorama explainers, 16:9, 8-15 min),
`WarExplained` (no licence; war-history documentaries, Flow images + Remotion), `reachmora-2d-longform` (credits file;
Python/skia long-form 2D; also two identical zips in `2D-Animation/` and `2D-Animation-20261124T101244Z-1-001/`),
`explainer-video-skills-main` (MIT, iart.ai: narrated explainers, year-in-review, animated diagrams),
`Untitled document.pdf` (Finance cartoon engine, Google Flow), `PROMPT 1 OF 2 .pdf` (Robbi's rules-horror script
engine; the second half is not in the folder).

## Rules worth keeping
- Research first, every URL kept in a sources file; numbers checked twice (all kits).
- One question per message, stage by stage, show "Stage N of M" (RobbiSkill, WarExplained, WhatIf).
- Diorama grammar (RobbiSkill): each sentence gets its own tiny set: plate, props, moving text/numbers, camera move,
  mood colour. Characters sit IN the scene: scale 0.75-0.95 (0.5-0.7 in wides), feet on the floor line, off-centre,
  doing something with a prop.
- Long-form pace: ~150 words/min (explainers), ~180 words/min (war documentaries). Hold framings 3-6 s, classic
  coverage, no whips or orbits (inkbeat long-form grammar); no burned-in captions (ship an SRT).
- War history (WarExplained): cold open from the end of the story; illustrations with camera moves, code-drawn maps,
  archive photos only if public domain; two thumbnails for an A/B test.
- Generated voice must be checked by speech recognition against the script and re-made line by line where it misreads
  (RobbiSkill `tts.py check`).
- Finance cartoons (PDF): never "100 % free" for Flow, say credits may apply; never invent a Flow button.
- Rules horror (PDF): a narrator gives survival rules for a situation where something ordinary becomes wrong; text only
  in the chat, original stories.

## Running it
| Want | Run |
|---|---|
| 8-15 min faceless diorama explainer | `RobbiSkill/` (Claude Code or OpenCode skill) |
| 10-20 min war history | `WarExplained/` (`python scripts/setup.py`, `selftest.py`) |
| long-form 2D puppets, night grade | `reachmora-2d-longform/` (unzip one copy only) |
| diagram explainers, recaps | `explainer-video-skills-main/` (`npx skills add iart-ai/explainer-video-skills`) |
In the core engine: a vertical 45-65 s explainer works when it has a hero (02_STORY rules); pure diagrams belong here.
