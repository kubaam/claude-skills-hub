/**
 * studio_engine.mjs — Drop-in Studio-Grade 3D & 2D-in-3D Engine (Three.js)
 * Zero external deps beyond 'three'. Deterministic across random-access frame seeking.
 * Provides:
 *   - Procedural PBR textures (wet asphalt, wood planks, building facades, painted sky domes)
 *   - Procedural PMREM studio environment map for real metallic/wet reflections
 *   - 3-point studio lighting + PCFSoftShadowMap + volumetric light cones + deterministic particles
 *   - Multi-pass HalfFloat MSAA Post-FX compositor (Bloom + ACES + Split-Tone Grade + Vignette + Grain)
 *   - 2x supersampled (1024x1536) cel-shaded 2D character renderer with rim light, bent limbs & lip-sync
 */

export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function hash2(ix, iy) {
  let n = Math.imul(ix, 374761393) + Math.imul(iy, 668265263);
  n = (n ^ (n >>> 13)) >>> 0;
  n = Math.imul(n, 1274126177) >>> 0;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

export function vnoise(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx), uy = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy), b = hash2(ix + 1, iy);
  const c = hash2(ix, iy + 1), d = hash2(ix + 1, iy + 1);
  return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

export function fbm2(x, y, oct = 4) {
  let v = 0, amp = 0.5, freq = 1.0;
  for (let i = 0; i < oct; i++) {
    v += amp * vnoise(x * freq, y * freq);
    freq *= 2.03;
    amp *= 0.5;
  }
  return v;
}

export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const smoothstep = (e0, e1, x) => {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
};
export const easeOutCubic = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);

// === 1. PROCEDURAL PBR TEXTURES & SKY DOMES ===

export function makePaintedSkyDome(THREE, preset = 'dusk') {
  const palettes = {
    dusk: { top: '#090d1e', mid: '#1e2952', horizon: '#f97316', stars: true },
    midnight: { top: '#030611', mid: '#0b1530', horizon: '#1d4ed8', stars: true },
    alley: { top: '#05070e', mid: '#0f172a', horizon: '#334155', stars: true },
    sunny: { top: '#0284c7', mid: '#38bdf8', horizon: '#fef3c7', stars: false },
    court: { top: '#140c08', mid: '#2d1a10', horizon: '#78350f', stars: false },
    neon: { top: '#050614', mid: '#1e1b4b', horizon: '#ec4899', stars: true },
  };
  const pal = palettes[preset] || palettes.dusk;
  const c = document.createElement('canvas');
  c.width = 1024; c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 512);
  g.addColorStop(0.0, pal.top);
  g.addColorStop(0.55, pal.mid);
  g.addColorStop(0.88, pal.horizon);
  g.addColorStop(1.0, pal.mid);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 1024, 512);

  // Soft painted cloud bands
  const rng = mulberry32(preset.length * 919);
  for (let i = 0; i < 45; i++) {
    const x = rng() * 1024, y = 120 + rng() * 240;
    const rx = 60 + rng() * 140, ry = 10 + rng() * 24;
    ctx.fillStyle = pal.stars ? 'rgba(255,255,255,0.04)' : 'rgba(255,255,255,0.22)';
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
  }
  if (pal.stars) {
    for (let i = 0; i < 240; i++) {
      const sx = rng() * 1024, sy = rng() * 260;
      const r = 0.6 + rng() * 1.4;
      ctx.fillStyle = `rgba(248,250,252,${0.35 + rng() * 0.65})`;
      ctx.beginPath(); ctx.arc(sx, sy, r, 0, Math.PI * 2); ctx.fill();
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(85, 32, 24),
    new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide, fog: false })
  );
  return mesh;
}

