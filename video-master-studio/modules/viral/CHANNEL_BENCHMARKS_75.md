# 75-Channel Viral & Authenticity Benchmarks (11 Master Archetypes)

> **Supersedes `CHANNEL_BENCHMARKS_31.md`** (31 → **75 reference channels**, **6 → 11 Master Archetypes**).
> Pairs high-velocity retention engineering (`VIRAL.md`) with **authorial voice, rhythmic contrast, and visual-verbal counterpoint (`AUTHENTICITY.md`)** so videos never collapse into generic AI-factory slop.

---

## 1. The 11 Master Archetypes (Tier A Velocity + Tier B Authorial Craft)

| Tier | Archetype | Leader(s) | Format / Engine | Pace (`wps`) | Cut / Pause Style | Visual Signature |
|---|---|---|---|---|---|---|
| **A** | `ricks-toon` | `@RicksClips3000`, `@TheRealWhy-1`, `@YouChangeHistory`, `@QuirkyShift`, `@HypotheticallyVid`, `@Lumiveils`, `@PigeonsClip`, `@Celyxi`, `@Revilclipps` | Shorts 9:16 (`studio.py` / `ultra-hybrid-shorts`) | `3.5–4.1` | `~2.1 s` median shot; `4.65` cuts/`10 s` | Warm-lit toon 3D sets + 2x cel plum-ink 2D cast (`40–66%` frame) + unlit `makeDiegeticBoard3D` + `makeSpeechBubble3D` |
| **A** | `zack-cutaway` | `@zackdfilms`, `@nykentertain`, `@zeckfelms`, `@shirusekaii`, `@sky3dfilms`, `@Uncoveringwhy` | Shorts 9:16 (Blender 5.3 `bespoke_blender_lib.py`) | `3.5–4.0` | `1.8–2.5 s` cutaway reveals | Glossy clearcoat 3D shells + dark cyclorama + boolean cross-sections + glowing force arrows (`contrast ~65`) |
| **A** | `lowpoly-story` | `@LowPolyShorts`, `@herytstory`, `@ethers-3d`, `@hisytstory`, `@kubefilms24`, `@cubedimensions` | Shorts 9:16 (Blender 5.3 `mat_lowpoly_bevel`) | `3.4–3.9` | `2.0–2.8 s` story beats | Tactile beveled low-poly characters & dioramas + warm GI bounce |
| **A** | `fern-doc` | `@fern-tv`, `@segmentzero` | Shorts & Long (Blender `mat_fern_fresnel`) | `2.8–3.5` | Volumetric slow push + evidence slams | Noir dark slate shadows + teal/amber Fresnel rim light + volumetric god-rays (`contrast ~61`) |
| **A** | `paint-2d` | `@Japanimationz`, `@tony_animations`, `@ThePaintExplainer`, `@SimplePaintOfficial`, `@That-StickmanExplains`, `@StykAnimate`, `@RicoAnimations` | Shorts & Long (`stick2d` / `stickman-remotion` / Canvas2D) | `3.0–3.8` | Rapid pose snaps (`0.5–1.5 s`) | High-saturation (`sat ~165`) bold 2D silhouettes, clean strokes, `4–5 px` rim light on dark scenes |
| **A** | `archival-edit` | `@Timeless_Momentz`, `@Zenn`, `@Mack`, `@theblurb` | Shorts & Montage (`editing-ffmpeg`) | `3.3–3.9` | Beat-synced archival cuts | Real footage + bold kinetic inserts (`contrast ~58`) |
| **B** | `deadpan-stick` | `@samonellaacademy`, `@CasuallyExplained`, `@OverSimplified`, `@bluejayyt`, `@Dovahhatty`, `@Tapakapa`, `@sticklyexplains`, `@EverythingProfessor`, `@PaintGuy`, `@ZelvaStudios` | Long & Shorts (`stickman-remotion` / `codedraw` / `reachmora`) | `2.9–3.6` | **`0.35–0.80 s` comedic beat drops** before punchlines | Hand-drawn/minimalist characters on stark or warm ink-paper (`sat 6–41`), deadpan visual irony, exaggerated snap poses |
| **B** | `bespoke-vector-essay` | `@Kurzgesagt`, `@CGPGrey`, `@TEDEd`, `@AsapSCIENCE`, `@MinuteEarth`, `@MinutePhysics`, `@LifeNoggin`, `@TheInfographicsShow`, `@1MinuteAnimals`, `@MindfulThinks`, `@Factomer` (`@factomer1`) | Long & Shorts (`hyperframes` / `manim` / `remotion`) | `2.4–2.8` | Smooth `3–6 s` metaphor morphs + `0.3–0.5 s` logic pauses | Lineless rich gradients (`sat ~205`, `@Kurzgesagt`) OR crisp editorial diagrams (`@CGPGrey`) OR unique per-episode art direction (`@TEDEd`). **Guardrail:** avoid `@TheInfographicsShow` generic stock-vector flatness! |
| **B** | `tactical-map-history` | `@HistoriaCivilis`, `@ExtraHistory`, `@Knowledgia`, `@GeneralKnowledge`, `@GranKhelafa`, `@Kelevin` | Long & Shorts (`docukit` / `mapcast` / `manim`) | `2.3–2.7` | **`0.6–1.2 s` silent tactical holds** on arrow/unit moves | Dark/parchment battleground + bold colored unit blocks (`contrast ~53`, `sat ~78`), clean date cards, `<= 3` labels |
| **B** | `atmospheric-doc` | `@BrickImmortar`, `@Brew`, `@NORTH02`, `@ExtinctZoo`, `@CuriousArchive`, `@VoranStories`, `@UnsolvedOdyssey`, `@LyingPie` (`@The_Lying_Pie`), `@JubileeWhispers` | Long 15–80+ min (`codedraw` / Blender / `hyperframes`) | `2.2–2.6` | Unhurried `4–8 s` camera drift + quiet blueprint/log reveals | Moody slate/charcoal palette (`contrast ~53`, `sat ~52`), primary-source documents, radar/hull diagrams, zero hype adjectives |
| **B** | `uncanny-auteur` | `@Cool3DWorld`, `@HighBoii` (`@HighBoi`), `@someunfilteredguy`, `@Axen`, `@WhatGives` | Experimental 3D & Auteur Commentary | `2.6–3.6` | Subverted timing, deliberate anti-polish jump cuts | Unfiltered human voice (`@HighBoi`, `@someunfilteredguy`) OR intentionally surreal/uncanny 3D (`@Cool3DWorld`) that rejects corporate slickness |

