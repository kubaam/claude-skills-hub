# Third-party code and licences

Only permissively licensed code is copied into this kit. Everything else in FIND MORE is described in our own words
(`modules/`) or used as a separate tool the user installs from the original folder.

| Copied item | From | Licence | Where here | Notice |
|---|---|---|---|---|
| Post pipeline: `PostFX.tsx`, `pipeline.ts`, `shaders.ts` (modified: alpha-card mask for 2D characters, material caches disposed) | inkbeat-shorts | MIT | `code/src/engine/post/` | `LICENSES/inkbeat-shorts_LICENSE.txt` |
| Hash without Sine (inside `shaders.ts`) | David Hoskins | MIT | `code/src/engine/post/shaders.ts` | `LICENSES/inkbeat-shorts_THIRD_PARTY_NOTICES.md` |
| Post look presets (base values, re-tuned) | inkbeat-shorts | MIT | `code/src/engine/look/premium.ts` | same |
| `flicker.py`, `analyze_pacing.py` | inkbeat-shorts | MIT | `code/tools/qa/` | same |
| Reference notes | inkbeat-shorts | MIT | `references/inkbeat/` | same |
| Critic rubric and fix-loop structure (adapted, rewritten) | make-short (NoCodeHack) | MIT | `references/09_CRITIC.md` | `LICENSES/make-short_LICENSE.txt` |
| Engine, characters, sets, checkers, library | animated-shorts-kit (user's own kit) | no licence file: the user's private material, not for redistribution | `code/`, `library/` | — |

Written new for this kit (no copied code): `premium.ts` DOF-from-camera, captions styles in `Video.tsx`,
`tools/audio/*`, `tools/finish.py`, the render scripts, all of `references/` except `inkbeat/` and the kept
animated-shorts-kit texts (`03`, `04`, `05` base text).

Never copied (licence forbids or is unclear), used only as separate tools: OpenChatCut (AGPL-3.0),
StykAnimate-App (GPL-3.0), video-talkcraft (PolyForm Noncommercial), every kit with no licence file
(cartoon-short-kit, Stick3D-Pack, WhatIf, RobbiSkill, WarExplained, reachmora, in-this-town-kit, prompt documents).

Sharing rule: because `code/` and `library/` contain the user's private animated-shorts-kit, this package is for the
user's own Claude account only. Do not publish it.
