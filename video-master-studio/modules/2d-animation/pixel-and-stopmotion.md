# 2d-animation — Pixel And Stopmotion

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `966` domain files across `81` repos).

## Claymation Set
*Source: `kevinbadi` | signal=27.1*

**Family:** Paper & Craft · **id:** `claymation`

**Look.** A plasticine stop-motion still. A teal clay wall is smeared with thumb drags and knife marks and shot out of focus, in front of a lumpy terracotta clay table. Slabs and letters are chunky, waxy and bevelled, with a darker core shadow, lighter top-left sheen, faint thumbprint ridges and tool scratches. Letters are each a different bright clay colour.

**Motion.** Lumpy silhouettes re-squish every other frame ("boil on twos", 12 changes per second), and letters jitter slightly each boil. Slabs and letters pop in with squash and stretch. A clay buddy in the demo blinks, waves and hops. Grain in the finish pass also ticks at stop-motion cadence, with a warm key light from the top left.

**How it explains.** Titles and labels are pressed clay letters that squash in one at a time. Arrows are rolled coils with a clay triangle head that pops on at the end. Boxes are lumpy rounded slabs that squash in from their base. Counters are big clay numerals. Emphasis is a red clay ring that squashes on around the number. The scene change is a slab of orange clay rolled across the frame by a wooden rolling pin, covering at the midpoint and rolling off the other side.

**Palette.** wall `#4d8a96`, table `#c47447`, yellow `#f2c14e`, red `#d9503f`, teal `#3fae9a`, blue `#4f74c8`, pink `#e98aa8`, green `#7cbf5a`, cream `#f3e6cc`, orange `#ec8a3c`, ink `#2a2420`.

**Fonts.** Fredoka 500/600/700 (all clay lettering and numerals).

**Signature techniques.**
- A lumpy rounded-rect outline built from 3D noise indexed by the boil frame, smoothed with quadratic midpoints.
- A clay shape pass stack: contact shadow, base colour, light/dark gradient, soft blurred inner rim, thumbprint ellipses, a scratch and a radial specular sheen.
- Letters drawn as a dark offset, a light offset and the base colour, with a top-edge highlight.
- Coil strokes drawn as blurred shadow, dark underside, body and highlight lines; the background wall is blurred for shallow depth of field.

**SFX.** bed `room`, many low-pitched `pop` hits as pieces squash in, `thud` on slabs and emphasis, `paper` rustle, `whoosh` for the roll, `count` for the numeral, `chime` to resolve.

**When to use it.** Playful, friendly, kid-adjacent or handmade-brand explainers where a warm tactile feel and a little character matter more than precision.

---


## Soft 3D Clay
*Source: `kevinbadi` | signal=26.1*

**Family:** Dimensional · **id:** `soft-3d`

**Look.** Puffy matte-clay objects on a seamless pastel lavender sweep. Each body has a chunky extrusion, a broad core shadow, a bright bounce-light rim along the bottom, a soft top-edge highlight and a glossy specular blob. Blurry contact shadows sit under everything, and out-of-focus clay props (balls and a donut) bob in the corners.

**Motion.** Elements drop in with squash and stretch: a stretched fall, then a damped sine wobble on landing. Contact shadows shrink and sharpen as objects get closer to the floor. Background props bob slowly and are blurred to fake depth of field. Emphasis pops clay stars and balls out around the key moment.

**How it explains.** Titles are puffy Fredoka lettering with a darker extrusion stack and a gradient face, dropping in line by line. Labels are squishy pill sprites with white text that spring on. Arrows are puffy clay tubes (shadow, extrusion, body, highlight stripe) with a blobby triangular head. Boxes are clay pills or speech-bubble shapes that spring on, with a contact shadow. Counters are white puffy numbers inside a butter-yellow clay badge. The scene change is five stacked clay bars in different pastels that bounce down over the frame, then lift away upward in staggered order.

**Palette.** sweep `#f3eeff` and `#fdfbff`, lavender `#a99cff`, violet `#7d6bf0`, pink `#ff8fa8`, peach `#ffc2a8`, mint `#a6e3d2`, sky `#9fd3ff`, butter `#ffe08a`, coral `#ff7a68`, ink `#4b3a8c`, white `#ffffff`.

**Fonts.** Fredoka 500/600/700 (all text).

**Signature techniques.**
- `clayBody()` fakes lighting in 2D: an offset darker copy for extrusion, a diagonal light-to-shadow gradient clipped inside the shape, and an inner-shadow trick (a huge ring with a shadow blur drawn with even-odd fill) for the core shadow, bounce rim and top highlight.
- Rendered bodies are cached as padded sprites, optionally pre-blurred for depth of field.
- `squash()` returns x and y scale plus a drop offset from a fall phase and a damped oscillation.
- The finish pass is a light lavender vignette and soft-light grain.

**SFX.** bed `room`; soft low-pitched `pop` for each landing, a short `pluck` accent, quiet `paper` + rising `pop` per platform, a run of `thud` plus `whoosh` for the clay bars, `count`, `pop` + `chime` and a pop burst on the emphasis, `chime` to resolve.

**When to use it.** Friendly consumer-app, onboarding and feature explainers where the tone should be soft, playful and approachable.

---


## Motion habits
*Source: `frapay` | signal=23.7*

- On 2s (`ones: false`). The boil is small: a stroke's edge shifts by under a pixel, its width by a few percent. Washes and paper do not boil.
- **Things are brushed on, never faded or popped**: a stroke grows along its path with its taper (`frac`), a mountain is ridge first, then its wash soaks down, then texture strokes; bamboo goes joint by joint from the foot, then twigs, then leaves one at a time. One stroke takes 0.2–0.9 s.
- **Washes soak outward** from their centre (`grow`), fast at first.
- **Then hold.** After a thing is painted it only breathes: leaves and reeds lean a few degrees on 2s, a boat bobs, mist slides 12–18 px per second, far birds drift, a fish swims an arc.
- **The hero** flies on slow wingbeats (one beat per second, wings down on the beat), glides down with its wings up, folds them over about 0.4 s, and reacts with its neck: straight up when alert (`mood: 'wow'`), bowed to the water (`bow`).
- **Water answers**: anything that touches water makes two or three broken rings that spread and fade over about 1.4 s.
- **Captions**: letters soak in one after another (0.03 s apart), then one dry stroke is pulled under the line. The tag is the seal pressed on (it lands slightly large and settles), then its word. Both fade out as a bridge starts and return after it.
- **Camera**: a drift of at most 5% inside an era; after a morph the new era opens about 10% close on the object and settles. Never shake, never cut fast.
- **Morph**: the old era is seen through a hole ringed by an enso (one round dry stroke) that thins as it closes on the object; on the bare sheet the object is a wet wash changing outline and tone with an enso pulled round it mid-way; the new era opens out of the same ring.