---

## 2. Measured Visual & Cadence Telemetry (Archetype Leaders)

Measured with `yt-dlp` (subtitles + `<480p` sampled frames) and `scripts/qa_check.py`:

| Archetype | Sampled Leader (`video_id`) | Measured `wps` | `contrast_std` | `edge_energy` | `saturation_mean` | `craft_score_10` | Why It Feels Authentic |
|---|---|---:|---:|---:|---:|---:|---|
| `ricks-toon` | `@RicksClips3000` (`7xS87iActkU`) | `3.5–4.1` | `54.45` | `9.17` | `126.82` | `7.5 / 10` | Warm toon 3D depth + expressive 2D plum-ink acting + diegetic boards |
| `archival-edit` | `@Timeless_Momentz` (`zlslOG99XNA`) | `~3.6` | `57.53` | `8.60` | `130.69` | `7.4 / 10` | Archival grounding + kinetic visual clarification |
| `fern-doc` | `@segmentzero` (`t62JpTmUGNs`) | `~3.2` | `60.70` | `8.06` | `63.61` | `7.0 / 10` | Volumetric slate noir + Fresnel rim + evidence room framing |
| `zack-cutaway` | `@zackdfilms` (`a2nLHF3vF0k`) | `~3.7` | `65.36` | `5.44` | `67.06` | `6.6 / 10` | Glossy cutaway mechanics + clean dark studio separation |
| `lowpoly-story` | `@hisytstory` (`MEqIbkVZPyY`) | `~3.5` | `45.21` | `5.21` | `94.62` | `6.2 / 10` | Tactile faceted props + warm bounce |
| `paint-2d` | `@tony_animations` (`93B3VoNcrYs`) | `~3.4` | `38.07` | `7.34` | `165.41` | `6.1 / 10` | High-saturation bold silhouettes + fast pose snaps |
| `deadpan-stick` | `@samonellaacademy` (`XKRW1zgkCVc`) | **`3.54`** | **`63.05`** | `13.41` | **`6.02`** | `5.9 / 10` | Intentional stark ink-on-paper minimalism + deadpan timing & eccentric tangents |
| `deadpan-stick` (chronicle) | `@OverSimplified` (`zqllxbPWKNI`) | **`3.08`** | **`87.84`** | **`21.04`** | `41.01` | **`8.4 / 10`** | Crisp high-contrast ink separation + running gags + blunt historical parody |
| `tactical-map-history` | `@HistoriaCivilis` (`QtOXq9SwarQ`) | **`2.41`** | `52.55` | `14.76` | `77.68` | **`8.3 / 10`** | Minimalist colored unit squares + silent tactical reveals + measured pace |
| `atmospheric-doc` | `@BrickImmortar` (`yal0RZvzW-0`) | **`2.53`** | `53.34` | `11.90` | `51.75` | **`7.1 / 10`** | Calm primary-source tone + offshore/engineering blueprints + zero hype |
| `bespoke-vector-essay` | `@Kurzgesagt` (`ujkD4SxPKOI`) | **`2.57`** | `31.08` | `7.19` | **`204.75`** | `5.7 / 10` | Ultra-saturated lineless vector depth + visual metaphor engine (do NOT penalize low `edge_energy` on lineless vector!) |

