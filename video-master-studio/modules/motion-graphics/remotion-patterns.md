# motion-graphics — Remotion Patterns

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `2158` domain files across `107` repos).

## 14. Cursor glide + press (squash 0.72-0.95) + button response · `press-click`
*Source: `VisualxIntelligence` | signal=45.6*

Family: UI, acting. Starter: `fx/Cursor`, `fx/MicroUI`.

**Job.** The product being used by a person: the click is the verb of the film. A well-acted press (the glide, the
squash, the release, the response) makes a UI demo feel real.

**Numbers.**
- Arrival: decelerating, 3-12 f; the first frame blurred; jumps of 200-400 px in 3-4 f.
- Cursor squash: 0.72 for 1 f (a cartoon cursor), 0.8 for 3 f, 0.85, 0.92 for 2-4 f.
- Button squash: 0.97 and 10 % darker, 0.9, 0.83, 0.95; or a scale up to 1.25 on success.
- Release: the `click` spring (settled in 9 f) or a 2-4 f ease-out.
- Response: a three-stop colour walk over 6-17 f, a ring pulse, a dim with a halftone burst, a push-in 1.00 -> 1.04 over
  25 f.

**Presets.**
- *Cartoon cursor.* A giant outlined cursor with a far drop shadow that converges as it lands (see `effects.md`
  `shadows`); the click is scale 0.72 for one frame.
- *Jump and press.* The cursor tip (1290, 1040) blurred, then (1150, 880), (1100, 760), (1080, 700) over 6 f, contact at
  (1050, 655) for 8 f; squash 0.92 for 4 f.
- *Four-frame jump.* The cursor jumps up 905 -> 700 -> 560 -> 525 -> 520 px; the press: cursor 0.92, button 10 % darker
  and 0.97; release 4 f later.
- *Long press.* Squash 0.8 for 3 frames; the button pressed at 0.9 for 12 f while its fill changes.
- *Spring release.* The cursor scales to 0.80 and springs back over 6 f; the send button scales up.
- *Tile press.* The tile scales to about 92 % in 2 frames and releases over 4 frames with a faint ring pulse.
- *Colour walk.* The button border walks transparent -> pink -> violet -> violet -> warm over 18 f.

**Rich.** The cursor travelling on a curved, decelerating path, tilting with its velocity and landing before the press;
both the cursor and the button squash; the release springs; the button answers in colour and the camera leans in; a
real system cursor shape, or one designed cursor used consistently.

**Cheap.** A cursor gliding at constant speed in a straight line; a click with no squash and no response; clicking things
the story does not need.

```tsx
import React from 'react';
import {useCurrentFrame, useVideoConfig, spring, interpolateColors} from 'remotion';
import {tw, sf, CURVE, SPRING} from './motion';

type P = [number, number];
export const ClickAct: React.FC<{from: P; to: P; arriveS: number; travelS?: number; pressS?: number; button: React.ReactNode; cursor: React.ReactNode}> = ({from, to, arriveS, travelS = 0.3, pressS = 0.1, button, cursor}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const fa = sf(arriveS, fps), ft = sf(travelS, fps), fp = fa + ft + sf(0.07, fps);   // press 2 f after contact
  const p = tw(f, fa, ft, 0, 1, CURVE.snap);
  const bend = Math.sin(p * Math.PI) * 60;                         // slight arc
  const x = from[0] + (to[0] - from[0]) * p + bend * 0.3, y = from[1] + (to[1] - from[1]) * p - bend;
  const vx = (to[0] - from[0]) * (p - tw(f - 1, fa, ft, 0, 1, CURVE.snap));
  const tilt = Math.max(-28, Math.min(28, vx * 0.15));             // Tip faces travel, +14..+28 deg
  const down = f >= fp && f < fp + sf(pressS, fps);
  const rel = spring({frame: f - (fp + sf(pressS, fps)), fps, config: SPRING.click});
  const cs = down ? 0.8 : f >= fp ? 0.8 + 0.2 * rel : 1;          // cursor squash 0.8 for 3 f, spring back
  const bs = down ? 0.97 : 1;
  const bc = interpolateColors(f, [fp, fp + 2, fp + 4, fp + 10, fp + 18], ['#00000000', '#DD79A6', '#A175EC', '#A175EC', '#F8C68B']); // colour walk
  return (
    <>
      <div style={{position: 'absolute', left: to[0], top: to[1], transform: `translate(-50%,-50%) scale(${bs})`, filter: down ? 'brightness(0.9)' : undefined}}>
        {button}
        <div style={{position: 'absolute', inset: 0, borderRadius: 999, background: bc, mixBlendMode: 'multiply'}} />
      </div>
      <div style={{position: 'absolute', left: x, top: y, transform: `rotate(${tilt}deg) scale(${cs})`, transformOrigin: '0 0'}}>{cursor}</div>
    </>
  );
};
```

---


## 5.2 `world.ts` changes (file and lines as of this study)
*Source: `fahniazz` | signal=43.2*

1. **Deck top, line 194.** Change the uv to `ZS.flatMap((z) => [0, z / 2, 2.5, z / 2])`. On line 209, change the
   material to `lam("planksHD", () => ({ map: planksHD() }))`. Afterwards set `map.anisotropy = 16` (WebGL clamps it).