export function makeAsphaltPBR(THREE, repeat = 6) {
  const sz = 512;
  const cDiff = document.createElement('canvas'); cDiff.width = sz; cDiff.height = sz;
  const cRough = document.createElement('canvas'); cRough.width = sz; cRough.height = sz;
  const cBump = document.createElement('canvas'); cBump.width = sz; cBump.height = sz;
  const dCtx = cDiff.getContext('2d');
  const rCtx = cRough.getContext('2d');
  const bCtx = cBump.getContext('2d');
  const dImg = dCtx.createImageData(sz, sz);
  const rImg = rCtx.createImageData(sz, sz);
  const bImg = bCtx.createImageData(sz, sz);

  for (let y = 0; y < sz; y++) {
    for (let x = 0; x < sz; x++) {
      const u = x / sz, v = y / sz;
      const grit = fbm2(u * 40, v * 40, 3);
      const puddle = fbm2(u * 4.5 + 3.2, v * 4.5 + 1.1, 4);
      const isWet = puddle > 0.56;
      const base = 22 + grit * 26 - (isWet ? 10 : 0);
      const idx = (y * sz + x) * 4;
      dImg.data[idx] = base; dImg.data[idx + 1] = base + 3; dImg.data[idx + 2] = base + 9; dImg.data[idx + 3] = 255;
      const rough = isWet ? Math.round(28 + grit * 35) : Math.round(165 + grit * 65);
      rImg.data[idx] = rough; rImg.data[idx + 1] = rough; rImg.data[idx + 2] = rough; rImg.data[idx + 3] = 255;
      const bump = isWet ? 128 : Math.round(90 + grit * 90);
      bImg.data[idx] = bump; bImg.data[idx + 1] = bump; bImg.data[idx + 2] = bump; bImg.data[idx + 3] = 255;
    }
  }
  dCtx.putImageData(dImg, 0, 0);
  rCtx.putImageData(rImg, 0, 0);
  bCtx.putImageData(bImg, 0, 0);

  // Dashed lane stripe
  dCtx.fillStyle = 'rgba(250, 204, 21, 0.72)';
  dCtx.fillRect(sz * 0.485, 24, sz * 0.03, sz * 0.35);
  dCtx.fillRect(sz * 0.485, sz * 0.55, sz * 0.03, sz * 0.35);

  const prep = (canvas, srgb = false) => {
    const t = new THREE.CanvasTexture(canvas);
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat, repeat);
    return t;
  };
  return { map: prep(cDiff, true), roughnessMap: prep(cRough), bumpMap: prep(cBump) };
}

export function makeWoodPlankPBR(THREE, repeat = 4) {
  const sz = 512;
  const cDiff = document.createElement('canvas'); cDiff.width = sz; cDiff.height = sz;
  const cBump = document.createElement('canvas'); cBump.width = sz; cBump.height = sz;
  const dCtx = cDiff.getContext('2d');
  const bCtx = cBump.getContext('2d');
  const dImg = dCtx.createImageData(sz, sz);
  const bImg = bCtx.createImageData(sz, sz);

  const plankH = sz / 8;
  for (let y = 0; y < sz; y++) {
    const row = Math.floor(y / plankH);
    const localY = y % plankH;
    const seamY = localY < 3;
    const toneShift = (hash2(row, 17) - 0.5) * 24;
    for (let x = 0; x < sz; x++) {
      const jointX = (x + (row % 2) * 180) % 256 < 3;
      const seam = seamY || jointX;
      const grain = fbm2(x / 95.0 + row * 2.1, y / 14.0, 4);
      const idx = (y * sz + x) * 4;
      const r = seam ? 26 : clamp(96 + grain * 48 + toneShift, 20, 220);
      const g = seam ? 16 : clamp(58 + grain * 30 + toneShift * 0.7, 15, 180);
      const b = seam ? 10 : clamp(34 + grain * 18 + toneShift * 0.4, 10, 140);
      dImg.data[idx] = r; dImg.data[idx + 1] = g; dImg.data[idx + 2] = b; dImg.data[idx + 3] = 255;
      const bmp = seam ? 35 : Math.round(115 + grain * 60);
      bImg.data[idx] = bmp; bImg.data[idx + 1] = bmp; bImg.data[idx + 2] = bmp; bImg.data[idx + 3] = 255;
    }
  }
  dCtx.putImageData(dImg, 0, 0);
  bCtx.putImageData(bImg, 0, 0);
  const prep = (canvas, srgb = false) => {
    const t = new THREE.CanvasTexture(canvas);
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat, repeat);
    return t;
  };
  return { map: prep(cDiff, true), bumpMap: prep(cBump) };
}