> **Calibration Warning for `qa_check.py` / `align_script.py`:** Never enforce Shorts `3.5–4.1 wps` on `tactical-map-history` (`2.3–2.7 wps`), `bespoke-vector-essay` (`2.4–2.8 wps`), or `atmospheric-doc` (`2.2–2.6 wps`), and never reject `@Kurzgesagt`-style lineless vector or `@samonellaacademy`-style ink-on-paper minimalism purely for low `edge_energy` or low `saturation_mean`. Match thresholds to the chosen archetype!

---

## 3. Complete 75-Channel Reference Ledger

### Part A — Tier A: Original 31 High-Velocity Shorts & 3D Channels (`CHANNEL_BENCHMARKS_31.md`)

| # | Handle | Archetype | Sampled Top Views | Video ID | Top Sampled Title |
|---:|---|---|---:|---|---|
| 1 | `@RicksClips3000` | `ricks-toon` | 32,000,000 | `7xS87iActkU` | Why Perfect Railroads Don't Work |
| 2 | `@Timeless_Momentz` | `archival-edit` | 19,000,000 | `zlslOG99XNA` | Why They Put Tires on a Train |
| 3 | `@TheRealWhy-1` | `ricks-toon` | 14,000,000 | `KY7XFLpxBrI` | The Speed Camera That Paid Good Drivers. |
| 4 | `@YouChangeHistory` | `ricks-toon` | 12,000,000 | `NaNFrVI01EI` | Why He Built His Bridge Six Inches Too Short |
| 5 | `@fern-tv` | `fern-doc` | 11,000,000 | `WOOwVvYoq5I` | The Most Disgusting Influencer Campaign of 2026 (20:49) |
| 6 | `@Japanimationz` | `paint-2d` | 10,000,000 | `M-QQKqDd_0I` | Girls in Japan Confess Love With Erasers |
| 7 | `@zackdfilms` | `zack-cutaway` | 9,200,000 | `a2nLHF3vF0k` | Trapped In A Car With No Brakes |
| 8 | `@nykentertain` | `zack-cutaway` | 7,400,000 | `16s4FDUOGuI` | The Anti Paper Ball Shield |
| 9 | `@QuirkyShift` | `ricks-toon` | 6,800,000 | `QVpbVCyM9UA` | Why Fuel Trucks Aren't Empty Inside |
| 10 | `@HypotheticallyVid` | `ricks-toon` | 6,700,000 | `bXoft5dq05Q` | How a Fake "50% Off" Black Friday Tag Is Built |
| 11 | `@LowPolyShorts` | `lowpoly-story` | 5,400,000 | `9Wj47d-AoSk` | Jetpacks Are Real |
| 12 | `@zeckfelms` | `zack-cutaway` | 5,200,000 | `ZsFO81Q4mj8` | Airplane Mistakes Parents Should Know |
| 13 | `@segmentzero` | `fern-doc` | 4,300,000 | `t62JpTmUGNs` | Why Every Train Carries Sand |
| 14 | `@tony_animations` | `paint-2d` | 3,500,000 | `93B3VoNcrYs` | How To CRUSH Anyone At Tic Tac Toe |
| 15 | `@shirusekaii` | `zack-cutaway` | 3,500,000 | `27R5Ndf1dkQ` | Why Is This Chip Almost Impossible to Copy? |
| 16 | `@Lumiveils` | `ricks-toon` | 3,300,000 | `uFSJItGAT6o` | Who polishes their own gallows? |
| 17 | `@PigeonsClip` | `ricks-toon` | 2,500,000 | `xhrjOriAboo` | He Spilled Tea on Japan's Deadliest Samurai |
| 18 | `@ThePaintExplainer` | `paint-2d` | 2,400,000 | `yMwWSX_cvrc` | Most Guarded Places on Earth You Can't Visit (14:36) |
| 19 | `@herytstory` | `lowpoly-story` | 2,100,000 | `PEz1kXxio5s` | The Tattoo Said WHAT?! |
| 20 | `@ethers-3d` | `lowpoly-story` | 1,800,000 | `FS4v85n9_RM` | how to make a Nepa hut |
| 21 | `@hisytstory` | `lowpoly-story` | 1,600,000 | `MEqIbkVZPyY` | Our Seats Got Upgraded |
| 22 | `@SimplePaintOfficial` | `paint-2d` | 1,200,000 | `8A5pzfy88PM` | How to Survive Every Natural Disaster (15:00) |
| 23 | `@Celyxi` | `ricks-toon` | 482,000 | `YloSZHBveMM` | The Samurai Who Let a Stranger Spit on Him |
| 24 | `@That-StickmanExplains` | `paint-2d` | 379,000 | `wL3Fg5sBeK4` | Why the Best Mechanic in Town Went Broke |
| 25 | `@sky3dfilms` | `zack-cutaway` | 211,000 | `UE-5OCp3nZA` | The king was sure his crown was fake, but couldn't prove it. |
| 26 | `@StykAnimate` | `paint-2d` | 96,000 | `O2unQHzn7A4` | Why the 'average' review score is a lie |
| 27 | `@kubefilms24` | `lowpoly-story` | 60,000 | `2H-E2d3ARiA` | She Gave Birth in a KFC Parking Lot |
| 28 | `@Uncoveringwhy` | `zack-cutaway` | 49,000 | `T6y5pPLdkYU` | He Walked But Never Came Out |
| 29 | `@cubedimensions` | `lowpoly-story` | 32,000 | `VERmoLhGNPo` | All Of This World's Fish Lives In This One Hole.. |
| 30 | `@Revilclipps` | `ricks-toon` | 17,000 | `zn1VWNbRJv0` | Čáp, který přiletěl se šípem v krku (Czech) |
| 31 | `@RicoAnimations` | `paint-2d` | 1,800 | `y2DYqSFI3wA` | my pancake |

