# Critic: an independent score with evidence (adapted from make-short, MIT)

Run after every full render. The critic is a FRESH subagent that did not build the video. Give it: the final mp4,
the reference clip(s) if any, this rubric, and your own suspicions to verify. It does NOT get your plan or your
opinion of the video. Verify every critic claim at full resolution before acting (make-short lesson 28).

## Method
Extract frames at 4 fps (360x640) from the reference and from our render; make matched 1 fps sheets (reference on
top, ours below); compute Laplacian variance (sharpness) and frame-to-frame step with numpy. "Eye" items are counted
by looking at strips.

| # | Criterion | 10/10 means | Test |
|---|---|---|---|
| 1 | Character acting | anticipation -> overshoot -> settle on every action; reaction hold 0.4-0.8 s; >= 2 pose/expression changes per second while speaking | count changes on 4 fps strips |
| 2 | Face size | head 30-40 % of frame height in character shots; < 5 % of frames below 15 % | measure on every character frame |
| 3 | Sharpness | blur only on intended whips and DOF backgrounds; beat frames sharp | lapvar median, fraction < 0.35 x median, none within 0.3 s of a cue word |
| 4 | Beat on screen | each line's noun/verb visible and >= 25 % of frame at its word +- 0.25 s | hits / lines |
| 5 | World richness | several locations, painted textures, inked geometry, 12-20 props per frame | count |
| 6 | Grade | saturated, motivated looks per act; faces brightest | signalstats SAT/YAVG per shot + eye |
| 7 | Comedy timing | gag visible, then 0.5-1 s hold on the reaction | seconds to the next change at each gag |
| 8 | Camera | ~56 beats/min, size change every 2-3 s, varied heights; eased moves, no unwanted shake | analyze_pacing.py + eye |
| 9 | Captions | per the chosen style, on the word (+-2 frames), never on a face | full-res check |
| 10 | Sound sync | impacts/whooshes within +-2 frames of their picture beat | waveform peaks vs cue times |

Overall = unweighted mean. **Pass: criteria 1-4 each >= 7 and mean >= 8.**

## Report (critique-vNN.md, under 400 words)
The score table with evidence (frame numbers, measured values), then "Top 3 fixes", each naming a FRAME RANGE (never a
take name; names change), the criterion and the evidence image path.

## Fix round
One fix owner per flagged frame range: fix only the confirmed problems, re-render only that range
(`npx remotion render ... --frames=A-B`), make a strip, look at it twice, then the critic scores again.
Stop at the pass bar or when the user says stop. Append each lesson (what the critic found, what fixed it) to
`references/LESSONS.md` so the next video starts better. Put the fix INTO the shared engine, not into one video's copy.
