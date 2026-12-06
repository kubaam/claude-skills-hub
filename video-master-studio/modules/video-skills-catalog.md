# Module: video skills catalog (awesome-claude-video-skills) mapped onto our stack

Source: `zhuyansen/awesome-claude-video-skills` (catalog list CC0 1.0; data `data/skills.json` generated 2026-12-05,
623 entries, grades by Agent Skills Hub). Read via `gh api` only; nothing from it or from listed repos was cloned,
installed or run. Each listed project keeps its own licence: check it before reusing any code.

Use this module to answer "is there an open-source skill for X, and do we already have it?". Stars are from the
catalog snapshot. Grade: SAFE / CAUTION (Agent Skills Hub grade of README + install steps). Coverage pointers:

- `kit:<name>` = kit already held in `~/.claude/animator-lib` (or `~/.claude/vendor`), routed by
  `engines/claude-animator/SKILL_KIT_ROUTER.md`, listed in `engines/claude-animator/references/CATALOG.md`.
- `fmt-*`, `captions`, `remotion`, `blender-3d`, `film-styles`, `motion-graphics` = YT factory skills
  (`.agents/skills/<name>/SKILL.md` in the factory repo).
- `modules/<name>` = this hub.
- **NOT ALLOWED HERE** = needs a local AI model (Whisper, local image/video/voice-clone models, GPU renderer) or a
  paid API beyond our subscriptions (ElevenLabs, HeyGen, Suno, Midjourney, Atlas Cloud, MiniMax/Veo pay-per-use).
  Read such repos for craft ideas only; never adopt their generation path. Local TTS (Kokoro, edge-tts) is allowed.

Coverage at merge time: 141 of 623 catalog entries are already held as kits; the rest are mostly promo, avatar,
Chinese-market or talking-head editing tools that do not fit faceless channels.

## Catalog rules worth keeping

- **Listing rule**: an entry must make or edit video, be operated by an agent (skill, plugin, MCP, agent toolkit)
  and have a README. Under 50 stars it must also show its result, start in one command, name a concrete outcome and
  have complete docs. An LLM reads the READMEs, so a borderline entry can be misfiled.
- **Security grade** covers only the README and install steps, not the code. Of 623, 605 are SAFE and 18 CAUTION.
  CAUTION includes `OpenMontageInc/OpenMontage` (85.7k stars), `howseen-ai/claude-motion-design`,
  `wshuyi/remotion-video-skill`, `Dancan254/shenghua`, `yenceesanjeev/2d-character-sketch`. For us: SAFE is a
  minimum, not a pass. Before a kit enters `animator-lib`, read its install scripts and dependencies yourself;
  with CAUTION, also review every script it runs.
- **End-to-end test (2026-10-11)**: 16 skills made the same 15 s 1920x1080 promo, with no video/image/voice API keys.
  All 16, and Claude Code with no skill, passed four checks: the file plays, length and size match, all copy is
  legible in frames sampled at 2 fps, the picture moves. Time ranged 2.0-23.5 min (no skill: 4.4 min). 9 of 16
  added sound. 6 of 16 looked like the no-skill default (teal water, white centred type).
  For us: a kit earns its place with a **look, a workflow or footage handling**. Rendering alone is not a reason.
  These four checks are already part of our G6 (`scripts/qa_check.py`) and the factory `qc` stage. No new gate.
- **Default-look risk**: without a style direction, code-rendered films converge on one generic look. Every
  video locks a style card first (`film-styles`, SKILL.md §2), as we already do.
- **Selection advice**: fastest finished film was `vincentsch/explainroo`. `feitangyuan/onetake` is the pick for
  one continuous idea with no cuts. `remotion-dev/skills` is reliable but looks generic, so bring your own design.
  `heygen-com/hyperframes` was the slowest (23.5 min). `Barty-Bart/motion-graphics` expects talking-head footage.

