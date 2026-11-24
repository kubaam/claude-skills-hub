# Look research: narrated-cartoon Shorts (2D cards in a toon 3D world)

Target genre: vertical narrated story Shorts where flat 2D stick characters act out a fast narration inside a
colourful toon-shaded 3D world (the format popularised by RicksClips3000). Goal: reach that quality from code,
with our own characters and palette (copies are detectable; take the rules, not the look of one channel).

## Measured look targets (claude-animated-shorts, MIT, measured on 20 reference videos)
- Ink: world lines ~3 px at 1080 wide, near-black #0b0a0c, roughly constant width with distance; silhouettes,
  depth jumps and creases only; no line on wall/floor joins or the horizon; character cards never get world ink.
- Character ink: dark plum #201628-#2f1d28, thicker on the bottom/shadow side.
- Colour: day median luma ~.57, non-ink p5 ~.23 (no crushed blacks), lit chroma C* p90 ~55. Day sky top
  #3e7fd2 -> horizon #b8d0ec (horizon ~1.28x brighter). Golden: peach horizon #ffd08a, violet-blue shadows (never brown).
- Day light: lit [1.58, 1.5, 1.33], shade [.30, .29, .36], cool lift only in shade. Fog = horizon colour 25->300 m.
- Depth: DOF on ~1/3 of screen time (CU/MS/inserts), blur radius 10-16 px at 1080, focus on the eyes;
  wides stay sharp. Foreground props in ~1/3 of shots. Bloom only on HDR emissives (threshold 1.0). No film grain.
- Camera: hard cuts only on big jumps; otherwise smootherstep glides 18-40 f; every hold pushes in 0.15-0.35 %/f
  (0.6 %/f on punch words); rolls 4-5 deg; impact shakes flip sign every frame, decay over 7 f; no hand-held float.
- Characters: ~3.5 head-heights, legs 1.4 HH, stick limbs ~0.055 of head width, ink-dot hands, no feet/shoes;
  bean head h/w ~.93 (pointier crown, narrower chin), eyes ~.26 W apart shifted toward facing, no blush, no catchlights,
  face brightness ~.93; walk bob 3-7 %, lean 1-7 deg, planted feet (0.8 m stride); blinks every 0.5-2.3 s lasting 4 f;
  tight contact shadow under the feet + a sun-direction tail by day.
- Readability traps: a swing with one rope reads as a hanging; props < 2 m from the lens become blobs; sun-lit sign faces
  go grey (use unlit sign material); rails at chest height cut torsos (lens ~2.5 m up); flat holds read as freezes.

## 7 rules counted frame by frame on 25 reference videos (AI with CB)
1. The camera never stops moving. 2. Long slow glides. 3. Almost no cuts. 4. Soft colours. 5. The world sparkles.
6. Characters snap into a pose, then hold (only breath/blink). 7. Each shot says one thing.

## Quality levers that separate good from flat (Bookshelf)
Card shading that follows the light (form shadow on head/outfit), faces drawn per frame from blended emotions + blinks,
clothes on an invisible 3D body (they turn with the character), a real skeleton (kneel, sit, drive, pick up),
a world built part by part (doors open, rails bend), real sun + cloud shadows + golden hour + night with headlights,
SFX on the exact frame, every scene planned first.

## Story/script rules (Rick's Clips Master Prompt v3, ANIMATION MASTER ENGINE, survival engine)
- Length: 30 s ~ 100-110 words / 7-8 shots; 45 s ~ 150 words / 10-12 shots; 60 s ~ 205-220 words / 14-16 shots
  (~3.5-3.7 words/s).
- Beats: HOOK -> SETUP (who vs whom, where, prize) -> DOUBT (mocking quote <= 14 words) -> ESCALATE (2-3 steps,
  rival seems to win, one visible clue) -> TURN -> REVEAL ("You see," + one plain true sentence) -> BUTTON (payoff image).
- Hook: 5-18 words, a statement with a person (by role), the strange action and one specific number; never starts with
  How/What/Why/Did you/Imagine/Ever. Present tense after the hook.
- Sentences 8-17 words, one 3-6 word punch line; >= 2 doubter jokes; >= 2 odd specific numbers (shown on props);
  no years ("back then"); no intro, channel name, moral, question to viewer or CTA; last sentence <= 25 words.
- Every sentence names something visible; one shot = one sentence = one place, one camera, one action (3-6 s).
- Shot variety: MCU hook, wide reveal, two-shot, insert CU, reaction CU, environment move, bird's eye, low angle, OTS,
  POV with vignette; never the same angle twice in a row; never one shot type 3x in a row.
- Light per beat: day = normal, golden = drama, night-blue = mystery/explanation, 6-frame white flash = time jump,
  twist line = music stop + low hit + push-in with roll.
- Mix: music ~-6 dB under voice (gated RMS), SFX ~50 % of voice, peaks <= 0.7x voice peak; -14 LUFS, -1 dBFS,
  H.264 CRF 17; QA: no frozen span >= 0.4 s, no black frames.

## Sources
- RicksClips3000 channel (reference frames viewed 2026-11-24).
- FIND MORE: "Rick's Clips Master Prompt v3.pdf", "STICKMAN SURVIVAL VIDEO ENGINE.pdf", "3D stick figure master prompt.docx",
  "What IF (Prompts).docx", Downloads "ANIMATION MASTER ENGINE.pdf", claude-animated-shorts-main (MIT, mromidev).
- YouTube: AI with CB "I Cracked The Rick's Clips Code with Claude + Blender" (uC8sYkMPl7I), "How to Make Ricks Clips
  Viral Animation Videos In Claude" (SUwjrFwmYbE), "How I Cracked the Rick's Clips Animation Code" (22bcsjYrqQc);
  mr miro "You Will Never Make Shorts like RicksClips" (WTqUoZt4k8g); Bookshelf "How to GENUINELY make Rick Clips
  Quality Videos with only Claude" (87qq6Mzz2D8); plus free-tool variants (M_1IGXSQX_g, bomp7jamaw0, v6fu76wmfjg,
  WOqRndk1Ll0, X0vtup_Wlo0, QQwxwtVToOM, _SSuuKSix5k, xMT1hNrmeew, 0hKmmlDB4mY).
- GitHub: kaomei/stickman-video-director (director beat-sheet + rubric), bassimeledath/stix, nispa/stickman-video.
