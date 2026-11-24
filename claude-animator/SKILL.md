---
name: claude-animator
description: Use for making an animated video yourself in code (stick-figure Shorts, toon-3D shorts, 2D long-form, explainers, what-if stories) and handing the finished MP4 to the noter2 bot, which masters, QC-checks, pre-clears, queues, schedules and uploads it like its own. One merged playbook over 50 animation kits in ~/.claude/animator-lib. Triggers - "make a video/short/animation for <channel>", "animate this yourself", "stickman video", "ship it to the bot".
---

# claude-animator: Claude animates, the bot publishes

Pipeline: **idea -> script -> bot voice + word timings -> shots in code -> stills QA -> render -> ship to bot**.
Every frame is code (canvas, SVG, three.js, Remotion). No image or video model is needed.

- Glue script: `python ~/.claude/skills/claude-animator/scripts/animator.py` (below: `A`).
- Kit library: `~/.claude/animator-lib/` (1.4 GB, every source kit unpacked). Catalog: `references/engines.md`
  (which engine for which job) and `references/sources.md` (every SKILL.md in the library).
- Bot: `production.ingest_external` (MCP tool `mcp__noter2__production_ingest_external`, or `A ship`).

## 1. Pick channel, format, engine

| Channel | Language | Slots/day (long/short) | Default engine |
|---|---|---|---|
| `main` (GTA 6) | en | 2 / 8 | stick2d Short; long-2d for longs |
| `redline` (cars) | en | 0 / 2 | stick2d Short |
| `infamous` (anime craft) | en | 0 / 3 | stick2d Short |
| `social_cz` (psychology) | cs | 0 / 3 | stick2d Short |
| `nightferry` (deep sea) | en | 1 / 1 | long-2d, stick2d Short |
| `learning_cz` (exams) | cs | 10 / 1 | NotebookLM series stays with the bot; Shorts stick2d |

