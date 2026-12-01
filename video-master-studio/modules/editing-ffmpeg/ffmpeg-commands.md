# editing-ffmpeg — Ffmpeg Commands

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `896` domain files across `134` repos).

## Task 2: `footage.py check`
*Source: `AmirSbss` | signal=48.8*

**Files:**
- Modify: `skills/spotlight/scripts/footage.py`: add the `frozen_samples`, `holds`, `loudness` and `check` functions and a `check` subcommand
- Test: `tests/test_check.py`

**Interfaces:**
- Consumes: `run`, `probe`, `FPS` (already in `footage.py`).
- Produces:
  - `check(video, end_card=0.0, target=-14.0, out=None) -> dict`. It writes `<out>/check.json` and `<out>/check-sheet.jpg`; `out` defaults to the video's folder.
  - The dict keys are `file`, `duration`, `fps`, `frames`, `size`, `video_codec`, `audio_codec`, `loudness` (`{"I","LRA","TP"}` or `None`), `frozen` (`{"total","holds","long_holds","budget"}`), `warnings` (list of str), `failures` (list of str) and `sheet` (path str).
  - CLI: `python3 footage.py check <video> [--end-card S] [--target LUFS] [--out DIR]` prints a summary and exits 1 when `failures` is non-empty.

- [ ] **Step 1: Write the failing test**: `tests/test_check.py`

```python
#!/usr/bin/env python3
"""Self-check for `footage.py check`: frozen stretches, loudness, frame count, contact sheet.

Run: python3 tests/test_check.py   (needs ffmpeg/ffprobe)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "skills/spotlight/scripts/footage.py"


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True)


def check(*args, ok=True):
    r = subprocess.run([sys.executable, F, "check", *map(str, args)], capture_output=True, text=True)
    assert (r.returncode == 0) == ok, (r.returncode, r.stdout, r.stderr)
    return r


def main():
    with tempfile.TemporaryDirectory(prefix="check test 50% ٪ ") as tmp:  # spaces, a literal '%' and non-Latin in the path
        d = Path(tmp)
        # 3 s moving, 2 s frozen (last frame cloned), 1 s moving; a tone mastered near -14 LUFS
        ff("-f", "lavfi", "-i", "testsrc2=size=320x568:rate=30:duration=3", "-f", "lavfi", "-i", "testsrc2=size=320x568:rate=30:duration=1",
           "-f", "lavfi", "-i", "sine=f=330:d=6:sample_rate=48000",
           "-filter_complex", "[0:v]tpad=stop_mode=clone:stop_duration=2[a];[a][1:v]concat=n=2:v=1[v];[2:a]loudnorm=I=-14:TP=-2[s]",
           "-map", "[v]", "-map", "[s]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", d / "held.mp4")
        check(d / "held.mp4", "--out", d / "out")
        r = json.loads((d / "out" / "check.json").read_text())
        assert r["frames"] == 180 and r["size"] == [320, 568], r
        assert len(r["frozen"]["long_holds"]) == 1, r["frozen"]
        a, b = r["frozen"]["long_holds"][0]
        assert abs(a - 3.0) < 0.25 and abs(b - 5.0) < 0.25, (a, b)
        assert abs(r["frozen"]["total"] - 2.0) < 0.35, r["frozen"]
        assert abs(r["loudness"]["I"] + 14) < 1.0 and r["loudness"]["TP"] <= -1.0, r["loudness"]
        assert r["failures"] == [] and any("hold" in w for w in r["warnings"]), r
        assert (d / "out" / "check-sheet.jpg").exists()

        # the end card is exempt: a 2 s hold at the very end passes with --end-card 2
        ff("-f", "lavfi", "-i", "testsrc2=size=320x568:rate=30:duration=4", "-vf", "tpad=stop_mode=clone:stop_duration=2",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", d / "endcard.mp4")
        check(d / "endcard.mp4", "--end-card", "2")
        r = json.loads((d / "check.json").read_text())
        assert r["frozen"]["long_holds"] == [], r["frozen"]
        check(d / "endcard.mp4")
        r = json.loads((d / "check.json").read_text())
        assert len(r["frozen"]["long_holds"]) == 1, r["frozen"]

        # no audio stream: loudness is None, not a failure
        assert r["loudness"] is None and r["failures"] == [], r

        # far too loud: true peak above -1 dBTP is a hard failure (exit 1)
        ff("-f", "lavfi", "-i", "testsrc2=size=320x568:rate=30:duration=2", "-f", "lavfi", "-i", "sine=f=440:d=2:sample_rate=48000",
           "-af", "volume=18dB", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", d / "loud.mp4")
        check(d / "loud.mp4", ok=False)
        r = json.loads((d / "check.json").read_text())
        assert any("true peak" in x for x in r["failures"]), r["failures"]

        # prep under a '%' path still writes its video contact sheets (image2 would read '%' as a frame pattern)
        r = subprocess.run([sys.executable, F, "prep", d / "prep work", d / "held.mp4"], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        m = json.loads(

*(truncated for brevity)*

---


## Master loudness (own BS.1770-4 meter)
*Source: `fahniazz` | signal=39.6*

- Integrated **-15.0 LUFS**, true peak **-1.2 dBTP**, LRA 2.6 LU, max momentary -9.0 LUFS, max short-term -12.5 LUFS
- Stems: voice -15.4 LUFS, music -25.8 LUFS, sfx -29.1 LUFS (voice gain +1.20 dB, same gain on every stem)
- Master limiter (4x oversampled look-ahead, ceiling -1.2 dBTP): max gain reduction 1.45 dB, active (>0.1 dB) on 3.53 % of samples, >0.5 dB on 0.63 %

ffmpeg ebur128 cross-check:
```
Summary:
  Integrated loudness:
    I:         -15.0 LUFS
    Threshold: -25.0 LUFS
  Loudness range:
    LRA:         2.6 LU
    Threshold: -35.0 LUFS
    LRA low:   -16.2 LUFS
    LRA high:  -13.6 LUFS
  True peak:
    Peak:       -1.2 dBFS
