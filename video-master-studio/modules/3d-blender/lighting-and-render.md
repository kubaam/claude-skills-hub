# 3d-blender — Lighting And Render

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `992` domain files across `61` repos).

## The pipeline (v2) with approval gates
*Source: `Harishisonline` | signal=44.5*

Gates cost the user a minute and save credits and an hour of render. Do not skip them unless the user said autopilot.

1. **Premise + script** (`videos/<slug>/script.txt`, `#` lines are notes). Follow `docs/STORY.md`: rule in the first
   sentence (7-12 words), 3-5 concrete examples (each a shot), underdog narrator with a planted flaw, escalation, twist,
   punchline callback. Words = length x format pace (~270 wpm: 90 s ~ 400 words, 120 s ~ 540). Run
   `$PY tools/hype_lint.py <slug>` (no FAIL; for in_this_world it delegates to `tools/intown_lint.py`) and `$PY tools/story.py check <slug>`. Optional `emphasis.txt` (one key word per line) for caption colours.
2. **GATE A: voice sample.** `$PY tools/eleven.py voices`, then
   `$PY tools/eleven.py sample "<first 30 words>" Voice1,Voice2,...` with the current recipe in `docs/VOICE_SPEC.md` (In this town: intown_v1 = Alex, eleven_multilingual_v2 --stability .55 --style 0 --speed 1.15).
   Send the clips with SendUserFile; wait for approval; put the chosen id in `config.json` (`voice_id`).
3. **GATE B: look-dev pack** (graphics + characters). Build `videos/<slug>_lookdev/shots.py` like `videos/ai_lookdev`
   (hero, villain/robot, key prop, wide set, insert, hideout/interior, crowd, face-off), render stills
   (`$PY tools/blend.py <slug>_lookdev still:<t> <shot>`), tile them into one contact sheet and show the user. Wait.
4. **GATE C: script** shown to the user (unless autopilot).
5. **Voice** (costs ~1 credit/char; turbo/flash models cost half). `$PY tools/eleven.py tts <slug>` (reads script.txt, uses
   `tts_speed` natural speed) **or** the ElevenLabs connector (`creative_generate_speech`, same voice/model) then save to
   `videos/<slug>/audio/raw.mp3`. Never paste keys in chat; the key lives in `.env`.
6. **Voice processing** (v2: no stacked stretching):
   ```
   $PY tools/voice_run.py --video <slug> --voice videos/<slug>/audio/raw.mp3     # speed 1.0, cuts silences, timestamps
   $PY tools/tighten.py <slug> --max-gap 0.45
   $PY tools/pacing.py <slug> [--format NAME]                                    # wpm 255-290 (format band), words/15s 62-75
   ```
   If wpm is low: tighten the script / regenerate flat takes; post atempo 1.08-1.15 per VOICE_SPEC. `retempo.py` refuses > 1.12.
7. **Sound effects**: pack in `sfx/` (aww boing bonk boom buzz buzzer cashier chat cheer click clink coin confetti crickets
   crowd ding door footsteps gasp glitch hammer jet kids_laugh meow paper pigeon place poof pop rimshot rise rocket rope
   sparkle splat stomp teleport thud whoosh wind window zombie alarm). New sounds: connector `creative_generate_in_flow`
   (node_type `sfx`) or `$PY tools/eleven.py sfx <name> "<prompt>"` then `tools/sfxprep.py`, add `lead`/`gain` to
   `sfx/pack.json`; or synthesise with numpy (the `buzz` is synthesised).
8. **Shots** (`videos/<slug>/shots.py`):
   ```python
   from shotkit import *
   from rbx import story
   from rbx.story import *
   V = Video(__file__); story.bind(V); V.look = "ref_matte"  # format look (FORMATS.json); never a cine_* master
   @S(1, 0, 8, "HOOK: ...")                                # shot = script word indices 0..8; last shot uses None
   def s01(t0, t1):
       P.ai_city(); look.rig("neon", focus=(0, -28, 4))
       h = P.survivor(t0, t1); h.pose(t0, loc=(0, -28, 0))
       cams.hero_low(t0, t1, (0, -28, 4.2))                # one recipe per shot, never the same twice in a row
   ```
   Timing is by script word index, so regenerating the voice never breaks the edit. Rules: average shot 1.4-2.2 s (hold
   key beats 2.5-3.5 s); every noun on screen; reaction close-up after every surprise; alternate wide/medium/close/insert
   (`cams.pick(prev, beat)`); SFX on every hit/whoosh/poof/reveal; camera moves small and eased (see `docs/CAMERA.md`);
   props obey the scale policy (`docs/PROPS_AND_SCALE.md`); each location gets its own set and 6-10 props; lighting via
   `look.rig` in every shot; captions zone (bottom 20%) kept clear.
9. **Preview + fix**: `$PY tools/pacing.py <slug>` then
   ```
   $PY tools/blend.py <slug> preview all
   $PY tools/contact.py <slug> all 12 full        # -> videos/<slug>/full.jpg, LOOK at every tile
   $PY tools/blend.py <slug> still:12.3 14        # one frame of shot 14 at t=12.3 s (half res)
   ```
   Fix until every frame passes the checklists in `docs/LOOK.md` (faces visible, not black, no green skin, nothing inside
   the lens) and `docs/CAMERA.md`. Re-preview only changed shots (`preview 3,7,12`).
