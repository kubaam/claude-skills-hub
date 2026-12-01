// Kit 3D "macro de día": renderer soleado con desenfoque de lente, cielo con nubes, luz de ambiente, cámara suave, partículas,
// pintor de shingles, etiquetas con línea guía, segmentos de cámara, lluvia y agua que corre. La escena (escena.js) importa todo de aquí.
// Three.js r181 (licencia MIT) desde CDN, con versión exacta.
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.181.0/build/three.module.js";
export { THREE };
export const W = 1080, H = 1920;
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const prog = (t, t0, d) => clamp((t - t0) / d, 0, 1);
export const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
export const sine = x => 0.5 - 0.5 * Math.cos(Math.PI * x);
export const outC = x => 1 - Math.pow(1 - x, 3);
export const bump = (t, a, da, b, db) => sine(prog(t, a, da)) * (1 - sine(prog(t, b, db)));
export function rng(seed) { let s = seed | 0; return () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// ---- kit v2 (from ep. 18): depth of field (macro look), sky dome with clouds, image-based lighting, sharper shadows ----
export function setup({fog = 0.010, exposure = 1.0, fov = 30, dof = 1, env = 0.5, sky = {}} = {}) {
  const canvas = document.getElementById("three-layer");
  const renderer = new THREE.WebGLRenderer({canvas, alpha: true, antialias: true, preserveDrawingBuffer: true, logarithmicDepthBuffer: true});
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = exposure;
  renderer.setClearColor(0xdce9f1, 1);
  const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0xdce9f1, fog);
  const camera = new THREE.PerspectiveCamera(fov, W / H, 0.01, 900);
  const hemi = new THREE.HemisphereLight(0xdcecff, 0x9aa878, 0.9); scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff1dc, 2.6);
  sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.008; sun.shadow.radius = 2.5;
  scene.add(sun, sun.target);
  const rim = new THREE.DirectionalLight(0xffb37a, 0.0); scene.add(rim, rim.target);
  const focus = (c, size, dir, inten) => {
    sun.position.copy(c).addScaledVector(dir, size * 2.2); sun.target.position.copy(c); sun.intensity = inten;
    Object.assign(sun.shadow.camera, {left: -size, right: size, top: size, bottom: -size, near: 0.1, far: size * 5});
    sun.shadow.camera.updateProjectionMatrix();
  };
  // sky dome (also the light the materials reflect)
  const dome = skyDome(sky); scene.add(dome);
  { const pm = new THREE.PMREMGenerator(renderer), es = new THREE.Scene(); es.add(skyDome({top: "#a9c9ea", mid: "#c6dcf0", low: "#e2edf5", horizon: "#f1f1ec", clouds: 0.6}));   // a paler sky for the reflections, so metal reads silver and not blue
    const gd = new THREE.Mesh(new THREE.CircleGeometry(400, 24), new THREE.MeshBasicMaterial({color: 0x86a565})); gd.rotation.x = -Math.PI / 2; gd.position.y = -1.5; es.add(gd);
    scene.environment = pm.fromScene(es, 0.03, 0.1, 1000).texture; scene.environmentIntensity = env; pm.dispose(); }
  const post = makePost(renderer, scene, dof);
  return {renderer, scene, camera, hemi, sun, rim, focus, post, dome};
}
// the sky: gradient + soft clouds painted on an equirect canvas, on the inside of a big sphere (no fog, no depth)
export function skyDome({top = "#2470c8", mid = "#4f9be2", low = "#93c6f0", horizon = "#dce9f1", clouds = 1, seed = 21} = {}) {
  const tex = canvasTex(2048, 1024, (x, w, h) => {
    const g = x.createLinearGradient(0, 0, 0, h * 0.5); g.addColorStop(0, top); g.addColorStop(0.5, mid); g.addColorStop(0.9, low); g.addColorStop(1, horizon); x.fillStyle = g; x.fillRect(0, 0, w, h * 0.5);
    x.fillStyle = horizon; x.fillRect(0, h * 0.5, w, h * 0.5);
    const r = rng(seed), n = Math.round(22 * clouds);
    for (let c = 0; c < n; c++) {
      const cx = r() * w, cy = h * (0.5 - 0.03 - r() * 0.17), s = 22 + r() * 52;
      for (let k = 0; k < 16; k++) {
        const px = cx + (r() - 0.5) * s * 3.6, py = cy - r() * s * 0.55, rr = s * (0.35 + r() * 0.55);
        [0, -w, w].forEach(dx => { const gr = x.createRadialGradient(px + dx, py, 0, px + dx, py, rr); gr.addColorStop(0, "rgba(255,255,255,.62)"); gr.addColorStop(1, "rgba(255,255,255,0)"); x.fillStyle = gr; x.fillRect(px + dx - rr, py - rr, rr * 2, rr * 2); });
      }
    }
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(420, 48, 24), new THREE.MeshBasicMaterial({map: tex, side: THREE.BackSide, fog: false, depthWrite: false}));
  m.renderOrder = -10; m.frustumCulled = false; m.castShadow = m.receiveShadow = false; return m;
}
// post: the scene goes to an HDR target with depth; a half-size pass blurs by circle of confusion; the last pass mixes and tone-maps.
// The focus distance is the camera target (cameraRig sets camera.userData.focus). post.aperture = 0 turns the blur off; post.focus = metres forces a distance.
function makePost(renderer, scene, dof) {
  const depthTexture = new THREE.DepthTexture(W, H);
  const rt = new THREE.WebGLRenderTarget(W, H, {type: THREE.HalfFloatType, samples: 4, depthTexture});
  const half = new THREE.WebGLRenderTarget(W / 2, H / 2, {type: THREE.HalfFloatType});
  const VERT = "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }";
  const COMMON = `uniform sampler2D tColor; uniform sampler2D tDepth; uniform float focus; uniform float K; uniform float logFar; uniform float maxR; varying vec2 vUv;
    float viewZ(vec2 uv) { return exp2(texture2D(tDepth, uv).x * logFar) - 1.0; }
    float cocOf(float z) { return clamp(K * abs(z - focus) / (max(z, 0.05) * focus), 0.0, maxR); }`;
  const U = () => ({tColor: {value: rt.texture}, tDepth: {value: depthTexture}, focus: {value: 6}, K: {value: 0}, logFar: {value: 10}, maxR: {value: 16}});
  const blurM = new THREE.ShaderMaterial({uniforms: {...U(), px: {value: new THREE.Vector2(2 / W, 2 / H)}}, vertexShader: VERT, depthTest: false, depthWrite: false, toneMapped: false, fragmentShader: COMMON + `uniform vec2 px;
    void main() {
      float zc = viewZ(vUv), cc = cocOf(zc) * 0.5;
      vec3 col = texture2D(tColor, vUv).rgb; float tot = 1.0, fg = 0.0, radius = 0.8;
      for (int i = 0; i < 54; i++) {
        if (radius >= maxR * 0.5) break;
        float ang = float(i) * 2.39996323;
        vec2 tc = vUv + vec2(cos(ang), sin(ang)) * px * radius;
        vec3 sc = texture2D(tColor, tc).rgb; float sz = viewZ(tc), ss = cocOf(sz) * 0.5;
        if (sz > zc) ss = clamp(ss, 0.0, cc * 2.0);
        float m = smoothstep(radius - 0.5, radius + 0.5, ss);
        col += mix(col / tot, sc, m); tot += 1.0; if (sz < zc * 0.97) fg += m;
        radius += 0.8 / radius;
      }
      gl_FragColor = vec4(col / tot, clamp(fg / tot * 3.0, 0.0, 1.0));
    }`});
  const outM = new THREE.ShaderMaterial({uniforms: {...U(), tBlur: {value: half.texture}}, vertexShader: VERT, depthTest: false, depthWrite: false, fragmentShader: COMMON + `uniform sampler2D tBlur;
    void main() {
      vec3 col = texture2D(tColor, vUv).rgb;
      if (K > 0.001) { vec4 b = texture2D(tBlur, vUv); float a = max(smoothstep(0.7, 2.6, cocOf(viewZ(vUv))), b.a); col = mix(col, b.rgb, a); }
      gl_FragColor = vec4(col, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`});
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), blurM); quad.frustumCulled = false;
  const qs = new THREE.Scene(); qs.add(quad); const qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const raw = renderer.render.bind(renderer);
  const post = {enabled: true, aperture: dof, focus: null, maxBlur: 16, rt};
  renderer.render = (s, c) => {
    if (!post.enabled || s !== scene) return raw(s, c);
    renderer.setRenderTarget(rt); raw(s, c);
    const f = Math.max(0.12, post.focus ?? c.userData.focus ?? 8), K = 28 * post.aperture, lf = Math.log2(c.far + 1);
    [blurM, outM].forEach(m => { m.uniforms.focus.value = f; m.uniforms.K.value = K; m.uniforms.logFar.value = lf; m.uniforms.maxR.value = post.maxBlur; });
    if (K > 0.001) { quad.material = blurM; renderer.setRenderTarget(half); raw(qs, qc); }
    quad.material = outM; renderer.setRenderTarget(null); raw(qs, qc);
  };
  return post;
}
export function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
export const glowTex = canvasTex(256, 256, (x, w) => { const g = x.createRadialGradient(128, 128, 0, 128, 128, 128); g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.18, "rgba(255,240,215,.85)"); g.addColorStop(0.45, "rgba(255,190,120,.25)"); g.addColorStop(1, "rgba(255,160,90,0)"); x.fillStyle = g; x.fillRect(0, 0, w, w); });
export const std = (c, o = {}) => new THREE.MeshStandardMaterial({color: c, roughness: 0.85, ...o});
export const glowM = (c, o = {}) => new THREE.MeshBasicMaterial({color: c, toneMapped: false, transparent: true, depthWrite: false, ...o});
export function mk(par, geo, m, x = 0, y = 0, z = 0) { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; par.add(o); return o; }

