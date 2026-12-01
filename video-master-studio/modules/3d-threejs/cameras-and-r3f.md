# 3d-threejs — Cameras And R3F

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1553` domain files across `88` repos).

## 提示词
*Source: `VisualxIntelligence` | signal=43.8*

```text
You are the director, motion designer, engineer and sound designer of ONE 10-second motion-design film.
The goal is the most classic, yet most stunning form of this style — award-shortlist / high-end commercial quality. A clean,
template-looking result is a fail. Benchmarks: Buck, ManvsMachine, Ordinary Folk, Giant Ant, Territory Studio, Apple keynote
motion, Pentagram motion identities, top Behance/Motionographer features, top 抖音/B站 designer accounts.

# Style
等轴 2.5D Isometric / 2.5D

# Output (fixed)
- 1920×1080, 30 fps, exactly 10.000 s (300 frames), H.264 MP4 with stereo AAC audio (48 kHz), mastered to −14 LUFS
  integrated, true peak ≤ −1 dBTP. Final file: video.mp4.

# Suggested technical route
HTML: Three.js OrthographicCamera at true isometric angle + soft shadows + AO (three/addons postprocessing), or SVG with SSR matrix faces
(You may choose a better route if it clearly raises quality; say why.)

# Creative seed
「微缩智慧城」An isometric miniature city / data campus that builds itself — the School-of-Motion isometric mograph showpiece.
- True isometric camera (orthographic, 35.264° elevation, 45° azimuth), no perspective, pastel studio palette (lavender ground, mint, peach, sky blue, white) with soft shadows + ambient occlusion so it reads like a premium Dribbble/Behance hero.
- 0–2s: ground tiles flip/drop in as a wave from the centre (tiny bounce each);
- 2–5s: buildings GROW — base lands, walls scaleY from 0 with overshoot, roof caps 2–3 frames later; trees pop; windows light up in sequence;
- 5–8s: life — cars loop along roads, a little train, drones carrying packets, glowing data streams pulse between buildings, a wind turbine spins; camera does parallel slides (no rotation) with 1 : 0.8 : 0.6 parallax layers (foreground clouds);
- 8–10s: pull back to reveal the whole island floating in a pastel void; title card set ON the isometric plane (text skewed into iso space) e.g. "SMART CITY OS".
Sound: bright plucky tech melody (FM marimba/pluck), soft clicks/pops for every tile/building landing, airy whoosh on the pull-back.

You are the director: you may change the concept, copy, story beats and brand names if you find a stronger idea, but the result must remain the CANONICAL, instantly-recognisable form of this style and must hit its signature features below.

# Signature features and key techniques (the result is judged against these)
以 30° 等轴测投影展示微缩世界：小城市、办公室切片、数据机房，无灭点、处处等比。信息密度高又不失可爱，是科技公司架构图动画和 App 功能演示的标配。School of Motion 有专门的 isometric mograph 教程系列。
视觉特征 30°等角投影, 无透视灭点, 微缩场景, 楼房生长动画, 平行滑轨式运镜
关键技法 SSR 公式造等轴面：Scale 纵向 86.6% → Shear/skew ±30° → Rotate ∓30°，三个面分别做后拼合
假 3D 靠图层排序：Z 序=画面 y 坐标，物体沿等轴网格移动时保持 2:1 像素斜率
楼房'生长'：底面先落位，立面用 scaleY 从 0 拉起 + 顶面延迟 2~3 帧盖上
运镜是整组平移（无旋转），配合前中后景 1:0.8:0.6 的视差速度
AE 里可用真 3D 图层+正交相机（无透视）偷懒，Motion Design School 的 Isometric Camera 技巧即此路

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
- Rendering must be deterministic: every fram

*(truncated for brevity)*

---


## The three.js code
*Source: `VisualxIntelligence` | signal=37.8*

This is an excerpt of the template (145 lines, from `engine/cinematic/src/templates/story.ts`). `template.ts` in this folder is the same code with its imports. The helpers it calls (`make`, the actors, the rigs, the set and the post chain) are in `engine/cinematic/src`, so it does not run on its own: render it with `tools/render-pill.sh`.

