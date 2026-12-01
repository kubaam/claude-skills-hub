# 3d-blender — Modeling And Geonodes

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `992` domain files across `61` repos).

## 8.F Texture & finish
*Source: `EGSECDA` | signal=44.8*

#### F01 · 粒子・周辺減光 — film grain and vignette
- **Look:** living film grain (more in the shadows) and a soft light falloff. It's the glue between procedural, AI and 3D sources.
- **When:** always on. Grain 0.035 (clean) to 0.08 (memory); vignette 0.15–0.45.
- **How:** triangular per-pixel noise re-seeded at 24 fps (even on held frames); vignette on aspect-corrected radius.
- **Beat:** grain `+0.02·pulse` in the bridge (a nervous texture).

```glsl
uniform float uGrain;   // 0.035..0.08
uniform float uVig;     // 0.15..0.45
void main(){
  vec4 s = texture(uTex, vUv);
  float f = floor(uTime * 24.);
  vec2 p = vUv * uRes;
  float n = hash12(p + f * 131.7) + hash12(p * 1.37 + f * 71.3) - 1.;
  vec3 c = s.rgb + n * uGrain * (1.2 - luma(s.rgb));
  vec2 q = (vUv - .5) * vec2(uRes.x / uRes.y, 1.);
  c *= 1. - uVig * smoothstep(.45, 1.05, length(q));
  fragColor = vec4(c, s.a);
}
```

#### F02 · 紙 — paper texture
- **Look:** fibres and tooth of drawing paper under everything. It says "hand-made".
- **When:** always on at 8–25 % (multiply). It does **not** boil; it only shifts on cuts (the "new sheet" feel). Strong in P5.
- **How:** procedural: fbm at 3 scales plus a few long fibre strokes (random thin lines at 3 % opacity), baked once to a 2K tileable texture; or a codex-generated paper scan. Multiply or soft light (the AE practice: soft light 20–50 % with the position on hold keyframes).
- **Beat:** the offset jumps on cuts.

#### F03 · 網点 — halftone screen
- **Look:** manga screentone or print dots; tones become dots.
- **When:** P5 memory, chorus-2 graphic moments, T16.
- **How:** rotated grid; per-cell luminance sampled at the cell centre; area-correct dot radius.
- **Beat:** dot pitch 8 → 12 px on downbeats; angle flips 15° ↔ 45° on section changes.

```glsl
uniform float uCell;    // dot pitch in px (6..14)
uniform float uAngle;   // radians (0.2618 = 15 deg, 0.7854 = 45 deg)
uniform vec3 uInk;
uniform vec3 uPaper;
void main(){
  vec2 px = vUv * uRes;
  mat2 R = mat2(cos(uAngle), -sin(uAngle), sin(uAngle), cos(uAngle));
  vec2 q = R * px / uCell;
  vec2 cc = floor(q) + .5;
  vec2 sampleUv = (transpose(R) * (cc * uCell)) / uRes;
  float l = luma(texture(uTex, sampleUv).rgb);
  float r = .7071 * sqrt(1. - l);
  float d = length(fract(q) - .5);
  float aa = fwidth(d);
  float ink = 1. - smoothstep(r - aa, r + aa, d);
  fragColor = vec4(mix(uPaper, uInk, ink), 1.);
}
```

#### F04 · 色収差 — chromatic aberration
- **Look:** red/blue fringes that grow toward the frame edges; lens imperfection and emotional overload.
- **When:** subtle always (1–2 px); strong on chorus kicks, crash zooms and glitches.
- **How:** radial R/B offset; about uAmtPx per axis at the corners.
- **Beat:** `uAmtPx = base + 6·pulse` in the chorus.

```glsl
uniform float uAmtPx;   // 1..10
void main(){
  vec2 c = vUv - .5;
  vec2 off = c * length(c) * 2.828 * uAmtPx / uRes;
  vec4 g = texture(uTex, vUv);
  fragColor = vec4(texture(uTex, vUv + off).r, g.g, texture(uTex, vUv - off).b, g.a);
}
```

#### F05 · 走査線 — scanlines / CRT
- **Look:** a horizontal line structure, slight barrel curvature and phosphor glow: a recorded or televised memory.
- **When:** the "home video" or TV memory moments (P5), the HUD layer.
- **How:** multiply `1 − a·(0.5 + 0.5·sin(y·π·H/2))` with a = 0.15–0.3; barrel uv' = uv + (uv − .5)·k·r² with k = 0.04; small bloom.
- **Beat:** a brightness "roll bar" crosses once per bar.

#### F06 · VHS — tape
- **Look:** per-line horizontal jitter, a rolling tracking band with snow, chroma smearing to the right, interlace dimming.
- **When:** one memory sequence (a summer home video), no more. Don't overuse.
- **How:** YIQ split: luma sharp, chroma horizontally smeared; jitter per line pair at 29.97 fps.
- **Beat:** tracking band jumps on snare hits.