export function makeBuildingFacadePBR(THREE, seed = 101, theme = 'night') {
  const w = 512, h = 1024;
  const cDiff = document.createElement('canvas'); cDiff.width = w; cDiff.height = h;
  const cEmiss = document.createElement('canvas'); cEmiss.width = w; cEmiss.height = h;
  const dCtx = cDiff.getContext('2d');
  const eCtx = cEmiss.getContext('2d');
  const rng = mulberry32(seed);

  // Grime-graded facade wall
  const bg = dCtx.createLinearGradient(0, 0, 0, h);
  bg.addColorStop(0, theme === 'sunny' ? '#475569' : '#1e293b');
  bg.addColorStop(1, theme === 'sunny' ? '#1e293b' : '#090d18');
  dCtx.fillStyle = bg;
  dCtx.fillRect(0, 0, w, h);
  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, w, h);

  // Horizontal floor ledges + glowing window bays
  const rows = 22, cols = 8;
  for (let r = 0; r < rows; r++) {
    const wy = 24 + r * 44;
    dCtx.fillStyle = 'rgba(0,0,0,0.35)';
    dCtx.fillRect(0, wy + 34, w, 5);
    for (let col = 0; col < cols; col++) {
      const wx = 20 + col * 60;
      const lit = rng() > (theme === 'sunny' ? 0.65 : 0.38);
      const warm = rng() > 0.45;
      dCtx.fillStyle = '#0b1120';
      dCtx.fillRect(wx - 2, wy - 2, 40, 30);
      if (lit) {
        const winCol = warm ? '#fde68a' : '#7dd3fc';
        dCtx.fillStyle = winCol;
        dCtx.fillRect(wx, wy, 36, 26);
        eCtx.fillStyle = winCol;
        eCtx.fillRect(wx, wy, 36, 26);
      } else {
        dCtx.fillStyle = '#151e34';
        dCtx.fillRect(wx, wy, 36, 26);
      }
    }
  }
  const map = new THREE.CanvasTexture(cDiff);
  map.colorSpace = THREE.SRGBColorSpace;
  const emissiveMap = new THREE.CanvasTexture(cEmiss);
  emissiveMap.colorSpace = THREE.SRGBColorSpace;
  return { map, emissiveMap };
}

// === 2. STUDIO LIGHTING, ENVIRONMENT REFLECTIONS, VOLUMETRICS & PARTICLES ===

export function makeStudioEnvMap(THREE, renderer, preset = 'dusk') {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.add(makePaintedSkyDome(THREE, preset));
  const rt = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return rt.texture;
}

export function setupStudioLighting(THREE, renderer, scene, preset = 'dusk') {
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  const presets = {
    dusk: { sky: '#93c5fd', ground: '#1e1b2e', key: '#fed7aa', keyInt: 2.6, rim: '#38bdf8', rimInt: 1.8 },
    alley: { sky: '#334155', ground: '#05070e', key: '#fbbf24', keyInt: 2.3, rim: '#38bdf8', rimInt: 2.0 },
    sunny: { sky: '#e0f2fe', ground: '#475569', key: '#fef08a', keyInt: 3.4, rim: '#ffffff', rimInt: 1.3 },
    midnight: { sky: '#7dd3fc', ground: '#050814', key: '#e2e8f0', keyInt: 2.8, rim: '#38bdf8', rimInt: 2.2 },
    court: { sky: '#fde68a', ground: '#1c1008', key: '#fef3c7', keyInt: 2.9, rim: '#f59e0b', rimInt: 1.8 },
    neon: { sky: '#c084fc', ground: '#090714', key: '#f8fafc', keyInt: 2.2, rim: '#ec4899', rimInt: 2.4 },
  };
  const cfg = presets[preset] || presets.dusk;

  const hemi = new THREE.HemisphereLight(cfg.sky, cfg.ground, 0.85);
  const key = new THREE.DirectionalLight(cfg.key, cfg.keyInt);
  key.position.set(5, 9, 6);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.near = 0.5;
  key.shadow.camera.far = 35;
  key.shadow.camera.left = -8;
  key.shadow.camera.right = 8;
  key.shadow.camera.top = 8;
  key.shadow.camera.bottom = -8;
  key.shadow.bias = -0.0005;

  const rim = new THREE.DirectionalLight(cfg.rim, cfg.rimInt);
  rim.position.set(-6, 5, -6);

  scene.add(hemi, key, rim);
  scene.environment = makeStudioEnvMap(THREE, renderer, preset);
  return { hemi, key, rim };
}