```

---


## 12. Export, collisions and pitfalls
*Source: `Neelshah1810` | signal=38.7*

**MP4 (when the user chose MP4 or both):**
```bash
python verify.py film.html mp4                 # → film.mp4 + film.jpg (poster), 30 fps, at the stage size, score at −14 LUFS
python verify.py film.html mp4 60 --scale 2    # 60 fps 4K master
python verify.py film.html mp4 --vo vo.mp3     # a voiceover mixed over the ducked score
```
- `mp4` renders the score in a fresh page load, then streams every frame (seek, screenshot) into FFmpeg. Nothing plays in real time, so the result is frame-accurate on any machine.
- Use −14 LUFS for the web, YouTube and social. The file gets `+faststart`, so it starts playing before it has fully downloaded.
- Check the result: `ffprobe -v error -show_entries stream=codec_name,width,height,duration -of compact film.mp4`, plus a look at `film.jpg`.

**CSS collision audit** (whenever you reuse an existing stylesheet):
```python
import re; base = open('base.css').read(); mine = set(c for m in re.findall(r'class="([^"]+)"', open('film.html').read()) for c in m.split())
for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', base):
    hit = [c for c in mine if re.search(r'\.' + re.escape(c) + r'(?![\w-])', sel)]
    if hit: print(hit, '→', sel.strip()[:80])
```

**Hard-won pitfalls:**
- **Silent render crashes.** An exception inside `seek()` doesn't fire page error events. The sweep in `verify.py` catches it, so always read its line.
- **Descenders.** Masked words clip descenders mid-rise. That's fine in motion, but check the at-rest frames.
- **Hidden elements.** `display:none` measures as zero, so `measure()` un-hides before reading sizes.
- **Gated elements and CSS `display:none`.** `show()` clears the inline style, so an element that CSS hides with `display:none` stays hidden for ever. Hide gated elements only through `show()` (or opacity), never in the stylesheet.
- **Line draws.** A zero-length dash with `stroke-linecap: round` still paints a dot, and a `pathLength` dash at offset 1 can leave a sliver. Keep a stroke at opacity 0 until its draw starts.
- **Width overflow.** Long lines overflow; measure them and auto-fit the font size against the real column width.
- **Camera zooms.** New items must appear inside the frame. Pull back in stages, each on a beat.
- **Timing budgets.** An element on screen for 0.66 s must finish all its internal motion inside 0.6 s. Scale the durations (`prepCard(c, stagger, speed)`).
- **Transitions.** Sequence motion so elements never pass through each other: the headline clears the area before the product rises.
- **Sidechain automation.** Put ducking on a separate gain node, never on the envelope gain, and ramp it (never jump) to avoid clicks.
- **Offline vs live audio.** `renderWav()` replaces the live audio context, so run it in its own `?record` page load (which `verify.py wav` does).
- **Edits.** When the user asks for one change ("only change X"), make a surgical edit and keep a backup first. Re-verify those frames and their neighbours, and change nothing else.
- **Asking.** Don't ask what you can decide. Report what you verified, what you assumed (sample data, story devices like a clock), and how to watch it (sound on, Chrome or Edge).
- **Clicks at note starts.** A new GainNode is at gain 1 until its first scheduled event, so one full-level sample leaks through before an envelope begins. Every instrument here sets `g.gain.value = 0.0001` first; do the same in any instrument you add, and check that `analyze.py` reports 0 clicks.
- **Short-form specifics:**
  - `verify.py` reads the 1080×1920 stage from the film; no `--size` is needed.
  - Don't put key text in the bottom 20% (platform UI).
  - Don't start with the logo.
  - Keep claims true; ad platforms reject exaggerated claims.

---


## Master loudness
*Source: `Jwrede` | signal=37.6*

- Own BS.1770-4 meter: integrated **-14.0 LUFS**, true peak **-1.2 dBTP**, LRA 2.0 LU, max momentary -9.5, max short-term -12.3 LUFS
- Stems: voice -13.5, music -25.5, sfx -33.8 LUFS (master gain +3.07 dB on all)
- Voice before the master: -16.6 LUFS, true peak 0.0 dBTP; music rides: 28.62-29.30 s -5 dB
- Limiter (4x oversampled look-ahead, 30 ms release, ceiling -1.2 dBTP): max gain reduction 4.58 dB, active on 22.89 % of samples

ffmpeg ebur128:
```
Summary:

  Integrated loudness:
    I:         -14.0 LUFS
    Threshold: -24.1 LUFS

  Loudness range:
    LRA:         2.0 LU
    Threshold: -34.1 LUFS
    LRA low:   -15.0 LUFS
    LRA high:  -13.0 LUFS

  True peak:
    Peak:       -1.2 dBFS
```

---


## Task 5: Kit: `web` shots and text cards that never freeze
*Source: `AmirSbss` | signal=37.5*

**Files:**
- Modify: `skills/spotlight/kit/kit.js` (`drawShot`, the header comment), `skills/spotlight/kit/scene.html` (add `#web`)
- Test: `tests/test_kit.sh`: add the web-shot and card-motion cases

**Interfaces:**
- Consumes: `footage.py check` (Task 2) and `encode`; `capture.mjs`.
- Produces two new shot forms:
  - **`{ a, b, web: "site/full.png", scroll: [y0, y1] }`**: the image is drawn at the output width and scrolled from `y0` to `y1` (output pixels) with `inOutCubic` easing.
  - **`{ a, b, still, filter, drift: [x0, x1] }`**: a horizontal drift in percent of width. **Default for stills with a `filter`** (text-card backdrops): `push: [1.10, 1.30]` and `drift: [-4, 4]`, unless overridden.