```glsl
uniform float uAmt;     // 0..1
vec3 rgb2yiq(vec3 c){ return mat3(.299, .596, .211, .587, -.274, -.523, .114, -.322, .312) * c; }
vec3 yiq2rgb(vec3 c){ return mat3(1., 1., 1., .956, -.272, -1.106, .621, -.647, 1.703) * c; }
void main(){
  float f = floor(uTime * 29.97);
  float band = exp(-pow((fract(vUv.y + uTime * .11) - .5) * 18., 2.));
  float line = floor(vUv.y * uRes.y * .5);
  float jit = (hash12(vec2(line, f)) - .5) * (1.5 + 14. * band) * uAmt / uRes.x;
  vec2 uv = vec2(vUv.x + jit, vUv.y);
  float Y = rgb2yiq(texture(uTex, uv).rgb).x;
  vec2 iq = vec2(0.);
  for (int i = 0; i < 8; i++) iq += rgb2yiq(texture(uTex, uv - vec2(float(i) * 2.5 / uRes.x, 0.)).rgb).yz;
  vec3 c = yiq2rgb(v

*(truncated for brevity)*

---


## Tested demo
*Source: `qualixar` | signal=40.8*

This is the look from `art-forms/looks.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=low-poly` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'low-poly': { kind: '3d', fps: null, setup(THREE, scene, camera) {
    // few polygons, each lit as one flat facet. Clean, so the camera move is smooth, not stepped.
    scene.background = new THREE.Color('#bfe3f2'); scene.fog = new THREE.Fog('#bfe3f2', 9, 22);
    const geo = new THREE.PlaneGeometry(26, 26, 22, 22); geo.rotateX(-Math.PI / 2); const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x, z); p.setY(i, Math.max(0, 3.2 - d * 0.42) * (0.6 + hash(i, 9) * 0.9) + hash(i, 4) * 0.25); }
    geo.computeVertexNormals(); const land = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: '#5fa36a', flatShading: true, roughness: 0.9 }));
    const sunBall = new THREE.Mesh(new THREE.IcosahedronGeometry(0.9, 1), new THREE.MeshBasicMaterial({ color: '#ffd166' })); sunBall.position.set(-5, 5.5, -8);
    const trees = new THREE.Group(); for (let i = 0; i < 22; i++) { const a = hash(i, 1) * TAU, r = 3.6 + hash(i, 2) * 5, tr = new THREE.Mesh(new THREE.ConeGeometry(0.34, 1.1, 5), new THREE.MeshStandardMaterial({ color: '#2f6b4f', flatShading: true })); tr.position.set(Math.cos(a) * r, 0.75, Math.sin(a) * r); trees.add(tr); }
    scene.add(land, sunBall, trees, new THREE.HemisphereLight('#ffffff', '#4a6a4a', 1.4)); const key = new THREE.DirectionalLight('#fff0d0', 2.4); key.position.set(-5, 6, 2); scene.add(key);
    return { camera };
  }, draw(s, t) { const a = 0.5 + t * 0.22; s.camera.position.set(Math.sin(a) * 11, 4.6, Math.cos(a) * 11); s.camera.lookAt(0, 1.4, 0); } },
  voxel: { kind: '3d', fps: 12, setup(THREE, scene, camera) {
    // every cube the same size, on a grid, in one instanced mesh. The model builds layer by layer, on twos.
    scene.background = new THREE.Color('#1c2333');
    const cells = []; for (let y = 0; y < 9; y++) for (let x = -4; x <= 4; x++) for (let z = -4; z <= 4; z++) { const d = Math.hypot(x, z); const trunk = y < 4 && d < 1.2, leaves = y >= 3 && Math.hypot(x, (y - 6) * 1.25, z) < 3.6 && hash(x + 9, y, z + 9) > 0.12; if (trunk || leaves) cells.push([x, y, z, trunk && y < 4 && !leaves ? '#7a4f2a' : hash(x, y, z) > 0.5 ? '#3f9b57' : '#2f7d47']); }
    const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(0.96, 0.96, 0.96), new THREE.MeshLambertMaterial(), cells.length), col = new THREE.Color();
    cells.forEach((c, i) => mesh.setColorAt(i, col.set(c[3]))); scene.add(mesh, new THREE.HemisphereLight('#ffffff', '#33405a', 1.6)); const key = new THREE.DirectionalLight('#ffffff', 2); key.position.set(6, 9, 4); scene.add(key);
    return { mesh, cells, m: new THREE.Matrix4(), camera };
  }, draw(s, t) {
    const ts = held(t, 12), shown = Math.floor(clamp(ts / 2.2) * 9.99);
    s.cells.forEach(([x, y, z], i) => { const on = y <= shown; s.m.makeScale(on ? 1 : 0.0001, on ? 1 : 0.0001, on ? 1 : 0.0001); s.m.setPosition(x, y - 4, z); s.mesh.setMatrixAt(i, s.m); });
    s.mesh.instanceMatrix.needsUpdate = true; const a = 0.7 + ts * 0.35; s.camera.position.set(Math.sin(a) * 15, 6, Math.cos(a) * 15); s.camera.lookAt(0, 0, 0);
  } }
```

To use a look in a HyperFrames composition, drive it from the timeline the way `references/threejs.md` shows: a paused GSAP timeline tweens a plain object's `t` from 0 to the duration with `ease: "none"`, and `onUpdate` calls `draw` with that `t`. Vendor GSAP and three.js into the project first.

---


## 5. Voice
*Source: `Harishisonline` | signal=39.8*

**House narration "v3" = THE voice for every video (kit v6.1, owner 2026-11-20 on the full Yawn Curfew take: "This is
what I want ... this exact voice each and every time for all of my videos"; reference takes
`~/RobloxStories_tmp/yawn_curfew/voice_test/YawnCurfew_hook_v3_withbed.mp3` and `YawnCurfew_FULL_v3_withbed.mp3`). The
owner calls it "v3"; never rename it or change the method without a new yes.**
- **Who speaks:** In-this-town = Adam `pNInz6obpgDQGcFmaJgB` + the D alien FX; **Blox City storylines = Alex**
  `yl2ZDV1MzN4HbQJbMihG`, the same method, no FX. Character voices for quoted lines as below (no narrator FX on them).
- **Generate:** `EP=<ep> python3 tools/ep_audio/narrate_house.py [--voice adam_d|alex]` (preset from `story.json`
  format). One eleven_v3 request per `tts_script.txt` paragraph (stability 0.0 Creative, similarity 0.75, style 0.35,
  speaker boost), performed exactly as written - the tool adds no tags. Then per sentence from the alignment: trim, cap
  inner silences at 0.12 s (ffmpeg silenceremove -42 dB), stretch to a 4.75 w/s speech pace (factor 0.80-1.35; short
  lines the same pace as long ones; sentences starting with a sound word keep their length); 0.06 s joins; no extra beats
  (audio/beats.json only if the owner asks, max 3); THEN the narrator FX on the whole take + HPF/EQ/comp + loudnorm -14
  LUFS. Writes `audio/voice.wav`, `voice.mp3`, `words.json` (faster-whisper on the final take, matched to `script.txt`
  tokens) and `narrate_report.json`. Cached per paragraph: re-runs are free and rebuild the identical take (proven: the
  rebuild of the approved Yawn Curfew take differs by 0.0). Then `tools/ears_check.py audio/voice.wav --script
  script.txt`. Do NOT use `narrate_v4.py` (superseded: it added [speaking quickly] to the yawn lines).