export function makeLightCone(THREE, color = '#fbbf24', radius = 2.2, height = 5.5, opacity = 0.24) {
  const mat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: {
      uColor: { value: new THREE.Color(color) },
      uOpacity: { value: opacity },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vView;
      void main() {
        vUv = uv;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vView = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      uniform float uOpacity;
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vView;
      void main() {
        float edge = pow(abs(dot(vNormal, vView)), 1.6);
        float verticalFade = smoothstep(0.0, 0.25, vUv.y) * smoothstep(1.0, 0.25, vUv.y);
        gl_FragColor = vec4(uColor, edge * verticalFade * uOpacity);
      }
    `,
  });
  const geo = new THREE.ConeGeometry(radius, height, 32, 1, true);
  geo.translate(0, -height / 2, 0);
  return new THREE.Mesh(geo, mat);
}

export function makeParticles(THREE, count = 160, bounds = [10, 7, 10], style = 'dust', seed = 777) {
  const rng = mulberry32(seed);
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(count * 3);
  const seeds = [];
  for (let i = 0; i < count; i++) {
    const x0 = (rng() - 0.5) * bounds[0];
    const y0 = rng() * bounds[1];
    const z0 = (rng() - 0.5) * bounds[2];
    pos[i * 3] = x0; pos[i * 3 + 1] = y0; pos[i * 3 + 2] = z0;
    seeds.push({ x0, y0, z0, spd: 0.5 + rng() * 1.6, ph: rng() * 6.28 });
  }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const color = style === 'rain' ? '#93c5fd' : (style === 'ember' ? '#fb923c' : '#fde68a');
  const size = style === 'rain' ? 0.055 : 0.08;
  const pts = new THREE.Points(
    geo,
    new THREE.PointsMaterial({ color, size, transparent: true, opacity: 0.65, depthWrite: false, blending: THREE.AdditiveBlending })
  );
  pts.userData = { seeds, bounds, style };
  return pts;
}

export function updateParticles(pts, t) {
  const { seeds, bounds, style } = pts.userData;
  const arr = pts.geometry.attributes.position.array;
  for (let i = 0; i < seeds.length; i++) {
    const s = seeds[i];
    if (style === 'rain') {
      arr[i * 3] = s.x0 + ((t * 0.4) % 1.0) * 0.3;
      arr[i * 3 + 1] = ((s.y0 - t * s.spd * 4.5) % bounds[1] + bounds[1]) % bounds[1];
      arr[i * 3 + 2] = s.z0;
    } else {
      arr[i * 3] = s.x0 + Math.sin(t * s.spd + s.ph) * 0.35;
      arr[i * 3 + 1] = ((s.y0 + t * s.spd * 0.25) % bounds[1]);
      arr[i * 3 + 2] = s.z0 + Math.cos(t * s.spd + s.ph) * 0.25;
    }
  }
  pts.geometry.attributes.position.needsUpdate = true;
}

// === 3. MULTI-PASS POST-PROCESSING COMPOSITOR (BLOOM + GRADE + VIGNETTE + GRAIN) ===

export class StudioPostFX {
  constructor(THREE, renderer, width, height, opts = {}) {
    this.THREE = THREE;
    this.renderer = renderer;
    this.width = width;
    this.height = height;

    const rtOpts = {
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      depthBuffer: true,
    };
    this.colorRT = new THREE.WebGLRenderTarget(width, height, { ...rtOpts, samples: 4 });
    const bw = Math.max(128, Math.floor(width / 2));
    const bh = Math.max(128, Math.floor(height / 2));
    this.bloomA = new THREE.WebGLRenderTarget(bw, bh, { ...rtOpts, depthBuffer: false });
    this.bloomB = new THREE.WebGLRenderTarget(bw, bh, { ...rtOpts, depthBuffer: false });

    this.orthoCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quadGeo = new THREE.PlaneGeometry(2, 2);

    this.brightMat = new THREE.ShaderMaterial({
      uniforms: { tInput: { value: null }, uThresh: { value: opts.bloomThreshold ?? 0.78 } },
      vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }`,
      fragmentShader: `
        uniform sampler2D tInput;
        uniform float uThresh;
        varying vec2 vUv;
        void main() {
          vec3 c = texture2D(tInput, vUv).rgb;
          float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
          float w = smoothstep(uThresh, uThresh + 0.35, lum);
          gl_FragColor = vec4(c * w, 1.0);
        }
      `,
    });

    this.blurMat = new THREE.ShaderMaterial({
      uniforms: { tInput: { value: null }, uDir: { value: new THREE.Vector2(1 / bw, 0) } },
      vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }`,
      fragmentShader: `
        uniform sampler2D tInput;
        uniform vec2 uDir;
        varying vec2 vUv;
        void main() {
          vec3 sum = texture2D(tInput, vUv).rgb * 0.227027;
          sum += (texture2D(tInput, vUv + uDir * 1.3846).rgb + texture2D(tInput, vUv - uDir * 1.3846).rgb) * 0.316216;
          sum += (texture2D(tInput, vUv + uDir * 3.2307).rgb + texture2D(tInput, vUv - uDir * 3.2307).rgb) * 0.070270;
          gl_FragColor = vec4(sum, 1.0);
        }
      `,
    });

    this.compMat = new THREE.ShaderMaterial({
      uniforms: {
        tColor: { value: this.colorRT.texture },
        tBloom: { value: this.bloomA.texture },
        uBloomStrength: { value: opts.bloomStrength ?? 0.36 },
        uVignette: { value: opts.vignette ?? 0.28 },
        uGrain: { value: opts.grain ?? 0.018 },
        uShadowTint: { value: new THREE.Color(opts.shadowTint ?? '#0f1b35') },
        uHiTint: { value: new THREE.Color(opts.hiTint ?? '#fff6e8') },
      },
      vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }`,
      fragmentShader: `
        uniform sampler2D tColor;
        uniform sampler2D tBloom;
        uniform float uBloomStrength;
        uniform float uVignette;
        uniform float uGrain;
        uniform vec3 uShadowTint;
        uniform vec3 uHiTint;
        varying vec2 vUv;
        float hash12(vec2 p) {
          vec3 p3 = fract(vec3(p.xyx) * 0.1031);
          p3 += dot(p3, p3.yzx + 33.33);
          return fract((p3.x + p3.y) * p3.z);
        }
        vec3 aces(vec3 x) {
          return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
        }
        void main() {
          vec2 ca = (vUv - 0.5) * 0.0022;
          float r = texture2D(tColor, vUv + ca).r;
          float g = texture2D(tColor, vUv).g;
          float b = texture2D(tColor, vUv - ca).b;
          vec3 col = vec3(r, g, b) + texture2D(tBloom, vUv).rgb * uBloomStrength;
          col = aces(col);
          float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
          col = mix(col, col * uShadowTint * 1.45, (1.0 - smoothstep(0.0, 0.35, l)) * 0.28);
          col = mix(col, col * uHiTint, smoothstep(0.6, 1.0, l) * 0.18);
          float d = length(vUv - 0.5);
          col *= 1.0 - smoothstep(0.38, 0.88, d) * uVignette;
          col += (hash12(vUv * 1024.0) - 0.5) * uGrain;
          gl_FragColor = linearToOutputTexel(vec4(clamp(col, 0.0, 1.0), 1.0));
        }
      `,
    });

    this.passScene = new THREE.Scene();
    this.passMesh = new THREE.Mesh(this.quadGeo, this.brightMat);
    this.passScene.add(this.passMesh);
  }

  render(scene, camera) {
    const r = this.renderer;
    const prevTarget = r.getRenderTarget();

    // 1. Main scene -> HalfFloat MSAA RT
    r.setRenderTarget(this.colorRT);
    r.clear();
    r.render(scene, camera);

    // 2. Bright-pass -> bloomA
    this.brightMat.uniforms.tInput.value = this.colorRT.texture;
    this.passMesh.material = this.brightMat;
    r.setRenderTarget(this.bloomA);
    r.render(this.passScene, this.orthoCam);

    // 3. Separable Gaussian Blur H -> bloomB, V -> bloomA
    const bw = this.bloomA.width, bh = this.bloomA.height;
    this.passMesh.material = this.blurMat;
    this.blurMat.uniforms.tInput.value = this.bloomA.texture;
    this.blurMat.uniforms.uDir.value.set(1.5 / bw, 0);
    r.setRenderTarget(this.bloomB);
    r.render(this.passScene, this.orthoCam);

    this.blurMat.uniforms.tInput.value = this.bloomB.texture;
    this.blurMat.uniforms.uDir.value.set(0, 1.5 / bh);
    r.setRenderTarget(this.bloomA);
    r.render(this.passScene, this.orthoCam);

    // 4. Composite -> screen
    this.passMesh.material = this.compMat;
    r.setRenderTarget(prevTarget);
    r.render(this.passScene, this.orthoCam);
  }

  dispose() {
    this.colorRT.dispose();
    this.bloomA.dispose();
    this.bloomB.dispose();
    this.quadGeo.dispose();
    this.brightMat.dispose();
    this.blurMat.dispose();
    this.compMat.dispose();
  }
}

