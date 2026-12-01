# 3d-blender — Grease Pencil And Claymation

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `992` domain files across `61` repos).

## Tested demo
*Source: `qualixar` | signal=37.8*

This is the look from `art-forms/looks.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=cel-shaded` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'cel-shaded': { kind: '3d', fps: 12, setup(THREE, scene, camera) {
    // light in three hard bands (a tiny gradient texture with no smoothing) and an outline made from a second, inside-out copy
    scene.background = new THREE.Color('#ffd9a8');
    const ramp = new THREE.DataTexture(new Uint8Array([70, 150, 255]), 3, 1, THREE.RedFormat); ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.needsUpdate = true;
    const group = new THREE.Group(), ink = new THREE.MeshBasicMaterial({ color: '#17131c', side: THREE.BackSide });
    const add = (geo, col, x, y, z) => { const m = new THREE.Mesh(geo, new THREE.MeshToonMaterial({ color: col, gradientMap: ramp })); m.position.set(x, y, z); const o = new THREE.Mesh(geo, ink); o.scale.setScalar(1.06); m.add(o); group.add(m); return m; };
    add(new THREE.SphereGeometry(1, 48, 32), '#3f7fd6', 0, 0, 0); add(new THREE.ConeGeometry(0.7, 1.5, 40), '#ff5a5f', 0, 1.5, 0); add(new THREE.TorusGeometry(1.5, 0.16, 20, 80), '#ffd23f', 0, 0, 0).rotation.x = 1.2;
    scene.add(group); const sun = new THREE.DirectionalLight('#ffffff', 3); sun.position.set(4, 5, 5); scene.add(sun, new THREE.AmbientLight('#8a7fb5', 0.9));
    camera.position.set(0, 1, 7.5); camera.lookAt(0, 0.4, 0);
    return { group };
  }, draw(s, t) { const ts = held(t, 12); s.group.rotation.y = ts * 1.4; s.group.rotation.z = Math.sin(ts * 2) * 0.12; s.group.position.y = Math.sin(ts * 2.5) * 0.25; } },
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
    return { mesh, cells, m: new THREE.Matrix4()

*(truncated for brevity)*

---


## 8.A Typography & lyric motion
*Source: `EGSECDA` | signal=35.8*

#### T01 · 一画ずつ — stroke-order write-on
- **Look:** the character writes itself in true stroke order, with brush or pencil tapering, and then settles into the real font glyph.
- **When:** title card; the first line of each verse; memory lines (R4 hand fonts). It's calm and intimate. Never in fast choruses, except for a single キメ kanji.
- **How:** KanjiVG stroke paths (109×109 space) → `Path2D`. Draw each stroke partially with `setLineDash([drawn, len+1])`, round caps, width ≈ 5.5/109 em (pencil) or taper width along the stroke for brush (draw 8–12 sub-segments with decreasing width). Measure lengths once with `SVGPathElement.getTotalLength()`. At the end, crossfade (3 frames) to the actual font glyph (KanjiVG strokes are skeletons, not the font's shapes). Fallback without KanjiVG: an opentype.js outline drawn with a dash offset, then the fill wipes in.
- **Beat:** 60–120 ms per stroke plus 20 ms gaps, whole character ≤ 1 beat. The **last stroke ends on the vocal onset**. Add a 1-frame hold at each tome/hane.

```js
// Draw a partially written character from KanjiVG strokes. p: 0..1 overall progress.
// strokes: Path2D[] in 109x109 space; lens: matching stroke lengths.
function drawStrokeOrder(ctx, strokes, lens, p, x, y, size, width = 5.5) {
  const total = lens.reduce((a, b) => a + b, 0);
  let budget = p * total;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(size / 109, size / 109);
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.lineWidth = width;
  for (let i = 0; i < strokes.length && budget > 0; i++) {
    const drawn = Math.min(budget, lens[i]);
    budget -= lens[i];
    ctx.setLineDash([drawn, lens[i] + 1]);
    ctx.lineDashOffset = 0;
    ctx.stroke(strokes[i]);
  }
  ctx.restore();
}
```

#### T02 · 一文字ずつ — per-mora pop
- **Look:** each character pops in (scale 0 → 1.12 → 1, y +8 % → 0, alpha 0 → 1) with a stagger.
- **When:** default lyric entrance in verses and pre-choruses.
- **How:** per-glyph transform. Use `backOut(1.4)` over 4–6 frames, quantised to 12 fps. Particles (助詞) enter smaller and faster.
- **Beat:** stagger = per-mora vocal onsets if the lyric agent provides them, else `min(beat/4, lineDur/n)`.

#### T03 · 巨大一文字 — monument kanji (見切れ)
- **Look:** a single kanji at 110–160 % of frame height, cropped by the edges. It's a wall or a window, not something to read.
- **When:** chorus downbeats; section starts. The kanji is the line's key word (残・光・影・夕・灯・踏).
- **How:** Canvas: build the glyph path (opentype.js) or `fillText` into an offscreen mask. `globalCompositeOperation='source-in'` to fill it with a texture, video or scene (e.g. the sunset inside 光). Drift the scale 1.00 → 1.04 across the phrase with `sineInOut`. Pair it with small R2 lyric text for scale contrast.
- **Beat:** appears on the downbeat (−1 frame); micro scale kick `+0.01·pulse`.

#### T04 · 文字くぐり — zoom through a glyph's counter
- **Look:** the camera zooms into a character until one of its enclosed counters (口 日 目 回 田 国 間) fills the frame, and that counter is a window onto the next shot.
- **When:** section transitions; verse → pre-chorus.
- **How:** render the glyph as a mask FBO and pick the counter's centre (precompute by flood-filling the glyph's alpha to find inner holes). Animate scale 1 → 40 about that point with `expoIn` (8–14 frames). Composite `mix(A, B, holeMask)`. Motion blur by averaging 4 sub-frame scales.
- **Beat:** the counter covers the frame exactly on the downbeat.

#### T05 · 縦書きの滝 — vertical cascade
- **Look:** vertical columns from right to left, each sliding down 6–10 % into place, like rain on a window.
- **When:** verses, introspective lines, P2/P5.
- **How:** `layoutVertical()` (§6.4); each column enters with `expoOut` over 10 frames, columns staggered by an 8th note; slight alpha gradient at the column head.
- **Beat:** column n starts on 8th n after the phrase start.

#### T06 · ルビの裏声 — ruby as a second voice
- **Look:** the base kanji say one thing while the ruby says another (当て字). The ruby arrives 1 beat late, or the base dissolves and leaves only the ruby.
- **When:** double-meaning key lines: 影/ひかり, 誰そ彼/たそがれ, 残光/きみ (depends on the lyrics).
- **How:** ruby size 0.45–0.5 em, centred on the base span (right side for vertical text). Give the ruby its own timeline and colour (afterimage hue) so it reads as an inner voice.
- **Beat:** base on the vocal onset, ruby on the next beat (or on the held note's end).

#### T07 · 細→太 — weight bloom
- **Look:** a word grows from hairline (100) to bla

*(truncated for brevity)*

---


## Tested demo
*Source: `qualixar` | signal=34.8*

This is the look from `art-forms/looks.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=claymation` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  claymation: { kind: '3d', fps: 12, setup(THREE, scene, camera) {
    // rough, lumpy, matte spheres under soft light. Poses change 12 times a second and wobble a little between holds.
    scene.background = new THREE.Color('#e9d9c4');
    const tex = new THREE.CanvasTexture(grain(256, 256, 31, 255, [128, 128, 128])); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(3, 3);
    const clay = (col) => new THREE.MeshStandardMaterial({ color: col, roughness: 0.92, metalness: 0, bumpMap: tex, bumpScale: 2.2 });
    const lump = (r, seed, mat) => { const geo = new THREE.SphereGeometry(r, 40, 28), p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1 + (hash(i, seed) - 0.5) * 0.045; p.setXYZ(i, p.getX(i) * k, p.getY(i) * k, p.getZ(i) * k); } geo.computeVertexNormals(); return new THREE.Mesh(geo, mat); };
    const body = lump(1, 1, clay('#d2603f')), head = lump(0.62, 2, clay('#e9b88f')), eyes = [-1, 1].map((s) => { const e = lump(0.1, 3, clay('#1c1c1c')); e.position.set(s * 0.22, 0.12, 0.56); head.add(e); return e; });
    const floor = new THREE.Mesh(new THREE.CircleGeometry(6, 48), clay('#b99b78')); floor.rotation.x = -Math.PI / 2; floor.position.y = -1;
    scene.add(body, head, floor, new THREE.HemisphereLight('#fff6ea', '#7a6048', 1.5)); const key = new THREE.DirectionalLight('#fff2dd', 2.2); key.position.set(3, 5, 4); scene.add(key);
    camera.position.set(0, 1.2, 7.2); camera.lookAt(0, 0.5, 0);
    return { body, head, eyes };
  }, draw(s, t) {
    const f = frameOf(t, 12), ts = held(t, 12), hop = Math.abs(Math.sin(ts * Math.PI * 1.2)), sq = 1 - 0.18 * (1 - hop);
    s.body.position.set(jit(f, 1, 0.02), hop * 0.9 + jit(f, 2, 0.015), 0); s.body.scale.set(1 / Math.sqrt(sq), sq, 1 / Math.sqrt(sq)); s.body.rotation.z = jit(f, 3, 0.03);
    s.head.position.set(jit(f, 4, 0.02), 1.42 * sq + hop * 0.9, 0.1); s.head.rotation.set(jit(f, 5, 0.04), Math.sin(ts * 2) * 0.4, jit(f, 6, 0.04));
    s.eyes.forEach((e) => e.scale.setScalar(f % 30 === 14 ? 0.15 : 1));     // a blink that lasts one drawing
  } }
```

To use a look in a HyperFrames composition, drive it from the timeline the way `references/threejs.md` shows: a paused GSAP timeline tweens a plain object's `t` from 0 to the duration with `ease: "none"`, and `onUpdate` calls `draw` with that `t`. Vendor GSAP and three.js into the project first.

---


## Tested demo
*Source: `qualixar` | signal=28.2*

This is the look from `art-forms/looks-toon.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=retro-anime` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'retro-anime': { kind: '2d', fps: 8, draw(g, t, W, H) {
    // an 80s or 90s cel look: hard two-tone shading, banded sunset sky and a striped sun, a lit skyline, a figure from behind with hair and scarf in the wind, film grain and a soft bloom
    const ts = held(t, 8), f = frameOf(t, 8), sunY = lerp(440, 255, easeOut(prog(ts, 0, 3.2)));
    bg(g, W, H, '#ffe9a0');   // every pixel is repainted each frame, so the same time always gives the same picture
    ['#1d0b3d', '#3b1366', '#6a1b8a', '#b3237f', '#e8505b', '#ff8a3d', '#ffc15a', '#ffe9a0'].forEach((c, i) => { g.fillStyle = c; g.fillRect(0, i * 54, W, 56); });
    for (let i = 0; i < 26; i++) if ((f + i) % 5) { const x = hash(i, 1) * W, y = hash(i, 2) * 160, r = 1.5 + hash(i, 3) * 2; g.fillStyle = '#fff6d8'; g.fillRect(x - r, y - 0.5, 2 * r, 1); g.fillRect(x - 0.5, y - r, 1, 2 * r); }
    g.save(); g.beginPath(); g.arc(480, sunY, 140, 0, TAU); g.clip(); g.fillStyle = '#ffe27a'; g.fillRect(0, 0, W, H); g.fillStyle = '#ffb347'; g.fillRect(0, sunY + 12, W, H);   // the sun: a hard shadow tone below
    for (let k = 0; k < 7; k++) { g.fillStyle = '#ff8a3d'; g.fillRect(0, sunY + 24 + k * 19, W, 2.5 + k * 2.4); } g.restore();   // slits of sky cut across it
    const city = (base, minH, maxH, col, win, seed, step) => { for (let x = -10, i = 0; x < W; x += step * (0.7 + hash(i, seed) * 0.8), i++) { const w = 34 + hash(i, seed + 1) * 52, h = minH + hash(i, seed + 2) * (maxH - minH); g.fillStyle = col; g.fillRect(x, base - h, w, h + 60); if (hash(i, seed + 3) > 0.6) g.fillRect(x + w / 2 - 1, base - h - 26, 2, 26); if (win) for (let wy = base - h + 10; wy < base - 8; wy += 15) for (let wx = x + 7; wx < x + w - 8; wx += 12) if (hash(wx | 0, wy | 0, seed) > 0.5 && (f + wx) % 13 !== 0) { g.fillStyle = '#ffd35a'; g.fillRect(wx, wy, 5, 7); g.fillStyle = col; } } };
    city(430, 40, 120, '#4a1a6e', true, 11, 58); city(470, 28, 78, '#1b0b2e', true, 21, 70);
    g.fillStyle = '#0f0620'; g.fillRect(0, 462, W, 80); g.fillStyle = '#ff8a3d'; g.fillRect(0, 462, W, 3);   // the rooftop, with a rim of sunset light
    const bloom = g.createRadialGradient(480, sunY, 20, 480, sunY, 330); bloom.addColorStop(0, 'rgba(255,220,130,.5)'); bloom.addColorStop(1, 'rgba(255,160,90,0)'); g.save(); g.globalCompositeOperation = 'lighter'; g.fillStyle = bloom; g.fillRect(0, 0, W, H); g.restore();
    const sway = Math.sin(ts * 3.2) * 5, wave = (i, k) => Math.sin(ts * 4.5 + i * 0.8 + k) ;
    g.save(); g.translate(330, 472); g.scale(1.0, 1.0);   // a figure from behind in a jacket, standing on the roof edge: about 45% of the frame's height
    for (const [d, ax, ay] of [[-1, -22, -100], [1, 22, -100]]) { const kx = d * 24; celPart(g, [[ax - 15, ay], [ax + 15, ay], [kx + 12, -4], [kx - 12, -4]], '#2a3068', '#171b40', '#ff9a63', 0.55); celPart(g, [[kx - 16, -6], [kx + 16, -6], [kx + 22 * d, 8], [kx - 14 * d, 8]], '#12122e', '#0a0a1c', '#ff9a63', 0.5); }   // legs and shoes
    celPart(g, [[-50, -178], [50, -178], [42, -98], [46, -88], [-46, -88], [-42, -98]], '#2f4bb5', '#1d2d78', '#ffb36b', 0.52);   // the jacket, wider at the shoulders and flared at the hem
    celPart(g, [[-28, -178], [-18, -204], [18, -204], [28, -178], [0, -170]], '#27408f', '#17265a', '#ffb36b', 0.5);   // a raised collar
    celPart(g, taper([[-46, -172], [-62, -132], [-40, -98]], 12, 10), '#2f4bb5', '#1d2d78', '#ffb36b', 0.55); celPart(g, [[-48, -106], [-34, -92], [-30, -104], [-44, -114]], '#e2a381', '#a8704f', '#ffb36b', 0.5);   // the left arm, hand in a pocket
    celPart(g, taper([[48, -172], [66, -132], [60, -92]], 12, 10), '#2f4bb5', '#1d2d78', '#ffb36b', 0.3); disc(g, 60, -86, 9, '#e2a381');   // the right arm hanging, a fist
    celPart(g, [[-10, -204], [10, -204], [12, -190], [-12, -190]], '#e2a381', '#a8704f', '#ffb36b', 0.5);   // the neck
    for (let i = 0; i < 2; i++) {   // the scarf: a wrap at the collar and two tails streaming to the right
      const tail = Array.from({ length: 9 }, (_, j) => [14 + j * 21, -192 + i * 8 + wave(j, i * 1.4) * (4 + j * 1.6) + j * 1.

*(truncated for brevity)*

---


## Blur plus alpha Levels (goo) smoke from plumes
*Source: `codepawl` | signal=27.0*

- Makes: round, merged cartoon smoke, steam or clouds from shape layers.
- AE: narrow pillar; plumes (not perfect circles) animate Position and Scale up it, path bent with Convert Vertex, trimmed at 14 s (Alt+]), duplicated and offset about 2 s with varied shapes. Comp 20 s: first 10 s build up, 10 to 18 s is the loop; select everything, Ctrl+D, move 8 s and 16 s later. On the pre-comp: Gaussian Blur 100, then Levels with Channel = Alpha, drag the outer triangles to the middle (frame values: Input Black 114, Input White 119, Output White 255; leave a tiny gap to avoid aliasing). Make the pre-comp larger than the comp so the blur does not eat the top edge. Holes ("armpits"): shape layers parented to their plume, blend Silhouette Alpha, scale about 50% to 150% over life, four copies. Stroke: duplicate the comp, Vegas (Generate): Stroke Image Contours, Segments 32, Length 1.0, Rendering Transparent; lower the bottom copy's opacity. Finish with an adjustment layer Posterize Time 12. The same comp works as a matte for a blur adjustment layer.
- Principle: blur then threshold the alpha merges shapes into blobs (more blur, rounder); subtract holes where smoke pulls away to keep volume.
- Free: SVG goo filter: `feGaussianBlur` then `feColorMatrix` values `1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 20 -9` (CSS goo uses the same). Proved 2026-11-07: `stdDeviation` 22 on 40 to 90 px ellipses merged them into one hard-edged plume like Ben's frame; set the filter box to `x=-50% y=-50% width=200% height=200%` and `color-interpolation-filters=sRGB`. Blender compositor: Blur then Color Ramp on alpha. Fusion: Blur plus Color Curves or Threshold on alpha (untested).
- Pitfall: crushing Levels fully aliases; clouds poke at the top edge.
- Check: verified [Blur 100 and Levels, Hole layers on Silhouette Alpha].

---


## 1.3 The shape of a stroke
*Source: `BaselAshraf81` | signal=25.5*

1. **Smoothing.** Pass the control points through a centripetal Catmull-Rom spline and resample it about every 2.2 px. Give 4 to 12 control points per stroke. More points make a stiff line.
2. **Pressure.** The width swells toward the middle and drifts slowly along the line by plus or minus 20 percent, about one swell every 42 px. Three profiles:
   - swell (default): thin, full, thin.
   - flick: heavy start, long thin tail. Hair tips, lashes, splashes, speed marks, the tail of a brow.
   - press: thin start, heavy end. A line that lands on a corner or tucks under a form.
3. **Pointed ends.** Every open stroke ends in a point. The start taper takes 22 percent of the length (at least 3 px, at most 46 px). The end taper takes 32 percent (at least 4 px, at most 70 px). No round or square caps.
4. **Wobble.** The centre line drifts sideways by up to 0.5 px, slowly, about one wave every 64 px. The finest strokes use 0.35 px. It reads as a steady hand, never as a zigzag. Never above 1 px.
5. **Closed outlines.** Ink them as 2 or 3 strokes that meet with small overlaps, the way an inker lifts the pen. Never one perfect loop. `d.contour` does this.
6. **Corners.** Characters, props and anything organic stay fully smooth. Sets keep the corners that turn more than about 50 degrees (wall corners, gables, window frames, table edges), so buildings do not melt into blobs. The kit does this with `Set(corner=50)`; characters use none.

---


## Universal constants
*Source: `Ayan200712` | signal=25.0*

True across every archetype — treat these as rules unless you have a reason:
- 9:16, 1080×1920, 30 fps; 45–90 s (60 s is the sweet spot for stories).
- **Narration starts at 0.0 s** and covers 94–99 % of the runtime; ends ≤ 1.5 s before the final frame.
- **Nothing is animated on twos.** Everything moves at a smooth 30 fps; no shot is ever fully static
  (slow push, drift, idle bob).
- Captions: centred, vertical centre at **≈ 68–72 % of frame height** (above the Shorts UI, below faces),
  1–3 words per card (up to ~6 when building word by word), white with dark outline and/or shadow.
  Top ~15 % and bottom ~20 % of the frame stay free of important content (platform UI).
- Every concrete noun in the narration gets a visual. A muted viewer should follow the story.
- Mastered to **−14 LUFS integrated**, true peak ≤ −1 dBTP (13 of 15 references land at −14.0 ± 0.7).
- No intros, no logos, no "thanks for watching". The ending is designed to loop.

---


## Tested demo
*Source: `qualixar` | signal=23.4*

This is the look from `art-forms/looks-3d.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=toon-3d` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
  'toon-3d': { kind: '2d', fps: null, draw(g, t, W, H) {
    // solid forms lit from the upper left and cut into three flat shading bands, with a thick ink line round every silhouette and a printed-comic feel: halftone shadow, hatching, paper grain
    const L = norm3([-0.5, 0.7, 0.6]), tilt = 0.5, back = g.createLinearGradient(0, 0, 0, H); back.addColorStop(0, '#ffd9a0'); back.addColorStop(0.55, '#ffe8c2'); back.addColorStop(0.55, '#f2d3a0'); back.addColorStop(1, '#e8bd84'); g.fillStyle = back; g.fillRect(0, 0, W, H);
    g.fillStyle = 'rgba(214,120,90,.35)'; halftoneDots(g, [0, 0, W, 150], 9, (x, y) => 1 - y / 150);
    g.lineJoin = 'round'; g.lineCap = 'round';
    const shadow = (x, y, rx) => { g.fillStyle = 'rgba(90,50,110,.45)'; g.beginPath(); g.ellipse(x + rx * 0.35, y, rx, rx * 0.28, 0, 0, TAU); g.fill(); };
    const solid = (verts, faces, base, cx, cy, S, a) => {
      const pts = verts.map((v) => turn(v, a, tilt)), out = faces.map((f) => { const n = turn(f.n, a, tilt), p = f.v.map((i) => pts[i]); return { n, p, d: p.reduce((s, q) => s + q[2], 0) }; }).filter((f) => f.n[2] > 0).sort((u, v) => u.d - v.d);
      for (const f of out) { const v = dot3(f.n, L), scr = f.p.map(([x, y]) => [cx + x * S, cy - y * S]); polyFill(g, scr, band3(base, v), INK, 5.5); if (v <= 0.1) { g.save(); path(g, scr); g.clip(); g.globalAlpha = 0.35; lines(g, [cx - S * 2, cy - S * 2, cx + S * 2, cy + S * 2], 0.8, 7, 1.6, INK); g.restore(); } }
    };
    const cube = [[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], cf = [{ v: [4, 5, 6, 7], n: [0, 0, 1] }, { v: [1, 0, 3, 2], n: [0, 0, -1] }, { v: [5, 1, 2, 6], n: [1, 0, 0] }, { v: [0, 4, 7, 3], n: [-1, 0, 0] }, { v: [7, 6, 2, 3], n: [0, 1, 0] }, { v: [0, 1, 5, 4], n: [0, -1, 0] }];
    const pyr = [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1], [0, 1.3, 0]], pf = [{ v: [3, 2, 4], n: norm3([0, 0.5, 1]) }, { v: [2, 1, 4], n: norm3([1, 0.5, 0]) }, { v: [1, 0, 4], n: norm3([0, 0.5, -1]) }, { v: [0, 3, 4], n: norm3([-1, 0.5, 0]) }];
    shadow(250, 420, 110); solid(cube, cf, [226, 70, 52], 250, 330, 78, t * 0.8);
    shadow(700, 430, 100); solid(pyr, pf, [246, 200, 50], 700, 350, 86, -t * 0.6 + 0.4);
    const by = 330 - Math.abs(Math.sin(t * 2.2)) * 60, R = 92, bx = 480; shadow(bx, 440, 80 - (330 - by) * 0.2);
    g.save(); g.beginPath(); g.arc(bx, by, R, 0, TAU); g.clip(); g.fillStyle = band3([52, 112, 224], -1); g.fillRect(bx - R, by - R, 2 * R, 2 * R); g.fillStyle = band3([52, 112, 224], 0.3); g.beginPath(); g.arc(bx - 0.28 * R, by - 0.3 * R, 0.94 * R, 0, TAU); g.fill(); g.fillStyle = band3([52, 112, 224], 0.9); g.beginPath(); g.arc(bx - 0.4 * R, by - 0.42 * R, 0.6 * R, 0, TAU); g.fill();
    g.globalAlpha = 0.4; g.fillStyle = INK; halftoneDots(g, [bx - R, by - R, bx + R, by + R], 7, (x, y) => clamp(((x - bx) + (y - by)) / (1.4 * R))); g.restore();
    g.fillStyle = '#fff'; g.beginPath(); g.ellipse(bx - 0.46 * R, by - 0.5 * R, 0.16 * R, 0.09 * R, -0.7, 0, TAU); g.fill();
    g.strokeStyle = INK; g.lineWidth = 6.5; g.beginPath(); g.arc(bx, by, R, 0, TAU); g.stroke();
    speckle(g, W, H, 4, 36, [120, 80, 50]);
  } }
```

To use a look in a HyperFrames composition, drive it from the timeline the way `references/threejs.md` shows: a paused GSAP timeline tweens a plain object's `t` from 0 to the duration with `ease: "none"`, and `onUpdate` calls `draw` with that `t`. Vendor GSAP and three.js into the project first.

---


## 1. Spec: write SPEC.md before any code
*Source: `qualixar` | signal=22.5*

SPEC.md is the contract you will check against. It has six parts:

1. **Delivery**, as a table. If the brief is silent, use these defaults and say so:

   | Item | Default |
   |---|---|
   | File | `final.mp4` in the project root |
   | Frame | 1920x1080 (16:9). Vertical briefs: 1080x1920 |
   | Frame rate | 30 fps |
   | Duration | exactly what the brief says, to the frame |
   | Video | H.264, yuv420p |
   | Audio | AAC, 48 kHz, stereo, -14 LUFS integrated, true peak at or below -1 dBTP. Silent only if the brief says silent (still include a silent track) |

2. **Exact text.** Every word that appears on screen, copied character for character from the brief. Spelling, capitals and punctuation are part of the spec.
3. **Look.** Palette as hex codes, one or two typefaces, background, the mood in five words or fewer. If the brief names an art form or describes a look ("claymation", "like a paper cut-out", "anime", "hand-drawn"), name it here with its cadence: see **Art forms** below.
4. **Beat sheet.** Time ranges (`0.0-2.0 s`), what is on screen, what moves, and where the one hero moment lands. Something must be visible by 0.3 s. The final message holds for the last 1.5-2.5 s.
5. **Tool choice** (section 2) and one sentence on why.
6. **Done when.** One checklist line per requirement in the brief, each one checkable by a command or by looking at a named frame: "`final.mp4` is 12.0 s", "at 9.5 s the words FINISH SOMETHING TODAY are fully on screen, nothing cut off".

If the brief leaves a choice open, make it, write it under **Decisions** in SPEC.md, and continue. Ask the user only when the gap makes the video impossible.

A blank spec to copy is in `templates/SPEC.md`.

If the brief names a kind of video (explainer, maths, tutorial intro, skit, Short or Reel, data story, launch, logo sting, lyric video) or is vague about structure, read `references/formats.md` first and use its beat sheet, route and checks for that format. Vertical videos have safe zones; that file lists them.

---


## Sound and music
*Source: `VisualxIntelligence` | signal=19.0*

- **Generators ignore requested keys**, treat tempo as a hint (some within ~1–2 %, some ignore it) and never follow a
  varying tempo: measure key, tuning and tempo of every take (`sound-design.md` §5).
- A measured tuning offset (+20 cents) failed to reproduce on a second method; the music was at A440. Cross-check a
  surprising number before tuning anything to it.
- `rubberband -M <timemap> -D <dur>` can print "NaN … no time stretch will happen" and silently drop the time map AND
  the `-p` pitch shift. Assert the output's duration and tuning after every call; prefer one constant `-t` stretch.
- An assembler that trimmed the music to its texture stem's length cut the ring-out off. Lengths come from the music.
- A look-ahead limiter delays the master by its look-ahead (ffmpeg `alimiter`, 1 ms = 48 samples at 48 kHz): measure the
  offset against the pre-limiter sum and trim it, or the master is late against the stems and the picture.
- A layer normalised on its loudest event leaves its quieter events below hearing: measure each placed event, or
  normalise each before placing.
- A distilled ("turbo") music model ignored the brief's negative constraints (vocals and keys on an instrumental
  brief); some models end a piece early: ask for longer pieces and use the natural ending.
