# 31-Channel Viral Video Benchmarks & 6 Master Archetypes

> **Superseded by [`CHANNEL_BENCHMARKS_75.md`](CHANNEL_BENCHMARKS_75.md)** (75 audited channels, **11 Master Archetypes** across Tier A High-Velocity Shorts + Tier B Authentic Voice & Long-Form Essays, paired with [`AUTHENTICITY.md`](AUTHENTICITY.md)). Kept intact for backward compatibility with existing scripts and manifests.
>
> Live `yt-dlp` audit of all **31 reference channels** + frame/craft telemetry on 6 archetype leaders + distilled 19-channel CV study (`engines/claude-animator/references/viral-style.md` & `look-research.md`).

---

## 1. Live Audit: Top Viral Video per Channel (31/31 Audited)

| Handle | Archetype | Top Video Views | ID | Top Video Title |
|---|---|---:|---|---|
| `@RicksClips3000` | `ricks-toon` | 32,000,000 | `7xS87iActkU` | Why Perfect Railroads Don't Work |
| `@Timeless_Momentz` | `archival-edit` | 19,000,000 | `zlslOG99XNA` | Why They Put Tires on a Train |
| `@TheRealWhy-1` | `ricks-toon` | 14,000,000 | `KY7XFLpxBrI` | The Speed Camera That Paid Good Drivers. |
| `@YouChangeHistory` | `ricks-toon` | 12,000,000 | `NaNFrVI01EI` | Why He Built His Bridge Six Inches Too Short |
| `@fern-tv` | `fern-doc` | 11,000,000 | `WOOwVvYoq5I` | The Most Disgusting Influencer Campaign of 2026 (20:49) |
| `@Japanimationz` | `paint-2d` | 10,000,000 | `M-QQKqDd_0I` | Girls in Japan Confess Love With Erasers |
| `@zackdfilms` | `zack-cutaway` | 9,200,000 | `a2nLHF3vF0k` | Trapped In A Car With No Brakes |
| `@nykentertain` | `zack-cutaway` | 7,400,000 | `16s4FDUOGuI` | The Anti Paper Ball Shield |
| `@QuirkyShift` | `ricks-toon` | 6,800,000 | `QVpbVCyM9UA` | Why Fuel Trucks Aren't Empty Inside |
| `@HypotheticallyVid` | `ricks-toon` | 6,700,000 | `bXoft5dq05Q` | How a Fake "50% Off" Black Friday Tag Is Built |
| `@LowPolyShorts` | `lowpoly-story` | 5,400,000 | `9Wj47d-AoSk` | Jetpacks Are Real |
| `@zeckfelms` | `zack-cutaway` | 5,200,000 | `ZsFO81Q4mj8` | Airplane Mistakes Parents Should Know |
| `@segmentzero` | `fern-doc` | 4,300,000 | `t62JpTmUGNs` | Why Every Train Carries Sand |
| `@tony_animations` | `paint-2d` | 3,500,000 | `93B3VoNcrYs` | How To CRUSH Anyone At Tic Tac Toe |
| `@shirusekaii` | `zack-cutaway` | 3,500,000 | `27R5Ndf1dkQ` | Why Is This Chip Almost Impossible to Copy? |
| `@Lumiveils` | `ricks-toon` | 3,300,000 | `uFSJItGAT6o` | Who polishes their own gallows? |
| `@PigeonsClip` | `ricks-toon` | 2,500,000 | `xhrjOriAboo` | He Spilled Tea on Japan's Deadliest Samurai |
| `@ThePaintExplainer` | `paint-2d` | 2,400,000 | `yMwWSX_cvrc` | Most Guarded Places on Earth You Can't Visit (14:36) |
| `@herytstory` | `lowpoly-story` | 2,100,000 | `PEz1kXxio5s` | The Tattoo Said WHAT?! |
| `@ethers-3d` | `lowpoly-story` | 1,800,000 | `FS4v85n9_RM` | how to make a Nepa hut |
| `@hisytstory` | `lowpoly-story` | 1,600,000 | `MEqIbkVZPyY` | Our Seats Got Upgraded |
| `@SimplePaintOfficial` | `paint-2d` | 1,200,000 | `8A5pzfy88PM` | How to Survive Every Natural Disaster (15:00) |
| `@Celyxi` | `ricks-toon` | 482,000 | `YloSZHBveMM` | The Samurai Who Let a Stranger Spit on Him |
| `@That-StickmanExplains` | `paint-2d` | 379,000 | `wL3Fg5sBeK4` | Why the Best Mechanic in Town Went Broke |
| `@sky3dfilms` | `zack-cutaway` | 211,000 | `UE-5OCp3nZA` | The king was sure his crown was fake, but couldn't prove it. |
| `@StykAnimate` | `paint-2d` | 96,000 | `O2unQHzn7A4` | Why the 'average' review score is a lie |
| `@kubefilms24` | `lowpoly-story` | 60,000 | `2H-E2d3ARiA` | She Gave Birth in a KFC Parking Lot |
| `@Uncoveringwhy` | `zack-cutaway` | 49,000 | `T6y5pPLdkYU` | He Walked But Never Came Out |
| `@cubedimensions` | `lowpoly-story` | 32,000 | `VERmoLhGNPo` | All Of This World's Fish Lives In This One Hole.. |
| `@Revilclipps` | `ricks-toon` | 17,000 | `zn1VWNbRJv0` | Čáp, který přiletěl se šípem v krku (Czech) |
| `@RicoAnimations` | `paint-2d` | 1,800 | `y2DYqSFI3wA` | my pancake |

