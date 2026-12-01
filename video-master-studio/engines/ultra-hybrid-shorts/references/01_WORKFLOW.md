# Workflow: from idea to upload

The 4 ideas of the original kit stay (give Claude eyes, a team with one job each, a director, the user judges).
This is the full merged sequence with every gate. Each step ends on something the user or Claude looks at.

| Step | What | Gate | Read |
|---|---|---|---|
| 0 | Setup once: Node 20+, Python 3.10+ with numpy/Pillow, ffmpeg; `npm ci` in code/ | `npm run gates` passes on 01_example | code/CODE_README.md |
| 1 | References (optional): measure 5-10 shorts the user likes (contact sheets, cuts vs moves, beats/min, L*, caption size, LUFS, words/s) | numbers written down | 01 (this), tools/qa |
| 2 | Idea + fact-check + "does this short already exist?" | user picks | 02_STORY |
| 3 | Script (45-65 s, hook formula, true vs invented line, sources) | **user approves** | 02_STORY |
| 4 | Plan: cast (library/characters), sets (library/environments), take list with words + sizes + looks + captions style, time estimate | **user approves** | 03, 04, 07 |
| 5 | Voice: user's recording or ElevenLabs -> words.json -> timeline.ts | word times checked | 08_SOUND |
| 6 | Build: copy `src/videos/_template` to `src/videos/02_<slug>`; edit timeline/stage/takes/set/look | `npm run gates` = PASS | code/CODE_README.md |
| 7 | Stills + contact sheet, look at every frame | eye checklist passes, user sees the sheet | 06_CHECKS |
| 8 | Sound: music + cues + mix (picture locked first) | levels printed and in range | 08_SOUND |
| 9 | Preview render ON THE USER'S COMPUTER (render.bat / render.command) | finish.py QA OK | 06_CHECKS |
| 10 | Critic scores v1; fix rounds v2, v3... | pass bar or user stops | 09_CRITIC |
| 11 | Full HD render + publish package (title, description, thumbnail idea) | user uploads | 11_PUBLISH |

## Rules for Claude
- Short answers, one question at a time; the user is the final judge.
- Never delete or overwrite a version (v1, v2, v3...). Compare versions with numbers, not opinions.
- Render on the user's own computer, never a huge cloud render. A preview at 540x960 first.
- Watch the WHOLE preview (contact sheets every ~0.5 s) before saying "done".
- Put every improvement into the shared engine (characters, sets, camera, checks, look), not one video's copy, and
  append the lesson to `references/LESSONS.md`.
- Never post or upload anything. The user uploads.
- Other formats (stickman, What-If, Vox collage, explainers, editing, Blender, motion graphics): see `modules/`.