Bot gates the video must pass (same as the bot's own):
- Short: <= 60 s (aim 25-45 s), 1080x1920, spoken words 55-110 (en) or 45-90 (cs).
- Long: >= 480 s, 1920x1080.
- Master -14 LUFS, true peak <= -1 dBTP (ingest re-masters; do not pre-limit hard).
- No frozen picture, no black frames, no forbidden niche terms, script not a near-duplicate of a past one.
- A channel with 0 slots of a format rejects it (RULE-001).

Engine `stick2d` (canvas stick figures, 9:16, wired into `A`) is the default. Any other engine from
`references/engines.md` works too: follow that kit's own SKILL.md, then ship its MP4 with `A ship --media`.

## 2. Script

Formula (30-40 s): hook in line 1 (a paradox or "what if", stated as fact, key object on screen in 2 s) ->
the common belief -> turn on "But" -> 2-3 escalating beats -> one beat that shows the mechanism -> payoff that
answers the hook, last words = the twist.
- One idea per sentence, 3-12 words, contractions, numbers as words. Every line must be a picture.
- Every fact is checked against a primary source before it is written; hedge theories.
- Original cast and story. Never a real living person, a brand mascot, or another channel's characters,
  title or layout.
- Read the channel playbook first: `A bot strategy.get_active_playbook '{"channel_key":"<key>"}'`.

`script.json` in the reel folder = JSON list, one sentence per entry.

## 3. Voice and timing (bot voice, no Whisper)

```
A new <slug>                  # reel folder in ~/.claude/animator-work/<slug> from the stick2d template
# write script.json
A voice <slug> <channel_key>  # bot tts.synthesize: channel voice -> audio/vo.wav, web/words.js, cue table
```
The cue table prints each sentence with start/end seconds and start frame (30 fps). Never type a time by
hand: every shot and action is anchored to a word time from `audio/words_new.json`. Never re-time,
stretch or trim the voice afterwards. Local Whisper is forbidden here; kits that ask for Whisper or
ElevenLabs alignment take these bot timings instead.

## 4. Shots (stick2d: rewrite `web/shots.js`)

`SHOTS.push({start, end, tr, draw(ctx, lt, t)})` in voice seconds; `tr` is `'whip'` or `'cut'`.
Rig, hats, faces, arm IK: `web/chars.js`. Sets and props: `web/env.js` (add new ones in `env2.js`, list it
in `web/index.html`). Helpers (`kf`, easing, shapes): `web/lib.js`. Captions come from `words.js`.

Direction rules (merged from every kit; each came from a rejected render):
- **Sound-off test.** Characters, props, light and camera act out every sentence literally. No fact
  cards, title cards, chips, meters or floating labels. In-scene text only on a prop, one short piece.
- **Shot rhythm (Short).** 10-14 setups, most 2-4 s, none under 1 s or over 6 s; the mechanism shot is
  the longest. Vary size every cut: hook medium close-up -> wide -> two-shot -> insert on the key object ->
  reaction close-up -> payoff wide. Fastest in the first 40 %, calmer for the payoff.
- **Camera never still.** Every shot has one slow eased push (1.00 -> 1.04-1.14) or drift; pushes
  outnumber pulls 2:1. Moves start 2-6 frames before their word. Shake only on a real impact, decays
  in 0.5 s. Long-form is the opposite: holds of 3-6 s, classic coverage, no whips.
- **Acting.** Anticipation -> overshoot -> settle. Blinks, breathing and one secondary motion always on.
  Walk phase = distance travelled (no foot sliding). Feet on a surface with a contact shadow. Props are
  held in the hand, carried in or revealed, never popped in. Nothing passes through solid things.
- **Look.** Same ink weight on every character, one costume colour per character, one motivated light
  per shot, warm against cool, something always moving in the air. 12+ purposeful props per set.
- **Captions.** 1-2 lowercase words, white with dark outline, swapped on word onsets, at ~70 % height.
  Faces at 30-45 % height, key props out of the caption band (y 1250-1420 of 1920) and inside x 100-980.
- **Determinism.** A frame is a pure function of its number: no `Math.random`, `Date.now`.
- **No repeats.** Adjacent shots never share layout, camera move, transition and action.

## 5. Stills before render

```
A stills <slug> 1.5,4.2,9.0,...   # one per shot middle + each transition and key action
```
Read every JPG. Fix before rendering: face under a caption, prop floating, limb through a table, empty
frame, mirrored text, a shot that does not read without sound. Rendering is slow, looking is fast.

## 6. Sound and render

Edit the cue table in the reel's `audio.py` (synthesised music + SFX, placed in voice seconds):
music is a quiet underscore ~14 dB under the voice that stops at the twist; SFX only on visible events
(under 8 per 20 s), in the pause after the word, never on it; the voice always dominates.
```
A render <slug>               # mix -> picture -> <reel>/<slug>.mp4 (about 13 s of render per video second)
```
Run it in the background for anything over a few seconds. Then check duration and a 1 fps contact sheet.

## 7. Ship to the bot

```
A ship <slug> <channel_key> --title "..." --description "..."      # add --format long --media <mp4> for longs
```
The bot copies the file into its own job folder, re-masters to -14 LUFS, runs F-D7 media QC and F-I7
pre-clearance, builds SEO (with `--channel-id UC...`) and enqueues the episode. Result statuses:
`READY_FOR_REVIEW` (queued), `BLOCKED_BY_MEDIA_QC`, `BLOCKED_BY_PRECLEARANCE`, `BLOCKED_TOO_LONG`,
`BLOCKED_TOO_SHORT`. On a block: read `media_qc_failures` / `preclearance_detail` in the job's
`manifest.json`, fix the reel, ship again. A rejected script (word count, niche term) fails before any work.

After `READY_FOR_REVIEW` the episode is an ordinary queue item: slot, approval, publishAt and upload follow
the bot's own path (`queue.list`, `schedule.claim_slot`, `approval.request`, `queue.publish_next`).
Never approve your own episode, never call the uploader directly, never skip pre-clearance.
Title: <= 100 chars, no clickbait the video does not pay off. The video is synthetic media; the bot sets
the disclosure.

## Limits to state honestly
- Claude cannot hear audio: levels are set by rule and measured by the bot; the user's ears are final.
- `stick2d` render is single-process (~2.4 frames/s at 1080x1920).
- Kits that call paid generators (Atlas Cloud, Seedream, Flow image steps) or need Blender are reference
  material unless the user asks for them; the bot's own `fleet.*`, `flow.*`, `tts.*` actions replace their
  API calls.