## Frameworks & toolkits (113)

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| heygen-com/hyperframes | 96.1k | SAFE | HTML + GSAP pages rendered to MP4 | `modules/hyperframes*`, factory `hyperframes` |
| OpenMontageInc/OpenMontage | 85.7k | CAUTION | 12 pipelines, 700+ production-knowledge files | `kit:openmontage` (review scripts before use) |
| hypit-ai/hypit | 32.5k | SAFE | clone a viral video's structure, mass variants | `kit:hypit`; face swap part NOT ALLOWED HERE |
| nexu-io/openmotion | 18.8k | SAFE | reference video to editable motion graphics | `kit:openmotion` |
| remotion-dev/skills | 8.8k | SAFE | official Remotion agent rules | factory `remotion`, `modules/remotion` |
| bangtutorial/bang-motion | 3.5k | SAFE | single-file browser motion, 5 explainer styles | `kit:bang-motion`, factory `fmt-kinetic-text` |
| digitalsamba/agent-video-toolkit | 3.0k | SAFE | script, voice, music, clips on cheap hosted models | not held; hosted models are NOT ALLOWED HERE (older `claude-code-video-toolkit` = `kit` in vendor) |
| iart-ai/motion-skills | 2.7k | SAFE | 56 skills: kinetic type, data viz, Manim, Reels | `kit:iart-motion-skills`, factory `captions` |
| vibe-motion/skills | 2.5k | SAFE | motion skills with their own look (tested 4.4 min) | `kit:vibe-motion-skills` |
| voyager-so/vork | 2.5k | SAFE | Rust/Vulkan GPU 3D and VFX engine | not held; GPU-native engine, Blender covers it |
| JDhruv14/line-art-animation | 1.5k | SAFE | SVG ink figures that walk and react, day/night | `kit:line-art-animation`, factory `fmt-stickman-short` |
| GTAI-1/flow-mcp | 1.0k | SAFE | drive Google Flow on subscription credits | not held; Flow already driven by noter2 `flow__*` tools |
| staryone/motlab | 0.7k | SAFE | canvas scenes rendered with WebCodecs in headless Chrome | `kit:motlab` |
| SerenaMugua/news-documentary-video-skill | 100 | SAFE | news documentary: A/B-roll, newspaper cutouts, data charts | not held (candidate) |

## Promo & demos (116)

Low priority for faceless channels. Useful only for motion craft.

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| feitangyuan/onetake | 4.9k | SAFE | one continuous camera, no slide cuts, continuity check | `kit:onetake` |
| Tejashmakwana/motionmaxxing | 2.0k | SAFE | turns generic AI motion into designer-grade motion | `kit:motionmaxxing` |
| echris6/motion-video-kit | 1.5k | SAFE | independent critic loop, principles from 28 launch films | `kit:motion-video-kit` |
| howseen-ai/claude-motion-design | 0.9k | CAUTION | HTML + Playwright + ffmpeg motion design | `kit:claude-motion-design` (review scripts) |
| charlie947/motion-graphics-skills | 0.9k | SAFE | 13 launch-grade motion skills | factory `motion-graphics/modules/score-and-critique.md` |
| talsiach/take-one | 0.5k | SAFE | one-line brief to film, plus a review room for notes | `kit:take-one` |
| tugrawork-creator/saas-motion-kit | 334 | SAFE | tone matrix, variety audit, 24-transition atlas | not held (candidate: anti-sameness across a series) |
| Jane-xiaoer/paper-collage-ad-codex | 429 | SAFE | paper-cut collage ads | voice cloning (IndexTTS-2) NOT ALLOWED HERE |