2. **Deck side, line 209.** Give `this.deckSide` its own `lam("deckSide", () => ({ map: beamHD() }))`. Do not swap
   `M.wood`: posts, ribs, rails and the sign use box UVs, and the 7-timber layout would be wrong there. Lift `M.wood`
   itself by editing `beam()`:
   - base `#6b4428` becomes `#a8743f`;
   - strokes `rgba(40,22,12,.45) lw 2` become `rgba(85,48,20,.16) lw 2-3`.
   This keeps any wood above L* 25 in shade.
3. **Materials, lines 127-134.**
   - `M.grass` uses `grassHD()`, `M.cobble` uses `cobbleHD()`.
   - `M.wall` uses `stoneHD("wallHD", ["#c9bcaa","#bfb19f","#d1c5b4","#b8aa97"], "#958776")`.
   - `M.cope` uses `stoneHD("copeHD", ["#e6dccd","#ddd3c3","#ece4d6","#d6cbba"], "#aea293")`.
   - `M.tower` uses `stoneHD("towerHD")`, which defaults to the tower colours.
   - **`M.iron` colour `#2c2f36` becomes `#4b5468`.**
   - Line 217: `chainM` map is `rep(chainHD(), 1, 1)`.
4. **Water, lines 185-188, plus the per-frame line about 283** (`this.waterMap.offset.set(...)`): replace the material with this shader:

