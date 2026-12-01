---
name: claude-animator
description: "Use for making any animated video in code (stick-figure Shorts, toon-3D, bean-head cards, p5.brush watercolour, pixel, stop-motion, 2D long-form, GTA HUD motion graphics, Manim, Remotion, HyperFrames) over 115+ animation kits in ~/.claude/animator-lib and shipping finished MP4s to the noter2 bot with automated script/determinism lint, stills QA, gated-RMS mix, and F-D7/LUFS checks. Triggers - 'make a video/short/animation for <channel>', 'animate this yourself', 'stickman video', 'ship it to the bot'."
---

# claude-animator: Mega Code-Animation Studio -> noter2 Factory

End-to-end pipeline: **discover/pick style -> script -> `lint-script` -> `voice` (bot TTS + timings) -> code shots -> `lint-code` -> `stills --auto` contact sheet QA -> `mix` -> `render` -> `qa` -> `ship`**.
Every frame is deterministic code (HTML Canvas, SVG, Three.js, p5.brush, Remotion, HyperFrames, Manim, Python 2D). No generative video model is needed.

- **Master CLI & Module:** `python ~/.claude/skills/claude-animator/scripts/animator.py` (aliased `A` below).
- **Harvester & Indexer:** `python ~/.claude/skills/claude-animator/scripts/harvest.py`.
- **Kit Library:** `~/.claude/animator-lib/` (115+ unpacked kits) + `~/.claude/vendor/` (15+ core repos).
- **References:**
  - `references/engines.md`: all 18 registered runnable engines + 125+ kit categories.
  - `references/styles-atlas.md`: 12 visual master families, channel playbooks, cinematography/acting/audio laws.
  - `references/sources.md` & `references/index.json`: searchable full-text index of every `SKILL.md`, `STYLE.md`, and `_prompts/*.md`.
- **Agents:** `~/.claude/agents/claude-animator.md` (standalone director) and `~/.claude/agents/noter-sys-animator.md` (`noter` subsystem worker).
- **Bot Ingestion:** `production.ingest_external` (`A ship`).

---

## 1. Pick Channel, Format, Engine & Style

```bash
A engines                  # list all 18 runnable engines & readiness
A catalog                  # summary counts across kits, SKILL.md, STYLE.md, _prompts
A search "stickman"        # search 125+ kits, skills, and styles for exact recipes
```

| Channel | Lang | Slots/day (L/S) | Recommended Short Engines | Recommended Long Engines | Forbidden Niche Terms (`RULE-001` / Doctrine) |
|---|---|---|---|---|---|
| `main` (GTA 6) | `en` | `2 / 8` | `stick2d`, `gta-hud`, `riks3d` | `gta-hud`, `anything2explainer`, `long2d` | `leak`, `spoiler`, `story ending`, `strip club`, `adult club`, `unverified` |
| `redline` (Cars) | `en` | `0 / 2` | `stick2d`, `zach3d`, `cartoon3d`, `onetake` | *None (0 slots)* | `street racing`, `illegal mod`, `crash gore`, `takeover`, `delete kit` |
| `infamous` (Anime) | `en` | `0 / 3` | `p5brush`, `stickman-director`, `riks3d` | *None (0 slots)* | `nsfw`, `hentai`, `ecchi`, `lewd`, `sexual`, `chapter leak`, `raw scans` |
| `social_cz` (Psych) | `cs` | `0 / 3` | `stick2d`, `whatif`, `stickman-director` | *None (0 slots)* | `manipulac`, `gaslight`, `pickup`, `diagnoz`, `zdravotni rad`, `temna psycholog` |
| `nightferry` (Sea) | `en` | `1 / 1` | `cartoon3d`, `zach3d`, `stick2d` | `long2d`, `robbi2d`, `anything2explainer` | `conspiracy`, `hoax`, `graphic remains`, `partisan`, `fake footage` |
| `learning_cz` (Edu) | `cs` | `10 / 1` | `stick2d`, `onetake` | `explainer-board`, `robbi2d`, `anything2explainer` | `hotove odpovedi`, `tahak`, `podvadeni`, `cheat`, `clickbait`, `ambis` |

Hard bot gates:
- **Short:** `<= 60.0 s` (aim `25-45 s`), `1080x1920`, spoken words `55-110` (`en`) or `45-90` (`cs`).
- **Long:** `>= 480.0 s`, `1920x1080`.
- **Master audio:** `-14.0 LUFS` (`[-18, -11]`), true peak `<= -1.0 dBTP`.
- **Clean frames:** zero black intervals (`>= 0.1 s`), zero frozen spans (`>= 0.4 s`), zero forbidden terms, non-duplicate script.

---

## 2. Script & Doctrine Gate (`lint-script`)

Formula (30-40 s Short):
1. **Hook (Sentence 1, 0-3 s):** Paradox or "what if" stated as concrete fact; key object appears on screen within 2 s. Never use "In today's video", "Let's delve", or "Have you ever wondered".
2. **Setup (1-2 lines):** Common belief or concrete scene.
3. **Pivot:** Turn on `"But..."` / `"Except..."`.
4. **Escalation & Mechanism:** 2-3 escalating physical beats + 1 longer beat showing *how* it works visually.
5. **Twist / Payoff:** Answers the hook; the twist lands on the final words.

