# Module: Vox-style paper-collage explainers

Sources: `vox-director-main` (MIT, Atlas Cloud API + ffmpeg), `vox-explainer-skill-main` (MIT; Seedream keyframes,
Gemini animation, xAI TTS, MiniMax music, ffmpeg assembly).

## The look
Hand-cut paper cut-outs, torn edges, tape, halftone dots, newspaper clippings, bold flat colour per beat, big cut-out
headlines. The look is born in the IMAGE step (each beat is a finished collage poster); motion is added after.

## Rules worth keeping
- Shots 3-6 s, never over ~7 s (AI motion degrades). A beat's narration ~8-10 s = 2 shots (a wide establishing
  collage + a detail).
- Pick a visual style per project before keyframes; never one house style for everything.
- Verify by extracting frames to jpg and looking; you cannot read an mp4 directly.
- Modes: B-roll (topic -> film), A-roll (talking head -> collage segments), C-roll (one photo -> collage), host mode.

## Cost and honesty
Both kits call PAID APIs per image/clip/voice. Tell the user the expected cost before running and get a yes.
Never present AI-generated archive images as real photos.

## Running it
`vox-director-main/` (needs an Atlas Cloud key in the user's own environment) or `vox-explainer-skill-main/`
(needs several provider keys). Keys are never printed or stored by Claude.
In the core engine: not applicable (different medium). The core took one idea: a beat map with a style brief first.
