# direction-qa — Hooks And Scripts

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1711` domain files across `132` repos).

## 8. The text animations: TypeLine, Words, Chain, Oversize
*Source: `VisualxIntelligence` | signal=45.0*

Text animation is the main event of a cinetic film: every line of the script arrives its own way, and no two lines
share an animation. `pick.py` draws one per line (its line track, `--lines`); build each one with a preset, a type
device (§9) or the line system below.

**Two entries: crisp for hero lines, calm for body lines.** When no device is the idea, a line still never appears
in place: its words move while they resolve.

| Entry | What each word does | Use it for |
|---|---|---|
| `crisp` | starts 7 f after the last (6-8 f at 60 fps), fades, rises 0.32 em and sharpens from an 8 px blur (at 1080p) on `E.out` over 26 f: the rise runs on after the word reads | hero lines: the hook, the claim, the promise, a statement |
| `calm` | the calm pace's canonical reveal (28 f on `E.snapOut`, a third of the line box of rise over 22 f on `M.rise`, 11 f apart on the reading cadence, no blur), in a crisp film too | body lines: what it is, how it works, a caption read at speaking pace |

Both are `TypeLine` presets (`preset: 'crisp'`, `'calm'`) and `<Words>` props (`{...crispWords(film)}`,
`{...calmWords(film)}`), so a `Chain` or `Words` line takes the same entry. They are defaults, not devices: they may
repeat across lines, while the devices below stay one per line. **An end card never fades in letter by letter**: its
name and tagline arrive as words or as one piece (`END_CARD_PRESETS`; `endCardPreset(p)` turns a letter-unit preset into
`crisp`), and the name is read whole the first frame it is legible.

**The presets** (`fx/TypePresets`): the two entries and twenty-three one-line animations behind one spec and one renderer. `<TypeLine
spec={{ preset, text, at, out, exit }} frame size>` draws a line from the real font's prefix widths (kerning holds,
every glyph its own transform); `typeLineState()` is the pure state for one frame, `typeLineFrames()` its `resolved`
frame and ticks, `declares()` its stepped runs and seams. `key` picks the keyword (the last word by default), `words`
the values a wheel rolls through, `from` the word an erode replaces, `lead` the words a landing lands together,
`scaleFrom` the scale a landing or a flight starts at, `dot` adds a square full stop in the accent, `pace` stretches
every length of a preset at once.

**A hero line takes a confident preset** (`HERO_PRESETS`: crisp, mask, land, fly, snap, room, glide, fall, open, build,
punch): every word is near-solid ink within a few frames and moves while it lands, and colour, not opacity, marks the
newest word. The soft ones (`SOFT_PRESETS`: typeFocus; `SOFT_EXITS`: blur) read blurred or half-faded for a stretch: a
body line or a product moment at most, never a hero line (`heroPreset(p)` turns them into `crisp`). A write-on behind a
wide soft ramp (the accent fading into the ground ahead of the ink) is fade soup: use `develop` (a crisp 1.1 em edge,
the letters behind it at full strength) or `mask`. `snap` and `room` each spend the film's one declared snap.

| Preset | What the line does | Use it for |
|---|---|---|
| `mask` | each word rises out of a mask on its baseline: a near-linear head that stops dead (8 f), darkening from the mute to the ink; words 8 f apart, the last 2.5x slower | a hero line read at speaking pace; a line over a busy picture |
| `land` | the line cuts in oversized (x1.7) and lands in 34 f, a slight defocus clearing as it lands; with `lead` the first words land and the rest append 12 f apart while the line re-centres; given an accent, it lands in it and cools to ink | the claim, the payoff, the first word of a story |
| `fly` | each word flies in from the lens at x5 and soft and lands touching the last in 14 f; then the spaces open and the accent cools left to right | an opening line, a promise, a line that should feel close |
| `snap` | the words read small; the last word lands with one declared frame of x2.2 on the whole line, a short defocus and a settle | the payoff word, a number |
| `room` | the held words creep, then make room in one declared frame (two thirds of the way), and the last word cuts on in the gap | the word that turns the sentence |
| `glide` | the whole line arrives sliding and slows into a drift while its words resolve left to right, 3.5 f apart | a line that rides a cut at speed or a camera move |
| `fall` | each word drops a short way into place from above, from the mute to the ink, 9 f apart; the last word lands in the accent | a line over a deep, dark product world |
| `develop` | colour fronts run throug

*(truncated for brevity)*

---


## 5.2 `world.ts` changes (file and lines as of this study)
*Source: `paullabs` | signal=43.2*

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


## 6.5 Fog and sky (`world.ts` + the `LIGHTS` table)
*Source: `fahniazz` | signal=42.6*

**LIGHTS table.**

```ts
// LIGHTS (where top / hor / fog live)
day:    { /* … */ top: "#4284d3", hor: "#c9cdee", skyCurve: [0.0, 0.5, 0.6],  fog: "#b0c0e8", fogNear: 25, fogFar: 420 },
golden: { /* … */ top: "#443876", hor: "#ffd08a", skyCurve: [0.05, 0.6, 1.0], fog: "#f4c68c", fogNear: 20, fogFar: 360 },
```

**Sky shader** (constructor; `h` = sin(elevation)).

```ts
uniforms: { top: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, curve: { value: new THREE.Vector3(0, 0.5, 0.6) } },
fragmentShader: `uniform vec3 top; uniform vec3 hor; uniform vec3 curve; varying vec3 vP;
  void main(){ float h = clamp(vP.y, 0.0, 1.0);
    float k = pow(clamp((h - curve.x) / (curve.y - curve.x), 0.0, 1.0), curve.z);
    gl_FragColor = vec4(mix(hor, top, k), 1.0); }`,