- Codec residue exposed in a decay ("crunchy", "vibrating") with no clipping: measure HF share, stereo correlation and
  wobble in the tail (`sound-design.md` §8). An AI listener did not hear it; the user did.
- A start texture (surface noise, hiss) left running after the last chord reads as a fault: textures only at starts.
- A video editor's scripting API may set only static clip volume and whole-frame fades (no volume curves, EQ or
  plug-ins): render the mix in code and host the stems.
- Mains hum (50/60 Hz and harmonics) in a room tone clashes with the music's key: notch it, or synthesise any hum in
  key.
- A cloud workflow host's model list can differ from published docs and research: dump its full node list before
  planning (per-node lookups can 404).
- Loudness curves time-stamped at the window's end (a live meter) lag their cause by half a window: analyse with
  centred windows so steps and dips line up with the picture's marks.

---


## Core rules
*Source: `codepawl` | signal=18.9*

1. Work pose to pose. Block the key poses first, then breakdowns, then in-betweens. Use straight ahead only for fire, smoke and loose masses.
2. Block on Constant (stepped) in 3D and on holds in 2D. Switch to Bezier only after the timing reads.
3. Every action gets an anticipation, a small opposite move 3 to 6 frames before it. Realistic styles keep it small, cartoon styles push it.
4. The head leads every turn and notice by 4 to 6 frames. Never stop all joints on one frame: stagger the stops 3 to 6 frames apart.
5. Attached parts (hair, tail, cloth, ears) lag the main mass by 1 to 3 frames. They overshoot at the stop, about 3 frames later.
6. Spacing makes weight. Put the keys close together near the poses (slow in, slow out) and far apart in the fast middle. A fall is faster than a rise.
7. Limbs travel on arcs. Check them with motion paths in 3D and with a drawn path line in 2D. IK paths need breakdown keys to bend.
8. Squash and stretch conserve volume: stretch along the force, squash across it, and keep the contact frame for 2 frames.
9. Pick the pose by silhouette. Hide the interior and check that the pose still reads. Avoid tangents between outlines.
10. Retime with `S` then `X` (timing only). Plain `S` in the Graph Editor scales the values and warps the pose.
11. A loop needs an identical first and last pose, and the last frame is the one before the first. Otherwise the loop pops.
12. Judge timing only at real speed (Sync to Audio, 24 fps with motion blur or on twos). Play it many times between edits.

