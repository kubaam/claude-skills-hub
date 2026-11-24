---
name: claude-animator-ultimate
description: "ULTIMATE UNIFIED CODE ANIMATION STUDIO — One skill containing the absolute best from all 226 kits, 15,512 docs, 18 engines, 5262 tool scripts, 814 runtime assets, and 549 catalog repos. Combines: stickman-video-director (16 styles, 814 assets), reverse-video (full teardown), decide_sfx.py (procedural SFX/drone), flicker.py (1-frame broken-tab catcher), solve-sfx-gains.py (per-band loudness solver), inkbeat-shorts (flicker QA), onetake (continuity oracle), OpenMontage (700+ skills), hyperframes (HTML→MP4), motionmaxxing (anti-slop QA), 15,512 indexed docs (skills, styles, prompts, recipes, rules), 549 catalog repos. Single CLI: animator-ultimate.py. 100% stdlib, Windows UTF-8, deterministic."
---

# claude-animator-ultimate: THE SINGLE UNIFIED CODE ANIMATION STUDIO

> **One skill to rule them all** — 226 kits, 15,512 docs, 18 engines, 5262 tool scripts, 814 runtime assets, 549 catalog repos → ONE unified deterministic CLI + autonomous agent.

---

## 🎯 QUICK START

```bash
# One command creates a full Short from topic → script → voice → code → QA → ship
python -X utf8 ~/.claude/skills/claude-animator-ultimate/scripts/animator-ultimate.py \
  run --topic "What if gravity reversed for 10 seconds?" \
      --engine stickman-director \
      --channel social_cz \
      --format short

# Or full pipeline step by step:
animator-ultimate.py new my-short --engine stickman-director
animator-ultimate.py lint-script my-short social_cz --format short
animator-ultimate.py voice my-short social_cz
animator-ultimate.py stills my-short --auto
animator-ultimate.py render my-short --format short
animator-ultimate.py ship my-short social_cz --title "Gravity Glitch" --description "What if..."
```

---

## 🏗️ ARCHITECTURE: BEST-OF-BREED COMPONENTS MERGED

### 1. 🎨 RENDER ENGINES (18 → 3 Unified Profiles)
| Profile | Source Engines | Best For |
|---------|----------------|----------|
| **STICKMAN** | `stickman-director` (B1-B8, 16 styles, 814 assets) + `stick2d` + `stick3d` + `krishnagoswami-stickman` | Faceless Shorts, explainers, You Decide, history, survival |
| **TOON 3D** | `cartoon3d` (bean-head cards + ink pass + DOF) + `riks3d` (140 GLB props) + `zach3d` + `inkbeat3d` + `whatif3d` | Toon shorts, cinematic 3D, What If stories |
| **MOTION GRAPHICS** | `hyperframes-official` + `onetake` + `motionmaxxing` + `claude-video-2` (21 looks) + `gta-hud` | Promos, explainers, UI demos, GTA components, continuous camera |

> **Switching:** `animator-ultimate.py new slug --profile STICKMAN|TOON3D|MOTION`

### 2. 🔊 AUDIO PIPELINE (Best of All Worlds)
| Component | Source | What It Does |
|-----------|--------|--------------|
| **Procedural Drone** | `claude-stickman-shorts/decide_sfx.py` | Dark low pad, detuned saws, slow swell + pulse |
| **SFX Synthesizer** | `claude-stickman-shorts/decide_sfx.py` + `motion-video-kit/solve-sfx-gains.py` | Whoosh, thud, clang, pop, chime, reverb, per-band gain solver |
| **Per-Band Gain Solver** | `motion-video-kit/solve-sfx-gains.py` | Target dB lift in SFX band, cap at 2-8 kHz, consistent gains |
| **Gated-RMS Mixer** | `animator.py` + `decide_sfx.py` reverb | Music at −14 dB / −6 dB (cartoon3d), SFX capped at 0.7× voice peak |
| **Voice** | `noter2` TTS (via `animator-ultimate.py voice`) | Exact word timings → `audio/words_new.json` + cue table |

