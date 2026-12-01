# What the most-watched narrated cartoon Shorts do (studied 2026-11-26)

Sample: the top Shorts of 18 channels (RicksClips, Lumiveils, QuirkyShift, segmentzero, YouChangeHistory, TheRealWhy,
Celyxi, shirusekaii, sky3dfilms, Knox Clips and others). The winners have 5-35 million views and run 58-69 s.
Scripts and frames were read; nothing is copied. These are the shared rules, and how this studio meets them.

## Story (auto.PARABLE)
- An invented drama around ONE real mechanism (rails grow in heat, dried peas swell, liquid sloshes in a tank).
- Line 1 is a strange, costly act with a plain object and a number: a person saws gaps into a railroad every 39 feet.
- A boss and a rival mock it in short spoken quotes. The rival does it the perfect-looking way and wins at first.
- A test comes and climbs step by step (first stop, second stop; day one, noon). The perfect version fails visibly.
- The last line states the mechanism in plain words. No moral, no call to action.
- 170-190 spoken words, 2.8 words per second, present tense, every line one visible action.
- Titles: "Why <thing> <odd property>" or "The <thing> That <odd act>".

## Picture
- Character: white round head about 40 % of the body height, thick dark outline, thin limbs, one strong role
  costume (cap, goggles, bowler hat, sunglasses, coloured jacket). Anger turns the head purple; fear adds sweat.
- The subject fills 40-70 % of the frame and sits in the middle. Nobody is a small figure in a wide street.
- A new camera every 1.5-2.5 s, 30 or more shots per film, never two alike in a row: low wide angle along
  perspective lines, top-down, a view through a window or a hole, a macro of one prop, a map with numbered stops,
  a cross-section that shows the mechanism at work.
- Two colour families per film, one warm and one cool, fully saturated. Grounds are warm and textured.
- Numbers live inside the picture on a labelled board: GALLONS 4,926, 12 TONS, INCHES LEFT 1.
- The reveal is shown as a physical event: the rail kicks sideways, the liquid wave hits the tank wall.
- Captions: one word at a time, bold white with a black outline, at about two thirds of the frame height.

## Measured (4 films, sampled every 0.75 s)
- The picture changes strongly in 45/91, 51/80, 46/77 and 46/77 samples: a new view about every 1.3 s.
- These are not all cuts. Read at 0.1 s steps: RicksClips flies the camera for about 1 s (blurred frames) between
  sharp holds of about 1 s, with no hard cut in 11 s; Lumiveils has hard cuts every 1.5-3 s plus moves.
- Extra visuals seen in every film: a macro of a hand or a prop (spoon, lock, coin, coffee cup), a board with a
  label and a number (WALLETS RETURNED 100, DOUBLE HELPINGS, 114 degrees), a speech bubble for the mocking quote.

## This studio's own style
- One warm/cool palette pair per film, picked by title from auto.PALETTES; every place is built from it.
- Every line gets a new view about every 1.7 s on a spoken word: a 0.4 s blurred camera move into one hold,
  a hard cut into the next (plan.cut_frames, plan.cut_view).
- The hero is framed with the object the line names (compose.subject_view); small objects stand beside the hero.
- Shorts are an invented story around one real mechanism (auto.PARABLE).

## Open gaps in this studio (2026-11-26)
- Cuts change the lens on one axis; the references also change the angle (top-down, through an opening, map,
  cross-section, macro of a hand).
- No speech bubbles.
- Shorts are gated at 60 s; the references run 58-69 s.