---


## Line, colour and texture
*Source: `frapay` | signal=18.0*

- **Contour** (`nouContour`, used by `nouShape`): a filled ring of varying weight, thickest where the edge faces down-right and thinning to about 40% on the far side. Outer contours of big forms 4–6.5 px, small parts 2–3 px, everything inside a form (veins, midribs, ring hairlines, barbs) 1–1.6 px.
- **Tapered strokes** (`nouRibbon`, `nouStem`): open lines are filled ribbons, thick at the root and tapering to a hair at the tip; a stem with a colour is that colour inside a contour that is heavier on one side.
- **Flat colour with one tonal step** (`nouShape` `shade`): the second flat is the same outline shifted towards the light, so it sits as a crescent on the shadow side. Never a gradient, never two steps.
- **Chalk** (`nouChalk`): every flat is filled once more with a seeded 256 px tile of paper-coloured flecks, so it looks printed from stone. Tiny parts skip it (`chalk: false`).
- **Paper** (`STYLE.post`): a static cached sheet of fine litho grain and a few stone pits. It does not boil: a print holds still.
- **Lettering** (`nouText`): `NOU_FONT` = `"Cochin", "Big Caslon", "Hoefler Text", "Palatino Linotype", "Book Antiqua", "URW Palladio L", "P052", "Georgia", "DejaVu Serif", serif`, bold caps, tracked 0.14 em, stretched 16% taller, in the line colour, with a hand-drawn whiplash underline that ends in a curl (`nouFlourish`). It lives in the cartouche; it never sits on the picture.