- [ ] **Step 1: Write the failing tests**: add to `tests/test_kit.sh`, before `echo "kit: ok"`:

```bash
# web shot: a tall page scrolls from y0 to y1 at the output width
k="$t/web"; mkdir -p "$k"; cp "$ROOT/skills/spotlight/kit/scene.html" "$ROOT/skills/spotlight/kit/kit.js" "$k/"; : > "$k/fonts.css"
ln -s "$t/node_modules" "$k/node_modules"
$IM -size 320x500 xc:red -size 320x1000 xc:gray50 -size 320x500 xc:blue -append "$k/full.png"
echo 'window.SPOTLIGHT = { width: 320, height: 568, duration: 1, shots: [ { a: 0, b: 1, web: "full.png", scroll: [0, 1432] } ] };' > "$k/timeline.js"
(cd "$k" && node "$ROOT/skills/spotlight/scripts/capture.mjs" stills 0 0.99 >/dev/null)
read -r r g b <<< "$(px "$k/check/t0.00.png" 160 100)"; (( r > 200 && b < 60 )) || { echo "FAIL: web shot top not red ($r $g $b)"; exit 1; }
read -r r g b <<< "$(px "$k/check/t0.99.png" 160 500)"; (( b > 200 && r < 60 )) || { echo "FAIL: web shot not scrolled to the bottom ($r $g $b)"; exit 1; }

# text card over a blurred still: never reads as frozen (no hold > 0.6 s), with grain off so it can't cheat
c="$t/card"; mkdir -p "$c"; cp "$ROOT/skills/spotlight/kit/scene.html" "$ROOT/skills/spotlight/kit/kit.js" "$c/"; : > "$c/fonts.css"
ln -s "$t/node_modules" "$c/node_modules"
ffmpeg -v error -y -f lavfi -i "testsrc2=size=640x1136" -frames:v 1 "$c/bg.jpg"
cat > "$c/timeline.js" <<'JS'
window.SPOTLIGHT = { width: 320, height: 568, duration: 4, grain: 0,
  shots: [ { a: 0, b: 4, still: "bg.jpg", filter: "blur(16px) brightness(.42)" } ] };
JS
python3 - "$c/scene.html" <<'PY'
import sys; p = sys.argv[1]; s = open(p).read()
card = '<div class="cap mid" data-a="0.2" data-b="3.9"><div class="rule"></div><div class="row" data-at="0.3"><span class="n">01</span><span class="t">First</span></div><div class="row" data-at="0.5"><span class="n">02</span><span class="t">Second</span></div></div>'
open(p, "w").write(s.replace('<div id="end">', card + '\n  <div id="end">'))
PY
(cd "$c" && node "$ROOT/skills/spotlight/scripts/capture.mjs" frames >/dev/null && python3 "$ROOT/skills/spotlight/scripts/footage.py" encode out none card.mp4 >/dev/null)
python3 "$ROOT/skills/spotlight/scripts/footage.py" check "$c/card.mp4" --out "$c/chk" >/dev/null || true
python3 -c "import json,sys; r=json.load(open('$c/chk/check.json')); h=r['frozen']['long_holds']; sys.exit(0 if not h else print('FAIL: card holds', h) or 1)"
```

- [ ] **Step 2: Run them and watch them fail**

Run: `bash tests/test_kit.sh`
Expected: `FAIL: web shot top not red`. The kit doesn't know `web` yet, so it shows a broken or empty frame. Once web is implemented, the card case fails with `FAIL: card holds [[…]]`: the current still push (1.0→1.025) is too slow to count as motion.

- [ ] **Step 3: Implement**

