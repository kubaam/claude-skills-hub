# code/ — the ULTRA-HYBRID mini studio (Remotion 4 + @react-three/fiber 8 + three 0.170, TypeScript)

Tested end to end: `npm ci` → type-check → gates → stills → full preview render → audio mix → finish (-14 LUFS, QA).

## Setup once
- Node.js 20+ (LTS), Python 3.10+ with `pip install numpy pillow`, ffmpeg + ffprobe on PATH.
- Optional for word timings: `pip install faster-whisper` (or `openai-whisper`).
- `npm ci` in this folder.

## Run it
- Windows: double-click `render.bat`. Mac: double-click `render.command`. Both run the same steps:
  pick a video → gates (stops on FAIL) → choose **1 Preview** (540x960, premium) / **2 Video** (1080x1920, premium) /
  **3 Basic** (540x960, no post, fastest) → render to `out/<video>_<comp>_vN.mp4` (never overwrites) → if
  `work/<video>/mix_raw.wav` exists, `tools/finish.py` masters and muxes it and writes the QA files.
- By hand (checks and renders `01_example`; the render scripts handle any video): `npm run typecheck`, `npm run gates`, `npm run still`, `npm run still:basic`, `npm run preview`,
  `npm run video`, `npm run studio` (live editing). Pick the story with the env var `VIDEO=02_my_story`.
- GPU: the scripts pass `--gl=angle`. Set `REMOTION_GL=swangle` (CPU) or `egl` if your machine needs another backend.
- Render on your own computer, never a huge cloud render.

## Make your own video
Copy `src/videos/_template` to `src/videos/02_my_story` and edit:

| file | what |
|---|---|
| `timeline.ts` | words + shots; generate it from the real voice with `src/engine/tools/timeline.py` |
| `stage.ts` | who stands where, paths, seats |
| `takes.ts` | camera takes (sizes ECU…EWS, push-ins, travel instead of cutting) |
| `set.tsx` | which sets and props |
| `look.ts` | story mood (basic look) + `POST` (premium look track) + `POST_TWEAK` + `CAPTIONS` |

`look.ts` premium fields:
```ts
export const POST: readonly (readonly [number, PostLook])[] = [[0, 'day'], [540, 'golden']]; // [frame, look]
export const POST_TWEAK: DeepPartial<PostSettings> | null = null;   // per-video override of any post setting
export const CAPTIONS: CaptionStyle = 'rc';                          // 'rc' | 'pop' | 'clean' | 'off'
```
Looks: `day`, `golden`, `night`, `storm`, `interior`, `dawn`. Depth of field follows the camera: each take's
size gives a focus distance and a circle-of-confusion value, blur = cInf × 0.12 px (max 4 px). Characters are
alpha-tested cards: they stay sharp, only their silhouette gets ink.

## Sound + finish (after picture lock)
```
python tools/audio/words.py work/02_my_story/voice.wav work/02_my_story/words.json
python src/engine/tools/timeline.py script.txt work/02_my_story/words.json work/02_my_story/voice.wav src/videos/02_my_story/timeline.ts
python tools/audio/music.py work/02_my_story/music.wav --dur 58.4 --style march
python tools/audio/sfx.py work/02_my_story/cues.json work/02_my_story/sfx.wav --dur 58.4
python tools/audio/mix.py work/02_my_story/voice.wav work/02_my_story/mix_raw.wav --music work/02_my_story/music.wav --sfx work/02_my_story/sfx.wav
python tools/finish.py out/02_my_story_Preview_v1.mp4 work/02_my_story/mix_raw.wav "My Title"
```
- Mix: voice untouched; music bed -14 dB under the voice (gated RMS); SFX peaks at 0.4× the voice peak.
- Finish: one linear gain to -14 LUFS, limiter at -1 dBTP, mux, then QA → exit 2 on a hard fail;
  writes `<name>_qa.json` and a contact sheet `<name>_qa.jpg`.
- Extra QA: `python tools/qa/flicker.py out/x.mp4`, `python tools/qa/analyze_pacing.py out/x.mp4 --json p.json`
  (targets: 56±4 camera beats/min, mean L* 50-54), `python src/engine/tools/sheet.py out/x.mp4 out/sheets 0.5`.

## Map
| path | what |
|---|---|
| src/engine/chars/charparts.ts | 20 characters (LOOKS, SHAPES), body parts, faces, 16 expressions |
| src/engine/chars/rig.tsx | rig: poses, walk, grips, carrying, gaze, mouth |
| src/engine/kits/grocery/*, downtown/* | grocery store + 1930s street block (28 shops, cars, meters, clock) |
| src/engine/look/draw.ts | procedural textures |
| src/engine/look/look.ts | basic look: toon ramp, light rig, sky |
| src/engine/look/premium.ts | premium look presets, look track, DOF from camera |
| src/engine/post/* | multi-pass post (ink edges, DOF, bloom, grade, vignette), from inkbeat-shorts (MIT) + card-mask patch |
| src/engine/render/Video.tsx | render: lights + set + characters + captions + post |
| src/engine/core/*, camera/* | clock, staging, framing solver, continuous camera takes |
| src/engine/check/* | logic checker, framing checker, hard gates |
| src/engine/tools/* | timeline.py, sheet.py (contact sheets), sbs.py (side-by-side vs references) |
| tools/audio/* | words (whisper), music + sfx synthesis (deterministic, royalty-free), level-locked mix |
| tools/finish.py | master + mux + QA |
| tools/qa/* | flicker + pacing metrics (from inkbeat-shorts, MIT) |
