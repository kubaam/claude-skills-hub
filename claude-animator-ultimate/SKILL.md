---
name: claude-animator-ultimate
description: "Use for making narrated cartoon / stickman Shorts entirely from code (RicksClips-style story, explainer or what-if video, 'make a video', 'animate this', 'stickman short', 'cartoon short'). One CLI (scripts/studio.py) turns a JSON spec into a vertical MP4: Python-drawn 2D characters in a Blender toon world, edge-tts narration, synthesized music and SFX, burned captions, script/retention lint, QA and pacing gates. Works from any coding agent."
---

# claude-animator-ultimate: narrated cartoon Shorts from code

What it is: a deterministic studio. You write one JSON film spec (cast, sets, one shot per narration sentence).
`scripts/studio.py` validates it, runs a retention director pass, narrates it with edge-tts, plans every shot in
Python (character motion, poses, faces, camera paths), renders the toon-shaded 3D world with Blender (built from
code in `scripts/blender/build.py`), composites flat 2D character cards drawn in Pillow, adds synthesized music and
SFX, burns captions, encodes H.264 and runs QA + pacing gates. No asset packs, no image or video models. The only
network use is edge-tts (narration text only).

Default output: 1080x1920, 30 fps, English narration (`en-US-AndrewMultilingualNeural`). The user writes Czech;
videos stay English unless asked otherwise.

## Quick start

```bash
cd ~/.claude/skills/claude-animator-ultimate
python -X utf8 scripts/studio.py doctor                       # deps, ffmpeg, Blender, GPU, fonts, write access
python -X utf8 scripts/studio.py new work/my-short.json --template story   # or explainer | whatif
python -X utf8 scripts/studio.py validate work/my-short.json  # schema + lint + hook/script scores
python -X utf8 scripts/studio.py validate work/my-short.json --voice       # same, timed by the real TTS voice
python -X utf8 scripts/studio.py storyboard work/my-short.json work/my-short.png
python -X utf8 scripts/studio.py make work/my-short.json --final           # MP4 + report.json + contact sheet
```

`new` copies a finished, fact-checked example (`examples/story-30s.json`, `explainer-45s.json`, `whatif-30s.json`)
that already passes every pre-render gate; replace its script, cast, sets and shots.

## Commands (`python -X utf8 scripts/studio.py <cmd>`)

| command | does | exit |
|---|---|---|
| `doctor` | PASS/WARN/FAIL table: Python, Pillow, numpy, jsonschema (optional), edge-tts, ffmpeg/ffprobe, Blender, GPU, fonts, write access, schema | 1 on FAIL |
| `schema [--json]` | path of `schema/film.schema.json` (or its JSON) | 0 |
| `new OUT.json [--template story\|explainer\|whatif] [--overwrite]` | write a gate-passing starter spec | 1 if OUT exists |
| `validate SPEC [--voice]` | schema + reference errors with field paths, script lint, shot lint (after the director pass), hook and script scores, top 5 fixes; `--voice` times shots with real TTS | 1 on any error or score < 70 |
| `direct SPEC [-o OUT]` | write the director-pass spec (`<spec>.directed.json`) and list every change | 1 on spec errors |
| `storyboard SPEC OUT.png` | middle frame of each shot (Blender, preview size) in one labelled sheet | 1 on failure |
| `make SPEC [--out DIR] [--final] [--force] [--shots 0,2]` | full render to `DIR/<title-slug>.mp4` (default `examples/_out/<spec name>/`), `report.json`, `contact.png`; prints QA and pacing gates. Blender shots are cached; `--shots` re-renders those indices | 1 lint/render error, 2 QA or pacing FAIL |
| `qa MP4 [--spec SPEC]` | QA gates + pacing gate + `<mp4>.contact.png` on any rendered video | 1 on FAIL |
| `poses`, `expressions`, `accessories`, `sets`, `sfx`, `moods` | the vocabularies a spec may use (`sets` lists every item type with its fields and defaults) | 0 |
| `search`, `read`, `ship` | passed unchanged to `scripts/animator-ultimate.py` (kit/doc knowledge base search, read a doc, ship an MP4 to the noter2 bot) | its exit code |