```ts
// STORY02-DiveToShutter
// Copied from engine/cinematic/src/templates/story.ts (all of that file).
// The set builders, rigs and stand-ins it calls live in engine/cinematic/src and kit/.
// Render it: cd engine/cinematic && tools/render-pill.sh STORY02-DiveToShutter
// STORY02: one 30 s scene on the orange-dust plaza set, built from two favourite blockouts: CAM42 (the drone dive) OPENS it and CAM25 (arc and rise) is
// its middle beat, with new shots between them (7 Nov 2026; shot list from an independent director).
// A man with a bad left leg and no crutch walks toward the camera across the plaza against the wind, stumbles, stops with a hand on his knee while the camera
// arcs and rises round him (CAM25: he is small in the world), goes on to a half-buried roll-down shop shutter in a monumental wall, kneels at its floor-level lock
// and turns the brass key. Nothing is rushed: his walk tops out at 0.8 m/s, every move eases in and out. The pin carries place, size and heading; every pose and
// expression comes from the prompt; the colonnades and the tower come from the prompt too, as in the CAM25 take.
import * as THREE from "three";
import { ramp, smoother } from "../util";
import { rig } from "../kit/rigs";
import type { Cam } from "../shots";
import { aimFor } from "../framer";
import { ALEX, SAM, V, make as baseMake } from "./cameras";
import { ENVIRONMENTS } from "./locations";
import type { Piece } from "../piece";

const plaza = ENVIRONMENTS["17-orange-dust"] as unknown as { sky: string; keyDir?: [number, number, number]; build: (w: { add: (o: THREE.Object3D) => void }) => void };
type W = { add: (o: THREE.Object3D) => void };
const mat = (hex: string) => new THREE.MeshStandardMaterial({ color: hex, roughness: 0.92 });
const block = (w: number, h: number, d: number, x: number, y: number, z: number, hex: string) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(hex)); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; };
const dome = (r: number, x: number, y: number, z: number, hex: string) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), mat(hex)); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; };

/** he walks +z along x = 0; the monumental wall (face at z = WALL_Z) holds the shutter, the lock at its foot; he kneels at KNEEL_Z facing it */
const WALL_Z = 7.8, KNEEL_Z = 6.9, LOCK_Z = WALL_Z - 0.35;
const set = {
  sky: plaza.sky, keyDir: plaza.keyDir,
  build: (w: W) => {
    plaza.build(w);
    w.add(block(40, 14, 1.0, 0, 7, WALL_Z + 0.5, "#9a8f84"));                                                         // the wall, face at z = 7.8
    for (let i = 0; i < 8; i++) w.add(block(4.0, 0.2, 0.14, 0, -0.2 + i * 0.2, WALL_Z - 0.07, i % 2 ? "#4a4540" : "#5b5651"));   // the shutter, half buried
    { const brass = new THREE.MeshStandardMaterial({ color: "#c9992f", roughness: 0.5, metalness: 0.35 });          // the brass floor lock: a round plate set flat in the ground in front of the shutter, keyhole on top
      const plate = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.03, 28), brass); plate.position.set(0, 0.015, LOCK_Z); w.add(plate);
      const hole = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.006, 0.012), mat("#1a1714")); hole.position.set(0, 0.032, LOCK_Z); w.add(hole); }
    w.add(block(44, 270, 44, 0, 135, 70, "#8a8076"));                                                                   // the tower behind the wall, on the axis
    for (const [x, z, r] of [[-70, 110, 34], [90, 100, 30], [150, 40, 40], [-130, 30, 30]] as [number, number, number][]) { w.add(block(r * 2.1, r * 0.7, r * 2.1, x, r * 0.35, z, "#8a7f74")); w.add(dome(r, x, r * 0.7, z, "#9a8f84")); }
    for (const [x, z] of [[-14, 40], [14, 40], [-26, 62], [26, 62]] as [number, number][]) w.add(block(3.4, 70, 3.4, x, 35, z, "#8f847a"));
  },
};

type K = { t: number; at: [number, number]; yaw?: number };
// slow and labored, 0.8 m/s at most: toward us across the plaza (the dive ends with him at the origin at 6.4 s), a stumble at 10.8 s, a stop with a hand on the knee
// f

*(truncated for brevity)*

---


## 4. The independent audit (a fresh agent, never the builder)
*Source: `VisualxIntelligence` | signal=33.6*

The auditor runs the analysis itself (`comp_analysis.py frame` and `cuts`, `reads_metric.py`) on every frame and cut
and judges against `composition-analysis.md` §C–§G, so the checks are shared code, not prose. It writes an audit JSON
(frames, shots, cuts, counts) and marked act sheets, one report per act. Verdicts: pass / fix / replace /
cut_or_merge, each with the issue, a concrete fix (with its content direction, `shots-and-script.md` §7) and the
measurements.

**Frame checklist (where the faults hide; look here first):**
1. The subject sliced by the frame edge (a nick, not a bold crop), or a logotype cut through its letters (G2, G5).
2. Rivals: a prop brighter, sharper or more contrasty than the subject, especially cut by an edge (a patterned box, a
   pale surface, a bright bar behind the set) (G4, E2). Fix it with the camera, or move it plausibly like a
   photographer and log it; never hide a visible prop, and never remove a glass cover (`lighting.md` §6). Only objects
   no ray reaches over the whole move may be hidden.
3. A glass cover that doesn't read: the camera behind the product (azimuth > 100° off its front) or nothing bright on
   the cover's mirror ray. Re-angle to the front or three-quarter front.
4. Dead-black thirds and shapeless dark faces (the dead-zone gate).
5. Edges in the "almost" band: long edges 0.5–10° off level or plumb (a cover edge, a window pane) (G7).
6. Focus off the subject: on a surface behind the subject's visible face, or on a neighbouring part (G3).
7. The subject too small to win (≈ 0.1 % of the frame), or the colour accent not registering in the render (G1, E3).
8. Placement drifting near an anchor, or a dominant line on the 50 % line (D1, D3).
9. The key light's side flipping between neighbouring shots without an ellipsis (E4).
10. The spec's LAST not reached (the part meant to fill a third stays small).
11. Material traps in the light: black lacquer reads grey-beige in flat low sun around 15°; use a lower sun (≈ 5°) or
    a card.

**Shot checklist (motion):**
- The ends are the move's outcomes: FIRST and LAST computed from the chosen move, not posed separately (§1).
- The shot rules (`composition-analysis.md` §G2): explored or relayed; the subject moves ≤ 15 % W between frames or
  along a visible line; every 12th in-between keeps G5 and G6; focus targets unoccluded on every frame.
- Speeds against R5 (`greybox-animation.md`): push ≤ 10 %/s of the field (medium; 6 slow), arc ≤ 4°/s, truck and pan
  ≤ 6.5 % W/s, judder ceiling 14.3 % W/s at 24 fps. **First-draft moves typically run 2–5× over** because durations
  are set before move sizes. Set each move's size from its duration, or lengthen the shot to 8–10 s when the move is
  the story. Compute the speeds numerically before rendering the FKL.
- One change per shot: several changes in one short shot (a swing, an aim change, a push, an aperture ramp and a rack
  in ≈ 5 s) fails.
- Hacks: aperture ramps, lens changes mid-move, a LAST sized by fill fraction that hides a pull-out, a reversing zoom,
  a crane whip at the cut (a burst of > 10°/s in the first half second).

**Cut checklist (N LAST → N+1 FIRST; measured with `comp_analysis.py cuts`, definitions in `composition-analysis.md`
§G3):**
- eye jump ≤ ~25 % W (15–19 % is the limit when motivated); screen direction kept; the brightest region moves
  ≤ 50 % W unless the cut is a light cut;
- **no jump cut:** scale ≥ ×1.5 or angle ≥ 30°, or the cut is an act break on a light change;
- **pose continuity, numerically:** every mechanism's state in N's LAST (each hinge angle, each pivoting part's swing and
  lift, each rotor's state, which side of a two-sided part faces up) equals N+1's FIRST. An action is split at the cut and
  matched on action, never replayed across it;
- **a planned match cut shares its framing** (the same elevation, or plan views on both sides): the match breaks when
  one side leaves it;
- **a mechanism in motion at the cut:** the A shot ends where the B shot picks up. If A's LAST shows the part at rest at
  full travel while B's FIRST shows it still moving mid-travel, the part jumps back. Cut A mid-travel, at the value B
  enters on.

**Light checklist (every frame):** run `scripts/reads_metric.py <ids> --root=<shots dir>` (R7). R1 void share > 0.30
fails (warn > 0.20); R2 outline separation < 0.20 fails when the product is the frame's main shape (warn < 0.40); R3
subject is warn-only. Brightness doesn't separate reads from fails, so the fix is a light fr

*(truncated for brevity)*

---


## Tested demo
*Source: `qualixar` | signal=33.3*

This is the look from `art-forms/looks.js`, which `tests/art_forms/check_looks.mjs` draws in a real browser: it must paint, change over time, and give the same pixels when the same time is drawn twice. View it: open `art-forms/gallery.html?look=voxel` through a local server. The helpers it calls (`held`, `frameOf`, `jit`, `hash`, `grain`, `prog`, the easings) are at the top of `art-forms/looks.js`. Take the technique, not the picture.

```js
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