---


## 1.2 Widths at 1080
*Source: `BaselAshraf81` | signal=17.3*

| Line | Peak width | Kit call |
|---|---|---|
| Outer contour of a character, prop or building | 4 to 5 px | `d.contour(pts, w=4.2 to 4.9, strokes=2 or 3)` |
| Interior lines of big forms: jaw line, lapel, coat edge, door frame | 3 to 4 px | `d.ink(pts, w=3 to 4)` |
| Small features: lids, nostrils, ear curl, knuckle creases, buttons | 2 to 3 px | `d.ink(pts, w=2 to 3)` |
| Finest strokes, `#4d140a`, 70 to 85 percent | 1.2 to 2 px | `d.fine(pts, w=1.6)` |
| Texture marks: ticks, dots, dashes | 1.4 to 2.2 px | texture helpers, section 3 |

- No line anywhere peaks above 6 px. The outer contour is at most about 1.5 times the interior lines. Thick, even, sticker-style outlines are the most common way this style fails.
- These widths are on screen, in the finished frame, in every framing. A close-up does not get fatter lines. In the kit, `w` is in output pixels and the renderer draws each part at the zoom it appears at, so a 4.5 px contour stays 4.5 px in a wide shot and in a close-up.

---


## The gotchas: check every frame and every decision
*Source: `BaselAshraf81` | signal=17.2*

