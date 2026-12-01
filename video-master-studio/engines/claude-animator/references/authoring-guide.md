# Authoring guide: writing a film spec any AI can render

This is the complete contract for `schema/film.schema.json`. Write one JSON spec, run
`python -X utf8 scripts/studio.py validate SPEC`, fix what it reports, then `storyboard` and `make`.
You never write Blender, Pillow or ffmpeg code: the studio builds the world, the characters, the voice, the music,
the SFX, the captions and the edit from the spec. Every rule below is enforced by a command; the command output is the
source of truth when this guide and the code disagree.

## 1. Mental model

- One shot = one narration sentence = one place, one camera, one action. The voice reads all sentences in one TTS
  pass; each shot lasts as long as its sentence (plus ~0.15 s lead and ~0.2 s tail, 0.6 s on the last shot).
- The world is a toon-shaded Blender scene built from `sets`; characters are flat 2D cards (drawn per frame in Python)
  standing in that world. Nothing is loaded from asset packs.
- A director pass (`studio.py direct`) runs before every render. It fills what you left unset (camera moves,
  continuity glides, SFX, zoom punches, caption keywords, music stop) under a restraint budget. Leave those fields
  unset unless you have a reason; author the story, the places, the acting and the camera type.
- The planner closes and dresses every set (`stickstudio/dress.py`): ground to the horizon, hills and drifting clouds
  outdoors, a floor under rooms, then props from a location palette, background extras, living motion (birds,
  windsock, flags, steam, blinking lights, a vehicle crossing) and a foreground parallax prop in every third shot.
  You author the hero props the story needs (the counter, the gauge, the truck); the dresser fills the rest.
- Story props change state on a word (`changes`: a gauge needle rises, counter digits roll, a crack grows, a cabin
  rips open, a truck drives off) and keep that state in later shots of the same set. Each change is heard on its
  frame without authoring a cue: rip = crash, crack = metal creak, counter = click, gauge = air hiss (skipped when
  an authored `sfx` sits within 0.3 s).

## 2. World conventions

- Units are metres. Z is up. Actors stand on the ground plane at `at: [x, y]`.
- Default character height 1.8 m (`cast.<id>.height`, 0.3-6). Camera presets scale with the subject's height.
- Every camera preset sits on the **-Y side** of its subject and looks toward **+Y**. So: put backgrounds (buildings,
  trees, fences, signs, hills) at larger Y than the actors, and keep the space at smaller Y (between actor and camera)
  empty. A prop 2 m in front of the lens becomes a blob.
- `yaw: 0` faces -Y, toward the camera (signs, buildings, boxes). A car or an airliner at yaw 0 is long along X.
- Several "locations" can share one set: place them along X (e.g. x = 0, 14, 30). A wide frame shows about +-4 m
  around its subject, so locations 12+ m apart never appear together.
- Consecutive shots in the same set become one continuous camera glide (`camera.continue`, added by the director);
  a set change is a real cut and gets a whoosh. Change set only when the story changes place.

## 3. Top-level fields

| field | type | default | notes |
|---|---|---|---|
| `$schema` | string | - | path to the schema; `studio.py new` sets it |
| `title` | string | required | also the output file name (slug) |
| `style` | `story` \| `explainer` | `story` | `story` requires a "You see," reveal (lint error otherwise) |
| `format` | `{kind, width, height, fps}` | short, 1080 x 1920, 30 | `kind`: `short` (max 60 s hard, ideal 25-45 s, default ~35 s) or `long` (min 8 min hard, chapters, section 13) |
| `fact_source` | string | - | the two sources; copied into the package description |
| `quality` | `preview` \| `final` | `preview` | `make --final` overrides to final (full Blender samples) |
| `voice` | `{enabled, voice, rate, sentence_pause}` | on, `en-US-AndrewMultilingualNeural`, `auto`, 0.25 s (long 0.4) | `auto` fits the slowest natural rate (-5..+15 %) to the 3.0 words/s budget (section 10) |
| `music` | `{enabled, mood, stop_at_shot, seed}` | on, `curious` | moods: `studio.py moods`; director sets `stop_at_shot` to the reveal |
| `captions` | `{enabled, keywords}` | on, `[]` | keywords are highlighted words; director adds one per sentence |
| `cast` | `{id: castMember}` | required | ids match `^[A-Za-z][A-Za-z0-9_-]{0,39}$` |
| `sets` | `{id: set}` | required | the places |
| `shots` | `[shot]` | `shots` or `chapters` | in narration order |
| `chapters` | `[{title, card, music, shots}]` | - | long form: each chapter's shots in order (flattened with a `chapter` marker) |

Videos default to English. Another language needs a matching edge-tts voice (e.g. `cs-CZ-AntoninNeural`), but the
script lint and hook scoring word lists are English, so non-English scripts score low.

### cast member

```json
"janitor": {"look": {"style": "cartoon", "shirt": "#2d6cdf", "pants": "#2b2f3a", "accent": "#f2b134",
                     "accessories": ["cap"], "proportions": "cartoon", "seed": 3}, "height": 1.8}
```

`look` fields: `style` (`cartoon` = bean head, plum ink, dot hands; `stick` = classic stickman), `shirt`, `pants`,
`accent` (accessory colour), `color` (ink), `head_fill`, `rim` (all `#rrggbb`), `head` (`outline`|`solid`),
`thickness` (0-0.2), `hands`, `feet`, `proportions` (`classic`, `chibi`, `tall`, `kid`, `cartoon`), `label`,
`accessories` (`studio.py accessories`: cap, tophat, crown, hair_spiky, hair_long, bow, glasses, sunglasses, tie, scarf,
cape, beard, mustache, headband, helmet, backpack, skirt, hood), `seed` (head wobble), and the wardrobe:
`outfit` (tunic, tshirt, suit, dress, lab_coat, hoodie, vest_hivis, uniform, robe, overalls, armor; `shirt` recolours
it), `palette` (up to 3 colours: main, second, third), `hair` (short, spiky, bob, ponytail, bald, curly) +
`hair_color`, `headwear` (cap, hardhat, beanie, tophat, crown, helmet, chef_hat, cowboy, headband, samurai_kabuto) +
`headwear_color`, `prop` held in every shot (phone, sign, sword, wrench, bucket, umbrella, coffee_mug, briefcase,
magnifier, pointer_stick, torch, money_bag, book, flag, box) + `prop_hand` (`f` near, `b` far) + `prop_text` (on a
`sign`) + `prop_color`. Cast `gait` (normal, bouncy, proud, heavy, sneaky, scared) gives every walk a personality.
Give every character a distinct outfit colour and one silhouette feature (hat, hair, prop) so viewers tell them
apart in 0.5 s. Kids: `proportions: kid`, `height` ~1.2.