---


## Motion core
*Source: `howznguyen` | signal=22.0*

- 2D macro: a zero-size anchor at the frame centre is rotated and scaled; inside it the
  component plane is offset by `(-x, -y)`, so the plane point `(x, y)` sits at the centre.
  No 3D: the plane stays crisp at any scale.
- Over 1.5 s with ease-out cubic: the focus moves from `from` to `focus`, the scale from
  `scale[0]` to `scale[1]` (for example 1.5 to 3.0), the tilt from `tilt[0]` to `tilt[1]` (for
  example -2.5 to 0 degrees, so it settles level). After that the scale keeps drifting,
  `+0.12` per 2 s, so there is no static tail.
- Measured target: the real button is found in the DOM by its text (`/^Approve$/`), its
  rectangle read with `getBoundingClientRect` and divided by the plane's on-screen scale to
  get plane pixels. The overlay is drawn in the same plane, so it moves with the camera.
- The press at frame `pt` (beat 6, 30 frames into the shot):
  - Cursor: a 28 px translucent circle glides from `+190, +120 px` onto the button centre over
    0.55 s (ease-out); it appears 0.6 s before and is gone 6 frames after.
  - Down: cursor scale 1 to 0.82 at `pt + 3`, back to 1 at `pt + 9`.
  - Ripple: a 2 px green ring growing to 120 px over 0.45 s, fading out.
  - Result: a green "Approved" button fades over the real one from `pt + 2` to `pt + 8`; its
    check is drawn with `strokeDashoffset` 24 to 0 from `pt + 6` to `pt + 16`.

---


## Pixel-to-Motion Gallery
*Source: `nolangz` | signal=18.0*

Each pairing shows the raster source next to the motion output, rendered from `docs/index.html` at the animation's default speed: Horizon 1900 ms, Continuum 2000 ms, Focus 1700 ms, N 2400 ms, and CueRecord at the page-default 0.65× custom timeline.

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Horizon</strong><br>
      <sub>Pixel source</sub><br>
      <img src="docs/pixels/horizon-pixel.png" width="260" alt="Horizon pixel source logo"><br>
      <sub>Motion output</sub><br>
      <img src="docs/gifs/claude-horizon.gif" width="320" alt="Claude Horizon logo motion preview">
    </td>
    <td align="center" width="50%">
      <strong>Continuum</strong><br>
      <sub>Pixel source</sub><br>
      <img src="docs/pixels/continuum-pixel.png" width="260" alt="Continuum pixel source logo"><br>
      <sub>Motion output</sub><br>
      <img src="docs/gifs/claude-continuum.gif" width="320" alt="Claude Continuum logo motion preview">
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>CueRecord</strong><br>
      <sub>Pixel source</sub><br>
      <img src="docs/pixels/cuerecord-pixel.jpg" width="300" alt="CueRecord pixel source logo"><br>
      <sub>Motion output</sub><br>
      <img src="docs/gifs/claude-cuerecord.gif" width="320" alt="Claude CueRecord logo motion preview">
    </td>
    <td align="center" width="50%">
      <strong>N</strong><br>
      <sub>Pixel source</sub><br>
      <img src="docs/pixels/n-pixel.png" width="320" alt="N pixel source logo"><br>
      <sub>Motion output</sub><br>
      <img src="docs/gifs/claude-n.gif" width="320" alt="Claude N logo motion preview">
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Focus</strong><br>
      <sub>Pixel source</sub><br>
      <img src="docs/pixels/focus-pixel.png" width="260" alt="Focus pixel source logo"><br>
      <sub>Motion output</sub><br>
      <img src="docs/gifs/claude-focus.gif" width="320" alt="Claude Focus logo motion preview">
    </td>
    <td align="center" width="50%"></td>
  </tr>
</table>

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #0b0b11 | 19.7 % |
| #7a7b91 | 11.1 % |
| #2a3142 | 11.1 % |
| #535065 | 10.9 % |
| #733d22 | 10.2 % |
| #392312 | 9.4 % |
| #9cb1ca | 7.4 % |
| #cdb290 | 6.8 % |
| #dedbd1 | 6.7 % |
| #8b7750 | 6.6 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #0e090f | 18.6 % |
| #3f251c | 12.3 % |
| #251f39 | 10.9 % |
| #c89b7e | 10.5 % |
| #544a56 | 10.0 % |
| #d6d0c4 | 9.5 % |
| #773826 | 8.8 % |
| #897679 | 8.1 % |
| #a85942 | 8.0 % |
| #5397be | 3.3 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #060508 | 20.9 % |
| #4a2919 | 10.6 % |
| #271209 | 10.5 % |
| #a89784 | 10.3 % |
| #deceb4 | 9.5 % |
| #946949 | 9.3 % |
| #161e2f | 8.7 % |
| #7b3f24 | 8.2 % |
| #d2864e | 6.2 % |
| #4b4c54 | 5.9 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #0c0708 | 20.5 % |
| #371f11 | 14.5 % |
| #643e25 | 12.3 % |
| #e1d2bb | 9.9 % |
| #ca9a77 | 8.6 % |
| #9b633d | 8.3 % |
| #13182e | 7.5 % |
| #746b75 | 7.2 % |
| #3e3f4f | 6.3 % |
| #90a4b9 | 4.7 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #080509 | 22.0 % |
| #323235 | 10.9 % |
| #131525 | 10.6 % |
| #bfa384 | 9.7 % |
| #2e1911 | 9.6 % |
| #57554e | 9.0 % |
| #643922 | 7.7 % |
| #807c71 | 7.7 % |
| #dbd5c3 | 6.6 % |
| #a2613a | 6.3 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #040405 | 20.6 % |
| #1a100d | 14.7 % |
| #3a2415 | 11.4 % |
| #d8cfbc | 8.4 % |
| #95633b | 8.3 % |
| #484848 | 8.1 % |
| #653d21 | 7.9 % |
| #1a212f | 7.7 % |
| #c3976a | 6.7 % |
| #7d8080 | 6.1 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #0e080c | 26.5 % |
| #2d2c3b | 12.3 % |
| #512714 | 12.0 % |
| #5f596f | 8.7 % |
| #79543a | 8.2 % |
| #ab8664 | 7.7 % |
| #dabf98 | 7.5 % |
| #8f96ab | 7.4 % |
| #d1d2cf | 6.8 % |
| #b64f18 | 2.8 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #120b0a | 18.9 % |
| #432a18 | 13.3 % |
| #67472c | 12.7 % |
| #8d6842 | 9.3 % |
| #b38a5f | 9.0 % |
| #dddcd4 | 8.5 % |
| #252731 | 7.9 % |
| #5d636c | 6.9 % |
| #95a0a9 | 6.8 % |
| #d9ba90 | 6.8 % |