In `scene.html`, add `<img id="web" alt="">` right after `<img id="panel" alt="">`, and this CSS inside `<style>`:
```css
  #web { position: absolute; left: 0; top: 0; width: 100%; height: auto; opacity: 0; will-change: transform; }
```
In `kit.js`, add `web` to the lookups: `const foot = $("#foot"), panel = $("#panel"), web = $("#web"), grain = $("#grain");`. Then replace the whole `async function drawShot(t) { … }` with:
```js
  async function drawShot(t) {
    const s = P.shots.find((s) => t >= s.a && t < s.b) || P.shots[P.shots.length - 1];
    const p = clamp((t - s.a) / (s.b - s.a));
    const e = inOutCubic(p);
    const src = s.clip ? `${s.clip}/${String(frameAt(s, t)).padStart(5, "0")}.jpg` : (s.still || s.web);
    const card = Boolean(s.filter && s.still);  // a text-card backdrop: keep it visibly moving
    const [from, to] = s.push || (card ? [1.10, 1.30] : [1, 1.025]);
    const [dx0, dx1] = s.drift || (card ? [-4, 4] : [0, 0]);
    const scale = from + (to - from) * e, dx = dx0 + (dx1 - dx0) * e;
    if (s.

*(truncated for brevity)*

---


## 9.4 `world.ts`: rig, sun per shot, uniforms, blobs
*Source: `paullabs` | signal=37.2*

In the constructor:

```ts
import { TONE, CHAR, twoTone } from "./shade";
// sun disc direction for depth.md's sky/sun sprite: keep a vector
private sunDir = new THREE.Vector3();
// contact blobs: one instanced multiply-decal, drawn after ground (renderOrder 0.5) and before cards (renderOrder 1)
private blobs = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({
  uniforms: { uRatio: { value: new THREE.Color(0.62, 0.58, 0.58) } },
  vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }",
  fragmentShader: "uniform vec3 uRatio; varying vec2 vUv; void main(){ float r = length(vUv * 2.0 - 1.0); float m = 1.0 - smoothstep(0.72, 1.0, r); gl_FragColor = vec4(mix(vec3(1.0), uRatio, m), 1.0); }",
  transparent: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
  blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
}), 160);
// ...in the constructor body: this.blobs.renderOrder = 0.5; this.blobs.frustumCulled = false; R.add(this.blobs);
// and give every Actor mesh renderOrder = 1 (cast.ts), so cards are drawn over the multiplied ground.
```

In `update()`, replace the "light, sky, fog" block:

```ts
const L = LIGHTS[s.light];
// camera-relative sun, frozen per shot: use the camera at the shot's first frame
const c0 = camAt(id, s.a);
let fx = c0.look[0] - c0.pos[0], fz = c0.look[2] - c0.pos[2]; const fn = Math.hypot(fx, fz) || 1; fx /= fn; fz /= fn;
const az = THREE.MathUtils.degToRad(s.sunAz ?? L.az), el = THREE.MathUtils.degToRad(s.sunEl ?? L.el);
const hx = fx * Math.cos(az) - fz * Math.sin(az), hz = fz * Math.cos(az) + fx * Math.sin(az); // screen right = (-fz, fx)
const sunDir = this.sunDir.set(hx * Math.cos(el), Math.sin(el), hz * Math.cos(el));
this.sun.color.set(L.sunCol); this.sun.intensity = L.sunI;
this.hemi.color.set(L.sky); this.hemi.groundColor.set(L.ground); this.hemi.intensity = L.hemiI;
this.fill.intensity = 0;                                    // not used by the two-tone shading
const Rr = THREE.MathUtils.clamp(dist * 1.15 + 7, 12, 95);
this.sun.position.copy(focus).addScaledVector(sunDir, 220); this.sun.target.position.copy(focus);
// (shadow camera as today)
this.sun.shadow.bias = L.bias; this.sun.shadow.normalBias = L.normalBias * (Rr / 12);
TONE.uLitCol.value.set(...L.lit); TONE.uShadeCol.value.set(...L.shade); TONE.uShadeLift.value.set(...L.lift);
TONE.uLambert.value = L.lambert; TONE.uSideK.value = L.sideK; TONE.uTerm.value = L.term;
CHAR.uCharTint.value.set(...L.charTint); CHAR.uCharShade.value = L.charShade; CHAR.uGrad.value = L.charGrad;
CHAR.uBodyGrad.value = L.bodyGrad; CHAR.uSideTint.value.set(...L.sideTint);
(this.blobs.material as THREE.ShaderMaterial).uniforms.uRatio.value.setRGB(...L.blob);
// sky + fog: depth.md 6.5 (top/hor/skyCurve/fog/fogNear/fogFar); sun disc sprite (depth.md 6.4) at cam + sunDir*900, colour L.sunDisc
```

In the actor loop:
- Delete `a.mat.emissive.set(tint)`.
- Add `a.mesh.castShadow = L.actorShadow;`.
- Add one blob per standing card (skip `crowd: "water"` shots and swing riders):

```ts
const hl = Math.hypot(sunDir.x, sunDir.z) || 1, ox = -sunDir.x / hl, oz = -sunDir.z / hl;   // away from the sun
this.e.set(-Math.PI / 2, Math.atan2(-ox, -oz), 0, "YXZ");                                     // long axis along shadow
this.m4.compose(this.v.set(p.x + ox * 0.25 * sc2, p.y + 0.012, p.z + oz * 0.25 * sc2), this.q.setFromEuler(this.e),
                this.s3.set(0.7 * sc2, 1.1 * sc2, 1));