```ts
const wNear = waterNear(), wFar = waterFar();
for (const t of [wNear, wFar]) { t.colorSpace = THREE.NoColorSpace; t.anisotropy = 16; t.needsUpdate = true; }
this.WU = {
  wNear: { value: new THREE.Color() }, wMid: { value: new THREE.Color() }, wFar: { value: new THREE.Color() },
  wCrest: { value: new THREE.Color() }, wTrough: { value: new THREE.Color() }, wGlint: { value: new THREE.Color() },
  wNearTex: { value: wNear }, wFarTex: { value: wFar }, wTime: { value: 0 },
};
const waterM = new THREE.MeshLambertMaterial({ transparent: true, opacity: 0.9 });
waterM.onBeforeCompile = (sh) => {
  Object.assign(sh.uniforms, this.WU);
  sh.vertexShader = sh.vertexShader
    .replace("#include <common>", "#include <common>\nvarying vec3 vWP;")
    .replace("#include <project_vertex>", "#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;");
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>
varying vec3 vWP;
uniform vec3 wNear, wMid, wFar, wCrest, wTrough, wGlint;
uniform sampler2D wNearTex, wFarTex;
uniform float wTime;`)
    .replace("#include <map_fragment>", `
  vec3 V = vWP - cameraPosition;
  float d = length(V);
  float dep = asin(clamp(-V.y / d, 0.0, 1.0));        // depression angle of the view ray
  float f = 1.0 - smoothstep(0.0, 0.42, dep);         // 1 at the horizon .. 0 at 24 deg down (spreads over the frame)
  vec3 c = mix(mix(wNear, wMid, smoothstep(0.0, 0.55, f)), wFar, smoothstep(0.55, 1.0, f));
  vec2 p = vWP.xz + vec2(0.35 * wTime, 0.0);          // slow river, 0.35 m/s along +x
  vec4 mk = mix(texture2D(wNearTex, p / 8.0), texture2D(wFarTex, p / 40.0 + 0.37), smoothstep(25.0, 90.0, d));
  c = mix(c, wTrough, mk.g * 0.6);
  c = mix(c, wCrest, mk.r * 0.7);
  c = mix(c, wGlint, mk.b * (0.3 + 0.5 * f));
  diffuseColor.rgb = c;`);
};
const wm = new THREE.Mesh(quadUp(-900, 900, -30, 30, 1, 1, -D0), waterM);
// per frame: this.WU.wTime.value = t; and set the six colours from the light preset (table below)
```

Water colours per light. The day and golden values were checked in the preview (5.6):

| Preset | wNear | wMid | wFar | wCrest | wTrough | wGlint |
|---|---|---|---|---|---|---|
| day | #0c5a8c | #1679ad | #2a9cc8 | #5fcfe6 | #0a4774 | #e8fbff |
| golden | #23306a | #3e5594 | #b98a9e | #d9a088 | #1a2350 | #ffe2b0 |

5. **Sky, lines 102-107 and 279.** Use 4 stops by elevation in place of `mix(hor, top, pow(h, .55))`:

```ts
this.skyMat = new THREE.ShaderMaterial({
  uniforms: { c0: { value: new THREE.Color() }, c1: { value: new THREE.Color() }, c2: { value: new THREE.Color() },
              c3: { value: new THREE.Color() }, e: { value: new THREE.Vector3() } },
  vertexShader: "varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: `uniform vec3 c0, c1, c2, c3; uniform vec3 e; varying vec3 vP;
    void main(){ float el = asin(clamp(vP.y, -1.0, 1.0));
      vec3 c = mix(c0, c1, smoothstep(0.0, e.x, el));
      c = mix(c, c2, smoothstep(e.x, e.y, el));
      c = mix(c, c3, smoothstep(e.y, e.z, el));
      gl_FragColor = vec4(c, 1.0); }`,
  side: THREE.BackSide, depthWrite: false, fog: false,
});
// per fr

*(truncated for brevity)*

---


## 提示词
*Source: `VisualxIntelligence` | signal=42.6*

```text
You are the director, motion designer, engineer and sound designer of ONE 10-second motion-design film.
The goal is the most classic, yet most stunning form of this style — award-shortlist / high-end commercial quality. A clean,
template-looking result is a fail. Benchmarks: Buck, ManvsMachine, Ordinary Folk, Giant Ant, Territory Studio, Apple keynote
motion, Pentagram motion identities, top Behance/Motionographer features, top 抖音/B站 designer accounts.

# Style
像素风 Pixel Art / 8-bit

# Output (fixed)
- 1920×1080, 30 fps, exactly 10.000 s (300 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
HTML Canvas at 320×180 internal resolution, integer-scaled ×6 with nearest-neighbour; sprites authored as pixel arrays in code; limited palette
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「像素冒险 PIXEL QUEST」A retro side-scroller title/attract sequence.
- Internal 320×180, ×6 nearest-neighbour; limited palette (PICO-8-like 16–32 colours) with dithered sky gradient; 3–4 parallax layers (sky, far mountains, mid forest/city, near ground tiles) moving by whole pixels.
- Hero sprite (hand-authored 16×16–24×24, 6–8 frame run cycle at ~10–12 fps) runs, jumps, collects coins (sparkle), bops a slime; the palette shifts day → sunset; a treasure chest opens with a light burst.
- Dialogue box with pixel CJK font typing 「欢迎来到像素世界！」; chunky pixel logo "PIXEL QUEST" drops in with shine sweep; optional CRT pass (scanlines, slight barrel, phosphor glow) that doesn't blur pixels into mush.
- Strictly: nearest-neighbour, integer pixel positions, stepped timing (no smooth easing on sprites).
Sound: chiptune (pulse lead, triangle bass, noise drums) + jump/coin/chest SFX.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
低分辨率大颗粒像素 + 有限色板 + 低帧率精灵动画的复古游戏美学，在 B 站游戏区（MC、泰拉瑞亚、独立游戏）、8-bit 音乐 MV 和品牌怀旧营销中常见；Aseprite 教程在 B 站有 10 万+ 播放的稳定学习生态。
视觉特征 大颗粒像素与硬边缘, 有限色板(8~32色), 8~12fps 精灵帧动画, 抖动渐变 dithering, CRT 扫描线滤镜
关键技法 Aseprite 绘制精灵表（sprite sheet）+ 序列帧循环（走路 6~8 帧、呼吸 2~4 帧）
缩放必须最近邻插值（CSS image-rendering: pixelated），杜绝抗锯齿糊边
动画用 steps() 阶梯时序而非平滑缓动，保持逐帧感
视差卷轴背景：远中近三层不同速度整像素平移
可选 CRT 后处理：扫描线+桶形畸变+磷光辉光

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
  draw any time t on request, captured frame by frame with a headless browser and encoded with ffmpeg (or a Blen

*(truncated for brevity)*

---


## 提示词
*Source: `VisualxIntelligence` | signal=42.3*

```text
You are the director, motion designer, engineer and sound designer of ONE 10-second motion-design film.
The goal is the most classic, yet most stunning form of this style — award-shortlist / high-end commercial quality. A clean,
template-looking result is a fail. Benchmarks: Buck, ManvsMachine, Ordinary Folk, Giant Ant, Territory Studio, Apple keynote
motion, Pentagram motion identities, top Behance/Motionographer features, top 抖音/B站 designer accounts.

# Style
综艺花字 Variety Show Kinetic Captions (Hanazi)

# Output (fixed)
- 1080×1920, 30 fps, exactly 10.000 s (300 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
HTML DOM/SVG: multi-layer text-stroke 花字 components + spring pops + SVG burst/sweat/sparkle decorations over a pet-vlog footage layer (CC0 photos with Ken Burns + handheld shake + punch-ins)
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「萌宠综艺感 vlog」综艺花字 in its native habitat — reactive captions over a pet vlog.
- Base layer that feels like footage: CC0/PD cat or dog photos from /assets/images with slow Ken Burns, subtle handheld shake, snap punch-in zooms on 'moments' (you may also build a stylised scene if photos look weak).
- 花字 moments synced to beats: title "今日份快乐" (fill gradient + thick white stroke + coloured outer stroke + drop shadow, rounded heavy font), "？？？" bouncing question marks, "震惊!!" inside a radial 爆炸框 with speed lines + 放射线 flash, "（小声）" small aside, "绝绝子" with sparkles, sweat drops, a "猫主子认证" stamp.
- Motion: pop 0 → 1.15 → 1.0 in ~8 frames, per-character bounce with 2-frame stagger, slight rotation, gentle wiggle while holding; appear 2–3 frames after the audio/visual moment. High-saturation pink/yellow/cyan with white strokes.
Sound: bouncy variety-show bed (pizzicato/bass/claps) + boing, pop, ding, slide whistle, record scratch on '？？？'.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
源自电视综艺后期的情绪化装饰字幕：多层描边圆体字带弹性入场，跟随人物情绪变色变形，配打击音效。现已下沉为 vlog、萌宠、访谈、搞笑二创的通用包装语言，剪映内置大量花字模板，B 站也有免费花字样式包流通。
视觉特征 多层描边圆体/胖体字, 高饱和撞色+白边+投影, 弹性 pop 入场, 配合音效出现, 手绘装饰符号（爆炸框/汗滴/闪光）
关键技法 字体三层结构：填充色+粗白描边+彩色外描边/投影（CSS 可用多层 text-shadow 或 SVG stroke 模拟）
入场 overshoot：scale 0→1.15→1.0（约 8 帧），或逐字弹跳错帧 2 帧
情绪匹配：吐槽用歪斜手写体、惊讶用放射线爆炸框、尴尬用汗滴符号
出现时机对齐笑点/音效，比语音晚 2~3 帧更自然
长时间驻留花字加轻微 wiggle 保持活性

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
  precomputed or closed-form; no real-time clocks; no state-triggered CSS transitions. A reliable route: a

*(truncated for brevity)*

---


## 10. Arrives zoomed or offset, settles with a spring (cut in motion) · `spring-land-zoom`
*Source: `VisualxIntelligence` | signal=40.9*

Family: entrance, transform. Starter: `fx/SnapZoom`, `fx/Oversize`.

**Job.** The new scene starts in motion, so the cut feels like a landing rather than a slide change; the settle gives
weight and then stillness for reading.

**Numbers.**
- Start scale 1.07-1.29 (shrink to rest) or 0.81-0.90 (grow to rest), or an offset of 50-90 px with a smear.
- Spring: `glide` (no overshoot), `zoomSettle` (1 %), `cardSettle` (0.7 %), `landing` / `landingFirm` (6-10 %).
- Settle 12-25 f.
- Extras: a whole-stage blur 28 -> 0 px on a landing; a smear on the first frame of a slide.

**Presets.**
- *Zoomed list.* Cut in motion to a list on a warm-grey ground, zoomed x1.17, settling with `zoomSettle` into a centred
  column of cards.
- *Quote card.* Arrives at 1.10 and settles to 1.0 with `cardSettle`.
- *Dialog.* Left edge 200 px (smeared 90 px), 270, 290, 296, 292, 289, 287, 286 (`landing`).
- *Slow shift.* x -42, -60, -73, -82, -90, -98, -105, -110, -115, -118, -120, -122, -123 px (`glide`, no overshoot) while
  the scale eases 1.000 -> 0.986.
- *Curtain landing.* An ease-out on `land` with a 4-8 px overshoot that settles 2 frames later (`landing`).
- *Stage landing.* Whole-stage blur 28, 30, 28, 18, 12, 7, 2.5, 0 px over 8 f while the scale settles 1.010, 1.005,
  1.001, 1.000.

**Rich.** The first frame already big or moving (cut in motion); a firm, short settle; blur or smear on the first frames
only; everything inside the card rigid (no secondary wobble of children).

**Cheap.** A card that fades in at 1.0 and then nothing moves; a soft, long spring with several oscillations; zooming in
from small at the start of every scene.

```tsx
import React from 'react';
import {useCurrentFrame, useVideoConfig, spring} from 'remotion';
import {sf, SPRING, Smear} from './motion';

export const LandZoom: React.FC<{atS: number; from?: number; dx?: number; cfg?: keyof typeof SPRING; children: React.ReactNode}> = ({atS, from = 1.17, dx = 0, cfg = 'zoomSettle', children}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f0 = sf(atS, fps);
  if (f < f0) return null;
  const p = (g: number) => spring({frame: g - f0, fps, config: SPRING[cfg]});
  const s = from + (1 - from) * p(f);
  const x = dx * (1 - p(f));
  const v = dx * (p(f) - p(f - 1));
  return (
    <div style={{transform: `translateX(${x}px) scale(${s})`}}>
      <Smear id={`lz${f0}`} sx={0.5 * Math.abs(v)}>{children}</Smear>
    </div>
  );
};
// Dialog: <LandZoom atS={2.0} from={1} dx={-86} cfg="landing"> (~12 % overshoot, settled in 14 f @30)
```

---


## Spring Eases (baked physics, seek-safe)
*Source: `edenfunf` | signal=39.5*

The "iOS feel" is a **damped spring's velocity curve**, not a bounce: a fast launch into a long asymptotic settle. Well-made system animations are critically damped or close to it — they barely overshoot, or don't at all. `power3.out` / `expo.out` approximate that curve; when you want the exact one — or a _physical_ overshoot for the rare playful register — bake the spring's closed-form solution into a function ease.

Why not a real-time spring library: an interactive spring is a stateful integrator (velocity accumulates frame to frame), which cannot be seeked deterministically — you'd have to simulate frames 0…N−1 to render frame N. The closed form below is a **pure function of progress** — no state, nothing to desync, seek-safe by construction. This is also why interaction-lib spring solvers are banned in compositions.

```javascript
// springEase — a damped spring's exact position curve as a GSAP ease.
// response         ≈ seconds one oscillation would take (0.3–0.6 for entrances)
// dampingFraction  1.0       = critically damped — smooth settle, NO overshoot (house default)
//                  0.80–0.85 ≈ the iOS system register — ~1–1.5% overshoot, felt not seen
//                  0.60–0.70 = explicitly playful — ~5–10% overshoot (rare; replaces back.out)
function springEase({ response = 0.5, dampingFraction = 1 } = {}) {
  const w = (2 * Math.PI) / response; // undamped natural frequency
  const z = dampingFraction;
  let pos; // x(t): 0 → 1, starting at rest (v0 = 0)
  if (z < 1) {
    const wd = w * Math.sqrt(1 - z * z);
    pos = (t) => 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + ((z * w) / wd) * Math.sin(wd * t));
  } else if (z > 1) {
    const wo = w * Math.sqrt(z * z - 1);
    pos = (t) =>
      1 - Math.exp(-z * w * t) * (Math.cosh(wo * t) + ((z * w) / wo) * Math.sinh(wo * t));
  } else {
    pos = (t) => 1 - Math.exp(-w * t) * (1 + w * t);
  }
  // Settle time: last moment the curve sits outside ±0.1% of target.
  // Fixed-step scan, runs once at setup — deterministic (no Math.random / Date.now).
  const EPS = 0.001;
  const rate = z <= 1 ? z * w : (z - Math.sqrt(z * z - 1)) * w; // slowest decay mode
  const SCAN = 12 / rate;
  const N = 4800;
  let T = SCAN;
  for (let i = N; i >= 0; i--) {
    const t = (i / N) * SCAN;
    if (Math.abs(1 - pos(t)) > EPS) {
      T = ((i + 1) / N) * SCAN;
      break;
    }
  }
  const xT = pos(T);
  return {
    duration: T, // use as the tween's duration — the settle time IS the physics
    ease: (p) => pos(p * T) + p * (1 - xT), // normalized so ease(1) === 1 exactly
  };
}
```

Usage — take **both** the ease and the duration from the helper (the settle time is part of the physics; overriding the duration just re-times the same curve, so tune speed via `response` instead):

```javascript
const settle = springEase({ response: 0.4 }); // critically damped → duration ≈ 0.59s
tl.fromTo(
  "#hero",
  { scale: 0, opacity: 0 },
  { scale: 1, opacity: 1, duration: settle.duration, ease: settle.ease },
  0.2,
);
```

| dampingFraction   | overshoot       | register                                                                                                                                           |
| ----------------- | --------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1.0 (default)** | none (monotone) | The house settle — the exact curve `power3.out` approximates. Product / enterprise / serious tone.                                                 |
| 0.80–0.85         | ~1–1.5%         | "Alive, not bouncy" — the iOS system default register. The overshoot is felt, not seen.                                                            |
| 0.60–0.70         | ~5–10%          | Explicitly-playful ONLY (same rule as `back.out`, which this replaces — a spring's second-order settle reads physical where `back` reads cartoon). |
| < 0.55            | > 12%           | Don't. Cartoon-wobble territory.                                                                                                                   |

| response  | duration (ζ=1) | feel                                                         |
| --------- | -------------- | ------------------------------------------------------------ |
| 0.25–0.35 | 0.37–0.51s     | tight snap — chips, small UI                                 |
| 0.35–0.50 | 0.51–0.74s     | standard entrance

*(truncated for brevity)*

---


## device-surface-showcase — Device / Surface Showcase
*Source: `edenfunf` | signal=38.8*

**intent**: A product surface — a device mockup or a floating browser/app window — is the hero held in frame while its screens cycle through a real flow, showcased by a camera move that ranges from a static hold to a continuous 3D push.

**roles served**

- Key_Feature (from key-feature-device-screen-tour, key-feature-floating-window-scroll, key-feature-3d-device-hand-demo): show a feature being \_experienced inside its real interface\* — the surface houses the action and its screens advance through a flow, rather than enumerating tiles or chasing a cursor across a workflow. (Note: the three founding drafts are Key_Feature and variants differ by MECHANIC, not role; the mined stepwise-flow variant widens the blueprint to Product_Intro.)
- Key_Feature (from demo-page-scroll-spotlight): the floating-window push-scroll variant carried to a spotlight climax — a real webpage rendered as a tilted 3D card coasts in (power2, like a phone held up — no spring), header keywords flare on a karaoke glow as the VO names them, the page rolls to the demoed section, and one element LIFTS off the surface (translateZ + scale) under a radial spotlight that dims the rest.
- Product_Intro (from stepwise-flow-completion): a compact end-to-end product flow — setup/auth → action → success/confirm — plays out cursorless as successive screen states inside the held surface, capped by a confirming button press; bookended by title-card beats. The surface introduces the product by \_completing its core loop\*, not by touring screens.
- Key_Feature (from `showcase-carousel`): the showcase-carousel — two surfaces in sequence (a widget card cycling brand skins, a phone frame with app screens sliding through it) gated by interstitial claim words; the screen cycle is a breadth carousel ("N brands / N apps"), not a flow.

**duration**: 5–11.3s (page-scroll-spotlight 5–9s · floating-window 7.8s · 3d-hand 7.9s · in-device approval 7.9s · stepwise-flow 8.5–9.4s · device-tour 9.6s · showcase-carousel 11.3s)

**shot structure** One product surface — a `[device mockup]` or a `[floating browser/app window]` — is the persistent hero on a `[styled backdrop: gradient / radial / stylized 3D void]`; its `[screens/sections]` cycle through a real `[product flow]` while a showcase camera (static-hold, push-in→zoom-out, or one continuous push) presents it. Each screen state holds ~1.0–1.5s.

- Scene 1 (0.0–~1.5s): The surface ESTABLISHES — it `[slides in from an edge / drifts in from a tilt / dissolves from a full-frame title card]` and settles, with a `[accent shape or backdrop]` resolving behind it; the first `[screen]` is visible. The showcase camera begins (see variants).
- Scene 2 (~1.5–~Xs): The surface is OPERATED on its own face — a `[tap/select/scroll]` triggers the first screen advance: old content `[pushes out / scrolls up]`, new `[screen/section]` `[pulls up / pushes in from the side]`; concurrently a `[label / header word / side headline]` updates. The camera continues its move.
- Scene 3+ (~Xs–end, repeat for `[2–4 screen beats]`): The surface ADVANCES through successive `[screens/sections]`, each a discrete swap or scroll synced to the surface's flow, while the secondary copy `[swaps out-up / in-up]` or stays marked to hold reading position. HOLDS on the final `[screen]` (or, for one variant, blooms out — see variant).

- Variant — static-tour (key-feature-device-screen-tour, 9.6s): a `[device mockup]` slides in from off-screen and settles (ease-out); an `[accent-color shape]` scales up behind it (spring overshoot). Camera STAYS STATIC the entire clip — all motion is element/UI-level: a tap COMPRESSES a button (95%→100%), the UI scrolls/transitions to the next view (old pushes out, new pulls up), and a `[side headline]` SWAPS beside the device (old slides up + fades, new slides up + in) per screen. Holds on the final screen. No camera move, no cursor.
- Variant — floating-window (key-feature-floating-window-scroll, 7.8s): OPENS on a full-frame `[title card]` (a small `[icon]` draws in at center, `[feature name]` below; holds ~2s), which DISSOLVES to a `[macOS-style browser/app window]` floating on a `[vivid gradient]` (traffic-lights + `[URL pill]` + tabs; left nav, central content, right `[sidebar]`). Camera PUSHES IN on a `[target region/sidebar]` (active item highlighted `[accent]`, a cursor drifts down the list), then ZOOMS BACK OUT to re-frame the whole window while the content SCROLLS through `[sections]`; the `[highlighted item]` stays marked. One

*(truncated for brevity)*

---


## 1. A complete `<Short>` composition
*Source: `playlikeboy` | signal=38.4*

One self-contained vertical short: frame-driven shot scheduler with uneven cuts, a punch-in pattern interrupt, an on-screen hook, a 9:16 safe-area overlay (dev only), and a seamless loop. Topic content is a prop, so the same file renders many shorts.

```tsx
// Short.tsx — 1080×1920, 30fps. Register at 600 frames (20s) for a clean loop.
import {
  AbsoluteFill, useCurrentFrame, useVideoConfig,
  interpolate, spring, Sequence, Img,
} from "remotion";

type Beat = { at: number; text: string; src?: string };  // at = seconds
export type ShortProps = {
  hook: string;                 // on-screen by frame 1
  beats: Beat[];                // body, one idea each
  loopText: string;             // sentence that feeds back to frame 0
};

// --- frame-driven shot scheduler: uneven cuts read as momentum ---
const useShot = (cuts: number[]) => {
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  let i = 0;
  for (let k = 0; k < cuts.length; k++) if (frame >= cuts[k] * fps) i = k;
  const startF = cuts[i] * fps;
  const endF = (cuts[i + 1] ?? cuts[i] + 2) * fps;
  const local = (frame - startF) / (endF - startF); // 0→1 within shot
  return { index: i, local, startF };
};

// --- punch-in: the cheapest pattern interrupt, snaps on the cut ---
const PunchIn: React.FC<{ startF: number; to?: number; children: React.ReactNode }> = ({
  startF, to = 1.1, children,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - startF, fps, config: { damping: 13, stiffness: 220 } });
  const scale = interpolate(s, [0, 1], [1, to]);
  return <AbsoluteFill style={{ transform: `scale(${scale})`, transformOrigin: "50% 45%" }}>{children}</AbsoluteFill>;
};

// --- hook: text present from frame 0, micro-overshoot, no fade-up ---
const Hook: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame, fps, config: { damping: 9, stiffness: 260 } });
  const scale = interpolate(pop, [0, 1], [0.9, 1]);
  return (
    <div style={{
      position: "absolute", top: 360, left: 90, right: 90, // inside 900-wide safe box
      transform: `scale(${scale})`, transformOrigin: "0 0",
      fontFamily: "Inter, sans-serif", fontWeight: 800, fontSize: 76, lineHeight: 1.05,
      color: "#fff", textShadow: "0 4px 24px rgba(0,0,0,.55)",
    }}>{text}</div>
  );
};

