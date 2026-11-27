---
name: ultra-hybrid-shorts
description: Make viral animated story shorts (YouTube Shorts, TikTok, Reels) end to end with Claude, Three.js and Remotion — flat 2D characters in a 3D toon world with a premium ink/DOF/grade look, level-locked sound, -14 LUFS finish, code gates, anti-flicker QA and an independent critic loop. Also routes every other format (stickman, What If, Vox collage, explainers, motion graphics, editing, Blender, prompt-only) as optional modules. Use when someone wants to pick an idea, script, plan, build, check, render, score or publish an animated short.
---

# ULTRA-HYBRID shorts

One kit merged from the whole FIND MORE collection. Core = animated-shorts-kit (engine, 20 characters, sets, camera,
checkers) + the premium look and QA of inkbeat-shorts + the sound/finish chain of cartoon-short-kit (rewritten) +
make-short's critic loop + the Rick's Clips story formula. Every other kit is an optional module. `MERGE_LOG.md`
says what came from where and why; `THIRD_PARTY.md` lists licences.

## Files
| Path | What | Read it when |
|---|---|---|
| `references/01_WORKFLOW.md` | the 12 steps with their gates | always first |
| `references/02_STORY.md` | merged story formula: hidden-physics underdog, hook rules, beats, word counts | ideas + script |
| `references/03_CAMERA_GRAMMAR.md` | measured camera rules, sizes, push-ins, travel instead of cutting, DOF per size | shot plan |
| `references/04_SHAPE_GUIDE.md` | character shapes, proportions, line weight | building characters |
| `references/05_AGENT_TEAM.md` | prompts for the agent team, director and judge | improving a version |
| `references/06_CHECKS.md` | code gates → eye checklist → critic; hard fails | before every render |
| `references/07_LOOK.md` | basic toon look + premium post (ink, DOF, bloom, grade), look tracks, captions styles | lighting + look |
| `references/08_SOUND.md` | voice → words → timeline, music/SFX synthesis, level-locked mix, finish | sound |
| `references/09_CRITIC.md` | independent critic, rubric, fix loop, pass bar | after every full render |
| `references/11_PUBLISH.md` | titles, description, thumbnail idea, pinned comment | when the user asks |
| `references/LESSONS.md` | binding lessons; append one after every fix round | every round |
| `references/inkbeat/` | measured numbers and flicker fixes (MIT, vendored) | deep detail |
| `library/characters/`, `library/environments/` | 20 characters, sets, props, palette | casting + sets |
| `modules/MODULES.md` | every other format and how to run it | user wants a non-core format |
| `code/` | the working studio; `code/CODE_README.md` | building |
| `README_CZ.md` | Czech quick start for the user | setup help |

## How to work with the user
Rules: short answers, one question at a time, answer in the user's language, the user is the final judge, never delete
or overwrite a version (v1, v2, v3…), compare versions with numbers not opinions, never post or upload anything.

1. **Setup check** (once): if the user has not run the kit yet, walk them through `README_CZ.md` step by step and wait
   for "done" after each step; ask for a screenshot when something fails.
2. **Format**: the default is the core format. If the user wants stickman / What If / collage / explainer / long-form /
   editing / Blender / prompt-only, open `modules/MODULES.md` and the matching module instead.
3. **Idea**: ask what the video is about. No idea → give 5 ideas in the formula from `02_STORY.md` (underdog does
   something that looks stupid → everyone laughs → they were right, because of a hidden-physics fact).
   Fact-check every idea on the web and check whether the same short already exists.
4. **Script** (45-65 s, hook in the first sentence, no year / "once upon a time" / question opener): mark true vs
   invented lines, list sources. **Wait for OK.**
5. **Plan**: cast (`library/characters`), sets (`library/environments`), take list with words, sizes, looks
   (`POST` track) and caption style, build steps and a time estimate. **Wait for OK.**
6. **Voice**: the user's recording or a TTS file → `tools/audio/words.py` → `timeline.py` → `timeline.ts`.
7. **Build** in `code/`: copy `src/videos/_template` to `src/videos/02_<slug>`, edit timeline/stage/takes/set/look.
   Missing pieces: write them in the same style (flat toon materials, ink outlines, white ball heads) and put every
   improvement into the shared engine, not one video's copy.
8. **Checks** (`06_CHECKS.md`): `gates` must PASS; stills + contact sheet; look at every frame.
9. **Sound** after picture lock (`08_SOUND.md`): music + cues + mix; print levels.
10. **Preview render on the user's computer**: `render.bat` (Windows) / `render.command` (Mac), option 1. Never a
    big cloud render. The script masters and runs QA when `work/<video>/mix_raw.wav` exists.
11. **Critic** (`09_CRITIC.md`): a fresh subagent scores the render with evidence; fix, re-render as v2, v3…;
    append a lesson to `LESSONS.md` each round. Stop at the pass bar or when the user says so.
12. **Final**: option 2 (1080x1920) + publish package from `11_PUBLISH.md` when asked. The user uploads.