### set

```json
"street": {"world": {"preset": "day", "fog": [40, 300]},
           "items": [{"type": "road", "start": [-60, 0.8], "end": [60, 0.8], "width": 5.0},
                     {"type": "sign", "at": [2.5, 3.4], "text": "EVERY\n39 FT", "size": [1.8, 1.0]}]}
```

`world`: `preset` (`day`, `golden`, `overcast`, `night`, `studio`), `sun_azimuth`, `sun_elevation` (-10..90),
`sun_strength`, `fog` `[near, far]` metres, `exposure` (-5..5). `items`: section 7. `dress`: the location palette
(airfield, test_facility, office, home, town, road, nature, beach, farm; inferred from the items when unset; `none`
turns dressing off), `density` (0-2, default 1; 0 = closed world only), `surface` (floor, grass, stone, wood, metal,
water: the footstep sound; default from the ground or room).

### shot

```json
{"text": "Then the escalator grabs his boot.",
 "set": "mall", "light": "golden", "transition": "cut",
 "camera": {"type": "insert", "look_at": "janitor"},
 "actors": [{"id": "janitor", "at": [0, 0], "pose": "surprised", "expr": "shocked", "action": "fall"}],
 "sfx": [{"name": "low_hit", "at": "word:grabs", "gain_db": -6}]}
```

Author at most one interrupt (a shake, an SFX hit or an fx) per shot. The director warns when two land within
1.5 s, even on the same word; a `shake_at` plus this hit, or an `impact` fx on "boot", would trip that warning.

| field | notes |
|---|---|
| `text` | one sentence, 8-17 words (or a 3-6 word punch). Lint caps a shot at 6 s (~17 spoken words) |
| `set` | a key of `sets` |
| `light` | per-shot light preset override (section 8) |
| `camera` | section 4 |
| `actors` | section 5; may be empty for pure environment shots (camera `look_at` a point) |
| `sfx` | `[{name, at, gain_db}]`, names from `studio.py sfx`, gain -40..12 dB. Usually leave to the director. A cue on the word of a pose key lands on the take's contact frame |
| `changes` | `[{id, at, dur, to}]`: a story prop changes state. `to`: `value` (gauge 0..1, counter number, hand_pump 0..1), `crack_len` 0..1 and `rip` 0/1 (airliner with `crack`), `at` [x, y] and `yaw` (move any item with an `id`). `dur` 0 = on the frame of the word |
| `beat` | hook, bridge, setup, doubt, escalate, rehook, reveal, payoff (a label; `rehook` counts for the long-form re-hook rule) |
| `chapter` | `{title, card, music}`: this shot opens a chapter (or use top-level `chapters`) |
| `fx` | `[{type, at}]`: `flash` (0.18 s), `impact` (0.28 s burst at the subject), `confetti` (2.5 s), `speed_lines` (0.6 s) |
| `transition` | how this shot is entered: `cut`, `fade` (0.4 s), `flash` (0.2 s, time jump), `wipe_left` (0.35 s), `iris` (0.45 s) |
| `duration` | seconds, overrides voice timing (only for shots without narration needs; avoid) |
| `split_at_word` | director hint only; the planner ignores it |

## 4. Camera

`camera.type` picks a preset; distances are in character heights H of the `look_at` actor (1 H = 1.8 m by default).

| type | distance / height / lens | move the director gives it | use it for |
|---|---|---|---|
| `mcu` | 2.1 H / 0.86 H / 50 mm, DOF | push_in | the hook (frame 1), dialogue, punch lines |
| `reaction` | 1.85 H / 0.88 H / 55 mm, from the left, DOF | push_in | doubter laughs, shock, the face after news |
| `insert` | 1.0 H / 0.75 H / 60 mm, DOF | push_in | a prop, a number on a sign, a detail (often `look_at` a point) |
| `two_shot` | 4 H (widens to fit both) / 35 mm | glide_left | who vs whom, setup, confrontation |
| `ots` | over the other actor's shoulder / 40 mm | glide_right | conversations, accusations (needs 2 actors) |
| `low` | 2.2 H / 0.33 H / 24 mm | push_in | power, triumph, escalation, payoff hero |
| `wide` | 8 H / 1.4 H / 24 mm | glide_right | place, journey, distance, scale |
| `env_move` | 6 H / 1.7 H / 28 mm | glide_right | establishing a world or an object without actors |
| `birdseye` | 4.5 H / 6.5 H / 30 mm | crane_down | maps, aftermath, "from above" beats |
| `pov` | from the other actor's eyes / 28 mm + vignette | push_in | threat or approach seen by a character (needs 2 actors) |

Other camera fields: `look_at` (actor id in this shot, or a world point `[x, y, z]`; default the first actor),
`from` (absolute camera position `[x, y, z]`, overrides the preset), `move` (`push_in`, `pull_out`, `glide_left`,
`glide_right`, `crane_up`, `crane_down`, `orbit`; `static` is replaced by the director: flat holds read as freezes),
`lens` (8-300 mm), `roll` (-30..30 deg; the director rolls 4.5 deg on the reveal only), `dof`, `shake_at` (one real
impact per 15 s at most), `punch_at` (zoom punch +4 % over 6 frames; the director places these), `continue`.

Solids (buildings, tanks, rooms, cars, airliners) block the lens: the planner pulls the camera toward its target
until nothing solid sits between them. So `look_at` a point in open air in front of a solid, never a point inside it
(a target inside a fuselage pulls the camera into the fuselage and the frame turns white). Large props (a 28 m
airliner) need `from` + `lens`: a preset distance of 6-8 H (11-14 m) is too close to show them whole.

Rules the director and lint enforce: the hook shot is a close type (else it becomes `mcu`); never the same type
twice in a row; never three of one size class in a row (close = mcu/insert/reaction/pov, medium =
two_shot/ots/low, wide = wide/env_move/birdseye). Plan the rotation yourself so the director does not have to swap
a type you chose for a reason. With 8+ shots use at least 4 types.

## 5. Actors and acting

```json
{"id": "farmer", "at": [0, 0], "to": [2.5, 0.3], "action": "walk", "facing": "auto",
 "pose": "explain", "expr": "happy", "keys": [{"at": "word:signs", "pose": "point_viewer", "expr": "joy"}]}
```

- `at` ground position; `to` destination for `walk`, `run`, `sneak` (required for those). Speed adapts so the actor
  arrives at ~85 % of the shot, within 0.6-1.6x the gait speed (walk 0.75 H/s, run 2 H/s, sneak 0.4 H/s per
  character height). For a 4 s shot that is 2.8-7.3 m of walking, 7-18 m of running.