## 7. Social re-layouts (9:16, 1:1, 4:5)
*Source: `VisualxIntelligence` | signal=33.2*

**Re-lay out; never crop.** A centre crop of a 16:9 master cuts the type, pushes the product off the frame and breaks the safe areas.
- Register each aspect as its own composition that uses the same component, the same `timeline.ts` and the same soundtrack.
- Let layout constants switch on the frame size.

```tsx
// src/Root.tsx — alongside "Film"
<Composition id="Film9x16" component={Film} durationInFrames={TOTAL} fps={FPS} width={1080} height={1920} defaultProps={{ audit: false }} />
<Composition id="Film1x1" component={Film} durationInFrames={TOTAL} fps={FPS} width={1080} height={1080} defaultProps={{ audit: false }} />
{/* only if the variant needs motion blur: same timing, so it can reuse the master's samples (deliver.sh --variant-samples) */}
<Composition id="Film9x16Sub" component={FilmSub} durationInFrames={TOTAL} fps={FPS} width={1080} height={1920} defaultProps={{ groups: [] as number[] }} calculateMetadata={subMetadata} />

// inside an act: one layout table per aspect, same timing
const { width, height } = useVideoConfig();
const LAY = layoutFor(width, height); // type sizes, camera anchors, safe box, line breaks
```

- **Timing stays identical**, so the soundtrack and `cues.json` are reused unchanged. Only positions, sizes, line breaks and camera anchors change.
- **Line breaks change.** A 4-word fragment at 120 px on 16:9 becomes two lines of 2 at 110–140 px on 9:16, and a build line of 6–7 words becomes a build over two lines. Put the break in `COPY` or the layout table, never in a width that happens to wrap.
- **The product's framing changes.** A tall frame wants the camera closer on one region, with the anchor moved rather than the scale reduced.