## Explainers (111)

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| EverMind-AI/Raven `skills/git-story-film` | 6.4k | SAFE | hand-drawn 2 min film: story, character, storyboard, HTML review studio, 4K60 | not held (candidate) |
| Alisa0808/vox-director | 3.4k | SAFE | Vox paper-collage explainer | `kit:vox-director`, `engines/ultra-hybrid-shorts/modules/vox-collage.md`; Atlas Cloud path NOT ALLOWED HERE |
| HeyChengC/vibe-knowledge-film | 1.8k | SAFE | teardown of viral knowledge shorts, style copy, shot table, auto SFX | not held (candidate) |
| vincentsch/explainroo | 1.6k | SAFE | Kokoro voice + word timing + canvas renderer, fastest in test | `kit:explainroo` (vendor); Kokoro OK, Whisper timing NOT ALLOWED HERE (use edge-tts WordBoundary) |
| Moh4696/cinematic-skill | 1.4k | SAFE | narrated cinematic films from code | `kit:cinematic-skill` |
| adithya-s-k/manim_skill | 1.4k | SAFE | Manim 3Blue1Brown style | `kit:manim-skill`, factory `fmt-manim-explainer`, `modules/manim*` |
| wshuyi/remotion-video-skill | 0.5k | CAUTION | programmatic Remotion videos | `kit:wshuyi-remotion-skill` |
| Anil-matcha/vox-ai-motion-graphics-generator | 0.4k | SAFE | topic to Vox collage video | `kit:vox-ai-motion-graphics`; paid image/video APIs NOT ALLOWED HERE |
| AmitSubhash/3brown1blue | 60 | SAFE | first-principles Manim, 21 rule files | `kit:3brown1blue`, factory `fmt-manim-explainer` |
| BusyBee3333/animated-explainer-skills | 45 | SAFE | Kurzgesagt-style single HTML, GSAP choreography, retention method | `kit:busybee-animated-explainer` |
| SunandBean/paper2video | 61 | SAFE | paper to fact-checked explainer, Three.js + Kokoro | `kit:paper2video-threejs` |
| sunxiayi/make-blender-education-video-skill | 83 | SAFE | fact-checked cinematic Blender education | factory `blender-3d` (`modules/edu-explainer.md`) |
| Anil-matcha/zack-d-films-ai-video-generator | 118 | SAFE | Zack D Films 3D curiosity shorts | technique in factory `blender-3d`; its Veo path NOT ALLOWED HERE |

## Editing (70)

Mostly for real footage and talking heads. We are faceless, so this has low priority.

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| FireRedTeam/FireRed-OpenStoryline | 3.8k | SAFE | intent-driven editing agent | `kit:firered-openstoryline` |
| 0xsline/OpenChatCut | 3.5k | SAFE | local multi-track timeline + MCP + Remotion | `kit:openchatcut`, `engines/ultra-hybrid-shorts/modules/editing.md` |
| JimLiu/baocut, pireel/pireel, kurbaitaev/ghost-editor | 1.1-1.9k | SAFE | transcript cut, captions, B-roll | `kit:baocut`, `kit:pireel`, `kit:ghost-editor`; Whisper transcription NOT ALLOWED HERE |
| AgriciDaniel/claude-shorts | 0.7k | SAFE | long video to Shorts, Remotion captions | `kit:claude-shorts`; faster-whisper NOT ALLOWED HERE |
| zenstory-ai/video-recap-skills | 0.7k | SAFE | narrated recaps, CapCut drafts | `kit:video-recap-skills` |
| hetpatel-11/Adobe_Premiere_Pro_MCP | 1.0k | SAFE | Premiere over MCP | not held; no Premiere in our stack |

## Shorts & social (86)

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| kaomei/stickman-video-director | 10.0k | SAFE | script to stickman video, 20+ styles, captions, SFX | `kit:stickman-video-director`, factory `fmt-stickman-short` |
| artemnovitckii/claude-animation-skills | 2.0k | SAFE | 11 reel styles: low-poly, voxel, 3D cartoon, Kurzgesagt space | `kit:claude-animation-skills` |
| lumtekvn/lumreels | 544 | SAFE | text to 9:16 in 100+ code-drawn styles | not held (candidate) |
| hassancs91/claude-faceless-shorts-creator | 429 | SAFE | faceless Shorts factory, pure-TSX Remotion | `kit:claude-faceless-shorts-creator`; ElevenLabs NOT ALLOWED HERE |
| 0xS4N4TG/papercut-explainer, haiderfarooq3/paper-reel | 162-274 | SAFE | cut-paper 9:16 explainers, word captions | `kit:papercut-explainer`, `kit:paper-reel` |
| SpaceZephyr/map-motion | 134 | SAFE | map flights, routes, region highlights (Amap base) | `kit:map-motion-12`, factory `fmt-vox-maps-explainer` |
| Chamanrajragu/purffle-shorts | 117 | SAFE | Python Shorts generator, stock footage | not held; Ollama/AI image paths NOT ALLOWED HERE |
| HeyChengC/bighead-collage | 92 | SAFE | big-head collage character story Shorts | not held (candidate) |

## Avatars (10)

All are presenter/lip-sync tools (HeyGen, MiniMax H3, cloud avatars): **NOT ALLOWED HERE** and off-format for
faceless channels. `modules/heygen` and `modules/avatar-video` stay reference only.