- **Write `tts_script.txt` like `~/RobloxStories_tmp/yawn_curfew/tts_script.txt`:** one paragraph = 1-3 sentences =
  one request: `[emotion] [speaking quickly] text`, EXCEPT paragraphs with a written sound word, `[yawns]`, `[laughs]`
  or `[whispers]`, which get NO `[speaking quickly]`; emotion tags in an arc that RISES from the trigger to the climax
  ([mischievously] [curious] [playful] [matter-of-fact] [serious] -> [ominous] [tense] [urgent] [whispers] [excited]
  [determined] -> [proud] / [deadpan] for the ending); CAPS on the payoff word; numbers and times as words; otherwise
  the same words as `script.txt`. A 100-120 s Short costs about 3,000 characters.
- Never change a voice because of measurements; the owner decides by ear. Never clone a voice from someone else's video.

**Narration v3-route tools of kit v6.0 (`narrate_v3.py` + post.py flow; superseded for generation by narrate_house.py on 2026-11-20; the measurements and rules below still apply):**
- **Voice everywhere: ElevenLabs premade "Adam - Dominant, Firm"** `pNInz6obpgDQGcFmaJgB` **+ the "D" alien FX**
  (`asetrate=44100*1.1892,aresample=44100,atempo=0.8409,vibrato=f=5.5:d=0.08`; owner: "D is perfect, use it everywhere").
  (2026-11-20: Blox City storylines use Alex with narration v4.)
- **Generate:** `EP=<ep> python3 tools/ep_audio/narrate_v3.py --route v2|v3|sts` (replaces tts.py): one request per story
  section (blank-line sections in `tts_script.txt`), speed from the model, narrator FX applied, `{name}` lines in character
  voices; writes `audio/raw.wav`, `alignment*.json`, `narrate_report.json` and `post_cfg.json {"mode": "flow"}` with a
  tempo capped at 1.35. Then `words.py` -> `post.py` -> **`python3 tools/ears_check.py audio/voice.wav --script
  script.txt` = 0 FAIL** -> the owner's ear.
- **Viral numbers the gate holds (EARS: demucs + faster-whisper + Praat on 4 Shorts of 16-34M views; all 4 pass):**
  4.05-4.65 words/s; ~0.18 s after a full stop (0.13-0.24); at most 10 % of sentence ends pause over 0.3 s; at most 3.5
  pauses of 0.3-0.6 s a minute and 0.6 over 0.6 s; pitch range at least 12 semitones (Adam alone 8-10 = the "robotic"
  sound); first word at most 0.06 s. Our EP4 failed 4 checks, sample D only the melody one.
- **Flow edit (`post.py` mode "flow"):** every silence over 0.20 s becomes 0.18 s, meme SFX play under the voice (no
  inserted pauses), at most 3 deliberate beats in `beats.json` (trigger, clock, twist). Never speed a take past 1.35x
  (F1/F2 at 1.6-1.9x measured 9.3 st and the owner heard "robotic"): regenerate faster instead. This supersedes the
  2026-11-19 pause map and everything below about In-this-town pace.
