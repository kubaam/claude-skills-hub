# Visual Styles Atlas & Cinematography Doctrine

Distilled from 125+ kits, 341+ code-animation prompts, and `noter2` media QC gates.

---

## 1. The 12 Visual Master Families

| # | Family | Core Engine(s) | Visual Signature | Best Channel Fit |
|---|---|---|---|---|
| 1 | **Bright Stickman World** | `stick2d` | Big circular white heads, uniform thick ink stroke, 1 garment colour/char, 12+ props/set, warm sky & whip cuts | `redline`, `social_cz`, `learning_cz`, `main` Shorts |
| 2 | **Stickman Director B1-B8** | `stickman-director` | B1 minimal ink, B2 colourful river/room, B3 retro 3AM CRT TV, B4 dispatch/survival radar, B5 avatar explainer, B6 meme collage, B7 pixel theater, B8 mythology | `social_cz`, `infamous`, `learning_cz`, `nightferry` |
| 3 | **Dusk "What If" SVG** | `whatif` | Deep indigo/amber dusk palette, moody single key light, 7-beat escalation curve, sharp silhouette acting | `social_cz`, `main`, `redline` |
| 4 | **Toon 3D Bean-Head + Ink** | `cartoon3d` | Flat 2D canvas character cards (`toon.ts` Pen API) inside painted 3D world with depth-jump ink shader + 48-tap DOF | `redline`, `nightferry`, `main` |
| 5 | **Deadpan 3D + GLB Props** | `riks3d` | 3D white deadpan pear-body characters with noodle limbs, lit 3D interior/street sets, 140 GLB props | `social_cz`, `main`, `infamous` |
| 6 | **Procedural 3D Cutaway** | `zach3d` | Studio-blue 3D space, cross-sections, slow-motion physical cause-and-effect, animated particles & fluids | `redline`, `nightferry`, `learning_cz` |
| 7 | **Hand-Painted Brush** | `p5brush`, `pdoom-video` | p5.js + `p5.brush` watercolour/gouache washes, organic jittered outlines, 31 acted emotional states | `infamous`, `nightferry` |
| 8 | **Ink-on-Paper Long-Form** | `long2d`, `robbi2d` | Flat warm cream paper canvas (`#F7F3E9`), clean ink characters, animated metaphors (fire, balloons, cash, gears), 3-6 s holds | `nightferry` (16:9), `learning_cz` (16:9) |
| 9 | **Cut-Paper / Risograph** | `paper-reel`, `riso-windowseat`, `pasteup` | Layered torn-paper Z-planes, halftone grain, 2-colour riso ink misregistration, subtle stop-motion wobble | `infamous`, `social_cz`, `nightferry` |
| 10 | **Dark MG + Chapter Bar** | `anything2explainer`, `explainer-board` | `#0A0B0F` dark slate, glowing vector diagrams, animated data charts, Venn/heatmaps, top chapter bar | `learning_cz`, `main`, `redline` |
| 11 | **GTA 6 Telemetry & HUD** | `gta-hud` | 126 GTA components: Vice-style radar minimap, weapon/radio wheels, money counters, split comparisons, mission stings | `main` (Zenyxium) Shorts & Longs |
| 12 | **OneTake Continuous Camera** | `onetake`, `claude-video-2` | Single unbroken camera flying across morphing UI/diagrams/3D space with spring physics (`swiss-grid`, `blueprint`, `midnight-grid`) | `redline`, `learning_cz`, `infamous` |

---

## 2. Channel Playbooks (`noter2` Doctrine)

