# Module: "What If" episodes

Sources merged: `what-if-animation-main` (MIT, FreshStack; SVG stick figures, 15-25 s), `WhatIf` (no licence;
toon-3D ball heads, Three.js + Remotion, 1-15 min, 16:9), `What IF (Prompts).docx` (title generator).

## The format
- Second person: the viewer is the test subject. One change to one human ability, pushed to a vivid extreme with a
  number: "What If You Had 500 IQ?", "What If One Second Felt Like Ten?", "What If Your Reaction Time Was 10x Faster?"
- Titles: start with "What If", end with "?", 6-8 words, Title Case, one change only, about the viewer's body or mind,
  curious not horror, no ALL CAPS, no emoji.
- Seven beats (short episode): cold open of quick demos -> the premise as a title -> the fun (three escalating
  demos) -> the turn built on ONE real, checked fact with a number -> consequence -> cliffhanger or question.
  45-65 words for 15-25 s. Every line must be a picture.
- Pace: ~27 cuts/min in the opening (short), 18-25 cuts/min with 2-3.5 s median shots (long form), a 2D number card
  every 3rd-5th shot and a day-counter HUD (long form only).
- Look (long form, measured): night indigo `#38407e` walls / `#59659f` floor, day beige `#d6ccb9`, sky `#d5e9f5`,
  accents teal `#3fd6b4`, gold `#e2b33c`, red `#ef4e64`; ~140 words/min; -14 LUFS.
- Original cast only; never a channel's hero; never claim how the viral channels are made.

## Running it
- 15-25 s short: `what-if-animation-main/` (needs ElevenLabs; reports credits per run).
- 1-15 min: `WhatIf/` (`python scripts/setup.py`, then `selftest.py`; free local voice optional).
- In the core engine: possible for a vertical short (second-person script, `clean` or `pop` captions, night look for
  the turn), but the core has no HUD/number-card layer; use the WhatIf kit when the user wants those.