## Stories & animation (41)

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| lemomo-ai/lemo-opuscar | 25.8k | SAFE | 99 code-made film styles, each a style prompt + demo | `kit:lemo-opuscar` (vendor), factory `film-styles` |
| alchaincyf/huashu-art-motion | 8.3k | SAFE | 35 art styles, 9 narration grammars | `kit:huashu-art-motion` |
| JohnHeibel/ClaudeAnimationBase | 3.5k | SAFE | p5.js + p5.brush hand-painted cartoon, 31 acted emotions | `kit:claude-animation-base` |
| edenfunf/reelmimic | 2.1k | SAFE | rebuild a reference video's pacing, shots, transitions | `kit:reelmimic`, factory `motion-graphics/modules/reference-match.md` |
| ffroliva/gflow-cli | 1.5k | SAFE | Flow (Veo/Imagen) from the CLI | not held; Flow already covered by noter2 |
| JamesDimachkie/make-the-film | 560 | SAFE | short film with picture and sound in sync from an open brief | not held (candidate) |
| kelano86/what-if-animation | 454 | SAFE | 15-25 s What If episode, SVG + Remotion | `kit:what-if-animation`, factory `fmt-what-if` |
| mromidev/claude-blender-skills | 298 | SAFE | realistic Blender shots | `kit:claude-blender-skills`, factory `blender-3d` |
| BetaVersionHQ/beta-version-blox-studio, -toon-studio | 41-42 | SAFE | 9:16 blocky / cartoon shorts in Blender | `kit:beta-blox-studio`, `kit:beta-toon-studio`, factory `fmt-blocky-story`, `fmt-cartoon-short` |
| kodlaciz/yumurta-stili | 94 | SAFE | 2D egg-head characters in a 3D world, measured style | not held (candidate; same idea as `fmt-cartoon-short`) |
| yoruuuchan/create-blender-story-video | 96 | SAFE | resilient Blender story production, monitoring, 4K delivery | not held (candidate) |

## Motion graphics (44)

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| diffusionstudio/lottie | 5.9k | SAFE | production Lottie animations | `kit:lottie-skill`, `modules/lottie-bodymovin` |
| alexgreensh/anidoodle | 2.7k | SAFE | deterministic code art and scored films | `kit:anidoodle` |
| pyang5166/gbro-collage-broll | 2.1k | SAFE | halftone paper-collage B-roll | `kit:gbro-collage-broll`; Gemini Omni step uses existing subscription only |
| deenukhan/animation-styles | 344 | SAFE | 39 styles of one 5 s film | `kit:animation-styles` |
| iart-ai/kinetic-typography-skills | 47 | SAFE | beat-synced kinetic type | `kit:iart-kinetic-typography`, factory `fmt-kinetic-text` |

## Scripts & learning (10)

| Repo | Stars | Grade | Technique | Ours |
|---|---:|---|---|---|
| jtydhr88/screenwriting-skills | 2.3k | SAFE | screenwriting and dramaturgy | `kit:screenwriting-skills`, factory `script` |
| sharon-laicc/viral-video-decomposer | 16 | SAFE | shot-by-shot teardown of viral shorts into a production blueprint | not held (candidate) |
| adityaarsharma/youtube-marketing-skills | 94 | SAFE | 21 YouTube growth commands + channel MCP | not held; covered by `modules/yt-*`, factory `youtube-growth` |
| gnipbao/minimax-h3-video-reverse-skill | 355 | SAFE | reverse-engineer prompts for MiniMax H3 | NOT ALLOWED HERE (pay-per-use video model) |

## Music videos (22)

Off-format for our channels. Kits held: `kit:pdoom-video`, `kit:paint-mv-p5brush` (p5.brush painted look, reusable
for 2D style). Suno/Midjourney/MiniMax pipelines (`ancient-rap-battle`, `lyric-mv-kit`) are NOT ALLOWED HERE.

## Sources

`zhuyansen/awesome-claude-video-skills` README.md, LICENSE (CC0 1.0 for the list text), data/skills.json
(generated 2026-12-05); coverage checked against `engines/claude-animator/references/CATALOG.md` and the YT factory
`.agents/skills/` tree on 2026-12-06.
