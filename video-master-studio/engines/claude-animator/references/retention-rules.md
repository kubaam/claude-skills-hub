# Retention rules: never boring, never cluttered

Code: `scripts/stickstudio/retention.py`. Tests: `tests/test_retention.py`. Source rules: `look-research.md`.
A Short ships only when the hook, the script and the rendered video pass. Each gate fails on boredom AND on clutter.

## 1. Hook gate (`score_hook`, pass >= 70/100)
| part | points | why |
|---|---|---|
| 5-18 words | 15 | a viewer decides in ~1.5 s; longer hooks lose the swipe |
| statement, not a question | 10 | questions read as ads ("Have you ever...") |
| person: a role, or "He" in the odd-act shape, "you" in "If you...", the rule's noun in "Rule. Yet..." | 20 | a role is a picture; "someone" is not |
| strange action after the person (past tense after He, base verb after you, the contradiction in Rule-Yet) | 15 | the odd act is the curiosity gap (weak verbs is/has/goes: 5) |
| a proven hook family (`hook_family`: odd_act, if_you, rule_yet) | 10 | 10/10 of the 11-35M RicksClips hooks fit one (viral-playbook section 2) |
| concrete visible object | 15 | it must be drawable in frame 1 |
| tension word (but, never, only, without, bets, whole, yet) | 10 | opens the loop the reveal closes |
| odd specific number (bonus) | 5 (round: 3) | numbers belong in the escalation ladder; only 1/10 top hooks has one |
Penalties: question -20, generic opener (How/What/Why/Did you/Imagine/Ever/So/Today/Here's) -20, year -15,
abstract words (thing, stuff, amazing, story) -5 each (max -15), filler (just, really, actually) -5 each (max -15).
The hook is sentence 1, plus sentence 2 when it opens with Yet/But (the rule_yet shape).

## 2. Script gate (`score_script`, pass >= 70/100 AND hook >= 70; else "not viral enough")
visual 15 (share of sentences naming a concrete object, person or number), escalation 10 (2-3 rising steps before
the reveal), number ladder 10 (>= 3 rising numbers, or months, across >= 2 sentences in the middle 20-80 %), doubter
15 (a mocking quote <= 14 words + >= 2 jokes/smirks), reveal 10 (the last "You see," / "Well," marker after the
sentence-2 bridge, opening at 65-88 % of the words; 6 elsewhere in the second half), payoff 10 (<= 25 words, visible,
a karma / impact word, no moral/CTA), curiosity 10 (>= 2 open loops before the reveal), pacing 10 (2.8-3.8 words/s
for shorts, 2.8-3.3 long; 0 at +-30 % outside), sentences 10 (none > 17 words).
The top 5 fixes are ranked by points lost; hook fixes come first while the hook fails.

## 3. Director pass (`direct(spec)` / `direct_with_changes(spec)`)
Pure (returns a new spec, input untouched) and idempotent (`direct(direct(s)) == direct(s)`). Fills only what the
author left unset. Three hard rules override: `move: static` (flat holds read as freezes), shot 1 `action: none`,
and a camera type equal to the previous shot's (or a third close/medium/wide in a row).
- Camera: every shot moves (close shots push_in, two_shot glide_left, wide/ots/env_move glide_right, birdseye
  crane_down); rotation mcu, wide, two_shot, insert, reaction, low, birdseye, env_move, ots.
- Continuity: consecutive shots in the same set get `camera.continue: true` and keep the previous glide; cuts only
  on place jumps (set change) and time jumps ("Later", "Hours later" -> `transition: flash`).
- Hook shot: a close type (mcu), lead actor mid-action (talk, or walk when it has `to`); the caption must show
  from frame 0 (renderer side: no spec field yet).
- Reveal shot ("You see,"): `sting` at word "see", roll 4.5 deg, `music.stop_at_shot`, push_in, no punch.
- Payoff shot: pull_out; the karma ending gets an `impact` on its failure/impact word (falls, cracks, rips,
  crashes...), else a `ding` on the last word; the film cuts 6 frames after the last word (cut on impact). The music
  keeps playing under the cut (4-frame tail, no fade). A `hint:` asks to show the hook's object (loopable end).
- Music decisions at render time (`render.music_plan`): the bed stops at the reveal (a low drone continues), one
  stinger per chapter on the last escalation shot snapped to the beat, 0.5 s of silence after each doubter quote and
  0.45 s before the payoff hit; long form switches moods per chapter with 2 s crossfades.
- Shots > 3 s (estimate) get `split_at_word` (nearest comma/and/but/then to the middle). plan.py turns it into a
  cut-in (lens x1.35) when the real shot is > 3.5 s and the word is >= 1.2 s from both ends: a second beat, so no
  span goes > 3.5 s without an event.
- Hint keys: `shot.split_at_word`, `camera.punch_at`, `camera.continue`.
  `strip_hints(spec)` removes them so `spec.parse` accepts the result today.

## 4. Restraint: the interrupt budget
Viewers read clutter as cheap AI slop; the reference holds poses, glides slowly and almost never cuts.
- Pattern interrupts = punch, SFX hit, shake, flash/whip cut. Min 1.5 s between any two (author ones included).
- Priority when slots collide: reveal sting > payoff button > whoosh on real cuts > doubter `impact` /
  failure `low_hit` > zoom punch > number `pop`. A loser is dropped, not moved.
- Max 1 zoom punch per shot, only on its single most important word (number > superlative > object); skipped on
  shots with a shake, fx or a big action (walk/run/sneak/jump/fall). Renderer contract: +4 % scale (3-6 %) eased
  over 6 frames (`PUNCH_SCALE`, `PUNCH_FRAMES`).
- Max 1 accent SFX per shot, plus a whoosh only on real cuts (set change, flash, wipe), never on soft fades
  (fade, iris; enforced in `direct`).
- Shakes are never added; > 1 shake per 15 s is reported as `warn:`. Roll only on the reveal shot.
- Gains: ambient bed (wind/water/crowd_murmur per set) -24 dB, whoosh -9, pop/ding -8, impact/low_hit -6, sting -4;
  music stays under the voice (mix.py).
- Captions: at most 1 highlighted word per sentence (its number, else its key object). Keywords highlight wherever
  spoken, so a word that would light a second word in another sentence is skipped.

## 5. Pacing gate (`pacing(video, spec_timing(spec))`, alias `boredom`)
Samples the MP4 at 12 fps, 108 px wide grey frames, 8 kHz mono audio; judges 0.5 s windows.
- Visual energy = mean |frame diff| (0-1). Caption change = outlined bright pixels in the 62-78 % height band.
- Events = frame-diff spikes (> 0.06 and > 2x the 1 s median: cuts, punches), white flashes (luma +0.2), audio
  onsets (> 10 dB over the 1 s median, above -30 dBFS); merged within 0.25 s.
- DEAD window: energy < 0.004 with no caption change, OR silence (< -50 dBFS) > 0.6 s inside narration, OR more
  than 3.5 s since the last event.
- OVERLOAD window: two events < 1.2 s apart, > 9 events per 10 s around it, energy > 0.08 for > 1.5 s (strobe,
  chaos), caption + spike + onset + flash in the same 0.3 s, or > 2 planned SFX starting within 0.3 s.
- Long form (`pacing(kind="long")`): dead < 8 %, 2.5-9 events per 10 s, longest dead <= 2 s, max event gap 4.5 s.
- PASS: dead < 5 %, overload < 3 % (warn-only while `OVERLOAD_BLOCKS = False`, deferred by the user 2026-11-25), 4-9 events per 10 s, longest dead span <= 1.5 s, first-second energy above
  the median window (the hook frame moves), and, when the reveal time is known, one >= 1 s event-free hold after it.

## Caveats
- Text scoring uses word lists (roles, objects, tension words); a hook can game it. Read the fixes, not only the score.
- Timing without a voice track is estimated at 3.6 words/s (plan.py); pass real word timing for exact spacing.
- Audio onsets cannot tell a SFX from a loud word after a pause; planned SFX piles are checked from the spec.