10. *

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
3D 渲染系（C4D/Blender 质感） 3D Render / CGI Motion Design

# Output (fixed)
- 1920×1080, 24 fps, exactly 10.000 s (240 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
Blender 5.1.2 CLI (bpy script → Cycles on Metal GPU with OIDN denoise, or EEVEE if it holds quality) → PNG sequence → ffmpeg; optional HTML overlay pass for typography
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「Soft & Satisfying」The C4D/Octane pastel product-ident look (Maxon demo-reel vibe): soft candy materials, cloner arrays, physics-feel motion.
- Pastel studio: infinite cyc backdrop, big soft area lights + HDRI (see /assets/hdri), shallow DOF (f/1.8 feel), 24 fps, real motion blur.
- A MoGraph-style cloner field (geometry-nodes grid of glossy rounded pills/spheres) ripples with an effector wave; a hero object — inflated/bevelled 3D wordmark (e.g. "SOFT" or an invented brand) or a glossy jelly logo — drops in, squash-and-stretch jiggle (damped spring), collides with and displaces the cloner field.
- Material trio: SSS gummy (candy pink / peach), glossy plastic (cream / lilac), frosted glass or chrome accent — with AO, soft reflections, subtle subsurface glow.
- Camera: long-tail ease (80% of the move in the first 20%), ends on a clean hero composition held ~1s.
Sound: ASMR-satisfying soft thuds, squishes, bubbly pops, airy cinematic pad; hits frame-synced to impacts.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
Cinema 4D + Redshift/Octane 或 Blender 渲染的实体质感动画：软胶、玻璃、金属、布料，配合克隆阵列和物理模拟。是高端产品片（手机、饮料、球鞋）和品牌 ident 的主流，Maxon 官方 Demo Reel 就是该风格的年度风向标。
视觉特征 PBR真实材质, 浅景深, 柔和棚拍布光, 克隆器阵列, 软体碰撞, 糖果色软胶质感
关键技法 MoGraph 核心：Cloner 克隆器 + Random/Plain Effector 做群体波浪式动画
质感三件套：SSS 次表面散射（软胶感）+ AO + HDRI 三点布光
运动多用长尾 ease：位移曲线前 20% 完成 80% 路程，收尾极慢，配 motion blur
24/25fps 电影帧率 + 浅景深（f/1.8 感）区别于 2D 系的 30fps 利落感
常见结构：产品为轴心，粒子/流体/布料围绕它做物理模拟编排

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
  precomputed or closed-form; no real-time

*(truncated for brevity)*

---


## 8.D Light & colour
*Source: `EGSECDA` | signal=42.4*

#### L01 · グラデーションマップ — gradient-map grade
- **Look:** any greyscale or colour source is recoloured into the palette ramp, so everything looks like one film.
- **When:** always, as the last colour stage of every layer group (or globally).
- **How:** the LUTs in `assets/style/luts/`. Luma → LUT lookup; optional posterise (`uSteps`) for cel-banded skies (L11); `uOffset` shifts the ramp darker as the evening goes on; a second LUT enables scrubs (L08).
- **Beat:** `uOffset += 0.04·pulse` in the chorus gives a subtle "light pulse" on the kick.

```glsl
uniform sampler2D uLut;     // 256x1 LUT (LINEAR, CLAMP_TO_EDGE)
uniform sampler2D uLut2;    // second LUT for scrubs; bind uLut again if unused
uniform float uMix;         // 0..1 uLut -> uLut2
uniform float uAmount;      // 0..1 blend with the source
uniform float uSteps;       // 0 = smooth; 3..6 = cel bands
uniform float uOffset;      // -0.15..0.15 ramp shift
vec3 lutAt(sampler2D s, float l){ return texture(s, vec2(clamp(l, 0., 1.) * 255. / 256. + .5 / 256., .5)).rgb; }
void main(){
  vec4 src = texture(uTex, vUv);
  float l = clamp(luma(src.rgb) + uOffset, 0., 1.);
  if (uSteps > .5) l = (floor(l * uSteps) + .5) / uSteps;
  vec3 g = mix(lutAt(uLut, l), lutAt(uLut2, l), uMix);
  fragColor = vec4(mix(src.rgb, g, uAmount), src.a);
}
```

#### L02 · 反転 — duotone flip / motivated inversion
- **Look:** the duotone swaps ink and light for a frame, a beat or a bar: the negative of the scene.
- **When:** after bright events (flash, sun, lamp) in pre-chorus 2, the chorus-2 climax and the ending tail.
- **How:** map luma through the duotone and flip with `uFlip`. For a soft flip, animate `uFlip` over 2 frames.
- **Beat:** downbeats only, ≤ 2 per second (§7.6).

```glsl
uniform vec3 uDark;
uniform vec3 uLight;
uniform float uFlip;   // 0 normal, 1 inverted
void main(){
  vec4 s = texture(uTex, vUv);
  float l = smoothstep(.05, .95, luma(s.rgb));
  l = mix(l, 1. - l, uFlip);
  fragColor = vec4(mix(uDark, uLight, l), s.a);
}
```

#### L03 · 補色残像 — negative afterimage (the signature effect)
- **Look:** where a bright thing *was* (the sun, a lamp, a word), a complementary-coloured ghost stays and fades over 0.5–3 s, exactly like staring at the sun and then looking away. Orange sun → cyan ghost. It's 残光 made literal.
- **When:** whole film. Verses 0.5 s / amount 0.3; chorus 1.5 s / 0.5; final chorus 3 s / 0.8; ending tail 3 s / 1.0 (M1, M10).
- **How:** two passes. Pass A keeps a max-decay accumulation of bright pixels in a ping-pong RGBA16F FBO. Pass B draws the complement of the accumulation **only where the light is gone** (accumulated brightness > current). Retention per frame r = 0.02^(1/(fps·seconds)): 0.897 for 1.5 s @24, 0.947 for 3 s. Pre-roll frames when chunk-rendering (§7.5).
- **Beat:** `uThresh` drops by 0.1 on downbeats (more burns in on hits); `uAmt` follows the section budget.

```glsl
// Pass A: accumulation (render into ping-pong FBO)
uniform sampler2D uPrev;    // previous accumulation
uniform float uRetain;      // per-frame retention (0.897 = 1.5 s @24 fps)
uniform float uThresh;      // 0.55..0.75
void main(){
  vec3 c = texture(uTex, vUv).rgb;
  float b = smoothstep(uThresh, 1., luma(c));
  vec3 prev = texture(uPrev, vUv).rgb * uRetain;
  fragColor = vec4(max(prev, c * b), 1.);
}
```

```glsl
// Pass B: composite the retinal afterimage
uniform sampler2D uAcc;     // pass-A output
uniform float uAmt;         // 0..1
uniform float uBlurPx;      // 2..6: afterimages are soft
uniform float uNegative;    // 1 = complementary (retina), 0 = positive warm trail
void main(){
  vec3 c = texture(uTex, vUv).rgb;
  vec2 o = uBlurPx / uRes;
  vec3 a = (texture(uAcc, vUv + vec2(o.x, 0.)).rgb + texture(uAcc, vUv - vec2(o.x, 0.)).rgb
          + texture(uAcc, vUv + vec2(0., o.y)).rgb + texture(uAcc, vUv - vec2(0., o.y)).rgb) * .25;
  float mx = max(a.r, max(a.g, a.b)), mn = min(a.r, min(a.g, a.b));
  vec3 ghost = mix(a, vec3(mx + mn) - a, uNegative);       // complementary hue, same lightness
  float gone = clamp((mx - luma(c)) * 2., 0., 1.);          // light that was here but is no longer
  fragColor = vec4(c + ghost * gone * uAmt, 1.);
}
```

#### L04 · 光漏れ — light leak
- **Look:** warm, soft blobs of light bleeding in from the frame edges and drifting, like old film fogging.
- **When:** memory (P5), transitions, chorus 2's golden moment. Present in 3–8 % of shots.
- **How:** an fbm blob screened in along one frame edge (the seed picks left or right); tint = P1 glow/sunset.

*(truncated for brevity)*

---


## Tested demo
*Source: `qualixar` | signal=39.3*

This is the look from `art-forms/looks.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=product-render` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'product-render': { kind: '3d', fps: null, setup(THREE, scene, camera) {
    // a studio shot: a seamless backdrop, a key, a fill and a rim light, a contact shadow, a slow smooth turntable
    scene.background = new THREE.Color('#dfe3e8');
    const bottle = new THREE.Group(), glass = new THREE.MeshPhysicalMaterial({ color: '#b5462c', roughness: 0.18, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.06 }), metal = new THREE.MeshStandardMaterial({ color: '#c9a25a', roughness: 0.28, metalness: 1 });
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.8, 1.5, 12, 40), glass), cap = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.5, 40), metal), band = new THREE.Mesh(new THREE.TorusGeometry(0.81, 0.04, 12, 60), metal);
    cap.position.y = 1.78; band.rotation.x = Math.PI / 2; band.position.y = 0.3; bottle.add(body, cap, band);
    const sh = new OffscreenCanvas(256, 256), sg = sh.getContext('2d'), rg = sg.createRadialGradient(128, 128, 0, 128, 128, 128); rg.addColorStop(0, 'rgba(20,24,34,.6)'); rg.addColorStop(1, 'rgba(20,24,34,0)'); sg.fillStyle = rg; sg.fillRect(0, 0, 256, 256);
    const shadow = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 4.4), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sh), transparent: true, depthWrite: false })); shadow.rotation.x = -Math.PI / 2; shadow.position.y = -1.55;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: '#dfe3e8', roughness: 1 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -1.56;
    const key = new THREE.DirectionalLight('#ffffff', 3.2); key.position.set(4, 5, 4); const fillL = new THREE.DirectionalLight('#cfe0ff', 1.1); fillL.position.set(-5, 2, 3); const rim = new THREE.DirectionalLight('#ffe2c0', 2.6); rim.position.set(-2, 4, -6);
    scene.add(floor, shadow, bottle, key, fillL, rim, new THREE.HemisphereLight('#ffffff', '#b0b6c0', 1.1)); camera.position.set(0, 0.9, 7.4); camera.lookAt(0, 0.2, 0);
    return { bottle };
  }, draw(s, t) { s.bottle.rotation.y = t * 0.7; } },
};
export const IDS = Object.keys(LOOKS);