```

**`update()`.**

```ts
this.skyMat.uniforms.curve.value.set(...L.skyCurve);
this.fog.color.set(L.fog); this.fog.near = L.fogNear; this.fog.far = L.fogFar;
```

**Check of the sky values.**
- Day: at 4° elevation the sky is #a0b7e6, and at 20° it is #5e93d9. Both match the reference.
- Golden: it stays #ffd08a up to 3°, and is #9c807f at 20° (reference #9a7e7f).
- NEUTRAL tone mapping compresses linear values above 0.76, so check one still per light.

**What the new fog does.**

| Distance | Fog amount |
|---|---|
| Soldiers (≤ 15 m) | 0 |
| Far tower (~57 m) | 0.08 |
| Far-bank riverfront (70 m) | 0.11 |
| Back rows (100-140 m) | 0.19-0.29 |
| Main street (180 m) | 0.39 |
| Aerial shots of the town (250 m) | 0.57 |

**Fog-tinted ink (`ink.ts`, coordinate with the ink report).** The reference lifts far ink by about 15%. Add `fogColor`, `fogNear` and `fogFar` uniforms and replace `ink` in the final mix:

```glsl
float fogK = clamp((dist - fogNear) / (fogFar - fogNear), 0.0, 1.0);
vec3 inkC = mix(ink, fogColor, fogK * 0.6);
outputColor = vec4(mix(inputColor.rgb, inkC, k), inputColor.a);
```

Also raise `farFade` to about 600, so far outlines haze out instead of vanishing at 260 m.

---


## 5. Easing and duration — or a spring
*Source: `VisualxIntelligence` | signal=39.3*

**Easing**, in decision order:

| Situation | Easing |
| --- | --- |
| Entering or exiting | `ease-out` |
| Moving / morphing on screen | `ease-in-out` |
| Hover / color change | `ease` |
| Constant motion (marquee, progress) | `linear` |
| Default | `ease-out` |

**Never `ease-in` on UI.** It starts slow, delaying the exact moment the user is watching. `ease-out` at 200ms *feels* faster than `ease-in` at 200ms.

Built-in CSS easings are too weak. Use these:

```css
--ease-out: cubic-bezier(0.23, 1, 0.32, 1);        /* strong ease-out for UI */
--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);    /* strong ease-in-out for on-screen movement */
--ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);     /* iOS-like drawer curve (Ionic) */
```

Need a curve that isn't here? Take it from [easing.dev](https://easing.dev/) or [easings.co](https://easings.co/). Don't hand-roll one.

**Duration:**

| Element | Duration |
| --- | --- |
| Button press feedback | 100–160ms |
| Tooltips, small popovers | 125–200ms |
| Dropdowns, selects | 150–250ms |
| Modals, drawers | 200–500ms |
| Marketing / explanatory | Can be longer |

**UI animations stay under 300ms. Modals, drawers, sheets, and toasts are the documented exceptions.** A 180ms dropdown feels more responsive than a 400ms one.

**Reach for a spring instead** when the motion is drag with momentum, an element that should feel alive, a gesture the user can interrupt or reverse, or decorative mouse-tracking:

```js
{ type: "spring", duration: 0.5, bounce: 0.2 }        // Apple-style — easier to reason about
{ type: "spring", mass: 1, stiffness: 100, damping: 10 }  // traditional physics — more control
```

Keep bounce at 0.1–0.3, and avoid bounce in most UI — reserve it for drag-to-dismiss and playful interactions.

---


## Actions
*Source: `frankhart2018` | signal=38.1*

There are 9 action types that animate entities over time. All actions follow the
pattern:

```
<entity> <action> <arguments> [over <duration>] [<easing>]
```

#### enters

Moves an entity onto screen from the specified direction.

```
<entity> enters <direction> [over <duration>] [<easing>]
```

```
detective enters left over 2s ease-out
```

#### exits

Moves an entity off screen in the specified direction.

```
<entity> exits <direction> [over <duration>] [<easing>]
```

```
informant exits right over 1.5s ease-in
```

#### moves-to

Moves an entity to a new position.

```
<entity> moves-to <position> over <duration> [<easing>]
```

```
detective moves-to center over 2s ease-in-out
detective moves-to (0.6, 0.5) over 1s linear
```

#### pose

Changes the entity's pose. The transition between the current pose and the new
pose is interpolated smoothly.

```
<entity> pose "<pose-name>"
```

```
detective pose "thinking"
informant pose "drinking"
```

#### shows

Makes a hidden entity visible, with an optional fade-in.

```
<entity> shows [over <duration>] [<easing>]
```

```
briefcase shows over 0.5s ease-out
```

#### hides

Makes an entity invisible, with an optional fade-out.

```
<entity> hides [over <duration>] [<easing>]
```

```
briefcase hides over 0.3s ease-in
```

#### scales

Changes the scale of an entity (1.0 = default size).

```
<entity> scales <number> [over <duration>] [<easing>]
```

```
briefcase scales 1.5 over 0.5s ease-out
```

#### rotates

Rotates an entity by the specified number of degrees.

```
<entity> rotates <number> [over <duration>] [<easing>]
```

```
briefcase rotates 45 over 1s ease-in-out
```

#### fades-to

Changes the opacity of an entity (0.0 = fully transparent, 1.0 = fully opaque).

```
<entity> fades-to <number> [over <duration>] [<easing>]
```

```
informant fades-to 0.3 over 2s ease-out
```

---


## Gate commands
*Source: `codepawl` | signal=36.3*

Run from the `use-3d-software` skill folder; each writes `<out>/report.md` and exits 0 (pass), 1 (a gate failed)
or 2 (tool error). Set `BLENDER` to pick a version and `MESH_PREP_GPU_WRAPPER` to queue renders.

```
uv run --no-project python scripts/mesh_prep.py gate retopo  low.blend --high high.glb --deforms --budget 20000
uv run --no-project python scripts/mesh_prep.py gate uv      low.glb --texture-size 2048 --padding 8 --texel-density 1024
uv run --no-project python scripts/mesh_prep.py gate bake    low.blend --high high.glb
uv run --no-project python scripts/mesh_prep.py gate texture low.blend --channels "Base Color,Normal,Roughness"
uv run --no-project python scripts/mesh_prep.py gate rig     character.blend
```

| Gate | Fails when |
|---|---|
| retopo | no `--high` given; Hausdorff or silhouette off the high (profile limits; a failing max also prints p99 and a contact-crease note when one spot causes it); n-gons; more non-manifold edges than the high; loose geometry; with `--deforms` quad share under 0.9 or poles over 3%; over `--budget` |
| uv | missing UVs; overlap over 0.1% (bake mode); more than 10% of area outside 0.5x..2x median density (bake mode); flipped faces over 1%; stretch over 10%; any island pair closer than the padding; median off the target by 25% |
| bake | no normal map; low faces with no high surface in reach; ray distance under gap p99 or over 10% of size; normal texels pointing inward or off unit length; normal map not Non-Color; Hausdorff, silhouette or normal-angle limits of the profile; bake not improving shading |
| texture | a required channel missing; a map not a power of two or over the budget; a colour map not sRGB or a data map not Non-Color |
| rig | no armature or skin; unweighted, over-4-influence or unnormalised vertices; a 70 degree elbow, knee or spine bend that collapses over 2% of faces or moves a vertex that lies far from every bone it turns (stray weight) |

`--uv-mode atlas` lets low-poly atlases stack and mirror. `--no-render` skips the bake renders for a quick
measurement, never for sign-off. `tests/test_asset_gates.sh` builds a good and a known-bad fixture per gate and
checks each gate passes one and fails the other; run it after changing any gate.

---


## Studio finish: made by a studio, not generated
*Source: `Neelshah1810` | signal=34.7*

Generated films share a look that viewers feel even when they can't name it:
- every element fades up 24 px on the same ease;
- everything is centred, and every scene lasts the same time;
- the copy fits any brand, the palette is default SaaS blue, and the music is a loop under a slideshow.

Hold every film to these rules. They sit under the user's brand and the dials, and above your own habits.

**Concept and specifics**
- **Own one idea.** Write the concept in one sentence that only this brand could say. "Saves you time" belongs to everyone. "Invoices that chase themselves" belongs to one product.
- **Be specific.** Use real-feeling nouns, names, times and amounts: "Harbor Dental · invoice 0417 · $1,240 · 3 days late", not "Client · Invoice · Amount".
  - Prefer odd, plausible numbers (47, 1,240, 3.8) over round ones (50, 1,000, 4.0).
  - Sample data is fictional but lived-in, and consistent from scene to scene.
- **Write like a person.** Keep copy short, concrete and a little surprising. Delete any line that would fit any brand.
  - Never use: "Introducing", "Elevate", "Unleash", "Empower", "Unlock", "Seamless", "Effortless", "Revolutionize", "Supercharge", "Game-changer", "Next-gen", "In a world where", "The future of", or "AI-powered" as filler.
  - Also avoid adjective triads ("Fast. Simple. Powerful."), rhyming slogans, and more than one rhetorical question per film.

**Rhythm and editing**
- **Vary shot lengths** (long, short, short, long), never every scene at the same 2 bars. Give the film one **breath** (a 2–4 s hold) and one **burst** (3–4 cuts or builds on consecutive beats).
- **Cut on action.** Start the incoming element's move 2–4 frames *before* the cut, so the first frame after it is already in motion. One frame of empty colour after a cut reads as a hiccup, and `verify.py check` flags any frame that is a single flat colour.
- **Design frame 0.** It is the thumbnail on social and the first impression on autoplay. Put the hook on it, never an empty background. The one exception is a deliberate fade from black of at most 0.5 s in a Premium or brand film.
- **Make every paused frame a poster.** Pause anywhere and the frame should be composed, not caught mid-mess. Read the contact sheets with that eye.
- **Give scenes continuity.** Link each scene to the next: a shape becomes the next background, a line keeps travelling, a colour floods the frame, or a word stays while the scene changes around it. Crossfades are the last resort.

**Composition**
- **Use the grid asymmetrically.** Most frames align left on the margin with deliberate negative space. Centre only lockups and end cards.
- **Give each frame one dominant element**, at least 3× the size of the next.
- **Crop with intent.** Type or UI running off the frame edge says "this is bigger than the screen". Accidental near-misses (a line 6 px from the edge) say "mistake".
- **Build depth from overlap and scale**, never from drop shadows, glows or blur.

**Type**
- **Always embed the fonts** (`fonts.py`). A system fallback looks like a default and changes from machine to machine. `verify.py` checks it.
- **Set real typography:**
  - Curly quotes and apostrophes (’ “ ”).
  - En dashes for ranges (9–5) and × for dimensions.
  - Non-breaking spaces in "10 km" and "4 min".
  - Tabular figures for every number that changes.
- **Choose a face for a reason:** a grotesk for engineering, a high-contrast serif for luxury, a humanist sans for care. Inter is a fine UI face but a weak default display face. With no brand font, pick a display face with character.
- **Hang the punctuation.** Put a negative `text-indent` (about −0.42 em) on a quote block, so the opening “ sits outside the text edge. The starter's word masks reset `text-indent`, so the words stay intact.
- **Check special glyphs.** `fonts.py` embeds the `latin` subset, which has no arrows (→) or ticks (✓). Draw those as SVG, or the browser silently uses a system font for them. `verify.py` lists any character outside the embedded subset.
- **Track by size and break by meaning:**
  - Big display type gets tight tracking (−1 to −3%). Small caps get open tracking (+6 to +14%).
  - Break lines by meaning, not by width.

**Colour**
- **Derive the palette** from the brand or the concept, never from a default.
- **Tint the neutrals:** warm paper `#f4f1ea` and ink `#15130f` instead of pure white and black.
- **Use one accent sparingly**, so it means something every time it appears.