---

## 2. Measured Visual Craft Telemetry (Archetype Leaders)

Measured with `scripts/qa_check.py` on sampled `<480p` clips + `viral-style.md` 19-film CV study:

| Archetype | Leader Sampled | `contrast_std` | `edge_energy` | `saturation_mean` | `craft_score_10` | Signature Visual Driver |
|---|---|---:|---:|---:|---:|---|
| `ricks-toon` | `@RicksClips3000` (`7xS87iActkU`) | **54.45** | **9.17** | **126.82** | **7.5 / 10** | Warm-lit toon 3D sets + plum-ink 2x cel 2D cast (`40–66%` frame) + unlit number boards |
| `archival-edit` | `@Timeless_Momentz` (`zlslOG99XNA`) | 57.53 | 8.60 | 130.69 | 7.4 / 10 | Real footage + bold kinetic inserts (contrast reference) |
| `fern-doc` | `@segmentzero` (`t62JpTmUGNs`) | **60.70** | 8.06 | **63.61** | **7.0 / 10** | Noir dark slate shadows + teal/amber Fresnel rim light + evidence cards |
| `zack-cutaway` | `@zackdfilms` (`a2nLHF3vF0k`) | **65.36** | 5.44 | **67.06** | **6.6 / 10** | Glossy clearcoat 3D shells + dark studio cyclorama + glowing cutaway force arrows |
| `lowpoly-story` | `@hisytstory` (`MEqIbkVZPyY`) | 45.21 | 5.21 | 94.62 | 6.2 / 10 | Flat-shaded faceted low-poly humans/props (`flatShading: true`) + warm GI bounce |
| `paint-2d` | `@tony_animations` (`93B3VoNcrYs`) | 38.07 | 7.34 | **165.41** | 6.1 / 10 | High-saturation bold 2D shapes, rapid pose snaps, clean vector/paint strokes |

### Key Takeaways (Why Winners Beat Amateur 3D)
1. **High Contrast Separation (`contrast_std >= 50`, ideal `54–65`)**: Winners keep bright lit subjects/boards against deep cool or moody shadows (`ricks_day`, `zack_studio`, `fern_noir`). Flat washed-out scenes drop below `40`.
2. **Zero Snowman Primitives**: Never use smooth untextured `SphereGeometry` + `CylinderGeometry` stick-dolls. Use:
   - `studio.py` (Blender 5.3 + 92 kit props + 2D Pillow cast), OR
   - `engines/ultra-hybrid-shorts`, OR
   - `studio_engine.mjs` archetype builders: `makeRicksToonActor` (`ricks-toon`), `makeLowPolyCharacter` (`lowpoly-story`), `makeZackCutawayRig` (`zack-cutaway`), `makeFernMannequin` (`fern-doc`).
3. **Hero Fills 40–70% of Frame**: Close-ups (`35%`), macro prop/board inserts (`25%`), two-shots (`25%`), wide/top-down (`15%`). Distant tiny characters (`< 20%` frame) kill retention (`StykAnimate` / amateur renders).
4. **Unlit Diegetic Number Boards & Speech Bubbles**: Every odd number lives on a self-lit `makeDiegeticBoard3D` (`GALLONS 4,926`, `$80 -> $40`, `114°F`); every mocking quote gets a `makeSpeechBubble3D` (`<= 14 words`).
5. **Pacing & Captions**: Median shot `2.1 s` (`4.65` hard cuts / `5.7` view changes per `10 s`), `3.1–3.7 wps`, `98%` caption coverage at `y ~ 1345 px` (`70%` height, `1–2` words bold white + thick black outline, `--preset ricks-1word`).