```

To use a look in a HyperFrames composition, drive it from the timeline the way `references/threejs.md` shows: a paused GSAP timeline tweens a plain object's `t` from 0 to the duration with `ease: "none"`, and `onUpdate` calls `draw` with that `t`. Vendor GSAP and three.js into the project first.

---


## Grass and vegetation
*Source: `codepawl` | signal=38.8*

**Hair particle grass (legacy route, full settings).** Hair strands as grass blades on a hill. Values.

Steps:
1. Select the plane > Particles > + (new system). Rename the settings "Grass". Type Hair. Tick Advanced.
2. Emission: Number 1000, Seed 2, Hair Length 0.1 m, Segments 5.
3. Physics > Forces: Brownian 0.020. Drag 0, Damp 0. Newtonian, Mass 1 kg. Add Brownian before children.
4. Children: Simple, Display Amount 10, Render Amount 40, Length 0.7, Threshold 0.5, Seed 2, Size 1.0, Randomize Size 0, Radius 0.15 m, Roundness 0. Set display to 40 to judge density, then back to 10 for speed. Use Wireframe and Numpad 7 while tuning Radius.
5. Clumping: Clump -0.7 (positive clumps the tips, negative clumps the roots), Shape 0.074, Twist 0. Clump Noise, Roughness and Kink stay off.
6. Hair Shape: Strand Shape 0.000, Diameter Root 0.5 m, Tip 0.1 m, Diameter Scale 0.01, Close Tip on. A root bigger than the tip tapers the blade.
7. Density by painting: Object Data > Vertex Groups > + and rename "Grass Density". Disable the particle system while you paint. In Weight Paint use Draw (red is most blades, blue is none). Re-enable the system and set Particles > Vertex Groups > Density to the group.

Pitfall: nothing renders until the particle Render panel Material slot is set to the grass material.
Rebuild (5.2.2, measured 2026-11-07): the video renders in Cycles (Sample counter /1024), World signal_hill_sunrise Strength 2.0, Z rotation 300, AgX. Scene: a 2 m subdivided plane with a 0.35 m bump, Ground048 2K (Color, Roughness, NormalGL) on slot 1, "grass" on slot 2, a vertex group falling off from the centre. In bpy: `settings.root_radius`, `tip_radius`, `radius_scale`, `use_close_tip`, `shape`, `child_percent` (Display Amount), `rendered_child_count`, `clump_factor`, `clump_shape`, `render_step`, `use_hair_bspline`, `material_slot`; the seeds are on the system, `psys.seed` and `psys.child_seed`, not on the settings. With these values the blades, clumps and gradient matched the video's final render.
Check: verified [3:18, 3:44, 4:34, 5:40, 6:12 to 6:44, 8:52]

**Grass blade material with Curves Info [Hair Info] gradient and translucency.**

Steps: add a second material slot named "grass" and set it in the particle Render panel. Nodes: Curves Info [Hair Info] Intercept > Color Ramp > Principled BSDF Base Color. Ramp: dark green at the root, lighter green stops, lightest green at the tip (four stops, one at 0.881). Add Shader the Principled BSDF with a Translucent BSDF whose Color uses the same ramp. Principled values: GGX, Random Walk, Subsurface 0, Subsurface IOR 1.400, Specular IOR Level [Specular] 0.500, Roughness lowered from 0.5 to 0.137 for a glossier blade.
Variant: Principled BSDF (dark green, Subsurface 0, Subsurface IOR 1.4, Metallic 0, Specular IOR Level [Specular] 0.049, Roughness 1.000) mixed with a sandy Translucent BSDF through Mix Shader Fac 0.213.
Check: verified [11:14 ramp stop 0.881, 13:48 roughness 0.137, 3:36]. The RGB values of the stops are unverified.

**Hair Curves route (current in 5.x).** Replaces legacy particle hair for grass and fur.

Steps: Add > Curves > Empty Hair and set the Surface object to the ground. Add the Geometry Nodes hair modifiers: Distribute Hair Curves (count and density, with a Density Factor or vertex group), Clump Hair Curves (replaces Clumping), Frizz Hair Curves (replaces Kink and Brownian), Hair Curves Noise (replaces Roughness). Curves Sculpt mode has combing, add, delete and Density brushes. Mapping from the legacy settings: Number and Children become total curves with Duplicate or Interpolate Hair Curves, Hair Length becomes the curve length, Diameter Root and Tip become Set Curve Radius or the profile, Seed becomes the node seed.
Pitfall: do not mix the two systems. The Curves object has its own material slot. In 5.2.2 Empty Hair adds only a Hair Dynamics simulation modifier (measured 2026-11-08), so build the grass generator yourself (next entries).
Check: modifier names verified in the 5.2 manual. The numeric mapping is inferred, unverified.

**Hair particle grass coloured by the ground image (fastest dense lawn).** Blender Tips, "Make a grass in 45 seconds" (Blender 4.0, Eevee, no speech). The blades take their colour from the picture on the ground plane, so no grass material is built.

Steps:
1. Add > Image > Images as Planes with a grass photo (the add-on prints "Added 1 Image Plane(s)"). Tab, select all, Subdivide with Number of Cuts 50, then G Z with Proportional Edi

*(truncated for brevity)*

---


## Fog and volumetrics
*Source: `codepawl` | signal=37.3*

**Global fog box with Principled Volume.** One cube around the scene gives mist, haze and shafts. Cycles.

Steps: Add > Mesh > Cube and scale it to cover the scene. Display As Wire or Bounds if it blocks the view. New material, delete the Principled BSDF, Shift+A > Shader > Principled Volume, connect Volume to Material Output Volume. Start values: Density 0.05, Anisotropy 0.585, Absorption Color black, Emission Strength 0, Blackbody 0, Temperature 1000. A denser look: Density 0.16, Anisotropy -0.633, Emission Strength 0.03 with a pale cyan Emission Color. tunnel render used Density 0.1 with Anisotropy and colour near default.
Use when: you want atmosphere. Anisotropy is forward scatter when positive (strong shafts toward the sun) and back scatter when negative.
Pitfalls: a bigger box means less effect per unit length. Applying scale does nothing to density. The camera inside or outside the box makes no difference. The World Volume socket does not light the same way with an HDRI and Sun (the creator says the world route ignores them), so the box is preferred. Volume renders are heavy.
Edge check (the user, 2026-11-08): a fog box that ends inside the frame shows as a hard band with clear sky above it. That happens when a camera rises above its top or looks past its side, and a metro shot cranes from 1.7 m to 11 m. Make the box larger than every camera view in the shot. Fade its density to zero toward the top and sides with the height gradient below. Check a still from the highest and widest camera position for a line at the fog edge.
Check: verified [5:10, 6:26, 11:36]. The world-versus-box claim is heard [6:39].

**Volume Scatter fog (minimal god rays).** The fastest fog setup.

Steps: Shift+D the cube and scale it up. Material > New, delete the Principled BSDF. Add a Volume Scatter shader, connect Volume to Material Output Volume. Density 0.1, Anisotropy 0.9.
Use when: you pair it with a low Sun and objects between the sun and the camera. See [God rays](#lighting-and-world).
Check: verified [0:51]

**Basic fog with Light Path, Is Camera Ray.** A volume that shows only to the camera. Build it from plain nodes.

Steps: cube scaled to enclose the scene. Inside a node group "fog_basic" with inputs Fog Color (white), Fog Thick 0.010 (first set to 0.1), Anisotrop 0.850. Light Path > Is Camera Ray and the thickness go into a Math Multiply node. Its output feeds a Volume Scatter Density. Anisotropy and Color come from the inputs. Volume output goes to Material Output Volume.
Use when: you want thick fog in the shot. Thick fog is very noisy in the viewport, so look through the camera and use the denoiser. Test in Cycles first. Whether the Is Camera Ray trick works in EEVEE is unknown.
Check: verified [5:45, 7:04 values]. The group's inside is from speech and sheets, unverified.

**Height fog with a gradient.** Fog denser near the ground. It also hides seams where volume boxes overlap.

Steps: Principled Volume (Density 0.15, Anisotropy 0.881). Drive Density with Gradient Texture (Linear) > Color Ramp (Ease interpolation, stop about 0.773). Feed a Texture Coordinate (Object or Generated) into the gradient so the ramp runs along the box's Z.
Use when: overlapping background boxes.
Check: verified [9:10]. The Texture Coordinate type is unverified.

**EEVEE ground fog from emission only.** A flat box of fog on a forest floor, broken up by noise, with no Volume Scatter and no density. The engine is inferred as EEVEE from the title "Real Time Ground Fog". Render Properties is never shown, so the engine is unverified. The video is Blender 2.90.

Steps:
1. Add a cube, squash it in Z to just cover the ground area, Ctrl+A > Scale.
2. Shading workspace, delete the default nodes. Shift+A > Shader > Principled Volume, link Volume to Material Output Volume.
3. Principled Volume: Density 0.000, Anisotropy 0.000, Absorption Color black, Emission Color white, Temperature 1000, Blackbody Intensity 0.000. Only Emission Strength is driven.
4. Shift+A > Converter > Color Ramp, link Color to Emission Strength. Linear, RGB, stop 0 black, stop 1 white.
5. Noise Texture: 4D, W 1.320, Scale 1.000, Detail 2.000, Roughness 0.500, Distortion 0.000. Link its Fac to the Color Ramp Fac. Node Wrangler Ctrl+T adds Texture Coordinate and Mapping. Use the Object output into Mapping Vector.
6. Gradient Texture (Linear), Vector from Mapping. Mapping Type Point, rotation Y -90 so the gradient rises along Z (bottom is fog, top is clear).
7. Mix (Color, Blend Mix, C

*(truncated for brevity)*

---


## 9c. Stolen from the other public motion skills (scan 02/10/2026)
*Source: `VisualxIntelligence` | signal=34.1*

- **Seek third-party libs instead of banning them** (HyperFrames adapters): GSAP skips the redraw when asked for the same time, so `tl.pause(); tl.totalTime(t + 0.001, true); tl.totalTime(t, true)`. WAAPI/CSS: `document.getAnimations().forEach(a => { a.pause(); a.currentTime = t * 1000 })`. Lottie `goToAndStop(t*1000)`, anime.js `seek`. Video sources: pre-extract frames with ffmpeg rather than waiting on `seeked` when it flakes.
- **Deterministic Chromium flags** for pixel-identical reruns: `--deterministic-mode --run-all-compositor-stages-before-draw --disable-threaded-animation --disable-checker-imaging --font-render-hinting=none --force-color-profile=srgb`. GPU WebGL on the Mac: `--use-angle=metal`.
- **Adaptive subframes** (Kimeur): measure the fastest element's px/frame; still → 1 sample, ≤ 20 px → 4, above → `ceil(px/5)` up to 64. Huge time saver vs a fixed 8 on mostly static films. **Never blur across a hard cut**: list the cuts in `CUTS` (template clamps subframes to the frame's side of the cut).
- **Targeted blur > full-frame blur** (HyperFrames): blur only the 1-3 slam moves; never blur text meant to be read or any move < one element width per frame. **Supersample 2×** (`device_scale_factor=2`, Lanczos down) for razor text, cheaper than tmix on static type.
- **Cut seams** (HyperFrames seam gate): cut at peak velocity; direction AND speed match on both sides; zoom keeps the sign of d(scale)/dt across the cut; seam blur scales with size (≈ 10 px text, 18-20 px full frame).
- **QA additions**: one-frame flash detector (built into `pops`: frame n differs from both neighbours while n-1 ≈ n+1); `loop` checks seek(0) vs seek(T), T-1f, T-1.75f; cycles must be integer `cyc(t, n)`. **Judge ≠ builder**: run the critique as a separate read-only sub-agent, and have a fresh agent restate the message from the frames alone (if it can't, the film fails).
- **Poster in frame 0** (X/Slack/Discord ignore the cover): `-filter_complex "[0:v][1:v]overlay=0:0:enable='eq(n,0)'[v]"` with the poster PNG as input 1.
- **Music cues** (brag): onset strength per track, intensity = 0.45·onset + 0.25·contrast + 0.20·rms + 0.10·bass; reveals may shift ≤ 0.15 s (small entrances ≤ 0.10 s) to snap onto a cue. Silence detection adaptive: read `input_thresh` from `loudnorm print_format=json`, feed `silencedetect=noise=<thresh>dB`.
- **Captions** (Kimeur/HyperFrames): pop 1-3 words or karaoke 3-7, ≥ 0.7 s on screen, ≤ 17 chars/s, no 1-3 frame gaps, a word lights on its start frame never before; Whisper word timings, drop words hallucinated over trailing silence.
- **Preview HUD** (QasimTalkin): clickable scrubber, ←/→ ±0.5 s (Shift = 1 frame), clock synced to `out/mix.wav`, beat number shown, `?t=` deep link.
- **B-roll over a talking head** (Barty-Bart `/motion-broll`): full-frame cutaways 3-10 s with ≥ 2 s of face between, or transparent panels in the empty space; alpha clips via `screenshot(omit_background=True)` → `format=gbrap` → ProRes 4444; never `will-change` on an element the camera scales.

---


## 11. Verified traps
*Source: `VisualxIntelligence` | signal=32.8*

Each was measured in production. Numbers are measured ratios.

**Motion blur in the kept-alive path.**
- The add-on samples objects at F−1 / F / F+1.
- `clamp_motion_blur_data_source` must be False, or the offsets collapse to 0 when frame_start == frame_end.
- Key the neighbours: FKL packs as brackets at F = base + 4f; sequences as contiguous frames with two margin frames.
- Turn on `use_motion_blur` for the camera and every rig mesh. The cost is +1.5 %.

**Emitters.**
- A black-body emitter with Surface brightness ON needs power = **27.4 × the Cycles emission strength** (Normalize on;
  1 m² quad over an 18 % card). An uncalibrated factor left an indicator 13× dim.
- Find glowing set emitters with an **emitter-only pass** (sun, sky and product emitters off; everything else as the
  beauty). UV-sample each emissive map on its objects to see which can glow at all.

**The converter's Specular = 2 × level over-lights rough dielectrics under grazing light.** It's a lobe-shape
difference, not roughness. Set Specular per material against the approved stills. Measured starting values: printed
paper labels 0.3, oiled wood 0.5, foliage 0.25; a dark lacquer at 1.0 reads ×1.25–1.55 (keep it if it helps the product
read). Match material names carefully: a substring rule ("Leaf") misses or catches the wrong materials.

**Asset-library window glass (a common kit-library pattern) is ONE reflecting interface.**
- In Cycles it is Mix(Fresnel 1.52 × (1 − Backfacing), Transparent, Glossy 0.8).
- A thin-wall Specular reflects at both faces, which lays a veil of the room over the view outside (outdoors ×1.2–1.3).
- Fix: Reflection ×0.5 and transmission ×0.975. Outdoors → 1.00–1.03, the room unchanged.
- The same pattern often adds a milky layer: Mix(a `_refraction` map at 0.95–0.98; a white Principled; the glass), a
  2–5 % diffuse veil. A single Specular drops it. By day the outdoors swamps it; with only interior lamps it is most of
  the pane's light (the window rendered ×0.14 without it). Put it back only with the daylight calibration re-checked.

**Random Per Island.**
- The converter's OSL folds Geometry Random Per Island to a constant 0.5, so every island looks the same.
- Bake Cycles' exact value instead: a DisjointSet over the mesh edges in order (union by rank + path compression), the
  root of each face's first vertex, then lookup3 `hash_uint_to_float`. This is pixel-exact.

**Light through a glass or acrylic cover.**
- Octane carries sky and sun through a cover (most of the light on what lies under it comes through the cover).
- Cycles blocks most of it: glass gets no direct-light sampling, and stills clamp indirect light.
- Result: whatever lies under a cover reads ×1.3–3.3 brighter and cooler in Octane. That is physically right; decide it
  with the user, don't "fix" it back.

**Driver.**
- **Encode the user's standing visibility rules as driver gates.** A rule such as "the glass cover is never missing"
  becomes a check at load (a pack whose hidden list names a protected object is refused) and per step (every protected
  object renders), logged per step. A rule held only in a brief is lost the first time a pack is regenerated.
- A shot built separately (a replacement, its own file) renders through the same kept-alive loop and finish chain as
  the rest, so its look matches its neighbours.
- `has_pending_updates` is not a restart. Detect a restart by the sample count dropping, or a large pack switch can write
  the previous frame.
- Take an "unchanged" shortcut only with the old full buffer on screen, and never on the cold start.
- A session can hang with the GPUs idle and the server healthy. Run a watchdog that kills the run (PID confirmed) and
  resumes, skipping existing frames.
- **The server itself can hang** after a GPU driver reset with every card still present: it keeps running and holding
  VRAM but refuses clients, and the GPUs sit at 0 %. Relaunching the client can't fix it: kill the server and the
  client (PIDs verified), start the server in the console session, then relaunch with skip-existing. The overnight
  supervisor does this by itself (`render-supervision.md`).
- The watchdog must read progress ON THE NODE and verify its kill. Reading a log's mtime through the workstation's SMB
  cache makes a live run look hung; `wmic` is gone from current Windows, so a `wmic` kill silently does nothing (use
  `taskkill /F /PID` or `Stop-Process` and check the process is gone). A relaunch that shares the server with a li

*(truncated for brevity)*

---


## Pass 2: the app and the film
*Source: `codepawl` | signal=32.2*

```
Build a live 3D app in the browser that makes a complex place or system easy to see, on the subject in {{TOPIC}}
(read it first), using the GLB asset pack in {{FOLDER}}/app/public/assets (read blender/ASSETS.md). Render the
world, skin the UI and shape the film as the look named in the topic says (its section in
{{SKILL_DIR}}/references/looks.md, and its reference files). In every look: a
world with things moving on their own; pins and selection rings over objects; and a light UI that keeps the world
the main thing on screen. Start from the smallest UI the topic needs: a name, the few numbers that matter (two to four
KPIs), a detail card that opens for a clicked object, the stage bar and the playback controls. Buttons are few, large
enough to hit, plainly labelled and do one thing each. Do not add a default dashboard (search, site switcher, user
menu, list tabs, extra panels) unless the topic needs it or the user asks; when the user asks for a specific panel or
control, build that one to their need. Make your own name, logo and data; do not copy the reference's name, logo,
text or exact layout. Never call it a game in the UI.