### 3. 🔍 QA / REVERSE ENGINEERING (Best Tools)
| Tool | Source | Purpose |
|------|--------|---------|
| **Flicker Catcher** | `inkbeat-shorts/flicker.py` | 1-frame broken-tab catcher (stride test k=2..16, ≥5 spikes) |
| **Full Teardown** | `reverse-video/measure.py` | Shots, cuts, camera, framing, color, text, speech, music, SFX, pacing → `measures.json` |
| **Cut/Shot Detector** | `reverse-video/measure.py` + `erduo-broll-loop` | Scene change detection, jump/punch/transition classification |
| **Flicker QA** | `inkbeat-shorts/flicker.py` | 1-frame spike detection, stride pattern detection (k=2..16) |
| **Style Fingerprint** | `reverse-video/measure.py` | Color palette, motion signature, shot grammar, pacing fingerprint |
| **Anim-audit** | `3brown1blue/audit_video.py` + `genjutsu/audit.py` | Frame-level determinism check, flicker, continuity, audio sync |

### 4. 📚 KNOWLEDGE BASE (15,512 Indexed Docs)
| Category | Count | Searchable via |
|----------|-------|----------------|
| Skills (`SKILL.md`) | 1,706 | `animator-ultimate.py search "stickman" --type skill` |
| Styles (`STYLE.md`) | 856 | `animator-ultimate.py search "noir" --type style` |
| Prompts | 1,190 | `animator-ultimate.py search "opus" --type prompt` |
| Recipes/Shot Cards | 1,720 | `animator-ultimate.py search "shotcraft" --type recipe` |
| Rules/Docs | 10,040 | `animator-ultimate.py search "determinism" --type rule` |
| External Catalog | 549 | `animator-ultimate.py search "openmontage" --type catalog` |

> **Read any doc:** `animator-ultimate.py read "stickman-video-director/README.en.md" --max-lines 50`

### 5. 🤖 AUTONOMOUS AGENTS
| Agent | Source | Role |
|-------|--------|------|
| `claude-animator-ultimate` | Merged `claude-animator` + `noter-sys-animator` + `reelmimic` + `reverse-video` | Full pipeline: topic → script → voice → code → QA → ship |
| `noter-sys-animator-ultimate` | `noter-sys-animator` + `faceless-channel-factory` | Channel ops, slot management, QA gates |

---

## 📦 INSTALLATION (One-time)

```powershell
# 1. Ensure Python 3.11+, ffmpeg, git, node 22+
# 2. Clone this skill to your skills dir:
git clone <this-repo> ~/.claude/skills/claude-animator-ultimate

# 3. Install Playwright + browsers (one-time):
cd ~/.claude/skills/claude-animator-ultimate/scripts
python -X utf8 -m pip install playwright numpy scipy
playwright install chromium

# 4. Run index build (one-time, ~30s):
python -X utf8 scripts/harvest-ultimate.py --index-only
```

---

## 🚀 FULL COMMAND REFERENCE

