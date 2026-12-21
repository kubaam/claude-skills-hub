---
name: claude-animator
description: "Use for making narrated cartoon / stickman videos entirely from code: vertical Shorts (<= 60 s) and vertical long-form (>= 8 min, chapters) - RicksClips-style story, explainer or what-if ('make a video', 'animate this', 'stickman short', 'cartoon short', 'long cartoon video'). One CLI (scripts/studio.py) turns a JSON spec into an MP4: Python-drawn 2D characters with outfits, props and cartoon acting in a closed, auto-dressed Blender toon world (92 set pieces), fitted edge-tts narration, stereo music with chapter moods, SFX and auto foley, burned captions, script/retention lint, closed-world, QA and pacing gates. Works from any coding agent."
---

# claude-animator-ultimate: narrated cartoon videos from code

What it is: a deterministic studio. You write one JSON film spec (cast, sets, one shot per narration sentence; long
form groups the shots into chapters). `scripts/studio.py` validates it, runs a retention director pass, narrates it
with edge-tts at a fitted rate, plans every shot in Python (cameras, cartoon takes, faces, lip-sync, story-prop
states), closes and dresses every set (ground to the horizon, location props, background extras, living motion),
renders the toon-shaded 3D world with Blender (`scripts/blender/build.py` + 72 kit props in `kit_props.py`),
composites 2D character cards drawn in Pillow, adds stereo music (chapter moods, stingers on beats, silence before
punchlines), word-timed SFX and auto foley, burns captions, encodes H.264 and runs closed-world, QA and pacing gates.
No asset packs, no image or video models. The only network use is edge-tts (narration text only).

Formats (`format.kind`, user rule 2026-11-25): `short` = vertical 1080x1920, hard max 60 s, ideal 25-45 s, default
~35 s (~105 words); `long` = vertical 1080x1920, hard min 8 minutes (~1,500 words), chapters, a re-hook every 60-90 s.
30 fps, English narration (`en-US-AndrewMultilingualNeural`). The user writes Czech; videos stay English unless
asked otherwise.

## One prompt, any model (even a small one)

The craft lives in code, so the writer only fills a small form. A weak model, a strong model or a person all get
the same cameras, sets, acting, gates and render. Only the story text depends on the writer, and the loop holds
that to hook >= 85 and script >= 85.

```bash
# topic -> proven facts -> brief -> composed spec -> every gate -> storyboard -> MP4 + upload package
python -X utf8 scripts/studio.py auto "Emu War Australia" --llm-cmd "<command that reads a prompt on stdin>"
#   or: STICKSTUDIO_LLM_URL=http://host/v1 STICKSTUDIO_LLM_MODEL=... STICKSTUDIO_LLM_KEY=... studio.py auto "..."
#   this machine: Gemini web app through nOTERINO (owner's accounts, ~25 s per call, NOTER_HOME to move it)
#   --llm-cmd "python -X utf8 scripts/llm_adapters/noter_gemini.py"
# no model in the loop: any AI (or you) fills the form, the studio does the rest
python -X utf8 scripts/studio.py brief-form > form.txt
python -X utf8 scripts/studio.py auto --brief my-brief.json   # prints exact fixes when the brief needs any
```

1. **Research (`stickstudio/auto.py`).** The code fetches the Wikipedia article. The model picks facts and copies a
   quote; a paraphrased quote is snapped back to the source words. Each fact is then confirmed on a second website
   from the article's references or from `--source URL`. A topic with no fetchable second source fails loudly; it
   never ships unproven facts.
2. **Brief (`stickstudio/brief.py`, example `examples/briefs/comet.json`).** The model writes one sentence per beat
   and picks place, cast role, action, feeling, story prop and story objects, all from fixed lists. Near-miss words
   are mapped by code (`building` -> `town`, `shoot` -> `point`). The model is only re-asked about real problems.
3. **Rewrite loop.** The best draft so far goes back to the model with its top four problems. Fix hints are stripped
   of sample phrases, because small models paste them in as facts. The problems come from the validator, the hook
   score parts, the word budget and a check that every spoken number comes from a proven fact. Default 8 rounds.
4. **Compose (`stickstudio/compose.py`).** Deterministic: a camera per beat (never the same twice), insert lenses on
   story props, role looks, the story objects behind the action, acting and takes, prop changes on the word, light
   per beat, music mood.
5. **Gates.** Fact gate (`stickstudio/facts.py`), then every validate gate, then the storyboard world gates, then
   make with QA, pacing and package.

Live runs with a fast free model: Emu War and Great Molasses Flood pass every gate (hook 85-88, script 87-97).

## Quick start