## Production workflow (follow in order; every step is a command)

1. **Topic.** Pick a story with a person, a strange visible act and a number (story), a "why" fact (explainer) or a
   hypothetical with real physics (whatif).
2. **Fact check.** Confirm every fact in two independent sources; keep the URLs. Dramatised lines only for unnamed
   characters; never invent a quote for a named real person.
3. **Script by beat rules** (`references/authoring-guide.md` section 9): HOOK -> SETUP -> DOUBT -> ESCALATE ->
   REVEAL ("You see, ...") -> PAYOFF. 30 s ~ 100-112 words / 8 shots, 45 s ~ 135-150 / 10, 60 s ~ 185-200 / 13-14.
4. **Spec.** `new` from the closest template, then write cast, sets and shots (authoring guide sections 2-8).
5. **Validate** until `=> PASS` with hook >= 70 and script >= 70; then `validate --voice` until PASS (raise
   `voice.rate`, cut commas, merge short sentences when `word_count` fails).
6. **Direct.** Read `direct` output; resolve every `warn:`; if it swapped a camera type, choose the rotation yourself.
7. **Storyboard review.** Every frame readable in half a second: hook shows the person and the object, subjects
   framed (not cut, not tiny, not inside a wall), reveal lit night/golden, no repeated angle.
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
| QA | `stickstudio/qa.py` | resolution, fps, duration, audio present, -14 +-1 LUFS, true peak <= -1 dBTP, no black > 0.1 s, no frozen >= 0.4 s, no flicker stride |
| pacing | `retention.pacing` | dead < 5 %, overload < 3 %, 4-9 events per 10 s, longest dead <= 1.5 s, the hook second moves, a >= 1 s breath after the reveal |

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
| render killed or slow | `make --shots 3` re-renders one shot; previews use `quality: preview`; Blender runs up to 4 shots in parallel |

## File map

| path | what |
|---|---|
| `scripts/studio.py` | the CLI above (single entry point) |
| `scripts/stickstudio/` | engine: `spec.py` (schema + references), `lint.py`, `retention.py` (scores, director, pacing), `plan.py` (timing, camera, actor paths), `render.py` (make, storyboard), `blender.py` (cards, Blender subprocess), `figure.py`/`rig.py`/`poses.py`/`pose3d.py`/`actions.py` (characters and motion), `captions.py`, `fx.py`, `voice.py` (edge-tts), `music.py`, `sfx.py`, `mix.py`, `qa.py`, `draw.py`, `ease.py` |
| `scripts/blender/build.py` | runs inside Blender: builds sets, toon materials, ink, lights, camera, character cards from a plan JSON |
| `schema/film.schema.json` | the spec contract |
| `examples/` | `story-30s.json`, `explainer-45s.json`, `whatif-30s.json` (templates), `test-2shot.json` (test fixture); renders go to `examples/_out/` |
| `references/authoring-guide.md` | field-by-field spec guide, cameras, sets catalogue, beats, word budgets, worked examples, gate messages |
| `references/any-ai-prompt.md` | copy-paste master prompt for any coding agent |
| `references/retention-rules.md` | retention scoring, director budget, pacing gate thresholds |
| `references/look-research.md` | measured look and story rules from the reference genre |
| `scripts/animator-ultimate.py` | knowledge-base CLI over the animator kits (`search`, `read`, `ship`, ...) used via delegation |
| `scripts/qa/flicker.py`, `scripts/audio/`, `scripts/reverse/` | flicker gate, SFX decision/gain helpers, reference-video teardown |
| `scripts/ricks3d_*`, `references/ANY-AI-RICKS3D-PROMPT.md` | a separate pipeline maintained elsewhere; not part of `studio.py` |
| `tests/` | `python -X utf8 tests/test_<name>.py` each; `test_blender.py` and `test_film.py` need Blender |
