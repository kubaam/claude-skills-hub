# 3d-threejs — Shaders And Postfx

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1553` domain files across `88` repos).

## 提示词
*Source: `VisualxIntelligence` | signal=43.8*

```text
You are the director, motion designer, engineer and sound designer of ONE 10-second motion-design film.
The goal is the most classic, yet most stunning form of this style — award-shortlist / high-end commercial quality. A clean,
template-looking result is a fail. Benchmarks: Buck, ManvsMachine, Ordinary Folk, Giant Ant, Territory Studio, Apple keynote
motion, Pentagram motion identities, top Behance/Motionographer features, top 抖音/B站 designer accounts.

# Style
复古系（80s Synthwave / Y2K 千禧） Retro: 80s Synthwave / VHS / Y2K

# Output (fixed)
- 1920×1080, 30 fps, exactly 10.000 s (300 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
HTML WebGL (perspective grid, sun, mountains shader) + canvas chrome text + CSS/SVG glow; VHS pass
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「OUTRUN 1986」The quintessential 80s synthwave title sequence.
- Starry night, striped retro sun (horizontal band cut-outs, magenta→orange→yellow), wireframe mountains, palm silhouettes, neon magenta/cyan perspective grid rushing toward the camera.
- 0–1s: VHS tracking noise + 'PLAY ▶' OSD; 1–4s: camera flies low over the grid, sun rises; 4–6s: CHROME title (e.g. "NEON DRIVE", multi-stop metallic gradient, bevel highlight, star glint sweeping across) SLAMS in with a lens flare; 6–7.5s: pink neon script word (e.g. "Midnight") writes on like a neon tube with flicker; 7.5–10s: sustained ride, subtle VHS chroma bleed/scanlines, end on the hero frame.
- Double glow (tight ~4px + wide ~30px), deep purple sky gradient.
Sound: synthwave — gated-reverb snare, arpeggiated saw bass, lush pads, big chord + crash on the title slam.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
对特定年代媒介美学的整体引用：80s synthwave 是霓虹网格+日落渐变+镀铬字；VHS 是扫描线+色偏+磁带噪声；Y2K 千禧风是液态镀铬金属、酸性绿紫、拟物系统窗口和低保真 3D。近两年 Y2K 在音乐视频与潮流品牌片中强势回潮，B站模板市场大量供应'酸性镀铬'素材。
视觉特征 霓虹辉光, 透视网格地平线, 扫描线与RGB色偏, 镀铬金属字, 酸性配色, 拟物窗口UI
关键技法 synthwave 三件套：透视网格滚动（一点透视 grid + 纵向位移循环）、日落多层渐变球、双层辉光（内层紧 4px 高亮+外层散 30px 低透明）
VHS 做旧链：RGB split（红蓝通道各偏 1~2px）→ 扫描线（2px 间隔 10% 黑条）→ 波浪扭曲抖动（每秒 1~2 次随机 glitch 抽帧）→ 4:3 圆角遮罩
Y2K 镀铬字：极高对比的多段金属渐变 + bevel 高光 + 环境映射感反光，配 lens flare
Y2K 运动语言：弹窗式 pop 出现、光标点击、窗口拖拽，界面拟物即动画叙事
帧率故意不稳：关键段落抽帧到 15fps 或倒放 2 帧制造磁带卡顿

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
  draw any time t on request, captured f

*(truncated for brevity)*

---


## 7. Glass solid with rim light (dark body, light only at the edges) · `glass-solid`
*Source: `VisualxIntelligence` | signal=35.4*

Family: material, light. Starter: `fx/Rim` (`KeyRim`), `fx/Spectral`. The code adds the dark-glass disc, glass type
and a three.js iridescent dome.

**Job.** The hero object (the product's mark, its main button, its one idea) made precious. Light reveals the form, so
the object reads as real and expensive without a texture.

**Numbers.**
- Rim 1.5-5 px, brightest on the side facing the key (top or bottom), with a two-radius glow (10 px at 0.55, 28 px at
  0.25).
- Body: dark (L 4-20 %) with 2-3 tonal zones, or a vertical gradient from black at the top to a light accent at the
  bottom; translucent solids at alpha 0.35-0.75.
- Inner pools: a crescent along the lit edge, an inner reflection rim 40 px inside, thin-film bands of 30-60 px; zone
  edges blurred about 0.12 R.
- State changes: filling with light over 6-10 f; frost to clear over about 12 f; the face turning into the light over
  about 12 f.

**Presets.**
- *Dark glass disc* (a main button). Rim 2.5 px `#FBFCFF`, glow `0 0 10px rgba(255,255,255,.55), 0 0 28px
  rgba(130,120,255,.25)`. Three zones along the vertical axis (t from -1 at the top to +1 at the bottom): top
  `#1E06F0` -> `#1D0EB7` -> `#1D127B` (t -1 to -0.55); middle `#1A1444` -> `#1D1934` -> `#1A1628` (to +0.45); bottom
  `#18144A` -> `#2413C8` -> `#2411EC` -> `#1C0AF2`; a spot `#6A60FF` at t 0.45-0.85. Zone edges blurred 0.12 R.
- *Glass type* (a wordmark about 1000 px tall, a display serif). Each glyph face is a vertical gradient: black at the
  top, `#937BF0` at 60 %, `#A996F9` at 75 %, `#CFC1FC` at 90 %, `#E6DDFB` at the bottom; a 1.5 px mint rim `#C8E8D0` at
  60 % on the top 45 % only; letters standing on a 30 px lavender floor glow `#EBC6EF`.
- *Glass world.* Solids at alpha 0.35-0.75 over the far world with opaque rims; spheres filled from `#151128` (shadow)
  to `#2E216B` (lit upper inner side), a 3-5 px violet-blue rim `#6A5AE8`, a 20 px inner glow and a reflection rim
  40 px inside.
- *Clear dome* (three.js). A refraction band about 50 px at the rim (`#7D89A6`), a 40 px thin-film highlight, iridescent
  arcs of 30-60 px; fresnel power 3, ramp `#DED3DA` `#B9C9E8` `#E8D8B8` `#C8E8E8`, opacity 0.35 over a white base at
  0.08.
- *Faceted solid.* Faces painted with flat colours (no live refraction) and one caustic band about 260 px wide across a
  face, from a mint-white core through warm stops to the face colour.

**Rich.** A dark body with light only at the rims and in a pool on the lit side; 2-3 tonal zones with soft edges; thin
rims (1.5-3 px) brighter where the key is; a floor glow to stand on; one sweep across it.

**Cheap.** A uniform translucent fill; an even outline all round; a glossy top ellipse; a drop shadow under glass;
chrome.

```tsx
import React from 'react';

/** Dark glass disc: three zones as stacked gradients clipped to a circle; rim + two-radius glow. */
export const DarkGlassDisc: React.FC<{cx: number; cy: number; R: number; children?: React.ReactNode}> = ({cx, cy, R, children}) => (
  <div style={{position: 'absolute', left: cx - R, top: cy - R, width: 2 * R, height: 2 * R, borderRadius: '50%', overflow: 'hidden',
    boxShadow: '0 0 0 2.5px #FBFCFF, 0 0 10px 2.5px rgba(255,255,255,.55), 0 0 28px 2.5px rgba(130,120,255,.25)'}}>
    {/* body + top band + bottom crescent; zone edges softened by spacing the stops ~0.12R apart */}
    <div style={{position: 'absolute', inset: 0, background:
      'linear-gradient(to bottom, #1E06F0 0%, #1D0EB7 10%, #1D127B 20%, #1A1444 28%, #1D1934 45%, #1A1628 60%, #18144A 72%, #2413C8 82%, #2411EC 92%, #1C0AF2 100%)'}} />
    {/* the crescent is brighter at the sides than in the middle: darken the centre bottom */}
    <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(40% 22% at 50% 80%, rgba(31,21,117,0.85), rgba(31,21,117,0) 100%)'}} />
    <div style={{position: 'absolute', left: '72.5%', top: '92.5%', width: R * 0.18, height: R * 0.12, borderRadius: '50%', background: '#6A60FF', filter: `blur(${R * 0.04}px)`, transform: 'translate(-50%,-50%)'}} />
    {children}
  </div>
);

/** Glass type: vertical gradient face, a mint rim on the top 45 % only, a floor glow under the letters. */
export const GlassType: React.FC<{text: string; x: number; y: number; size?: number; font?: string}> = ({text, x, y, size = 1000, font = 'Instrument Serif'}) => (
  <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
    <defs>
      <linearGradient id="gt-face" x1="0" y1={y - size * 0.72} x2="0" y2={y} gradie

*(truncated for brevity)*

---


## 15. Colour flash frame (1-6 frames, on a hit) · `flash-frame`
*Source: `VisualxIntelligence` | signal=34.0*

Family: colour, transition. Starter: `fx/Flashes`. The code adds the ghost flash, the capture overexposure and the
element flash.

**Job.** The punch: energy at a cut point, a capture or create moment, a state change. One frame of light reads as an
event, not as a transition.

**Numbers.**
- 1-6 frames: one full-frame white frame by default; 2-3 f for a matte or dissolve flash; 6 f for an
  overexposed capture.
- Full-frame `#EDEDED`-`#FFFFFF`, or element-only (a button, a silhouette, tiles); +30 % luma for a material snap.
- It often carries a ghost of the outgoing image at 10-30 % luma, an inverted band (x 21-78 % of the width), or light
  streaks on the following black frame.
- Sound: always on a hit.

**Presets.**
- *Ghost flash.* At peak speed of a blurred whip, one frame `#EDEDED` with a grey ghost of the outgoing box, then one
  black frame with faint horizontal light streaks (mean luma about 8), then the next shot.
- *Pure white frame.* One `#FFFFFF` frame between a subtitle collapsing into a streak and the streak resolving into
  the next word.
- *Flash between lines.* Line, white flash, line, white flash, line: three statements in one rhythm.
- *Inverted band.* Three one-frame flash images, each with a colour-inverted vertical band over 21-78 % of the width.
- *Element flash.* A button whitens (`#E8F6FF` fill, 60 px glow) for one frame, then the whip cut.
- *Material snap.* A 2-frame dissolve with a +30 % luma flash as an object snaps into a new material state.
- *Impact wash.* A 3-4 frame flash around an impact: core radius 50 px, half intensity at 82 px, a tenth at 98 px.
- *Capture flash.* `brightness(2.6) contrast(1.6) saturate(2.4)` on the picture for 6 frames, with the shutter click.
- *Matte flash.* Opacity 1.0, 0.6, 0.12 over three frames.

**Rich.** One frame, exactly on the audio hit, carrying a ghost or streak of what came before; element flashes tied to
an action (click, snap).

**Cheap.** Multi-frame fade-to-white cross-fades; repeated strobing; a flash on every cut.

```tsx
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {Soft, f30} from './fx-shared';

/** Ghost flash: frame `at` = #EDEDED with a grey ghost of `ghost`; frame at+1 = black with soft horizontal streaks. */
export const GhostFlash: React.FC<{at: number; ghost: React.ReactNode}> = ({at: a, ghost}) => {
  const {fps} = useVideoConfig();
  const f = Math.floor(f30(useCurrentFrame(), fps));
  if (f === a)
    return (
      <AbsoluteFill style={{background: '#EDEDED'}}>
        <Soft sigma={6} style={{filter: 'grayscale(1) brightness(0.55) contrast(0.6)', opacity: 0.28, mixBlendMode: 'multiply'}}>{ghost}</Soft>
      </AbsoluteFill>
    );
  if (f === a + 1)
    return (
      <AbsoluteFill style={{background: '#000'}}>
        {[0.42, 0.47, 0.53, 0.58].map((y, i) => (
          <div key={i} style={{position: 'absolute', left: 634, width: 1080, top: 1080 * y, height: 3 + (i % 2) * 2, background: 'rgba(255,255,255,0.10)', filter: 'blur(3px)'}} />
        ))}
      </AbsoluteFill>
    );
  return null;
};

/** Capture flash: overexpose the current picture for 6 frames. */
export const overexpose = (active: boolean) => (active ? 'brightness(2.6) contrast(1.6) saturate(2.4)' : undefined);

/** Element flash: one frame of a light fill + a 60 px glow. */
export const flashStyle = (on: boolean, fill = '#E8F6FF'): React.CSSProperties => (on ? {background: fill, boxShadow: `0 0 60px ${fill}`} : {});
```

---


## Variant A: neon branches (16:9, 1920×1080, 6.0 s)
*Source: `echris6` | signal=33.4*

**Evidence.** `yt-o4nNjj44d4M` t00495 (3.8M views, the only frame; t00499 shows the next beat). Over a dark, dimmed interior shot a thin glowing pink line enters from the left at x≈33 %, hits a white node at x≈47 %, and forks into two curved branches that end at x≈66 % on two small icons (a colourful app-like square on top, a white handcuffs glyph below). Diagram spans y 38–58 %. A caption sits above it ("it shapes how their **story** unfolds", white lowercase bold, keyword pink) under a small pink pill tag. Motion: the line draws left to right and splits. No labels, no choice state; it is flat SVG-grade strokes with a soft glow.

**Our upgrade.**
- **Real neon tubes (Three.js).** Every line is a TubeGeometry (r 6.5 px) with a custom neon shader: saturated pink edges, a white-hot core where the tube faces camera, a soft specular stripe along the top, plus a fat glow tube (4.2× r, falloff pow(facing, 2.4)) and a soft dark under-shadow tube so it reads on pale skies. Draw-on is a shader cut along arc length with a bright soft spark riding the head (round bloom, no 4-point star). The trunk fades in from nothing at its left end.
- **Fork node** is a white clear-coat pearl with a pink halo; it pops with a spring (0 → 1.3 → 1) and a soft ripple when the line splits.
- **Option tiles are real 3D slabs** (the evidence's icon squares): rounded-square ExtrudeGeometry, 148 px face, 26 px deep with a 7 px bevel, clear-coat over a 3-stop faction gradient (green for LAMAR, purple for STRETCH) with our own drawn icons (crew / dagger), PMREM studio env, key + hemisphere, ACES. Each branch plugs into its tile through a small chrome electrode sleeve, and a pink point light at each socket spills neon onto the tile's left bevel (light matches the source).
- **Labels** are crisp DOM: "SIDE WITH" kicker (Inter 800, tracked) over the name (Archivo 900, 66 % width, 100 px, dark stroke), pinned to projected 3D anchors, mask-rise in.
- **State change (payoff, 3.27 s):** a white-hot comet pulse runs the trunk and accelerates (power2.in) into the LAMAR branch. As it passes the node the STRETCH tube flickers out like a dying neon sign (deterministic 9-step flicker to unlit glass), its spill light dies, its tile tips back 0.45 rad, sinks 50 px and darkens, its label dims. The pulse hits LAMAR on the cut: the slab presses 18 px into the line with a squash, springs back proud (overshoot, settles 6 % larger and squared up to camera), its face lights from inside (emissive peak held 3 frames, then 0.35), a green bloom fires behind the slab only, a point light rakes across the clear coat, and a neon frame wraps around the tile from the socket (two halves meeting at the far side). Kicker rolls "SIDE WITH" → "YOU SIDED WITH" (pink) in an overflow window. Small shake, flash 0.
- **Hold** 3.6–5.05 s with two slower pulses running the chosen path; the diagram drifts a few degrees in yaw for parallax.
- **Exit:** labels and title roll out through their masks, the tubes erase from the trunk start toward the tiles, the node collapses as the tail passes it, tiles tumble shut into points. Gone by 5.55 s; 0.45 s footage tail.

**Shots and cut points** (2-frame overlaps, incoming clip underneath): v05 Franklin & Lamar street 0–1.30, v13 lowrider gang 1.30–2.40, v14 drive-by silhouette 2.40–3.27 (the threat), v39 lowriders downtown 3.27–4.37 (payoff on a bright, sharp, wide -h shot), v44 bridge skyline 4.37–6.0. Plate only: a radial black dim (≈ −34 %, blacks stay black) under the diagram like the evidence's dimmed shot; it lifts on exit so the tail is bright.

**Payoff beat.** 3.27 s hit, lock-in peak 3.31–3.41; hero frame 3.75 s.

---


## code-shader-dissolve
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Code Shader Dissolve</h1>
  <p>The code compiles into existence: a GPU fragment shader resolves it out of seeded noise with a chromatic dissolve front and edge glow, then holds crisp.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/blocks/code-shader-dissolve.json"
  compositionId="code-shader-dissolve"
  compositionSrc="compositions/code-shader-dissolve.html"
  title="Code Shader Dissolve"
  variables={[]}
  meta={{"duration":7,"width":1920,"height":1080,"category":"Code Animations","badge":"Stable","codeLines":538}}
  attribution={{"path":"registry/blocks/code-shader-dissolve","tags":["code","code-animation","shader","webgl","developer"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/blocks/code-shader-dissolve/code-shader-dissolve.html"
>

<CatalogSlot slot="code">

```html code-shader-dissolve.html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>Code Shader Dissolve</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js"></script>
    <style>
      * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
      }
      html,
      body {
        width: 1920px;
        height: 1080px;
        overflow: hidden;
        background: #05070b;
      }
      #root {
        position: relative;
        width: 1920px;
        height: 1080px;
      }
      #gl {
        position: absolute;
        inset: 0;
        width: 1920px;
        height: 1080px;
        display: block;
      }
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="code-shader-dissolve"
      data-start="0"
      data-duration="7"
      data-width="1920"
      data-height="1080"
    >
      <canvas id="gl" width="1920" height="1080"></canvas>
    </div>
    <script>
      window.__TOKENS = {
        compile: {
          lang: "js",
          theme: "github-dark",
          bg: "#24292e",
          fg: "#e1e4e8",
          states: [
            {
              code: "function compile(src) {\n  const ast = parse(src)\n  const ir = optimize(ast)\n  return emit(ir)\n}",
              tokens: [
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-0",
                  content: "function",
                  color: "#F97583",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-1",
                  content: " ",
                  color: "#E1E4E8",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-2",
                  content: "compile",
                  color: "#B392F0",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-3",
                  content: "(",
                  color: "#E1E4E8",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-4",
                  content: "src",
                  color: "#FFAB70",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-5",
                  content: ") {",
                  color: "#E1E4E8",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-6",
                  content: "\n",
                  color: "#e1e4e8",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-7",
                  content: "  ",
                  color: "#E1E4E8",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-8",
                  content: "const",
                  color: "#F97583",
                  fontStyle: 0,
                },
                {
                  key: "zGtBjd8ajYlOewpKFJD53Oc7W94UowxIfV0186O1l8A-9",

*(truncated for brevity)*

---


## 3. The Spec (`src/shorts/<name>/spec.ts`) - see `example/eroin/spec.ts` (21 shots, every feature)
*Source: `Kurodment` | signal=33.0*

```ts
const w = wordsAt(W);                  // w("öksürük") = onset frame, w("eroin", 3) = 3rd occurrence
export const spec: Spec = { id, total, words: W,
  sets: { lab: "lab", shop: "shop" },   // instance name -> kind (library below); each instance gets its own origin
  flashAt?: frame, xfade?: { [shotNo]: frames }, kicks?: [[frame, 0.4..1.2]],
  dof: [[frame, cInf, glideFrames?]],   // lens blur px at 1080p: wides 0, MS 8-11, CU 12-15
  captions?: [[from, to, y]],           // caption height 0..1 (default 0.7) where the subject sits low/high
  shots: [{ a: startFrame, set, light?: "day"|"golden"|"night", sun?: [az, el], cam: [...], cast?: [...], fx?: [...], props?: [...] }] }
```
**Light follows the story**: warm `day` / `golden` for the setup, `night` (deep blue moonlight / storm, lamps glow) for
the crisis / TURN, back to warm for the REVEAL and BUTTON. Palette: warm orange/red vs teal/blue.
All positions are metres relative to the shot's set origin; y up, the open side of interiors is +z (camera side).
- **cam, default = AUTO-FRAMING**: `{ f, frame: { size: wide|full|ms|mcu|cu, on?: [cast idx], pts?: [[x,y,z]] (props /
  fx to keep in), az?: deg around the subjects (0 = from +z, + = from screen right), el?: deg above (5), side?: -1|1
  (subjects on the left/right third), at?: frame }, fov?, push?, punch?, dur?, cut?, ease?, via? }`. The engine computes
  the camera so every subject fits with margins at the END of the hold (it allows for the creeping push-in and the
  punch). Write `pos`/`look` by hand only for set-pieces with no person (a bench leg, a wheel, a skyline).
  Groups: 3+ people read better in two rows (back row in the gaps, `el: 12-15` lifts the back heads above the front).
- **manual cam**: `{ f, pos, look, fov?=40, roll?, push?=0.0025, punch?, n?, dur?=24, cut?, ease?, via? }` (`ease`: rc
  (default: the measured premium curve, soft 0.3 s start, speed peak at 40 %, long settle) | smooth (symmetric) |
  out = fast start + soft landing for reveals/whips | back = small overshoot for arrivals; `via: [[x,y,z]...]` curves the
  glide through those points: orbit around a subject, crane over a wall, follow a road) - first key at the shot start;
  later keys glide (`dur`) or `cut`. Every hold creeps in (`push` 0.002-0.0035); `punch` 0.007-0.012 for n=20-30 f on a
  punch word. Land changes 4-8 f before their word (`f: w("x") - 6`). Rolls 0.02-0.05 rad on emphasis.
- **Portrait framing**: visible width ≈ 0.41 × distance, height ≈ 0.73 × distance (fov 40). Three people side by
  side need ~6 m; queues read better in depth (a diagonal line). Two table props 0.34 m apart: ~1.9 m away, fov 36.
  Close-ups of a 0.25 m bottle: 1.1-1.4 m, fov 30-32. Interiors: sun `[150, 40]` (from behind the camera).
- **Edge rule (the most common flaw)**: an actor card is ~0.8 m wide when waving, so keep every actor's sideways
  offset from the look line ≤ 0.13 × its depth (fov 38-42) and its depth ≥ 4.5 m for a full body (a closer actor gets
  cut at the frame edge / feet). Check both ends of every glide and of every `to` walk (set props like harbour crates
  can hide the actor at the end). Desk close-ups: keep the person's face in frame too (pull back, look y 1.2-1.4).
- **Crowds** (rallies, queues): 0.75 m spacing, two rows 1.2 m apart, the camera 8-10 m away; a 15 m wide shot makes
  them dots. Put captions low (`0.86`) when the faces sit at 60-70 % height.
- **cast**: `{ o: outfit, p: [x, z] | [x, y, z], to?: { p, f0, f1, ease? }, mode?: stand|stroll|march|sit, rate?,
  expr?: Expr | {frame: Expr}, wave?: bool | {frame: bool}, reach?: [[frame, 0..1]], facing?: -1|0|1, look?, tilt?,
  scale?, shadow?, from?, until?, swap?: [[frame, outfit]], cape?: frame, dust?, hold?: draw | {frame: draw|null}, holdW?, pose?, idle? }`
  (`hold`: a card drawing in the screen-right hand, arm out; e.g. `hold: "guide"`, `holdW: 0.4` for a tyre/dish).
  **Arm poses** `pose: "point"` (right arm) or `"left,right"`, also as a timeline `{0: "hang", [w("x")]: "up,up"}`:
  hang point up hip belly temple (+ a cuckoo swirl) lift cross cheek thumb shrug fist. Acting map: idea = `hang,up`,
  shock = `temple,cheek` / `cheek,cheek`, waiting/stubborn = `cross,cross`, boss = `hip,hip`, confused = `temple,hip` or
  `shrug,shrug`, victory = `up,up` / `fist,fist`, presenting = `hip,lift`, approval = `hip,thumb`, explaining = `point`.
  Give every on-screen person a pose or a prop in most shots: standing with hanging arms reads as a freeze.
  **Idle life** is au

*(truncated for brevity)*

---


## Variant A (16:9, 1920x1080, 6.6 s)
*Source: `echris6` | signal=32.2*

**Our upgrade.** The meter is a physical object, not DOM lines:
- a Three.js housing: a navy machined slab (1320x184, 26 deep, 5 px bevel; key-lit gradient face texture, anodised navy-grey metal sides with clear coat and a PMREM studio env) with a title tab welded on its top-left (same material, 0.5 px proud so it never z-fights);
- the track is a recessed slot: a lighter metal lip ring around a dark glossy channel; a shader plane on the channel draws the inner shadow from the top lip, a lit bottom edge and the liquid fill (vertical 3-stop material, a soft specular band at 0.42, a hot core, the top sitting in the lip's shadow);
- the knob is a bevelled ceramic puck (lathe: r 40, 26 tall, 7 px chamfer, clear coat) in a metal collar with an identity-coloured LED inset, casting a soft contact shadow on the track (radial shader plane that follows it);
- labels are DOM Oswald 600 (title 44 px, ends 42 px, 0.08-0.12 em) pinned to projected anchors on the housing face, so contrast against the navy face is >= 5:1 whatever the footage does; the active end carries the identity tint.

**Beats.** Housing enters 0-0.38 s (tilts up from -1.1 rad, scales 0.85 -> 1, canvas blur 8 -> 0); labels roll up through overflow windows 0.26-0.6 s; knob pops onto HIGH HONOR (home 0.9) at 0.42 with a landing squash while the oxblood fill sweeps 0 -> 0.9.
**Flip (2.3 s).** The identity change has thickness: a soft light sweep crosses the housing face left -> right (0.5 s), the fill and the knob LED swap to GTA VI pink exactly where the sweep front passes, title and end labels roll out/in through their windows (old fully out before new enters), the knob travels back to PROFESSIONAL (0.08) with a back-out settle, 3 px jolt.
**Payoff (slide 3.6 -> 4.2 s, on the cut to the shop shot).** Knob accelerates (power 2.4 ease-in) with a stretch and an inertia lean, slams into the end stop: 1-frame impact (shake 6, flash 0), squash 0.65 -> rebound, 0.02 overshoot/rebound on the track, the fill catches up, IRREDEEMABLE lights (3-frame brightness peak, localised to the label, scale 1.14 punch, settles pink), the knob turns pink with a lit LED, the hot core boosts. Hold to 5.85 s.
**Exit.** Labels roll down out of their windows (5.85-6.07), then the housing tips back and collapses with a 6 px blur (6.0-6.3), zero frame before 6.3; 0.3 s footage tail.
**Shots.** Official GTA VI footage already in a/assets/clips: gta6-t2-008 (Jason to the truck) 0-3.6 s, gta6-t2-013 (the shop) 3.533-6.6 underneath with a 2-frame overlap; neither clip requests its last frame.

---


## 9. Element glow and halo (two-radius glows, text glows, click blooms) · `element-glow`
*Source: `VisualxIntelligence` | signal=31.8*

Family: light. Starter: `fx/Glow` (`GLOW.bloom`, radii 5 / 18 / 56, weights 0.85 / 0.5 / 0.28). The code adds a
click bloom and a selection ring.

**Job.** State: selected, active, live, working, clicked. A glow is the visible form of an event, so it appears on the
event and then leaves.

**Numbers.**
- Two-radius stack: a tight core of 6-14 px at 0.40-0.60 plus a wide skirt of 22-40 px at 0.12-0.35.
- Text glows: a blurred copy behind the text, 20-40 px, opacity 0.25-0.6, a hue slightly lighter than the text.
- Click blooms: radius 150-300 px (an under-glow up to 500), life 8-16 f (rise 4-7 f, fade 5-6 f).
- Selection rings: a 2 px stroke + a 14 px glow at 0.35, and an echo ring 60 px out for 5 f.

**Presets.**
- *Glass button rim.* `0 0 10px rgba(255,255,255,.55), 0 0 28px rgba(130,120,255,.25)`.
- *Decode halo.* `#2A1FFF` around the scrambling glyphs, radius about 18 px plus a weaker 40 px skirt; off at lock.
- *Pill glow.* `linear-gradient(180deg, #3B78F2, #2C63E6)`, 2 px rim `rgba(255,255,255,0.35)`, outer glow `0 0 24px
  rgba(60,120,255,0.35)`.
- *Selection ring.* A rounded rect 24 px outside the card, 2 px stroke `#2B4FA8`, 14 px glow `rgba(47,107,234,0.35)`,
  an echo ring 60 px out for 5 f.
- *Glowing border field.* A 1.6 px border in a three-stop conic gradient; the outer glow is the same gradient blurred
  22 px at 0.7, strongest under the bottom edge, over a dark tinted haze.
- *Search field.* A 3 px border `#6BBDF2`, outer glow `0 0 36px rgba(107,189,242,0.35)`; the word carries a faint 6 px
  glow of its own colours.
- *Text glow at night.* A blurred copy of the text in a lighter brand tint behind it, radius about 20 px, its opacity
  rising with the colour change.
- *Click bloom* (24 fps). A soft radial light-blue bloom over the pill and under the text: 150 px across on its first
  frame, peak 4-7 f later (core `#AFD6F5` at the caret, half intensity at radius 150 px, falloff to 290 px), gone 14 f
  after it appeared.
- *Click ring.* A white ring of 8 px plus a 24 px white outer glow at 80 %, 12 f, gone 4 f later; under it a soft glow
  of radius 500 at 35 % in the accent.
- *Hover light.* A soft white radial glow about 70 px wide `rgba(255,255,255,0.55)`, strongest at the click.
- *Own-colour shadow-glow* under an object: 40 px at 30 %.
- *End-card glyph glow.* `text-shadow: 0 0 10px rgba(196,140,255,g), 0 0 34px rgba(150,80,240,g)`, g rising with the
  beat.

**Rich.** Two radii (core and skirt); the element's own hue, a little lighter; a short life tied to an event; the glow
under the text, never over it; strongest on the side facing the light.

**Cheap.** One huge neon outer glow; a glow on every card at rest; a glow colour from outside the palette;
`text-shadow` glows on body copy.

```tsx
import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {at, glow2, f30} from './fx-shared';

/** Text glow: a blurred copy of the same text BEHIND it (scope: that text only). */
export const GlowText: React.FC<{text: string; style: React.CSSProperties; glow: string; radius?: number; alpha?: number}> = ({text, style, glow, radius = 20, alpha = 0.5}) => (
  <span style={{position: 'relative', display: 'inline-block'}}>
    <span aria-hidden style={{...style, position: 'absolute', inset: 0, color: glow, filter: `blur(${radius}px)`, opacity: alpha}}>{text}</span>
    <span style={{...style, position: 'relative'}}>{text}</span>
  </span>
);

/** Click bloom at (x, y): appears at `start` (30 fps frames), peaks at +5..+9, gone at +18. */
export const ClickBloom: React.FC<{x: number; y: number; start: number; core?: string}> = ({x, y, start, core = '#AFD6F5'}) => {
  const {fps} = useVideoConfig();
  const t = f30(useCurrentFrame(), fps) - start;
  if (t < 0 || t > 18) return null;
  const r = at(t, {0: 75, 5: 290, 9: 300, 18: 320});
  const a = at(t, {0: 0.35, 5: 1, 9: 1, 18: 0});
  return <div style={{position: 'absolute', left: x - r, top: y - r, width: 2 * r, height: 2 * r, borderRadius: '50%', opacity: a,
    background: `radial-gradient(closest-side, ${core} 0%, ${core}80 50%, transparent 100%)`, mixBlendMode: 'screen', pointerEvents: 'none'}} />;
};

/** Selection ring: 24 px outside the card, a 2 px stroke + a 14 px glow, and an echo ring 60 px out for 5 f. */
export const FocusRing: React.FC<{x: number; y: number; w: number; h: number; r: number; start: number}> = ({x, y, w, h, r, start}) => {
  const {fps} = useVideoConfig();
  const t = f30(useCurrentFrame(), fps) - start;

*(truncated for brevity)*

---


## Round log
*Source: `echris6` | signal=31.6*

- r01: first build (as above). Fixed before judging: Look.install grain was isolated in its own stacking context and laid a grey 8% veil over the bars and blacks, replaced with a true overlay grain inside #shake; B seams/grain sat under the z-indexed shot groups; v53 reframed.
- r02: critic r01 (v0 7 / v1 6, defects 2) actioned. Kept the look label (the lead asked for it) but redesigned it as a swatch strip: six glossy chips sampled from the footage drain to the grade's greys on the hit and flood back to colour on the return, so the label tracks the grade's state instead of lying. A: hard soap-bubble iris ring replaced with a feathered radial mask (55% shoulder) plus two short light blooms (sky, lamp) on the return; title now Archivo 700 76 px, tracking .18em. B: red key closed and confined to the figure (erosion, matte, two-stage curves), sky denoised and debanded, skies capped at 0.94; payoff shot v14 replaced with v36 (white sky and black hills open to a blue-green day); label names the look, drops its name on the snap and its chips go back to colour; grain 0.18. Wipe state now one time-pure render(t) so backward seeks are exact.
- r03: critic r02 (7/7, defect: A's '01' never left its window). Label kept (lead's brief) but cut down to a small editorial tag: name (+ number in A) over a thin six-segment palette strip that drains to the look; type rolls 40 px out of 36 px windows (fixes the '01'), and the whole label leaves with the grade, so neither variant ends on chrome. A: title now one masked line rise with de-blur (no per-letter type-on), .12em, rule draws from the centre in 0.35 s. B: red key restricted to the top by hue and blue/green (warm-lit skin is excluded) plus a tighter torso matte; the red is laid over the mono after halation (no neon rim) and re-lit from the garment's luma so folds show; v53 sky smoothed away from the figure (SKYBLUR=6); seams are one thin hot line (drain 0.2 s); payoff is v07 (silhouette plane against a white sky, then the snap to a golden sun with a sun bloom held 3 frames).
- r04 (second pass, v1 only; v0 locked, untouched): critic r03 (8/7) actioned on B. Label off (`label: false`, option kept). The grey biplane-on-white beat is gone: the silhouette is now the drive-by gunman (a true backlit silhouette) and the grade arrives as one hit on a hard cut (punch 1.10, contrast slam, vignette slam) instead of a seam wipe. v53 (soft gp footage) replaced by v31: the kept red is the red car's bonnet, re-lit as glossy lacquer from its own luma. The snap is driven by the red: colour erupts out of the bonnet as a dome behind a 40 px hot front (no hairline seams), with a punch and a glint bloom. New per-frame bake (grade/bake_b.py) for every B layer; A's media and grade.sh untouched.
- r05 (v1 only; v0 locked, untouched): critic r04 (8/7, no defects) actioned on B. The circular iris with the orange rim read as a stock ring reveal, so the payoff is now a hard snap on the beat: the red surges 4 frames, then a hard switch to colour with a localised exposure kick from the bonnet's specular (3-frame peak, 0.35 s decay), punch and glint bloom. Red held 1.13 s (was 0.9). Gunman trimmed to 1.0 s so he never leaves frame; a beat cut to the shoes on the wire extends the hold; one continuous push 1.00 -> 1.07 (power1.inOut) through the hold. The biplane tail is gone: it ends 0.53 s after the snap (4.1 s). Unsharp raised to 0.8 on every window.

- r05 verdict: 8/7, one defect on v0 (the "NOIR 01" tag ink 2-3 px above title-safe; v0 left untouched per the lock instruction). v1 open at 7: colour holds only 0.53 s after the snap, the bonnet close-up is soft at 360x640, v14's sky clips flat, and the glint is a hard oval. Hard stop after r05; tile b points at r05.

- r06 (third pass): r05's v0 defect fixed and nothing else in a/: `#lab` top 44 -> 50 px, so the "NOIR 01" tag ink starts at y 57 (title-safe 54); VS-PREV v0 SSIM 0.9908. B rebuilt on r05's verdict: the soft bonnet close-up and the hard glint oval are gone; the kept red is now a tail light (v16) that surges into the cut, and the snap lands on the wide v17 sunset shot in full colour, held 1.53 s at 1.0x, lit by a soft localised sweep out of its tail lights (baked). New silhouette tone curve keeps the sky's clouds (no flat clip) with an edge halation. Fixed an inherited 1-frame-late cut into the red shot (v24 data-duration 0.8667 -> 0.8666).
- r06 verdict: 8/7, no defects (v0's tag defect cleared). v1: grey ~20 px rings round the palms and cap on the

*(truncated for brevity)*

---


## 4. Motion blur on fast moves (shutter smear) · `motion-blur`
*Source: `VisualxIntelligence` | signal=31.4*

Family: motion, lens. Starter: the `render.sh --blur` pass (`LOOK.blur`, `CAMERA_BLUR`) and `DirBlur`. The code adds
a short-shutter option and the rising-word smear.

**Job.** Weight and speed: a whip reads as a camera move, an arrival as a thrown object. It also hides whip cuts,
because the streak carries the eye across the seam.

**Numbers.**
- Shutter 90-180 degrees (the smear is 7-50 % of the per-frame displacement). 180 degrees on whips and UI flights in a
  camera-blur film; 45-90 degrees on 3D camera cranes and on type.
- Smear lengths: UI flights 20-120 px, whips 60-120 px, long streaks up to 400 px, rising words 6 / 3 / 0 px.
- Windows: 2-10 frames each, only on the listed fast frames; 4-12 samples.
- Ceiling: above 60-80 px per frame a 180-degree shutter shows stepped copies; frame-filling edges may run 150-300 px
  per frame for a few frames only.
- A Gaussian stand-in for a box smear of length L has sigma = L / sqrt(12).

**Presets.**
- *Whole-film 180.* Every moving thing smears 0.5 x its per-frame displacement along its travel; a vertical exit at 106
  px/f gives a 53 px streak, then 27, 13 as it slows.
- *Short shutter* for cranes: smear 7-25 % of the travel (13-21 px on a fast vertical crane), so type goes soft rather
  than streaked.
- *Rising word.* 6 / 3 / 0 px vertical smear on the word's first three frames for a 40-60 px rise.
- *Rows rise blurred.* 30 px, 12 px, 0 by the sixth frame.
- *Smear slide-in.* Expo-out arrival, smear = 0.5 x displacement: a tile's first frame can be a 280 px streak, the next
  120 px.
- *Whip to dark.* 60-120 px blur into an empty dark frame, then the next shot.
- *Rotary smear.* About 90 degrees per frame with an arc-shaped smear (the shutter follows the rotation).
- *Accumulated copies.* 4-6 discrete samples per frame, visible as stacked ghost copies on the fastest frames; 12-16
  copies on a falling object with 12 samples. A deliberate look, not a smooth streak.
- *Crisp film.* No shutter blur anywhere, even at 120-176 px/f. Right for flat graphic films.

**Rich.** Only the fast frames carry blur; the shutter is centred on the frame; the smear follows the path (arcs for
rotations, radial for pushes); the blur ends exactly when the move settles; a crisp film stays crisp.

**Cheap.** Blur on slow moves; a uniform Gaussian instead of a directional one; browser-side multi-sample stacking
(8-bit plus-lighter accumulation posterises gradients and tints greys); stepped copies above 80 px/f; ghosts carried
from the previous shot across a cut.

```tsx
import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {DirBlur, shutterSigma, f30} from './fx-shared';

/**
 * In-browser shutter smear for a layer whose position is a pure function pos(f30) -> [x, y].
 * Velocity is taken over ±0.5 f, so the smear is centred on the frame like a real shutter.
 * Below 2 px/f nothing is blurred (slow moves are never blurred). Above 80 px/f, prefer a cut or a mask.
 */
export const Smear: React.FC<{id: string; pos: (f: number) => [number, number]; shutter?: number; children: React.ReactNode}> = ({id, pos, shutter = 180, children}) => {
  const {fps} = useVideoConfig();
  const f = f30(useCurrentFrame(), fps);
  const [x0, y0] = pos(f - 0.5), [x1, y1] = pos(f + 0.5);
  const [x, y] = pos(f);
  const vx = x1 - x0, vy = y1 - y0;
  const sx = Math.abs(vx) < 2 ? 0 : shutterSigma(vx, shutter);
  const sy = Math.abs(vy) < 2 ? 0 : shutterSigma(vy, shutter);
  return (
    <div style={{position: 'absolute', left: 0, top: 0, transform: `translate(${x}px, ${y}px)`}}>
      <DirBlur id={id} sx={sx} sy={sy}>{children}</DirBlur>
    </div>
  );
};

/** Rising word: vertical smear 6 / 3 / 0 px on the word's first three frames (40-60 px rise). */
export const riseSmear = (framesSinceStart: number) => (framesSinceStart < 0 ? 0 : [6, 3, 0][Math.min(2, Math.floor(framesSinceStart))]);
// usage: <DirBlur id={`w${i}`} sy={riseSmear(t - wordStart[i]) / 2}>...  (sigma ≈ length/2 for a short smear)

/**
 * Real shutter (for 'camera' films): declare the frames and let render.sh --blur average sub-frames in float.
 * timeline.ts:  export const CAMERA_BLUR = [[52, 56], [603, 606]];  LOOK.blur = 'crisp';
 * Never wrap the film in @remotion/motion-blur's CameraMotionBlur (8-bit stacking: banding, tinted greys).
 */
```

---


## Stopped by Thin Air (2026-11-06, Westinghouse air brake, formula B rail short, English, the user's voice, 65 s)
*Source: `fahniazz` | signal=31.3*

- The reference short (formula-weird-choice.md) is about rail expansion gaps: take a different true rail story
  (here the 1868 air brake) so only the trope is shared. Ask the topic as an AskUserQuestion option list.
- Trains built from primitives (rolling.ts: loco, tender, boxcar, coach as groups with spinning spoked wheels, side rods,
  sliding brake shoes, parting hoses) beat the Kenney train kit, which is modern and stubby. Ride-along cameras use a
  `ride()` wrapper (keys in the train's frame); `handoff()` blends a world camera into a riding one when the cab draws level.
- A location whose beats are 60-80 m apart cannot be one smooth take: split it into hard cuts inside the same set (the
  wagon / the run / the bosses) instead of 4 m/f whips.
- The Opus sound-off beat sheet takes each phrase at 60 %: actions pinned to the phrase's last word (blow on "air", clamp
  on "once") land after that frame. Pin the visual to an earlier word of the phrase.
- A camera 5 m beside a running man, looking along the train, puts him at the frame edge: put the lens on the man's
  line (z ~0.3), then frame forward.
- Parented hose halves: rotation.z sign matters. Positive on the -x half and negative on the +x half droops them; the
  wrong sign swung them up into an inverted V.
- Heightfield hills with a tunnel: drop the cells over the bore between the portal fronts and roof the slot with a
  strip, or the slope shows green inside the arch. Add a dark floor plane inside the bore.
- USER RULES (2026-11-06): cross dissolves between sets, never black (XFADE 12 f; layersAt draws both shots); the look
  must not be "cheap" and the acting must not be "stiff". See memory dissolves-rich-look-lively-acting.
  - Look pass that helped (art review 4 -> 5/10): painted meadow (muted olive, 22 m tiles; 6 m tiles show a checker
    from a crane), boxcar/coach/boiler textures with frames, lettering, rivets and wear; SSAO computed inside the ink pass
    from its own depth + normals (b channel of the mask, 5x5 blur, x0.75; it rides on the ink toggle); soft shadows
    (`shadows="soft"`, radius 4); interiors' shade lifted toward warm grey (no purple slabs); additive window light pools
    and shafts; a 0.32 vignette; props on every set; day saturation 0.96; far hill billboards in haze.
  - Acting pass: in stand(), leads get breath (y-scale +-1.4 % about the soles via Place.sy), sway (roll), a lean
    stance (tilt +-5), head drift, eye darts; every swap gets 3 f squash then a 9 f stretch overshoot; lip flaps from
    words.json (talkAt -> toon `talk`); two-arm poses hips / fold / up / fist and `armK` easing from hanging.
- Bloom gate: daylight shorts have no emissive above 1.0, so the gate failed on bloom. An "add" fx card with tint > 1
  now scales the add colour (HDR lantern cores, sparks); gate on a sparks frame.
- Windows SAPI TTS (rate 3, ~3.2 w/s) plus words_from_voice.py gives a guide voice and real timings for drafts. The
  user's read was 65 s, faster than TTS: re-check camera speeds per shot after the real words.json lands.

---