// shingles painted on a canvas: courses of exposure E measured from u0 (the eave), seams seeded per course
export function shinglePainter({width, E = 0.14, u0, seed = 900, base = 52}) {
  const SEAMS = [];
  for (let k = 0; k < 60; k++) { const r = rng(seed + k); const s = []; let x = -width / 2 - r() * 0.35; while (x < width / 2 + 0.5) { const w = 0.22 + r() * 0.26; s.push([x, w, r(), r()]); x += w; } SEAMS.push(s); }
  return function draw(x, X0, U0, X1, U1, ppm, gseed, grain) {
    const P = (wx, wu) => [(wx - X0) * ppm, (U1 - wu) * ppm];
    x.fillStyle = "#2e3034"; x.fillRect(0, 0, (X1 - X0) * ppm, (U1 - U0) * ppm);
    for (let k = 0; k < 60; k++) {
      const c0 = u0 + k * E; if (c0 > U1 + 0.02 || c0 + E < U0 - 0.02) continue;
      SEAMS[k].forEach(([sx, w, a, b]) => {
        if (sx + w < X0 - 0.05 || sx > X1 + 0.05) return;
        const g = base + Math.floor(a * 20);
        x.fillStyle = `rgb(${g},${g + 2},${g + 6})`;
        const [px, py] = P(sx, c0 + E), [qx, qy] = P(sx + w, c0); x.fillRect(px, py, qx - px, qy - py);
        if (b > 0.45) { const hh = (0.25 + 0.2 * b) * E; const [, ry] = P(0, c0 + hh); x.fillStyle = "rgba(10,10,12,.38)"; x.fillRect(px, ry, qx - px, qy - ry); }
        x.fillStyle = "rgba(0,0,0,.5)"; x.fillRect(px - Math.max(1, 0.003 * ppm) / 2, py, Math.max(1, 0.003 * ppm), qy - py);
      });
      const [, ly] = P(0, c0); x.fillStyle = "rgba(0,0,0,.55)"; x.fillRect(0, ly - 0.004 * ppm, (X1 - X0) * ppm, 0.008 * ppm);
      x.fillStyle = "rgba(255,255,255,.05)"; x.fillRect(0, ly + 0.004 * ppm, (X1 - X0) * ppm, 0.004 * ppm);
    }
    const r = rng(gseed), wpx = (X1 - X0) * ppm, hpx = (U1 - U0) * ppm;
    const n = Math.floor(wpx * hpx / (grain * grain) * 0.9);
    for (let i = 0; i < n; i++) { const v = Math.floor(r() * 110); x.fillStyle = r() < 0.5 ? `rgba(${v + 60},${v + 62},${v + 66},.22)` : "rgba(0,0,0,.28)"; const s = grain * (0.6 + r() * 0.8); x.fillRect(r() * wpx, r() * hpx, s, s); }
  };
}