---


## Palette (k-means over sampled pixels)
*Source: `Boozymi` | signal=18.0*

| colour | share |
|---|---|
| #050307 | 29.4 % |
| #0b1027 | 15.2 % |
| #401e13 | 9.5 % |
| #1c294f | 9.3 % |
| #574639 | 8.5 % |
| #936440 | 7.6 % |
| #3d5587 | 5.4 % |
| #dfdacf | 5.2 % |
| #cd9e69 | 5.0 % |
| #7f93b5 | 4.9 % |

---


## Pixel glint sprite on twos bridges a cut
*Source: `VisualxIntelligence` | signal=17.9*

`dv-glint-sprite-bridge` · signature · energy medium · launch, feature, sting · primitive: Glint

Right after a hard cut, a tiny cluster of 3-4 bright squares (about 66, 53 and 24 px) drops diagonally across the frame, changing its arrangement every 2 frames through six poses (diagonal triplet, tall bar + square + dot, wide block + tick, two bars + dot in an L, a long bar with dots above and below, a single square), then vanishes; the new scene rises behind it on ones while the stage flashes and decays. **When:** A cut that needs a bridge with character: from a send action to the result, into a new scene on a whip. **Avoid:** Glows on light grounds; using it more than twice per film.

- **Anatomy:** A pose table of rects in local px; the group travels a slightly accelerating path (about 34 px per pose); each square with a soft halo; stage glow to luma 36 then a decay over 30 f.
- **Timing:** 6 poses x 4 f at 60 fps (on twos at 30) = 24 f; path 340 px.
- **Sound:** A whip whoosh into the cut.
- **Build:** `<Glint at x y color>` (fx/Glint) on the first frame after the cut: six poses of 1-3 squares, a new pose every 4 f at 60 fps (on twos at 30), dropping down-right along a 330 px path; `flip` mirrors it; glintGlow(f, at) gives the stage flash (half gone in one 30 fps frame, then a 30 f tail).
- **Conditions:** light built into the device (core, body, falloff), never a uniform halo.

---


## Checklist
*Source: `mografy` | signal=17.8*

Slow frames:

- [ ] `npx mografy check` shows no frame-cost warning: median well under 33 ms at 1920 × 1080 on a desktop, nothing over 100 ms, at most 8 filters per frame, no canvases created per frame.
- [ ] No `ctx.filter` around a group of draws; groups go through `blurLayer`, type through `blurText` / `blurWords`, light through `bloom`.
- [ ] Every `layer`, `blurLayer` and `bloom` smaller than about half the frame has `bounds`.
- [ ] Everything that does not change is made once in `setup`: paths, text layout, UI card textures (cached per visual state), sprites, backgrounds, noise tiles.
- [ ] No `getImageData` per frame; grain is a small tile drawn as a pattern, not a pixel loop.
- [ ] One Three.js stage at most, skipped while hidden.

Choppy motion:

- [ ] `npx mografy check --motion` reports no jump, hard start or hard stop you did not intend.
- [ ] Each followed object is one track across a handoff: where one shot's version ends, the next one's starts, at the same position, size and colour.
- [ ] Moves through several poses are one `keys` curve, not separately eased segments.
- [ ] Entrances use `springs.*` / `spring()` over their whole duration; no entrance moves on its first frame more than on its second.
- [ ] Fades end at 0, never at a small alpha that then disappears; base colours switch before a wipe finishes covering them.
- [ ] The camera does not reverse direction every second or two, and holds still during clicks and reading.
- [ ] A move across more than half the frame takes at least 0.6 s, an exit at least 0.4 s ([taste.md](https://github.com/mografy/mografy/blob/main/.agents/skills/mografy/references/taste.md)).

---


## Export pipeline refactor (2026-11-02)
*Source: `mografy` | signal=16.7*

- Ported the Pro export core: `render/src/codecs.ts` plans each export; constant quality streams into each capture segment (no FFV1 master); still frames draw one sample; only changed rectangles cross from the page; separate CPU (SwiftShader) and GPU browsers. Added presets (`share`, `high`, `fast`, `master`), MOV/ProRes, hardware encoders for macOS, Windows and Linux with probe-and-fallback, shutter angle, centred sample window (opt-in), ordered dither (opt-in), motion-extent adaptive samples, 48 kHz audio, `workers: auto`, project-local temp files and Windows-safe FFmpeg arguments.
- Defaults keep existing films' pixels: shutter 360°, `sampleWindow: after`, `dither: false`, `adaptiveSamples: false`, canvas `cpu`. New: `encoding` defaults to `crf` (was `two-pass`), H.265 is Main 10, `workers` is `auto`.
- Benchmark (`scripts/bench-export.ts`, Apple Silicon 10 cores, 1920 × 1080, 60 fps, 4 samples, CRF 18 on the H.264 scale; seconds, MB, VMAF against a lossless reference). Before: 2 workers, FFV1 master; after: auto workers, streamed.

| Film | Case | Before s | After s | Before MB | After MB | VMAF before → after |
| --- | --- | --- | --- | --- | --- | --- |
| mografy-intro (12 s) | x265 CRF | 26.2 | **21.5** | 1.09 | 1.12 | 94.50 → 94.62 |
| | x264 CRF | 21.9 | **17.7** | 0.89 | 0.90 | 94.29 → 94.25 |
| | x265 two-pass 12M | 40.0 | 42.8 | 4.43 | 4.12 | 95.04 → 95.14 |
| | hardware (VideoToolbox, GPU) | — | **14.9** | — | 1.87 | 94.73 |
| | ProRes HQ | — | 20.5 | — | 86.4 | 95.20 |
| mografy-brand (8 s, glow 0.12, grain 0.008) | x265 CRF | 25.6 | 26.2 | 0.30 | 0.28 | 91.99 → 92.05 |
| | x264 CRF | 23.3 | **21.9** | 1.17 | 0.75 | 92.08 → 92.20 |
| | x265 two-pass 12M | 53.3 | 81.5 | 6.83 | 6.72 | 92.53 → 92.64 |
| | hardware (VideoToolbox, GPU) | — | **20.2** (18.0 with 3 workers) | — | 0.84 | 91.14 |

- Reading: light scenes gain most (no master, fewer draws). On the glow-heavy film the post-processing and x265 compete for CPU, so streamed x265 only breaks even; the hardware preset is the fast path there. Two-pass is slower because H.265 is now 10-bit; it is an advanced option. Brand's x264 file came out 36 % smaller at the same VMAF; the cause was not isolated.
- Needs real Windows / NVIDIA / Intel / AMD hardware: NVENC, Quick Sync and AMF arguments and the quality mapping (`hardwareQp`), ANGLE Direct3D 11 GPU pages, `prores_ks` speed, rename retries under antivirus. Unit tests run the argument builders with Windows paths; there is no Windows CI in this repository.

---


## 转场（`transitions_c.js`）
*Source: `Azure12355` | signal=15.8*

| 进入 | 名 | 手法与参数 |
|---|---|---|
| 莫奈 | `ripple` | （距离分母 1700、p>.7 开始补淡入，保证 p≈.85 时四角已清）旧画面按 6px 行条横向正弦错位，`dx=sin(0.045y−26p)·46·sin(π·min(1,1.2p))·(0.4+|y−cy|/H)`，像倒影被搅乱。新画面由 3600 个**横向短笔椭圆**（长 40–110、高 9–17）组成的 clip 露出来，按到杯子 (1000,600) 的椭圆距离（y×1.9）一圈圈荡开。前沿 3 圈浅色虚线椭圆，dashOffset 跟 p 走；中段 140 根水光横线闪。p>.85 补一层淡入。 |
| 修拉 | `pointill` | 网格 pitch 14：点从 0 长到 r=6.4（前 30%），点下的旧画面淡成纸色。每个点的换色时刻 `0.5·(0.6x/W+0.4y/H)+0.25·hash+0.15`，左上先、带随机；换色的瞬间点放大 1.35 倍「跳」一下。p>.6 新画面在点下面显影，p>.7 点收回。每帧要对 A、B 各做一次 getImageData。 |
| 马蒂斯 | `cutouts` | 一张宽 1100px 的钴蓝纸（左右缘是 sin 不规则剪边）从右往左扫过，投影 (14,10) blur 12。纸上有 260 道水粉刷痕，钉着白/黄海藻（茎＋7 指）、黄/粉 6 角星（随 p 转）、红圆片，各带投影。纸右缘之后已经换成新画面。 |
| 哈林 | `radiant` | V 字跳舞小人，比例 `s=0.15·320^easeInOut(p)`，以杯子为原点放大。先「描 30px 黑＋填黑」画出外轮廓，再在离屏里把肢体填白、`source-in` 新画面，得到身体里的新画面；外圈 16 根放射线 8fps 跳；p>.82 开始补淡入。第一版指数太慢（`0.08·40^…`，前 80% 时间只有 300px 高，最后硬切）；第二版 `0.15·120^…` 在结尾仍有空隙，只能靠约 1 帧的淡入收尾，被审片判为闪帧；定稿用 `s=0.15·320^easeInOut(p)`。 |

**转场的通用经验**：
- 需要像素的转场（点彩、水波）每帧对 A/B 做 getImageData，一次约 10ms，可以接受。
- 「新画面藏在一个形状里」这类转场，形状一旦是多段并集，就不要 `clip(并集 Path2D)`：子路径绕向不一致会抵消成洞。改用离屏填白，再 `source-in`。

<!-- 来自迁移测试 D -->

---


## Portrait caption renderer: fixed reference facts
*Source: `kaomei` | signal=15.6*

The historical Sample 1 movie uses Arial Black. The user approved **Archivo Black as B6’s current default**; this is an intentional caption revision, not a failed font match. Sample 1 remains the drawing, motion and caption-geometry reference. At **720 × 1280**, the English default profile `eiffel-v44-portrait-archivo-black-v1` uses:

| Property | Approved B6 portrait default | Verification |
|---|---|---|
| Font | Archivo Black (`fonts/ArchivoBlack.ttf`), 47 px, one fixed size throughout this native version | Font asset identity and render settings; actual-size encoded glyph crop |
| Fill / outline | Pure white `#ffffff`; 4 px outline `#171319` | Renderer and decoded text edge/fill; do not treat compression pixels as new palette values |
| Position | Horizontally centered; fixed **baseline y=914**, `ms` anchor; caption layer **y=864…951** | Baseline/profile contract plus actual encoded frame. The visible glyph center is around 70% of height; it is not a bottom-center `mm` anchor at y=1100 |
| Horizontal fit | 44 px side allowance at this resolution | Measure the whole outlined cue; choose a new semantic break if it overflows |
| Raster | Render at **3×**, then Lanczos downsample to native size | Pinned caption renderer/config and decoded edge crop; do not substitute direct low-resolution drawing |
| Switching | Immediate semantic-phrase replacement; **no pop, bounce, auto-shrink, unintended blank-frame flash or extra shadow** | Consecutive encoded frames at cue changes and original-speed playback |

Use the **approved English Archivo Black profile** for new stories; missing Arial Black does not block production. The original profile remains available for historical reproduction. This does not permit arbitrary font/layout overrides. If the language needs missing glyphs, or the user explicitly requests another subtitle design, first implement a separately and explicitly named profile with verified font/glyph coverage and profile-specific runtime validation; then render and repeat native review/tests. Record the user direction and exact deviation, but a reason alone cannot pass the current gate. Do not silently replace the font/layout, edit the primary manifest to lower the standard, or claim that an unimplemented profile matches the default. Until that work is complete, the alternative remains unsupported/pending.

Scale the portrait geometry, type and stroke uniformly with native resolution; preserve the normalized baseline/band and relative size. Do not adjust individual cue size, position or effects. Encoded glyph bounds vary with letters/descenders; compare the same glyphs where possible and distinguish nominal font size, baseline and visible glyph bounds. A whole-line bounding-box height is not a fair size comparison when the texts differ.

A 42 px `mm`-anchored cue at y=1100 in 720 × 1280 is a **failed match**, even if synchronized, single-line, safely visible and unchanged from an earlier version. The previous broad “captions preserved/synced” pass cannot approve it. A confirmed mismatch remains in the failure/repair history until rendered correction and re-observation.

Real speech pauses may have no caption, as in the sample. “No blank flash” forbids an accidental empty frame between cues that should replace one another; it does not forbid intentional subtitle gaps during silence.

The full sample has 73 cues, with 12 cue starts in its first ten seconds and roughly 0.647 s mean displayed cue duration. These are **descriptions of this recording**, not target quotas. Preserve proper names, noun/verb phrases, modifiers, phrasal verbs and numbers/units; choose breaks from meaning and actual speech pauses. Judge briskness, complete wording, reading time and sound alignment together. Do not split mechanically to hit a change frequency, accelerate audio to match a count, or copy Sample 1's pauses into another performance.

**16:9 is separate.** The runtime's `b6-landscape-native-archivo-black-v1` starting layout is a local authoring proposal, not an approved V44 caption geometry. Record its `native_layout_reason`, separately stage action/face/prop/caption relationships, and inspect that native movie. Keep the shared white/ink treatment and fixed-per-version size unless the user's direction changes them. Never apply portrait y=914 to a 720-high image, center-crop a portrait film, or infer approval between ratios.

---


## Motion core
*Source: `howznguyen` | signal=14.6*

- One screen component (`SlopScreen`, 1158x522) drawn with plain divs. A shot is a focus
  point `(fx, fy)` in screen pixels placed at the frame centre, a scale `s` and a small tilt
  `rot`. The screen is wrapped in a 3000 px bleed of the same gradient so a high scale never
  shows the edge.
- Scale per frame: `s * (0.8 + 0.2 * sp) * (1 + 0.05 * frame / 15)`. `sp` is a stiff spring,
  so the punch lands in about 5 frames, then the slow creep keeps the shot alive.
- The first cut is a slam: an extra `1.5 - 0.5 * sp` factor, so it lands from 1.5x too big.
- On every cut: a decaying shake (`sin(frame * 3.1) * (7 - frame) * 2.2` px, first 7 frames),
  an RGB split as two coloured drop-shadows (`(5 - frame) * 3` px, first 5 frames) and a
  white flash (0.35 to 0 over 2 frames; 0.9 to 0 over 3 frames on the slam).
- A small reaction character in the corner bumps on each cut (scale `1 + 0.35 * react`,
  rotate 12 degrees, both decaying over 9 frames), and alternates its tilt direction.
- The spoken lines sit in a separate lower-third layer over all cuts (`ProblemType`), with a
  heavy black text shadow so they read on any cut (C1). "slop" gets a line-through after it lands.
- Cuts sit on a 0.5 s grid: `cb(k) = 0.04 + k * 0.5`, every 2 beats for the slop macros,
  every 3 beats for the code cuts.
- Code cuts: a wall of class strings scrolling at different speeds per row with a horizontal
  SVG motion blur that drops from 30 to 6 px; `// TODO` typed at 1.6 chars per frame with a
  blinking caret; a red `TypeError` that slams from 1.45x with shake and a red flash; a day
  counter whose digits roll in frames 4 to 12.

---


## Motion habits
*Source: `frapay` | signal=14.4*

- On **2s** (`ones: false`). Nothing boils: stitches, fibres and the weave are fixed. The only ambient movement is the cloth "breathing" in `post()` (a fold of light and shade drifting a little) and small idles (buttons turning a few degrees, sequins glinting, a button sun's rays breathing).
- **Stitch by stitch.** Reveals are stitches appearing in order along the path. `stcStep(t0, n, rate)` gives the sewn fraction for one stitch per 1/12s (one per 2s step); `ev()` works for long lines (a chain-stitch wreath). `stcStitch` and `stcFelt` return the needle position while they are unfinished: give it to `stcNeedle`, dipping on alternate steps (`dip: B % 2 ? 0.7 : 0.1`).
- **Drop, then sew.** A felt patch lands (`drop` 0→1 over ~0.25s: slightly large, a big shadow, settling), and only then is its edge stitched (`sewn`). Buttons and knots pop (`popS`).
- **Rhythm with the score.** Put cues on the 1/12s grid. At 60 BPM in triplets a 2s step is a triplet 32nd, so a tick per stitch is in time (the demo); at 90 BPM a step is a straight 32nd.
- **The morph** is a felt patch changing shape; its blanket stitching has a fixed count (`n`), so the stitches ride the edge instead of crawling. **The window** is a hole cut in the top cloth with a blanket-stitched hem (teeth pointing out), the era below shaded by the cut edge.
- Camera: gentle pushes only (z ≤ 1.08); the weave scales with it.

---


## FFmpeg equivalent (`zoompan`)
*Source: `playlikeboy` | signal=13.8*

When React/Remotion isn't available, FFmpeg's `zoompan` does Ken Burns directly. The pain points: `zoompan` defaults to a per-input-frame zoom (looks jerky on a single still) and pans in scaled-pixel space. Upscale first so the zoom is smooth, set `d` to the slide's frame count, and drive `z` off `on` (output frame number).

```bash
# 5s zoom-in on one photo at 30fps (150 frames), 1080p, smooth
ffmpeg -loop 1 -i photo.jpg -t 5 -r 30 -filter_complex \
  "scale=8000:-1,zoompan=z='min(zoom+0.0008,1.10)':d=150:\
   x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30" \
  -c:v libx264 -pix_fmt yuv420p out.mp4
```

For a pan instead of a center zoom, ramp `x` or `y` with `on` (e.g. `x='(iw-iw/zoom)*on/150'`). To vary motion per photo without code, generate each slide command from a seeded list in a shell/Python loop and concat the clips. Remotion is far easier for varied, beat-synced, captioned sets; reach for `zoompan` only for quick, uniform batches.

---


## 转场（`transitions.js` 末尾 D 段）
*Source: `Azure12355` | signal=13.5*

| 转场 | 新风格的签名 | 手法与参数 |
|---|---|---|
| `irisFilm` 伦勃朗→橡皮管 | 30 年代卡通的光圈收放＋老胶片 | ①p<0.5：旧画逐步加 `sepia(q) grayscale(0.7q) contrast(1+0.3q)`，黑色光圈收到杯口 (1236,420)，R = R0·(1 − easeIn(q))，R0 取到最远角的距离 ②p≥0.5：新画按 R0·outBack(q) 弹开 ③圆周 48 段，按 12fps 加 ±1.5% 的手抖 ④全程叠胶片闪烁、划痕、灰尘 |
| `lampGlow` 橡皮管→皮影 | 幕后点灯 | ①旧画 multiply rgba(70,34,12, min(1, 2.2p))，像灯灭一样压暗 ②新画用 destination-in 径向蒙版（内 0.55R 实、外缘透）露出，R = 1500·inOut(seg(p, .12, 1))，带灯焰抖动 ±7% ③lighter 暖光晕 sin(πp) 加一朵小火苗 |
| `flareSweep` 皮影→新海诚 | 漏光、扫光 | 斜向（k=0.35）分界线从 −500 扫到 W+700（inOut）。左边是新画，右边是旧画。分界上叠 3 层 lighter 光带：宽 520 α0.55 暖色、160 α0.85 白、60 α0.6 青。另有横丝、40 颗光粒、3 个六边形光斑 |
| `blueBrush` 新海诚→蓝色时期 | 颜色被抽走＋宽干笔 | ①旧画 `color` 混合叠 rgba(45,90,148, min(1, 2.2p))，只剩蓝；再 multiply 压暗 ②6 道宽笔（每道高 H/6+90）交错倾斜 ±18，依次从左刷到右，启动时间错开 0.07。笔头是一段二次曲线，上下边带 6–7px 正弦抖动 ③笔头后 80–280px 内有 26 条深/浅渐变鬃毛线（颜料还没刷匀）|

转场设计的一般步骤（建议写进 02 号第 3 层）：找新风格里会"出现、点亮、扫过"的那个物理过程 → 用它先"污染"旧画 → 新画从这个过程的形状里露出来 → 拍点上叠一个短暂的高亮或过冲。

---


## Verify the embedded tag with ffprobe
*Source: `playlikeboy` | signal=13.2*

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=color_transfer,color_primaries,color_space,color_range \
  -of default=nk=0 export.mp4
```

Desired for SDR web (Rec.709):

```
color_space=bt709
color_primaries=bt709
color_transfer=bt709
color_range=tv          # (limited) for video; pc/full for some web pipelines
```

If `color_transfer=unknown` or fields are absent, the file is untagged → re-export with the tag, or stamp it without re-encoding:

```bash
ffmpeg -i export.mp4 -c copy \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  export_tagged.mp4
```

Note: `-c copy` only writes container/stream metadata; it does not fix pixels that were already baked wrong — use it to *tag*, not to *correct*.

---


## 5.2 Acumulação de subquadros (motion blur + AA + sombra de área)
*Source: `Felpborges` | signal=12.8*

Melhor implementação compacta: **`fone-explodido/src/main.js:111-145` e `:216-236`**.
```js
const rtCena = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
const rtSoma = new THREE.WebGLRenderTarget(W, H, { type: THREE.FloatType, depthBuffer: false });
// mSoma: ShaderMaterial com blending Custom (One, One, Add): soma texture2D(tx).rgb * peso
function renderAt(t) {
  renderer.setRenderTarget(rtSoma); renderer.setClearColor(0x000000, 1); renderer.clear();
  for (let i = 0; i < SUB; i++) {
    const ts = t + ((i + 0.5) / SUB - 0.5) * OBTURADOR / FPS;   // obturador centrado no quadro
    estado(ts);
    camera.setViewOffset(W, H, halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5, W, H);   // jitter subpixel
    const ang = halton(i + 1, 5) * 6.2832, rr = Math.sqrt(halton(i + 1, 7)) * 1.9;        // luz de área em disco
    chave.position.set(LUZ.x + Math.cos(ang) * rr, LUZ.y, LUZ.z + Math.sin(ang) * rr);
    renderer.setRenderTarget(rtCena); renderer.clear(); renderer.render(scene, camera);
    quad.material = mSoma; mSoma.uniforms.peso.value = 1 / SUB;
    renderer.setRenderTarget(rtSoma); renderer.render(cenaQuad, camQuad);
  }
  camera.clearViewOffset(); /* passe final → canvas; depois texto 2D por cima */
}
```
Variações úteis:
- **Contagem adaptativa** pelo movimento projetado de âncoras (8 a 72 amostras): `poste-de-placas/src/main.js:752-776` (`samplesFor(t)`); por trecho rápido: `relogio-mundos/src/main.js:268-269` (`subFor`); por janelas `FAST`: `adesivos-no-setup/src/main.js:407-419`.
- Pós **dentro** do laço (DOF/bloom por subquadro antes de somar): `restaurante-miniatura/src/post.js:150-160` (`addSubframe`), `tenis-infinito/src/main.js:714-735`, `labirinto-do-robo/src/main.js:836-853` (o composer inteiro roda por subquadro).
- Dois tempos (subquadro × base): `icone-das-ias/src/main.js:430,485` (`frame(ts, t)` — a onda de cor usa o meio do quadro para a borda não borrar) e `adesivos-no-setup/src/main.js:364`.
- Proteção contra NaN/negativo antes de somar: `tenis-infinito/src/main.js:661-664`.
- Evitar: soma em **canvas 2D de 8 bits** com `globalAlpha = 1/(k+1)` (`adesivos-no-setup/src/main.js:408-419`) — média em sRGB e quantizada.

---


## getTotalLength gotchas
*Source: `playlikeboy` | signal=12.7*

```js
const path = document.querySelector("#sig");
const len = path.getTotalLength();           // returns user units of the path geometry
path.style.strokeDasharray = len;
path.style.strokeDashoffset = len;
requestAnimationFrame(() => {                 // next frame so the transition has a start value
  path.style.transition = "stroke-dashoffset 1.6s ease";
  path.style.strokeDashoffset = "0";
});
```

- `getTotalLength()` measures the path's own coordinate system, ignoring CSS transforms/scaling — which is what you want for dasharray.
- It only works on geometry elements (`path, line, polyline, polygon, circle, ellipse, rect`). For `<text>` draw-on you must convert text to paths first.
- Rounding: browsers can clip the last sub-pixel; pad slightly (`len + 1`) if the end never fully closes.
- Compound paths (multiple `M` subpaths in one `d`) draw all subpaths simultaneously. Split into separate `<path>`s with staggered `animation-delay` for sequential drawing.

---


## 5. Rules learned the hard way
*Source: `codepawl` | signal=12.6*

- The photo governs what it sees. Generated views fill in only where it does not; their depth is never used (it
  disagrees by centimetres) and their normals are never averaged over the photo's (that flattens features).
- Rotate each generated view's normals once as a whole (under 8°) before using them, or creases appear where the
  dominant view changes.
- Never blur normal targets; let stage stiffness limit detail. Where no view is sure, keep the current normal.
- Solving against raw marching-cubes facets makes staircases; displacing the smoothed copy shaves curves.
- Keep the distance field exact (exact triangle distances in a band, a distance transform beyond). Offsets, blends
  and mirrored fields turn into voxel staircases and moire rings.
- Closing fills the gaps you want open: use opening for webs, a silhouette cut for gaps.
- Cut with generated outlines only inside a chosen region; they disagree by pixels and shred fingers.
- A region that keeps failing needs a new view that looks into it (`-30:25` for armpits, `0:-20` under a chin),
  not more smoothing.
- Record every step; a fix is a new step, never an edit. That record is also the timelapse.

---


## Motion habits
*Source: `cth9191` | signal=12.5*

- On 1s (`ones: true`): motion is smooth; nothing boils. Held frames are truly still apart from tiny idle life (the hero's bob, a lamp toggling once a second, steam, a leaf sway).
- Every move settles on a spring: `spring(t, t0, { k, damp })` (closed form, no state). Things **drop in** (plates, props: `1 - spring` times a height), **rise** (keys in a diagonal wave, `(i + j) * 0.028` s apart), **open** (a lid on its hinge), **slide** (a blade out of a rack, k 55, damp 0.72). `kick()` for squash and antenna sway.
- Stagger reveals along the iso diagonal; never all at once.
- Camera: still, or a slow push of a few percent (z ≤ 1.05). No shake, no zoom bumps.
- Morphs: the renderer's shape morph works on 2D outlines; give it a face outline (`facePts`) on both sides so the morphing shape lies in the same plane in both eras.

---


## Immediate built-in thumbnails and cached image loading (2026-10-13)
*Source: `mografy` | signal=12.2*

- All sixteen components ship 480px PNG previews under `packages/server/thumbnails/`, generated from real Chromium scenes by `pnpm thumbnails:generate`. Initialization seeds missing previews of unchanged components in the Project write queue using `atomicWrite`. Fingerprints cover scene modules, assets, seed, params, fonts and audio; customized or invalid components are preserved, along with existing captures.
- Component initialization is reused within the process. Project list and image requests share a one-second catalog cache, invalidated by project switches and scene/settings/thumbnail changes. Versioned image URLs use immutable private caching and content ETags; stale-version URLs use revalidation. Image decoding is asynchronous.
- Live thumbnail capture uses a 300ms debounce instead of 1200ms, directly resizing the rendered Canvas without full-resolution pixel readback. Source/version guards still reject superseded captures before atomically publishing the image and notifying the player.
- A fresh local library showed all sixteen previews without opening the other components: first list including scaffolding took 1.55 seconds, and the next list took 3ms in one local measurement. Desktop visual review found no thumbnail placeholders. Pixel checks match the independently resized raw PNG and verify random seeking; regression coverage verifies first-launch previews, custom/invalid-project preservation, ETags, stale URLs and live updates.
- `pnpm check` passed 56 tests and `pnpm test:browser` passed 17 checks with real Chromium and FFmpeg using `--config.verifyDepsBeforeRun=false`. The final invalid-component safeguard also passed the Server build and all eight Server tests.

---


## v2 返修（审片：整屏每 7–8 帧笔触重洗，帧差 18）
*Source: `Azure12355` | signal=12.1*

- 笔触位置全部固定：`boil: 0`。**光固定种子不够**：P.strokes 的随机数是一条顺序流，palette 返回 null 时 jitter 会多吃 3 个数；而返回不返回 null 取决于底稿颜色，罂粟一摇、盆栽一摆，后面所有格子的笔就整体重洗。`stable(palette)` 包装成每格只吃 1 个数、永不返回 null。
- 角色笔触不用 alphaMask（端杯一动跳过的格子就变，整层重洗），改成自写循环：每格随机数用 `U.hash(i,j)`。顺带每帧从 115ms 降回 72ms。
- 「活」改由局部运动承担：光斑漂移 ±44px、明灭频率 5–11；罂粟摆幅加到 10+；云横走 45px/s；窗帘和盆栽摆动；窗外花草的笔按风向 ±0.22rad 转角；猫甩尾（×2.2）、扭头（look）。
- 静止段帧差（480×270，屏蔽计数器，去掉段尾转场帧）：v1 均值 4.14、峰值 20.5，是频闪；v2 均值 0.57、峰值 1.9。原片 0.77。

---


## Pixelate out and in on the beat
*Source: `VisualxIntelligence` | signal=11.8*

`dv-pixelate-beat` · accent · energy high · launch, feature, sting · primitive: Pixelate

The outgoing frame turns into a mosaic whose blocks grow from 6 to 160 px (42 % of the change in the last frame), cut, and the incoming frame starts coarse and resolves. **When:** A downbeat cut; image or AI products. **Avoid:** More than once per act.

- **Anatomy:** Log-scale block growth, soft block edges, cut on the downbeat.
- **Timing:** Out 8 f, in 11 f (about 0.3 s).
- **Sound:** The cut 13 ms before the downbeat; an orchestral stab.
- **Build:** `<Pixelate cut out in>`.

---


## Line and geometry
*Source: `cth9191` | signal=11.6*

- Hairlines are **constant on screen**: `hair(color)` divides the width by the current transform's scale, so a camera push never thickens a line. Round joins and caps. No wobble, no boil.
- Every edge lies on an iso axis (x, y or z) unless something is rotating (a lid on its hinge, a leaf).
- A solid is a rounded rectangle extruded along an axis (`isoSlab`): white silhouette fill, silhouette stroke, the front cap's outline, and **one** extrusion line at the corner nearest the viewer (`inner` when the corner is rounded, `edge` when sharp).
- Hidden lines by painter's order: back to front (smaller x + y first; lower z first in a stack; a thing pulled forward is still drawn in its stack slot, and whatever rides on it is drawn last).
- Type: sans for captions (`"Segoe UI", "Helvetica Neue", Arial, sans-serif`, 46px, centred at `CX`, a 44px rule above), mono for tags and labels (`Consolas, Menlo, "DejaVu Sans Mono", monospace`). Labels on objects are set into the face (`isoText` skews the glyphs into the plane).

---


## Shake
*Source: `alexgreensh` | signal=11.2*

`shake({ from, to, amp, seed, freq, rot, attack })` registers an impact or a handheld stretch:

- **amp in SCREEN pixels**, so the shake reads the same at any dolly or lens; **rot** in radians at full
  strength, about the frame's centre. A small rotation is what actually sells handheld.
- The envelope is an **attack ramp** (default 2 frames) into a **squared decay**: full strength
  at the hit, gone a beat later. An impact rings down; it does not stop mid-air.
- The motion is **low-frequency gradient noise**, seeded, never white noise per frame. Static
  per frame reads as a faulty projector; smooth noise reads as mass. `freq` is cycles per frame
  (default 0.35, about 10 Hz at 30 fps; drop it for a heavier camera).
- Shake is folded into `shaken(f)`, which `begin` and `toScreen` read, so the drawn world and
  any projected overlay shake together. `at(f)` stays clean for driving things that must not
  shake (the score, a cue grid).

---


## The contract: a frame is a fact, given its input log
*Source: `alexgreensh` | signal=11.1*

```
draw(ctx, tick, env, stateAt(tick, log, piece.input))
```

Nothing else in the contract moves. The art stays pure: a `Piece` never sees a clock, an event or the
DOM. It gets a 60 Hz tick and an `InputState`, and paints the whole frame. The host
(`hosts/interactive.ts`) owns time and the DOM, and turns the person into an append-only `InputLog`.
`stateAt` (`canvas-core/input.ts`) is a pure fold of that log, checkpointed every 60 ticks. The same
log replayed in any page, in any order, cold or warm, draws the same pixels, and `tools/replay.mjs`
proves it for every emitted page.

| Question | Answer |
|---|---|
| Two events in one tick? | They apply in log order. Ticks never decrease; the reducer throws if they do. |
| Can a drawn frame change later? | No. An event is stamped after every tick already drawn: `max(lastDrawn + 1, clock)`. |
| Initial configuration? | It is in the log at tick 0, before anything is drawn: target rectangles, scroll, reduced motion, state and device scale. |
| Resize, DPR? | Log coordinates are in the piece's logical space, so a resize logs new `rect`s and a `view` (the device scale), and changes no state. The host re-bakes at the new scale in the background and swaps on a frame boundary. |
| Interrupted motion? | Springs are closed form, critically damped by default; `zeta: 0.8` to `0.9` lands with one faint overshoot, the weight of a real part. A target is a pure function of the discrete state, which only changes at events. Position and velocity carry across an interruption into a new exact segment. |
| One-shot reactions? | Fixed-length clips restarted by each trigger (`clip(s, "click:start", 72)`), with randomness seeded from the log (`reactionSeed`). |
| Keyboard? | Keyboard focus counts as hover (`attention` is the more recent of the two), and Enter or Space is a click. Every hover reaction has a focus equivalent. |
| Touch? | A tap logs its position. A lifted finger logs `exit` and `leave`, so nothing stays hovered. |
| Typing? | Only the length and caret position are logged, never the text. A log holds no personal data. |
| Reduced motion? | It is in the log. The untouched piece is still, reactions are short expression crossfades, and a scroll piece shows its finished picture. |

---


## Broadcast (deliver to the broadcaster's exact spec sheet)
*Source: `playlikeboy` | signal=11.1*

| Field | Typical HD value |
|---|---|
| Ratio | 16:9 |
| Pixels | 1920×1080 |
| Frame rate | 25 (PAL) / 29.97 (NTSC) — match region |
| Codec | ProRes 422 HQ (common); some require XDCAM/IMX |
| Scan | Progressive or interlaced per spec |
| Loudness | EBU R128 (-23 LUFS) / ATSC A/85 (-24 LKFS) |
| Safe areas | Title-safe 90%, action-safe 93% |
| Extras | Slate, bars & tone, textless version often required |

Always request and follow the broadcaster's delivery spec PDF; never assume.

---