Rules:
- One visual idea per sentence, 3-15 words (warn >18), contractions, **write multi-digit numbers as spoken words** (`"thirty four"`, not `"34"`).
- Verify historical/scientific claims against primary sources before writing; hedge hypotheses.
- Original cast and story only; no real living people, brand mascots, or copied creator shot-for-shot clones.
- Read live channel playbook first: `A bot strategy.get_active_playbook '{"channel_key":"<key>"}'`.

```bash
A new <slug> [--engine stick2d]             # scaffold reel in ~/.claude/animator-work/<slug>
# write script.json (JSON list of spoken sentences)
A lint-script <slug> <channel_key> [--format short|long]
```

---

## 3. Voice & Exact Word Timings (`voice`)

```bash
A voice <slug> <channel_key>
```
Calls `noter2` `tts.synthesize` (with `audio.compile_captions` fallback) -> `audio/vo.wav`, `audio/words_new.json`, `web/words.js`, and prints the sentence cue table with start/end seconds and frame numbers (`30 fps`).
- Anchor EVERY shot, camera move, action, and SFX to `audio/words_new.json` timestamps.
- Never re-time, stretch, or trim `vo.wav` afterwards. Local Whisper is forbidden.

---

## 4. Direct & Code Shots (`lint-code`)

Consult `references/styles-atlas.md` for safe zones and cinematography rules:
- **Sound-Off Test:** Characters, props, light, and camera act out every sentence literally. No floating label cards, title cards, meters, or HUD chips in narrative Shorts (only diegetic text on in-scene props, never mirrored).
- **Shot Rhythm (Short):** 10-14 setups, `2-4 s` typical (`0.8-6.5 s` bounds); longest shot = mechanism beat. Vary shot size every cut (`MCU -> Wide -> Two-Shot -> Insert -> Reaction CU -> Payoff Wide`).
- **Camera Always Alive:** Slow eased push (`1.00 -> 1.04..1.14`) or drift on every shot; pushes outnumber pulls `2:1`; camera moves start `2-6` frames *before* their word. Impact shake decays in `0.5 s`. Long-form uses calmer `3-6 s` holds without whips.
- **Acting & Physics:** Anticipation -> `backOut` overshoot -> damped settle; continuous breathing, deterministic blinks, and 1 ambient secondary motion; walk phase strictly matched to ground distance; contact shadows under feet/props; zero limb-through-solid collisions.
- **9:16 Safe Zones (`1080x1920`):** Faces at `y 576..864` (`30-45%`), key props in `x 100..980` and outside the caption band (`y 1250..1420`), captions at `y ~ 1345` (`1-2` lowercase words swapped on word onset).
- **Determinism:** Pure function of frame number (`renderFrame(f)`). Never use `Math.random()`, `Date.now()`, `new Date()`, `performance.now()`, or `crypto.getRandomValues()`.

```bash
A lint-code <slug>         # checks determinism bans, shot timings, voiceover sync & transitions
```

---

## 5. Stills Contact Sheet QA (`stills --auto`)

```bash
A stills <slug> --auto     # renders shot starts/midpoints/end + builds stills/contact_sheet.jpg
```
Inspect `stills/contact_sheet.jpg` (and individual `stills/s_*.jpg` if needed) via `read_file` BEFORE full render. Fix any:
- face obscured by captions (`y 1250..1420`),
- floating prop or foot sliding,
- limb clipping through furniture/vehicle,
- empty frame, mirrored diegetic text, or shot unreadable with sound muted.

---

## 6. Audio Mix, Render & Automated Technical QA (`mix`, `render`, `qa`)

- Music underscore sits at `-14 dB` (or `-6 dB` for `cartoon3d`) under voice gated RMS and cuts/drops to low drone at the twist.
- Max ~8 SFX per `20 s`, placed in micro-pauses *after* the anchor word, peaks capped at `<= 0.7x` voice peak.

```bash
A mix <slug> [--music-db -14] [--sfx-db -6]    # run audio.py or gated-RMS FFmpeg stem mix
A render <slug> [--format short|long]          # lint-code -> mix -> render -> mux -14 LUFS -> qa
A qa <slug> [--format short|long]              # ffprobe + blackdetect + freezedetect + ebur128 + qa_sheet.jpg
```
Open `<slug>/qa_sheet.jpg` (`1 fps` contact sheet) and confirm `qa` returned `"status": "PASS"`.

---

## 7. Ship to noter2 (`ship`)

```bash
A ship <slug> <channel_key> --title "..." --description "..." [--format short|long] [--channel-id UC...]
```
Runs `qa`, then invokes `production.ingest_external` (`-14 LUFS` master, `F-D7` media QC, `F-I7` pre-clearance, SEO packaging, `queue.enqueue_episode`).
- `READY_FOR_REVIEW`: queued cleanly for normal bot scheduling/approval/upload (`queue.list`, `schedule.claim_slot`, `approval.request`, `queue.publish_next`).
- Never self-approve, never skip pre-clearance, never invoke uploaders directly.
- If `BLOCKED_*`, inspect `media_qc_failures` or `preclearance_detail` in the job's `manifest.json`, fix the reel, re-render, and re-ship.

## Limits & Hard Bans
- Blocked: heavy local AI servers (Ollama, Pinokio, ComfyUI, `llama-server`, `whisper-server`) and paid generator APIs (`elevenlabs`, `seedream`, `atlascloud`, `higgsfield`). Voice/captions ALWAYS use `A voice` (or local Kokoro TTS already wired in `noter2`); image generation if ever needed ALWAYS uses `noter2` `flow.*` / `gemini_app.*`.
- Agent cannot listen to audio directly: levels are enforced mathematically via gated-RMS + `ebur128`; user ears are final.