// sunny suburb v2: mowed lawn, street with curb, sidewalk, gabled neighbour houses with windows, a tree line. The sky is the dome from setup().
export function dayWorld(scene, {lawn = 0x8db45a, houses = true, trees = true} = {}) {
  const grass = canvasTex(1024, 1024, (x, w) => {
    x.fillStyle = "#f4f4f4"; x.fillRect(0, 0, w, w);
    for (let i = 0; i < 4; i++) { x.fillStyle = i % 2 ? "rgba(0,0,0,.07)" : "rgba(255,255,255,.05)"; x.fillRect(i * w / 4, 0, w / 4, w); }
    const r = rng(77);
    for (let i = 0; i < 12000; i++) { const v = 190 + r() * 65; x.fillStyle = `rgba(${v * 0.92 | 0},${v | 0},${v * 0.84 | 0},.45)`; x.fillRect(r() * w, r() * w, 2 + r() * 2, 4 + r() * 10); }
  });
  grass.wrapS = grass.wrapT = THREE.RepeatWrapping; grass.repeat.set(60, 60);
  const g = mk(scene, new THREE.PlaneGeometry(400, 400), std(lawn, {map: grass, roughness: 1})); g.rotation.x = -Math.PI / 2; g.castShadow = false;
  const flat = (w, d, c, x, z, y = 0.01) => { const m = mk(scene, new THREE.PlaneGeometry(w, d), std(c, {roughness: 0.95}), x, y, z); m.rotation.x = -Math.PI / 2; m.castShadow = false; return m; };
  flat(400, 6, 0x565b62, 0, 15.5);                  // street
  flat(400, 0.12, 0xf2efe6, 0, 15.5, 0.015);         // centre line
  flat(400, 1.6, 0xd9d4c8, 0, 11.6);                // sidewalk
  mk(scene, new THREE.BoxGeometry(400, 0.12, 0.16), std(0xc9c4b8), 0, 0.05, 12.48).castShadow = false;   // curb
  if (houses) {
    const winM = std(0x9cc3de, {roughness: 0.15, metalness: 0.1, emissive: 0x2a4050}), trimM = std(0xf7f4ee), doorM = std(0x6e3b2a);
    const nb = (x, z, w, d, h, wall, roof) => {
      const G = new THREE.Group(); G.position.set(x, 0, z); scene.add(G);
      mk(G, new THREE.BoxGeometry(w, h, d), std(wall), 0, h / 2, 0);
      const rh = d * 0.28, sh = new THREE.Shape(); sh.moveTo(-d / 2 - 0.3, 0); sh.lineTo(d / 2 + 0.3, 0); sh.lineTo(0, rh); sh.closePath();
      const rf = mk(G, new THREE.ExtrudeGeometry(sh, {depth: w + 0.6, bevelEnabled: false}), std(roof, {roughness: 0.95}), -w / 2 - 0.3, h, 0); rf.rotation.y = Math.PI / 2;
      [-w * 0.28, w * 0.28].forEach(wx => { mk(G, new THREE.BoxGeometry(1.3, 1.2, 0.06), trimM, wx, h * 0.55, d / 2 + 0.01); mk(G, new THREE.BoxGeometry(1.14, 1.04, 0.08), winM, wx, h * 0.55, d / 2 + 0.02); });
      mk(G, new THREE.BoxGeometry(0.95, 2.05, 0.08), doorM, 0, 1.03, d / 2 + 0.02);
    };
    nb(-14, -1, 8, 6, 3, 0xd8c7a8, 0x5f5650); nb(14.5, -0.5, 8, 6, 3, 0xbfd0d8, 0x4c4f55); nb(-27, 0, 8, 6, 3, 0xe6dccb, 0x474b50); nb(28, 0.5, 8, 6, 3, 0xd6b8a0, 0x565049);
    nb(-21, 31, 8, 6, 3, 0xcfd6c4, 0x55504a); nb(2, 32, 8, 6, 3, 0xe2d2bd, 0x4a4d52); nb(24, 31.5, 8, 6, 3, 0xc9d3dd, 0x5a534c);
  }
  if (trees) { const r = rng(404); for (let i = 0; i < 16; i++) tree(scene, -52 + i * 7 + r() * 3, -17 - r() * 16, 1.3 + r() * 1.2, i); [[-9, 22.5, 1.5], [10.5, 23, 1.7], [-34, 21, 1.4], [35, 22, 1.6]].forEach(([x, z, s], i) => tree(scene, x, z, s, 30 + i)); }
  return g;
}
export function tree(scene, x, z, s, seed = 0) {
  const r = rng(900 + seed * 7 + Math.round(x * 13 + z * 7)), cols = [0x5f9447, 0x6fa652, 0x558a40, 0x7bb05c], tr = std(0x7a5233);
  const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); g.rotation.y = r() * 6.28; scene.add(g);
  mk(g, new THREE.CylinderGeometry(0.13, 0.2, 1.4, 8), tr, 0, 0.7, 0);
  [[0, 2.2, 0, 1.25], [0.55, 2.0, 0.3, 0.85], [-0.5, 2.1, -0.25, 0.9], [0.1, 3.0, 0.05, 0.95], [-0.2, 2.6, 0.5, 0.75]].forEach(([bx, by, bz, br], i) => mk(g, new THREE.IcosahedronGeometry(br * (0.9 + r() * 0.2), 1), std(cols[(i + seed) % 4], {roughness: 0.95, flatShading: true}), bx, by, bz));
  return g;
}
// streaks of rain (or wind debris) in a box; call update(t, on)
export function streaks(scene, {n = 200, box = [-6, 0, -4, 6, 10, 8], len = 0.35, speed = 12, wind = 0, color = 0x9fb8d8, opacity = 0.45, seed = 3} = {}) {
  const geo = new THREE.CylinderGeometry(0.006, 0.006, len, 4); const m = new THREE.MeshBasicMaterial({color, transparent: true, opacity, depthWrite: false});
  const I = new THREE.InstancedMesh(geo, m, n); scene.add(I); const r = rng(seed);
  const D = Array.from({length: n}, () => [box[0] + r() * (box[3] - box[0]), box[2] + r() * (box[5] - box[2]), r() * 10]);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), V(wind, -1, 0).normalize()), p = V(0, 0, 0), s = V(1, 1, 1), hgt = box[4] - box[1];
  return (t, on) => {
    I.visible = on > 0.01; m.opacity = opacity * on; if (!I.visible) return;
    D.forEach(([x, z, ph], i) => { const k = (t * speed + ph * hgt) % hgt; p.set(x + wind * (hgt - k) * 0.5 - wind * hgt * 0.25, box[4] - k, z); m4.compose(p, q, s); I.setMatrixAt(i, m4); });
    I.instanceMatrix.needsUpdate = true;
  };
}