- [ ] Thick, even outlines make it sticker art. Contours peak at 4 to 5 px, taper to points, never above 6 px.
- [ ] Normal face proportions read as a generic cartoon. Exaggerate the head; shrink and crowd the features.
- [ ] Long flowing hatch strokes are wrong. Use ticks, dots and dash rows.
- [ ] Two characters with the same silhouette get confused. Change the build, the hat or the hair.
- [ ] A nail past the fingertip makes a claw. Nails stop at the fingertip.
- [ ] A beard or moustache covers a grin unless the smile is wide enough to clear it.
- [ ] Tight close-ups hide hands and raised arms. Pull wider whenever the body acts.
- [ ] The camera never shows past the edge of a set.
- [ ] If the whole drawing shimmers between expressions, a part is not being reseeded.
- [ ] A puppet rig cannot turn a head or change a silhouette. Every pose that changes the outline needs its own drawn part.
- [ ] Never reuse a cast or a set from one story in the next.
- [ ] Captions stay clear of faces and hands.
- [ ] With references: compare side by side at pixel level, give an honest percentage for each, list what still gives it away. Do not round up.

Each item, with how to check it and how to fix it: quality-gates.md section 3.

---


## 1.1 What a line is
*Source: `BaselAshraf81` | signal=17.1*