- `action`: `none`, `walk`, `run`, `sneak`, `jump`, `wave`, `talk` (gesturing while speaking), `fall`, `nod`,
  `pump` (both arms work a lever, 1.1 strokes/s: put a `hand_pump` with `rate` 1.1 beside the actor), `work` (one arm
  hammers or turns). The hook actor must be mid-action (the director sets `talk`, or `walk` when `to` is set).
- `gait` overrides the cast member's walk style; `prop` (`none` = empty hands) and `prop_text` override the look's
  held prop for this shot.
- `mix`: a blended face `{"determined": 0.6, "angry": 0.4}` (overrides `expr`).
- `speaks`: lip-sync this actor (visemes A/E/O/M from the voice, mouth 2 frames ahead of the audio) during the shot's
  quoted words. Default: every `talk` actor, else the first actor of a shot whose text has a quote.
- `pose`: a name from `studio.py poses` (stand, front_stand, tpose, hands_hips, arms_crossed, confident, explain,
  present, point, point_up, point_viewer, wave, think, shrug, facepalm, phone, cheer, fist_pump, surprised, scared,
  sad, angry, bow, dejected, crouch, jump_air, star_jump, land, sit, sit_type, sit_floor, lie, knocked_out, fall_back,
  punch, punch_wind, kick, block, push, carry, reach, pull, sneak, hide, dance_a, dance_b, run_a, run_b), or
  `{"base": "point", "<rig angle>": degrees}` to tweak one joint.
- `expr`: `studio.py expressions` (neutral, happy, joy, laugh, sad, cry, angry, furious, surprised, shocked, scared,
  nervous, thinking, smirk, confident, bored, tired, love, embarrassed, dizzy, dead, determined, evil, sleep).
