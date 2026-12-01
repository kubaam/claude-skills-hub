# Craft playbook: numbers-first rules for look, acting, camera and sets

Pairs with look-research.md (measured targets). Units: f = frames at 30 fps (24 fps sources x1.25), H = character height,
HH = head height, px at 1080x1920. Every rule names the code that has to change. "Unverified" means no source gave
the number, so measure it before you rely on it.

## 1. Render look (Blender Eevee 4.2-5.3)

### Ink
- Keep the inverted hull. Freestyle costs ~76 s/frame here. GPv3 Line Art runs the full occlusion pass per modifier on
  CPU, slows down with many instances and needs baking for stable lines, so it is a final-still option only.
  Implement as: no change to `build.hull_ink`; never enable Line Art in `setup_render`.
- Hold the line at 2.6-3 px all through a shot. Today the thickness is solved once from the median camera distance,
  so a 3x push-in or a glide past an object gives 1-9 px. Re-solve it every frame from the live distance.
  Implement as: `hull_ink` keeps `(ob, mod, centre, scale)`; `Animator.__call__` sets
  `mod.thickness = px * d * 24 / (lens * 1920) / scale`.
- Hard-edged boxes split their shells at corners: set `mod.use_quality_normals = True`. Non-uniform scale gives uneven
  weight (the hull divides by `max(scale)`). No interior creases: add a world-only depth Sobel only if QA needs it.
  Implement as: `mesh_obj` bakes the scale into the bmesh (`bmesh.ops.scale`); optional `setup_compositor` branch.

### Cel ramp, AO, rim, texture
- Ramp: the band 0.16->0.30 (EASE) is a soft terminator, which fits the "soft colours" rule. For crisper cel use
  0.20->0.26. Never CONSTANT: it aliases at 24-32 TAA samples. Implement as: `toon_finish` e0/e1, preset key `"band"`.
- Contact shadows were removed in 4.2 (virtual shadow maps are precise). For crease darkening, multiply the light
  value by `0.55 + 0.45 * AO` (AO node, Distance 0.5 m) before the ramp. Enable `fast_gi`, method AMBIENT_OCCLUSION,
  resolution 1/2. Unverified cost: ~10-20 % frame time. Implement as: `toon_finish`, MULTIPLY on `bw.outputs[0]`.