Motion that explains. Animate what the viewer must understand: the parts move as the process does, flows (goods,
power, fluid, people, data) travel along their real paths as moving particles or arrows, the part a stage is about
glows while the rest dims, numbers count to their new value, cards and the stage bar slide in rather than pop, and the
camera eases between stages. Every motion shows a fact of the process; nothing moves only for decoration.

Nothing appears out of thin air. A part or a cable that joins the scene comes from somewhere real (a bench, a tray, a
truck, a rack), travels there and is fitted as a person would fit it: a jumper wire is picked up, carried and pushed
into its hole, its cable a continuous curve re-solved from both ends every frame. A flow overlay (current, heat,
pressure, data) is off by default behind one toggle; when on it is easy to read: large particles with short trails,
direction and speed from the real quantity, colour by its level, and a value label on each branch. Where people learn
by doing, add a "Build your own" mode: a parts tray, parts that snap to real positions, connections drawn by dragging,
Run and Stop, and a simple check that says why something does not work.

Things work as they do in reality, whatever the topic. Every mover follows its real guidance (a lane, a rail, a
taxiway or runway centre line, a conveyor, a pipe run, a cable tray) with turns, speeds and acceleration the real
machine can make: no sharp kinks, no sideways sliding, no passing through solids. Every connection meets its real
connection point and stays on it while things move: a gangway or jet bridge on the door sill, a hose on its port, a
plug in its socket, a coupler on its hitch, a wire in its hole, a belt end on the hatch. Put each attach point in the
model's metadata (named empties exported with the GLB) and drive the connector to it, never to a guessed offset. A
debug check measures every connector gap while attached (under 0.1 m at site scale, under 1 mm at bench scale) and
draws each mover's trace over its real path from above; run both before recording. Movers that share space follow the real right-of-way rules, never pass through each other: an aircraft is cleared to push back only when the taxilane is free, trains keep block separation, ships wait at a lock, vehicles queue behind each other. Reserve the shared segments in the simulation, and have the check report the smallest distance between any two movers over a long run (zero overlaps) and how long they waited, so traffic still flows. Look at every scene where two movers meet.