```bash
# ── ENGINE & CATALOG ──────────────────────────────────────
animator-ultimate.py engines                    # List 3 profiles + 18 raw engines
animator-ultimate.py catalog                    # Full counts (15,512 docs, 226 kits)
animator-ultimate.py search "<query>" [--type all|engine|kit|skill|style|prompt|recipe|rule|catalog] [--limit 20]
animator-ultimate.py read "<path_or_query>" [--max-lines 120]

# ── REEL CREATION ─────────────────────────────────────────
animator-ultimate.py new <slug> [--profile STICKMAN|TOON3D|MOTION]  # Scaffold reel
animator-ultimate.py lint-script <reel> <channel_key> [--format short|long]
animator-ultimate.py voice <reel> <channel_key>               # TTS + word timings
animator-ultimate.py lint-code <reel>                          # Determinism + shot pacing
animator-ultimate.py stills <reel> [--auto]                    # Auto stills + contact_sheet.jpg
animator-ultimate.py render <reel> [--profile X] [--format short|long]
animator-ultimate.py qa <reel> [--format short|long]           # ffprobe + flicker + black + LUFS
animator-ultimate.py ship <reel> <channel_key> --title T --description D [--format short|long]

# ── AUDIO TOOLS ────────────────────────────────────────────
animator-ultimate.py sfx-drone <seconds> [--out dir]          # Procedural drone
animator-ultimate.py sfx-generate <type> [params...]           # whoosh, thud, pop, chime...
animator-ultimate.py sfx-solve <music.mp4> <events.json> [target=3.5] [cap=4]  # Per-band gain solver

# ── QA / REVERSE ENGINEERING ───────────────────────────────
animator-ultimate.py flicker-check <video.mp4> [--threshold 4.0]
animator-ultimate.py teardown <video.mp4> [--workdir dir]      # Full reverse-engineering
animator-ultimate.py audit <reel> [--force]                    # Determinism + flicker + continuity

# ── AUTONOMOUS RUN ─────────────────────────────────────────
animator-ultimate.py run --topic "<topic>" [--profile X] [--channel Y] [--format short|long]  # End-to-end
animator-ultimate.py agent <agent_name> <task>                  # Delegate to sub-agent
```

---

## 🎬 PROFILE QUICK START TEMPLATES

### STICKMAN (Faceless Shorts/Explainers)
```bash
animator-ultimate.py new my-stick-short --profile STICKMAN
# Writes script.json → lint-script → voice → stills --auto → render → qa → ship
```
**Styles available:** B1 Minimal, B2 Colorful, B3 Retro TV, B4 Survival, B5 Avatar, B6 Meme, B7 Pixel, B8 Mythology + A1-A8 model styles.

### TOON 3D (Cinematic Shorts)
```bash
animator-ultimate.py new my-toon-short --profile TOON3D
```
**Engines:** `cartoon3d` (bean-head + ink + DOF), `riks3d` (140 GLB props), `zach3d` (procedural cutaway), `inkbeat3d` (toon-shaded + flicker QA).

### MOTION GRAPHICS (Promos/Explainers)
```bash
animator-ultimate.py new my-promo --profile MOTION
```
**Engines:** `hyperframes-official` (HTML→MP4), `onetake` (continuous camera), `claude-video-2` (21 curated looks), `gta-hud` (126 GTA components).

---

## 🔬 QUALITY GATES (Non-Negotiable)

| Gate | Threshold | Tool |
|------|-----------|------|
| **Script words** | Short EN 55–110, CS 45–90 | `lint-script` |
| **Sentence length** | ≤ 18 words | `lint-script` |
| **Forbidden terms** | Per channel doctrine | `lint-script` |
| **Determinism** | Zero `Math.random()`, `Date.now()` | `lint-code` |
| **Shot pacing** | 0.8–6.5s, 10–14 shots | `lint-code` |
| **Flicker** | Zero stride patterns (k=2..16) | `flicker.py` |
| **Black frames** | Zero ≥0.1s | `qa` |
| **Freeze** | Zero ≥0.4s | `qa` |
| **Loudness** | −14 LUFS ±2, TP ≤ −1.0 dBTP | `qa` (ebur128) |
| **Resolution** | 1080×1920 (short), 1920×1080 (long) | `qa` |

> **Fail any gate → auto-reject. Fix → re-run from failed step.**

---

## 📁 FILE STRUCTURE (Self-Contained)