### Part B — Tier B & Expansion: 44 Audited Authenticity, Essay, Comedy & Doc Channels

*(Live `yt-dlp --flat-playlist --playlist-end 10` on `/videos` & `/shorts`; handles that redirected or returned empty in `yt-dlp` were verified via web/alias check and marked honestly below.)*

| # | Handle (Input / Resolved) | Archetype | Sampled Views | Sampled ID | Sampled Duration | Sampled Title / Audit Status |
|---:|---|---|---:|---|---:|---|
| 32 | `@OverSimplified` | `deadpan-stick` | 69,000,000 | `zqllxbPWKNI` | 1782 s | The Napoleonic Wars - OverSimplified (Part 1) |
| 33 | `@Kurzgesagt` | `bespoke-vector-essay` | 24,000,000 | `ujkD4SxPKOI` | 1304 s | AI Just Crossed the Terrifying Line - Now What? |
| 34 | `@Zenn` | `archival-edit` | 16,000,000 | `6EO5EaeJddw` | 31 s | Doritos® - Traders - Commercial |
| 35 | `@samonellaacademy` | `deadpan-stick` | 14,000,000 | `XKRW1zgkCVc` | 581 s | Where Animals' Scientific Names Come From |
| 36 | `@AsapSCIENCE` | `bespoke-vector-essay` | 8,600,000 | `cfT46UVhTfo` | 298 s | Nobody has EVER seen an El Niño like this |
| 37 | `@CasuallyExplained` | `deadpan-stick` | 4,100,000 | `kM9G8kLEBX0` | 587 s | Casually Explained: The Dunning-Kruger Effect |
| 38 | `@CGPGrey` | `bespoke-vector-essay` | 4,100,000 | `HSRmfNDk87s` | 1177 s | Runway Numbers Explained |
| 39 | `@TEDEd` | `bespoke-vector-essay` | 4,000,000 | `1IVlILdETAw` | 337 s | What happens if you accidentally eat moldy food? |
| 40 | `@someunfilteredguy` | `uncanny-auteur` | 3,900,000 | `WO5l2Siz8uU` | 434 s | Give Me 7 minutes and I'll Force You to Lock In Now |
| 41 | `@HistoriaCivilis` | `tactical-map-history` | 3,300,000 | `QtOXq9SwarQ` | 2806 s | The Congress of Vienna (Part 1) (1814) |
| 42 | `@MinuteEarth` | `bespoke-vector-essay` | 3,000,000 | `bvKKHRCCkfI` | 193 s | Why Are Some People Mosquito Magnets? |
| 43 | `@bluejayyt` | `deadpan-stick` | 2,900,000 | `TZ_QvJa7kHw` | 1061 s | I am not AI |
| 44 | `@ExtraHistory` | `tactical-map-history` | 2,700,000 | `fP2TFRFLUJo` | Short | Stonewall Remembrance Removed \| Recently Deleted History |
| 45 | `@CuriousArchive` | `atmospheric-doc` | 2,500,000 | `aNZQmA0SSGQ` | 1649 s | The Scariest Type of Cosmic Horror |
| 46 | `@Brew` | `atmospheric-doc` | 2,500,000 | `8-fMNYIVtyA` | 1413 s | The Serial Killer Who Bragged About His Murders on Reddit |
| 47 | `@BrickImmortar` | `atmospheric-doc` | 2,500,000 | `yal0RZvzW-0` | 5015 s | OFFSHORE NIGHTMARE: The Collapse of Texas Tower 4 |
| 48 | `@ExtinctZoo` | `atmospheric-doc` | 2,400,000 | `NF42pH3oXZw` | 1156 s | The Most Tragic Fossils Ever Discovered |
| 49 | `@NORTH02` | `atmospheric-doc` | 2,200,000 | `ttNB5QMOunk` | 3640 s | The Human Evolution Iceberg Explained |
| 50 | `@Dovahhatty` | `deadpan-stick` | 2,000,000 | `KSAdNFhWFdE` | 586 s | Israel: Unbiased History |
| 51 | `@MinutePhysics` | `bespoke-vector-essay` | 1,300,000 | `sYdXa_yp0fc` | 284 s | Strings Don't Vibrate The Way You Think |
| 52 | `@Knowledgia` | `tactical-map-history` | 1,300,000 | `iDKrVQZjBZg` | Short | Why did The Portuguese Empire Collapse? #map |
| 53 | `@HighBoii` (`@HighBoi`) | `uncanny-auteur` | 976,000 | `txhxxi9quX8` | 900 s | Project Power explained by an idiot |
| 54 | `@TheInfographicsShow` | `bespoke-vector-essay` | 875,000 | `IaXKgPdoZwQ` | 888 s | People are reporting Ozempic babies now... *(anti-slop boundary case)* |
| 55 | `@Cool3DWorld` | `uncanny-auteur` | 862,000 | `IpmksTYUmkM` | 102 s | Fridge |
| 56 | `@Tapakapa` | `deadpan-stick` | 346,000 | `OCFRC5h6COI` | Short | The Russian Anti-War Flag |
| 57 | `@EverythingProfessor` | `deadpan-stick` | 202,000 | `M378RpYDKqA` | 974 s | Simply Explaining Complex Questions EVERYONE Has |
| 58 | `@JubileeWhispers` | `atmospheric-doc` | 58,000 | `ozm0O_6l-gA` | 4330 s | ASMR My First Time EVER Playing Ocarina of Time *(calm audio-pacing ref)* |
| 59 | `@MindfulThinks` | `bespoke-vector-essay` | 53,000 | `DnfF_C8iHA4` | 286 s | The Psychological Design Built Into This Chicago Road |
| 60 | `@LifeNoggin` | `bespoke-vector-essay` | 36,000 | `QUZ6lcPyw0g` | Short | Why is Space Dark if The Sun is So Bright? |
| 61 | `@Factomer` (`@factomer1`) | `bespoke-vector-essay` | 2,100 | `cl7MkET0E3s` | 1194 s | 25 Hidden Design Details in Everyday Objects |
| 62 | `@ZelvaStudios` | `deadpan-stick` | 1,700 | `3KHAneN91XQ` | Short | Intensive Gesichtspflege hoch 100/10 |
| 63 | `@Mack` | `archival-edit` | 1,200 | `9YzX0fZ044o` | 554 s | myakkamudfest5.mpg |
| 64 | `@GranKhelafa` | `tactical-map-history` | 962 | `CwDUzxPq5OQ` | Short | WHO DYED HIS SHEEP PINK ? #animation |
| 65 | `@LyingPie` (`@The_Lying_Pie`) | `atmospheric-doc` | 144 | `SheoW36nsZw` | 73 s | Welcome to Lying Pie (myth-debunking essays) |
| 66 | `@GeneralKnowledge` | `tactical-map-history` | 119 | `KiCv1UPvV2k` | 324 s | Handle collision in `yt-dlp`; educational channel focuses on history/borders/maps |
| 67 | `@theblurb` | `archival-edit` | 32 | `IRiOC2VOsLU` | 103 s | Beating the Worst Level in Geometry Dash |
| 68 | `@sticklyexplains` | `deadpan-stick` | N/A | `zdWNBJ1CpZo` | 1288 s | Why Didn't Geese Become as Popular as Chickens? (`view_count` NA in flat-playlist) |
| 69 | `@PaintGuy` | `deadpan-stick` | — | — | — | Empty in `yt-dlp`; web-verified 2D-in-3D Animated History & meme shorts |
| 70 | `@Axen` | `uncanny-auteur` | — | — | — | Empty in `yt-dlp`; digital art / AI-assisted storytelling & evolution explainers |
| 71 | `@Kelevin` | `tactical-map-history` | — | — | — | Empty in `yt-dlp`; faceless documentary essays / historical lists & myth-busting |
| 72 | `@1MinuteAnimals` | `bespoke-vector-essay` | — | — | — | Empty in `yt-dlp`; fast-paced wildlife micro-explainers |
| 73 | `@VoranStories` | `atmospheric-doc` | — | — | — | HTTP 404 on handle in `yt-dlp`; mystery / creepy lore storytelling |
| 74 | `@UnsolvedOdyssey` | `atmospheric-doc` | — | — | — | HTTP 404 on handle in `yt-dlp`; calm unexplained mysteries & maritime disappearances |
| 75 | `@WhatGives` | `uncanny-auteur` | — | — | — | Empty in `yt-dlp`; short-form curiosity / conversational explainers |