- **Melody routes (experiment E1, t

*(truncated for brevity)*

---


## Conventions
*Source: `TMHSDigital` | signal=38.8*

Every piece is a directory `showcase/<name>/` with a script, a README that
includes an exit-code table, a falsifier, a `catalog.json` row, a gallery
entry in `showcase/gallery.json`, and a rendered still.

- **Deterministic.** Fixed seed (or no RNG). Identical output across runs
  on the same binary, and across Blender 4.5, 5.1, and 5.2. If a value
  legitimately cannot match across versions, the piece README names it,
  states a tolerance, and justifies it. DECIMATE COLLAPSE triangle counts
  are the usual suspect — prefer ratio bands, not exact counts.
- **Budgets declared** in the script as named constants and documented in
  the piece README. Suggested axes: triangle count, material count, UV
  bounds, bounding-box dimensions, LOD ratios, collider triangle ceiling,
  export file written.
- **Assertions recompute** those budgets from the generated result. They
  never restate constants the script set (`if n == DECLARED` where `n` was
  assigned `DECLARED` is not a check).
- **Falsifier** breaks one pipeline stage so a **named** budget fails and
  the piece exits its documented code. Prove default and falsifier on
  4.5.11, 5.1.2, and 5.2.1. `--skip-decimate` is the LOD-ratio
  falsifier (exit 9), `--stray-vert` the mesh-hygiene falsifier (exit
  15), `--lift-z` the grounded-zmin falsifier (exit 16), and
  `--fat-rungs` (or the piece's equivalent) the joint-fit falsifier
  (exit 17), and `--round-band` (or equivalent) the seat-conformance
  falsifier (exit 18). `--twin-sole` duplicates a ground plate so the
  coplanar-face budget fails (exit 15). `--short-stile` /
  `--short-post` lift a member out of its cup (exit 18 or 19).
  `--clip-ring` pulls a hung ring off the eye centerline (exit 18).
  `--flush-tyre` / `--stand-posts` restore a flush surface so the
  coplanar budget fails (exit 15). `--float-wheel` / `--float-stone`
  lift one named support while the rest still ground the AABB (exit 16).
  `--sink-tyre` / `--shallow-tenon` put a seat outside its band (exit
  18). `--drop-bucket` hides the hung subject (exit 18).
  `--skew-wheel` / `--turn-posts` break a mirror or placement budget
  (exit 19). `--float-rivets` lifts fasteners off their host (exit 18).
  `--round-haft` turns an oval section round (exit 19).
  `--float-nails` lifts nail heads off their strap (exit 18).
  `--short-mortar` stops every mortar joint shy of its stones (exit 18).
  `--open-ends` restores open U-band ends so the water is not contained
  (exit 18). `--pile-rocks` draws scattered stones together so they
  interpenetrate (file-local code; `terrain-scatter` uses 20).
  `--straddle-handle` mounts a fixture across a board gap (file-local
  code; `shipping-crate` uses 20). `--odd-loaf` breaks a body's own
  mirror symmetry (exit 19). `--lift-lid-bands` floats bands off a
  curved host (exit 18).
  `--sharp-iron` skips a chamfer pass so the edge-treatment budget fails
  (file-local code; `crate-stack` uses 21).
  A budget with no falsifier witnesses nothing:
  prove each one fails once, and check the exit code, not just
  non-zero.
- **A falsifier must fail the budget it targets.** Declare the target in
  the piece README's falsifier table — flag, target budget, exit code —
  and make the run exit *that* code. A falsifier that trips an earlier
  check is red for the wrong reason and proves nothing about its target.
  Fix a collision by changing the model or the falsifier; never widen a
  band so an ill-aimed falsifier lands. `stone-archway`'s `--flat-arch`
  laid the voussoirs as a lintel, which is 0.62 m shorter and so failed
  the bounding box (exit 8) instead of the intrados circle fit (exit 19);
  `--off-circle` replaced it by keeping the whole envelope and wandering
  only the radius. A falsifier that thickens a member scales **only the
  axis its budget measures**: `chopping-block`'s `--fat-haft` scaled the
  whole haft section, and once the section became an oval the swing-plane
  width grew the knob 16 mm past the bounding box, so it exited 8
  instead of 17 on eye clearance. Scaling across the cheeks alone
  restored exit 17 with the identical measured clearance.
  `tests/check_falsifier_targets.py` checks the
  declaration statically, and with `--run BLENDER` executes each falsifier
  and asserts the observed exit matches.
- **Hygiene budgets.** Copied combinatorics from
  `examples/mesh-hygiene-audit` (do not import the example). Every piece
  asserts on the generated mesh: non-manifold edges 0, loose verts 0,
  loose edges 0, do

*(truncated for brevity)*

---


## 8.G Particles & afterglow motifs
*Source: `EGSECDA` | signal=38.4*

#### G01 · 火の粉 — embers
- **Look:** sparks rising on curling paths, cooling from white-hot to amber, vermilion and ash violet, and flickering.
- **When:** T14 exits, E08 burns, the chorus-2 climax, the outro.
- **How:** curl-noise wander + buoyancy; fixed dt; additive sprites (core + halo); size 1–4 px; lifetime 1.2–3 s; colour over life = `EMBER_RAMP`. 300–3000 particles is trivial on the GPU (instanced quads).
- **Beat:** spawn bursts on kicks (count ∝ onset strength).

```js
// Rising embers: curl-noise wander + buoyancy. Canvas y points down, so negative vy = up. Fixed dt = 1/24.
const psi = (x, y, t) => Math.sin(x * 1.7 + t * 0.3) * Math.cos(y * 1.3 - t * 0.2) + 0.5 * Math.sin((x + y) * 0.9 + t * 0.5);
function stepEmbers(ps, dt, t, scale = 0.004, swirl = 90, lift = 55) {
  const h = 0.01;
  for (const p of ps) {
    const X = p.x * scale, Y = p.y * scale;
    const vx = (psi(X, Y + h, t) - psi(X, Y - h, t)) / (2 * h);
    const vy = -(psi(X + h, Y, t) - psi(X - h, Y, t)) / (2 * h);
    p.vx += (vx * swirl - p.vx) * 2.0 * dt;
    p.vy += (vy * swirl - lift - p.vy) * 2.0 * dt;
    p.x += p.vx * dt; p.y += p.vy * dt;
    p.life -= dt / p.ttl;
  }
}
const EMBER_RAMP = ['#FFF4D6', '#FFA552', '#F0663A', '#C8373A', '#3A1745'];
```

#### G02 · 蛍 — fireflies
- **Look:** slow wandering chartreuse points that swell and fade with soft bloom, reflected in water or on rails.
- **When:** the bridge and the final chorus in P4; the soul and memory motif.
- **How:** closed-form wander (deterministic). Each firefly flashes **once per bar**: at 128–132 BPM a bar is ≈ 1.81–1.87 s, close to the ≈ 2 s flash interval often cited for western-Japan Genji fireflies (≈ 4 s eastern, which equals 2 bars). Each firefly has its own phase; during the final chorus the phases converge until they all flash together on the downbeat (synchronised firefly flashing is a real phenomenon, and a great payoff).
- **Beat:** phase_i(t) = frac(t/bar + φ_i·(1 − sync(t))).

```js
// Deterministic firefly i at time t. sync: 0 = independent phases, 1 = all flash on the downbeat.
function firefly(i, t, seed, W, H, barLen, sync = 0) {
  const r = (k) => { const x = Math.sin((i * 12.9898 + k * 78.233 + seed) * 43758.5453); return x - Math.floor(x); };
  const x = W * (r(1) + 0.08 * Math.sin(t * (0.3 + 0.4 * r(2)) + 6.28 * r(3)) + 0.03 * Math.sin(t * 1.7 * r(4) + 9 * r(5)));
  const yBase = ((r(6) - 0.003 * t * r(9)) % 1 + 1) % 1;
  const y = H * (0.35 + 0.6 * yBase + 0.05 * Math.sin(t * (0.25 + 0.3 * r(7)) + 6.28 * r(8)));
  const ph = ((t / barLen + r(10) * (1 - sync)) % 1 + 1) % 1;
  const glow = Math.exp(-Math.pow(Math.min(ph, 1 - ph) / 0.12, 2));
  return { x, y, glow, size: 2 + 3 * r(11) };
}
```

#### G03 · 光の塵 — dust motes in light shafts
- **Look:** slowly drifting glowing specks, visible only inside the god-ray beams.
- **When:** magic-hour holds; interiors (train carriage).
- **How:** particles multiplied by the L06 ray-intensity texture; depth-of-field-sized (bokeh-ish) near the camera.
- **Beat:** Brownian speed `+20 %·pulse`.

#### G04 · 警報灯 — alternating crossing lamps
- **Look:** two red lamps alternating left/right, with bloom and a glow tail, the heartbeat of the pre-chorus.
- **When:** pre-chorus; any crossing shot; the bridge alarm.
- **How:** the lamp state below → sprite intensity → L07 bloom. Lamps are small in frame, so there is no photosensitivity risk as long as they stay under ~10 % of screen area.
- **Beat:** one lamp per beat: at ~130 BPM each lamp flashes ≈ 64–66 times/min, close to the brisk cadence of real crossing lamps.

```js
// Alternating crossing lamps on the beat grid: left on even beats, right on odd beats.
function crossingLamps(clock, t) {
  const i = clock.beatIndex(t);
  if (i < 0) return { left: 0, right: 0 };
  const ph = clock.beatPhase(t);
  const env = Math.min(1, ph / 0.06) * Math.exp(-2.2 * ph);   // fast attack, glowing tail
  return i % 2 === 0 ? { left: env, right: 0.08 } : { left: 0.08, right: env };
}
```

#### G05 · 灯りがともる — lights switching on
- **Look:** street lamps, windows and a vending machine switch on one by one as the sun goes down (the substitutes for the sun, §1).
- **When:** the bridge, as the sun sets (one light per beat), staying on through break 3.
- **How:** each light has an on-threshold of sun altitude (L08). When it's crossed, the light flickers 2–3 times (fluorescent start-up: 1 f on, 2 f off, 1 f on, then steady).
- **Beat:** thresholds are quantised so each light switches on a beat.

###

*(truncated for brevity)*

---


## typed-prompt
*Source: `heygen-com` | signal=33.3*

import { CatalogDetail, CatalogSlot } from "/snippets/catalog-detail.jsx";
import { InstallCommand } from "/snippets/install-command.jsx";

<div className="hf-ve-static-head not-prose">
  <h1>Typed Prompt</h1>
  <p>A prompt line types itself in chunked human cadence behind a deterministic blinking caret, with optional backspace-and-retype correction of the final word.</p>
</div>

<CatalogDetail
  previewSrc="/public/catalog/components/typed-prompt.json"
  compositionId="typed-prompt"
  compositionSrc="compositions/components/typed-prompt.html"
  title="Typed Prompt"
  variables={[{"id":"text","type":"string","role":"content","label":"Text","description":"The prompt that gets typed.","default":"Generate a product launch video"},{"id":"prompt_glyph","type":"string","role":"style","label":"Prompt glyph","description":"Leading glyph before the typed line. Empty string hides it.","default":">"},{"id":"cadence","type":"enum","role":"timing","label":"Cadence","description":"Keystroke rhythm: uniform fixed steps or seeded human chunks.","default":"human","options":[{"value":"uniform","label":"Uniform"},{"value":"human","label":"Human"}]},{"id":"caret","type":"enum","role":"style","label":"Caret","description":"Blink runs integer sine cycles during typing then goes solid.","default":"blink","options":[{"value":"blink","label":"Blink"},{"value":"solid","label":"Solid"}]},{"id":"correction","type":"string","role":"content","label":"Correction","description":"Mistyped word typed in place of the final word, then backspaced and corrected. Empty disables.","default":""},{"id":"cues","type":"string","role":"timing","label":"Cues","description":"Comma-separated seconds relative to mount start; cue N anchors the start of word N. Empty uses the authored rhythm.","default":""},{"id":"accent","type":"enum","role":"style","label":"Accent","description":"Color of the prompt glyph and caret.","default":"green","options":[{"value":"green","label":"Green"},{"value":"blue","label":"Blue"},{"value":"violet","label":"Violet"}]},{"id":"exit","type":"enum","role":"timing","label":"Exit","description":"Outgoing transition. Frame roots own transitions; none holds the end frame.","default":"none","options":[{"value":"none","label":"None"},{"value":"fade","label":"Fade"},{"value":"up","label":"Up"}]}]}
  meta={{"category":"Product Demo","badge":"Stable","codeLines":384}}
  attribution={{"path":"registry/components/typed-prompt","tags":["motion-primitive","product-demo","typing","prompt","deterministic"]}}
  hasCode
  rawUrl="https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry/components/typed-prompt/typed-prompt.html"
>

<CatalogSlot slot="code">

```html typed-prompt.html
<!doctype html>
<!--
  typed-prompt: HyperFrames video primitive (product demo / typing)

  A prompt line types itself in chunked human cadence behind a deterministic
  blinking caret. Every visible frame is read from one lookup table of
  text-at-time rows built synchronously before the timeline registers, so
  forward seeks, reverse seeks, and repeated seeks to the same time always
  produce the same string. Nothing is incremental.

  Caret law: a sine phase runs an INTEGER number of cycles across exactly the
  typing window, then a single set() pins the caret solid for the hold.

  Correction mode: when the `correction` variable is non-empty, that string is
  typed IN PLACE of the final word first (the "typo"), a beat passes, it is
  backspaced one character per row, and the true final word of `text` is
  retyped. The resting text always equals `text`.

  Variables (declared in data-composition-variables below):
    - text (string): the prompt that gets typed.
    - prompt_glyph (string, default ">"): leading glyph; empty string hides it.
    - cadence ("uniform" | "human", default "human"): keystroke rhythm.
      uniform = one character per fixed step; human = seeded 1-3 char chunks
      with varied gaps (fixed LCG seed, fully deterministic).
    - caret ("blink" | "solid", default "blink"): blink runs integer sine
      cycles during typing then goes solid; solid never blinks.
    - correction (string, default ""): the mistyped word. Empty disables.
    - cues (string, default ""): comma-separated seconds relative to mount
      start; cue N anchors the start of word N. Empty = authored rhythm.
    - accent (green | blue | violet, default "green"): glyph + caret color.
    - exit ("none" | "fade" | "up", default "none"): frame roots own
      transitions; n

*(truncated for brevity)*

---


## 7. Technical checks and export
*Source: `new-experement` | signal=32.6*

Limits, in priority: explicit user requirements → the target application's rules if given → disclosed provisional defaults. Without given limits, pick a planning estimate from actual use (screen size, distance, instance count) and label it yours; don't use a low invented cap to excuse visible faceting. For standalone visualization, don't force game budgets.

Read-only audit in the live session (counts evaluated triangles, materials, UVs, unapplied transforms):

```python
import bpy
col = bpy.data.collections["ASSET_id"]
dg = bpy.context.evaluated_depsgraph_get()
tris, mats, no_uv, xf = 0, set(), [], []
for o in col.all_objects:
    if o.type != 'MESH' or o.hide_render:
        continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles()
    tris += len(m.loop_triangles)
    mats |= {s.material.name for s in o.material_slots if s.material}
    if not m.uv_layers: no_uv.append(o.name)
    if any(abs(v - 1) > 1e-4 for v in o.scale): xf.append(o.name)
    e.to_mesh_clear()
print("tris", tris, "materials", sorted(mats), "no_uv", no_uv, "unapplied_scale", xf)
```

Also check with `get_scene_info(fields=["topology","ground","materials","modifiers"])`: ngons/non-manifold where they matter, loose verts, normals (face orientation view), duplicate surfaces, z-fighting.

Hidden-geometry audit (read-only; casts rays from every face toward the allowed view directions, with the ground as an occluder). Set `ELEVATIONS`/`AZIMUTHS` from the brief's camera range; for a standalone asset with no restriction, include negative elevations. Faces only partly buried count as visible. Runs in about a second for ~50k triangles.

```python
# Hidden-geometry audit: which triangles can never be seen from the allowed views.
import bpy, math
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree

COLLECTION = "ASSET_id"
ELEVATIONS = [10, 30, 55, 80]   # camera angles above the horizon that can really occur; add negatives if it can be seen from below
AZIMUTH_STEP = 30               # degrees around the object; restrict AZIMUTHS if only some sides are ever seen
AZIMUTHS = None                 # e.g. [180, 210, 240] for a wall-mounted asset seen only from the front
GROUND_Z = 0.0                  # set to None if the asset does not stand on ground
MAX_FACES = 30000               # faces above this are sampled to keep the check fast

col = bpy.data.collections[COLLECTION]
members = set(col.all_objects)
dg = bpy.context.evaluated_depsgraph_get()
verts, polys, owner = [], [], []
for inst in dg.object_instances:
    src = inst.object.original
    par = inst.parent.original if inst.parent else None
    if (src not in members and par not in members) or inst.object.type != 'MESH' or src.hide_render:
        continue
    m = inst.object.to_mesh(); mw = inst.matrix_world.copy(); base = len(verts)
    verts += [mw @ v.co for v in m.vertices]
    for p in m.polygons:
        polys.append([base + i for i in p.vertices]); owner.append((src.name, len(p.vertices) - 2))
    inst.object.to_mesh_clear()

lo = Vector([min(v[i] for v in verts) for i in range(3)])
hi = Vector([max(v[i] for v in verts) for i in range(3)])
center, radius = (lo + hi) / 2, max((hi - lo).length / 2, 0.01)
occ_v, occ_p = list(verts), list(polys)
if GROUND_Z is not None:
    s = radius * 50; b = len(occ_v)
    occ_v += [Vector((center.x + x * s, center.y + y * s, GROUND_Z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    occ_p.append([b, b + 1, b + 2, b + 3])
bvh = BVHTree.FromPolygons(occ_v, occ_p)

azs = AZIMUTHS if AZIMUTHS is not None else list(range(0, 360, AZIMUTH_STEP))
dirs = [Vector((math.cos(math.radians(e)) * math.cos(math.radians(a)),
                math.cos(math.radians(e)) * math.sin(math.radians(a)),
                math.sin(math.radians(e)))) for e in ELEVATIONS for a in azs]
eps, dist = max(radius * 1e-4, 1e-4), radius * 6
step = max(1, len(polys) // MAX_FACES)
seen_t, total_t, hidden = 0, 0, {}
for idx in range(0, len(polys), step):
    pts = [verts[i] for i in polys[idx]]
    n = geometry.normal(pts)
    c = sum(pts, Vector()) / len(pts)
    name, t = owner[idx]; total_t += t
    vis = any(n.dot(d) > 0.02 and bvh.ray_cast(c + n * eps + d * eps, d, dist)[0] is None for d in dirs)
    if vis:
        seen_t += t
    else:
        hidden[name] = hidden.get(name, 0) + t
hid = total_t - seen_t
print(f"tris checked {total_t} (every {step}), never visible {hid} = {100 * hid / max(total_t, 1):.1f}%")
for name, t in sorted(hidden.items(), k

*(truncated for brevity)*

---


## bpy script pitfalls
*Source: `LobzyJay` | signal=31.8*

**Context errors.** Many `bpy.ops` operators require a specific context (Object mode, Edit mode, a specific area type). Calling an operator in the wrong context either silently fails or raises a `RuntimeError`. Always set context explicitly before calling operators:

```python
# ensure object mode before most bpy.ops.object calls
bpy.ops.object.mode_set(mode='OBJECT')
```

**Active object vs. selection.** Many operators act on `bpy.context.view_layer.objects.active`, not on a selection. Set both explicitly:

```python
obj = bpy.data.objects["MyObject"]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
```

**Dependency graph staleness.** After modifying an object's data, read computed properties (world matrix, modifier results) only after updating the dependency graph:

```python
bpy.context.view_layer.update()
# or
bpy.context.evaluated_depsgraph_get()
```

**Edit mode mesh access.** In Edit mode, the mesh must be accessed via bmesh, not `bpy.data.meshes`. Regular mesh data is not updated until you exit Edit mode.

**Material slot assignment vs. material creation.** Two separate steps. Creating a material does not assign it. Assigning a slot index that doesn't exist will fail.

```python
# safe material assignment
mat = bpy.data.materials.get("MyMat") or bpy.data.materials.new("MyMat")
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
```

---

---


## Geometry nodes
*Source: `codepawl` | signal=29.5*

**Scatter with masks, exposed controls and wind**: one ground plane, several instance systems, controls in the modifier panel.
- Steps (5.2 route; the 2.92 video used Point Distribute and Point Instance on a Point Cloud object, replaced in 3.0): Geometry Nodes modifier on Ground. Group Input Geometry > Distribute Points on Faces (Random: Density 125 for grass; Poisson Disk with Distance Min for rocks, Density Max about 0.15) > Instance on Points; Instance from Collection Info (Separate Children and Reset Children on) with Pick Instance on, or Object Info for one asset.
  Rotation: Random Value Float Min 0.15 Max 0.75 into Rotate Instances (grass: only Z, tiny tilt 1). Scale: Random Value Min 0.3 Max 0.6 (rocks 0.1 to 1, flowers about 0.35, Density 0.25). Join Geometry with the ground. Grass density needs big numbers: a Math Multiply 50 after Density.
  Wind: Noise Texture 3D (Scale 1, Detail 0) added to Position (Vector Math Add), Subtract and Math Add 0.5 to lessen it; a Value node with `#frame` > Multiply (1 on, 0 off) > Divide (24 windy, 48 subtler) > into the noise Position. Today a Scene Time node can replace the `#frame` driver (inferred, untested).
  Make it a preset: drag each value onto Group Input and name it in the group Interface panel: Grass Collection, Selection, Scale Min and Max, Rotate Min and Max, Animation (0 to 1), Animation Speed (default 48, min 0, max 10000). Mask: a vertex group named Veg (case sensitive) on Ground, painted weights, into the Selection or Density Factor; clear zones get weight 0.
  Ctrl+A apply rotation and scale on every source object first or instances sit tilted.
- Principle: distribute points, give them random scale and rotation, instance an object on each point; every random range is a modifier input.
- Other tools: three.js InstancedMesh with a density mask texture; Unity and Unreal foliage tools, Unreal PCG; Godot MultiMeshInstance3D.
- Pitfall or use when: a higher Animation Speed number means slower wind. Poisson Disk stops overlapping rocks. Legacy alternative: a Hair particle system with Render As Object (Scale 0.05, Scale Randomness 0.5, Rotation on, Phase 1) is quick but legacy. Scatter on Surface painterly grass is in environments.md.

**Mesh from image alpha**: turn an alpha-cut leaf into low-poly geometry.
- Steps: Image > Mesh Plane with the leaf PNG. New Geometry Nodes modifier: Image Texture with the leaf, Vector from a Group Input Vector (pick the UV map in the modifier panel). Group Input Geometry > Subdivide Mesh (Level 9) > Delete Geometry (Point, All) with Selection from the image Alpha through Map Range (To Min and To Max flipped). Apply (about 183k verts), Decimate Ratio 0.01,
  Proportional Editing and G Z to curve it, Decimate again, Solidify for thickness.
- Principle: delete the transparent points of a dense grid, then decimate to a clean outline.

**New Array modifier and Curve to Tube**: gizmo-driven replacements for Array and curve bevel.
- Steps: Add Modifier > Generate > Array (the old one is Array (Legacy)): shape Line, Circle, Curve or Transform. Circle example: Count Method Distance, Angular Distance 34.7, Central Axis Z, Sweep Angle 90, Radius 3.12 m, Realize Instances on, Align Rotation. Randomize Transform is its own modifier that works on instances above it (flip doubles variety from 5 planks). Instance on Elements instances on points, edges, faces or corners.
  Generate > Curve to Tube: Scale 0.08 m, Profile Round, Resolution 8, Shade Smooth, Resample Evaluated, Caps on, UV Map on so a fabric material follows the tube; Custom profile uses another curve.
- Principle: the old logic is now a node group with exposed controls, so downstream modifiers can chain.

**Free Normal blend (Set Mesh Normal)**: weld a part onto a surface visually, no remesh.
- Steps: Geometry Nodes modifier on the part, group "Free Normal". Normal (this object) into Mix A (Vector, Uniform, Clamp Factor on). Object Info (Relative, the target) Geometry into Sample Nearest Surface (Vector) with a Normal node as Value, into Mix B. Set Mesh Normal on the geometry line: mode Free, domain Face Corner, Custom Normal from the Mix result.
  Limit to the seam: Geometry Proximity (target Faces) Distance into Map Range (Clamp) Result into Mix Factor; lower From Max (about 0.25) until only the seam blends. Optional: a Shrinkwrap modifier (Nearest Surface Point, On Surface, Offset 0) with a vertex group. Smooth by Angle (60 degrees) after it.
  Make a tool: drag the target object

*(truncated for brevity)*

---


## 11. Growth loop: measure -> find what wins -> learn -> update this skill -> ship
*Source: `Harishisonline` | signal=29.5*

Run it when the person asks how the channel is doing, to check reach, what others do better, to grow or monetize, "run the
growth loop", every Monday, and 48 h after each post. Full instructions: `references/GROWTH_LOOP.md` (Project instructions).
The goal is a monetized channel, so every step ends in a decision that moves a monetization number.

**Self-learning loop (kit v6.0, owner 2026-11-19; `~/RobloxStories/docs/GROWTH_LOOP.md` section 9):** a scheduled task
"RBLX weekly self-learning loop" runs every Monday 10:17 IST on the Mac:
- `tools/growth_scan.py --discover` writes the roster and our channel, this week's outliers, title and script profiles,
  new candidate channels -> `~/RobloxStories_tmp/research/growth/<date>/GAPS.md` + `CHANNEL_LOG.md`.
- `tools/v6_selftest.sh` = the test cases: every gate must still pass the viral references and judge our latest episode.
- It self-updates measured thresholds, the roster, experiments and lessons, logging each in LESSONS + CHANGELOG with
  evidence. It proposes (never applies) SKILL.md, narrator, music, runtime, ending and caption changes.
- It writes the weekly white card to the Project as `knowledge/WEEKLY_<date>.md`.
- Honest pace: YPP tier 1 needs 500 subs + 3M qualified Shorts views in 90 days. From 27 subs, 2 weeks would need
  ~214k views a day, i.e. a breakout, so the loop maximises breakout chances (more gated uploads, the biggest gap
  closed each week, 2 follow-ups within 48 h of any Short above 5x our median) and never promises a date.

1. **Measure our reach (never invent a number).** Windsor.ai connector (`get_connectors` -> Instagram `17841479901972435`,
   YouTube `91882`; `get_fields` before `get_data`), YouTube Studio / Instagram Insights screenshots the person gives, and
   `yt-dlp -J` on our own Shorts. Per video: views 48 h and 7 d, reach, average watch time and % watched, 3-s skip or
   swiped-away, likes, comments, shares/sends, saves, follows. Append to `CHANNEL_LOG.md`. Re-verify the YPP and Instagram
   thresholds on the official help pages each cycle and report "X / target (%)" and the 90-day pace.
   **"Stayed to watch"** (Shorts feed: viewed vs swiped away) is the number that gets a Short recommended; Shorts have no
   thumbnail click-through in the feed. Windsor does not expose it: ask for the YouTube Studio Shorts screenshot, and use
   `engaged_views / views` as a proxy (2026-11-17: 54-72 %) plus Instagram `media_reel_skip_rate` (18-39 %).
2. **Is it good?** Compare each funnel stage with our median and the peers. Baseline 2026-11-17: IG skip 18-39 %, 33-42 %
   watched, ~0 shares and 0-1 comments per video, IG reach 1.1-1.4k, YT 28-1,426 views; peers in this niche reach 2-25M with
   tens of thousands of likes. Name the **one weakest stage** (stop, hold, share, talk, convert, volume). If any stage is
   below the peer level, go to steps 3-4 aimed at that stage (weak stop -> study first 3 s; weak hold -> beat maps and pace;
   no shares -> endings and emotional payoffs).
3. **Compare ourselves with the benchmark, side by side.** In the same Gemini task chat, give our two latest public
   Shorts and two benchmark Shorts as `/watch?v=` links and ask for: score /10 for each on first 3 s, premise, voice,
   pace/dead air, animation smoothness, faces, camera, overlays/captions, music/SFX, ending, title, look; the biggest gap
   with a timestamp from OUR video; the exact fix; the top 5 gaps ranked by views lost; and why viewers swipe in our
   first 3 s. If the answer is only a summary, ask it to "write the full result here in the chat". Check every claim you
   can by measurement (words/s and silences from `words.json`, cuts with ffmpeg scene detection, outro length, a 0-3 s
   frame strip you look at) and mark the rest "Gemini". 2026-11-17 result: `RESEARCH_2026-11-17_gap_vs_dripdyl.md`.
   To let Gemini judge our production code, give it the public raw GitHub URLs of the repo files
   (`https://raw.githubusercontent.com/Harishisonline/rblx-animates-skill/main/...`). Its Connected Folders did not reach
   the web chat, github.com pages made it ask for a sign-in, and on a later turn raw URLs were blocked too: then paste the
   key code excerpts into the chat.
4. **Find and learn from videos that already win it:** section 2 (outliers, yt-dlp numbers, Gemini Task chat). Write each
   finding as `rule | evidence (IDs + numbers) | level | test | decision rule`. Levels: proven (our own test won) > observed
   (3+ independent channels) > hypothesis.

*(truncated for brevity)*

---


## The 3D-form pass (Phase 3) — differentiating cross-section along the length
*Source: `colinurbs` | signal=27.4*

A silhouette-extruded mesh is a constant-section prism: right outline, no thickness
variation. Turn it into real form by making the cross-section vary correctly along the
primary axis. (For **revolution** the form is already 3D — refine the profile instead. For
**array**, do this on the unit cell.)

**1. Segment with loop cuts at section transitions.** One loop pair per place the section
changes; loop *spacing* sets transition sharpness (tight = hard step, spaced = smooth
taper).

```python
import bmesh
bm = bmesh.new(); bm.from_mesh(ob.data)
# cut a loop ring by bisecting across the primary axis at world x = X0
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(X0,0,0), plane_no=(1,0,0),
                       clear_inner=False, clear_outer=False)
bm.to_mesh(ob.data); bm.free()
```

**2. Set the envelope** (match the second length-containing view). Select each region's
bounding loops and reshape on the **secondary** axis only — scale for a uniform
widen/narrow, move verts for a shaped edge. Pivot at the region center; **do not** let a
primary-axis component creep into the transform or the primary silhouette drifts. Gate:
`extent_profile(ob, along=<primary>, measure=<secondary>)` should now vary station-to-
station (no longer flat), and that view's IoU ≥ 0.90.

**3. Shape the cross-section** (match the end view) — loft/bridge between station loops, the
clean method for a section that changes *shape*:

```python
import bmesh, math
bm = bmesh.new(); bm.from_mesh(ob.data)
# after shaping each station loop to its target section, delete the faces spanning
# between two stations, leaving two open loops, then bridge them:
faces_between = [f for f in bm.faces if X0 < f.calc_center_median().x < X1]
bmesh.ops.delete(bm, geom=faces_between, context='FACES')
loops = [e for e in bm.edges if e.is_boundary]          # the two open rings
bmesh.ops.bridge_loops(bm, edges=loops)                 # quad bridge that interpolates
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(ob.data); bm.free()
```

Scaling slab segments leaves a faceted, blocky result; bridging *defined* sections gives
quad topology that flows along the form. Gate on the end-view IoU (section mask) or
`extent_profile` on the second secondary axis.

**4. Compound / organic form last** — swells and double-tapers via proportional editing
(`bmesh` vertex moves weighted by distance) once the blocky sections gate good.

Throughout: `mesh_report` after each step, and **re-run the primary-view `silhouette_iou`
as a regression gate** — if it dropped, a transform pivot or a stray primary-axis component
moved geometry you'd already matched; undo and redo the edit on the secondary axis only.

---

---
