# 3d-threejs — 2D In 3D Toon Pipeline

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1553` domain files across `88` repos).

## The prompt
*Source: `VisualxIntelligence` | signal=50.8*

Copy everything inside this block, fill the placeholders, and paste it as a single message.

````markdown

Rig and animate a GLB-referenced img2threejs character whose surfaces are already built.

## Inputs

```
GLB reference:   <ABSOLUTE_PATH_TO_GLB>
Demo id:         <subject-id>
Showcase root:   <PATH_TO_img2threejs-showcase>
Motion wanted:   <e.g. "walk cycle", "idle breathing", "draw the sword">
Props:           <rigid items held or worn — sword, bag, tool — or NONE>
```

## What can and cannot be 1:1 here

This is the stage where "match the GLB exactly" most often means matching something the file does
not contain. Establish which case you are in at Step 0 and put it in the report:

| | |
|---|---|
| **Rig, when the GLB carries none** | `skinCount: 0`, `animationCount: 0`, no `JOINTS_0`/`WEIGHTS_0` — there is nothing to match. Every joint, radius, weight and pose is **computed**, and each must trace to a measurement of this model or a cited gait dataset. Report them as computed, never as matched. |
| **Rig, when the GLB carries one** | matching it is a different deliverable from this pipeline's contract, and a licence question. Stop and ask. |
| **Bind-pose proportions** | these *are* 1:1 and must stay so. Joint positions come from the built model's own measured bounds, so a knee sits where the shin mesh ends. Re-measure after rigging: binding must not move a vertex at rest. |
| **Anything below the cell size** | a resolution statement, not a rig problem. |

The one 1:1 check this stage owes the reference: **the rest pose must still match.** Re-run the band
comparison after binding. A skeleton that shifts the figure at phase 0 has broken the shape the
previous two passes measured, and no motion quality makes that acceptable.

## Step 0 — Confirm there is no rig to copy

```bash
python3 forge/stage1_intake/probe_glb.py <glb> --out glb-probe.json
python3 -c "import json;d=json.load(open('glb-probe.json'));print({k:d.get(k) for k in ('skinCount','animationCount')})"
```

A baseline asset typically reports `skinCount: 0`, `animationCount: 0` and carries no `JOINTS_0` or
`WEIGHTS_0` on any primitive. If so, **state it in the report**: there is no rig in the asset, so
every joint position, every skin weight and every pose is computed here. That is also the honest
answer to "which part of this is actually procedural" — this part is, with no alternative.

If the GLB *does* carry skins or animations, stop and ask. Copying them is a different deliverable
with a different licence question, and this pipeline's contract is that reference topology and
materials are never copied into the factory.

## Step 1 — Joints from the model's own bounds, never from fractions of figure height

The factory's parts are named anatomically, so a knee goes where the shin mesh actually **ends**.
Measure the built model and write the table into the rig module. From a real subject:

```
boots        y -0.001 .. 0.167      ankle at the boot top
shins        y  0.158 .. 0.433      knee at the shin top
trousers     y  0.522 .. 1.154      hip below the belt
torso+arms   y  0.974 .. 1.602      shoulder below the neck
head         y  1.525 .. 1.749
```

`left` and `right` are the **character's**, so left is at positive x when the figure faces +z. Write
which way your figure faces and derive from it; do not carry this sentence over unchecked.

## Step 2 — Skin, unless the part is a rigid prop

Decide per part, and record the reason:

- **Skinned**, when one mesh spans a joint. A single node holding the torso *and both arms* cannot
  swing an arm by rigid rotation, and linear blend skinning is also what keeps the surface
  continuous at hip and shoulder where rigid parts open a visible gap.
- **One bone, rigid**, for a prop. A sword allowed both the arm chain and the pelvis measured
  **44.7% arm-bound and 55% hip-bound** — one solid object split between the hand holding it and the
  body it hangs beside, so every arm movement stretched it and the scabbard tore away from the hilt.
  A rigid prop wants a rigid attachment.

## Step 3 — Weights fail in three independent ways. All three need fixing.

This is the core of the stage. Each defect below has a different cause and **none of the three fixes
addresses another**. Skipping any one produces motion that looks wrong in a way weight tuning cannot
reach.

### 3a. Influence radius, not point distance — or the torso follows the arms

Weighting by raw distance to a bone *segment* reads the body inside out: a

*(truncated for brevity)*

---


## Strings drawn into the picture
*Source: `ww-w-ai` | signal=46.4*

Captions change per language by themselves. A string drawn into the picture does not: a brand on a
wall, a quoted post. Mark each one with `Reel.pictureText(key, fallback)` in `reel.html`:

```js
ctx.fillText(Reel.pictureText("brand", "Morning Brief"), x, y);
```

The fallback is the base language's text. A base render always draws the fallback. Put each
language's text in `dub/<code>/plan.json` under `meta.overlay.picture`:

```json
{ "meta": { "lang": "es", "overlay": { "picture": { "brand": "Resumen de la mañana" } } } }
```

Render that language's picture, then dub it:

```
render.mjs <dir> --no-captions --lang <code>   # out/picture-<code>.mp4 + .bed.wav + .timings.json
dub.mjs <dir> --lang <code>                    # uses out/picture-<code>.mp4 when it exists
```

Size and place a picture string from its measured width in that language
(`ctx.measureText(Reel.pictureText(key, fallback)).width` with `ctx.font` set), never from a width
fixed for the base language: a unit or label slot sized for `명` does not hold `people (est.)`. After
each language picture render, run `state-checks.mjs <dir> --lang <code>` and read its overlap list.

The page gets `Reel.lang` (the code; the plan's own language in a base render) and the strings
before `ready`. A key missing from `meta.overlay.picture` draws its fallback and, when the language
supplied other strings, records `picture-string-missing` (a fact: the fallback may be intended).
`Reel.overlayText(overlay, key, fallback, {dub, base})` does the same for 2D layer labels
(`overlay-text-missing`), silent for the base language. `validate-plan.mjs <dir>/dub/<code>` lists the
keys that `reel.html` and `src/` read and the dub's `meta.overlay` lacks. Segments go to
`out/segments-<code>/`, so the base picture's cache is never touched. A segment whose three probe
hashes equal the base segment's is copied from it, so only shots that draw a changed string render.
The probe sees three frames: a string that shows only between them is not noticed, so name such a
shot with `--only <id>`.

Every render records, with each segment (`picture` in the segment's `.json`), every picture
string its page read up to the end of that segment — while loading, warming up, probing and
drawing earlier segments too, since a page may read a string once and keep it. A language render
copies a base segment without probing it when none of those reads is a key that language sets and
none read `Reel.lang`; the other segments are probed as usual.
This trusts the base picture's cache: after changing the page, render the base picture again
first, or pass `--probe-all` to probe every segment.

Each language, including the first one, lives in its own folder:

```
<reel-dir>/dub/<code>/
  plan.json     # same line ids as the base plan, text/say in <code>, meta.voice, meta.lang,
                #   and each line's own voice where that language needs one
  voice/        # voice.mjs <reel-dir>/dub/<code>  ->  line-<id>.wav + timings.json