this.blobs.setMatrixAt(bi++, this.m4);
// after the loop: this.blobs.count = bi; this.blobs.instanceMatrix.needsUpdate = true;
```

Blob values: an ellipse 0.7 × 1.1 m offset 0.25 m away from the sun. Its multiply is `L.blob` (day Y ≈ .59 = the
reference .52-.74). The soft rim is the outer 28 % of the radius, ≈ 0.1 m, which is ~10-14 px @720 in a medium shot (reference 3-12).

**Day vs golden card shadows.**
- In day the cards do not cast: with az 75 the sun is only 15° off the card plane, so the card would cast a thin sliver of a shadow. Reference day frames show blobs instead.
- In golden they cast long silhouettes plus a light contact blob, as in s01-s04.
- This refines characters.md's "keep the cast shadow + blob".

---


## 2. `tools/render_frames.mjs` (the renderer)
*Source: `EGSECDA` | signal=36.8*

Drives any page that exposes `window.ready` (Promise) and `window.renderFrame(t)` through headless Edge/Chrome **with the GPU**, captures every frame and pipes it into ffmpeg. Frame `n` (absolute) always shows `t = n / fps`; the range is `[round(start·fps), round(end·fps))`.

```bash
node tools/render_frames.mjs --url engine/index.html --out render/test.mp4 --start 62.5 --end 66 --mode blob --workers 1
node tools/render_frames.mjs --url "engine/index.html?tl=tests/rain.js" --start 62.5 --end 66.2 --mode blob --out render/tests/rain.mp4 --audio audio/song.wav
node tools/render_frames.mjs --url engine/index.html --out render/frames/ --start 70 --end 71        # a directory = PNG sequence
```
Main options (`--help` for all): `--url` · `--start/--end` (seconds, `375f` frames, or `m:ss.xxx`; default end = `window.__zankoMeta.duration`) · `--fps 30` · `--width/--height` · `--out` (.mp4/.mkv/.mov or a directory) · `--workers N` (contiguous segments in parallel) · `--browsers M` · `--channel` · `--mode` · `--codec nvenc|x264|hevc|none` · `--cq 17` · `--crf 15` · `--preset` · `--audio` + `--audio-offset` · `--preview` (half resolution, NVENC p3 CQ 23) · `--selector canvas` · `--stats FILE` · `--keep-parts` · `--allow-software` · `--verbose`.

Capture modes:
| mode | how | notes |
|---|---|---|
| **`blob`** | `canvas.toBlob(PNG)` in the page → POST to the local server → ffmpeg `image2pipe` | **used for 残光**; works for WebGL and 2D canvases, robust |
| `raw` (default) | `gl.readPixels` → raw RGBA → ffmpeg `rawvideo` (vflip) | WebGL canvas only |
| `rawpbo` | async readback through 3 pixel-pack buffers + fences | WebGL only |
| `rawvf` | `VideoFrame.copyTo` RGBA | 2D or WebGL |
| `webcodecs` | in-page H.264 `VideoEncoder` (`--wc-bitrate`) | no ffmpeg encode quality control |
| `dataurl`, `cdpshot`, `screenshot` | debugging fall-backs | slow |

Measured (RTX 3080, Edge, ANGLE D3D11, 6796 frames): **blob, 3 workers → 30.9 fps** at 1920×1080 (render ≈ 5.4–6.0 ms/frame, PNG readback ≈ 85–90 ms/frame, ffmpeg write ≈ 2.3 ms; 220 s render + 1 s mux); the 9:16 build ran at **36.4 fps** (render ≈ 7 ms, readback ≈ 72 ms). Readback dominates, so more workers help until the GPU or CPU saturates (3 was the sweet spot); page load ≈ 3 s per worker.

What it does for determinism and quality:
- Injects a per-frame reseedable `Math.random` (`__zankoSeed(f)` before every frame) on top of the page's own seeded shim.
- Aborts if the page is software-rendered (SwiftShader / WARP / llvmpipe) unless `--allow-software` — software WebGL is ~10× slower and can differ.
- Explicit **BT.709 limited-range** RGB→YUV conversion (`scale=out_color_matrix=bt709:out_range=tv`; swscale's default would be BT.601) and BT.709 container tags.
- NVENC: `h264_nvenc -preset p7 -tune hq -rc vbr -cq <cq> -b:v 0 -maxrate 120M -bufsize 240M -profile:v high -spatial-aq 1 -temporal-aq 1 -aq-strength 8 -rc-lookahead 32 -bf 3 -b_ref_mode middle -g <2·fps> -pix_fmt yuv420p`. x264 fallback: `-preset slow -crf <crf> -tune film -profile:v high -g <2·fps> -keyint_min <2·fps> -sc_threshold 0`.
- Each worker writes a segment; segments are concatenated with `-c copy` (keyframe interval = segment start by construction) and the audio is muxed (`-ss start+offset`, `apad` to the video length, AAC 320 k 48 kHz).

---


## 18. Mix and master: loudness, range, peaks, width and brightness · `mix-master`
*Source: `VisualxIntelligence` | signal=36.8*

Family: mix. See `finishing.md` (the loudness pass and the mux).

**Job.** Loudness and range are part of the character: a quiet, dark master reads premium and calm; a loud, narrow master reads social and
aggressive. The range should come from the arrangement (gaps, breakdowns), not from unlimited peaks.

**Numbers.** Integrated -19 to -14 LUFS (aim -15; -23 to -7 by character); loudness range 0.4-16 LU (aim about 2.4); ship -1 dBTP; side/mid -21
to -4 dB (aim -12 to -15; a wide mix -5 to -8.5); brightness (spectral centroid) dark 280-450 Hz to bright 1.8-3.4 kHz; effects 6-20 dB over the
bed, 15-35 dB in bare passages, 20-49 dB for strong accents after gaps.

**Presets.**
- *Huge range.* -10 LUFS integrated with a 15.7 LU range from a long quiet breakdown in the middle.
- *Effects over a constant bed.* Effects +8 to +20 dB over the bed at their onset; the bed never ducks.
- *Pops over the bed.* UI pops 6-12 dB over the bed; the bed ducked only for the voice.
- *Quiet, dark master.* About -22 LUFS integrated with a dark centroid: premium and calm.
- *Loud, narrow master.* About -7 LUFS with a 0.4 LU range: social, aggressive.

**Rich.** A target set by the film's character; range from the arrangement; -1 dBTP; effects mono centre and the bed wide; brightness matched to
the picture (a dark film, a dark master).

**Cheap.** Everything slammed to -9 LUFS with no range; clipping; effects louder than the bed's accents everywhere; a bright, harsh master on a dark
film.

**Level.** A two-pass loudness normalisation to the target, then a true-peak limiter at -1 dBTP.

```ts
// two-pass EBU R128 normalisation with CPU ffmpeg; run pass 1, read its JSON, run pass 2 (linear when possible)
export const pass1 = (inp: string, I: number, LRA = 7) => `ffmpeg -hide_banner -i ${inp} -af loudnorm=I=${I}:TP=-1.0:LRA=${LRA}:print_format=json -f null -`;
export const pass2 = (inp: string, out: string, I: number, m: { input_i: string; input_tp: string; input_lra: string; input_thresh: string; target_offset: string }, LRA = 7, lowpassHz?: number) =>
  `ffmpeg -y -i ${inp} -af "${lowpassHz ? `lowpass=f=${lowpassHz}:p=1,` : ''}loudnorm=I=${I}:TP=-1.0:LRA=${LRA}:measured_I=${m.input_i}:measured_TP=${m.input_tp}:` +
  `measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true,alimiter=limit=0.89:level=false" -ar 48000 ${out}`;