**Motion**
- **Give each role i

*(truncated for brevity)*

---


## Appendix: full `recipe/ink.ts` (drop-in replacement for `src/videos/bridge/ink.ts`)
*Source: `paullabs` | signal=34.3*

```ts
// Ink outlines for the 3D world, matched to the reference measurements (reports/outlines.md).
// Drop-in replacement for src/videos/bridge/ink.ts (postprocessing 6.37.2 + three 0.175).
//
// How it works
//  1. Re-render the WORLD ONLY (camera layer 0) into a non-MSAA target: view-space normal (rgb), coverage (a) and
//     a depth texture. Character billboards, effect cards, sky, clouds and smoke live on layer NOINK, so they never
//     get rectangle outlines and never cut holes into the world's lines.
//  2. Edge mask (full resolution), pixel steps 1..6 along x, y and both diagonals:
//       depth  - signed 2nd difference of 1/z (exactly 0 on any plane, so no grazing-angle false lines) -> only the
//                NEAR side of a depth jump is inked, as a band `width` px wide (silhouettes vs sky, object vs object,
//                thin ropes become solid lines like the reference);
//       crease - normal angle > ~50 deg to a neighbour at the same depth, two-sided band ~0.64*width px wide,
//                concave folds (object meets ground, inner corners) at 0.7 strength;
//       coverage is continuous in the width (no width popping when the camera moves), width shrinks a little with
//       distance (3.4 px at 6 m -> 2.2 px at 90 m, log-distance), opacity to 0.75, fades out by 450 m;
//       no ink where the main depth buffer has something nearer than the world (characters / cards in front).
//  3. Composite: 3x3 tent-filtered mask (anti-aliasing), near-black ink blended in display gamma (like Canvas2D),
//     written back into the input buffer (colour only; the composer's depth texture stays intact).
//     This is a Pass (not an Effect), so R3F's <EffectComposer> keeps it as its own pass BEFORE the merged
//     DOF + Bloom + ToneMapping EffectPass: the depth of field then blurs the lines together with the background.
// Verified in a toy scene with this exact stack (MSAA 4, HalfFloat, DOF/Bloom/Neutral): compiles, no GL errors,
// measured EW 3.7 / 3.2 / 2.6 / 1.5 / 1.1 px at 3 / 12 / 25 / 90 / 200 m (silhouettes) and 2.3 -> 0.9 px (creases).
import * as THREE from "three";
import { Pass } from "postprocessing";

/** Layer for things that must never be outlined (camera-facing sprites, sky, clouds, smoke). */
export const NOINK = 3;

export type InkOptions = {
  color?: THREE.ColorRepresentation; // sRGB hex of the ink
  strength?: number; // max opacity
  widthNear?: number; // silhouette / depth-jump line width in px at distNear (1080x1920 output)
  widthFar?: number; // ... at distFar
  distNear?: number; // m
  distFar?: number; // m
  creaseScale?: number; // crease line width / silhouette line width
  depthLo?: number; // relative depth jump (1 - z_near / z_far) where lines start
  depthHi?: number; // ... where they are full strength
  angleLo?: number; // crease angle (deg) where lines start
  angleHi?: number; // ... where they are full strength
  concaveGain?: number; // strength of concave folds (object meets ground, inner corners)
  farOpacity?: number; // opacity multiplier reached at distFar
  fadeNear?: number; // m: start of the far fade-out
  fadeFar?: number; // m: lines gone
};

const DEF: Required<InkOptions> = {
  color: "#0b0a0c", strength: 1.0,
  widthNear: 3.4, widthFar: 2.2, distNear: 6, distFar: 90, creaseScale: 0.64,
  depthLo: 0.02, depthHi: 0.05, angleLo: 50, angleHi: 65, concaveGain: 0.7,
  farOpacity: 0.75, fadeNear: 150, fadeFar: 450,
};

const FS_VERT = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

// world-only normal pass (scene.overrideMaterial); works for Mesh and InstancedMesh. Cut-out materials
// (map + alphaTest, e.g. the sign board, the church clock) keep their shape: see onBeforeRender in the constructor.
const NORMAL_VERT = /* glsl */ `
#include <common>
uniform mat3 cutUv;
varying vec3 vN;
varying vec3 vV;
varying vec2 vCut;
void main() {
  #include <beginnormal_vertex>
  #include <defaultnormal_vertex>
  vN = transformedNormal;
  vCut = (cutUv * vec3(uv, 1.0)).xy;
  #include <begin_vertex>
  #include <project_vertex>
  vV = mvPosition.xyz;
}`;
const NORMAL_FRAG = /* glsl */ `
uniform sampler2D tCut;
uniform float cut;
varying vec3 vN;
varying vec3 vV;
varying vec2 vCut;
void main() {
  if (cut > 0.0 && texture2D(tCut, vCut).a < cut) discard;
  vec3 n;
  if (dot(vN, vN) < 1e-8) n = normalize(cross(dFdx(vV), dFdy(vV)));   // geometry without normals
  else n = normalize(vN) * (gl_FrontFacing ? 1.0

*(truncated for brevity)*

---


## Picture and edit, tied to the beats
*Source: `codewithsiddique-04` | signal=34.2*

Details and the setup-by-setup table are in `examples/dashcam.md`. The measured numbers and frames are in
`examples/dashcam/` (`profile.json`, `frames/`, `transitions/`). Framing, camera speed and must-have detail per setup
type are in `look/setup-types.md`.

- **A new camera setup on most sentence starts** (12 of 17), plus cuts on the action inside long sentences
  (impact, purchase). About 19 setups for 62 s.
- **Pace slows by act:** about 2.3 s per setup in act 1, one long 9 s move in act 2, 3 to 5 s per setup in act 3.
- **Hard cuts (about 7) only on jolts and punchlines:** the impact, the motive, a list topping itself, the purchase,
  the dialogue reply, a "But", the reveal.
- **In-world transitions (3) mark the big beats:** out of the hook (fly-through), the end of the first payoff
  (cash burst fills the frame), the start of the downfall (wiper wipe).
- **Dissolves (about 8)** on time or place jumps and through the calm final act.
  - Measured frame by frame they are **7 to 10 frames** (median 8), on an eased S-curve (about 9, 23, 43, 64, 81, 94%),
    and both shots keep moving while they mix.
  - Only the slow dissolve out of the reveal runs about 16 frames.
  - An earlier note said "6 to 26": those were the extremes, and building to them made the last video's dissolves
    10 to 17 frames.
- **Every shot moves except the device view.** The default is a push-in that zooms the picture 6 to 10% a second.
  The reference office push-in zooms about 6% a second. A 3% push already reads as a locked camera: the last video
  had 17 s like that, and `film.mjs check` now fails it (rule `slow-camera`).
- **Cuts are clean:** one frame changes the whole picture. Motion blur must never mix the two shots
  (`video_qa.py` fails a blended frame at a cut).
- **Act 3 has one hard cut only, on the reveal.**
- **Three colour acts:** bright midday for beats 1–4, dusk then night (most saturated) for 5–9, grey-blue rain for 10–12.
  - Colour the sky and the lights, not the whole frame: the road stays neutral asphalt at dusk.
  - Rain is streaks, not dots.
  - Measured colourfulness is about 103, 79 and 41 by act (`look/setup-types.md`, "Colour by act").
- **Home base:** a low wide on the schemer's house or driveway carries the payoff and greed beats (5 of 19 setups).
- **The reveal shot is the only locked-off camera**, and it shows the invention's own view (overlay, timestamp,
  readout that proves it).
- **About one prop gag per setup** (a PAID sign, a hospital bed on the lawn, a gift bow on a car bought to be
  crashed, a "days since injury" counter resetting). Plan them in the storyboard.
  - A gag prop stays in its own beat; only the story object (the thing the plot is about) travels between scenes.
  - Characters carry what a real person would bring for that errand (`story/rig-check.md`, "Real-life check").
- **A new character or location for every beat**; only the schemer appears in every act. About 8 characters, 2 with
  lip-sync.
- **Faces:** the schemer changes every 0.3 to 0.6 s (grit, smug, grin, fake pain, innocent, shocked; a sweat drop
  when he fakes and when he's caught). The quiet victim keeps one flat face throughout.
- **Captions:** 1 to 2 words, about 3 per second, always on screen, at about 70% of frame height.
- **Sound:** about -14 LUFS, loudness range about 2 LU, a continuous bed (never silent).

Evidence: 1 reference so far (dash cam). Raise a rule's count as more references agree.

---


## 9. Type devices
*Source: `VisualxIntelligence` | signal=33.4*

**Emphasis is quiet and one kind** (type emphasis and dimension (`devices/type-emphasis.md`, not included)). A film picks ONE
emphasis kind (by default the key words in the accent colour; else weight, scale, swell, outline or sweep) and puts it
on at most 60 % of its lines, on the key words the script names (`keys`, or *marks*: "Brook is a *water bottle*.");
the other lines are plain. `fx/TypeEmphasis` `filmEmphasis` deals it; `<TypeLine>` adds no device of its own. A box, a
marker bar, a pill, an underline or a knockout is never the film's kind: only its one declared signature, on one line
at most. Love is in the build and the size, not in a decoration on every line: one line, centred, on the film's one
voice (§8), big (a line alone at a 9.2 % cap, never under 7 %; the claim 11.2 %), whole or in two or three chunks and
read in 1.2 s at most. One-line statements are the norm (80 % of a film's statements
or more); a two-voice stack (a small lead line over big key words, `StatementLine stack`) at most once a film.
`copy-check.py` reads the marks and suggests a key word for a line without one. Stacks, planes in depth and type behind
the subject: `fx/TypeStack`, `fx/TypeDepth`, `fx/TypeBehind`.

Primitives that do one decisive thing to type each: `LineSnap`, `FocusWord`, `HueSweep`, `Letters`, `MaskRise`,
`Scramble`, `TypeOn`, plus `TypeFx`, `TypeFill`, `TypeMask`, `Knockout`, `Echoes`, `Streak`, `PenStroke` and
`Brackets` (the device book's type arrivals (`devices/type-arrivals.md`, not included), lines, layout and swaps (`devices/lines-layout-and-swaps.md`, not included)
and type exits (`devices/type-exits.md`, not included) families). **One text voice per film:** one entry (a preset of §8 or one of
these devices) for most of the film's lines (half of them or more; the word build with a re-centre is the house voice),
plus at most one contrasting entry per 30 s for the hero line (the last word's snap, a decode, a split round a
picture, a slot roll), chosen for what that line says. A new animation on every line reads as a template. Inside a
line, one device: a line wearing three tricks is a sampler.

- **Make room** (`LineSnap mode="room"`, `makeRoomState`): a held line answers a new word by making room in one frame.
  Creep 0.2-0.4 s (house 0.28 s, 17 % of the distance, speed rising), jump 60-75 % of the distance on one frame
  (house 67.5 %), tail 0.2-0.3 s; the new word cuts on in the open space. The jump frame is declared. In a chain:
  `recentre="room"`.
- **The last word snaps** (`LineSnap mode="snap"`, `scaleSnapState`): on the frame the last word lands, the whole line
  jumps larger in one frame (house ×2.2); the words already read settle about 31 px over 7 frames at 30 fps, a short
  defocus clears (peak 3.1 px, two fixed ladder copies), the new word fades in from 16 % over 5 frames. `origin:
  'right'` keeps the new word's end in place and pushes the read words out past the left edge: the payoff lands big
  and whole. In a chain: `snapLast`.
- **Focus in** (`FocusWord`, `focusState`): `mode="word"`: the word shows soft (house 4.6 px) and slides home from the
  side (55 px on `M.focusSlide` over 7 frames at 30 fps), sharp from the fourth frame. `mode="ui"`: the parts of a
  product string (split on `|`) focus in left to right at 0/+2/+5/+6/+10 frames, contrast snapping in at the end. In a
  chain: `focusIn`.
- **Hue sweep** (`HueSweep`, `sweepColor`): a keyword inks along a colour path: pale, then its colour turns, then it
  darkens through the accent to the ink; 9 frames a word at 30 fps, the right end of the word leading. The house
  default is one hue (the accent's), with the house lightness and chroma trajectories. A path across hues is reserved
  for a supplied brand's own colour stops (`path`); a spectral moment belongs to a spectral device instead
  (`references/lighting.md` §5). In a chain: `sweep`, `sweepOn`.
- **Clipped fills** (`fx/HueSweep`): `clipText(fill)` sets a gradient into the type with the box padded so g, p and y
  keep their descenders (`lint-film clip-text` warns on an unpadded clip); `bandFill()` runs an accent band through
  a giant word (ink | accent | ink, soft edges, the head leading; the cut may come before it finishes);
  `frontFill()` inks a line by a front moving in px, the colour ahead of it a function of the distance (an answer
  written right to left).
- **Letters** (`Letters`, `letterState`, `letterFrames`), for the one word that earns it (a wordmark, a product name,
  the payoff): `build` (the first letter grows from its baseline, the

*(truncated for brevity)*

---


## F. Motion and easing
*Source: `VisualxIntelligence` | signal=33.4*

- **F1 The default entrance.** Everything fades in, or enters with `y: 30, opacity: 0`. **Fix:** one reveal system per role, with physical entrances: a mask sweep, a birth from a gap, a morph.
- **F2 Uniform timing.** Every move 0.4–0.5 s on one out-curve. **Fix:** duration = 0.35 s + 1.35 ms per px (camera clamped to 0.6–2.4 s); the slowest move ≥ 3× the fastest; about 3 easing characters per film.
- **F3 Bounce everywhere.** Back-out, elastic, overshoot on every card, a "playful" pop on a badge (HB11). **Fix:** critical damping or an ease by default; 1–7% overshoot only on a true landing; ≤ 2 landing springs per film.
- **F4 Easing the wrong way.** Ease-in entrances, ease-out exits, expo-out fade-outs (a card at 55% in one frame), a statement that fades out on its own. **Fix:** entrances on arrive curves, exits on leave curves at speed, cut on their fastest frame; a short fade only inside a moving exit (`fade-exit`, `ease-family`).
- **F5 Half-sine punches.** A pulse on a hard window: velocity clunks at both ends and a peak 6–8 f after its sound. **Fix:** `hitPulse(t, 2, 5)` for every punch and tick.
- **F6 Linear zooms and walls.** Scale lerped linearly; a camera that stops dead (1.46 → 0.17 px/f in one frame). **Fix:** `lmix` for scale; `E.rest` for moves that end at rest.
- **F7 Stall, then lurch.** Two moves ease to rest, then the next starts at speed. **Fix:** overlap consecutive moves by ~20 f, or start the second on a zero-slope curve.
- **F8 Everything moving at once.** Idle bobbing, pulsing badges, an ambient zoom on every scene. **Fix:** one hero motion plus ≤ 2 supporting ones; stillness after motion is a tool.
- **F9 Batch landings.** 6–7 objects hitting on the same frame. **Fix:** stagger 0–3 f within the group, with the first object on the beat.
- **F10 Shape snaps.** The aspect ratio flips in the last 1–2 frames because one ease drove size and position. **Fix:** shape settles 6 f before position; land with a contact squash (1.08 / 0.9 → 1 over 8 f).
- **F11 Springs on type.** Words or letters arriving on an overshooting spring, a bounce or a slam on every line, letters rising one by one on copy. **Fix:** the canonical word reveal (`snapOut`, `Words`, `Chain`); emphasis from the transient accent, a hue sweep or an oversized landing; per-letter motion only inside a line's own text animation (`TypeLine`) or the one word that earns it (`lint-film.mjs` `text-spring`, `per-letter`).
- **F12 Fade-in words.** Words that fade up from nothing on a symmetric curve. **Fix:** a third of the word visible on its first frame, 90 % by about 0.25 s (`word-first-frame`, `arrival-front-load`).
- **F13 A metronome stagger.** Every gap identical. **Fix:** the reading cadence (gaps by word length), irregular UI staggers (variation ≥ 0.15), accelerating runs into a payoff (`stagger-shape`).
- **F14 Aimless motion.** A camera that floats and pans back and forth for no reason, cards bobbing or breathing while they are held, panels tilted diagonally at rest. **Fix:** the camera is still unless a shot declares a move that starts, travels and lands; held UI holds still; cards face the camera (`camera-wander`, `camera-float`, `idle-bob`, `card-tilt`). A hold may be still; only 2.5 s where nothing changes is dead (`dead-stretch`).
- **F15 Bounce as polish.** Overshoot on cards, chips and menus that merely arrive. **Fix:** one spring class per film, everything else critically damped (`spring-budget`).

---


## frost-sequence-camera-orbit
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Frost Sequence Camera Orbit</h1>
  <p>An orbiting camera follows an ice logo as it breaks apart, reforms into two text moments, and fades.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/blocks/frost-sequence-camera-orbit.json"
  compositionId="frost-sequence-camera-orbit"
  compositionSrc="compositions/frost-sequence-camera-orbit/frost-sequence-camera-orbit.html"
  title="Frost Sequence Camera Orbit"
  variables={[{"id":"headline1","type":"string","label":"First text (| = line break)","default":"Hard to|break.","maxLength":60},{"id":"headline2","type":"string","label":"Second text (| = line break)","default":"Easy to|remember.","maxLength":60},{"id":"logoUrl","type":"string","label":"Logo SVG asset path (upload in Assets, then paste path)","default":"assets/logo.svg","maxLength":200},{"id":"assemblyMode","type":"enum","label":"Assembly response","default":"hybrid","options":[{"value":"physical","label":"Physical attraction (100 = full strength)"},{"value":"directed","label":"Direct progress (100 = assembled)"},{"value":"hybrid","label":"Hybrid progress + physical flight"}]},{"id":"materialBaseColor","type":"color","label":"Base color","default":"#ffffff","materialSection":"Base","materialScope":"object"},{"id":"baseRoughness","type":"number","label":"Base roughness","default":0.31,"min":0,"max":0.5,"step":0.005,"materialSection":"Base","materialScope":"object"},{"id":"materialTransmission","type":"boolean","label":"Transmission","default":true,"materialSection":"Transmission","materialScope":"object","materialToggle":true,"materialRequires":[],"description":"Switch off to remove this feature without losing its settings."},{"id":"materialBacklight","type":"number","label":"Backlight through ice","default":0.27,"min":0,"max":2,"step":0.01,"materialSection":"Transmission","materialScope":"object"},{"id":"ior","type":"number","label":"Index of refraction","default":1.675,"min":1,"max":2,"step":0.005,"materialSection":"Transmission","materialScope":"object"},{"id":"thicknessScale","type":"number","label":"Thickness scale","default":2.04,"min":0.1,"max":3,"step":0.01,"materialSection":"Transmission","materialScope":"object"},{"id":"materialAbsorption","type":"boolean","label":"Absorption / tint","default":true,"materialSection":"Absorption / tint","materialScope":"object","materialToggle":true,"materialRequires":["materialTransmission"],"description":"Switch off to remove this feature without losing its settings."},{"id":"attenuationColor","type":"color","label":"Attenuation colour (white = no absorption, clear glass)","default":"#d5f4ff","materialSection":"Absorption / tint","materialScope":"object"},{"id":"attenuationDistance","type":"number","label":"Attenuation distance","default":6.54,"min":0.05,"max":12,"step":0.01,"materialSection":"Absorption / tint","materialScope":"object"},{"id":"materialDispersion","type":"boolean","label":"Dispersion","default":false,"materialSection":"Dispersion","materialScope":"object","materialToggle":true,"materialRequires":["materialTransmission"],"description":"Switch off to remove this feature without losing its settings."},{"id":"dispersion","type":"number","label":"Dispersion (0 = off; on/off reloads)","default":0.12,"min":0,"max":0.3,"step":0.005,"materialSection":"Dispersion","materialScope":"object"},{"id":"materialReflections","type":"boolean","label":"Reflections","default":true,"materialSection":"Reflections","materialScope":"object","materialToggle":true,"materialRequires":[],"description":"Switch off to remove this feature without losing its settings."},{"id":"envIntensity","type":"number","label":"Environment intensity","default":2.04,"min":0,"max":3,"step":0.01,"materialSection":"Reflections","materialScope":"object"},{"id":"specularIntensity","type":"number","label":"Specular intensity","default":1.44,"min":0,"max":2,"step":0.01,"materialSection":"Reflections","materialScope":"object"},{"id":"materialFrost","type":"boolean","label":"Frost","default":true,"materialSection":"Frost","materialScope":"object","materialToggle":true,"materialRequires":[],"description":"Switch off to remove this feature without losing its settings."},{"id":"materialInteriorFrost","type":"number","label":"Uniform frost","default":0,"min":0,"max":1,"step":0.01,"materialSection":"Frost","materialScope"

*(truncated for brevity)*

---
