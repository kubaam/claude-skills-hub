# Module: Blender routes

Sources: `make-short.zip` (MIT, nocodehack; Blender v3 engine, critic loop, 37 MB), `claude-blender-skills-main`
(MIT, Mr omi; realistic Blender shots), `in-this-town-kit` (no licence; Roblox-like blocky "In This Town" shorts,
Windows + Blender 5.2, free voice, word captions).

## What the core took
The independent critic, the rubric and "never self-score" (09_CRITIC, from make-short), the contract file, the
"numbers AND eyes" gate, versions per round, the lessons file.

## Rules worth keeping
- Measure a reference first: shots per 10 s, saturation, luma, face height, caption style (make-short `measure.sh`).
- Faces 30-40 % of frame in character shots; a 12-24 frame reaction hold after each gag; whips ~6 frames; no blur on
  a gag frame.
- A 60 s film renders in ~21 min on a gaming-laptop GPU in EEVEE; ask before rendering if the user is recording or
  editing (the GPU is loaded).
- Roblox-like look (in-this-town): original blocky avatars, not Roblox's models or clothing; "not affiliated" stays true.

## Running it
| Want | Run |
|---|---|
| bean characters in a painted Blender world + critic | unzip `make-short.zip` to `%USERPROFILE%\.claude\skills\make-short` (Claude Code only) |
| realistic Blender shots | `claude-blender-skills-main/` |
| blocky town story shorts | `in-this-town-kit/` (`pip install -r requirements.txt`, `python make.py`) |