// targets by character
export const TARGETS = { calmPremium: { I: -19, LRA: 4 }, standard: { I: -14.8, LRA: 3 }, arranged: { I: -12, LRA: 10 }, socialLoud: { I: -9, LRA: 2 }, dark: { I: -22, LRA: 2, lowpassHz: 9000 } };
```

---


## Task 4: `browser.mjs` + `site.mjs` (website input)
*Source: `AmirSbss` | signal=35.2*

**Files:**
- Create: `skills/spotlight/scripts/browser.mjs`, `skills/spotlight/scripts/site.mjs`
- Modify: `skills/spotlight/scripts/capture.mjs`: use `browser.mjs`
- Create: `tests/fixtures/site/index.html`, `tests/fixtures/site/styles.css`, `tests/fixtures/site/logo.svg`, `tests/fixtures/site/fa.html`, `tests/fixtures/site/infinite.html`
- Test: `tests/test_site.sh`

**Interfaces:**
- Produces:
  - `browser.mjs` exports `async function launch()`, which returns a playwright `Browser`. It resolves `playwright-core` from `process.cwd()` and exits 2 with an install hint when it's missing. It picks Chromium from `$CHROMIUM`, `/usr/bin/chromium`, `/usr/bin/chromium-browser`, `/usr/bin/google-chrome`, the macOS Chrome/Chromium app paths, or else playwright's own browser.
  - `site.mjs`: `node site.mjs <url-or-file> <workdir> [--size WxH]` writes `<workdir>/site/`:
    - `copy.json`: `{url, title, lang, dir, description, og:{…}, headings:[{level,text}], paragraphs:[…], ctas:[{text,href}], nav:[…]}`;
    - `brand.json`: `{background, text, accent, fonts:[…], logo, images:[…]}`;
    - `page.html`;
    - `screens/01.png …` (at most 12);
    - `full.png` (height capped at 12000 px);
    - `assets/` with the logo and up to 6 large images.

    It runs with a 45 s navigation timeout and a 90 s total cap, and exits 0 with whatever it captured.

- [ ] **Step 1: Write the fixture site**

`tests/fixtures/site/styles.css`:
```css
:root { --bg: #0f172a; --ink: #f8fafc; --accent: #f59e0b; }
html, body { margin: 0; background: var(--bg); color: var(--ink); font-family: "Fixture Sans", Georgia, serif; }
header { display: flex; align-items: center; gap: 12px; padding: 16px; }
header img { width: 48px; height: 48px; }
section { min-height: 900px; padding: 40px 24px; border-top: 1px solid #334155; }
.btn { display: inline-block; background: var(--accent); color: #111; padding: 12px 20px; border-radius: 8px; text-decoration: none; }
.cookie-banner { position: fixed; left: 0; right: 0; bottom: 0; height: 160px; background: rgb(255, 0, 255); color: #000; display: flex; align-items: center; justify-content: center; gap: 16px; }
```
`tests/fixtures/site/logo.svg`:
```svg
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><circle cx="32" cy="32" r="28" fill="#f59e0b"/></svg>
```
`tests/fixtures/site/index.html`:
```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Fixture Co — boats for cats</title>
<meta name="description" content="Fixture Co builds small boats for cats.">
<meta property="og:title" content="Fixture Co">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<header><img class="logo" src="logo.svg" alt="Fixture Co logo"><nav><a href="#how">How it works</a> <a href="#price">Pricing</a></nav></header>
<section><h1>Boats for cats</h1><p>Every cat deserves a boat.</p><a class="btn" href="#start">Get a boat</a></section>
<section id="how"><h2>How it works</h2><p>Pick a boat. We deliver it.</p></section>
<section id="price"><h2>Pricing</h2><p>Boats from one fish.</p><button class="btn">Order now</button></section>
<div class="cookie-banner" id="cookie-consent">We use cookies <button>Accept</button></div>
<script>document.querySelector('#cookie-consent button').onclick = () => document.querySelector('#cookie-consent').remove();</script>
</body>
</html>
```
`tests/fixtures/site/fa.html`:
```html
<!doctype html>
<html lang="fa" dir="rtl">
<head><meta charset="utf-8"><title>شرکت نمونه</title><link rel="stylesheet" href="styles.css"></head>
<body>
<section><h1>یک نماینده برای همه کارها</h1><p>پاسخ از همان کسی می‌آید که کار را انجام می‌دهد.</p><a class="btn" href="#c">تماس</a></section>
</body>
</html>
```
`tests/fixtures/site/infinite.html`:
```html
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Endless</title><link rel="stylesheet" href="styles.css"></head>
<body>
<h1>Endless feed</h1>
<div id="feed"></div>
<script>
  // grows forever as you scroll: site.mjs must still finish
  const feed = document.getElementById("feed");
  const more = () => { for (let i = 0; i < 5; i++) { const s = document.createElement("section"); s.textContent = "item"; feed.append(s); } };
  more(); addEventListener("scroll", () => { if (innerHeight + scrollY > document.body.scrollHeight - 1200) more(); });
</script>
</body>
</html>
```

- [ ] **Step 2: Write the failing test**: `tests/test_site.sh`

```bash
#!/usr/bin/env bash
# Self-check for site.mjs: copy, brand, screens, full page, assets; RTL text; en

*(truncated for brevity)*

---


## 3.2 Darker night with warm pools (lights.ts `LIGHTS.night` + a new additive decal)
*Source: `Jwrede` | signal=35.0*

```ts
// LIGHTS.night, was lit [1.05,1.12,1.5], shade [0.3,0.34,0.62], lift [0.05,0.07,0.18]
lit: [0.32, 0.42, 0.95], shade: [0.07, 0.09, 0.30], lift: [0.006, 0.01, 0.04],
```
- **Model:**
  - Quay wall: lit #5b6087 (Y .12), shade #1c255f (Y .024).
  - Pale stone: lit #737480, shade #2a2d58.
  - The shade colours match the reference ambient (#121755-#2e3371), and the frame median should fall from .22 to about .05-.08.
- **Faces stay bright without any change.** cardshade.ts normalises the tint by luma (`tintK /= pow(luma, uNorm)`) and ignores `lit`. The face/surround contrast at night therefore rises toward the reference value of 3-6 by itself.
- **Pools of light** under lit windows and lamps (night shots 13-15). Add to cardshade.ts next to `blobMaterial`:
```ts
/** night light pool: ADDS warm light to the ground (radial texture, peak 1 at the centre) */
export const poolMaterial = (map: THREE.Texture) => new THREE.MeshBasicMaterial({
  map, color: new THREE.Color(0.55, 0.36, 0.16), // linear; ~#ffc26e at the centre on top of the ambient
  transparent: true, depthWrite: false, fog: false, toneMapped: false, blending: THREE.AdditiveBlending,
  polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, side: THREE.DoubleSide,
});
```
- **Where the pools go.**
  - In cast.ts, push them like `blob(...)` with the key `pool|night`: `flat: true`, w and h 2.4-4 m, placed 0.02 m above the ground below each lit window of GLOW_MATS within about 30 m of the camera, and under one lamp near the figures.
  - Peak target: about 15x the ambient ground (reference 20x).
  - The texture is a radial falloff `(1 - r^2)^2`, with no hard rim.
  - A Kenney `lantern.glb` (present in `public/bridge/kenney`) on the quay wall or the platform would give the lamp pool a visible source in shots 13-14.
- **Window emissive.** Keep (3.4, 2.2, 0.9). The measured warm colour #d0ad61-#e0ca66 is a little yellower than the reference (#e3b182-#eebc73). If the grade agent agrees, use (3.4, 2.0, 1.0).

---


## core.js
*Source: `codewithsiddique-04` | signal=34.8*

| Export | Use |
|---|---|
| `THREE, V3, clamp, lerp, smooth, ease(t0, t1, t), DEG, rng(seed), canvas(w, h), ctex(canvas, repeat?)` | helpers |
| `W, H, FPS` | 1080, 1920, 30 |
| `table(dur, dt?)` → `{arr, n, dt, at(t)}` | precomputed 1-D motion; fill `arr[i]` for time `i*dt`, read with `at(t)` |
| `track(keys)` → `(t) => [px,py,pz,lx,ly,lz,rollDeg,fov]` | camera keys `[t, px, py, pz, lookX, lookY, lookZ, roll, fov]`, cubic Hermite |
| `aim(camera, k, base)` | place a camera from one `track` sample, relative to world point `base` |
| `run({shots, captions, samples?, overlay?})` | starts the page; see below |

**Shots:** `{start, end, stage, update(t, lt), type?, grade?, in?: {type: 'dissolve', frames, slow?}, marks?, dof?, bed?, locked?}`
- `update` must be a pure function of time (a render may start anywhere; dissolves call the outgoing shot past its end).
- `in: {type: 'dissolve', frames: 5..12}` blends from the previous shot, centred on `start` (reference: 5-9 frames on
  time jumps). `slow: true` allows up to 18 frames, only for the reveal or the final calm act. A hard cut needs no `in`.
- Motion blur never crosses a cut: every sub-frame is clamped into the time range of the shot it draws (that range is
  widened by half a dissolve on a side that dissolves), so the frames next to a hard cut are never a mix of both shots.
- `type`: the setup, one of `interior pov tracking house twoshot talker device wide`. It sets the head-width range
  (head width / frame width) the check wants for the shot's **hero** head: talker 0.35-0.65, device (a face filling a
  camera view) 0.5-0.8, twoshot 0.15-0.35, interior 0.2-0.4, house 0.08-0.15, wide 0.06-0.12; tracking and pov have
  none. Give every shot a type.
- `grade`: CSS filter for the shot (use `stage.grade`).
- `marks`: `{name: {get: () => Vector3 world, R?, size?, when?: [t0, t1], y?: [a, b], w?: [a, b], caption?: false, hero?: true}}` for
  `film.mjs check`: off frame / behind camera / near-plane clipping fail; caption band (66–76%), side edge, `y`
  range and head width `w` (with `R`) warn per probe. Give every face a mark. The hero mark is the one with
  `hero: true`, else the first head mark (with `R`) that is not `caption: false`; an explicit `w` on it beats the type's range. `size` (things without `R`, default 2.5 m) is the
  marked thing's own extent, so a car's body does not count as hiding the car.
- `dof: { cInf, focus, max? }`: lens blur (see "The look"). `bed`: the shot's ambience (see "Sound").
  `locked: true`: a deliberate locked-off camera (the dash cam's own view), so the camera-motion rule skips the shot.

**What `film.mjs check` tests** (geometry only, no pixels; run it over the whole video before every sheet). It ends
with a `FAIL rules:` line (each failing rule and its count) and exits with code 1 when anything FAILs (0 otherwise), so a
pipeline step can stop on it. `--verbose` also prints one info line per shot (camera %/s, hero head width).
- every mark: in frame, not behind the camera or clipped, and **not hidden**: a ray from the lens to the face that hits
  an opaque object first is a FAIL within 2.5 m of the lens, a WARN further away (it names the object and its position);
- **covered frame**: one surface within 2 m of the lens covering 40 % (WARN) or 55 % (FAIL) of a 6x10 ray grid: a
  panel, a wall, or the inside of a car body;
- **signs**: every readable `sign()` (wider than 10 % of the frame, facing the camera) must be fully inside the frame,
  not more than 12 % behind a character's head, and not behind an object (WARN);
- **label overhang** (`decal-overhang`, FAIL): a sticker, label or decal registered with `readable(mesh, label, { on:
  surface })` must sit on that surface at all four corners. A flat card on a round or tapered object hangs in the air
  past its edge; curve it to the surface (an open cylinder segment for round things), shrink it or move it;
- **clipped art** (`clipped-art`, FAIL): a character whose head canvas has opaque pixels on its edge (hair, a hat, a bun
  or an accessory drawn taller than the room above the head, `HEAD_FRAC` in chars.js) looks sliced flat. Run the check on
  the look sheet so it is caught when the cast is created;
- **key text** (`text-cut`, FAIL): text the joke depends on (a number, a price, WINNER, a name, a label the narration
  names) must be fully inside the frame, not behind a head and not behind an object, for every frame it is in the shot
  (6 % of the frame width or wider). Register it with

*(truncated for brevity)*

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


## `starter.html`: the starter film (copy it to film.html)
*Source: `Neelshah1810` | signal=33.3*

<!-- file: starter.html -->
````html
<!doctype html>
<!--
  Tutorial starter (Professional style): a title, a 3-step HUD, a camera zoom per step, a spotlight before each click, cursor, typing, a keycap, a dropdown, a toast and a recap
  Watch     open in Chrome or Edge, click play. Space play/pause · ←/→ seek · M mute · F fullscreen · H hide controls
  Record    film.html?record → await window.videoReady → window.seek(t) per frame (silent, UI hidden)
  Score     window.renderWav({ rate, mono }) → WAV Blob of the whole score (run it in its own ?record page load)
  Params    ?t=12 opens at 12 s · ?autoplay · ?mute · ?loop
  Rules     every visual is a pure function of time t (render(t)); no CSS transitions/animations inside #stage
  Creative  --creativity:medium --typography:medium --animation:medium --motion:medium  (section 0: record the levels you resolve here)
-->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Acme — How to invite your team</title>
<style>
/* ===================== style tokens: swap for a preset (section 5) or the brand ===================== */
:root{--bg:#f1f5f9;--fg:#0f172a;--muted:#64748b;--line:#e2e8f0;--panel:#ffffff;--dark:#0f172a;--dark-ink:#f8fafc;--accent:#1d4ed8;--accent-ink:#ffffff;--accent-soft:#e0e7ff;--warn:#b45309;--ok:#047857;
  --display:'IBM Plex Sans','Segoe UI',system-ui,sans-serif;--ui:'IBM Plex Sans','Segoe UI',system-ui,sans-serif;--mono:'IBM Plex Mono',ui-monospace,Consolas,monospace;
  --w-display:300;--w-strong:600;--fs-display:120px;--track:-0.005em;--track-caps:0.1em;--margin:150px;--radius:8px;--btn-radius:6px}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#000;overflow:hidden}
body{font-family:var(--ui);color:var(--fg);-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}
#stage{position:absolute;left:0;top:0;transform-origin:0 0;overflow:hidden;background:var(--bg);visibility:hidden}
.ready #stage{visibility:visible}
.scene{position:absolute;inset:0;overflow:hidden}
.light{background:var(--bg);color:var(--fg)} .dark{background:var(--dark);color:var(--dark-ink)} .brand{background:var(--accent);color:var(--accent-ink)}
/* masked words and letters: generous padding so descenders survive at rest */
.wm{display:inline-block;overflow:hidden;vertical-align:top;padding:.08em .06em .24em;margin:-.08em -.06em -.24em;text-indent:0}   /* text-indent:0 so a hung quote (text-indent on the block) never shifts words inside their masks */
.w,.ch{display:inline-block}
.h1{position:absolute;left:var(--margin);font-family:var(--display);font-weight:var(--w-display);font-size:var(--fs-display);line-height:1.08;letter-spacing:var(--track);white-space:nowrap;transform-origin:0 50%}
.h1.c{left:0;right:0;text-align:center;transform-origin:50% 50%}
.ln{display:block;white-space:nowrap}
.eb{font-family:var(--display);font-weight:var(--w-strong);font-size:22px;letter-spacing:var(--track-caps);text-transform:uppercase;display:inline-flex;align-items:center;white-space:nowrap}
.sep{display:inline-block;width:2px;height:20px;background:currentColor;opacity:.25;margin:0 16px}
.num{font-variant-numeric:tabular-nums}
.sub{font-family:var(--display);font-weight:var(--w-display);font-size:40px;line-height:1.3;letter-spacing:var(--track)}
.xa{opacity:0}
.caret{display:inline-block;width:2px;height:1.05em;background:var(--accent);margin-left:1px;vertical-align:-.15em}
/* end-card lockup: REPLACE the placeholder mark with the official logo */
.lock{position:absolute;left:0;right:0;display:flex;align-items:center;justify-content:center;gap:40px}
.mk{display:block;width:140px;height:140px;overflow:hidden;flex:none}
.mk svg{display:block;width:100%;height:100%}
.wd{display:inline-block;overflow:hidden;padding:.06em .05em .16em;font-family:var(--display);font-weight:var(--w-strong);font-size:132px;line-height:1;letter-spacing:var(--track)}
.wd > span{display:inline-block}
.cta{display:inline-flex;align-items:center;gap:14px;height:84px;padding:0 38px;border-radius:var(--btn-radius);background:var(--accent);color:var(--accent-ink);font-family:var(--display);font-weight:var(--w-strong);font-size:32px}
/* ---------- player UI (outside the stage) ---------- */
#ui{position:fixed;inset:0;pointer-events:none;font:15px system-ui,sans-serif;color:#fff;z-index:10}
.rec #ui{display:none}
#start{position:absolute;inset:0;display:flex;flex-direction:column;gap:16px;align-items:center;justify-content:ce

*(truncated for brevity)*

---