1. Thin dip-pen ink. Every line is a filled polygon of varying width, made by one ink function. Draw every line with it.
2. Never use SVG `stroke`, canvas `lineWidth`, CSS borders, Blender line art or any other even-width line tool. The kit writes filled paths only. In any other pipeline, search the SVG or markup for `stroke`: it must find nothing.
3. Ink colour is warm sepia-black `#170b08` for every outline and interior line.
4. The finest strokes go dark red `#4d140a` at 70 to 85 percent opacity, so they read as thin ink soaking into the paint. Use them for wrinkles, fold lines, cloth creases, lid creases and hair partings.
5. Never pure black `#000000`, never navy or blue-black, never grey, never a palette colour as an outline.
6. Light marks on dark areas (stars, glints, highlights on a dark coat) are pale fills, not outlines.

---


## Punk Zine Collage
*Source: `kevinbadi` | signal=16.6*

**Family:** Paper & Craft · **id:** `collage-zine`

**Look.** A photocopied cut-and-paste zine spread on off-white copy paper, crushed to high-contrast black toner with speckle and white dropouts. A torn fluoro-pink band is multiplied across the sheet, off-register. Titles are ransom-note letters, each a different magazine face on its own scrap, with typed strips under masking tape, torn halftone scraps with staples and black marker scrawls on top.