Themes. Ship three themes switched by one quiet button and remembered per viewer: the look's own palette, a dark
one and one more that suits the topic (blueprint, paper, night shift). A theme changes the scene's lights, ground and
materials as well as the UI colours, and every theme keeps text contrast readable.

Work only in {{FOLDER}}/app. Stack: Vite + React for the dashboard + Crucible (`@codepawlhq/crucible`, renderer with `depth: true` and
`ambientOcclusion` on; see the skill's `references/crucible.md`, "A live app") for the 3D view, and Playwright as a dev dependency for checks and the film, all pinned to exact versions, serve on port
{{PORT}}. A plain data model (sites, units, tasks, events) drives everything; the 3D view and the

*(truncated for brevity)*

---


## Camera language (use these; name them in the plan)
*Source: `edenfunf` | signal=32.1*

Every shot has a **move**, a **subject**, a **fill** and a **motivation**.
**Speed: match the reference, measured.** Premium films move slowly — the reference's `shot_details[].camera.pace` is usually slow/medium.
The ranges below are the *total* travel for a ~3 s shot at a *slow* pace; macro shots need far less travel than full-product shots
(on a small `region`, fill 0.95→0.85 already reads as a 50% zoom). Always: preview → `--cut` compare → scale with `camera.speed_scale`
(ratio reference speed ÷ our speed, floor ≈ 0.2 so nothing goes dead) → re-preview, before the final render.

| Move | Spec | When | Typical |
|---|---|---|---|
| Hero reveal (push_reveal / dolly_in from dark) | `dolly_in`, fill 0.7→0.8, lens 85, light sweep across | opening, closing | 3–4 s |
| Macro slide | `macro_slide`, lens 60–100, `region` = the detail, fill 0.9→0.92, angle −3→+3 | material / detail proof | 2–3 s |
| Orbit | `orbit`, angle −25→+10, fill 0.7→0.75, height rising a little | reveal the form, turn the label into view | 3–4 s |
| Crane | `dolly_out` + target moving up (pure crane reads backwards in compare), height ±0.03 | scale, cap-to-base travel | 2–3 s |
| Rack focus | `rack_focus`, focus_from/focus_to (m), lens 100, fstop 2.8 | droplets → label, foreground → product | 2 s |
| Static + light sweep | `static` + `lights.sweep` | text beat with product still alive | 2–3 s |
| Product spin | `product.rotate` [a, b] with a slow camera | turntable feel without moving the camera | any |

Rules of the look (what makes it read "premium"):
- **Black stage, low key.** `set.backglow` gives a soft coloured pool on a dark backdrop; key light low (≈5), rim strips do the modelling,
  one moving **sweep** light per hero shot. Never a flat bright background.
- **The product fills the frame.** Hero ≥ 0.7 of frame height; details via `region` + fill ≥ 0.8. A small product in a big black frame is the #1 failure.
- **Every shot moves** (camera or product or light), slow and eased — no cut to a dead still.
- **Open with a reveal**: shot 1 starts dark and the light finds the product (`lights.reveal: [0, 1.5]`), centred or on a third with
  purpose. It is the most striking image of the film — never a static, half-empty frame.
- **Empty frame has a job.** More than half the frame black and empty is only allowed when a title lives there. Tall thin products
  (bottles) cover little area even at full height: crop tighter (cap-to-label), go lower and closer, or put the title in the empty side.
  pfilm prints `PFILM_WARN` (and `meta.json`) when the product is small or its texture too soft for the close-up — treat warnings as defects.
- **Close-up rims**: pfilm switches to a 4 mm strip at equal radiance on close-ups (a fine edge line). Don't force `closeup_rim` up:
  a thick continuous white outline reads as a cut-out sticker.
- **Titles**: headline cards 0.06–0.09 of frame height, supers next to the product 0.04–0.05, closing brand line ≥ 0.05.
  Never three text beats in a row without a product image between them unless the reference does exactly that.
- **Depth of field by depth, not f-number**: `"dof": "shallow|medium|deep"` computes the f-stop for the camera distance
  (macro at f/3.5 leaves ~2 mm sharp — unusable). Focus sits on the product's front surface automatically.
- **Titles are 2D, in negative space**, never over the product: short (3–8 characters/words), grey + white two-tone, `light_up` or `rise` reveal.
  Title-only frames (black + text) ≤ 15% of runtime — a product film is pictures first.
- **Macro on bubbles / droplets needs a bright area behind the product** (clear things only show what they refract): bring the backdrop
  close (`set.backdrop_dist` ≈ 0.55) and make the back spot small and bright (`backglow_spread` ≈ 30, strength 9–16, `backglow_height` ≈ 0.25).
- **Light sweep energy ≈ 6–10.** A bright strip passing between lens and product washes the label and cap to white.
- **Atmosphere** (pfilm `set`): `ground_fog` = low rolling haze at the base only (density ≈ 0.3, height ≈ 0.08 m) for "mist / cool" beats —
  never a whole-frame grey wash. `caustics` = moving water-light lines on the backdrop for "ocean / water" beats; best on a mid-blue
  backdrop (`backdrop_color`), keep it subtle (default strength 0.35) and let depth of field soften it.
- **Rising bubbles** are `product.bubbles` (inside the water); condensation is `product.droplets` (outside). A shot that promises bubbles must show bubbles.
- **Clear liquids need light BEHIND the

*(truncated for brevity)*

---