// labels: HTML text with an SVG leader line to a 3D anchor. at = () => Vector3 (or null for a free chip at screen dx,dy).
// v2: they pop in with a spring, the line draws on and the anchor dot sends out a ring.
export function labels(camera, scene) {
  const svg = document.getElementById("lines"), layer = document.getElementById("labels"), L = [], pj = new THREE.Vector3(), NS = "http://www.w3.org/2000/svg";
  function lab(text, cls, t0, t1, at, dx, dy) {
    const el = document.createElement("div"); el.className = "lab " + cls; el.textContent = text; layer.appendChild(el);
    const ln = document.createElementNS(NS, "line"); ln.setAttribute("stroke", "#17202b"); ln.setAttribute("stroke-width", "2.5"); svg.appendChild(ln);
    const ring = document.createElementNS(NS, "circle"); ring.setAttribute("fill", "none"); ring.setAttribute("stroke", "#ee5a24"); ring.setAttribute("stroke-width", "3"); svg.appendChild(ring);
    const dot = document.createElementNS(NS, "circle"); dot.setAttribute("r", "7"); dot.setAttribute("fill", "#17202b"); svg.appendChild(dot);
    L.push({el, ln, dot, ring, t0, t1, at, dx, dy});
  }
  function at(t) {
    scene.updateMatrixWorld();
    L.forEach(o => {
      const a = bump(t, o.t0, 0.16, o.t1 - 0.2, 0.2);
      if (a <= 0.001) { o.el.style.opacity = 0; o.ln.setAttribute("opacity", 0); o.dot.setAttribute("opacity", 0); o.ring.setAttribute("opacity", 0); return; }
      const w = o.el.offsetWidth, h = o.el.offsetHeight, sc = (0.5 + 0.5 * backOut(prog(t, o.t0, 0.34), 2.4)).toFixed(3);
      if (!o.at) { o.el.style.transformOrigin = "50% 50%"; o.el.style.transform = `translate(${(o.dx - w / 2).toFixed(1)}px,${(o.dy - h / 2).toFixed(1)}px) scale(${sc})`; o.el.style.opacity = a; o.ln.setAttribute("opacity", 0); o.dot.setAttribute("opacity", 0); o.ring.setAttribute("opacity", 0); return; }
      pj.copy(o.at()).project(camera);
      const sx = (pj.x + 1) / 2 * W, sy = (1 - pj.y) / 2 * H, lx = sx + o.dx, ly = sy + o.dy, left = o.dx >= 0;
      const x0 = clamp(left ? lx : lx - w, 36, W - 36 - w);
      o.el.style.transformOrigin = left ? "0 50%" : "100% 50%";
      o.el.style.transform = `translate(${x0.toFixed(1)}px,${(ly - h / 2).toFixed(1)}px) scale(${sc})`; o.el.style.opacity = a;
      const ex = left ? x0 - 10 : x0 + w + 10, k = outC(prog(t, o.t0, 0.3)) * Math.min(1, a * 3);
      o.ln.setAttribute("x1", sx); o.ln.setAttribute("y1", sy); o.ln.setAttribute("x2", sx + (ex - sx) * k); o.ln.setAttribute("y2", sy + (ly - sy) * k); o.ln.setAttribute("opacity", a);
      o.dot.setAttribute("cx", sx); o.dot.setAttribute("cy", sy); o.dot.setAttribute("opacity", a); o.dot.setAttribute("r", (7 * backOut(prog(t, o.t0, 0.3), 3)).toFixed(2));
      const rp = prog(t, o.t0 + 0.05, 0.55); o.ring.setAttribute("cx", sx); o.ring.setAttribute("cy", sy); o.ring.setAttribute("r", (8 + 30 * outC(rp)).toFixed(1)); o.ring.setAttribute("opacity", ((1 - rp) * a).toFixed(3));
    });
  }
  return {lab, at};
}
// camera: segments of keys [t, pos, target, fov?]; hard cut between segments.
// v2: inside a segment the path is a monotone cubic through the keys (no stop at every key, no overshoot), it keeps moving at the
// ends (cut on motion), a slight handheld drift keeps the frame alive, and it sets the focus distance for the depth of field.
function pchip(T, Y) {
  const n = T.length; if (n === 1) return () => Y[0];
  const h = [], d = [], m = new Array(n);
  for (let i = 0; i < n - 1; i++) { h[i] = Math.max(1e-6, T[i + 1] - T[i]); d[i] = (Y[i + 1] - Y[i]) / h[i]; }
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i]);
  m[0] = d[0]; m[n - 1] = d[n - 2];
  return t => {
    if (t <= T[0]) return Y[0]; if (t >= T[n - 1]) return Y[n - 1];
    let i = 0; while (i < n - 2 && t > T[i + 1]) i++;
    const x = (t - T[i]) / h[i], x2 = x * x, x3 = x2 * x;
    return (2 * x3 - 3 * x2 + 1) * Y[i] + (x3 - 2 * x2 + x) * h[i] * m[i] + (-2 * x3 + 3 * x2) * Y[i + 1] + (x3 - x2) * h[i] * m[i + 1];
  };
}
export function cameraRig(camera, SEG, {drift = 1} = {}) {
  const tg = V(0, 0, 0), baseFov = camera.fov;
  const S = SEG.map(s => { const T = s.k.map(k => k[0]); return [0, 1, 2, 3, 4, 5, 6].map(i => pchip(T, s.k.map(k => i < 3 ? k[1].getComponent(i) : i < 6 ? k[2].getComponent(i - 3) : (k[3] || baseFov)))); });
  return (t, shake = 0) => {
    let si = SEG.findIndex(s => t >= s.t0 && t < s.t1); if (si < 0) si = SEG.length - 1;
    const f = S[si]; camera.position.set(f[0](t), f[1](t), f[2](t)); tg.set(f[3](t), f[4](t), f[5](t));
    const dist = camera.position.distanceTo(tg);
    if (drift > 0) { const a = dist * 0.003 * drift; camera.position.x += a * (Math.sin(t * 0.83 + si) + 0.5 * Math.sin(t * 1.9 + 1.3)); camera.position.y += a * 0.7 * (Math.sin(t * 0.67 + 2.1 + si) + 0.5 * Math.sin(t * 1.43)); camera.position.z += a * 0.6 * Math.sin(t * 0.59 + 4.0); }
    if (shake > 1e-5) { camera.position.x += Math.sin(t * 90) * shake; camera.position.y += Math.cos(t * 77) * shake; }
    const fv = f[6](t); if (Math.abs(fv - camera.fov) > 1e-4) { camera.fov = fv; camera.updateProjectionMatrix(); }
    camera.lookAt(tg); camera.updateMatrixWorld(true); camera.userData.focus = dist;
    return si;
  };
}
export const fx = {fade: document.getElementById("fade"), flash: document.getElementById("flash"), vf: document.getElementById("vf")};