## Survey of all reference channels (top Short of each, 12 frames read, 2026-11-26)
| Channel | Top Short views | Length | What the picture does |
|---|---|---|---|
| RicksClips3000 | 35 M | 65 s | canyon railway, low wide angles, camera flights, purple angry head |
| Lumiveils | 17 M | 66 s | prison cell, macro of spoon and peas, sign board, hard cuts |
| TheRealWhy-1 | 11 M | 58 s | 3D motorway, objects with faces, speed and prize boards |
| Celyxi | 7.3 M | 58 s | muted town, macro of hand, lock and coins, chalk board with a count |
| QuirkyShift | 6.5 M | 67 s | tank cross-section, map with numbered stops, coffee cup macro |
| segmentzero | 6.3 M | 60 s | lab interior, macro inside the jar, gold with faces |
| HypotheticallyVid | 5.6 M | 56 s | shop interior, price tag inserts, clock and temperature board |
| YouChangeHistory | 5.3 M | 69 s | bridge from above, hands in first person, thermometer, speech bubble |
| shirusekaii | 3.3 M | 127 s | no people: one machine from many angles, word labels |
| That-StickmanExplains | 2.9 M | 73 s | castle, king and builder, cannonball macro |
| sky3dfilms | 2.4 M | 69 s | palace hall, machine opened to show its inside |
| aiwithcb | 1.9 M | 64 s | hangar, diagram board of hits on a plane, day turns to night |
| ethers-3d | 1.0 M | 70 s | garden build seen from above and close, day and night |
| PigeonsClip | 0.7 M | 72 s | dojo, black silhouettes on a red sun, sword macro |
| StykAnimate | 0.09 M | 48 s | plain room, smaller figures (weaker channel) |
| Revilclipps (Czech) | 0.04 M | 45 s | Eiffel tower, document insert, 2-4 word captions with one yellow word |
| Japanimationz | 11 M | 61 s | flat plain street, small figures; views come from the topic |
| Timeless_Momentz | 15 M | - | real footage, not animation: not a model for this studio |

Shared by every animated winner: one themed, richly coloured set per film; the character or the prop fills the
frame; a macro of a hand or prop; a board, tag or document that carries the number; time of day changes to show
time passing. The two channels with small figures on a plain stage have the lowest views per film among the
animated ones, except where the topic alone carries it.

## Measured numbers: top Short of each channel (19 films, classic CV + ffmpeg, 2026-11-26 evening)
Measured with a script (no AI models): 10 fps histogram cuts, view change = frames 0.5 s apart differ, subject =
saliency blobs vs a blurred background, caption = white glyph pixels with a dark outline. Median of the 17 animated
films (Timeless_Momentz and Japanimationz left out), p25-p75 in brackets.

| Metric | References | Our renders (whale, Trieste, emu; made before the 19:40 changes) |
|---|---|---|
| Length | 65 s (58-69) | 38-42 s |
| Format | 1080x1920, 30 fps (shirusekaii 60), 2-5 Mbit/s | same, 2-12 Mbit/s |
| Loudness | -14.1 LUFS, true peak -2.1 dB | -14.0, -1.6 to -2.3 |
| Hard cuts per 10 s | 4.65 (3.4-5.7); median shot 2.1 s | 1.0-1.4; median shot 6-7.6 s |
| View changes per 10 s | 5.7 (5.1-6.8) | 1.3-2.6 |
| Camera motion (mean abs frame diff at 10 fps) | 15.7 (10-17.7) | 1.4-10 |
| Saturation / brightness (HSV, 0-255) | 107 / 161 | 97-181 / 45-187 (whale: dark navy, 45) |
| Subject centre (x, y as frame fraction) | 0.50, 0.50 | 0.50, 0.49-0.69 |
| Subject area (largest salient blob) | 40 % median, 66 % p90 | 10-45 %, whale 10 % |
| Distinct salient objects per frame | 4 median (3-4), 7 p90 | 1-4 |
| Frames with a caption | 98 % | 67-81 % |
| Caption centre | y 0.70 H, one line, about 0.36 W wide | y 0.71 H |
| Speech rate (YouTube captions) | 3.3 words/s (3.1-3.65), no audible gap | 2.7 words/s, 17 % of the read silent |

Shot mix read on 152 frames: about 35 % close-ups (head 25-60 % of the frame), 25 % inserts of a prop or a
readable board (price tag $80 -> $40, 114 degrees, MOVE 13, INCHES LEFT 2, a newspaper, a handwritten note),
25 % medium shots with two or three people and the prop, 15 % establishing, top-down or map views. A counter HUD
at the top runs through the test phase in segmentzero and QuirkyShift (3/4, a route bar). Line 1 opens on the act
itself in 15 of 15 transcripts ("He welded five walls inside his fuel truck..."); "You see," starts line 2 in 6.

What this changed in the studio:
- Speech bubble for every quoted jab (bubble.py, render.speech_bubbles): opens on the first quoted word, holds
  0.45 s, top band, tail toward the shot's subject, far corner in close-ups.
- Narration pauses capped (voice.cap_pauses): 0.12 s inside a sentence, 0.2 s between sentences, Shorts only.
  The whale script at +15 % went from 37.1 s to 35.0 s. The voice itself reads about 3.1 words/s at +15 %, so
  3.3 words/s needs a faster voice or rate; the +15 % ceiling is the owner's (2026-11-25) and stays.