---

## 4. How Agents Route Using This Matrix

1. **Pick 1 Archetype + 1 Authorial Persona (`AUTHENTICITY.md`):** Never build a "generic educational video." Pick e.g. `deadpan-stick` + *Deadpan Absurdist* (`@samonellaacademy`), `tactical-map-history` + *Sardonic Chronicler* (`@HistoriaCivilis` / `@OverSimplified`), or `atmospheric-doc` + *Calm Primary-Source Investigator* (`@BrickImmortar`).
2. **Match Pacing & Visual Gate to Archetype:**
   - **Tier A Shorts (`ricks-toon`, `zack-cutaway`, `lowpoly-story`, `fern-doc`, `paint-2d`, `archival-edit`)**: `3.5–4.1 wps`, cut/event every `2.0–3.5 s`, `contrast_std >= 50`, `hero = 40–70%`.
   - **Tier B Authorial / Long-Form (`deadpan-stick`, `bespoke-vector-essay`, `tactical-map-history`, `atmospheric-doc`, `uncanny-auteur`)**: `2.2–3.6 wps` depending on persona, deliberate silent beats (`0.35–1.2 s`) with subtle continuous camera drift, bespoke episode visual metaphor (`@TEDEd` / `@Kurzgesagt`), and mandatory **Visual-Verbal Counterpoint** (`AUTHENTICITY.md §3`).
3. **Avoid the Generic Trap:** Before approving G2 (`script_qa.md`) or G8 (`critic.md`), score the **5-Point Authenticity Gate (`>= 7/10`)**. If the draft could have been uploaded interchangeably by `@TheInfographicsShow` or a template Shorts farm, fail it and rewrite in the locked Voice Persona.