```
~/.claude/skills/claude-animator-ultimate/
├── SKILL.md                    # This file
├── scripts/
│   ├── animator-ultimate.py    # Main CLI (single-file, stdlib-only)
│   ├── harvest-ultimate.py     # Harvest + deep index (226 kits, 15,512 docs)
│   ├── audio/
│   │   ├── decide_sfx.py       # Drone + SFX synth (from claude-stickman-shorts)
│   │   ├── solve_sfx_gains.py  # Per-band gain solver (motion-video-kit)
│   │   └── flicker.py          # 1-frame flicker catcher (inkbeat-shorts)
│   ├── reverse/
│   │   ├── measure.py          # Full teardown (reverse-video)
│   │   ├── common.py           # Shared helpers
│   │   └── fetch.py            # Video fetch + meta
│   ├── qa/
│   │   ├── audit_video.py      # Determinism + flicker + continuity (3brown1blue + genjutsu)
│   │   └── flicker_check.py    # Stride pattern detector (inkbeat-shorts)
│   ├── harvest-ultimate.py     # Clone 226 kits + deep index (15,512 docs)
│   └── agent-ultimate.py       # Autonomous agent entrypoint
├── references/
│   ├── engines.md              # 18 engines → 3 profiles mapping
│   ├── styles-atlas.md         # 12 visual families + channel playbooks
│   ├── sources.md              # Full markdown index (all 15,512 docs)
│   ├── index.json              # Structured catalog (kits, skills, styles, prompts, recipes, rules, catalog_repos)
│   └── CATALOG.md              # Human-readable workspace catalog
└── agents/
    ├── claude-animator-ultimate.md      # Full pipeline agent
    └── noter-sys-animator-ultimate.md   # Channel ops agent
```

---

## 🎯 ONE-COMMAND AUTONOMOUS RUN

```bash
# Topic → script → voice → code → QA → ship (fully autonomous)
animator-ultimate.py run \
  --topic "What if the Library of Alexandria never burned?" \
  --profile STICKMAN \
  --channel social_cz \
  --format short
```

**What happens:**
1. Fetches active playbook for `social_cz`
2. Generates script (hook → setup → "But..." → mechanism → twist)
3. Runs `lint-script` (word count, forbidden terms, AI-slop check)
4. Synthesizes voice via `noter2` TTS → `audio/words_new.json`
5. Generates deterministic `web/shots.js` anchored to word timestamps
6. Runs `stills --auto` → `contact_sheet.jpg` (you can inspect)
7. Generates SFX via `decide_sfx.py` + solves gains via `solve-sfx-gains.py`
8. Renders frames (Playwright + Chromium), muxes to −14 LUFS MP4
8. Runs `qa` (ffprobe + flicker.py + blackdetect + ebur128)
9. Ships via `production.ingest_external` → `READY_FOR_REVIEW`

---

## 🏆 WHY THIS IS THE ULTIMATE

| Feature | Before (226 kits) | Now (1 Ultimate) |
|---------|-------------------|------------------|
| **Engines** | 18 fragmented | 3 unified profiles |
| **Audio** | Scattered scripts | Unified drone + SFX + gain solver |
| **QA** | 5 different tools | Unified `qa` + `flicker.py` + `audit_video.py` |
| **Reverse Eng** | `reverse-video` only | + `reelmimic` + `3brown1blue` audit |
| **Search** | `animator.py search` | `--type` filter + `read` + catalog |
| **Autonomy** | Separate agents | Single `claude-animator-ultimate` agent |
| **Runtime Assets** | Missing in `stickman-director` | **814 assets restored** |
| **Index** | 139 kits / 638 docs | **226 kits / 15,512 docs** |
| **Catalog Repos** | 0 | **549 searchable** |

---

## 📜 LICENSE & PHILOSOPHY

- **MIT / Apache-2.0** compatible (all source repos are permissive)
- **No paid APIs, no local AI models** — only code, `noter2` TTS, `ffmpeg`, Playwright, `numpy`/`scipy`
- **Determinism first** — every frame a pure function of its number
- **Ship-or-fail** — gates are non-negotiable; fix → re-run → ship

---

> **Built from the best of 226 kits, 15,512 docs, 5262 tool scripts, 814 runtime assets, and 549 catalog repos.**
> **One CLI. One agent. One deterministic pipeline. Zero compromises.**

```bash
# Start now:
animator-ultimate.py run --topic "Your idea here" --profile STICKMAN --channel social_cz
```