- Rim: on golden and night presets only, add `0.25 * horizon` where Layer Weight Facing > 0.8 and the surface faces
  away from the sun. Card rim: `Look.rim` exists. Set it per preset (cream #ffe3b0 golden, blue #7fa8ff night).
  Implement as: `toon_finish(rim=...)`; `stickstudio.blender.render_card` fills `look.rim` from the preset.
- Gouache: keep it object-space (`painted()` noise, 2 scales, +/-6 % value). Kuwahara on the final frame smears card
  ink; world-only if ever: anisotropic, Size 8, Uniformity 3, Sharpness 0.7, Eccentricity 1.0.

### Bloom, colour, shadows, fog, DOF, motion blur
- Bloom was removed from Eevee in 4.2; use the compositor Glare node, type Bloom. Threshold 1.0 (only HDR emissives:
  windows, lamps, glints), Smoothness 0.1, Strength 0.4. In 5.x `scene.node_tree` is gone:
  `ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")`, `scene.compositing_node_group = ng`,
  Render Layers -> Glare -> `NodeGroupOutput` ("Image" socket), `scene.render.use_compositing = True`. Glare options
  are input sockets in 5.x; read `node.inputs.keys()` first. Implement as: new `setup_compositor(plan)` in build.py.
- Colour: keep `view_transform = "Standard"` (AgX desaturates flat toon colours, shifts hues). Implement as: no change.
- Sun `angle`: 2 deg day (near-hard toon shadow), 1.5 golden, 8-12 overcast, 4 night. Keep `shadow_ray_count` 1-2 and
  `shadow_step_count` 4-6; a step change recompiles shaders. Implement as: `PRESETS[*]["sun_angle"]` in `setup_world`.
- Aerial perspective: value bands sky 85-95 % L, far BG 65-80, mid 40-65, action plane 20-85, FG 10-40; far
  saturation 30-50 % of the hero layer. Implement as: `toon_finish` `mr.interpolation_type = "SMOOTHSTEP"`; a
  `fog_bias` argument for `mountains()` / `hills()` that starts their fog 8 m earlier.
- DOF on 1/3 of screen time, background CoC diameter 20-32 px. Solve the f-stop per shot instead of the fixed
  `DOF_FSTOP 2.0`: `N = f^2 / ((s - f) * c)`, c = px * 24 / 1920 mm, s = focus distance mm, background at infinity.
  Example: 50 mm, s = 3.8 m, 24 px -> N = 2.2. Set `eevee.bokeh_max_size` >= 40 and `use_bokeh_jittered` in final.
  Implement as: `plan.camera_track` fstop column; `build.setup_render`.
- Motion blur shutter: 0.5 on glides and whips, 0.35 on holds. Card snaps get smears (section 2), not blur.
  Shutter does not animate, so set it per shot (one Blender run per shot). Implement as: `setup_render`.

### GPU on a Windows hybrid laptop (Blender 5.3: Vulkan is the default backend on Windows)
- `--factory-startup` ignores user prefs, so the saved GPU device and the compile subprocess count never apply. Pass
  `--gpu-backend vulkan --gpu-device <index | 10de/<device-hex>/<index-hex>> --gpu-device-no-fallback`.
  `--gpu-device help` lists devices (NVIDIA vendor 10de). OpenGL backend: Windows Graphics settings > blender.exe >
  High performance + NVIDIA Control Panel > Program Settings > High-performance NVIDIA processor + "OpenGL rendering
  GPU". AC power, Best performance mode. No documented env var picks the GPU (unknown).
  Implement as: `stickstudio.blender.run_blender` appends flags from env `ANIMATOR_GPU_DEVICE`; `build.main` prints
  `gpu.platform.renderer_get()` and dies on a mismatch when `ANIMATOR_REQUIRE_GPU=NVIDIA` is set.

### Render speed at 1080x1920, 30 fps
- TAA samples: final 24-32 (flat emission needs AA only on edges, DOF and blur), preview 8; cost is linear.
  Keep `use_raytracing` off; enable fast GI only for the AO rule. Set `visible_shadow = False` on grass, leaf cards
  and far props; `shadow_resolution_scale` 0.5 in preview; temp PNGs with `compression = 0` (unverified gain).
  Max 2 parallel Blender workers per laptop GPU (overload breaks render state, see the qa flicker check).
  Implement as: `setup_render` (48 -> 32), `scatter()`, `forest()`, `render.BLENDER_WORKERS`.

## 2. Animation craft for cards (30 fps)

- Snap (Rick style: snap, then hold). Today the pose blends prev (linear key) -> nxt with out_back over 5 f, with no
  anticipation. Target: anticipation 5 f (12-20 % of the move, the opposite way, in_out_sine), move 3-5 f,
  overshoot 8-12 %, settle 8-9 f, then a moving hold. Implement as: `plan._pose_track` inserts
  `pose_key(tk, blend(prev, nxt, -0.15))`; the overshoot comes from the out_back-constant solver in `captions.py`.
- Take: anticipation 5 f, accent 1 f pop or 9 f ease, settle 9 f (15-25 f total). Double take: two head poses 4 f
  apart, accent at +11 f, settle 9 f. Shake: 2 poses alternated x4, 2-3 f apart, linear.
  Implement as: `actions.take()` and `actions.double_take()` next to `recoil()`; spec action names.
- Holds: >= 8 f to read; >= 0.5 s on a story pose. The moving hold drifts 1-2 % toward the pose and stays smaller
  than the moves around it. Settle in parts: hips at 0, arms +2 f, head +4 f. Implement as: `_pose_track` offsets.
- Squash/stretch preserves volume (sx * sy = 1). Landing 0.85-0.9 for 2-3 f, take-off 1.10-1.15, take accent 1.08,
  head hit 0.9 for 2 f. `jump()` already uses 0.86-1.1; check that `rig` applies 1/sq to width.
  Implement as: `rig.solve` / `figure._bean_head` scaling.
- Smears: 1 frame only, when a hand or head moves > 1 HH in one frame. Draw a stretched limb along the path or
  2-3 ghosts at 35/20/10 % alpha. Poses are pure functions of t, so the previous pose is `pose_at(t - 1/fps)`.
  Implement as: `figure.draw_figure(prev_sol=...)`; call site in `stickstudio.blender.render_card`.
- Arcs: body shifts (`x`) are straight; add `y += 0.02 H * sin(pi*p)`. Implement as: `actions.pose_at` on `x` changes.
- Secondary motion (tie, scarf, cape, long hair, hat brim): drag 2-4 f behind the body, then a damped settle with
  f0 = 2.5 Hz and zeta = 0.35 (gone in ~0.6 s). For frame-order independence, convolve the torso x-velocity of the
  last 0.6 s with the damped impulse response; keep no state. Gain 25 deg per H/s, clamped +/-35 deg.
  Implement as: `actions.drag_angle(t, vel_fn)`; `FigureState.drag`; `figure._tie/_scarf/_cape/_hair_long` rotate.
- Blinks: close 1-2 f, closed 1 f, open 3 f (open slower than close), 5-6 f total; asymmetric, not sin. Blink on every
  gaze change or head turn > 20 deg, at the end of the turn; otherwise random gaps 0.5-2.3 s (plan uses 1.4 s, 4 f).
  Implement as: `actions.blink_at` curve; forced blinks from pose keys in `plan.actor_track`.
- Eye darts: the eyes jump in 1-2 f (no ease) and lead head turns by 3-4 f. In holds, dart `look_x` +/-0.1-0.15
  every 1-3 s; look at the speaker or at the hero prop on its sentence. `FaceState.look_x` exists, but nothing drives
  it. Implement as: a look track in `plan.actor_track`.
- Lip sync: mouth leads audio by 2 f (67 ms); B/M/P closed >= 2 f. Implement as: `mouth_at(film_t + 2 / fps, ...)`.
- Expressions change 2-3 f before the stressed word and hold >= 0.5 s; brows lead the mouth by 2 f. Listeners react
  4-6 f after the speaker's punch word. Implement as: `_pose_track` expr times; listener keys in `actor_track`.
- Acting beats per sentence: (1) a start pose on the first word, (2) a key pose on the stressed word or number,
  (3) a reaction pose on the punch word. Max 3 pose changes per sentence; the rest is a hold.
  Implement as: `_pose_track` auto-keys from word stress when the spec gives none.
- Walk: a classic step is 12 f at 24 fps = 15 f; brisk cartoon is 10 f. Ours: 0.75 H/s at 0.62 H per cycle = 12.4 f
  per step (fine). Low point ~3 f after contact (Down), high point after Passing; today `cos(4*pi*phase)` puts the
  low point on contact. Bob 0.012 H = ~4 % HH (target 3-7 % HH).
  Implement as: `actions.gait` `cos(4 * math.pi * (phase - 0.06))`.

## 3. Cinematography for vertical Shorts

- Safe zone: faces, props and numbers inside y 200-1500, x 70-920. The right column (x > 920) is covered from y 960
  down; the bottom 380-420 px is title UI; captions sit at 60-74 %. Eyes at 25-35 % from the top (y 480-670),
  centred +/-10 %. Implement as: `plan.camera_track` aims so the eye projects to y = 0.30; `qa.py` flags faces outside.
- Lens: our portrait sensor height is 24 mm, so FF-portrait equivalent = f x 1.5. CU/MCU 50-60 mm (75-90 FF),
  medium/OTS 35-40 mm, wides/low 18-24 mm (27-36 FF). Never < 16 mm: cards near the frame edge stretch.
- Shot size = frame height = 24 * dist / lens (in H). Today: mcu 1.01 H (head to feet), reaction 0.81, insert 0.40,
  ots 1.92, two_shot 2.74, wide 8.0. Vertical favours tighter: CU 0.45 H, MCU 0.6-0.7 H (dist ~1.3 H at 50 mm),
  MS 1.0 H, two-shot 1.6-2.0 H with depth stagger (the frame is 0.56x as wide as tall). Check against reference stills
  first. Implement as: `plan.PRESETS` (add "cu", retune "mcu").
- Camera speed: a static background point needs >= 5 s to cross the frame width (7 s rule at 24 fps): <= 7 px/f at
  1080 wide, <= 6 deg/s pan at 24 mm. Whips (6-8 f, shutter 1.0) are the exception. Push-ins 0.15-0.35 %/f, punch
  0.6 %/f. Implement as: `plan._apply_move` clamps glide amplitude from the projected speed of the aim-depth point.
- Parallax: foreground props at 2.5-4 m from the lens (< 2 m becomes a blob), covering 10-25 % of one frame edge,
  value 10-40 % L, DOF-blurred, in ~1/3 of shots, on the side the camera glides toward, outside the caption band.
  Implement as: `plan.plan_shot` auto-adds a `box`/`tree`/`sign` item with a foreground flag (no ink, no shadow).
- Premium transitions: a hard cut on the first word (LEAD_S exists); camera.continue glides; a whip-pan match (yaw
  60-90 deg in 6 f, blur 1.0) between places; a 6 f white flash for time jumps; smash-in on the punch (8 % push in
  4 f + 7 f shake); iris only at the end; no mid-story wipes or fades.
  Implement as: "whip" in `render.TRANSITION_S` plus a whip move in `plan.camera_track`.

## 4. Procedural set dressing

- Layers: FG 0-1 props (see Parallax); MG at the character plane +/-3 m with 3-7 props in odd clusters of 3,
  readable silhouettes and the hero prop nearest the character; BG 20-300 m silhouettes under fog. Sky 25-40 % of
  vertical wides, 0-15 % of CUs.
- Density: no empty band > 25 % of the frame width at the character plane. Vary scale 0.7-1.3, yaw +/-15 deg,
  value +/-5 %; never two identical props side by side; seed everything. Implement as: `scatter()` jitter and a new
  `dress(shot)` in `plan.py` that places clusters in the visible frustum (`project` and `clear_ratio` exist).
- 60-30-10: 60 % dominant family (sky + ground), 30 % secondary (buildings, foliage), 10 % accent (outfits, signs,
  hero prop). Outfit hue >= 120 deg from the dominant world hue, so characters pop without ink.
  Implement as: a `qa.py` hue-area check on stills; a `spec` lint on outfit colours vs the preset.
- Time of day: keep the 5 presets. Night windows emissive 1.5-3 (bloom threshold 1.0). Golden horizon target #ffd08a
  (code #ffc47c), violet-blue shadows, never brown. Blue-hour preset for mystery beats: top #2b3a6b, horizon #e59a7a,
  lit (1.2, 1.0, 1.1), shade (.18, .18, .34). Implement as: `build.PRESETS` + `plan.SUN` (both must match).

## Sources (viewed 2026-11-25)
- Blender: docs.blender.org/manual/en/latest/advanced/command_line/arguments.html ; .../render/eevee/render_settings/raytracing.html ;
  .../render/eevee/render_settings/sampling.html ; .../compositing/types/filter/glare.html ; .../compositing/types/creative/kuwahara.html ;
  .../grease_pencil/modifiers/generate/line_art.html ; .../render/shader_nodes/input/ao.html ; developer.blender.org/docs/release_notes/4.2/eevee/ ;
  .../4.2/eevee_migration/ ; .../5.0/python_api/ ; linuxjournal.com/content/blender-53-released-vulkan-rendering-enabled-default ; developer.blender.org/T75058
- NPR: bnpr.gitbook.io/bnpr/outline/inverse-hull-method ; maurycyz.com/tutorials/outlines-with-blender/ ; framesprite.com/guides/blender-agx-standard-sprite-color-export ;
  geturna.com/en/guides/cel-shading-blender ; box.co.uk/blog/gaming-laptop-using-integrated-graphics
- Animation: schoolofmotion.com/blog/how-to-animate-character-takes ; awn.com/tooninstitute/lessonplan/timing.htm ;
  animationmentor.com/blog/why-all-animators-need-to-master-the-moving-hold/ ; canmom.art/animation/smears ; geturna.com/en/guides/smear-frames-blender ;
  animationmentor.com/blog/tutorial-how-to-animate-secondary-motion/ ; animationapprentice.blogspot.com/2020/09/do-animated-characters-need-to-blink.html ;
  frameanim.org.in/tutorials/blinking-animation ; animationmentor.com/blog/blink-for-a-reason-acting-advice-from-ilm-lead-animator-shawn-kelly/ ;
  escapestudiosanimation.blogspot.com/2022/04/lipsync-two-frames-ahead-of-audio.html ; pluralsight.com/resources/blog/software-development/proven-tips-animating-believable-lip-sync ;
  garagefarm.net/blog/walk-cycle-easy-steps-to-animate-walking-animation-for-beginners
- Camera/sets: somake.ai/blog/youtube-shorts-aspect-ratio ; schedulenchill.com/blog/youtube-shorts-dimensions ;
  axisaistudios.com/blog/how-to-shoot-for-the-vertical-frame-a-cinematography-guide ; toneproduction.net/shooting-vertical-video-framing-9-16/ ;
  dvxuser.com/threads/24-fps-pan-speed-strobing.375267/ (7 s pan rule, secondhand ASC) ; wolfcrow.com/why-great-movies-use-the-60-30-10-percent-color-rule/ ;
  artstation.com/blogs/retrostyle-games1/n73W8/2d-parallax-background-art-the-complete-guide (all https://)