**Vertical (9:16) composition.** A tall frame is not a wide frame with bars: use the height. A 16:9 layout moved into 1080 × 1920 leaves the product as a strip in the middle and the lower half empty, and on a phone that empty half is what the viewer sees above the caption.
- **The content's visual mass sits in the middle of the safe band**, not the middle of the frame. With the feed zones below, the band runs from y 270 to y 1500 and its centre is y ≈ 885 (`safeBox('feed9x16', W, H).cy` from `src/lib/safe.ts`).
- **No empty bottom 40%.** Stack the statement above the product, or let the product fill the band and bleed past its sides, so the region from y 1152 down to the caption zone holds content. The caption zone itself (below y 1500) carries the stage or the product's edge as texture, never anything to read.
- **Type and UI run about 1.3–1.5× their 16:9 pixel sizes**, because the frame is watched full-screen on a phone next to feed UI: readable UI ≥ 32 px (not 22), secondary lines and captions 60–72 px, the product framed so its body text reads ≥ 32 px. Statements are capped by the width instead: 110–140 px, at most two lines of ≤ 3 words (`references/copy-and-type.md` §7).

A layout sketch at 1080 × 1920 (feed zones: top 270, right 120, bottom 420, left 64):

| y (px) | Region | What goes there |
|---|---|---|
| 0–270 | header zone | the stage only (its tone, the device's path); nothing to read, no key action |
| 300–580 | statement | one statement on two lines at 110–140 px, left edge on x 96 (or centred on the band's x 512) |
| 620–1380 | the product | the working region, 896 px wide or bleeding off both sides, UI type ≥ 32 px; the action (the tap, the landing, the count) happens near y 900–1100, the band's centre |
| 1390–1490 | the result | the counter, check or feature label the action produces, ≥ 48 px |
| 1500–1920 | caption zone | the stage and the product's lower edge as texture; the feed's own UI sits here |

Check the mass on a still: this prints the share of non-stage pixels per horizontal band, and the bands from 40% down should not read near 0%.

```bash
python3 - out/qa/f600.png <<'PY'
import sys, cv2, numpy as np
im = cv2.imread(sys.argv[1]).astype(float); h = im.shape[0]
stage = np.median(im[: h // 40].reshape(-1, 3), axis=0)    # the top rows are stage
busy = (np.abs(im - stage).sum(axis=2) > 24).mean(axis=1)  # content share of each row
for a, b in [(0, .14), (.14, .40), (.40, .60), (.60, .80), (.80, 1)]:
    print(f'{a:>4.0%}-{b:<4.0%} {busy[int(a * h):int(b * h)].mean():6.1%}')
PY
```

**Safe zones and type minimums.** The zones are presets in `src/lib/safe.ts`, in px at the preset's own size and scaled with the frame. They are defaults taken from the current overlays of the big vertical feeds: the header and tabs take 240–290 px at

*(truncated for brevity)*

---


## Worked example with your own set (type-checked; UNPROVEN that it renders)
*Source: `VisualxIntelligence` | signal=33.0*

Use this only when the lab set is not enough. `src/templates/own.ts`. A person stands facing a wall with a door in it. The camera pushes in from a medium shot to a medium close-up.

```ts
import * as THREE from "three";
import { planner, scenePiece, type SceneSpec, type ShotDef } from "../kit/stage";
import type { ActorSpec } from "../kit/actors";
import { rig } from "../kit/rigs";
import { GREY, clay } from "../kit/clay";
import { ground } from "../kit/props";
import type { Piece } from "../piece";
import { CAMERA_INFO, type TemplateInfo } from "./cameras";

const info: TemplateInfo = {
  id: "OWN01-DoorPush", name: "Door push",
  says: "Something behind the door matters more than the person in front of it.",
  use: "The beat before someone opens a door.",
  numbers: "50 mm, MS to MCU on a dolly over 7 s, still for 0.8 s at both ends, eased.",
  avoid: "Pushing on a person who has nothing to look at.",
};

const block = (w: number, h: number, d: number, x: number, y: number, z: number, hex: string) => {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), clay(hex, 0.92));
  m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m;
};

const actors: ActorSpec[] = [
  { id: "ALEX", name: "Alex", kind: "human", tint: "ochre", path: [{ t: 0, at: [0, 0], yaw: 0 }],
    acts: [{ kind: "lookDown", t0: 2.5, t1: 4.5 }] },
];

const spec: SceneSpec = {
  id: info.id, title: info.name.toUpperCase(), sky: "studio", actors,
  build: (w) => {
    w.add(ground(200, 0, 200, GREY.ground));          // a flat floor
    w.add(block(6, 3, 0.3, 0, 1.5, 4.5, GREY.set));   // the wall, 4.5 m in front of him
    w.add(block(1, 2.1, 0.32, 0, 1.05, 4.5, GREY.dark)); // the door
  },
  motes: { center: [0, 2.5, 2], size: [12, 5, 12], count: 120 },
};

const shots = (P: ReturnType<typeof planner>): ShotDef[] => [{
  start: 0, end: 7, label: "50mm  PUSH IN · MS TO MCU", rig: "DOLLY",
  subject: "ALEX", size: "MS", sizeEnd: "MCU", stop: 2.8,
  cam: rig.dolly(P("ALEX"), { size: "MS", mm: 50, deg: 28 }, "MCU", 0, 7, 0.8),
  cut: "Opens the template",
}];

CAMERA_INFO.push(info);
export const OWN_TEMPLATES: Piece[] = [scenePiece(spec, shots(planner(spec)), { scene: info.id })];
```

Register it in `src/templates/index.ts`:

```ts
import { OWN_TEMPLATES } from "./own";
// add ...OWN_TEMPLATES to the array that builds TEMPLATE_PIECES
```

The pieces of the file:

- `info` is the gallery card. `numbers` is written from the shot below.
- `block` makes a grey box with `clay`, the matte material of the kit.
- The actor is one person with one tint and a single mark. The act `lookDown` turns the head down between 2.5 and 4.5 s.
- The scene gives the id and title, the sky preset `studio`, the actors, a `build` that adds a flat floor, a wall and a door, and 120 motes for the moving layer.
- The shot copies CAM03's dolly. `rig.dolly(subject, start frame, end size, t0, t1, hold)` travels along one line from MS to MCU on 50 mm, from 0 to 7 s, still for 0.8 s at both ends. The camera therefore moves from 0.8 s to 6.2 s.
- `scenePiece` makes the piece from the scene and the shots. The duration is 7 s, which is 168 frames at 24 fps.

Calc from the framer constants: MS on 50 mm puts the camera about 2.8 m from the eyes, and MCU on 50 mm about 1.8 m. So the end of the push stays outside the 1.5 m face distance. CU on 50 mm would put it near 1.4 m and fail the `DIST` check.

Run the measured pass, then the stills, then the eye pass, then the video. If the DIST check or a SIZE row fails, change the numbers in the shot, not the check.

---


## Physical truth (the shot must mean what the voice says)
*Source: `alifmahmudashik` | signal=31.9*

A shot can pass the safe-area check and still be wrong, because that check only
looks at the objects you hand it. These are the failures that keep reaching
finished videos, and each one now has a check that stops the build.

**Declare, then assert.** Every shot states what it claims is true and calls
`assertScene` from `templates/bridge/framing.ts` before it renders. A shot that
cannot pass is a shot that is wrong; fix the geometry, never lower the limit.

**The copied template contains no assertions.** `templates/bridge/` ships the
checks in `framing.ts` and not one call to them, so a freshly copied video is
entirely unchecked until you write them. Writing them is the first build task,
not the last, and `tools/check_scene.py` fails until every shot in `SHOTS` has
its call. Run it before the test clip and again before the full render:

```
python3 tools/check_scene.py src/videos/<name> --selftest
```

It also fails a file that paints text with a typed font size and never calls
`fitText`. Both failures are the ones that reached finished videos.

```ts
import {assertScene} from './framing';

assertScene(7, {
  camera,
  items: [{name: 'thief', obj: thief, role: 'must-fit'}],
  read:  [{name: 'final report', obj: reportPaper}],        // the viewer must read it
  facing:[{name: 'crowd', obj: crowd, target: paintingWall}], // they look where the voice says
  held:  [{name: 'canvas', prop: canvas, hand: thiefHand, body: thiefTorso}],
});
```

- **Eyelines.** If the narration says someone looks at, stares at, watches or
  turns to something, the character must actually face it: `checkFacing` allows
  35 degrees off, which is a glance, and nothing more. A crowd facing the camera
  while the voice says they are staring at a painting is the single most
  noticeable kind of lie in this format.
- **Aim.** A gun, a pointing arm, a telescope, a thrown object: `checkAim`
  allows 6 degrees, because a barrel that is visibly off the target reads as a
  mistake rather than a joke. Aim it with `lookAt` at the target object, never
  by typing a rotation that looked right once.
- **Held things are parented to the hand and sit in front of the body.** A
  carried painting, sign or tool is a child of the hand, and it must be nearer
  the camera than the torso, or the body draws over it and it reads as being
  inside the character. `checkHeld` tests both the gap to the hand and the
  depth against the body.
- **Anything the viewer must read is listed in `read`.** It must be whole,
  inside the safe area and at least 10 % of the frame height. A close-up tight
  enough to crop the sign it is showing has defeated its own purpose: pull the
  camera back. Never fix a cropped sign by shrinking its text.
- **Text is fitted to the prop, never typed at a size that looked right.** Use
  `fitText` or `drawFittedText` from `framing.ts` for every sign, label,
  document and headline painted onto a prop: they measure the string and shrink
  it until it fits the face with a margin. Typing a size is what puts "ROUNDS"
  over the end of the board and "FINAL REPORT" past the edge of the paper. Text
  belongs to the prop, so it wraps and shrinks with it.
- **Contact shadows follow the object.** Anything resting on a surface gets its
  shadow at its own base, in the direction of the key light for that place. A
  prop lifted, carried or thrown keeps its shadow under where it now is, not
  where it started.
- **Zoom is decided by what must be legible,** not by how close you can get.
  Frame the thing the beat is about, with its whole bounding box plus a margin,
  and only then make it prettier.

Self-test: `npx tsx templates/scripts/framing_selftest.ts` proves each check
catches the failure it is for, including the eyeline, the aim, the held prop,
the cropped sign and the overflowing text.

---


## Variant B (9:16, 1080x1920): "Game-map route"
*Source: `echris6` | signal=31.8*

**Evidence.**
- mCDH5KnBx9o t00064 (8.3M) and its neighbours t00056 to t00072: a matte tan or ochre game map with darker terrain texture, flat teal water, thin dark roads and grey sans place labels ("Alamo Sea" larger). Over it:
  - a navy route strung with white beads that appear in sequence;
  - a thick cyan curved arrow;
  - a red block arrow pointing at a spot;
  - a blue flag marker.
- The camera slowly pushes and pans, then the edit cuts to gameplay of the place (t00068).
- The arrows are flat stock shapes and the beads are flat dots, with no shadow or light.

**Our upgrade.**
- **Map.** Our own drawn northern wilderness: coast, a mountain massif, a lake, a creek canyon, towns, a highway, a dashed trail and an airstrip. It's rendered at 2x (2160x3840) so the push-in stays sharp. On it:
  - computed shaded relief (lit from the north-west) and ridge hatching strokes that follow the slope, like the evidence's dark terrain texture;
  - ochre-to-sand land tones, forest stipple, a teal sea with a depth gradient and shore band, and paper grain.
- **Route.** Beads are lit spheres (white-to-grey radial, navy rim) that pop on one by one with overshoot along a navy line with a light casing, all casting a soft shadow on the paper.
- **Cyan arrow.** Tapered (thin tail, fat neck) and drawn on as one stroke with the head riding the tip. It has a cyan glow, a white specular core and a shadow on the map.
- **Red arrow.** A bevelled block arrow (gradient, top-edge highlight) that slams in from off-frame right, fully opaque the whole way, with a spring and a 2-frame squash, plus a small map shake.
- **Destination.** "MOUNT CHILIAD" slams on with a lit red ring (white rim, red gradient band, specular arc, ripple) around the summit.

**Shots and cuts.**
- 0 to 3.5 s: full-bleed map. It opens with a fast settle (scale and blur), labels arrive, the route steps on, then the arrows come in.
- 0 to 3.9 s: the map never freezes. It drifts 1.00 to 1.04 with a 12 px rise (sine.inOut), and the overlay (beads, arrows, flag, ring) rides to 1.05 for parallax. Both scale about (520, 1040), low in the frame, so edge labels barely move.
- 3.5 to 4.6 s: push in on the summit to 1.75x. The other place names blur out over 0.25 s first, so nothing gets cropped by the frame edge.
- 4.35 to 4.81 s: the target ring opens into an **836 px window** (r 86 to 418, moving to x 504, y 900, back.out) straight onto `v02-mountain-hikers-h` at 0.94 to 1.0x (sharp, never upscaled), while the map grades down to a bed (brightness .6, contrast 1.12, saturation .72, 4 px blur). The label rides above the window. As the window opens, both arrows pull back out of frame along their own axes (0.3 s, power3.in), so the end frame is title, window and route only. The piece ends on that window at 5.67 s (the shot's full length), with no full-frame 9:16 footage.

**Payoff.** The red arrow slams at 2.36 s (squash, sheen, map shake), and the ring swings in at 2.58 s. At the lock (2.76 s) the title slams on: opacity on in one frame, scale 1.2 to 1 with back.out(2.6). That comes with `Look.impact` (flash 0), a ripple, and a warm #FFE2A8 summit bloom (520 px, 0.8, held 3 frames). The ring is a lit band: a white rim, a red gradient band, a white specular arc, a dark edge line and a drop shadow. Hero: 3.3 s.

---


## The 3D recipe (what made the rich version rich)
*Source: `ouerf-man` | signal=31.7*

```js
// setup(): one stage, one scene per chapter
st = PF.three.stage($("#three"), { width: W, height: H, fov: 50, env: true,
  bloom: { strength: 0.9, radius: 0.6, threshold: 1.0 }, exposure: 0.95 });
const s = st.newScene();
s.background = new st.THREE.Color(BRAND.bg);
s.fog = new st.THREE.Fog(BRAND.bg, 7, 30);      // depth, towards the background colour
s.environmentIntensity = 0.55;                   // reflections without washing out
PF.three.lights(st, { scene: s, key: 1.6, fill: 0.5, keyPos: [-4, 8, 6] });
const curve = PF.three.tube(st, points, { radius: 0.14, material: PF.three.mat("gloss", "#FFFFFF"), scene: s });
const point = new st.THREE.Mesh(new st.THREE.SphereGeometry(0.26, 48, 32), PF.three.mat("glow", BRAND.accent));
const dust = PF.three.particles(st, 700, { scene: s, size: 0.06, pos: (i, t, o) => { /* from t */ } });
// draw(t)
st.use(s); curve.draw(p); dust.update(t);
PF.three.shots(st.camera, t, [
  { at: b(1, 1), azimuth: -30, elevation: 12, radius: 9, target: [0, 1, 0], drift: { azimuth: 10, radius: -1 } },
  { at: b(1, 3), azimuth: 20, elevation: 8, radius: 4, target: head, drift: { azimuth: -6 } },
]);
st.render();
```

- **Bloom only on the highlight.** Threshold 1.0 or more, and only the `glow` material (emissive above 1) crosses it. A threshold under 1 blooms the whole bright scene into milk.
- **Environment, not more lights.** `env: true` gives glossy surfaces something to reflect; keep `environmentIntensity` around 0.5 and exposure just under 1, or every colour drifts to pastel.
- **Exact brand colours stay exact.** Anything that must read as the brand swatch (a sheet of paper, a sticker, a UI card) is unlit: `MeshBasicMaterial` with `toneMapped = false`, or `PF.three.card(st, tex, w)` (unlit by default). Lit materials are for the objects that should shine.
- **Colour ramps inside the palette.** `PF.three.ramp([darkest, main, lightest])(u)` (three brand hexes) for fields and particles, so depth reads without inventing colours.
- **9:16 is narrow.** A 50 degree vertical fov gives about 30 degrees across. Scale the subject in x or pull the camera back, then check a still. A camera that looks "away" from the subject in a still means the target is behind the drawn part: put the camera ahead of the draw head, looking back.
- **Camera: cuts, not one long orbit.** A new shot every 2 beats (`PF.three.shots`), each with a small drift, reads as an edit and costs nothing.
- **Headlines only over wide shots.** A giant word over a close shot of detailed material is two things fighting. Slam the words over a wide shot (subject low in frame, clean colour on top), then cut to the close shot when the words leave. If the subject must sit under words, put a gradient scrim of the background colour behind the headline band (`data-layout-ignore`).
- **Words and stickers in the DOM, over the canvas.** Crisp at any size, measurable by `check`. 3D stickers (`PF.three.sticker`) only for stickers that must turn with the camera.
- **Every scene has a showpiece with internal motion:** a tube drawing itself, columns settling onto a function, a ball riding a curve, particles converging. A static object under a moving camera is a slideshow.
- **Make the 3D mean something.** The field of columns settles into the product's own function; the particles become the logo. 3D that turns into the subject is the showpiece; 3D that only decorates is noise.
- **Deterministic:** everything from `t`, `PF.random(seed)` for scatter, pixel ratio 1, render with `st.render()` inside `draw(t)`. Keep instances in the low thousands; no shadows; no effects that need previous frames (no TAA, no afterimage).

---


## Round log
*Source: `echris6` | signal=31.2*

- **r1: first build.** Fixes made inside the round:
  - **A, geometry.**
    - Torn bevel faces on S and R: contours are now flattened and de-duplicated before extrusion.
    - A pin-hole at the M's inner V: the bevel material is now double-sided.
  - **A, glint.** The glint anchor was misplaced (it read the bounding box after recentering).
  - **A, sweep.** The env "whip" alone washed the whole title white. It's now a narrow world-space specular band in the material shader (face plus gold), with a softer env strip.
  - **A, look.** The face is a deeper blue and the gold rim thicker (bevel 0.105), closer to the evidence.
  - **A, exit.** The camera now flies through the gap instead of the title cross-fading.
  - **A, entrance.** A lights-on exposure ramp, and the dolly moves from frame 1.
  - **A, footage reflection.** It's routed through a fixed 480x270 canvas (GL texture-size warnings).
  - **B, safe zone.** The lockup width is 760 (the 5% grow stays inside x 72–936).
  - **B, the open.** The translation follows the zoom curve, with a small anticipation.
  - **B, footage.** It's lifted so the biplane flies through "LOS"; the middle shot is now the beach (v46 read grey); the sheen is broader.
- **r2: fixing the r1 verdict (7 / 7) and the [v0] kicker defect.**
  - **A, defect.** The kicker is now 30 px, tracking .28em, bottom 54 px (ink inside y 1026). The divider dot is centred.
  - **A, plate.** Opens on `v07` (warm, sharp) instead of `v47`; the grade keeps its blacks (0.68 / contrast 1.15 / 6 px) with a radial darkening only behind the lockup; the glow takes each shot's light (no fixed green over the sunset).
  - **A, material.** Deep blue face (metalness 0.8, roughness 0.22, env 0.65), a 1.0-unit strip (one streak), footage reflection at 2x. No more chalky two-paint faces.
  - **A, read and landing.** Land at 1.45 s (was 2.32); the camera starts wider so "THE CHIL" reads from about 0.3 s; a per-letter wind-back and z-slam with overshoot (a first version without the wind-back was invisible, because the camera pulls back while the letters come forward) and `Look.impact` on the land.
  - **A, glint.** The DOM star sparkles are gone; real HDR bloom on the gold bevel (custom MSAA half-float pipeline), plus a narrow specular band.
  - **A, exit.** 5.3 s total; the tail after the fly-through is 0.58 s (lesson 14); the kicker exits with its bar instead of fading.
  - **B, footage.** Rebuilt on the `-h` shots at 1:1 in per-line layers (was a 2.2x upscaled `-v` crop); SANTOS framed on sky or wake, never road or hull.
  - **B, open and landing.** Rush blur up to 26 px; opens onto the `v07` sunset (sharp) instead of `gp-*` gameplay; expose peak 1.22 (was 1.55); 3.7 s total, so 0.58 s of footage after the payoff.
  - **B, accent.** A real lit bevel on STORIES, a contact shadow and a landing squash; the star sparkle is removed.
  - **DESIGN §11 lessons 11–20, checked.**
    - No star sparkle; light comes from bloom, a specular band and a sheen.
    - The windows use `-h` shots at 1:1, and nothing pays off on `gp-*`.
    - Heroes are judged at 640×360 and 360×640.
    - There are no fade exits:
      - A cuts on the frame the title clears the lens;
      - B zooms through the letter;
      - each tail is ≤ 0.6 s.
    - The graded bed keeps its blacks (0.68 / contrast 1.15 / saturation 1.15).
    - There are no CSS flips, confetti or rays, and no other franchise's IP.
- **r3: fixing the r2 verdict (7 / 7) and the [v1] runtime defect.**
  - **B, defect.** The runtime is 4.3 s (was 3.7). The open is at 3.1 s, so the full lockup holds about 2.4 s. The letters clear at about 3.73 s, leaving 0.57 s of footage (a first r3 capture opened at 3.0 and left 0.67 s, so the open moved 0.1 s later). Every shot is within its length (v07 0.34 + 1.88 = 2.22 of 2.23 s).
  - **A, payoff as a state change.**
    - The camera now arrives moving and settles with a damped overshoot.
    - A raking key light flares the bevels left to right through the bloom, and a 3-frame expose hits the plate.
    - The diagonal band, the env whip and the pale vertical strip on S and C are removed.
    - A first PointLight rake made a round white hotspot on the faces, so the rake moved into the gold shader with a lateral window.
  - **A, gold.** Metalness 1, roughness 0.15, env 1.5, on a high-contrast banded dome (#2A1A08 / #FFF1C4), so the walls band on every shot instead of going flat cream. The playing shot is mapped into the faces at 15%.
  - **A, plate.**
    - S

*(truncated for brevity)*

---


## Parameters
*Source: `VisualxIntelligence` | signal=31.2*

| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A occluder | A dark-brown out-of-focus foreground drawn purely with gradients: solid core 2600px + 340px soft edges on each side (total width 3280), with a terracotta rim light on the leading edge; right → left 14f (32–46f), bezier(0.3,0,0.7,1); cut point = the frame where the solid core covers 0..1920 (f39 in the demo, with the frames on either side covered by the soft edges) | The soft-edge gradient is itself defocus + motion blur, so CameraMotionBlur is not needed (12× sampling is too expensive); light and dark overlay layers on the occluder must be limited to the solid area with a mask, otherwise a hard edge is drawn on the transparent soft edge |
| A near-object shading | A 640px soft cast shadow in front of the occluder (0→0.38→0.5) sweeps across the page with it | Sells the sense of distance of "skimming past close to the camera" |
| A one take | The content drifts slowly sideways +40→−40px (smooth) throughout, running through the cut point; before the cut A is dragged 28px left (ease-in), after the cut B settles back from 28px right over 14f (ease-out); B page's layout is shifted 40px right as a whole to offset the end point of the lateral drift | Sells the illusion of "the same shot being caught by a gust of wind", and is half the credit for the traceless feel; the lateral drift eats the safe margins, so reserve for the end point |
| A cause and effect | At 24f Render is pressed (0.96 scale + darkening + a Rendering… spinner) → the sweep → B's "That's a wrap." render-complete ticket stub + stamp springs into place, checkmark drawn | Give an action before the occlusion and a result after the cut, and the viewer reads it as "done in a blink" |
| B slanted-seam geometry | clip-path polygon slanted edge about 78° (seam top x=1075→seam bottom x=845); the two half-screens collide into place from ±1240px at ease-in(cubic) over 10f (18–28f), with horizontal motion blur by speed (capped at 36px) | Only ease-in acceleration gives the "slam" feel; a vertical seam reads as a PowerPoint split screen |
| B impact trio | Fired together on the impact frame (28f): paper-white flash 0.85→0 for 3f in total + whole-frame shake 16px·e^(−t/1.7) settling in about 5f + VS round stamp pressed on with a spring (damping 12 / stiffness 260, scale 1.9→1, one visible overshoot); plus a shock ring for 16f + 12 radial speed lines for 7f | The three must start on the same frame, and one frame apart it falls apart; the shake amplitude must exceed the naked-eye threshold (perceptibility precedent) |
| B layout | The two sides are made as colour-block posters: ink-black "The old way" vs vermilion "With video-shotcraft", each with one 340px large number (14 days / 1 prompt) + a 44px description + a 32px checklist; after the collision the numbers rebound 1.05→1 (2f late) and the descriptions stagger left first then right; from 54f a bottom conclusion bar (mirror-engraved logo + brand slogan) sits over the slanted seam | The numbers are themselves the comparison's conclusion; put a rhetorical question in the establishing segment, and an ink line foreshadows the slanted seam (leave the type band blank where it crosses text) |
| C light layers | 3 radial-gradient ellipses stretched along the diagonal (1.35:1, rotated −34°) (#c2311a / #ff5a1f / #ffb347, long diameters 3000/2300/1700px, screen, no blur filter) + a linear light band of film-gate overflow light on the upper right edge, sweeping from upper right → lower left over 71f | Offset the light blobs trailing along the sweep direction, avoiding the perfectly concentric "flashlight feel"; the gradient is soft in itself, saving a 90px heavy blur |
| C light-intensity envelope | ease-in (t²) climb 28f (24–52, wind-up) → peak frame hides the cut → ease-out convergence 43f (residual warmth); at the peak overlay a 40% full-screen warm veil + a near-white-hot core (opacity=intensity³) + a 2f light lift at the cut point | A slow climb with fast convergence reads as a glitch flash; the hot core should ignite only near the peak |
| C washing out | At the peak the page filter: brightness raised 85%, contrast lowered 50%, saturate lowered 25%; the old picture's title fades with the light intensity to ~25% | This is the source of the "burn-through" feel — light that is only layered on without washing out reads as a sticker pasted on; if the title does not burn out with it, the cut point shows the type suddenly changing |

---
