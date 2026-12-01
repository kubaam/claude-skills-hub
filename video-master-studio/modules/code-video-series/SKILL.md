---
name: code-video-series
description: One-line idea to a finished episodic series of short vertical videos drawn entirely by code (Remotion/React or HyperFrames HTML), with script, per-character TTS voices, music bed, frame QA and an audience vote cliffhanger at the end of each part. Auto-use for "make a series", "cartoon series", "episodic reels", "faceless channel", "explainer series", or any multi-part video made without camera or AI-generated pictures.
---

# code-video-series

Pipeline that turns `"<premise>"` into parts 1..N, each 30-75 s, 1080x1920, 30 fps. Every frame is code, so any edit ("make the chart red") is a source change plus re-render.

## 0. Pick the renderer

- React/TypeScript, data-heavy scenes, maps, charts -> Remotion: load `writing-video/modules/remotion/SKILL.md`.
- HTML/CSS/GSAP, kinetic type, UI mockups -> HyperFrames: load `writing-video/modules/hyperframes/SKILL.md` and `motion-doctrine`.
- Default: Remotion for a series (shared components across episodes).

## 1. Series bible (once, `series/bible.md`)

- Premise in one sentence, genre, tone, target platform.
- 2-4 ORIGINAL characters: name, silhouette (drawable from primitives: circles, rounded rects, paths), palette (3 hex colors each), voice id, one verbal tic. Never use franchise characters, logos or likenesses.
- World: 3-5 reusable locations as drawable backgrounds.
- Episode arc: each part = hook (0-3 s) -> escalation -> cliffhanger choice with two options A/B.

## 2. Episode script (`series/epNN/script.md`)

Scene list: `scene id | duration s | location | characters | line(s) | on-screen caption | camera move`. First line is a pattern interrupt, no intro. Last scene asks "What happens next? A: ... / B: ..." and freezes on the poll card. Use `yt-script` hook formulas for line 1.

## 3. Assets in code

- `src/characters/<Name>.tsx`: pure component, props `{pose: "idle"|"talk"|"shock"|"walk", frame}`; mouth open/close driven by the voice amplitude array (lip-sync from audio, step 4).
- `src/locations/<Place>.tsx`: parametrized backgrounds (time of day, glow).
- `src/scenes/epNN/sceneMM.tsx`: composes location + characters + caption; timing from `script.md` (seconds * fps).
- Zero raster AI images. Fonts from Google Fonts only.

## 4. Audio

- Voices: TTS per character (`elevenlabs`, `azure-text-to-speech` or `fish-audio-tts` module). One file per line, `public/audio/epNN/<scene>-<line>.mp3`.
- Compute per-frame amplitude (Remotion `getAudioData` + `visualizeAudio`) for mouth movement.
- Music bed: `acestep` or `lyria` module, ducked -14 LUFS under dialogue; final mix -14 LUFS integrated for Instagram/TikTok.
- Captions: word-timed from the TTS timestamps (`remotion-captions`), overlay style, never a bottom band.

## 5. Frame QA (before the user sees anything)

Render stills of the first, middle and last frame of every scene (`npx remotion still <comp> --frame=N out.png`), view them, and fix:
- text overflow or clipping outside 1080x1920 safe area (top 220 px, bottom 380 px reserved for platform UI),
- characters overlapping captions,
- off-palette colors, empty frames, audio/scene length mismatch (scene shorter than its line).
Loop fix -> re-still until clean. Only then `npx remotion render <comp> out/epNN.mp4 --codec h264 --crf 18`.

## 6. Deliver

- `out/epNN.mp4`, `out/epNN-cover.png` (frame with the strongest expression), caption text with the A/B vote prompt, `instagram`/`yt-package` for title and caption.
- Next episode: read poll result from the user, continue from the chosen branch, reuse all components.

## Edits

Any change request maps to one source edit (component prop, palette token, line in `script.md`), then re-run step 5 for affected scenes only.