export const Short: React.FC<ShortProps> = ({ hook, beats, loopText }) => {
  const { fps, durationInFrames } = useVideoConfig();
  const frame = useCurrentFrame();
  const cuts = [0, ...beats.map((b) => b.at)];     // hook shot + one per beat
  const { index, startF } = useShot(cuts);
  const current = index === 0 ? null : beats[index - 1];

  // seamless loop: match the LAST 0.5s back toward the opening frame
  const tailF = durationInFrames - frame;
  const loopFade = interpolate(tailF, [0, fps * 0.5], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: "#0b0b0f" }}>
      <PunchIn startF={startF}>
        {current?.src && <Img src={current.src} style={{ width: "100%", height: "100%", objectFit: "cover" }} />}
      </PunchIn>

      {index === 0 && <Hook text={hook} />}

      {/* body caption — placement only; styling/word-timing belongs to caption-animation */}
      {current && (
        <div style={{
          position: "absolute", left: 90, right: 90, bottom: 380, // above the 320px bottom UI band
          fontFamily: "Inter, sans-serif", fontWeight: 700, fontSize: 60, color: "#fff",
          textAlign: "center", textShadow: "0 3px 18px rgba(0,0,0,.6)",
        }}>{current.text}</div>
      )}

      {/* loop sentence rises as the clip ends, easing the eye back to frame 0 */}
      <div style={{
        position: "absolute", left: 90, right: 90, bottom: 380, opacity: 1 - loopFade,
        fontFamily: "Inter, sans-serif", fontWeight: 800, fontSize: 64, color: "#fff", textAlign: "center",
      }}>{loopText}</div>

      <SafeZone />{/* remove for final render */}
    </AbsoluteFill>
  );
};
```

Register it with a duration that *is* the loop length:

```ts
// Root.tsx
import { Composition } from "remotion";
import { Short } from "./Short";
export const Root = () => (
  <Composition
    id="Short" component={Short}
    durationInFrames={600} fps={30} width={1080} height={1920}
    defaultProps={{
      hook: "You're editing Shorts wrong —",
      beats: [
        {

*(truncated for brevity)*

---


## `render`
*Source: `heygen-com` | signal=38.3*

Render a composition to MP4, WebM, MOV, GIF, or an RGBA PNG sequence.

```bash
# Fast iteration
npx hyperframes render --output output.mp4

# Deterministic output
npx hyperframes render --docker --output output.mp4

# Transparent, for overlays and lower thirds
npx hyperframes render --format webm --output overlay.webm

# HLS VOD stream (output is a directory of playlists and .ts segments)
npx hyperframes render --format hls --output stream

npx hyperframes render --output output.mp4 --fps 60 --quality high
npx hyperframes render --gpu --output gpu.mp4
```

The flags that come up most:

| Flag                | Default                       | Description                                                                                                                                       |
| ------------------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--output, -o`      | `renders/<project>_<YYYY-MM-DD>_<HH-MM-SS>.<ext>` | Output file path                                                                                                                                  |
| `--composition, -c` | `index.html`                  | Render a different composition file. Sub-compositions using `<template>` wrappers must be referenced from `index.html` via `data-composition-src`. |
| `--format`          | `mp4`                         | `mp4`, `webm`, `mov`, `gif`, `png-sequence`, or `hls`. WebM and MOV carry transparency; `png-sequence` writes RGBA frames to a directory; `hls` writes a VOD playlist directory. |
| `--fps, -f`         | root `data-fps`, otherwise 30 | 1–240, or an ffmpeg rational like `30000/1001` for 29.97                                                                                            |
| `--quality, -q`     | `looks`                       | `draft`, `looks` (CRF 16, default), `delivery` (= `high`), `standard`, or `high`. MOV always uses the fixed alpha-preserving ProRes 4444 profile. |
| `--resolution`      | the composition's size        | Render to a preset via Chrome's `deviceScaleFactor`, including `landscape-1440p`, `portrait-1440p`, `square-1440p` (aliases `1440p`, `qhd`). Aspect ratio must match; upscaling requires an integer multiple. 720p→1440p and 4K→1440p work; 1080p→1440p is refused. Not with `--hdr`. See [4K rendering](/guides/4k-rendering). |
| `--docker`          | off                           | Render inside Docker for [deterministic output](/concepts/determinism)                                                                             |
| `--variables`       | —                             | JSON object merged over the composition's `data-composition-variables` defaults                                                                    |
| `--variables-file`  | —                             | Read those overrides from a JSON file instead                                                                                                     |
| `--batch`           | —                             | Render one output per variables row, from a JSON array or a `{ "rows": [...] }` object                                                             |
| `--json`            | off                           | With `--batch`, print one final JSON result document instead of progress                                                                            |

Quality and file size:

| Flag                   | Default         | Description                                                                                              |
| ---------------------- | --------------- | -------------------------------------------------------------------------------------------------------- |
| `--crf`                | from `--quality`| Override MP4/WebM encoder CRF, 0–51. Lower is better quality. Not with `--video-bitrate`; rejected for MOV. |
| `--video-bitrate`      | from `--quality`| Target MP4/WebM bitrate, e.g. `10M` or `5000k`. Not with `--crf`; rejected for MOV.                       |
| `--keyframe-interval`  | encoder default | MP4 only. A keyframe at least every N seconds, e.g. `2`, so a player can seek or switch rendition at that spacing. |
| `--start`, `--end`    | whole film      | Render only the seconds between them, in any format, as a clip that starts at 0 with that part's audio. |
| `--max-bitrate`        | uncapped        | MP4 only. Peak video bitrate

*(truncated for brevity)*

---


## Remotion: `SequencedInfographic.tsx`
*Source: `playlikeboy` | signal=37.8*

```tsx
import {
  AbsoluteFill, useCurrentFrame, useVideoConfig, spring, interpolate, Easing, Sequence,
} from "remotion";
import { useRef } from "react";

// ---- Data is a PROP, never hardcoded (enables template × data, see below) ----
export type Step = { icon: "search" | "wrench" | "rocket"; value: number; suffix?: string; label: string };
export type Props = { title: string; steps: Step[]; theme?: Partial<Theme> };

type Theme = { bg: string; ink: string; sub: string; accent: string; line: string; font: string };
const DEFAULT_THEME: Theme = {
  bg: "#0E1116", ink: "#F5F7FA", sub: "#9AA4B2", accent: "#5B8DEF", line: "#3A4250",
  font: "Inter, system-ui, sans-serif",
};

// Timing constants (frames @ 30fps) — the choreography lives here
const TITLE_HOLD = 30;     // 1.0s before steps begin
const STEP_STRIDE = 48;    // 1.6s per step (pop → count → label, then connector overlaps)
const ICON_OFFSET = 0;
const COUNT_OFFSET = 6;
const LABEL_OFFSET = 14;
const CONNECTOR_OFFSET = 30; // draws after the source step, leading into the next

// ---------- Count-up number that settles (ease-out cubic) ----------
function Counter({ from = 0, to, suffix = "", startFrame }: { from?: number; to: number; suffix?: string; startFrame: number }) {
  const frame = useCurrentFrame();
  const raw = interpolate(frame - startFrame, [0, 30], [from, to], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic),
  });
  const n = Math.round(raw);
  const text = `${new Intl.NumberFormat("en-US").format(n)}${suffix}`;
  return <span style={{ fontVariantNumeric: "tabular-nums", lineHeight: 1 }}>{text}</span>;
}

// ---------- Minimal inline icon set (replace with your own SVG paths) ----------
function Icon({ name, color }: { name: Step["icon"]; color: string }) {
  const paths: Record<Step["icon"], string> = {
    search: "M11 19a8 8 0 1 1 5.3-2L21 21",
    wrench: "M14 7a4 4 0 0 1-5 5L4 17l3 3 5-5a4 4 0 0 1 5-5l-3-3z",
    rocket: "M5 15l4 4M9 11a8 8 0 0 1 9-6 8 8 0 0 1-6 9l-3 3-3-3 3-3z",
  };
  return (
    <svg width={56} height={56} viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name]} />
    </svg>
  );
}

// ---------- One step: icon pops, number counts, label fades — all on item-local frame ----------
function StepCard({ step, startFrame, theme }: { step: Step; startFrame: number; theme: Theme }) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = frame - startFrame;

  // Icon: spring with overshoot ("pop")
  const pop = spring({ frame: local - ICON_OFFSET, fps, config: { damping: 10, stiffness: 180, mass: 0.5 } });

  // Label: plain fade + rise (no drama — it's tier 4)
  const labelIn = spring({ frame: local - LABEL_OFFSET, fps, config: { damping: 16, mass: 0.6 } });

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 12, width: 240 }}>
      <div style={{
        width: 96, height: 96, borderRadius: 24, display: "grid", placeItems: "center",
        background: "rgba(91,141,239,0.12)", transform: `scale(${pop})`, transformOrigin: "center",
      }}>
        <Icon name={step.icon} color={theme.accent} />
      </div>
      <div style={{ color: theme.ink, fontSize: 52, fontWeight: 800 }}>
        <Counter to={step.value} suffix={step.suffix} startFrame={startFrame + COUNT_OFFSET} />
      </div>
      <div style={{
        color: theme.sub, fontSize: 20, textAlign: "center",
        opacity: labelIn, transform: `translateY(${(1 - labelIn) * 12}px)`,
      }}>
        {step.label}
      </div>
    </div>
  );
}

// ---------- Connector: a horizontal line that draws on between two steps ----------
function Connector({ startFrame }: { startFrame: number }) {
  const frame = useCurrentFrame();
  const ref = useRef<SVGPathElement>(null);
  const len = ref.current?.getTotalLength?.() ?? 120;
  const draw = interpolate(frame - startFrame, [0, 18], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <svg width={120} height={48} viewBox="0 0 120 48" style={{ overflow: "visible" }}>
      <path ref={ref} d="M8 24 H112" fill="none" stroke="#3A4250" strokeWidth={3} strokeLinecap="round"
        strokeDasharray={len} strokeDashoffset={len * (1 - draw)} />
      <path d="M104 18 L114 24 L104 30" fill="none" stroke="#3A4250" strokeWidth={3}
        strokeLinecap="round" strokeLinejoin="round"
        style={{ opac

*(truncated for brevity)*

---
