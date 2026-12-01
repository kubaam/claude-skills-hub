# ai-video-prompts — Continuity And Models

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `77` domain files across `18` repos).

## 16-Bit Pixel Odyssey
*Source: `kevinbadi` | signal=23.8*

**Family:** Retro Digital · **id:** `pixel-16bit`

**Look.** A SNES-era cutscene drawn on a true low-res grid (320 by 180 in landscape at 4x, 360 by 640 in portrait at 3x) and blown up with nearest-neighbour scaling. A banded dusk sky with checkerboard dither between bands, a striped sun on the horizon, parallax hills, a city with lit windows, and a road with a railing. A faint scanline gap runs between pixel rows.

**Motion.** Everything moves in whole-pixel steps. Stars twinkle on 12 fps frames, hills and city scroll at different integer speeds, and windows grow open in quarter steps. Text types out letter by letter. Emphasis rays shoot out in eighths.

**How it explains.** Titles and labels are Press Start 2P text rendered once, alpha-thresholded to hard pixels, tinted and cached, with a one-pixel drop shadow. Arrows are dotted Bresenham lines with a two-line head. Boxes are blue RPG windows with a dark outline, white bevel and three banded blues with dithered seams. Counters are big gold pixel numerals. Emphasis is a "level up" burst of eight pixel rays plus twinkling crosses. The scene change is the SNES mosaic: blocks grow up to 16x while brightness steps down in 16 levels, then back.

**Palette.** ink `#0b0b1e`, night `#1a1640`, navy `#24205a`, violet `#3d2a78`, plum `#6a3088`, magenta `#a83a8a`, rose `#d8506e`, coral `#f07a5a`, peach `#f8b070`, sun `#fde08a`, window gold `#ffd86a`, cyan `#6ae0ff`, white `#f4f4ff`, cream `#fff1c8`, gold `#ffd23a`, window blues `#2a46b8` `#20378f` `#182a6e` with edge `#c8d4ff`.

**Fonts.** Press Start 2P (all text, only at multiples of 8px, never anti-aliased).

**Signature techniques.**
- A small offscreen buffer is the real canvas, so the scenery is drawn at native pixel size and scaled up without smoothing.
- The finish pass downsamples whatever is on the canvas to the pixel grid and scales it back up, then adds row gaps and a light vignette, so even other draw calls snap to the grid.
- Glyph rendering thresholds alpha at 120 to remove anti-aliasing.
- A small hero sprite is defined from character maps, and the sun is a discs-by-rows primitive with stripe cut-outs.

**SFX.** bed `tape`; a `swell` chord to open, `blip` per typed character (note A5), `click`, `tick` and `pop` for windows, rising `blip` arpeggios for the platform list, `glitch` + `whoosh` on the mosaic, `count`, `ding` with an arpeggio on the level-up.

**When to use it.** Game-flavoured explainers, launch announcements or "level up" stories for an audience that loves retro games, where a chunky dialog-box cadence suits the script.

---


## A. Model defaults (measured 2026-10-02; Claude Opus/Sonnet 5.5, Haiku 4.5)
*Source: `VisualxIntelligence` | signal=21.2*

Our experiment, 30 briefs, 180 answers (`tools/ai_defaults_experiment.py`). `[limited]` The default is a **sector
stereotype**: the same brief got the same display face 67–80% on repeat, 60% across models.
1. **Fraunces display** (and soft-serif neighbours such as Recoleta): 24% of display faces, Opus 40%.
2. **Inter text face**: 40% of text faces.
3. **Cream ground + terracotta + gold/brass accent** (+ serif display): strongest cluster, Opus 50%, Sonnet 47%.
4. **Navy primary + gold accent** for law, property, finance, insurance, public sector.
5. **Sector fonts**: Cormorant Garamond (wine, hotel, property), Canela (law), Barlow Condensed (construction,
   logistics), Space Grotesk / Sora (AI, crypto, fintech), Poppins (edtech).
6. **Indigo/violet in technology briefs** only; "AI purple" is not a default elsewhere (6% of primaries).
7. **Logo formula**: the name's object + hidden letter + negative space + circle + local "nod"; symbol +
   wordmark in 97–100%, so also offer a wordmark-only or typographic set.
8. **Gradient**, blue to purple: rare (5%), a cliché when it comes.

---


## 3. Differences seen on the earlier hosted API used in the original tests
*Source: `VisualxIntelligence` | signal=14.1*

All 242 sends in `templates/*/sent.json` were made on an earlier hosted Seedance API whose field names differ from Tein's (the mapping is in [tein-endpoint.md](tein-endpoint.md#names-in-sentjson)). What differed, as seen in those tests:

- **The route.** It was asynchronous: `POST /queue` returned a request id and needed a `webhook_url`; `POST /status` returned `PENDING`, `IN_QUEUE`, `IN_PROGRESS`, `COMPLETED` or `FAILED`. Results were polled every 30 s up to 1,800 s. A failed job was refunded. Local files were uploaded to a temporary host right before each send, because the links lasted about 5 minutes.
- **A draft** was `is_draft: true` with `resolution: "1080p"`; the service rendered it at 480p. A request with `resolution: "480p"` was not a draft and could not be finalized. The final was a second request with only the draft's id, and drafts expired after 7 days.
- **The final re-renders the same take.** The 29 s film's draft and final were compared every 3 s and matched; a second draft and its 1080p upgrade matched on 7 sampled frames. The final draws the texture again, so fine detail can change: cracks in paving sat in different places, a glance direction changed in a car shot, and neon lettering read differently between 1080p and 4K. Camera, poses, timing, faces and sound carry over. Never finalize until the draft is right.
- **4K.** The final ignored the 4K field (see [the 4K section](#4k)).
- **Seed.** No seed parameter; the sent records say "seed: not sent (the provider picks one)". Rewriting the prompt with the exact words of a loved take produced a different take, with different faces and a cut at 12 to 13 s.
- **Rates.** The provider's rate table of 11 Oct listed 487.3 and 292.8 credits for 1080p; the bills matched 675.4 and 406.1 ([costs.md](costs.md)).

---


## Continuity and match cuts
*Source: `VisualxIntelligence` | signal=12.4*

A cut is fine if the action carries across it. What fails is a change of state: arm, scarf, prop, clothes.

1. Write the action across each cut. Each shot paragraph ends "At the moment of the cut ..." with the pose, hand and prop, and the next opens "on that same moment" with the same pose.
2. State wardrobe and the key hand in every shot, not once at the top.
3. Track each prop's first appearance through the 30 s. A cup that is only named "already on the counter" first appeared when he drank.
4. A prop is never handed twice. The scarf lies on the counter, the key goes fist to palm to chest.
5. Do not pack actions. The reunion extend had about ten actions in 15 s and morphed the scarf.
6. A single continuous take needs strong words: "one single, unbroken take from the first frame to the last", then name each break to avoid (cut, jump cut, dissolve, whip, flash-frame, change of angle, change of lens). Version v8 of the Glambot extension used this wording and kept the turn.
7. When the reference video has the cuts, add a backstop line: "The edit is fixed: the film has exactly ten shots with hard cuts at exactly the same frames as @video1".

See `stories.md` for the full method.

---


## The contract a plate must honor
*Source: `squall01337` | signal=12.3*

1. **Camera locked**, full body in frame every frame, even light,
   1080p (720p minimum), 24–30 fps, ~10 s.
2. **T-pose held ~1 s at the START and the END**, square to camera.
   These bookends are the rest anchors (`rest_blend_start/_end`) and
   the proof the identity didn't drift. If the start pose is dirty the
   end T-pose alone is enough — but demand both anyway.
3. **Chest and hips face the camera** unless a turn IS the motion.
   Turns are retargetable; occlusion is not.
4. **Every moving limb stays visible.** Kicks travel just to the
   performer's side of the centerline so the leg never hides behind
   the torso. No props, tight kit, bare feet.
5. One continuous take, on the spot: no walking, no spinning, no
   extra strikes. Name the exact moves and forbid the rest.
6. Reuse the same first-frame still (image-to-video) across plates —
   same performer, same studio, same grid. Identity drift between
   plates breaks nothing technically but muddies comparison.

---


## Pipeline
*Source: `VisualxIntelligence` | signal=10.5*

1. **Cast card.** Generate one character reference sheet with Nano Banana 2 (front, three-quarter, back, face) and write the wardrobe and props into `CAST.md`. Every later still is an edit of this card, so the person stays the same person.
2. **Stills.** Make the first (and, for Kling, the last) frame of each shot with Nano Banana 2 edit, using the cast card as the reference. Lock the composition here, because the video model will keep it.
3. **Clips.** Use image-to-video with a locked-off camera unless the shot is the camera move. Seedance 2.0 is the default; use Kling O3 Pro when the end frame must land exactly (taps, hand-offs).
4. **Plates for UI.** When a screen must show the product, generate it as flat `#00FF00`. Run `tools/screen_track.py` to get its corners for every frame, and pin the HTML UI onto it with a `matrix3d` (see the pilot's `index.html`).
5. **Mattes.** When a person must stand in front of 3D UI, remove the background with Bria's video background removal, and composite the alpha clip in HyperFrames.
6. **Run it all from a shot list.** `tools/fal_shots.py shots.json` submits every step to fal's queue, chains outputs (`"@cast"`), caches results and downloads them into `assets/footage/`. Use `--dry-run` first, and compare against the endpoint pages, because schemas change.

---


## Two performers in one plate
*Source: `squall01337` | signal=9.0*

A fight between two characters is retargetable, but the plate has to
earn it. Everything above still applies, per performer, plus:

1. **Both square to the camera in the opening T-pose**, side by side,
   with a visible gap between their fingertips. The estimator makes
   frame 0's facing each character's forward, so a frontal bind puts
   both retargets in the render camera's frame and lets their turn
   toward each other come from the video itself — nothing authored. A
   profile T-pose also hides one whole arm, which is the one thing the
   pipeline cannot recover.
2. **They must never cross or swap sides of frame.** Performer identity
   is then the side of frame they occupy, which is a fact; tracker ids
   are not, and a swap splices half of each performer into one track.
3. **Their silhouettes must not overlap.** Contact reads best as a
   strike landing on a raised guard, or a clean miss. A clinch, a
   takedown or ground work will not survive.
4. **Different clothing colours.** Not decoration — it is how a human
   (and every still you review) tells the two tracks apart.
5. **Camera perpendicular to the fighting line**, with both fighters
   bladed but chests turned ~30° toward the lens. A side-on plate is
   actually *kinder* to the estimator than a frontal one: the action
   plane is perpendicular to the lens, so strike extension is measured
   rather than foreshortened.
6. **Frame for the tallest moment.** A head-high kick needs headroom
   the T-pose framing does not.

Travel is fine and wanted — closing distance is what makes an exchange
read (`root_motion` keeps it). Wandering around the floor is not.

A worked example, prompt and checklist, is the duel plate's SOURCE.md.

---


## Multiple images
*Source: `EricTechPro` | signal=9.0*

Most image models accept multiple references — repeat the `--image` flag:

```bash
higgsfield generate create nano_banana_2 --prompt "..." \
  --image ./a.png --image ./b.png --image <upload_id> \
  --wait
```

Single-reference video models (`grok_video_v15`, `veo3`, `veo3_1`, `kling3_0_turbo`, `kling2_6`) reject extra images — the CLI errors locally before submission with `Model accepts only one image reference`.

3D asset generation with `multi_image_to_3d` accepts 1–4 images. Repeat `--image` for front/side/back/detail views:

```bash
higgsfield generate create multi_image_to_3d \
  --image ./front.png --image ./side.png --image ./back.png \
  --should_texture true \
  --wait
```

---


## Create from a URL
*Source: `EricTechPro` | signal=9.0*

A brand kit is created by handing in a website URL.

```bash
# Fire and forget — returns the id, fetch runs in the background
KIT_ID=$(higgsfield marketing-studio brand-kits fetch --url https://drinkolipop.com --json | jq -r .id)

# Block until the kit is completed or failed (typical 30–90s)
higgsfield marketing-studio brand-kits fetch --url https://drinkolipop.com --wait
higgsfield marketing-studio brand-kits fetch --url https://drinkolipop.com --wait --timeout 180s
```

`--wait` polls and renders the latest step on stderr until terminal status. On failure, the command exits non-zero and surfaces the kit's `error` field.

The only valid input is a real website URL.

---


## Claude Code
*Source: `VisualxIntelligence` | signal=9.0*

Every model:

```bash
claude mcp add --transport http tein https://mcp.tein.ai/mcp \
  --header "Authorization: Bearer $TEIN_API_KEY"
```

Seedance 2.5 only:

```bash
claude mcp add --transport http tein-seedance-2-5 https://mcp.tein.ai/seedance-2-5 \
  --header "Authorization: Bearer $TEIN_API_KEY"
```

---


## Get access
*Source: `VisualxIntelligence` | signal=8.4*

1. Sign up at tein.ai and finish the welcome step.
2. Create a key at Dashboard > API keys. Keep it in an environment variable, `TEIN_API_KEY`. Never put it in a file in this repo.
3. Direct API access may need approval, per Tein's docs. The MCP works with any key.

Docs: tein.ai/docs (quickstart, auth, async jobs, Seedance, draft, uploads), the model page tein.ai/models/seedance-2-5, tein.ai/mcps, tein.ai/pricing.

Test the key without spending anything. This call only reads the price list:

```bash
curl -s "https://api.tein.ai/v1/pricing/models?model=seedance-2-5" \
  -H "Authorization: Bearer $TEIN_API_KEY"
```

---


## Draft first, then finalize
*Source: `VisualxIntelligence` | signal=7.7*

- `draft: true` renders a 480p draft. It cannot be combined with `priority` or `return_last_frame`.
- Finalize a draft: `POST /v1/generate` with `{"model": "seedance-2-5", "finalize": "<draft id>"}`. The result is 1080p by default.
- A draft can be finalized for 7 days. After that the answer is 410 `draft_expired`.
- **4K.** Tein documents finalizing a draft at `4k`, and says some drafts cannot be finalized at 4K (finalize those at 1080p) ([tein/limits.md](tein/limits.md)). The authors did not test this on Tein, so a true 4K of an existing take is UNPROVEN on Tein. On the earlier hosted API the final ignored the 4K field and returned 1080p. Test with one 4 s draft before you rely on it. The paragraph with the test is in [seedance-notes.md](seedance-notes.md#4k).
- Rule from the tests: never finalize until the draft is right. A final re-renders the same generation at higher resolution, and small details change.

---


## Reframe
*Source: `EricTechPro` | signal=7.6*

Use when the user wants a different video aspect ratio.

```bash
higgsfield generate workflow reframe \
  --video ./source.mp4 \
  --aspect-ratio 9:16 \
  --resolution 720p \
  --wait
```

Optional:
- `--mode std|pro`; default `std`
- `--start-image <path-or-id>`
- `--image <path-or-id>` references for `--mode pro`; use 1-2 images
- `--folder-id <folder_id>`

---


## Draw To Video
*Source: `EricTechPro` | signal=7.6*

Use when the user has:
- a source video
- an edited/sketched frame image
- the timestamp for that frame
- an edit instruction

```bash
higgsfield generate workflow draw_to_video \
  --video ./source.mp4 \
  --sketch ./frame.png \
  --timestamp 3.2 \
  --prompt "make the jacket red" \
  --wait
```

`--image` is an alias for `--sketch`.

---


## 镜头 04
*Source: `kaomei` | signal=7.5*

对应口播：2026 年这些大厂合计要砸下约 7000 亿美元买算力。
建议时长：6 秒
视觉隐喻：四辆 GPU 手推车被推向一台会吞硬件的红色算力机器。
后期关键词：约7000亿美元

【Flow 生图提示词】
Create a vertical 9:16 modern Q-version crayon editorial illustration on clean warm-white sketchbook paper. Four natural Q-version business leaders push four cobalt-blue carts filled with blank sunflower-yellow GPU chips and server blocks toward one giant tomato-red compute machine with a playful open mouth. Keep people secondary and natural; let carts and machine carry the exaggeration. Arrange the group on the left and machine on the right, occupying about 65%–70% width with clean upper/lower space. Use thick imperfect black hand-drawn outlines and bold crayon blocks. No money figures, currency symbols, readable text, logos, watermark, photorealism, 3D, factory background or cyber HUD.

【Flow 图生视频提示词】
Create a 6-second vertical 9:16 tactile 10–12 fps paper stop-motion assembly. Start from the supplied completely blank warm-white paper frame and end exactly on the supplied final illustration. Lock the flat frontal camera. The red compute machine slides in from the right, four blue carts roll in from the left, then four Q-version leaders slide in behind and push together. Blank yellow hardware bounces gently; the machine mouth opens once. Preserve exact faces, proportions, crayon linework, paper texture and palette. Settle into and hold the supplied end frame for 0.8 seconds. No camera drift, zoom, walking cycle, face morphing, new people, text, currency figures, logos, watermark or audio.

---


## World
*Source: `deenukhan` | signal=7.4*

- **Build in layers, back to front:** sky gradient → far shapes (skyline, hills, mountains, parallax at
  0.3–0.5 of the camera) → mid world (houses, trees) → ground → characters → foreground details →
  light (glows, screen-blended) → vignette → subtitle scrim.
- **One light source per scene** (moon, lamp, sun, a flame). Everything else gets darker or cooler away
  from it. Glows use `mixBlendMode: "screen"` radial gradients (`Glow` in `kit/parts.tsx`).
- **Colour tells the story.** Pick 3–4 colours per mood and change them when the story turns: grey
  city → spring pastels; warm lit lane → dark blue → warm again. A single accent (the red flower)
  draws the eye.
- **Texture and life:** a few drifting particles (stars twinkling, dust, petals, rain), seeded with
  `rnd()` so every render is identical.
- Skies and walls get gentle gradients; avoid flat full-screen single colours.

---


## 镜头 02
*Source: `kaomei` | signal=7.2*

对应口播：现在华尔街死盯着大厂的电费单和折旧表。
建议时长：6 秒
视觉隐喻：电费单与折旧账本压在天平两端，分析师开始算账。
后期关键词：开始算账

【Flow 生图提示词】
Create a vertical 9:16 modern Q-version crayon editorial illustration on clean warm-white sketchbook paper. An oversized cobalt-blue balance scale fills the middle. A completely blank electricity-bill sheet sits on the left pan and a thick blank depreciation ledger sits on the right. A natural Q-version Wall Street analyst leans behind the scale with a tomato-red pencil. Use thick imperfect black hand-drawn outlines, sunflower yellow, cobalt blue and tomato red, 3–5 large groups, about 70% width, and clean upper/lower breathing room. Documents must remain blank. No readable writing, numerals, tables, logos, watermark, photorealism, 3D, UI or clutter.

【Flow 图生视频提示词】
Create a 6-second vertical 9:16 tactile 10–12 fps paper stop-motion assembly. Start from the supplied completely blank warm-white paper frame and end exactly on the supplied final illustration. Keep a locked flat frontal camera. The cobalt-blue scale rises from below, the blank bill flutters onto the left pan, and the blank ledger drops onto the right pan with a heavier paper thump. The beam rocks once and settles. The analyst slides in behind it and taps the red pencil once; three short red electric marks appear beside the bill. Preserve exact final composition and hold it for the final 0.8 seconds. No zoom, realistic physics, face morphing, readable writing, numbers, logos, extra papers, watermark or audio.

---


## Path or UUID — both work
*Source: `EricTechPro` | signal=7.2*

Each media flag accepts either a local file path or a UUID. The CLI auto-uploads paths before submission and auto-detects whether a UUID is an upload id (from `higgsfield upload create`) or a previous job id.

```bash
# Local path — CLI uploads automatically
higgsfield generate create nano_banana_2 --prompt "stylize in watercolor" --image ./photo.png --wait

# Upload id (from higgsfield upload create)
higgsfield generate create nano_banana_2 --prompt "..." --image <upload_id> --wait

# Job id from a previous generation
higgsfield generate create seedance_2_0 --prompt "anim" --start-image <previous_job_id> --wait

# Video analysis — CLI uploads the file, Virality Predictor returns a text score/report plus an Open report link.
# The output is text, but the task is still video analysis.
higgsfield generate create brain_activity --video ./ad.mp4 --wait
```

Type auto-detected from extension:

- Image: `png`, `jpg`/`jpeg`, `webp`, `gif`
- Video: `mp4`, `mov`, `webm`
- Audio: `mp3`, `wav`, `m4a`, `ogg`

---


## Discover
*Source: `EricTechPro` | signal=7.2*

```bash
higgsfield marketing-studio ad-references list
higgsfield marketing-studio ad-references list --json
higgsfield marketing-studio ad-references list --size 50 --cursor <cursor>
```

Aliases: `ad-refs`, `adrefs`.

The response shape is:

- `items`: each item has `id`, `status`, `source_platform`, `video_input_id`, `job_id`, `video_s3_url` (the processed reference URL when ready), `video_thumbnail_url`, `avatar_id`, `product_id`, `created_at`, `updated_at`.
- `total_count`: total references on the account.
- `cursor`: pagination cursor (created_at unix timestamp); `null` when there are no more pages.

---


## How long it takes and what it costs
*Source: `VisualxIntelligence` | signal=6.8*

- Building the 3D for the 30 s film took about 1 hour 20 minutes, with 34 minutes to the first full render, and the Seedance draft took about 3 minutes (measured on the author's run, not included).
- A 7 s draft from a pill clip cost about 1,020 credits at 480p on the earlier hosted API used in the original tests. The rates, the per-length table and a link to Tein's prices are in [costs.md](costs.md). Read the current price at tein.ai/pricing before you send.

---


## When your case differs
*Source: `VisualxIntelligence` | signal=6.5*

- **You only need the camera and do not care where the subject stands.** The empty plate (rung 4) gave the most natural movement. Use it.
- **You need the real body motion of your previs.** The pill removes it. A mannequin keeps it and the result copies its stiffness.
- **Many characters.** Seven colours are defined. Three striped pills held apart in tests (heist, trunk shot). Beyond three is UNPROVEN. A test would be one scene with five distinct pills and a count of how many results keep each identity.
- **A model other than Seedance 2.5.** The reasoning (mark the spot, give nothing to copy) is general. The stripe and dot design was only tested on Seedance 2.5.
- **The pill reads as too big.** The first fitted capsule was up to 0.9 m across and Seedance read it as a giant dome. It was slimmed to the pin (see `docs/variants.md`).

---


## 素材本身的特点（据此规划涂层）
*Source: `yangyue1974` | signal=6.1*

- 图片 1672x941，画质干净但有“AI 塑料感”：皮肤和金属过于光滑，光斑太完美。**一定要有全片涂层。**
- 这批测试用的 Seedance 视频是 854x480、60fps、5 秒。480p 是用户为了省钱主动选的最便宜档位，不是模型做不到。
  视频镜头剪得短（0.5 到 2 秒）、允许放大，再靠涂层的颗粒和网点把低分辨率“合理化”。正式片可以升到 720p 或 1080p。
- 自动生成时（见 generation.md），这些提示词直接写进 `shots.toml`：image2 能照长提示词逐条落实；
  给可灵的视频提示词要短，只写运动和机位。
- 用户生成的视频常常动作很少。可以用变速、倒放，或者只截最有动作的一秒。

---


## 镜头 01
*Source: `kaomei` | signal=6.0*

对应口播：“谁发了最强模型”已经没人看了。
建议时长：6 秒
视觉隐喻：模型冠军奖杯被推到一旁，分析师改用放大镜盯电表。
后期关键词：模型榜失宠

【Flow 生图提示词】
Create a vertical 9:16 modern Q-version crayon editorial illustration on clean warm-white sketchbook paper. A natural Q-version analyst in the center pushes a blank golden champion trophy toward the left while raising an oversized cobalt-blue magnifying glass toward a simple gray electricity meter on the right. Use thick imperfect black hand-drawn outlines, bold sunflower yellow, cobalt blue and tomato red crayon blocks, 3–5 large visual groups, a central group occupying about 65% of the width, and generous blank space above and below. No readable text, model names, numbers, logos, watermark, photorealism, 3D, cyber HUD, vintage newspaper style or extra decorations.

【Flow 图生视频提示词】
Create a 6-second vertical 9:16 tactile 10–12 fps paper stop-motion assembly. Start from the supplied completely blank warm-white paper frame and end exactly on the supplied final illustration. Use a locked flat frontal camera. The blank golden trophy slides in from the left, the Q-version analyst pops into the center and pushes it aside, then raises the cobalt-blue magnifying glass. The gray electricity meter slides in from the right and the glass swings once into position. Preserve the exact final face, proportions, paper texture, thick black crayon linework and color palette. Hold the exact end frame for the final 0.8 seconds. No camera drift, zoom, parallax, lip sync, face morphing, new characters, text, logos, watermark or audio.

---


## B. Category clichés (human-made logos)
*Source: `VisualxIntelligence` | signal=6.0*

Four-point spark, radial swirl, gradient orb ([Fast Company 2026](https://www.fastcompany.com/91545582/google-workspace-icons-redesign));
initial in a rounded square (that tile is the [app-icon container](https://developer.apple.com/design/human-interface-guidelines/app-icons));
hexagon/nodes/cube; leaf, shield, roof, arrow, bulb, globe, bolt ([Left Hand Design](https://lefthd.com/insights/why-ai-logos-look-alike/));
the swoosh ([Geismar, Print 2011](https://www.printmag.com/branding-identity-design/marks-men-an-interview-with-ivan-chermayeff-tom-geismar-and-sagi-haviv-of-chermayeff-geisma/));
outline icons ([Lucide's 2 px, round-cap grid](https://lucide.dev/contribute/icon-design-guide)); mockup polish
over a weak form (judge flat, one colour, 16 px first). `[practice]` Before building, name three clichés of the
category. A B-hit's `why` says who on the competitor shelf uses it, what second reading is this brand's, and
whether the idea survives without it. Legitimate: tile as the app icon, gradient with a flat master, hexagon for
"Hex…".

Tag marks honestly in `identity.logo.tags`; the audit only flags.

---


## Create
*Source: `EricTechPro` | signal=6.0*

```bash
# From an uploaded local video
UPLOAD_ID=$(higgsfield upload create reel.mp4 --video --json | jq -r .id)
REF_ID=$(higgsfield marketing-studio ad-references create --video-input $UPLOAD_ID --json | jq -r .id)

# From a previous generation job
JOB_ID="b1a2c3d4-..."
higgsfield marketing-studio ad-references create --job $JOB_ID --json

# Bind to an avatar and product at creation time
higgsfield marketing-studio ad-references create \
  --video-input $UPLOAD_ID \
  --avatar <avatar_id> \
  --product <product_id> \
  --json
```

The backend kicks off processing asynchronously. Newly created references start in `status: queued` then move to `in_progress` and finally `completed` (or `failed`).

---


## Discover workflows
*Source: `EricTechPro` | signal=6.0*

```bash
higgsfield workflow list
higgsfield workflow get draw_to_video
higgsfield workflow get reframe --json
```

Use `workflow get` before creating a job when unsure about params. Do not expect workflows to appear in `higgsfield model list`.

Current public workflows:

| Workflow | Use when |
|---|---|
| `draw_to_video` | Edit a source video using an edited sketch/image frame at a timestamp. Business name may be "Draw To Edit"; CLI name is `draw_to_video`. |
| `reframe` | Reframe a source video to another aspect ratio and optional resolution. |

Do not use or mention `game_character_creator` unless the current CLI exposes it publicly and the user explicitly asks for it.

---


## Passing to video
*Source: `EricTechPro` | signal=6.0*

```bash
AVATARS_JSON=$(mktemp)
printf '[{"id":"<avatar_id>","type":"preset"}]' > "$AVATARS_JSON"

higgsfield generate create marketing_studio_video \
  --avatars @"$AVATARS_JSON" \
  ... \
  --wait
```

`type` is `preset` for curated, `custom` for user-created.
`--avatars` expects a JSON array, so pass it via `@/path/to/file.json`.

For UGC modes, an avatar is optional if the brief clearly mentions a person and no specific presenter was requested; the backend can synthesize a Soul Character automatically.

---


## Response: 202 Accepted
*Source: `VisualxIntelligence` | signal=6.0*

The job id comes back right away. `data` and `usage` are left out until the job ends.

```json
{
  "id": "gen_c4a91f",
  "model": "seedance-2-5",
  "status": "queued",
  "metadata": { "shot": "12A" },
  "created_at": "2026-10-07T10:02:49.814Z"
}
```

If you retry an idempotent request and its job already succeeded, the answer is `200` with the full job. If that job failed, the answer is its error.

---


## Veo / Flow Sidecar Importer Example (`examples/veo-marc-receipt`)
*Source: `oddlyprovenai` | signal=6.0*

Demonstrates ingesting Studio C03 `OP-*.json` metadata sidecars (`sidecars/`) into a validated `reel-edit` workspace (`workspace/`) with zero PII, mandatory AI synthetic disclosure, and verified `FACT-SHEET.md` numbers.

```text
lab@mac-studio ~ % ./tools/oddly import-veo examples/veo-marc-receipt/sidecars examples/veo-marc-receipt/workspace --series-id OP-2026-001 --platform tiktok
```

---


## Discover ad formats
*Source: `EricTechPro` | signal=6.0*

```bash
higgsfield marketing-studio ad-formats list
higgsfield marketing-studio ad-formats list --type headline
higgsfield marketing-studio ad-formats list --json
```

Each item exposes `id`, `name`, `type`, `priority`, and an optional `media.thumbnail_url`. Filter by `--type` (client-side) when the user mentions a specific category — `headline`, `bullet-points`, `us-vs-them`, etc.

---


## Results
*Source: `EricTechPro` | signal=6.0*

With `--wait`, the CLI waits for the workflow job and prints the result. Without `--wait`, it prints the job id; use normal generation job commands:

```bash
higgsfield generate get <job_id>
higgsfield generate wait <job_id>
```

Do not tell the user to use `workflow get` for a job result. `workflow get` describes the workflow schema; `generate get` fetches the created job.

---


## Claude Desktop
*Source: `VisualxIntelligence` | signal=6.0*

Put this in `claude_desktop_config.json`, with your key in place of `TEIN_API_KEY`:

```json
{
  "mcpServers": {
    "tein-seedance-2-5": {
      "type": "http",
      "url": "https://mcp.tein.ai/seedance-2-5",
      "headers": { "Authorization": "Bearer TEIN_API_KEY" }
    }
  }
}
```

For every model, use the server name `tein` and the URL `https://mcp.tein.ai/mcp`.

---


## Cost
*Source: `EricTechPro` | signal=6.0*

Workflow cost uses `generate cost workflow`, not `generate workflow cost`.

```bash
higgsfield generate cost workflow draw_to_video --duration 8.2 --resolution 720p
higgsfield generate cost workflow reframe --duration 7.1 --resolution 1080p
```

If the user asks "how much will this workflow cost?", run cost first and report credits before creating.

---


## Inspect
*Source: `EricTechPro` | signal=6.0*

```bash
higgsfield marketing-studio brand-kits get <id>
higgsfield marketing-studio brand-kits get <id> --json
```

The server checks completion **on its side** before applying a kit to a generation. So if `dtc-ads generate` returns an error mentioning the kit isn't ready, just wait and retry — don't try to bypass.

---


## Perícia da referência: "Miniature Restaurant"
*Source: `Felpborges` | signal=6.0*

Fonte: [shot 27850125 no Dribbble](https://dribbble.com/shots/27850125-Miniature-Restaurant). O vídeo é de terceiros (gerado por IA, com marca d'água "Veo") e **não entra neste acervo**: ficam aqui só o link e o que foi medido.

Medido sobre o arquivo de 8,00 s, 1280×720, 24 fps, 192 quadros, com áudio AAC estéreo.

---


## Creating a custom avatar
*Source: `EricTechPro` | signal=6.0*

```bash
ID=$(higgsfield upload create founder.png)
URL=$(higgsfield upload create founder.png --json | jq -r .url)   # if you need cloudfront URL
higgsfield marketing-studio avatars create --name "Founder" --image $ID --image-url $URL
```

`--image-url` is the cloudfront URL from the upload. Required by the API.

---


## Cursor
*Source: `VisualxIntelligence` | signal=6.0*

Put this in `.cursor/mcp.json` in your project, or in `~/.cursor/mcp.json` to use it in every project:

```json
{
  "mcpServers": {
    "tein-seedance-2-5": {
      "type": "http",
      "url": "https://mcp.tein.ai/seedance-2-5",
      "headers": { "Authorization": "Bearer YOUR_TEIN_API_KEY" }
    }
  }
}
```

---


## Seeing what a model accepts
*Source: `EricTechPro` | signal=6.0*

```bash
higgsfield model get <model_id> --json | jq '{aspect_ratios, durations, parameters, medias}'
```

Returns the full schema: aspect ratios (closed enum or open), durations (closed list or `min/max` range), parameters (with descriptions and defaults), and media roles per slot.

---


## Numbers
*Source: `ww-w-ai` | signal=5.7*

| Written | Say | Why |
|---|---|---|
| `5,5` | fünf Komma fünf | a decimal comma is said "Komma" |
| `Opus 5.5` | Opus fünf Punkt fünf | versions keep the dot, said "Punkt", even where the audience writes decimals with a comma |
| `21` | einundzwanzig | units before tens, joined |
| `100`, `120` | hundert, hundertzwanzig | "ein" is dropped before "hundert" in most speech |
| `1000` | tausend | "ein" is usually dropped the same way |
| `1 000 000 Nutzer` | eine Million Nutzer | "Million" takes "eine" before the noun, no "de"-equivalent needed |
| `2026` (year) | zweitausendsechsundzwanzig | one whole number, not split in pairs |
| `1. Mai` | erster Mai | ordinal day, with the case ending the sentence needs |
| `15:20` | fünfzehn Uhr zwanzig, or zwanzig nach drei | 24-hour or 12-hour form, as the audience expects |
| `16,34 €` | sechzehn Euro vierunddreißig | whole unit, then the cents, no "und" between them |
| `27%` | siebenundzwanzig Prozent | never left as a symbol |
| `3–5` (range) | drei bis fünf | |
| `3:2` (score) | drei zu zwei | not "Doppelpunkt" |
| `1.`, `2.` | erste(r/s), zweite(r/s) | ordinal word, with the ending the sentence needs |
| `GitHub`, `xhigh` | GitHub, iks-heiei | English names respelled as German speakers say them |
| `API` | a pe i | German letter names |

---


## Signature interaction
*Source: `VisualxIntelligence` | signal=5.4*

**Crack the geode.** A closed rough geode sits on black velvet: build it from two copies of `models/lithos/geode.glb` (a cut
half, cavity facing up) — the top one mirrored/flipped so the cut faces meet. Press-and-hold: hairline cracks glow violet along
the seam (shader + falling dust particles), the stone trembles, then splits: the top half lifts and turns away revealing the
amethyst cavity sparkling (glint shader: high-frequency noise × specular × view dependence → twinkling facets; bloom).
Then scroll through the collection: clear quartz cluster (`quartz.glb`; blend its material toward MeshPhysicalMaterial
transmission + dispersion + iridescence so it reads as real crystal), pyrite (`pyrite.glb`, mirror metal with sharp studio
reflections), ammonite (`ammonite.glb`, thin-film iridescence). **The cursor is a light**: moving it orbits a small point light
around the specimen producing moving glints and shadows.

---


## Intent
*Source: `howznguyen` | signal=5.4*

Build the frame first, then fill in the flesh: the neon wireframe races in two directions like runway lights to outline the position and announce
"something will appear here". While the page goes from dark to lit inside the frame, components drop in from the air with their shadows,
and the viewer sees the interface being "placed" into the frame. The three layers of action (frame race / page light-up /
component drop) must **mesh in sync**: the drop progress moves in step with the light-up progress and finishes slightly after it,
and the frame light finally merges into the panel glow. The background neon tube group goes out in the last stretch, handing the brightness to
the lead to complete the close.

---


## Maintainer note
*Source: `EricTechPro` | signal=5.4*

When FNF adds a public chain, document it here as a workflow:

1. Verify it appears in `higgsfield workflow list`.
2. Inspect params with `higgsfield workflow get <workflow_name> --json`.
3. Add it to the Current public workflows table with a clear use case.
4. Add a create example using `higgsfield generate workflow <workflow_name> ... --wait`.
5. Add a cost example only when `workflow get` exposes `cost_params`.
6. Keep result retrieval on `higgsfield generate get/wait <job_id>`.

Do not add workflow-only items to `model-catalog.md`. Public docs say "workflow"; FNF source may say "chain".

---


## Seedance 2.5 notes
*Source: `VisualxIntelligence` | signal=5.4*

What the project learned about the model and the services it was sent through. Sources: Tein's docs (tein.ai/docs, read 7 Nov 2026), the video provider's own documentation pages as read on 7 Nov 2026, the receipts and result logs of the original tests (measured on the author's runs, not included), and the checks in [qa-prompt-and-video.md](qa-prompt-and-video.md). Rates and limits change. Where two sources disagree the page says so.

Nothing in this repo sends anything. A send costs credits and needs a yes for that exact request.

---


## Boxes and the black bar were never sent
*Source: `VisualxIntelligence` | signal=5.4*

Plain boxes (said to read as crates) and a black facing bar (said to read as a door) were never sent to Seedance: a check of every sent clip found no plain-box clip. The file named `boxes-clip.mp4` in the run records holds striped pills (the flag is still `--boxes`, a leftover from that stage). Both ideas were rejected by looking at the 3D render: a stand-in that looks like the set's own boxes needs a pattern, and an unexplained black mark is a distraction. Treat them as design rejections, not tested failures.

---


## End-to-end flow
*Source: `EricTechPro` | signal=4.6*

There is no fixed order, but **picking an ad format is mandatory** — both the CLI and the server reject calls without `format_id`. There is no auto-default. Everything else (brand kit, avatar, product, media) is optional and only applied when the user explicitly provides them.

1. **Ask the user for an ad format.** Run `higgsfield marketing-studio ad-formats list --json` and let them pick by `name`. Do not auto-pick from the user's phrasing — the catalogue is small and the choice is creative, not technical.
2. **Pick or create a brand kit (optional).** See `marketing-brand-kits.md`.
3. **Offer optional inputs.** Suggest the user can attach an avatar (`--avatar`), a product (`--product`), or reference media (`--media`) if it would suit the brief.
4. **Generate.** With `--wait`, the command polls until the job completes and prints the result URL.

---


## Inputs
*Source: `EricTechPro` | signal=4.6*

Create an ad reference from one of two source types:

- `--video-input <upload_id>` — UUID returned by `higgsfield upload create <video_path> --video`. Use when the user has a local video file or already uploaded one.
- `--job <job_id>` — UUID of a previously generated video job (`higgsfield generate list --json`). Use when the user wants to reuse one of their own generated clips as a reference.

Exactly one of these two flags is required.

Optional binding flags (each accepts at most one id):

- `--avatar <avatar_id>` — link the reference to a marketing-studio avatar (preset or custom). One avatar max per reference.
- `--product <product_id>` — link the reference to a marketing-studio product. One product max per reference.

---


## How it was made
*Source: `JohnHeibel` | signal=4.6*

The video took two generations, both in Claude Code:

1. **First generation** ([`legacy/`](legacy/)): Claude Opus 5.5 (Medium)
2. **Second generation** (everything else): Claude Opus 5.5

**Everything in this repository was generated by the model.** No scene ideas were specified. The only direction was to:

- use the Clawd character design
- give each lyric interesting visuals and transitions

[`ANIMATION_GUIDE.md`](ANIMATION_GUIDE.md) was written by Opus to brief the subagents it ran in parallel.

[`STORYBOARD.md`](STORYBOARD.md) was also written by Opus after the first generation, after being instructed to use P5 brushstrokes, make each scene visually interesting, and make every scene transition into the next.

---


## Variety
*Source: `EricTechPro` | signal=4.6*

Higher variety = better identity capture.

- Multiple angles: front, 3/4 left, 3/4 right, slight up/down.
- Different lighting: indoor, outdoor, soft, harsh.
- Different expressions: neutral, smiling, talking.
- Different distances: head shot, head-and-shoulders, full body.

---


## 镜头 03
*Source: `kaomei` | signal=4.5*

对应口播：7 月底微软、亚马逊、谷歌、Meta 四大巨头的财报，将是 AI 赛道真正的试金石。
建议时长：6 秒
视觉隐喻：四位自然 Q 版商业人物坐在考试桌后，等待财报被红笔检验。
后期关键词：财报试金石

【Flow 生图提示词】
Create a vertical 9:16 modern Q-version crayon editorial illustration on clean warm-white sketchbook paper. Four restrained Q-version business leaders sit behind four small cobalt-blue desks in one row, each with a completely blank report sheet. A generic Wall Street examiner stands in front holding a large tomato-red grading pencil. A blank sunflower-yellow calendar floats above. Use identity anchors through hairstyle, glasses and clothing without photoreal faces; natural proportions, thick imperfect black crayon outlines, sunflower yellow/cobalt blue/tomato red, 3–5 large groups, centered with clean margins. No writing, dates, letters, logos, extra people, watermark, 3D or classroom background.

【Flow 图生视频提示词】
Create a 6-second vertical 9:16 tactile 10–12 fps paper stop-motion assembly. Start from the supplied completely blank warm-white paper frame and end exactly on the supplied final illustration. Lock the flat frontal camera. Slide in the four blue desks one after another, pop the four leaders into their seats with tiny settling bounces, flutter four blank reports onto the desks, then raise the examiner and point the red pencil once. Drop the blank yellow calendar into place. Preserve the exact illustrated faces, proportions, spacing, paper texture and palette; hold the final frame for 0.8 seconds. No camera movement, face morphing, portrait realism, writing, dates, logos, extra people, watermark or audio.

---


## 镜头 07
*Source: `kaomei` | signal=4.5*

对应口播：你觉得 AI 是生产力革命还是吞金兽？
建议时长：6 秒
视觉隐喻：AI 机器站在生产力符号与吞金嘴的岔路口，等待观众选择。
后期关键词：你站哪边

【Flow 生图提示词】
Create a vertical 9:16 minimal modern Q-version crayon editorial illustration on clean warm-white sketchbook paper. A friendly white AI machine stands at a fork in the center. On the left, a cobalt-blue gear, sunflower-yellow rocket and tomato-red upward arrow form one productivity group. On the right, its playful red mouth opens toward a short stack of yellow coins. A human hand reaches from the bottom toward a small muted-green switch. Use thick imperfect black hand-drawn outlines, bold crayon blocks, 3–5 large groups and generous blank space. No words, letters, numbers, logos, watermark, photoreal robot, glossy 3D, cyberpunk, UI panels or background room.

【Flow 图生视频提示词】
Create a 6-second vertical 9:16 tactile 10–12 fps paper stop-motion assembly. Start from the supplied completely blank warm-white paper frame and end exactly on the supplied final illustration. Lock the flat frontal camera. Draw the two forked path lines, drop in the rigid white AI machine, then pop out the blue gear, yellow rocket and red arrow on the productivity side. Open the red mouth once and slide the yellow coin stack toward it. A hand rises from below and presses the green switch once. Preserve exact shapes, crayon linework, paper texture and palette, then hold the exact end frame for 0.8 seconds. No camera movement, zoom, smooth 3D motion, morphing, new symbols, text, logos, watermark or audio.

---


## 镜头 06
*Source: `kaomei` | signal=4.5*

对应口播：AI 商业化赚的钱，如果跑输了资本开支和电费。
建议时长：6 秒
视觉隐喻：黄色收入硬币冲向奖杯，却被三头成本怪物追赶。
后期关键词：收入跑得赢吗

【Flow 生图提示词】
Create a vertical 9:16 modern Q-version crayon editorial illustration on clean warm-white sketchbook paper. On a simple cobalt-blue paper racetrack, a bright sunflower-yellow coin character with tiny running legs races toward a small blue trophy while a tomato-red three-headed cost monster follows closely. Its heads are a simplified server rack, blank electricity bill and blank ledger. Use thick imperfect black hand-drawn outlines, energetic but natural Q-version expressions, 3–5 large groups, strong left-to-right motion and generous paper margins. No readable writing, currency symbols, numerals, logos, watermark, photorealism, 3D, horror or scenery.

【Flow 图生视频提示词】
Create a 6-second vertical 9:16 tactile 10–12 fps paper stop-motion chase. Start from the supplied completely blank warm-white paper frame and end exactly on the supplied final illustration. Lock the flat frontal camera. Draw the uneven blue racetrack, pop the trophy into place, then move the yellow coin in three charming paper-cutout steps. The red three-headed cost monster follows in two or three chunky hops; its blank bill and ledger heads flutter slightly. The trophy wobbles once as the coin reaches for it. Preserve exact shapes and palette, then hold the final frame for 0.8 seconds. No zoom, parallax, extra limbs, horror styling, readable marks, text, logos, watermark or audio.

---