**Motion.** The toner texture cycles through four speckle tiles at 8 fps, and ransom letters and marker arrows jitter on that same clock, so the whole sheet boils like cheap stop-motion. A faint grey drum band wanders down the page. Labels and scraps slam down slightly oversized and settle. Each beat is a new photocopy slapped over the last.

**How it explains.** Titles and counters are cut from letter scraps in mixed faces, cases, colours and tilts (paper, black, pink or grey backgrounds). Labels are typewriter strips with a taped corner. Arrows are doubled black marker lines with two barbs. Boxes are torn halftone scraps with tape and a staple. Emphasis is a fat pink loop plus a double underline multiplied over the text. The scene change slams a fresh copied sheet in with a copier flash bar, then yanks it off to the left.

**Palette.** paper `#f2f0ea`, toner `#111111`, spot pink `#ff2e88`, grey `#d8d4cb`, masking tape `rgba(222,204,160,0.72)`, strip fill `#fbfaf6`.

**Fonts.** Ransom letters cycle through Anton, Abril Fatface, Black Ops One, Bebas Neue, Shrikhand, Rubik Mono One, Playfair Display 900 and Special Elite. Special Elite is also the typed label face, and Permanent Marker is listed for scrawl.

**Signature techniques.**
- Per-glyph random font, size, case, background scrap and rotation from a seeded generator, re-jittered on the 8 fps step; long lines are scaled to fit.
- Torn polygons built from jittered edge segments, filled with a coarse halftone dot pattern and a gradient wash.
- Pink spot ink applied with `multiply` compositing.
- Finish stacks a toner tile pattern, overlay grey contrast crush and grain.

**SFX.** beds `tape` and `room`, rapid `paper` rustles, `stamp` as scraps slam down, `type` on strips, `scribble` with the marker medium, `whoosh` + `riser` on the sheet swap, `count` for the numeral, `glitch` on the emphasis, `chime` to resolve.

**When to use it.** Loud, rebellious, anti-polish messaging, hype or manifesto-style pieces, music and youth-culture brands.

---


## Ghost pre-flash of an upcoming element
*Source: `VisualxIntelligence` | signal=16.4*

`dv-ghost-preflash` · accent · energy medium · launch, feature · primitive: GhostPreflash

A huge, faint version of an element that is about to arrive flashes behind the frame for a few frames before the real element lands. **When:** A collage or stop-motion build that should anticipate its next piece. **Avoid:** Clean UI films.

- **Anatomy:** Oversized ghost (5-6x) at 8-15 % strength for 5-8 f; the real element lands 3-11 f later.
- **Timing:** Ghost 5-8 f; real element +3-11 f.
- **Sound:** A whoosh on the flash.
- **Build:** `<GhostPreflash land x y>{element}</GhostPreflash>` (fx/Flashes): the element at 5.5x, 12 %, for 6 f (creeping 8 % larger), ending 6 f before it lands; a stepped run.
- **Materials and numbers:** The ghost can be any layer of the coming shot: a full-frame tinted texture at about 35 % for 10 f, a huge faint line etching at about 10 % and twice its final size for 16 f, a silhouette for 2 f, a coloured glow at 20 % screen over the current plate for 20 f. Small marks can do the same job: corner marks switch to the next shot's accent 4-8 f before the cut, one corner a frame.

---


## 5. Line art: Grease Pencil Line Art vs Freestyle vs inverted hull (all work headless)
*Source: `EGSECDA` | signal=15.0*

| | GP Line Art (`gp_lineart`) | Freestyle (`freestyle_lines`) | Inverted hull |
|---|---|---|---|
| Cost at 1080p, probe scene | **+~0.1 s/frame** (0.8 s/frame total) | **4.1 s/frame** total (CPU stroke render) | ~0 |
| Width | world-space (`radius` in m): thick near, thin far. This reads as natural line weight | constant pixels (`thickness`), with taper modifiers | world-space shell |
| Hand-drawn features | GP Noise modifier `step=2` gives **boiling lines** on twos. Length modifier gives overshoot | Perlin or sinus geometry modifiers, calligraphy | none |
| Separate pass | view-layer `use_pass_grease_pencil`, output "Grease Pencil" (RGBA lines on alpha) | `freestyle_settings.as_render_pass`, output "Freestyle" | no |
| Renders in Cycles | **yes** (GP is drawn over the Cycles image) | yes | yes |
| Verdict | **Default.** Fast, and looks tegaki with boil | Use for clean, technical, uniform lines or when constant pixel width matters | Poor on boxy architecture (almost no visible lines); OK for organic props |