```

`dub.mjs <reel-dir> --lang <code> --init-plan [--copy]` writes `dub/<code>/plan.json` from the base
plan: each line keeps its id, `pauseBeforeMs`, `pauseAfterMs`, `lead` and `rate`; `meta.lang` is
`<code>`; each line's `text` is empty (a plan line needs a non-empty `text`, so the empty ones are
the translation still to write), and `meta.pronounce`, the `meta.overlay` strings and the speaker
fields of `meta.voice` (`voiceId`, `refAudio`, `refText`, `refTokens`) are left empty or out. With
`--copy` the base text, `say`, notes, pronounce, overlay and voice are kept as they are (a dub in
the base language, or a copy to translate in place). It never overwrites an existing plan. After it:
translate each line's `text` and `say`, and set `meta.voice` for the language.

The picture's time is the reference. `dub.mjs` fits each line in four steps, in this order:

1. **Trim.** Each take is cut to its voiced span plus 0.05 s head and 0.3 s tail (an RMS scan at
   −50 dBFS; an internal pause is never touched) — a take's edge silence, not its speech, should
   never be what decides whether it fits its slot. The trimmed lead is not lost: the clip is
   placed that long (after the speed change) after the slot start, so the first sound lands where
   the voice's own `timings.json` puts it (at most the room the slot has left).
2. **Speed.** The trimmed audio is placed at its base line's slot (that base line's start to the
   next base line's start; the last line's slot runs to the film's end). A line lo

*(truncated for brevity)*

---


## 提示词
*Source: `VisualxIntelligence` | signal=43.8*

```text
You are the director, motion designer, engineer and sound designer of ONE 10-second motion-design film.
The goal is the most classic, yet most stunning form of this style — award-shortlist / high-end commercial quality. A clean,
template-looking result is a fail. Benchmarks: Buck, ManvsMachine, Ordinary Folk, Giant Ant, Territory Studio, Apple keynote
motion, Pentagram motion identities, top Behance/Motionographer features, top 抖音/B站 designer accounts.

# Style
弥散渐变 / 玻璃拟态 Gradient Blur (Aurora) & Glassmorphism