// === 4. 2X SUPERSAMPLED CEL-SHADED 2D CHARACTER RENDERER (1024x1536) ===

export function createStudioCharacterCanvas() {
  const c = document.createElement('canvas');
  c.width = 1024;
  c.height = 1536;
  return c;
}

export function drawStudioCharacter(canvas, opts = {}) {
  const ctx = canvas.getContext('2d');
  const cw = canvas.width, ch = canvas.height;
  ctx.clearRect(0, 0, cw, ch);

  const {
    style = 'normal',       // 'normal' | 'shadow' | 'shade' | 'judge'
    shirt = '#22c55e',
    shirtShadow = '#15803d',
    pants = '#1e293b',
    skin = '#fdf4ea',
    skinShadow = '#e6d3be',
    hair = '#4b2e1b',
    ink = '#181020',
    rimColor = '#7dd3fc',
    expr = 'smug',          // 'smug' | 'worried' | 'panic' | 'evil' | 'stern' | 'slumped'
    pose = 'idle',          // 'idle' | 'walk' | 'panic' | 'point'
    mouth = 'closed',       // 'closed' | 'ah' | 'oh' | 'ee' | 'oo' | 'mbp'
    prop = 'none',          // 'phone' | 'cash' | 'taco' | 'duffel' | 'martini' | 'none'
    t = 0,
    facing = 1,
  } = opts;

  const isShadow = style === 'shadow';
  const breath = Math.sin(t * 3.1) * 7;
  const squash = 1.0 + Math.sin(t * 3.1) * 0.015;
  const blink = (t % 3.3) > 3.16 ? 0.12 : 1.0;
  const walkSwing = pose === 'walk' ? Math.sin(t * 8.5) * 42 : 0;

  // Soft ground contact shadow
  ctx.save();
  ctx.fillStyle = 'rgba(4, 6, 14, 0.42)';
  ctx.beginPath();
  ctx.ellipse(cw / 2, ch - 52, 165, 34, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  ctx.save();
  ctx.translate(cw / 2, ch - 64);
  ctx.scale(facing * (2 - squash), squash);

  const legH = 340, torsoH = 420, headR = 216;
  const hipY = -legH;
  const shY = hipY - torsoH + breath * 0.5;
  const headY = shY - headR * 0.88 + breath;

  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  // Articulated Legs with cuffs + detailed sneakers
  const drawLeg = (xOff, swing, darken) => {
    ctx.save();
    ctx.strokeStyle = isShadow ? '#334155' : ink;
    ctx.lineWidth = 52;
    ctx.beginPath();
    ctx.moveTo(xOff, hipY + 12);
    ctx.quadraticCurveTo(xOff + swing * 0.4, hipY * 0.5, xOff + swing, -22);
    ctx.stroke();

    ctx.strokeStyle = isShadow ? '#050508' : (darken ? '#0f172a' : pants);
    ctx.lineWidth = 34;
    ctx.stroke();

    // Sneaker
    const sx = xOff + swing;
    ctx.fillStyle = isShadow ? '#050508' : '#f8fafc';
    ctx.strokeStyle = isShadow ? '#475569' : ink;
    ctx.lineWidth = 16;
    ctx.beginPath();
    ctx.ellipse(sx + 18, -8, 62, 26, 0, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.restore();
  };
  drawLeg(-72, -walkSwing, true);
  drawLeg(72, walkSwing, false);

  // Sculpted Torso with 2-tone cel shadow & rim highlight
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(-124, shY + 22);
  ctx.quadraticCurveTo(-162, hipY - 75, -126, hipY + 18);
  ctx.lineTo(126, hipY + 18);
  ctx.quadraticCurveTo(162, hipY - 75, 124, shY + 22);
  ctx.closePath();

  ctx.fillStyle = isShadow ? '#050508' : shirt;
  ctx.fill();
  ctx.clip();

  // Cel shadow side (right/bottom)
  if (!isShadow) {
    ctx.fillStyle = shirtShadow;
    ctx.beginPath();
    ctx.ellipse(98, shY + torsoH * 0.52, 118, torsoH * 0.68, 0.12, 0, Math.PI * 2);
    ctx.fill();
  }
  // Rim highlight (left edge)
  ctx.strokeStyle = rimColor;
  ctx.lineWidth = 14;
  ctx.globalAlpha = isShadow ? 0.55 : 0.35;
  ctx.beginPath();
  ctx.moveTo(-120, shY + 28);
  ctx.quadraticCurveTo(-148, hipY - 75, -118, hipY + 10);
  ctx.stroke();
  ctx.globalAlpha = 1.0;
  ctx.restore();

  // Torso outline (variable thickness: heavier bottom)
  ctx.strokeStyle = isShadow ? '#475569' : ink;
  ctx.lineWidth = 22;
  ctx.beginPath();
  ctx.moveTo(-124, shY + 22);
  ctx.quadraticCurveTo(-162, hipY - 75, -126, hipY + 18);
  ctx.lineTo(126, hipY + 18);
  ctx.quadraticCurveTo(162, hipY - 75, 124, shY + 22);
  ctx.closePath();
  ctx.stroke();

  // Coat lapel / Hoodie strings / Judge bib
  if (style === 'shade') {
    ctx.fillStyle = '#0f172a';
    ctx.beginPath();
    ctx.moveTo(-48, shY + 20); ctx.lineTo(0, shY + 185); ctx.lineTo(48, shY + 20);
    ctx.fill();
  } else if (style === 'judge') {
    ctx.fillStyle = '#f8fafc';
    ctx.beginPath();
    ctx.moveTo(-46, shY + 18); ctx.lineTo(-18, shY + 125); ctx.lineTo(18, shY + 125); ctx.lineTo(46, shY + 18);
    ctx.fill();
  } else if (!isShadow) {
    ctx.strokeStyle = '#f8fafc';
    ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.moveTo(-34, shY + 40); ctx.lineTo(-42, shY + 145);
    ctx.moveTo(34, shY + 40); ctx.lineTo(42, shY + 145);
    ctx.stroke();
  }

  // Articulated Arms + Hands
  const drawArm = (sx, sy, ex, ey, hx, hy) => {
    ctx.strokeStyle = isShadow ? '#475569' : ink;
    ctx.lineWidth = 46;
    ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(ex, ey, hx, hy); ctx.stroke();
    ctx.strokeStyle = isShadow ? '#050508' : shirt;
    ctx.lineWidth = 28;
    ctx.stroke();
    ctx.fillStyle = isShadow ? '#050508' : skin;
    ctx.strokeStyle = isShadow ? '#475569' : ink;
    ctx.lineWidth = 14;
    ctx.beginPath(); ctx.arc(hx, hy, 28, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  };

  if (pose === 'panic' || expr === 'panic') {
    drawArm(-124, shY + 48, -210, shY - 30, -236, shY - 140);
    drawArm(124, shY + 48, 210, shY - 30, 236, shY - 140);
  } else {
    drawArm(-124, shY + 48, -195, shY + 170, -172, hipY - 18);
    drawArm(124, shY + 48, 200, shY + 135, 224, shY + 115);
  }

  // Props (drawn cleanly at hand anchor)
  if (prop === 'phone') {
    ctx.fillStyle = '#0f172a'; ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 10;
    ctx.beginPath(); ctx.roundRect(195, shY + 18, 118, 178, 18); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#ef4444'; ctx.font = '900 36px Arial'; ctx.textAlign = 'center';
    ctx.fillText('$3.42', 254, shY + 90);
    ctx.fillStyle = '#22c55e'; ctx.font = '900 26px Arial';
    ctx.fillText('SELL $40', 254, shY + 142);
  } else if (prop === 'cash') {
    ctx.fillStyle = '#22c55e'; ctx.strokeStyle = '#14532d'; ctx.lineWidth = 10;
    ctx.beginPath(); ctx.roundRect(184, shY + 65, 138, 76, 12); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#f0fdf4'; ctx.font = '900 44px Arial'; ctx.textAlign = 'center';
    ctx.fillText('$40', 253, shY + 118);
  } else if (prop === 'taco') {
    ctx.fillStyle = '#fbbf24'; ctx.strokeStyle = ink; ctx.lineWidth = 12;
    ctx.beginPath(); ctx.arc(244, shY + 112, 92, Math.PI, 0); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#22c55e'; ctx.fillRect(164, shY + 90, 160, 20);
    ctx.fillStyle = '#ef4444'; ctx.fillRect(192, shY + 78, 42, 16);
  } else if (prop === 'duffel') {
    ctx.fillStyle = '#0f172a'; ctx.strokeStyle = '#64748b'; ctx.lineWidth = 12;
    ctx.beginPath(); ctx.roundRect(168, shY + 86, 224, 138, 28); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#facc15'; ctx.font = '900 36px Arial'; ctx.textAlign = 'center';
    ctx.fillText('SHADOW', 280, shY + 168);
  } else if (prop === 'martini') {
    ctx.strokeStyle = '#f8fafc'; ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.moveTo(186, shY + 26); ctx.lineTo(286, shY + 26); ctx.lineTo(236, shY + 94); ctx.closePath();
    ctx.moveTo(236, shY + 94); ctx.lineTo(236, shY + 160);
    ctx.moveTo(202, shY + 160); ctx.lineTo(270, shY + 160);
    ctx.stroke();
    ctx.fillStyle = '#38bdf8';
    ctx.beginPath(); ctx.moveTo(200, shY + 42); ctx.lineTo(272, shY + 42); ctx.lineTo(236, shY + 88); ctx.fill();
  }

  // Head with cel shading + rim highlight
  ctx.save();
  ctx.beginPath();
  ctx.ellipse(0, headY, headR * 1.12, headR * 0.96, 0, 0, Math.PI * 2);
  ctx.fillStyle = isShadow ? '#050508' : skin;
  ctx.fill();
  ctx.clip();

  if (!isShadow) {
    ctx.fillStyle = skinShadow;
    ctx.beginPath();
    ctx.ellipse(128, headY + 62, headR * 0.85, headR * 0.95, 0.25, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.strokeStyle = rimColor;
  ctx.lineWidth = 18;
  ctx.globalAlpha = isShadow ? 0.65 : 0.4;
  ctx.beginPath();
  ctx.arc(0, headY, headR * 0.98, Math.PI * 0.72, Math.PI * 1.38);
  ctx.stroke();
  ctx.globalAlpha = 1.0;
  ctx.restore();

  ctx.strokeStyle = isShadow ? '#64748b' : ink;
  ctx.lineWidth = 22;
  ctx.beginPath();
  ctx.ellipse(0, headY, headR * 1.12, headR * 0.96, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Hair / Fedora / Judge Wig
  if (style === 'normal') {
    ctx.fillStyle = hair; ctx.strokeStyle = ink; ctx.lineWidth = 20;
    ctx.beginPath();
    ctx.moveTo(-152, headY - 115);
    ctx.quadraticCurveTo(-36, headY - 265, 92, headY - 185);
    ctx.quadraticCurveTo(164, headY - 145, 134, headY - 102);
    ctx.quadraticCurveTo(0, headY - 152, -152, headY - 115);
    ctx.fill(); ctx.stroke();
  } else if (style === 'shade') {
    ctx.fillStyle = '#0f172a'; ctx.strokeStyle = ink; ctx.lineWidth = 20;
    ctx.beginPath(); ctx.ellipse(0, headY - 140, 275, 42, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.roundRect(-148, headY - 282, 296, 146, 28); ctx.fill(); ctx.stroke();
  } else if (style === 'judge') {
    ctx.fillStyle = '#e2e8f0'; ctx.strokeStyle = ink; ctx.lineWidth = 18;
    ctx.beginPath();
    ctx.arc(-166, headY - 20, 66, 0, Math.PI * 2);
    ctx.arc(166, headY - 20, 66, 0, Math.PI * 2);
    ctx.arc(0, headY - 148, 128, Math.PI, 0);
    ctx.fill(); ctx.stroke();
  }

  // Expressive Eyes with catchlights
  const eyeCol = isShadow ? '#ffffff' : (style === 'shade' ? '#facc15' : '#0f172a');
  const drawEye = (ex) => {
    ctx.fillStyle = eyeCol;
    ctx.beginPath();
    ctx.ellipse(ex, headY - 12, 22, 28 * blink, 0, 0, Math.PI * 2);
    ctx.fill();
    if (!isShadow && blink > 0.5) {
      ctx.fillStyle = '#ffffff';
      ctx.beginPath(); ctx.arc(ex - 7, headY - 22, 6, 0, Math.PI * 2); ctx.fill();
    }
  };
  drawEye(-66);
  drawEye(66);

  // Eyebrows & Lip-Synced Mouth
  ctx.strokeStyle = isShadow ? '#ffffff' : ink;
  ctx.lineWidth = 16;
  ctx.beginPath();
  if (expr === 'worried' || expr === 'slumped') {
    ctx.moveTo(-104, headY - 62); ctx.lineTo(-36, headY - 86);
    ctx.moveTo(104, headY - 62); ctx.lineTo(36, headY - 86);
  } else if (expr === 'panic') {
    ctx.moveTo(-104, headY - 86); ctx.lineTo(-34, headY - 106);
    ctx.moveTo(104, headY - 86); ctx.lineTo(34, headY - 106);
  } else if (expr === 'evil' || expr === 'stern') {
    ctx.moveTo(-106, headY - 86); ctx.lineTo(-30, headY - 54);
    ctx.moveTo(106, headY - 86); ctx.lineTo(30, headY - 54);
  } else {
    ctx.moveTo(-102, headY - 72); ctx.lineTo(-34, headY - 80);
    ctx.moveTo(102, headY - 72); ctx.lineTo(34, headY - 58);
  }
  ctx.stroke();

  // Phoneme Mouth Shapes
  const mY = headY + 76;
  if (expr === 'panic' || mouth === 'oh') {
    ctx.fillStyle = '#ef4444';
    ctx.beginPath(); ctx.ellipse(0, mY, 36, 46, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  } else if (mouth === 'ah') {
    ctx.fillStyle = '#7f1d1d';
    ctx.beginPath(); ctx.ellipse(0, mY, 44, 32, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  } else if (mouth === 'ee') {
    ctx.fillStyle = '#f8fafc';
    ctx.beginPath(); ctx.roundRect(-48, mY - 16, 96, 32, 14); ctx.fill(); ctx.stroke();
  } else if (expr === 'worried' || expr === 'slumped') {
    ctx.beginPath(); ctx.moveTo(-46, mY + 12); ctx.quadraticCurveTo(0, mY - 22, 46, mY + 12); ctx.stroke();
  } else {
    ctx.beginPath(); ctx.moveTo(-48, mY - 6); ctx.quadraticCurveTo(10, mY + 34, 62, mY - 14); ctx.stroke();
  }

  ctx.restore();
}