GP width formula (measured): `px ≈ radius × (lens / sensor_width × res_x) / distance`. For example,
r = 0.05 at 9 m with a 24 mm lens gives 3 px at 640 wide, 7 px at 1920 and 15 px at 3840.
The modifier default `radius = 0.0025` is invisible, and so is 0.012. For street shots use **0.04–0.06**;
for a close-up of the text use 0.03 at 35 mm and ~14 m.
Exclude the road plane with `OCCLUSION_ONLY`, which removes its border lines but keeps it
occluding. Exclude wires, markings, clouds, sign text and far cards through
`collection.lineart_usage = 'EXCLUDE'`.

---


## Posterize Time: on twos
*Source: `codepawl` | signal=14.4*

- Makes: smooth digital motion that reads as traditionally animated.
- AE: Effect > Time > Posterize Time, Frame Rate 12 in a 24 fps comp (12.5 in 25 fps, 15 in 30 fps, 6 for chunkier stop motion). On an adjustment layer it steps everything below it; as the first line of an expression, `posterizeTime(6);` steps only that property (the boil but not the art).
- Principle: fewer distinct frames hide tweening, unify layers of different rates, and 12 fps is the traditional hand-drawn rate.
- Free: Remotion `Math.floor(frame/2)*2`; CSS `steps()`; Blender Output Frame Step 2 or Stepped F-curve modifier (Blender 5.x unverified); Fusion Time Speed hold (untested).
- Pitfall: Posterize Time as an effect affects only layers below the adjustment layer.
- Check: verified [Frame Rate 12.0 and 12.5 frames in several comps]. Noise 8% plus Posterize 6 on the stop-motion "Effects" layer verified for the Noise 8% and field; final 6 heard.

---


## Reading Map
*Source: `codepawl` | signal=13.4*

- [Stylized shading, looks, hair and line art](#stylized-shading-looks-hair-and-line-art)
- [Clay and plastic](#clay-and-plastic): clay fingerprint material, clay to plastic toy, Eevee clay preview, soft displacement, stop-motion boil
- [Painterly and brush looks](#painterly-and-brush-looks): faceted normals, brush normal map, outline shell, Compositor Paint Filter (5.2), stroke tracking and layers, Kuwahara in a shader, painterly grass
- [Outlines and line art](#outlines-and-line-art): Line Art modifier, blueprint look, light contour and priority
- [Comic toon shader: cell shade, screen tone, outline, rim light, glow (Eevee)](#comic-toon-shader-cell-shade-screen-tone-outline-rim-light-glow-eevee): scene rig, mask method, cell shade, screen tone, hatch, flat chibi shading, backface outline, rim light, glow, Grease Pencil ink outline
- [Pixel art](#pixel-art): render small, Pixel Blender Kit, pixel texture node
- [Wear, grime and mapping](#wear-grime-and-mapping): dirty vertex colours, edge and cavity masks, positional gradient, mixing two materials, box mapping, displacement setup, Node Wrangler PBR, Principled reference
- [Skin, wax and thickness](#skin-wax-and-thickness): thickness masks, fake SSS with Layer Weight, skin shader with painted blush
- [Glass and transparency](#glass-and-transparency): believable glass, Eevee glass, RGB split glass, Thin Wall, bubbles and tears
- [Fabric](#fabric): sheen and fuzz, cotton character
- [Procedural effects and materials](#procedural-effects-and-materials): Is Camera Ray, rim and falloff, energy trail, toon water, hologram, light rays, speed lines, caustics, flame, rock, wood, coffee, leaf, ground splat, dynamic palette, Raycast
- [Texture painting](#texture-painting): painterly brush, second UV sticker, painted details
- [Hair and fur](#hair-and-fur): Quick Fur stack, needle felt, fabric fuzz, stylized curve hair, feathers, per-strand colour, legacy particle hair, combing, dynamics
- [Add-ons](#add-ons)
<!-- skill-navigation:end -->

---


## Conventions & orientation (record per subject, then hold constant)
*Source: `colinurbs` | signal=13.4*

- **Real-world meters.** 1 Blender unit = 1 m. Model at true size (a handheld object is
  ~0.1–0.3 m, a chair ~0.8 m, a car ~4 m). True scale makes proportions and assembly
  correct.
- **Record the orientation for THIS subject before modeling**, and refer to axes by
  *role* thereafter — never by hardcoded letters:
  - **primary axis** — the object's dominant length/height direction;
  - **up axis**;
  - **view → ortho mapping** — which Blender ortho view each reference image corresponds to.
  - Sensible default the helpers assume: primary/forward = **+X**, up = **+Z**, width along
    **+Y**, model centered on Y=0.
- One reference view is the **primary silhouette** (the most informative — usually the
  side); match and lock it first. The other two ortho silhouettes are brought into
  agreement in the form pass (Phase 3).
- Reference view ↔ image plane ↔ ortho view to judge it (at the default orientation):

  | Reference (what it shows) | Image plane | Ortho VIEW (`set_ortho_view`) |
  |---------------------------|-------------|-------------------------------|
  | Side / primary profile    | XZ          | `FRONT`                       |
  | Top / plan                | XY          | `TOP`                         |
  | Front / end / head-on     | YZ          | `RIGHT`                       |

- Keep reference images **and masks** in a `references/` folder.

---

---