- `facing`: `auto` (faces its movement, else toward the shot's other actor), `left`, `right`, `camera`.
- `keys`: `{at, pose, expr, mix, take}`. A pose key is a cartoon take whose main move starts on `at`: `snap`
  (3 f anticipation, 5 f move to a 12 % overshoot, 8 f settle), `heavy` (7/9/12 f, squash on arrival), `double_take`
  (glance, stare, back, then the snap). Expressions change 2 frames before the word. After every take the pose is a
  moving hold (it never freezes). One or two keys per shot, on the word that motivates them.
- Automatic acting (no fields): blinks, eye darts every ~1.6 s during holds, a brow raise on caption keywords and
  numbers, spring follow-through of hair/tie/hat/flag on starts, stops and takes, one-frame smears on fast moves.

Acting rule: one readable pose per beat, changed on the key word. Two characters in a shot should face each other
(`facing` left/right) unless one addresses the viewer.

## 6. Time anchors

Every `at` (keys, sfx, fx, `shake_at`, `punch_at`) is either seconds from the shot start or `"word:<word>"`: the
first word of THIS shot's text whose letters/digits match, case-insensitive, punctuation ignored. `"word:3,057"` and
`"word:3057"` both match the token `3,057`. A word that is not in the shot is an error
(`anchor 'word:x' names no word of this shot's text`). Prefer word anchors: they follow the real voice timing.

## 7. Sets catalogue

`studio.py sets` prints all 92 item types with the fields their builders read (`field!` = required,
`field=default`). Common fields from the schema: `at`, `start`, `end`, `center` (`[x, y]`), `size` (1-3 positive
numbers), `yaw`, `z`, `scale` (kit props), `seed`, `text`, `color`, `id`. Extra fields are passed to the builder.
Give an item an `id` when a shot's `changes` animates it.

| type | key fields (defaults) | notes |
|---|---|---|
| `ground` | `kind` grass/dirt/sand/snow/asphalt/floor/field/stone, `blade_area` [x0,y0,x1,y1], `density` 70, `hills` 1.0 | grass blades only inside `blade_area`; keep it small (performance) |
| `road` | `start!`, `end!`, `width` 7 | put it under or behind the actors |
| `tree` | `at!`, `height` 6, `seed` | |
| `forest` | `center` [0,0], `radius` 70, `inner_radius` 20, `count` 30, `keep_clear` | a ring of trees around the action |
| `building` | `at!`, `size` [10,10,9], `color`, `roof` gable/flat, `roof_color`, `lit`, `yaw` | windows light up at night |
| `city` | `center` [0,60], `blocks_x` 6, `blocks_y` 3, `spacing` 16, `height_range` [7,30] | skyline background |
| `water` | `x`, `y`, `level` 0, `waves` 0.6, `color`, `rim` | 300 m square; leave `size` out (schema wants an array, the builder a number) |
| `mountains` | `distance` 350, `count` 9, `snow` true, `color`, `scale`, `arc_from`, `arc_span` | horizon |
| `hills` | `distance` 140, `count` 7, `color` | horizon |
| `fence` | `start!`, `end!`, `spacing` 2.5 | keep it behind actors (chest-high rails cut torsos) |
| `sign` | `at!`, `text` ("\n" = new line), `size` [2.4,1.2], `post` 1.4, `board`, `text_color`, `bulbs`, `yaw` | unlit face: numbers on signs stay readable. Put the hook number on a sign |
| `box` | `at!`, `size` [1,1,1], `material` wood/..., `color`, `yaw`, `id` | crates, desks, props |
| `car` | `at!`, `color`, `lights` 1.2, `yaw`, `id` | 4.4 m long along X |
| `rail` | `start!`, `end!` | railway track |
| `room` | `size` [8,8,3.2], `wall`, `wall2` | centred on the origin, back wall at +Y, open toward the camera. Use mcu/two_shot/reaction inside; a wide sits outside the room |
| `lamp_post` | `at!` | lights up at night |
| `rocks` | `center` [0,0], `count` 6, `radius` 6, `size_range` [0.3,1.2] | |
| `clouds` | `count` 8, `distance` 260 | add to every outdoor set |
| `airliner` | `at!`, `z`, `length` 28, `windows` round/square, `window_count` 14, `crack` (window index), `color`, `stripe`, `yaw`, `id` | |
| `tank` | `at!`, `size` [36,10,5] (inner w, d, wall height), `level`, `color` | open concrete water tank |

Kit props (scripts/blender/kit_props.py; every one takes `at!`, `z`, `yaw`, `scale`, `id`, `color`):

| group | types (story states / motion) |
|---|---|
| indoor | table, chair, sofa, bed, desk_lamp, shelf, cabinet, door (`open`), window, rug, tv, laptop, phone_prop, mug, bucket, crate (`text`), barrel, ladder, toolbox, potted_plant, poster (`text`) |
| street | street_lamp, traffic_light, bench, mailbox, fire_hydrant, trash_bin, crosswalk, bus_stop, signpost (`arrows`), billboard (`text`), traffic_cone, warning_sign (`text`) |
| vehicles | truck, bus, train_car, locomotive, boat, sailboat, bicycle, rocket, baggage_cart (move them with `changes` `at`) |
| nature | bush, flowers, rock_big, river (`path`), bridge, pond, palm_tree, pine_tree, snowman, emus (`count`, `radius`: a strutting mob) |
| special | podium, trophy (`text`), bank_vault (`open`), cannon, castle_wall, tent, campfire (flicker), tower_crane, wind_turbine (spins), hangar, control_tower (blinking beacon) |
| industry | pipes, gauge (state `value` 0..1 = needle), counter (state `value` = rolling digits, `label`), hand_pump (`rate` strokes/s, or state `value`), worker_lamp (blinks), steam (rises) |
| life | birds (circling flock, `z`), windsock (swings), flagpole (waves) |

Set recipe: a ground, one or two mid-ground anchors behind the actors (building, tree, sign, car), a horizon layer
(hills, mountains, city), clouds outdoors, and the hero props of the story with an `id`. The dresser adds the rest;
put a hero prop where the shot's camera sees it (check the storyboard). A flying subject is framed from above so land
fills the frame under it; the `closed_world` and `ground_visible` gates fail a hole below the horizon or a sky-only
frame.

## 8. Light per beat

| beat | light | why |
|---|---|---|
| hook, setup, escalation | `day` | clean, readable, colourful |
| drama, rivalry, sunset ending | `golden` | warm, long shadows |
| mystery, the reveal, explanation | `night` (or `golden`) | lint warns when the "You see," shot is lit `day` |
| interiors, labs, offices | `studio` | soft even light |
| time jump ("Later", "Hours later") | `transition: flash` | the director adds it when a sentence starts with a time jump |

Set the set's `world.preset` for its normal look and override per shot with `light`.

## 9. Story beats and word budgets

Beat template (story and what-if; explainers use the same skeleton with facts as escalation), from
`references/viral-playbook.md` (10 RicksClips scripts with 11-35M views):

1. HOOK (shot 0): 5-18 words, a statement in one of three proven shapes (`score_hook` gives them the family points):
   `A <role> <odd act on an object>` / `He <did an odd act>` ("He put a bronze ball in a dragon's mouth..."),
   `If you <ordinary act>, <extreme consequence>`, or `<Rule>. Yet <contradiction>.` (two sentences, the second opens
   with Yet/But). A tension word (but, never, only, without, whole, until). A number is a +5 bonus, not a rule. Never
   starts with How/What/Why/Did you/Imagine/Ever/So/Today/Here's; no question, no year, no filler.
2. BRIDGE (optional, sentence 2): `You see, <the world in one line>` takes the viewer from the hook into the setup.
3. SETUP: who vs whom, where, what is at stake. Every sentence names something visible (an object, a role, a number).
4. DOUBT: a mocking quote in quotation marks (<= 14 words), plus a second joke (another quote, or laughs, smirks,
   scoffs, mocks). At least 2 open loops before the reveal (a quote, but, until, nobody, only, never, secret).
5. ESCALATE: 2-3 rising steps that start with escalation words (then, so, now, again, finally, even), carrying a
   number ladder: the same object with rising numbers or months over 3 steps ("a thousand... then two thousand...
   3,057"), worth 10 script points.
6. REVEAL: `You see, <one plain true sentence>` (or `Well, ...`) opening at 65-88 % of the words, never the last
   sentence; an everyday comparison beats an explanation.
7. PAYOFF: last sentence <= 25 words, a visible image; the karma ending (the doubter suffers the failure the hero
   avoided, or the hook object falls, cracks, crashes) earns the payoff points and the director ends the video on that
   impact (hit on the word, cut 6 frames later). No moral, no CTA.

| format | length | words (3.0 words/s fitted voice) | shots |
|---|---|---|---|
| short (default) | ~35 s | ~105 | 8-9 |
| short (range) | 25-45 s ideal, 60 s hard max | 75-135 | 7-12 |
| long | >= 8 min (480 s) hard min | >= 1,500 | ~110 in 5-8 chapters |

Hard script rules (lint errors): word rate (estimate 3.15-4.07 words/s for shorts; the real read 2.6-3.9; long
2.7-3.3 estimated, 2.6-3.5 read); no viewer question, year (say "back then"), CTA, channel intro, moral, banned word
or AI-slop phrase; last sentence <= 25 words; >= 2 specific numbers; `story` style needs a "You see," reveal (a
bridge alone does not count); the format length rules (section 13). Scoring gates (`retention.py`): hook >= 70 and
script >= 70 (aim >= 85).

Truth rule: every fact is true and checked against two independent sources before the script is written (put them in
`fact_source`). Dialogue lines may be dramatised for unnamed characters but must not invent facts; never put invented
words in the mouth of a named real person (quote their real words or paraphrase without quotes). Write numbers the
TTS reads fast: one long number ("3,057") per sentence at most.

## 10. Timing reality (the voice)

`voice.rate: "auto"` (the default) runs `voice.fit_rate`: real edge-tts reads at -5..+15 % until the narration (with
`sentence_pause` gaps) fits `words / 3.0` seconds; the slowest rate that fits wins, so the read sounds natural. A
script too long even at +15 % is read at +15 % and `audio/voice_fit.json` says how many words to cut. Measured
here: Andrew reads 2.5 words/s at +0 % and 2.9-3.4 at +15 %. `validate` estimates shorts at 3.6 words/s (the script
pace) and long form at 3.0; `validate --voice` and `make` use the real read. A fixed rate ("+8%") is kept and only
raised (max +15 %) when the read is too slow.

## 11. Worked examples (all three pass `validate` and `validate --voice`)

### Example: 30 s story (`examples/story-30s.json`)

Facts: 1904 St. Louis Olympic marathon. Fred Lorz quit after 9 miles, rode 11 miles in his manager's car until it
broke down, ran back into the stadium first, was about to get the medal from Alice Roosevelt, admitted it and called
it a joke; Thomas Hicks won after his handlers gave him strychnine and brandy; Lorz won the Boston Marathon the next
spring. Sources: Wikipedia "Frederick Lorz", "1904 Summer Olympics men's marathon", History Facts.

```json
{
  "$schema": "../schema/film.schema.json",
  "title": "The Marathon Car",
  "style": "story",
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "quality": "preview",
  "voice": {"enabled": true, "voice": "en-US-AndrewMultilingualNeural", "rate": "+15%"},
  "music": {"enabled": true, "mood": "march", "seed": 4},
  "captions": {"enabled": true, "keywords": ["11"]},
  "cast": {
    "lorz": {
      "look": {
        "style": "cartoon",
        "shirt": "#f4f1e8",
        "pants": "#24365e",
        "accent": "#d9482f",
        "accessories": ["headband"],
        "seed": 5
      }
    },
    "manager": {
      "look": {
        "style": "cartoon",
        "shirt": "#6b4f3a",
        "pants": "#3a3a3a",
        "accent": "#2b2b2b",
        "accessories": ["tophat", "mustache"],
        "seed": 8
      }
    },
    "alice": {
      "look": {
        "style": "cartoon",
        "shirt": "#e9a3c9",
        "accent": "#7a3b8f",
        "accessories": ["hair_long", "skirt"],
        "seed": 11
      },
      "height": 1.7
    },
    "spectator": {
      "look": {"style": "cartoon", "shirt": "#3f7f5f", "accent": "#c9a227", "accessories": ["cap"], "seed": 13}
    },
    "hicks": {
      "look": {
        "style": "cartoon",
        "shirt": "#f4f1e8",
        "pants": "#7a2e2e",
        "accent": "#2d6cdf",
        "accessories": ["mustache"],
        "seed": 17
      }
    },
    "trainer": {
      "look": {"style": "cartoon", "shirt": "#c9a227", "accent": "#5a3d2b", "accessories": ["cap"], "seed": 19}
    }
  },
  "sets": {
    "course": {
      "world": {"preset": "day"},
      "items": [
        {"type": "ground", "kind": "grass", "blade_area": [-30, -6, 40, 8], "density": 30},
        {"type": "road", "start": [-80, 0.8], "end": [80, 0.8], "width": 5.0},
        {"type": "fence", "start": [-80, 4.6], "end": [80, 4.6]},
        {"type": "sign", "at": [1.5, 3.4], "text": "MILE\n9", "size": [1.6, 1.0]},
        {"type": "car", "id": "ride", "at": [7.0, 2.0], "color": "#2f2a26"},
        {"type": "sign", "at": [16.5, 3.4], "text": "MILE\n20", "size": [1.6, 1.0]},
        {"type": "car", "id": "broken", "at": [12.5, 2.0], "color": "#2f2a26", "lights": 0},
        {"type": "sign", "at": [31.5, 3.4], "text": "BOSTON", "size": [2.2, 0.9]},
        {"type": "tree", "at": [-6, 9], "seed": 2},
        {"type": "tree", "at": [9, 10], "seed": 3},
        {"type": "tree", "at": [24, 9], "seed": 4},
        {"type": "tree", "at": [-22, 10], "seed": 5},
        {"type": "hills", "count": 7},
        {"type": "clouds", "count": 5}
      ]
    },
    "stadium": {
      "world": {"preset": "day"},
      "items": [
        {"type": "ground", "kind": "dirt", "blade_area": [-1, -1, 1, 1], "density": 1},
        {"type": "building", "at": [0, 16], "size": [34, 6, 8], "color": "#c9b28f", "roof": "flat"},
        {"type": "fence", "start": [-20, 4.0], "end": [20, 4.0]},
        {"type": "sign", "at": [3.2, 3.2], "text": "FINISH", "size": [3.2, 0.9], "post": 2.0},
        {"type": "clouds", "count": 4}
      ]
    }
  },
  "shots": [
    {
      "text": "A marathon runner hops into a car for 11 miles, but still crosses the finish line first.",
      "set": "course",
      "camera": {"type": "mcu", "look_at": "lorz"},
      "actors": [{"id": "lorz", "at": [4.2, 0], "to": [5.6, 0.1], "action": "run", "expr": "determined"}]
    },
    {
      "text": "Nine miles into the scorching Olympic race, his legs quit, so his manager drives him instead.",
      "set": "course",
      "camera": {"type": "wide", "look_at": "lorz"},
      "actors": [
        {"id": "lorz", "at": [3.2, 0], "pose": "dejected", "expr": "tired"},
        {
          "id": "manager",
          "at": [5.4, 0.4],
          "pose": "wave",
          "expr": "happy",
          "facing": "left",
          "keys": [{"at": "word:drives", "pose": "point"}]
        }
      ]
    },
    {
      "text": "Then the car breaks down at mile 20, so Lorz jogs the last few miles.",
      "set": "course",
      "camera": {"type": "low", "look_at": "lorz"},
      "actors": [{"id": "lorz", "at": [13.8, 0], "to": [16.6, 0.2], "action": "run", "expr": "smirk"}],
      "sfx": [{"name": "metal_clang", "at": "word:breaks", "gain_db": -8}]
    },
    {
      "text": "He breaks the tape first, and the president's daughter steps up with his gold medal.",
      "set": "stadium",
      "camera": {"type": "wide", "look_at": "lorz"},
      "actors": [
        {"id": "lorz", "at": [-0.8, 0], "pose": "cheer", "expr": "joy"},
        {"id": "alice", "at": [1.3, 0.3], "pose": "present", "expr": "happy", "facing": "left"}
      ],
      "fx": [{"type": "confetti", "at": "word:medal"}]
    },
    {
      "text": "Then a spectator in the crowd yells, \"He rode in a car!\"",
      "set": "stadium",
      "camera": {"type": "ots", "look_at": "spectator"},
      "actors": [
        {"id": "spectator", "at": [2.4, -1.2], "pose": "point", "expr": "angry", "facing": "left"},
        {"id": "lorz", "at": [-0.6, 0.2], "pose": "surprised", "expr": "shocked", "facing": "right"}
      ]
    },
    {
      "text": "Lorz grins, \"Just a joke!\"",
      "set": "stadium",
      "camera": {"type": "mcu", "look_at": "lorz"},
      "actors": [{"id": "lorz", "at": [-0.6, 0.2], "pose": "shrug", "expr": "smirk", "facing": "camera"}]
    },
    {
      "text": "You see, the real winner, Thomas Hicks, survived the heat on brandy and rat poison.",
      "set": "course",
      "light": "golden",
      "camera": {"type": "two_shot", "look_at": "hicks"},
      "actors": [
        {"id": "hicks", "at": [-20, 0], "pose": "dejected", "expr": "dizzy"},
        {"id": "trainer", "at": [-18.6, 0.2], "pose": "reach", "expr": "nervous", "facing": "left"}
      ]
    },
    {
      "text": "Lorz gets banned, but next spring he wins the Boston Marathon on foot, no car needed.",
      "set": "course",
      "camera": {"type": "low", "look_at": "lorz"},
      "actors": [{"id": "lorz", "at": [29.0, 0], "to": [32.4, 0.2], "action": "run", "expr": "confident"}]
    }
  ]
}
```

### Example: 45 s explainer (`examples/explainer-45s.json`)

Facts: the de Havilland Comet (first jet airliner) broke up over the sea near Elba (January 1954) and near Naples 16
days after flights resumed (April 1954); fire was suspected first; de Havilland's test section had survived 16,000
cycles; RAE Farnborough tested Comet G-ALYU in a water tank (moved there by Pickford trucks) and it burst after 3,057
pressure cycles, the crack starting at the corner of a squarish window; today's windows have rounded corners.
Sources: Aerossurance "Comet misconceptions", aircraftinvestigation.info Comet I report, Wikipedia "de Havilland Comet".

```json
{
  "$schema": "../schema/film.schema.json",
  "title": "Why Plane Windows Are Round",
  "style": "explainer",
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "quality": "preview",
  "voice": {"enabled": true, "voice": "en-US-AndrewMultilingualNeural", "rate": "+30%"},
  "music": {"enabled": true, "mood": "mystery", "seed": 7},
  "captions": {"enabled": true, "keywords": ["3,057"]},
  "cast": {
    "engineer": {
      "look": {
        "style": "cartoon",
        "shirt": "#2d6cdf",
        "pants": "#2b2f3a",
        "accent": "#f2b134",
        "accessories": ["glasses", "helmet"],
        "seed": 21
      }
    },
    "inspector": {
      "look": {
        "style": "cartoon",
        "shirt": "#7a8794",
        "pants": "#3a3f47",
        "accent": "#b8262d",
        "accessories": ["tie", "mustache"],
        "seed": 23
      }
    },
    "maker": {
      "look": {
        "style": "cartoon",
        "shirt": "#3b5d3a",
        "pants": "#2b2b2b",
        "accent": "#d9a441",
        "accessories": ["tie", "glasses"],
        "seed": 25
      }
    },
    "kid": {
      "look": {
        "style": "cartoon",
        "shirt": "#f28c28",
        "accent": "#2d6cdf",
        "accessories": ["cap", "backpack"],
        "proportions": "kid",
        "seed": 27
      },
      "height": 1.2
    }
  },
  "sets": {
    "tankyard": {
      "world": {"preset": "overcast"},
      "items": [
        {"type": "ground", "kind": "stone", "blade_area": [-1, -1, 1, 1], "density": 1},
        {"type": "tank", "at": [0, 9], "size": [36, 10, 3]},
        {"type": "airliner", "id": "testjet", "at": [0, 9], "z": 1.0, "windows": "square", "crack": 3},
        {"type": "building", "at": [-14, 24], "size": [18, 8, 14], "color": "#b9b2a4", "roof": "flat"},
        {"type": "building", "at": [12, 26], "size": [14, 8, 11], "color": "#a7b0b8", "roof": "flat"},
        {"type": "lamp_post", "at": [-4.5, 2.2]},
        {"type": "clouds", "count": 6}
      ]
    },
    "sky": {
      "world": {"preset": "day"},
      "items": [
        {"type": "airliner", "id": "comet", "at": [0, 12], "z": 10, "windows": "square", "crack": 3},
        {"type": "clouds", "count": 10}
      ]
    },
    "sea": {
      "world": {"preset": "day", "fog": [40, 300]},
      "items": [
        {"type": "water", "waves": 0.8},
        {
          "type": "airliner",
          "id": "wreck",
          "at": [0, 12],
          "z": -0.8,
          "yaw": 18,
          "windows": "square",
          "crack": 3
        },
        {"type": "rocks", "center": [-9, 20], "count": 5, "radius": 4},
        {"type": "mountains", "distance": 320, "count": 7, "snow": false},
        {"type": "clouds", "count": 6}
      ]
    },
    "office": {
      "world": {"preset": "studio"},
      "items": [
        {"type": "room", "size": [8, 8, 3.2], "wall": "#dfe6ea", "wall2": "#e9eef1"},
        {"type": "box", "id": "desk", "at": [0.2, 1.6], "size": [2.2, 1.0, 0.8], "material": "wood"},
        {"type": "sign", "at": [-2.2, 3.7], "text": "CASE\nG-ALYP", "size": [1.6, 0.9], "post": 0.6}
      ]
    },
    "gate": {
      "world": {"preset": "day"},
      "items": [
        {"type": "ground", "kind": "asphalt", "blade_area": [-1, -1, 1, 1], "density": 1},
        {"type": "airliner", "id": "newjet", "at": [0, 9], "z": 0.6, "windows": "round"},
        {"type": "building", "at": [0, 30], "size": [60, 10, 9], "color": "#d9d4c7", "roof": "flat"},
        {"type": "lamp_post", "at": [6, 3]},
        {"type": "clouds", "count": 5}
      ]
    }
  },
  "shots": [
    {
      "text": "An engineer sinks a whole plane in a water tank, then inflates it 3,057 times.",
      "set": "tankyard",
      "camera": {"type": "mcu", "look_at": "engineer", "lens": 28},
      "actors": [
        {
          "id": "engineer",
          "at": [0, 0],
          "pose": "explain",
          "expr": "determined",
          "action": "talk",
          "keys": [{"at": "word:3,057", "pose": "point_up", "expr": "confident"}]
        }
      ]
    },
    {
      "text": "Months earlier, a Comet jet airliner broke apart above the sea, and nobody knows why.",
      "set": "sky",
      "camera": {"type": "env_move", "look_at": [0, 12, 11.7], "from": [-34, -24, 15], "lens": 30}
    },
    {
      "text": "Inspectors blame a fire, fix dozens of parts, and put the planes back in the sky.",
      "set": "office",
      "camera": {"type": "two_shot", "look_at": "inspector"},
      "actors": [
        {"id": "inspector", "at": [-0.9, 0], "pose": "explain", "expr": "thinking", "action": "talk"},
        {"id": "engineer", "at": [1.2, 0.3], "pose": "think", "expr": "nervous", "facing": "left"}
      ]
    },
    {
      "text": "Then just 16 days later another Comet falls into the sea near Naples.",
      "set": "sea",
      "camera": {"type": "birdseye", "look_at": [0, 12, 0.5], "from": [6, -14, 34], "lens": 30}
    },
    {
      "text": "The maker shrugs, \"Our test cabin survived sixteen thousand squeezes.\"",
      "set": "office",
      "camera": {"type": "reaction", "look_at": "maker"},
      "actors": [{"id": "maker", "at": [0.4, 0], "pose": "shrug", "expr": "smirk", "facing": "camera"}]
    },
    {
      "text": "Pickford trucks haul the whole jet across England to a giant tank at Farnborough.",
      "set": "tankyard",
      "camera": {"type": "env_move", "look_at": [0, 2.0, 2.5], "from": [-26, -18, 9], "lens": 28}
    },
    {
      "text": "So the engineers squeeze a real Comet cabin once per pretend flight, again and again.",
      "set": "tankyard",
      "camera": {"type": "two_shot", "look_at": "engineer"},
      "actors": [
        {"id": "engineer", "at": [-1.0, 0], "pose": "explain", "expr": "determined", "action": "talk"},
        {"id": "inspector", "at": [1.1, 0.3], "pose": "arms_crossed", "expr": "thinking", "facing": "left"}
      ]
    },
    {
      "text": "On that squeeze the plane rips open with a muffled \"bang\" under water.",
      "set": "tankyard",
      "camera": {"type": "insert", "look_at": [-4.05, 7.3, 3.1], "from": [-3.0, 2.0, 3.6], "lens": 50}
    },
    {
      "text": "You see, stress piles up at sharp corners, and the crack began at a square window.",
      "set": "office",
      "light": "night",
      "camera": {"type": "mcu", "look_at": "engineer"},
      "actors": [{"id": "engineer", "at": [0, 0], "pose": "present", "expr": "confident", "facing": "camera"}]
    },
    {
      "text": "That is why every plane window you look through today has round corners.",
      "set": "gate",
      "camera": {"type": "low", "look_at": "kid"},
      "actors": [{"id": "kid", "at": [0, 0], "pose": "point_up", "expr": "joy", "facing": "camera"}]
    }
  ]
}
```

### Example: 30 s what-if (`examples/whatif-30s.json`)

Facts: a straight tunnel through Earth's centre (airless, no friction) takes about 38 minutes to fall through with
Earth's real density (Klotz, Am. J. Phys. 83, 231, 2015; 42 minutes for a uniform Earth); peak speed at the centre is
above 7 km/s; the core is over 5,000 degC; Spain's antipode is in New Zealand; the round trip is 2 x 38 = 76 minutes.
The heat shield is labelled "magic" in the script because no such material exists.

```json
{
  "$schema": "../schema/film.schema.json",
  "title": "Falling Through the Earth",
  "style": "explainer",
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "quality": "preview",
  "voice": {"enabled": true, "voice": "en-US-AndrewMultilingualNeural", "rate": "+25%"},
  "music": {"enabled": true, "mood": "epic", "seed": 3},
  "captions": {"enabled": true, "keywords": ["38"]},
  "cast": {
    "diver": {
      "look": {
        "style": "cartoon",
        "shirt": "#1f8a9e",
        "pants": "#1b2a3a",
        "accent": "#f2b134",
        "accessories": ["glasses", "helmet"],
        "seed": 31
      }
    },
    "neighbor": {
      "look": {
        "style": "cartoon",
        "shirt": "#d24a3a",
        "pants": "#4a4a52",
        "accent": "#2b2b2b",
        "accessories": ["beard", "cap"],
        "seed": 33
      }
    },
    "engineer": {
      "look": {
        "style": "cartoon",
        "shirt": "#f2b134",
        "pants": "#2b2f3a",
        "accent": "#2d6cdf",
        "accessories": ["helmet"],
        "seed": 35
      }
    }
  },
  "sets": {
    "spain": {
      "world": {"preset": "day"},
      "items": [
        {"type": "ground", "kind": "sand", "blade_area": [-1, -1, 1, 1], "density": 1},
        {"type": "water", "y": 200, "waves": 0.5},
        {
          "type": "rocks",
          "center": [0, 1.6],
          "count": 8,
          "radius": 1.6,
          "size_range": [0.3, 0.7],
          "seed": 4
        },
        {"type": "sign", "at": [3.2, 2.6], "text": "NEW ZEALAND\n12,742 KM", "size": [2.4, 1.1]},
        {"type": "hills", "count": 6, "color": "#c9a46a"},
        {"type": "clouds", "count": 6}
      ]
    },
    "tunnel": {
      "world": {"preset": "studio"},
      "items": [
        {"type": "room", "size": [6, 6, 5], "wall": "#ff8a3d", "wall2": "#ffb347"},
        {"type": "sign", "at": [-1.8, 2.6], "text": "CORE\n5,000 C", "size": [1.6, 0.9], "post": 1.2}
      ]
    },
    "nz": {
      "world": {"preset": "golden"},
      "items": [
        {"type": "ground", "kind": "grass", "blade_area": [-10, -4, 10, 6], "density": 30},
        {
          "type": "rocks",
          "center": [0, 1.6],
          "count": 8,
          "radius": 1.6,
          "size_range": [0.3, 0.7],
          "seed": 9
        },
        {"type": "sign", "at": [-2.8, 2.8], "text": "WELCOME TO\nNEW ZEALAND", "size": [2.6, 1.1]},
        {"type": "hills", "count": 8},
        {"type": "clouds", "count": 5}
      ]
    }
  },
  "shots": [
    {
      "text": "A diver jumps into a tunnel through the Earth, but pops out 38 minutes later.",
      "set": "spain",
      "camera": {"type": "mcu", "look_at": "diver"},
      "actors": [
        {
          "id": "diver",
          "at": [0, 0],
          "action": "jump",
          "expr": "joy",
          "keys": [{"at": "word:38", "pose": "point_viewer", "expr": "confident"}]
        }
      ]
    },
    {
      "text": "Picture a straight tunnel from Spain to New Zealand, with all the air pumped out.",
      "set": "spain",
      "camera": {"type": "wide", "look_at": "diver"},
      "actors": [{"id": "diver", "at": [-0.8, 0], "pose": "point", "expr": "happy", "facing": "right"}]
    },
    {
      "text": "His neighbor laughs, \"You will melt at the core!\"",
      "set": "spain",
      "camera": {"type": "reaction", "look_at": "neighbor"},
      "actors": [{"id": "neighbor", "at": [2.2, -0.4], "pose": "point", "expr": "laugh", "facing": "left"}]
    },
    {
      "text": "So engineers add a \"magic\" heat shield, and he jumps.",
      "set": "spain",
      "camera": {"type": "two_shot", "look_at": "engineer"},
      "actors": [
        {"id": "engineer", "at": [-1.0, 0], "pose": "present", "expr": "confident"},
        {
          "id": "diver",
          "at": [1.1, 0.3],
          "pose": "crouch",
          "expr": "determined",
          "facing": "left",
          "keys": [{"at": "word:jumps", "pose": "jump_air", "expr": "joy"}]
        }
      ]
    },
    {
      "text": "Gravity pulls him faster and faster, past 7 kilometres every second.",
      "set": "tunnel",
      "light": "golden",
      "transition": "fade",
      "camera": {"type": "low", "look_at": "diver"},
      "actors": [{"id": "diver", "at": [0, 0.5], "pose": "star_jump", "expr": "shocked", "facing": "camera"}],
      "fx": [{"type": "speed_lines", "at": "word:faster"}]
    },
    {
      "text": "At the center he weighs nothing, but 5,000 degree iron glows all around him.",
      "set": "tunnel",
      "light": "golden",
      "camera": {"type": "env_move", "look_at": "diver"},
      "actors": [{"id": "diver", "at": [0, 0.5], "pose": "think", "expr": "dizzy", "facing": "camera"}]
    },
    {
      "text": "You see, past the center gravity flips and brakes him, like a ball thrown upward.",
      "set": "tunnel",
      "light": "night",
      "camera": {"type": "mcu", "look_at": "diver"},
      "actors": [{"id": "diver", "at": [0, 0.5], "pose": "point_up", "expr": "thinking", "facing": "camera"}]
    },
    {
      "text": "He grabs the edge in New Zealand, or rides the tunnel forever, 76 minutes per lap.",
      "set": "nz",
      "camera": {"type": "low", "look_at": "diver"},
      "actors": [
        {
          "id": "diver",
          "at": [0, 0],
          "pose": "reach",
          "expr": "laugh",
          "facing": "camera",
          "keys": [{"at": "word:forever", "pose": "cheer"}]
        }
      ]
    }
  ]
}
```

## 12. Common mistakes and how the gates report them

| mistake | reported by | message (shortened) | fix |
|---|---|---|---|
| typo in a pose / expression / sfx / set id | validate (SPEC) | `shots[2].actors[0].pose: unknown pose 'pointing'; known: ...` | pick from the listed names |
| anchor word not in the sentence | validate (SPEC) | `anchor 'word:boots' names no word of this shot's text` | anchor a word of that shot |
| `walk`/`run`/`sneak` without `to` | validate (SPEC) | `action 'walk' needs a 'to' destination` | add `to` |
| `look_at` names an actor not in the shot | validate (SPEC) | `look_at 'x' is not an actor of this shot` | add the actor or look at a point |
| scalar `size` on water/ground | validate (SPEC) | `sets.sea.items[0].size: 300 is not of type 'array'` | leave `size` out |
| too few / too many words | validate LINT `word_count` | `92 words for 33 s; need 104-134` | rewrite to the budget; check `--voice` |
| sentence over ~17 words | LINT `shot_duration` error (> 6 s) | `shot lasts 6.03 s; max 6 s` | split or trim |
| hook opens with "How/What/Imagine" or is a question | LINT `hook_opener` / `hook_question`, HOOK score | `hook starts with 'How'` | start on the person and the act |
| weak hook | HOOK < 70 | ranked FIXES, e.g. `Add one specific odd number shown on a prop` | apply the top fix first |
| no doubter / reveal / escalation | SCRIPT < 70 | `Add a doubter's mocking quote (<= 14 words)` | add the missing beat |
| reveal shot lit `day` | LINT warn `light` | `reveal shot lit 'day'` | `light: night` or `golden` |
| same camera twice in a row | director swaps it | `shot 4: camera.type ots -> insert (no repeated angle)` | plan the rotation yourself |
| piling SFX / shakes / fx | director `warn:`; PACING `overload` | `author interrupts closer than 1.5 s` | one interrupt per 1.5 s; let the director place cues |
| static, quiet stretch | PACING `dead_time` / `longest_dead` | `7.0 % dead (< 5 %)` | an action, a key pose, or a set change in that shot |
| too busy | PACING `overload` / `event_rate` | `11.2 events/10 s (need 4-9)` | remove fx, shakes and authored SFX |
| hook frame does not move | PACING `hook_motion` | `first second ... vs median ...` | hook actor walks/runs/jumps |
| loudness / frozen / black frames | QA gates | `loudness: -17.2 LUFS, want -14 +-1` | re-render; report a bug if it repeats |
| short over 60 s / long under 8 min | LINT `length` | `short runs 63.0 s; max 60 s` | cut sentences, or `format.kind: long` and write >= 1,500 words |
| long form without chapters / a long stretch | LINT `chapters` / `rehook` | `no re-hook between 90 s and 200 s` | open a chapter or set `beat: rehook` on a shot every 60-90 s |
| hole under a floor, sky under a plane | QA `closed_world` / `ground_visible` | `max 1.20 % of camera rays see a hole` | leave the auto ground on; frame flying things from above |
| `changes` on a missing item | validate (SPEC) | `no item with id 'gauge1' in set 'lab'` | give the set item that `id` |

## 13. Long form (`format.kind: long`)

Vertical 1080x1920 like a Short, but >= 480 s (hard lint error below; `make` adds QA gates `long_min_duration`,
`chapters` and `no_dead_over_2s`). Structure:

- `chapters`: 5-8 chapters of 60-90 s (~200 words each), each `{title, card, music, shots}`. `card: true` burns a
  "CHAPTER n / TITLE" pill for 1.6 s; `music` `{mood, seed}` switches the bed with a 2 s crossfade.
- A re-hook at every chapter start (a hook-shaped sentence: role + odd act + tension) and at least every 90 s
  (`beat: rehook` on a shot inside a long chapter). Lint fails a gap > 90 s.
- Acts: setup chapters, an escalation ladder across chapters, the final `You see,` reveal in the last act (after 65 %),
  a karma payoff. Use >= 4 sets (lint warns below).
- Pacing (`retention.pacing(kind="long")`): dead < 8 %, 2.5-9 events per 10 s, no dead span > 2 s.
- Rendering: shots are cached and resume after a crash; video is encoded one segment per chapter (`segments/`) and
  concatenated; audio is premixed per chapter (`audio/premix_NN.npy`) and mastered once (-14 LUFS, -1 dBTP).
- Review cheaply: `studio.py storyboard SPEC OUT.png --chapters 0,3` renders only those chapters' middle frames, timed
  at the script estimate (no TTS).

`studio.py new OUT.json --template long` writes `examples/long-8min.json` ("The War That Birds Won", the true 1932 Emu
War: 7 chapters, 109 shots, ~1,500 words, sources in `fact_source`). Its real fitted read (`validate --voice`,
measured 2026-11-25) is 499 s at 3.00 words/s; the first `--voice` run of a long script takes ~25 min (the service
streams at about real time; blocks and rates are cached after that).

