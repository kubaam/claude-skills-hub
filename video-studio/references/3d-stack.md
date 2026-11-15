# Three.js 3D stack

Installed in `~/.claude/vendor/video-3d-kit/node_modules` (separate from the animation kit, which pins an older three).

| Need | Package | License |
|---|---|---|
| Scene, camera, lights, materials | `three` | MIT |
| Realistic light (progressive path tracing) | `three-gpu-pathtracer` (+ `three-mesh-bvh`) | MIT |
| Bloom, depth of field, colour grading | `postprocessing` | Zlib |
| Fire, smoke, sparks, trails | `three.quarks` | MIT |
| Live sliders/colour pickers while designing | `tweakpane` | MIT |
| Rigid/soft body physics (WASM) | `jolt-physics` | MIT |

## Use in a HyperFrames/Playwright page
Copy (or hard-link) the needed `node_modules/<pkg>/build|dist` files next to `index.html`, then map them:
```html
<script type="importmap">{"imports":{
  "three":"./vendor/three/three.module.js",
  "three/addons/":"./vendor/three/addons/",
  "postprocessing":"./vendor/postprocessing/index.js",
  "three.quarks":"./vendor/three.quarks/three.quarks.esm.js"
}}</script>
```
Check each package's `package.json` `module`/`exports` field for the exact file before mapping; do not guess paths.

## Rules for rendered video
- Deterministic: drive every animation from the frame time HyperFrames/Remotion gives, never `Date.now()` or free-running `requestAnimationFrame`. Seed any randomness.
- Path tracer: render a fixed sample count per frame (it converges over samples), so budget time: sample count x frames.
- Physics: step Jolt with a fixed `1/fps` delta from frame 0; precompute and cache positions if seeking frames out of order.
- Tweakpane is for design time only; bake the chosen values into the spec and remove the pane before render.
