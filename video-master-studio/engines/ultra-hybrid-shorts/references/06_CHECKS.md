# Checks: by code first, then by eye, then by an independent critic

Merged from animated-shorts-kit (logic/framing gates, the code), make-short (numbers AND eyes, never self-score),
inkbeat (flicker, pacing, physical plausibility), Stick3D-Pack and stick-figure-shorts (QA lists).

## Gate 1: code, every frame, before every render (hard)
`npm run gates` (or the render script does it). Reference: `code/src/engine/check/` (check_logic.ts,
check_framing.ts, gates.ts).
- Logic: a person through a person, car, wall, shelf or table; a hand inside a shelf or off the handle it pushes;
  cart through cart; people, carts or cars not on the floor; baskets sinking.
- Framing: the subject's face cut by the frame edge; camera inside geometry or < 0.5 m from a head in view; subject
  hidden >= 5 frames; a foreground person covering the subject.
- Warnings: off-centre, too small/big, feet cut, no headroom, face under the caption, signs unreadable.
No render while a hard gate fails. A waiver needs a written reason the user accepted.
Measured: v2 of the kit's first video had 7,906 framing errors on 1,511 frames; v3 had 0.

## Gate 2: stills, by eye
Render stills at each take's middle + the transitions + key actions:
`npx remotion still src/index.ts Preview out/s_120.png --frame=120 --gl=angle` (several frames), or render the preview
and run `python src/engine/tools/sheet.py out/<file>.mp4 out/sheets 0.5` (contact sheets every 0.5 s + motion.txt).
OPEN every sheet and look. Passing numbers is not passing (make-short lesson 1). Per frame:
- [ ] The key object of the line is visible and big at its word (+-0.25 s), >= 25 % of the frame.
- [ ] Faces readable (both eyes), 30-45 % frame height zone, never under the caption, no arm/prop/text across them.
- [ ] Nothing floats or sinks: feet on the floor (shadow under every character), props held IN the hand.
- [ ] No railings/posts across faces, no camera inside houses/roofs/bushes, no foreground prop closer than ~2 m.
- [ ] Text reads the right way round (never mirrored), spelled right, inside the frame.
- [ ] Doors: the character stops, reaches, the leaf opens, THEN they walk through (Stick3D-Pack).
- [ ] Nothing new pops in during the last 0.9 s before a cut; no teleporting, no morphing.
- [ ] Each failure is bigger than the one before; the payoff comes from the fact, not luck.
- [ ] Nothing looks like a famous character, brand or logo.
At most 3 still rounds; show the user the sheet before the full render.

## Gate 3: the rendered file (finish.py does these automatically)
- Duration: video vs audio within 0.5 s; picture ends 0.3-0.7 s after the last word.
- Frozen spans >= 0.4 s listed; >= 1 s is a hard fail (holds still need micro-motion).
- Black frames: hard fail. Loudness -14 LUFS +- 1, true peak <= -1 dBTP.
- Flicker: `tools/qa/flicker.py` (one-frame spikes; exit 3 = a broken render tab stride: re-render with lower
  `--concurrency`).
- Pacing: `python tools/qa/analyze_pacing.py out/<file>.mp4` (56 +- 4 beats/min, still 5-20 %, fast <= 35 %, hard
  cuts ~0, mean L* >= 50).
- Muted read: look at the 2 fps sheet with no sound. Does the story read?

## Gate 4: the independent critic (09_CRITIC.md)
A FRESH agent that did not build the video scores it. Builders rate about 2 points too high (make-short).

## Versions
Never delete or overwrite a version. The render scripts and finish.py add _v2, _v3... automatically. When comparing
versions, give numbers (gate counts, critic scores, beats/min, L*), not opinions. The user is the final judge.