# Output (fixed)
- 1920×1080, 30 fps, exactly 10.000 s (300 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
HTML WebGL: aurora mesh-gradient shader + glass refraction (SDF lens, chromatic dispersion) + DOM/CSS backdrop-filter glass cards
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「Liquid Glass」2025–26 AI-product-launch aesthetic: slow, translucent, expensive.
- Deep indigo-black base; 4–5 aurora blobs (violet/blue/cyan/magenta, adjacent hues only) drifting on bezier paths, blending into a mesh gradient, 3–5% noise dithering (no banding).
- Frosted glass cards (backdrop blur ~30px, 5–10% white fill, 1px 30% white inner highlight, large radius) float in with parallax depth and slight 3D tilt; micro-UI inside (chat bubble, voice waveform, toggles) animates with opacity + 8px rise.
- WOW: a Liquid-Glass lens (true refraction, chromatic dispersion on the rim, specular edge) glides across and magnifies the aurora and the cards.
- Title (invented product, e.g. "Aurora — think in light") in a light elegant sans; sine/breathing easing everywhere; nothing fast.
Sound: ambient cinematic pad, soft shimmer, very subtle UI ticks.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
大面积高斯模糊的彩色光斑（aurora/mesh gradient）缓慢漂移作底，磨砂半透明玻璃卡片浮在其上。苹果 iOS 26 Liquid Glass 与各家 AI 产品发布把这一风格推成 2024-2026 科技品牌片的默认视觉，气质是'慢、透、高级'。
视觉特征 大色斑高斯模糊漂移, 磨砂玻璃卡片, 1px高光描边, 邻近色低对比配色, 缓慢呼吸感节奏
关键技法 底层 aurora：3~5 个纯色大圆 blur 80~150px，各自沿贝塞尔路径 20~40 秒漂移循环，彼此 blend 出 mesh gradient 感
玻璃卡片配方：backdrop-filter blur(20~40px) + 白色 5~10% 填充 + 1px 白色 30% 内描边 + 大半径圆角
配色用邻近色 2~3 色（紫蓝青/橙粉红），撞色会脏；暗底亮斑比亮底更出效果
全局叠 3~5% 噪点防 banding（与颗粒质感技法交叉）
缓动接近 linear 或 sine 呼吸曲线，一切都慢——快动作会立刻破坏气质；文字入场也只用 opacity+8px 位移

# How to work
1. Treatment. Write down one clear idea: a hook in the first 0.5 s (never open on more than 0.3 s of empty or black), an
   escalation, one unmistakable hero moment at ~60–75 % of the runtime, and a composed end frame held ~0.8–1.2 s with living
   micro-motion. Map every signature feature above to a moment. Keep one cue sheet (beats and hit times) that both the
   picture and the sound read from.
2. Key frames before motion. Build the look, render stills at 6–10 key times and actually look at them. Each still should be
   poster-worthy: composition, hierarchy, negative space, type set properly (kerning, line-height, weight contrast, CJK
   punctuation, ~5 % safe margins). Iterate until nothing looks default, generic, cramped or "AI-template".
3. Motion. Build the choreography and preview at low resolution. Step through the fastest moves frame by frame: spacing,
   easing, arcs, overlap, anticipation and follow-through, motion blur. No unintended dead spans; the energy follows the music.
4. Sound. Write genre-correct music and sound design locked to the cue sheet. Check that visual hits land on audio onsets.
   Master to the output spec.
5. Final. Render at full resolution (motion blur where apt), then check: exactly 10.00 s, resolution, fps, audio present and at
   the right loudness, no black frames, no fallback fonts or tofu, no clipped elements at the frame edges, no shimmer on thin
   lines, no gradient banding. Fix and repeat until you would submit it to a festival.
6. Write an honest self-critique: what is strongest, what is weakest, what you would do with more time.

# Rules
- Rendering must be deterministic: every frame is a pure function of time t. Seeded randomness only; physics and particles
  precomputed or closed-form; no real-time clocks; no state-triggered CSS transitions. A reliable route: a web page that can
  draw any t

*(truncated for brevity)*

---


## 提示词
*Source: `VisualxIntelligence` | signal=43.8*

```text
You are the director, motion designer, engineer and sound designer of ONE 10-second motion-design film.
The goal is the most classic, yet most stunning form of this style — award-shortlist / high-end commercial quality. A clean,
template-looking result is a fail. Benchmarks: Buck, ManvsMachine, Ordinary Folk, Giant Ant, Territory Studio, Apple keynote
motion, Pentagram motion identities, top Behance/Motionographer features, top 抖音/B站 designer accounts.

# Style
赛博朋克 HUD / FUI Cyberpunk HUD / FUI (Fictional UI)

# Output (fixed)
- 1920×1080, 30 fps, exactly 10.000 s (300 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
HTML: SVG/Canvas FUI layers + Three.js wireframe hologram; seeded random data; glow/scanline post pass
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「目标锁定 TARGET ACQUIRED」Cyberpunk HUD / FUI, film-UI grade (Territory Studio-level density & restraint).
- Deep teal-black; cyan #00E5FF linework with orange/red #FF6A00 alert state; hex grid, concentric rotating rings with ticks, radar sweep (conic) with blips, data columns (monospace numbers rolling 3–5 frames then settling), typewriter status lines with cursor, sparkline graphs, a central Three.js wireframe hologram (globe or drone) with scanlines.
- Layered build-up: lines draw on in hierarchical staggered order → data comes alive → a target is found → lock brackets snap 1.4 → 1.0 (fast-out slow-in) → everything flips to alert orange with 'TARGET LOCKED / 目标锁定', coordinates "N31°14′ E121°29′".
- Glow, slight chromatic aberration, scanlines, restrained micro-glitches.
Sound: darksynth pulse + HUD beeps, scan sweeps, ascending lock-on tone, alarm on lock.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
模拟科幻电影/游戏界面的抬头显示包装：青橙霓虹线框、目标锁定框、雷达扫描、数据流小字。在科技数码测评、游戏剪辑（赛博朋克2077、EVA 二创）、军事航天科普和 AI 产品演示中作为『科技感』的默认皮肤，B 站 AE HUD 案例教程播放量达 20 万。
视觉特征 青色/橙色霓虹线框, 目标锁定框与十字准星, 雷达/环形扫描 loop, 等宽小字数据流与打字机文字, 六边形网格与辉光
关键技法 线框生长：SVG stroke-dasharray/dashoffset 描边动画，元素按层级错帧展开
环形雷达：conic-gradient 扫描扇区旋转 loop + 目标点闪烁
数字滚动：随机数快速跳变 3~5 帧后落定真实值；文字打字机 + 光标闪烁
锁定框：四角括号从大到小收缩吸附目标（scale 1.4→1.0 + 快出缓入）
全局外发光（glow）+ 轻微色差 + 扫描线叠加统一质感

# How to work
1. Treatment. Write down one clear idea: a hook in the first 0.5 s (never open on more than 0.3 s of empty or black), an
   escalation, one unmistakable hero moment at ~60–75 % of the runtime, and a composed end frame held ~0.8–1.2 s with living
   micro-motion. Map every signature feature above to a moment. Keep one cue sheet (beats and hit times) that both the
   picture and the sound read from.
2. Key frames before motion. Build the look, render stills at 6–10 key times and actually look at them. Each still should be
   poster-worthy: composition, hierarchy, negative space, type set properly (kerning, line-height, weight contrast, CJK
   punctuation, ~5 % safe margins). Iterate until nothing looks default, generic, cramped or "AI-template".
3. Motion. Build the choreography and preview at low resolution. Step through the fastest moves frame by frame: spacing,
   easing, arcs, overlap, anticipation and follow-through, motion blur. No unintended dead spans; the energy follows the music.
4. Sound. Write genre-correct music and sound design locked to the cue sheet. Check that visual hits land on audio onsets.
   Master to the output spec.
5. Final. Render at full resolution (motion blur where apt), then check: exactly 10.00 s, resolution, fps, audio present and at
   the right loudness, no black frames, no fallback fonts or tofu, no clipped elements at the frame edges, no shimmer on thin
   lines, no gradient banding. Fix and repeat until you would submit it to a festival.
6. Write an honest self-critique: what is strongest, what is weakest, what you would do with more time.

# Rules
- Rendering must be deterministic: every frame is a pure function of time t. Seeded randomness only; physics and particles
  precomputed or closed-form; no real-time clocks; no state-triggered CSS transitions. A reliable route: a web page that can
  draw any time t on request, captured frame by frame with a headless browser and encoded with ffmpeg (or

*(truncated for brevity)*

---


## 提示词
*Source: `VisualxIntelligence` | signal=43.8*

```text
You are the director, motion designer, engineer and sound designer of ONE 10-second motion-design film.
The goal is the most classic, yet most stunning form of this style — award-shortlist / high-end commercial quality. A clean,
template-looking result is a fail. Benchmarks: Buck, ManvsMachine, Ordinary Folk, Giant Ant, Territory Studio, Apple keynote
motion, Pentagram motion identities, top Behance/Motionographer features, top 抖音/B站 designer accounts.

# Style
液态流动 Liquid Motion

# Output (fixed)
- 1920×1080, 30 fps, exactly 10.000 s (300 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
HTML WebGL2 fragment shader: 2D SDF metaballs (smooth-min) + fake 3D lighting from field gradient normals, text SDF for the logo
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「液态创世」Liquid logo genesis — glossy, organic, high energy.
- Deep plum ground; glossy candy liquid (hot orange → pink → violet) with specular highlights and fresnel rim so it reads like thick 3D liquid, not flat blobs.
- 0–2s: droplets fall and splash with squash on landing; 2–4s: blobs merge via metaball fusion — stretched necks, snap, 2–3 frame rebound; secondary droplets follow 2–3 frames late;
- 4–6s: a big liquid wave floods across the frame as a transition (wavy front with 3–5 phase-offset bulges);
- 6–8.5s: the liquid coalesces into a wordmark (e.g. "FLUX") — text SDF blended with the metaballs;
- 8.5–10s: a last drip falls from the logo and ripples; hold.
Ease: flung, never uniform (cubic-bezier(0.22,1,0.36,1)).
Sound: bubbly gloops, pour, splash, drip, deep bass swell under a glossy synth bed.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
图形像液体一样流动、拉丝、滴落、融合：转场是一泼颜料漫过屏幕，logo 从一滴液体聚合成形。有机、解压、高能量，广泛用于音乐视频、食品饮料广告和转场包装。
视觉特征 波浪边缘转场, 拉丝与滴落, metaball融合, 次级液滴跟随, 有机曲线永不直线
关键技法 液态转场：遮罩路径手 K 波浪形前沿扫过画面，前沿加 3~5 个错相位的凸起
metaball 融合的通用伪造法：高斯模糊(20px+) → 提高对比度阈值（AE 用 Levels 收紧、Web 用 feColorMatrix alpha 阈值），两球靠近即自动'粘连'
拉丝-断裂-回弹：主形离开时留一条细颈，断裂瞬间两端各回弹 2~3 帧
缓动前快后慢 cubic-bezier(0.22,1,0.36,1)，液体只会被'甩'出去不会匀速
次级液滴延迟主体 2~3 帧跟随（follow-through），落地做扁平化 squash

# How to work
1. Treatment. Write down one clear idea: a hook in the first 0.5 s (never open on more than 0.3 s of empty or black), an
   escalation, one unmistakable hero moment at ~60–75 % of the runtime, and a composed end frame held ~0.8–1.2 s with living
   micro-motion. Map every signature feature above to a moment. Keep one cue sheet (beats and hit times) that both the
   picture and the sound read from.
2. Key frames before motion. Build the look, render stills at 6–10 key times and actually look at them. Each still should be
   poster-worthy: composition, hierarchy, negative space, type set properly (kerning, line-height, weight contrast, CJK
   punctuation, ~5 % safe margins). Iterate until nothing looks default, generic, cramped or "AI-template".
3. Motion. Build the choreography and preview at low resolution. Step through the fastest moves frame by frame: spacing,
   easing, arcs, overlap, anticipation and follow-through, motion blur. No unintended dead spans; the energy follows the music.
4. Sound. Write genre-correct music and sound design locked to the cue sheet. Check that visual hits land on audio onsets.
   Master to the output spec.
5. Final. Render at full resolution (motion blur where apt), then check: exactly 10.00 s, resolution, fps, audio present and at
   the right loudness, no black frames, no fallback fonts or tofu, no clipped elements at the frame edges, no shimmer on thin
   lines, no gradient banding. Fix and repeat until you would submit it to a festival.
6. Write an honest self-critique: what is strongest, what is weakest, what you would do with more time.

# Rules
- Rendering must be deterministic: every frame is a pure function of time t. Seeded randomness only; physics and particles
  precomputed or closed-form; no real-time clocks; no state-triggered CSS transitions. A reliable route: a web page that can
  draw any time t on request, captured frame by frame with a headless browser and encoded with ffmpeg (or a Blender script
  that renders a PNG sequence).
- Assets:

*(truncated for brevity)*

---


## 7. Three.js (optional)
*Source: `edenfunf` | signal=41.4*

Add a Three.js scene behind the slides for ambient motion. The key rules:

- **Own rAF loop** — do not integrate with the HF seek timeline. Three.js runs its own `requestAnimationFrame` loop independent of playhead position.
- **One persistent canvas** — create the canvas once; update geometry/materials in-place per scene.
- **Guard renderer creation** — WebGL may be unavailable (software-GL environments, some CI contexts). Create the renderer inside try/catch once; if it fails, hide the canvas and expose no-op stubs. Do not spam `console.error` — silence it during creation and restore it in `finally`.
- **Full-bleed, behind content** — fix the canvas at `z-index: 0`, `pointer-events: none`, behind scene frames at `z-index: 1`.
- **Transparent scene frames** — set scene backgrounds to `transparent` so the 3D canvas shows through. Use a radial-gradient scrim on the text container (not the scene frame itself) to keep type legible while letting 3D show in the margins.
- **Expose a mood hook** — export `window.__threeApplyMood(sceneKey)` so the visibility controller can switch particle colors, toggle sub-objects, or change the clear color when the active scene changes.

```js
// In index.html — Three.js setup (module script)
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js";

var canvas = document.getElementById("three-canvas");
var renderer = null;
var _err = console.error;
console.error = function () {}; // silence THREE's multi-line GPU error during init
try {
  renderer = new THREE.WebGLRenderer({ canvas: canvas, alpha: true, antialias: true });
} catch (e) {
  // renderer stays null
} finally {
  console.error = _err;
}

if (!renderer) {
  // Graceful degradation — branded layout is the fallback.
  canvas.style.display = "none";
  window.__threeApplyMood = function () {};
  // Do NOT start the rAF loop.
} else {
  renderer.setSize(1920, 1080);
  renderer.setPixelRatio(1);
  canvas.style.cssText =
    "position:fixed;top:0;left:0;width:1920px;height:1080px;z-index:0;pointer-events:none";

  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(60, 1920 / 1080, 0.1, 1000);
  camera.position.set(0, 0, 5);

  // --- build your particle system, meshes, etc. here ---

  // Mood config: map sceneId → visual state (colors, sub-object visibility, bg color)
  var MOODS = {
    cover: {
      /* particle color, opacity, bg ... */
    },
    problem: {
      /* ... */
    },
    // one entry per scene key
  };

  window.__threeApplyMood = function (sceneKey) {
    var m = MOODS[sceneKey] || MOODS["cover"];
    // update geometry attributes, material opacity, sub-group visibility, etc.
  };
  window.__threeApplyMood("cover"); // apply initial state

  // --- own rAF loop ---
  var lastTime = null;
  function animate(ts) {
    requestAnimationFrame(animate);
    if (lastTime === null) lastTime = ts;
    var dt = Math.min((ts - lastTime) / 1000, 0.05);
    lastTime = ts;
    // update particles, rotate objects, etc.
    renderer.render(scene, camera);
  }
  requestAnimationFrame(animate);
}
```

**CSS for transparent scene frames + scrim:**

```css
/* Three.js canvas — always behind everything */
#three-canvas {
  position: fixed;
  top: 0;
  left: 0;
  width: 1920px;
  height: 1080px;
  z-index: 0;
  pointer-events: none;
}

/* Scene frames are transparent so the 3D canvas shows through */
.scene-frame {
  position: absolute;
  top: 0;
  left: 0;
  width: 1920px;
  height: 1080px;
  background: transparent; /* NOT opaque — 3D would be occluded */
  z-index: 1;
}

/* Scrim on the TEXT container — not the scene frame.
   Radial gradient: opaque in the center where text is, transparent at edges
   so 3D shows in the whitespace margins. */
.slide-inner.scrim-light {
  background: radial-gradient(
    ellipse 75% 80% at 50% 50%,
    rgba(255, 255, 255, 0.88) 30%,
    rgba(255, 255, 255, 0.6) 65%,
    rgba(255, 255, 255, 0) 100%
  );
}
```

---

---


## The prompt
*Source: `VisualxIntelligence` | signal=41.3*

Copy everything inside this block, fill the placeholders, and paste it as a single message.

````markdown

Build a procedural Three.js character from a GLB reference using img2threejs 1.5.1.

## Inputs

```
GLB reference:            <ABSOLUTE_PATH_TO_GLB>
Diffuse texture:          <ABSOLUTE_PATH_TO_PNG_OR_NONE>
Reference photo:          <PATH_OR_NONE>
Demo id:                  <subject-id>          # lowercase, hyphenated; becomes src/demos/<id>/
Showcase root:            <PATH_TO_img2threejs-showcase>
Real longest dimension:   <e.g. 1.70 m>         # sanity-checks scale; never used to scale
```

## Force these to the GLB, 1:1

The reference is a **measurement instrument**, and every parameter it genuinely carries is measured
rather than approximated. Do not eyeball, round or "improve" any of these — each one has a source in
the file and a check that proves it landed:

| Parameter | Where it comes from in the GLB | How it is verified |
|---|---|---|
| Size and bounds | node world-space bounds from `probe_glb.py` / `label_glb_nodes.py` | figure height and per-node extents match the reference; state the residual in metres |
| Proportions | per-band widths and centroids | `mesh_reference_compare.py --align landmarks` — `widthDelta`, `depthDelta`, `centroidXDelta`, `centroidZDelta` per band |
| Geometry | the node's own vertex cloud, contoured by Surface Nets at the measured cell | `verify_cells.mjs` reports 0 collisions and every quad rebuilt; `verify_roundtrip.mjs` reports identical vertex and triangle counts, identical colours, and positions inside the quantisation step |
| Base colour | `baseColorTexture` x `baseColorFactor`, sampled per vertex, sRGB decoded to linear | median per-region colour delta against the reference render |
| Roughness, metalness | `metallicRoughnessTexture` green/blue x `roughnessFactor` / `metallicFactor`, per vertex | the emitted material record per region, read back and compared to the GLB's declared figures |
| Region count and extents | `semanticDecomposition` plus measured bounds | every node in `CHARACTER_NODES` appears in the emitted header's `nodes` |

Scale is measured, never fitted: the cell size that recovers the grid must be the measured value
carried at full precision. Rounding a measured 1.504 mm to 1.50 mm shifted the recovered grid and
produced 110,695 apparent cell collisions on one node.

### Three things cannot be 1:1, and saying so is part of the job

Read this before promising a match, because two of the three are commonly assumed to be available
and are not:

1. **Rigging and animation are usually absent from the asset.** A baseline GLB typically reports
   `skinCount: 0`, `animationCount: 0` and carries no `JOINTS_0` or `WEIGHTS_0`. There is nothing to
   match 1:1 — every joint, weight and pose is computed, and that must be reported as computed. If
   your GLB *does* carry skins or animations, say so and ask before proceeding: matching them is a
   different deliverable from this pipeline's contract.
2. **Texture images, the UV atlas and normal maps are deliberately not copied.** SKILL.md's contract
   is that the reference's "topology/materials are never copied into the factory", and the skill
   emits no textures. The *values* above are measured and baked into code; the image files are not
   shipped. A surface detail below the cell size — leather grain, fabric weave — is therefore
   authored procedurally, and must be labelled authored, not measured.
3. **Anything finer than the cell.** A 1.5 mm cell cannot carry a 0.2 mm feature. That is a
   resolution statement, not a tuning failure; lower the cell for that node or state the limit.

If a build genuinely needs the baseline's UV atlas, the pipeline has one gated escape hatch —
`CHARACTER_ALLOW_BASELINE_UV=1`, which `bake_atlas_uvs.py` refuses to run without. It is documented
as an authorised deviation from the no-baseline-assets rule. Using it means the result is no longer
purely code-only, so say that in the report rather than leaving the claim standing.

## Step 0 — Preflight. Do this before anything else and stop if any line fails.

Stage 2 is what makes the result resemble the GLB, and it **skips silently** when numpy is
missing — the run then exits 0 having produced nothing, and Stage 3 re-encodes an empty
directory. That is the single most common way this pipeline "succeeds" and returns a figure
that looks nothing like the reference. So prove the environment first:

```bash
cd <img2threejs checkout>
uv sync

*(truncated for brevity)*

---


## Measured: audio, captions and pacing (2026-11-03)
*Source: `razamit` | signal=38.0*

Measured from the channel's three highest-viewed cartoon shorts, downloaded
at 720x1280 and deleted afterwards. The 15M "He Was A Genius" short ties for
third but is a live-action film clip, not this format, so it was left out.
Speech numbers come from mlx-whisper word timestamps and a demucs vocal
stem; music and effects from the demucs accompaniment stem; loudness from
ffmpeg ebur128; captions from pixel measurement on frames every 0.5 s (and
every frame for a 4 s stretch).

- A: [The Ancient Jar That Warned an Empire](https://www.youtube.com/shorts/VS1Z_Q-Klt8), 31M views
- B: [The Job Nobody Wants in Japan](https://www.youtube.com/shorts/0m6G8pDtzNs), 16M views (the "career development room" short)
- C: [Why Perfect Railroads Don't Work](https://www.youtube.com/shorts/7xS87iActkU), 15M views

| Measure | A (31M) | B (16M) | C (15M) | Average |
|---|---|---|---|---|
| Length | 64.9 s | 60.6 s | 65.2 s | 63.6 s |
| Words | 235 | 225 | 218 | 226 |
| Pace | 218 wpm | 224 wpm | 201 wpm | **214 wpm** |
| Words per 5 s (range) | 15-20 | 16-25 | 13-21 | about 18 |
| Share of runtime the voice is sounding | 93% | 94% | 95% | 94% |
| Gap between sentences, median / p90 | 0.16 / 0.22 s | 0.17 / 0.28 s | 0.21 / 0.24 s | 0.18 / 0.25 s |
| Longest true silence (vocal stem), where | 0.20 s at 62% | 0.16 s at 33% | 0.13 s at 88% | about 0.16 s |
| Mean sentence length, overall / last 20% | 10.7 / 11.0 words | 11.8 / 9.2 words | 11.5 / 11.3 words | 11.3 / 10.5 |
| Narrator median pitch, p10-p90 spread | 174 Hz, 14 st | 184 Hz, 14 st | 209 Hz, 14 st | about 190 Hz |
| Narration starts / ends | 0.00 s / 0.1 s before end | 0.00 s / 0.4 s before end | 0.00 s / 0.3 s before end | wall to wall |
| Integrated loudness | -14.1 LUFS | -14.1 LUFS | -14.1 LUFS | -14.1 LUFS |
| True peak | -2.2 dBTP | -2.1 dBTP | -2.2 dBTP | -2.2 dBTP |
| Loudness range | 2.1 LU | 1.8 LU | 3.2 LU | 2.4 LU |
| Voice stem / bed stem (music plus effects) | -14.2 / -29.5 LUFS | -14.2 / -33.2 LUFS | -14.1 / -32.7 LUFS | bed **about 18 LU under the voice** |
| Bed level in speech gaps vs under words | +0.7 dB | +0.6 dB | +0.8 dB | no ducking |
| Bed tempo (estimate) | about 96 bpm | about 103 bpm | about 117 bpm | about 105 bpm |
| Clearly audible sound effects | about 14 | about 10 | about 8 | about 11 per short |
| Caption x-height / full height (asc. to desc.), share of frame height | 2.1% / 3.4% | 2.1% / 3.6% | 2.1% / 3.4% | 2.1% / 3.5% |
| Caption vertical centre (p10-p90) | 70.6% (70.3-70.7) | 70.4% (70.1-70.7) | 70.4% (70.2-70.9) | **70.5% down** |
| Caption width, median (p90), share of frame width | 19% (32%) | 19% (33%) | 22% (32%) | about 20% |
| Words per caption group | 1.28 | 1.00 | 1.22 | 1.2 |
| Time each caption is on screen, median (p90) | 0.40 (0.53) s | 0.27 (0.53) s | 0.40 (0.53) s | about 0.35 s |
| Distinct camera setups (counted by eye) | about 39 | about 38 | about 41 | **one every 1.6 s** |
| Hard cuts found by ffmpeg scene > 0.3 | 1 | 0 | 1 | almost none |
| Frames where the camera holds still | 4-7% | 1-2% | 1-2% | camera nearly always moving |

What the numbers say, beyond the table:

- **Voice.** One bright, very animated narrator (median pitch around
  175-210 Hz, a wide 14-semitone swing) with breaths and pauses edited out.
  There is no dramatic silence before the twist in any of the three; the
  longest gap anywhere is 0.2 s. Pace stays flat to the last line. Only B
  shortens its sentences at the end (12.5 words down to 9).
- **Music.** A real music bed runs under every second (the mix never drops
  below -50 dBFS, and the bed stem does not follow the voice envelope, so it
  is not separation leakage). It is a light, bouncy instrumental: 52-66% of
  its energy is below 300 Hz (bass and a soft kick pulse about every 1.15 s
  in B) with a plucked, step-wise lead melody around 400-1,000 Hz on top.
  It sits about 18 LU (about 21 dB RMS) under the voice, never ducks and
  never builds. In B the texture turns darker and more sustained at the
  reveal (night-blue section) while the level stays the same.
- **Sound effects.** Roughly 8-14 clearly audible effects per short, about
  one every 4-8 s, placed on physical action beats rather than on cuts: a
  broadband smash or whoosh of 0.2-0.4 s (B's button smash at 1.2 s is the
  loudest event in that bed), short low thumps for impacts and landings, and
  quick clicks and ticks. They rise 25-40 dB over the bed in the highs but
  stay under the voice. Types are inferred from spectra, not by

*(truncated for brevity)*

---


## Pipeline
*Source: `yahiafarid1` | signal=37.6*

1. **Ideas → topic → facts.** When the user has no topic, or asks for ideas, run an idea round
   (`references/VIRAL_IDEAS.md` has the data, sources, rubric and fact rules):
   - **What wins now** (a few YouTube-research calls; ask first if the connector bills credits):
     - The reference channel's most popular shorts: `youtube_channel_shorts` with channel_id
       `<REFERENCE_CHANNEL_ID>` (the channel whose shorts you study) and sort_by `popular`. Add any new titles to `TOPICS_DONE.md`.
     - Niche breakouts: `faceless_outliers_videos` with a semantic `query` per winning kind (e.g. "animated short
       revealing the hidden reason behind a strange historical invention, trick or law, with a twist ending"),
       videoType `shorts`, languages `["english"]`, minOutlierScore 3. Ignore off-niche hits (games, gadgets).
       Note the title patterns, and add taken stories to `TOPICS_DONE.md`.
   - **Candidates:** collect ~30 true stories from the source list, with WebSearch/WebFetch. Map each one to a
     winning kind: hidden reason behind an old object or practice, foreign system or loophole, brain psychology,
     money trick or scam, fable or paradox.
   - **Score** each with the 10-test rubric (out of 20). For the top 10, check freshness with `youtube_search`
     (type `shorts`): drop a story already done above 1M views in the last 12 months, or find a fresh angle.
   - **Present 5-8 ideas** with: a working title in a winning pattern, the one-line hook, the object, the mechanism
     + analogy, the score breakdown, why it could go viral (its kind's reference numbers), and 2-3 sources. Save
     them all to `references/IDEAS_BANK.md`. The user picks one.
   - **Research the pick:**
     - ≥2 independent solid sources for every number, date, name and claim;
     - legend told as legend; dramatised taunts marked as such;
     - a facts block (claim → links → confidence) at the top of `stories/<name>/SCRIPT.md`.

     For a big topic, the deep-research skill can do this pass.

   A good topic is one surprising true story with a single central object and a hidden mechanism the viewer can
   picture, plus an everyday analogy that explains it (soup bowl, phone sliding off a table, elevator buttons).

2. **Script** (160-240 words, 45-65 s). The channel's measured formula (`references/STYLE_BIBLE.md` §2,
   `SCRIPTS_ANNOTATED.md`):
   - **Hook (done by ~5 s, 9-20 words):** an absurd action stated as fact, in past tense ("He paid strangers to
     pretend to shop in his own grocery store."). Alternatives: a paradox claim ("X is illegal, yet...") or a
     conditional promise ("If you ever..."). Never a question.
   - **Setting:** 1-2 lines in present tense, with concrete numbers and the year.
   - **Doubters:** someone laughs or mocks, with a quoted taunt in character. Use 1-2 taunts per video.
   - **Viewer question:** "Wait, ...?" / "But how?" (about one per video).
   - **Escalation:** time skips and repetition ("Week after week", "By July..."), plus a hyperbole joke every 10-15 s
     ("so X that Y", a deflating comparison).
   - **Turn:** "Then, one night/morning...".
   - **Reveal:** "You see," at ~65-87 % of the runtime, giving the real mechanism in 1-3 plain sentences, ideally
     through the everyday analogy. ("You see," right after the hook also works as a context pivot.)
   - **Payoff:** one short declarative line that reframes everything (the doubters proven wrong). Cut on it.
     Bonus: write the last line so it flows back into the first, for a seamless loop.
   - **Style:** past-tense hook, then present tense; spoken words with contractions; ~14 words per sentence; the
     connectives are "so / but / then", never "and then". Second person ("Imagine you...") is a valid mode.
   - **Never narrate what the viewer can already see** (kept from the original skill). The voice adds what the
     picture can't: the cause, the number, the joke, the stakes. The picture shows the action.
   - **Title:** a curiosity gap around the object, 4-8 words, in a winning pattern ("The [object] That [absurd
     result]", "Why [group] [did odd thing]", "How a [small thing] [did big thing]", "What [object] Really
     Meant", "The [person] Who [paradox]"). Offer 3 options with the script.
   - **Hook test:** read the first sentence out loud. It must land in under ~3 s and sound wrong or impossible.
     If it needs context, rewrite it.
   - **Deliver for gate 1:** the script, the 3 titles, and the facts block with sources.

3.

*(truncated for brevity)*

---