```bash
cd ~/.claude/skills/video-master-studio/engines/claude-animator
python -X utf8 scripts/studio.py doctor                       # deps, ffmpeg, Blender, GPU, fonts, write access
python -X utf8 scripts/studio.py new work/my-short.json --template story   # or explainer | whatif | long
python -X utf8 scripts/studio.py validate work/my-short.json  # schema + lint + hook/script scores
python -X utf8 scripts/studio.py validate work/my-short.json --voice       # same, timed by the real TTS voice
python -X utf8 scripts/studio.py storyboard work/my-short.json work/my-short.png
python -X utf8 scripts/studio.py make work/my-short.json --final           # MP4 + report.json + contact sheet
```

`new` copies a finished, fact-checked example (`examples/story-30s.json`, `explainer-45s.json`, `whatif-30s.json`,
`long-8min.json`) that already passes every pre-render gate; replace its script, cast, sets and shots.
`examples/demo-short.json` is the reference Short with every feature on (outfits, takes, story states, dressing).

## Commands (`python -X utf8 scripts/studio.py <cmd>`)

| command | does | exit |
|---|---|---|
| `doctor` | PASS/WARN/FAIL table: Python, Pillow, numpy, jsonschema (optional), edge-tts, ffmpeg/ffprobe, Blender, GPU, fonts, write access, schema | 1 on FAIL |
| `schema [--json]` | path of `schema/film.schema.json` (or its JSON) | 0 |
| `new OUT.json [--template story\|explainer\|whatif] [--overwrite]` | write a gate-passing starter spec | 1 if OUT exists |
| `validate SPEC [--voice]` | schema + reference errors with field paths, script lint, shot lint (after the director pass), hook and script scores, top 5 fixes; `--voice` times shots with real TTS | 1 on any error or score < 70 |
| `direct SPEC [-o OUT]` | write the director-pass spec (`<spec>.directed.json`) and list every change | 1 on spec errors |
| `storyboard SPEC OUT.png [--chapters 0,2] [--shots 0,3]` | middle frame of each shot (Blender, preview size) in one labelled sheet + closed-world check; `--chapters` = only those long-form chapters, timed without TTS | 1 on failure |
| `make SPEC [--out DIR] [--final] [--force] [--shots 0,2]` | full render to `DIR/<title-slug>.mp4` (default `examples/_out/<spec name>/`), `report.json`, `contact.png`; prints QA and pacing gates. Blender shots are cached and resume after a crash; long form encodes and premixes one segment per chapter; `--shots` re-renders those indices | 1 lint/render error, 2 QA or pacing FAIL |
| `package SPEC OUT_DIR [--video MP4]` | titles from the viral templates, description (+ fact source), hashtags, tags, cover 1080x1920 and thumbnail 1280x720 from the best frame | 1 on failure |
| `qa MP4 [--spec SPEC]` | QA gates + pacing gate + `<mp4>.contact.png` on any rendered video | 1 on FAIL |
| `auto "TOPIC" \| --brief B.json [--llm-cmd CMD] [--format short\|long] [--style S] [--rounds 8] [--source URL] [--no-render] [--final]` | one prompt -> film: research with proven facts, brief, compose, every gate, storyboard, make, package (work dir `examples/_out/auto/<topic>/`) | 1 on any failed step (log says which and why) |
| `brief-form` | the fill-in form a model completes for `auto --brief` | 0 |
| `poses`, `expressions`, `accessories`, `sets`, `sfx`, `moods` | the vocabularies a spec may use (`sets` lists all 92 item types, build.py + kit props, with their fields and defaults) | 0 |
| `search`, `read`, `ship` | passed unchanged to `scripts/animator-ultimate.py` (kit/doc knowledge base search, read a doc, ship an MP4 to the noter2 bot) | its exit code |

## Production workflow (follow in order; every step is a command)

1. **Topic.** Pick a story with a person, a strange visible act and a number (story), a "why" fact (explainer) or a
   hypothetical with real physics (whatif).
2. **Fact check.** Confirm every fact in two independent sources; keep the URLs. Dramatised lines only for unnamed
   characters; never invent a quote for a named real person.
3. **Script by beat rules** (`references/authoring-guide.md` section 9): HOOK (one of three proven shapes) ->
   optional "You see," BRIDGE -> SETUP -> DOUBT -> ESCALATE with a number ladder -> REVEAL ("You see," at 65-88 %) ->
   karma PAYOFF that ends on impact. Short ~35 s ~ 105 words / 8-9 shots; long >= 8 min ~ 1,500 words in 5-8
   chapters of 60-90 s (section 13).
4. **Spec.** `new` from the closest template, then write cast, sets and shots (authoring guide sections 2-8).
5. **Validate** until `=> PASS` with hook and script >= 85 (gate 70); then `validate --voice` (real fitted read;
   cut words when `audio/voice_fit.json` says the script does not fit at +15 %).