| Channel | Language | Cadence (L/S) | Recommended Engines | Visual & Tone Rules |
|---|---|---|---|---|
| `main` (Zenyxium) | `en` | `2 / 8` | `gta-hud`, `stick2d`, `riks3d`, `anything2explainer` | GTA 6 mechanics, map geometry, confirmed facts only. NO leaks, spoilers, story endings, adult clubs, unverified rumors. |
| `redline` (REDLINE) | `en` | `0 / 2` (Shorts only) | `stick2d`, `zach3d`, `cartoon3d`, `onetake` | Supercars, aerodynamics, motorsport engineering. Fast hook in <2 s, mechanical cutaways. NO street racing, illegal mods, crash gore, takeovers, delete kits. |
| `infamous` (Asian Dossier) | `en` | `0 / 3` (Shorts only) | `p5brush`, `stickman-director` (B1/B6/B7), `paper-reel`, `riks3d` | Anime craft, animation history, sakuga techniques. Strictly SFW. NO NSFW, ecchi, lewd, chapter leaks, raw scans. |
| `social_cz` (Socialni Kod) | `cs` | `0 / 3` (Shorts only) | `stick2d`, `whatif`, `riks3d`, `stickman-director` (B1/B2/B5) | Czech psychology of communication & social dynamics. Practical, grounded. NO manipulation, gaslighting, pickup, medical diagnosis, "temna psychologie". |
| `nightferry` (The Night Ferry) | `en` | `1 / 1` | Long: `long2d`, `robbi2d`, `parallax-doc`; Short: `cartoon3d`, `zach3d`, `stick2d` | Deep sea, oceanography, maritime geography, documentary tone. Fact-verified. NO conspiracies, hoaxes, graphic remains, partisan framing, fake footage. |
| `learning_cz` (Ambryho Projekt) | `cs` | `10 / 1` | Long: `explainer-board`, `robbi2d`, `anything2explainer`; Short: `stick2d`, `onetake` | Czech university (VŠ / Bc.) and Maturita exam prep. Calm tutor tone. NO "ambis" anywhere, NO "tahak", "podvadeni", "hotove odpovedi", clickbait. |

---

## 3. Non-Negotiable Cinematography, Acting & Audio Laws

### Narrative & Pacing
- **No Slop Openers:** Never start with "In today's video", "Have you ever wondered", or "Let's delve into". Start on frame 0 with the physical paradox or concrete action.
- **Short Arc (25-45 s, <=60 s hard cap):** Hook paradox (0-3 s, object on screen within 2 s) -> Common belief -> "But..." pivot -> 2-3 escalating physical beats -> 1 dedicated mechanism beat (longest shot) -> Ironic payoff on the final words.
- **One Idea = One Shot = One Picture:** 10-14 setups for a 35 s Short; most 2-4 s, none under 0.8 s or over 6.5 s.
- **Sound-Off Test:** If you mute the audio, a viewer must still understand what happened in every shot from props, poses, light, and camera moves alone. Zero floating label-cards or metric-chips in narrative Shorts (only diegetic text on real in-scene props, never mirrored).

### Camera & Composition
- **Never Static:** Every shot moves via eased push (`1.00 -> 1.04..1.14`) or slow drift; pushes outnumber pulls 2:1. Start camera moves 2-6 frames *before* the anchor word.
- **Shot Size Alternation:** Never repeat the same shot size, transition, or layout on consecutive shots: `Hook MCU -> Wide -> Two-Shot -> Object Insert -> Reaction CU -> Payoff Wide`.
- **Safe Zones (9:16 `1080x1920`):**
  - Faces sit at `y = 576..864` (`30%..45%` height).
  - Key props stay inside `x = 100..980` and OUTSIDE the caption band (`y = 1250..1420`).
  - Captions sit at `y ~ 1345` (`~70%` height): 1-2 lowercase words, bold sans-serif (`Poppins`), white fill with thick `#111` outline/shadow, swapped on exact word onset.

### Acting & Physics
- **Anticipation -> Overshoot -> Settle:** Every action dips slightly opposite (`3-5` frames), hits past target (`backOut`), then settles with damped spring.
- **Alive on Holds:** Always run breathing (`sin(t * 2.1)`), deterministic blinks (`((t * 0.37 + seed * 0.31) % 1) < 0.035`), and 1 secondary motion (floating dust, waving banner, water ripples, steam, foliage).
- **Grounded Contact:** Feet rest on surfaces with contact shadows; walk phase strictly equals distance travelled (`no moonwalking`); props are held in hands or physically carried in—never popped out of thin air; zero limb-through-solid collisions.
- **Motivated Lighting:** One dominant light per scene, warm vs cool separation (`amber lamp` vs `deep night blue`). Shift colour temperature at the twist/pivot beat.

### Determinism & Audio Engineering
- **Pure Frame Function:** `renderFrame(f)` MUST produce byte-identical output regardless of seek order. Strictly FORBIDDEN: `Math.random()`, `Date.now()`, `new Date()`, `performance.now()`, `crypto.getRandomValues()`. Use deterministic hash PRNG `rng(seed)` and `frame / FPS`.
- **Audio Hierarchy:** Voice dominates (`-14 LUFS` integrated master, True Peak `<= -1.0 dBTP`). Music underscore sits at `-14 dB` (or `-6 dB` for `cartoon3d` `mix.py` style) below voice gated RMS and cuts/drops to low drone on the twist line.
- **SFX Placement:** Max ~8 SFX per 20 s; place in the micro-pause *after* the anchor word (`0-3` frames anticipation visually, audio hit after word peak), peak-capped below `0.7x` voice peak.