// cue("frase") = start time of the first run of words matching the phrase (after `after` s), from the captions' WORDS
const _norm = s => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[¿?¡!.,:;«»"…()]/g, "").trim();
export function cue(phrase, after = -1, off = 0) {
  const P = phrase.split(/\s+/).map(_norm), Wd = globalThis.WORDS_FOR_CUES || WORDS;
  for (let i = 0; i < Wd.length; i++) {
    if (Wd[i][1] < after) continue;
    let ok = true;
    for (let j = 0; j < P.length && ok; j++) { const w = Wd[i + j] && _norm(Wd[i + j][0]); ok = !!w && (j === P.length - 1 ? w.startsWith(P[j]) : w === P[j]); }
    if (ok) return Wd[i][1] + off;
  }
  (globalThis.__missingCues = globalThis.__missingCues || []).push(phrase); console.error("cue not found: " + phrase);
  return 999;
}
export const cueEnd = (phrase, after = -1) => { const t = cue(phrase, after), Wd = globalThis.WORDS_FOR_CUES || WORDS; const i = Wd.findIndex(w => w[1] === t); const n = phrase.split(/\s+/).length; return i < 0 ? 999 : Wd[i + n - 1][2]; };
// red-brown brick wall texture
export function brickTex(w = 512, h = 512, seed = 5) {
  return canvasTex(w, h, (x, W2, H2) => {
    x.fillStyle = "#4a3a33"; x.fillRect(0, 0, W2, H2); const r = rng(seed), bh = 28, bw = 76;
    for (let row = 0; row * bh < H2; row++) for (let c = -1; c * bw < W2; c++) {
      const ox = (row % 2) * bw / 2, v = r();
      x.fillStyle = `rgb(${120 + v * 40 | 0},${52 + v * 20 | 0},${40 + v * 14 | 0})`; x.fillRect(c * bw + ox + 3, row * bh + 3, bw - 6, bh - 6);
      for (let k = 0; k < 6; k++) { x.fillStyle = `rgba(0,0,0,${0.08 + r() * 0.12})`; x.fillRect(c * bw + ox + 3 + r() * (bw - 10), row * bh + 3 + r() * (bh - 8), 3 + r() * 6, 2 + r() * 3); }
    }
  });
}
// OSB / plywood texture
export const osbTex = (seed = 4, base = "#b8925e") => canvasTex(512, 512, (x, w) => { x.fillStyle = base; x.fillRect(0, 0, w, w); const r = rng(seed); for (let i = 0; i < 1400; i++) { const v = 140 + r() * 60; x.fillStyle = `rgba(${v},${v * 0.72},${v * 0.42},.35)`; x.save(); x.translate(r() * w, r() * w); x.rotate(r() * 6); x.fillRect(-8, -3, 14 + r() * 12, 5 + r() * 4); x.restore(); } });
export const dropMat = () => new THREE.MeshStandardMaterial({color: 0x86c8ff, emissive: 0x1d5f9a, emissiveIntensity: 0.75, roughness: 0.04, metalness: 0, envMapIntensity: 2.2, transparent: true, opacity: 0.94});
// =============================================================== kit v2 extras
// ---- easing with life: overshoot, spring, bounce
export const backOut = (x, s = 1.70158) => { x = clamp(x, 0, 1); return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
export const backIn = (x, s = 1.70158) => { x = clamp(x, 0, 1); return (s + 1) * x * x * x - s * x * x; };
export const spring = (x, damp = 5.5, freq = 11) => { x = clamp(x, 0, 1); return x >= 1 ? 1 : 1 - Math.exp(-damp * x) * Math.cos(freq * x); };
export const bounceOut = x => { x = clamp(x, 0, 1); const n = 7.5625, d = 2.75; return x < 1 / d ? n * x * x : x < 2 / d ? n * (x -= 1.5 / d) * x + 0.75 : x < 2.5 / d ? n * (x -= 2.25 / d) * x + 0.9375 : n * (x -= 2.625 / d) * x + 0.984375; };
export const pop = (t, t0, d = 0.36, s = 2.2) => backOut(prog(t, t0, d), s);          // 0 -> 1 with overshoot (scales, slides)
export const stagger = (t0, i, gap = 0.07) => t0 + i * gap;
export const lastHit = (t, times) => { let b = -99; times.forEach(x => { if (x <= t && x > b) b = x; }); return b; };
// a piece falls into place from h above its rest position (or along -dir) and lands with a small bounce. Call it every frame; it owns o.position.
export function dropIn(o, t, t0, {h = 0.5, d = 0.42, dir = null, soft = false} = {}) {
  const R = o.userData.__rest || (o.userData.__rest = o.position.clone()), k = prog(t, t0, d), e = soft ? backOut(k, 1.4) : bounceOut(k), off = (1 - e) * h;
  o.visible = t >= t0; o.position.copy(R); if (dir) o.position.addScaledVector(dir, off); else o.position.y += off;
  return k;
}
// a piece slides in along dir (world units) with overshoot
export function slideIn(o, t, t0, dir, {d = 0.45, s = 1.6} = {}) {
  const R = o.userData.__rest || (o.userData.__rest = o.position.clone()), e = backOut(prog(t, t0, d), s);
  o.visible = t >= t0; o.position.copy(R).addScaledVector(dir, -(1 - e)); return e;
}
// ---- materials
export const metal = (c = 0xd6dade, o = {}) => new THREE.MeshStandardMaterial({color: c, metalness: 0.9, roughness: 0.36, envMapIntensity: 1.6, ...o});
export const shingleMat = (tex, o = {}) => new THREE.MeshStandardMaterial({color: 0xffffff, map: tex, bumpMap: tex, bumpScale: 1.4, roughness: 0.95, ...o});
export const softTex = canvasTex(128, 128, (x, w) => { const g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, "rgba(255,255,255,1)"); g.addColorStop(0.5, "rgba(255,255,255,.45)"); g.addColorStop(1, "rgba(255,255,255,0)"); x.fillStyle = g; x.fillRect(0, 0, w, w); });
// ---- particles (all deterministic). One emitter plays one burst at a time: fire(t, t0, origin, dir?). For repeated hits use lastHit(t, [times]).
export function burst(scene, {n = 40, color = 0xd8c9a8, size = 0.012, speed = 1.2, spread = 0.9, gravity = 3.5, life = 0.8, seed = 1, glow = false} = {}) {
  const m = glow ? glowM(color, {opacity: 1}) : std(color, {roughness: 0.9});
  const I = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(size, 0), m, n); I.frustumCulled = false; I.castShadow = !glow; I.receiveShadow = false; I.visible = false; scene.add(I);
  const r = rng(seed), D = Array.from({length: n}, () => { const a = r() * 6.283, e = Math.acos(1 - r() * spread); return [Math.sin(e) * Math.cos(a), Math.cos(e), Math.sin(e) * Math.sin(a), 0.35 + r() * 0.65, 0.55 + r() * 0.45, r() * 6.283]; });
  const m4 = new THREE.Matrix4(), p = V(0, 0, 0), q = new THREE.Quaternion(), s = V(1, 1, 1), up = V(0, 1, 0), qd = new THREE.Quaternion(), v = V(0, 0, 0), nd = V(0, 1, 0);
  return (t, t0, origin, dir = up) => {
    const k = t - t0; if (k < 0 || k > life) { I.visible = false; return; }
    I.visible = true; qd.setFromUnitVectors(up, nd.copy(dir).normalize());
    D.forEach(([dx, dy, dz, sp, lf, rot], i) => {
      const L = life * lf, tt = Math.min(k, L); v.set(dx, dy, dz).applyQuaternion(qd).multiplyScalar(speed * sp * tt);
      p.copy(origin).add(v); p.y -= 0.5 * gravity * tt * tt;
      q.setFromAxisAngle(up, rot + k * 9); s.setScalar(k >= L ? 0.0001 : Math.max(0.0001, 1 - Math.pow(k / L, 3))); m4.compose(p, q, s); I.setMatrixAt(i, m4);
    });
    I.instanceMatrix.needsUpdate = true;
  };
}
// a soft cloud that swells and fades: dust at a cut, chalk at a snapped line, smoke at the grinder. fire(t, t0, origin)
export function puff(scene, {n = 9, color = 0xffffff, size = 0.3, rise = 0.2, spread = 0.22, life = 1.1, opacity = 0.5, seed = 2} = {}) {
  const r = rng(seed), P = Array.from({length: n}, () => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: softTex, color, transparent: true, depthWrite: false, opacity: 0})); sp.visible = false; scene.add(sp); return [sp, r() * 2 - 1, r() * 2 - 1, r() * 2 - 1, r(), 0.6 + r() * 0.7]; });
  return (t, t0, origin) => {
    const k = t - t0;
    P.forEach(([sp, dx, dy, dz, ph, sc]) => {
      const kk = (k - ph * 0.18) / life; if (k < 0 || kk < 0 || kk >= 1) { sp.visible = false; return; }
      const e = outC(kk); sp.visible = true; sp.position.set(origin.x + dx * spread * e, origin.y + dy * spread * 0.5 * e + rise * e, origin.z + dz * spread * e);
      sp.scale.setScalar(size * sc * (0.3 + 0.95 * e)); sp.material.opacity = opacity * (1 - kk) * Math.min(1, kk * 9);
    });
  };
}
// water that runs along a path: a glossy tube whose highlights scroll. w = flow(scene, [V(...), ...]); w.set(t, head, tail?) with head/tail in 0..1 of the path
export function flow(scene, pts, {radius = 0.012, speed = 1.4, color = 0x6fbaff, segs = 90} = {}) {
  const curve = new THREE.CatmullRomCurve3(pts, false, "centripetal"), RS = 8, geo = new THREE.TubeGeometry(curve, segs, radius, RS, false);
  const tex = canvasTex(256, 32, (x, w, h) => { x.fillStyle = "#000"; x.fillRect(0, 0, w, h); const r = rng(5); for (let i = 0; i < 22; i++) { const v = 90 + r() * 165 | 0; x.fillStyle = `rgb(${v},${v},${v})`; x.fillRect(r() * w, r() * h, 18 + r() * 60, 2 + r() * 5); } }, false);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(Math.max(1, Math.round(curve.getLength() * 5)), 1);
  const m = new THREE.MeshStandardMaterial({color, emissive: 0x4aa3ee, emissiveMap: tex, emissiveIntensity: 0.9, roughness: 0.05, envMapIntensity: 2, transparent: true, opacity: 0.92});
  const mesh = new THREE.Mesh(geo, m); mesh.castShadow = false; mesh.frustumCulled = false; mesh.visible = false; scene.add(mesh);
  return {mesh, curve, set(t, head = 1, tail = 0) { const a = Math.floor(clamp(tail, 0, 1) * segs), b = Math.floor(clamp(head, 0, 1) * segs); mesh.visible = b > a; geo.setDrawRange(a * RS * 6, (b - a) * RS * 6); tex.offset.x = -t * speed; }, at: k => curve.getPoint(clamp(k, 0, 1))};
}
// a ring that opens on a surface where a drop lands. fire(t, t0, pos, normal?)
export function ripple(scene, {color = 0x9fd4ff, size = 0.12, life = 0.6} = {}) {
  const m = glowM(color, {opacity: 0, side: THREE.DoubleSide}), o = mk(scene, new THREE.RingGeometry(0.8, 1, 32), m); o.castShadow = o.receiveShadow = false; o.visible = false; const up = V(0, 0, 1), nn = V(0, 1, 0);
  return (t, t0, pos, normal = nn) => { const k = (t - t0) / life; if (k < 0 || k >= 1) { o.visible = false; return; } o.visible = true; o.position.copy(pos).addScaledVector(normal, 0.004); o.quaternion.setFromUnitVectors(up, nn.copy(normal).normalize()); o.scale.setScalar(size * (0.15 + outC(k))); m.opacity = 0.8 * (1 - k); };
}
// ---- a stylized worker with joints to pose and animate (1.75 m, feet at y = 0, faces +z). Rotate the pivots: armL/armR (shoulders),
// foreL/foreR (elbows), legL/legR (hips), kneeL/kneeR, head, hips (move hips.position.y to crouch). handL/handR are groups at the wrists: add tools there.
export function person(scene, {shirt = 0xee5a24, pants = 0x2b3442, skin = 0xd9a47a, hat = 0xf2c230, boots = 0x6b4a2e, scale = 1} = {}) {
  const g = new THREE.Group(); g.scale.setScalar(scale); scene.add(g);
  const M = c => std(c, {roughness: 0.8});
  const limb = (par, len, rad, mat, x, y, z) => { const piv = new THREE.Group(); piv.position.set(x, y, z); par.add(piv); mk(piv, new THREE.CapsuleGeometry(rad, Math.max(0.01, len - rad * 2), 4, 10), mat, 0, -len / 2, 0); return piv; };
  const hips = new THREE.Group(); hips.position.y = 0.9; g.add(hips);
  mk(hips, new THREE.CapsuleGeometry(0.17, 0.3, 4, 12), M(shirt), 0, 0.34, 0).scale.set(1.12, 1, 0.74);
  mk(hips, new THREE.CapsuleGeometry(0.16, 0.06, 4, 12), M(pants), 0, 0.04, 0).scale.set(1.12, 1, 0.74);
  const head = new THREE.Group(); head.position.set(0, 0.74, 0); hips.add(head);
  mk(head, new THREE.SphereGeometry(0.112, 20, 16), M(skin), 0, 0.08, 0);
  if (hat !== null) { mk(head, new THREE.SphereGeometry(0.122, 20, 10, 0, 6.283, 0, 1.5), M(hat), 0, 0.1, 0); mk(head, new THREE.CylinderGeometry(0.1, 0.1, 0.014, 18), M(hat), 0, 0.11, 0.1); }
  const leg = sx => { const hip = limb(hips, 0.45, 0.075, M(pants), sx * 0.1, 0, 0), knee = limb(hip, 0.42, 0.064, M(pants), 0, -0.45, 0); mk(knee, new THREE.BoxGeometry(0.11, 0.07, 0.25), M(boots), 0, -0.42, 0.05); return [hip, knee]; };
  const arm = sx => { const sh = limb(hips, 0.3, 0.055, M(shirt), sx * 0.26, 0.6, 0), el = limb(sh, 0.27, 0.047, M(skin), 0, -0.3, 0), hand = new THREE.Group(); hand.position.set(0, -0.29, 0); el.add(hand); mk(hand, new THREE.SphereGeometry(0.056, 14, 10), M(0xe8e2d2), 0, 0, 0); return [sh, el, hand]; };
  const [legL, kneeL] = leg(-1), [legR, kneeR] = leg(1), [armL, foreL, handL] = arm(-1), [armR, foreR, handR] = arm(1);
  return {g, hips, head, armL, armR, foreL, foreR, handL, handR, legL, legR, kneeL, kneeR};
}