6. **Direct.** Read `direct` output; resolve every `warn:`; if it swapped a camera type, choose the rotation yourself.
7. **Storyboard review.** Every frame readable in half a second: hook shows the person and the object, subjects
   framed (not cut, not tiny, not inside a wall), the hero props in frame, land under anything flying, reveal lit
   night/golden, no repeated angle; `closed_world` and `ground_visible` print PASS.
8. **Make** with `--final`. Must print `=> PASS` (QA + pacing). On FAIL fix the spec and re-run; cached shots are
   reused.
9. **Deliver** the MP4, `report.json`, the contact sheet, title, description and the fact list with sources. Ship to
   noter2 (`studio.py ship MP4 CHANNEL --title ... --description ...`) only when the user asks.

Any AI can run this loop: paste `references/any-ai-prompt.md` into Claude, Codex, Gemini CLI or OpenCode.

## Gates (all in code; `--force` skips only the pre-render ones and is never for delivery)

| gate | where | pass |
|---|---|---|
| schema + references | `stickstudio/spec.py` | every id, pose, expression, sfx, word anchor resolves; errors carry paths like `shots[2].camera.look_at` |
| script lint | `stickstudio/lint.py` | 3.15-4.07 words/s, hook 5-18 words with a number, no question/year/CTA/intro/moral/banned word/AI slop, last sentence <= 25 words, >= 2 numbers, "You see," in `story` |
| shot lint | `stickstudio/lint.py` | shot <= 6 s, known camera, no camera twice in a row, >= 4 types over 8+ shots |
| hook + script score | `stickstudio/retention.py` | hook >= 70 and script >= 70 (visual, escalation, doubter, reveal, payoff, curiosity, pacing, sentence length) |
| director pass | `retention.direct_with_changes` | fills camera moves, continuity glides, reveal sting + roll + music stop, payoff ding, whoosh on real cuts, one punch/accent per shot, caption keywords; min 1.5 s between interrupts |
| format | `lint.lint_format` | short <= 60 s (warn outside 25-45 s); long >= 480 s, chapters, a re-hook every <= 90 s, final reveal after 65 %, >= 4 sets, a 2.6-3.5 words/s read |
| QA | `stickstudio/qa.py` | resolution, fps, duration, audio present, -14 +-1 LUFS, true peak <= -1 dBTP, no black > 0.1 s, no frozen >= 0.4 s, no flicker stride |
| closed world | `build.world_check` -> `render.world_gates` | every rendered frame ray-cast: <= 0.4 % of camera rays may look into a hole below the horizon; no shot that shows only sky; no sky inside a room (`indoor_closed`) |
| looks | `render.sky_lookalike`, `render.view_gates` | near surfaces below the horizon never read as sky (pale clear-sky gamut or the frame's own sky); no solid between the lens and the shot's target (`subject_visible`); no frame > 80 % one flat colour (`frame_detail`) |
| facts | `stickstudio/facts.py` (`auto`) | every quote is on its page, the claim's numbers too, 2 different websites per fact, every spoken number backed |
| long QA | `render.make` | duration >= 480 s, chapters present, no dead span > 2 s |
| pacing | `retention.pacing` | short: dead < 5 %, 4-9 events per 10 s, longest dead <= 1.5 s; long: dead < 8 %, 2.5-9 events, <= 2 s; the hook second moves, a >= 1 s breath after the reveal; overload measured, warn-only |

## Hard rules

- **Everything from code.** No asset packs, stock footage, downloaded music/SFX/fonts beyond system fonts, no image or
  video generators. Worlds come from `build.py` builders, characters from `figure.py`, music from `music.py`, SFX
  from `sfx.py`.
- **Never hand-write Blender or drawing code for a film.** Express it in the spec; if the spec cannot, simplify the
  shot. Engine changes go into `scripts/stickstudio/` or `scripts/blender/build.py` with tests.
- **Restraint budget.** One idea per shot, one action per actor, one key pose change per beat, max one accent SFX and
  one zoom punch per shot, >= 1.5 s between pattern interrupts, max one shake per 15 s. Let the director place cues.
- **Never boring.** Every shot moves (no static holds), the hook opens mid-action on a close shot, every sentence
  names something visible, the pacing gate fails dead stretches.
- **True and our own.** Facts verified; our characters, palette and sets, not a copy of one channel's look
  (`references/look-research.md` lists the measured rules we follow).

## Troubleshooting

| symptom | fix |
|---|---|
| `doctor`: blender FAIL | install Blender (`winget install BlenderFoundation.Blender`) or set `BLENDER=<path to blender.exe>` |
| `doctor`: ffmpeg FAIL | `winget install Gyan.FFmpeg`, reopen the shell |
| `doctor`: edge-tts WARN | `pip install edge-tts`; without it set `"voice": {"enabled": false}` (music becomes the level reference) |
| `validate` passes, `make` fails `word_count` | real TTS is slower than the 3.6 words/s estimate: run `validate --voice`, raise `voice.rate` (+15 % to +30 %), cut commas, merge short sentences |
| `SPEC FAIL ... unknown pose/sfx/expression` | use a name from `studio.py poses/sfx/expressions` |
| `anchor 'word:x' names no word of this shot's text` | anchor a word that is in that shot's sentence |
| `size: 300 is not of type 'array'` on water/ground | leave `size` out (builder default 300/600 m) |
| storyboard frame is white or a wall | camera inside geometry or too close: set `camera.from` and `lens`, or move the actor / prop (scenery at larger Y than actors) |
| subject tiny in a wide | use `low`, `two_shot` or `mcu`; wides are for places |
| PACING dead_time / longest_dead | give that shot an action (walk/run/jump), a key pose on a word, or split the sentence |
| PACING overload / event_rate high | remove authored SFX, fx and shakes; let `direct` budget them |
| QA loudness / true_peak | re-run `make`; if it repeats, check `audio/mix.wav` and report a bug in `mix.py` |
| render killed or slow | re-run `make`: finished frames, segments and premixes are reused; `make --shots 3` re-renders one shot; previews use `quality: preview`; one Blender process at a time (two on one GPU crash EEVEE) |
| Blender exits 0xC0000005 in `eevee::Instance::render_read_result` | known Blender 5.3 crash: EEVEE motion blur with a dressed set (it is off by default; `STICKSTUDIO_MOTION_BLUR=0.35` opts in at that risk) or two Blenders on one GPU (`STICKSTUDIO_STILL_WORKERS` stays 1); `make` retries 4x and resumes from the last frame |
| `edge-tts failed ... TimeoutError` on long form | the service streams at ~real time: long narrations are read in 260-word blocks, 4 at a time, timeout 0.6 s/word; re-run (finished blocks are cached) |
| QA closed_world / ground_visible FAIL | keep the auto ground (`dress` not `none` on outdoor sets) and frame flying subjects from above (no `from` below them) |
| a frame looks empty | put the story's hero props (with `id`) where the storyboard camera sees them; `density` 1.5 for more dressing |

## File map

| path | what |
|---|---|
| `scripts/studio.py` | the CLI above (single entry point) |
| `scripts/stickstudio/` | engine: `spec.py` (schema + references + chapter flattening), `lint.py` (script, shots, format lengths), `retention.py` (hook families, scores, director, pacing), `plan.py` (timing, camera, takes, faces, story states), `dress.py` (closed world, set dressing, extras), `render.py` (make, segments, audio decisions, storyboard), `blender.py` (cards, Blender subprocess), `figure.py`/`rig.py`/`poses.py`/`pose3d.py`/`actions.py` (characters and motion), `captions.py`, `fx.py`, `voice.py` (edge-tts, fit_rate), `music.py`, `sfx.py`, `foley.py`, `mix.py`, `qa.py`, `package.py`, `draw.py`, `ease.py` |
| `scripts/blender/build.py`, `kit_props.py` | run inside Blender: sets, 72 kit props (story states, motion), toon materials, ink, lights, camera, cards, closed-world ray check |
| `schema/film.schema.json` | the spec contract |
| `examples/` | `story-30s.json`, `explainer-45s.json`, `whatif-30s.json`, `long-8min.json` (templates), `demo-short.json` (reference Short), `test-2shot.json` (test fixture); renders go to `examples/_out/` |
| `references/authoring-guide.md` | field-by-field spec guide, cameras, sets catalogue, beats, word budgets, worked examples, gate messages |
| `references/any-ai-prompt.md` | copy-paste master prompt for any coding agent |
| `references/retention-rules.md` | retention scoring, director budget, pacing gate thresholds |
| `references/look-research.md` | measured look and story rules from the reference genre |
| `scripts/animator-ultimate.py` | knowledge-base CLI over the animator kits (`search`, `read`, `ship`, ...) used via delegation |
| `scripts/qa/flicker.py`, `scripts/audio/`, `scripts/reverse/` | flicker gate, SFX decision/gain helpers, reference-video teardown |
| `scripts/ricks3d_*`, `references/ANY-AI-RICKS3D-PROMPT.md` | a separate pipeline maintained elsewhere; not part of `studio.py` |
| `tests/` | `python -X utf8 tests/test_<name>.py` each; `test_blender.py`, `test_film.py`, `test_kit.py` and the last test of `test_integration.py` need Blender |
