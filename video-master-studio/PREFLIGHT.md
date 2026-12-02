# PREFLIGHT.md — Always-Good-Results Checklist

> Run every section relevant to your current stage. Every item is **binary**: it either meets the stated PASS criterion or it FAILS — there is no "mostly".
> Each item names its **→ Fix** (the remediation) and the gate it belongs to (G1-G8, SKILL.md §10). A stage is complete only when every item is PASS and logged in `gate_log.md` as `<gate>: PASS (<measured value>)`.
> Never declare anything done based on intent — only on evidence (a script's `PASS` line, a measured number, a reviewed still).

## Contents
- Stage 1: Idea Pre-Flight (G1, before scripting)
- Stage 2: Script Pre-Flight (G2, before animation/rendering)
- Stage 3: Visual Pre-Flight (G3 + G4, before full render)
- Stage 4: Audio Pre-Flight (G5, before captions/QA)
- Stage 5: Final Export Pre-Flight (G6 + G7 + G8, before upload)
- Self-Correction Rules & Retry Budget
- Emergency Fixes

**Command quick reference** (all print a final `<NAME>: PASS|FAIL` line):
```bash
python scripts/align_script.py input/vo.wav input/script.txt --out-dir work --format short          # G2
python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg                                 # G4
python scripts/audio_studio.py mix --voice input/vo.wav --music input/bed.mp3 --mode short \
  --out-wav work/master.wav --video-in work/video_muted.mp4 --video-out work/final_nocap.mp4            # G5
python scripts/captions_burn.py work/words.json --video-in work/final_nocap.mp4 --video-out out/final.mp4
python scripts/qa_check.py out/final.mp4 --platform shorts --expected-fps 30 --sheet out/qa_sheet.png  # G6
python scripts/viral_check.py out/final.mp4 --platform shorts --words work/words.json --out out/viral_report.json --verbose  # G7
```
Replace `shorts` with `tiktok`, `reels` or `youtube` (add `--format long` to viral_check for long-form).

---

## Stage 1: Idea Pre-Flight (G1 — before scripting)

### 1A: Viral Viability
- [ ] **Viral Score ≥ 12/20 and no signal = 0** (SKILL.md §16.1, written to `viral_score.json`)
  - Paradox ___/4 · Emotion ___/4 · Identity ___/4 · Punchline ___/4 · Rewatch ___/4 · **Total ___/20**
  - **→ Fix:** raise the `weakest_signal` (add a paradox fact, a named victim/stakes, a niche identity detail, a quotable line, or a frame-1 hidden detail) and re-score. 3 failed re-scores → change the angle or drop the idea.
- [ ] **Different-angle check**: top 5 existing videos reviewed; ≥ 30 % of surface elements (setting, cast, props, hook fact) differ — listed in `bible.md`.
  - **→ Fix:** swap the setting or cast and lead with a different fact until ≥ 30 % differ.
- [ ] **Platform fit**: format matches the platform table — Paradox / Hidden physics → Shorts/TikTok; Tutorial / Process → long-form; Rules / Horror → Shorts ≤ 58 s; What-If → Shorts ≤ 35 s or long-form 7-10 min.
  - **→ Fix:** change the target platform or re-cut the format before scripting.

### 1B: Fact Groundwork
- [ ] **Hook fact verified** from a primary source (paper, official doc, archive) — URL in the Fact Ledger.
  - **→ Fix:** find the primary source or replace the hook fact; never hook on an unverified number.
- [ ] **≥ 3 claims tagged** `verified` / `inferred` / `conceptual` in the Fact Ledger.
  - **→ Fix:** tag them now; downgrade unsourced claims to `inferred` with qualified wording.
- [ ] **0 invented statistics**: every number has a source or is labelled `conceptual`.
  - **→ Fix:** delete or source the number.
- [ ] **Two-source fact check** (for historical/educational/what-if scripts): every factual claim confirmed by ≥ 2 independent sources (enforced automatically by `studio.py auto`).
  - **→ Fix:** verify on a second source or drop the claim.

---

## Stage 2: Script Pre-Flight (G2 — before any animation/rendering)

### 2A: Hook Quality
- [ ] **Stranger Test = APPROVE**: a cold reader (or the director in "cold stranger" mode) can state the topic and the open question after the first sentence. VERDICT logged in `script_qa.md`.
  - **→ Fix:** move the most surprising single fact into sentence 1, stripped of context (see Emergency: Hook).
- [ ] **1am Scroller Gate**: the first VISUAL is a mid-action scene or visual anomaly (not a fade-in, title card or speaker intro).
  - **→ Fix:** rewrite shot 1 in `shots.json` to start mid-action with a change by 0.3-0.5 s.
- [ ] **0 banned openers**: hook does not start with "Today we're going to…", "Have you ever wondered…", "In this video…", "Welcome back…", "In [year]…", "Did you know…", "What if…".
  - **→ Fix:** delete the opener; start on the claim or the anomaly.
- [ ] **Hook length**: first sentence ≤ 12 words and spoken in ≤ 3.0 s.
  - **→ Fix:** cut qualifiers until it fits.

### 2B: Pacing & Structure
- [ ] **`align_script.py` prints `ALIGN: PASS`** — pace inside the target band: Shorts **3.5-4.1 wps**, explainer **2.5-2.8 wps**, long-form / horror / finance **2.3-2.8 wps**; first word ≤ **0.30 s**; ≥ **6** words in the first 3 s (Shorts).
  - **→ Fix:** too slow → trim pauses to 0.15-0.28 s or re-record faster; too fast → cut words in `script.txt` (01). Never time-stretch VO beyond 1.05×.
- [ ] **Retention checkpoints C0-C5 scripted** (SKILL.md §16.2), each with a concrete beat: C0 0-0.5 s · C1 1.5-3 s · C2 8-12 s · C3 50 % · C4 80-90 % · C5 final 5-8 s.
  - **→ Fix:** add a tease/escalation line at every empty checkpoint.
- [ ] **Narrative interrupts `[PI]`**: ≥ 1 per 6-9 s (Shorts), 4-6 s (TikTok), 5-7 s (Reels), 15-25 s (long-form).
  - **→ Fix:** insert a stakes change, surprising number or reversal line in the longest gap.

### 2C: Viral Engineering in Script
- [ ] **Exactly 1 share trigger** (SKILL.md §16.4) with type + script line recorded in `bible.md`.
  - **→ Fix:** condense the strongest insight into one quotable sentence and mark it.
- [ ] **Re-watch loop**: frame-1 hidden detail + end frame that echoes frame 1 (Shorts/TikTok/Reels).
  - **→ Fix:** plant the payoff prop in shot 1 and script the final shot with the same composition.
- [ ] **1 comment trigger** at the end (binary / blank-fill / verifiable detail / personal / prediction); 0 empty CTAs.
  - **→ Fix:** replace "like and subscribe" with one comment-trigger line.

### 2D: Language Quality
- [ ] **0 AI-slop words**: "delve", "landscape", "game-changer", "fascinating", "incredible", "journey", "unpack", "it's worth noting", "at the end of the day", "tapestry".
  - **→ Fix:** rewrite each sentence with a concrete object or measured number.
- [ ] **Anti-Slop copy gate** (`modules/writing-video` `humanizer`): 8th-grade clarity, active voice, concrete numbers (`$14,280` not `"over $10k"`), zero "unleash/robust/leverage/synergy".
  - **→ Fix:** run the `humanizer` pass on `input/script.txt`.
- [ ] **Numbers ≥ 10 written as words** for TTS ("thirty-nine"), years excepted.
  - **→ Fix:** spell them out in `script.txt` (keep digits in captions if desired).
- [ ] **0 empty intensifiers** ("very", "really", "so", "super").
  - **→ Fix:** replace with a specific detail or delete.
- [ ] **Present tense** throughout Shorts narration.
  - **→ Fix:** convert past-tense narration lines.

### 2E: Authenticity & Anti-Generic Gate (`modules/viral/AUTHENTICITY.md`)
- [ ] **Authorial Voice Persona locked** in `bible.md` (1 of the 6 Personas — never anonymous neutral wiki prose).
  - **→ Fix:** pick a Persona in `AUTHENTICITY.md §2` and rewrite flat lines in that voice.
- [ ] **5-Point Authenticity Score ≥ 7/10** (Voice ___/2 · Specificity ___/2 · Counterpoint ___/2 · Rhythm ___/2 · Visual Signature ___/2).
  - **→ Fix:** raise any 0–1 dimension using `AUTHENTICITY.md §5` remediation rules before animating.
- [ ] **Visual-Verbal Counterpoint planned**: ≥ 2 shots add visual irony, spatial subtext, or a bespoke episode motif instead of literally drawing spoken nouns 1:1.
  - **→ Fix:** replace 2 literal noun shots in `shots.json` with counterpoint framing or unmentioned background detail.
- [ ] **Rhythmic contrast & zero template cloning**: intentional `0.35–1.2 s` beat pauses on key turns; zero recycled `"You see,"` mad-libs across consecutive videos.
  - **→ Fix:** insert beat pauses and vary opening mechanics.

---

## Stage 3: Visual Pre-Flight (G3 + G4 — before full render)

### 3A: Code, Spec & Literal Staging (G2.5 + G3)
- [ ] **`scene_fidelity_gate.py` prints `SCENE FIDELITY: PASS`** (`--manifest ... --scene-dir ...` or `--shots ... --script ... --src-dir ...`) — verifies cut density, `>= 3` bespoke props/scene, required multi-person casts, living motion, and spoken numbers on diegetic boards.
  - **→ Fix:** apply every `-> FIX:` line reported by `scene_fidelity_gate.py` before rendering a single frame.
- [ ] **0 non-deterministic APIs** in render code: `grep -nE "Math.random|Date.now|performance.now|requestAnimationFrame|setTimeout" <src>` returns nothing (seeded `mulberry32` allowed).
  - **→ Fix:** replace with frame-keyed seeded randomness and `t = f / fps`.
- [ ] **Deterministic re-render**: 3 sampled frames rendered twice are md5-identical.
  - **→ Fix:** remove stateful accumulation (`pos += vel`) → closed-form `f(t)`.
- [ ] **Duration lock**: `shots[-1].end` = VO duration (last word end + 0.3-0.8 s) ± 0.5 s.
  - **→ Fix:** re-snap `shots.json` to `work/words.json`.
- [ ] **No shot / static hold > 4 s** on vertical (> 9 s long-form) in `shots.json`.
  - **→ Fix:** split the shot or add a punch-in / reveal inside it.

### 3B: Style & Look-Dev
- [ ] **Style comparison grid**: 3-5 looks rendered on real project frames; one chosen and recorded in `bible.md`.
  - **→ Fix:** render the grid before any further work.
- [ ] **0 cheap-art / premade-stage / snowman-primitive violations**: ZERO premade scenes or reused generic backgrounds, zero raw smooth `SphereGeometry` + `CylinderGeometry` stick-dolls, no untextured flat primitives; 3D stories authored specifically in Blender 5.3 (`studio.py` / `bespoke_blender_lib.py`) or `ultra-hybrid-shorts` and aim for `contrast_std >= 50`.
  - **→ Fix:** build story-specific bespoke geometry/sets with AO, bevels, rim light, and PBR/toon shaders (SKILL.md §2.7).
- [ ] **Shot mix & diegetic props (75-channel standard)**: Tier A Shorts `~35% CU / 25% macro board insert / 25% two-shot / 15% wide-topdown`, unlit `makeDiegeticBoard3D` for numbers, `makeSpeechBubble3D` on every mocking quote; Tier B essays/docs use bespoke episode motif + spatial clarity (`CHANNEL_BENCHMARKS_75.md`).
  - **→ Fix:** add missing board/bubble inserts in `shots.json`.

### 3C: Stills Gate (G4 — `sheet.py` prints `SHEET: PASS`)
- [ ] **1 still per shot** at 45 % into the shot, all present in `work/stills_sheet.jpg`.
  - **→ Fix:** `node render.mjs --preview-stills` then re-run `sheet.py`.
- [ ] **0 clipped text** at frame edges. **→ Fix:** reflow or shrink ≤ 10 % (respect the type floor).
- [ ] **Hero ≥ 40 % of frame height in CU/MCU** (hard floor ≥ 15 % in wides). **→ Fix:** tighten the shot size or move the camera closer.
- [ ] **0 mirrored diegetic text**. **→ Fix:** flip the texture/UV, not the camera.
- [ ] **0 early reveals** (future-state props absent before their cue). **→ Fix:** set opacity 0 until the cue frame.
- [ ] **0 unintended pareidolia / HUD clutter** on story Shorts. **→ Fix:** remove or rearrange the elements.
- [ ] **Closed-world 3D horizon check**: 0 exposed void or skybox seams in any 3D/Blender/Three.js still. **→ Fix:** extend ground plane and set dressing to the horizon.
- [ ] **Windows UTF-8 & Czech (`cs-CZ`) diacritics check**: scripts run with `python -X utf8`, fonts support Latin-Ext (`ěščřžýáíéůúťďň`). **→ Fix:** swap font or pass `-X utf8` before caption/title render.

### 3D: Safe Zones (1080×1920)
- [ ] **Caption baseline y = 1320-1420 px**, captions inside x 60-930 (TikTok x < 900). **→ Fix:** `captions_burn.py --baseline-y 1380`.
- [ ] **Top 220 px clear** of essential content. **→ Fix:** move titles/faces down to y ≥ 220.
- [ ] **Side margins**: nothing essential at x < 60 or x > 930. **→ Fix:** re-frame or reflow.
- [ ] **Bottom UI zone clear**: nothing essential below y 1500 (Shorts/Reels bottom 420 px, TikTok bottom 320 px). **→ Fix:** raise the element.
- [ ] **0 faces under the caption band**. **→ Fix:** re-stage the character higher (y 300-1250).

### 3E: Motion Quality
- [ ] **Visual change by 0.5 s** in shot 1. **→ Fix:** punch-in/reframe at 0.2-0.3 s or start mid-motion.
- [ ] **Cut/event cadence**: Shorts ≥ 1 visual event every 2-3.5 s (hard max 4 s static); long-form every 4-9 s. Current: ___ events/min.
  - **→ Fix:** add punch-ins (1.08-1.15×), B-roll or graphic slams at the longest gaps.
- [ ] **0 frozen spans ≥ 0.4 s**. **→ Fix:** add camera creep (3-9 %), idle breathing or environmental motion.
- [ ] **Shot-size alternation**: no framing repeated > 2 consecutive shots. **→ Fix:** change the middle shot's size.

### 3F: Sound-Off Watchability (counts for G8)
Watch muted; mark each Y/N:
- [ ] Opening frame communicates topic/tension without audio
- [ ] All captions readable at 1/4 screen size
- [ ] Reveal moment is visualized, not just said
- [ ] Emotional arc visible (faces, action, props)
- [ ] Punchline/button has a visual payoff

**PASS = ≥ 4 of 5 Y.** **→ Fix:** add an on-screen text/visual payoff to each failing beat (09 overlay or 02 re-stage), then re-test.

---

## Stage 4: Audio Pre-Flight (G5 — `audio_studio.py mix` prints `AUDIO: PASS`)

### 4A: Loudness Compliance (measured by `audio_studio.py`, or manually with `ffmpeg -nostats -i work/master.wav -af ebur128=peak=true -f null -`)
- [ ] **Integrated −14.0 LUFS ± 0.5 LU**. **→ Fix:** re-run `mix` (it corrects automatically); if still off, adjust `--input-gain` by the offset.
- [ ] **True peak ≤ −1.0 dBTP**. **→ Fix:** re-run with `--dbtp -1.5`.
- [ ] **LRA**: Shorts 2.4-7 LU, explainers 4-8 LU (warning above 11 LU in `qa_check`). **→ Fix:** raise VO compression or lower the music bed (`--music-db`).

### 4B: Mix Quality
- [ ] **Music bed level during speech**: Shorts −6 to −8 dB under voice (`--mode short`), explainers −10 to −14 dB (`--mode explainer`). **→ Fix:** `--music-db -10` (short) / `-14` (explainer) and re-mix.
- [ ] **SFX on ≥ 90 % of cuts/interrupts** listed in `shots.json`. **→ Fix:** add `audio_studio.py sfx whoosh|pop|impact` hits to the SFX stem.
- [ ] **SFX timing**: every transient 0-3 frames (0-100 ms) BEFORE the visual contact. **→ Fix:** shift the SFX stem events earlier.
- [ ] **≤ 2 simultaneous SFX**. **→ Fix:** drop the weaker cue.
- [ ] **Sound on frame 0; 0 gaps ≥ 0.35 s in the first 3 s; 0 gaps ≥ 0.8 s anywhere.** **→ Fix:** trim VO pauses or add a riser/impact at 0.0 s.
- [ ] **Speech chain**: gain → HPF 80 Hz → de-ess → 3:1 comp → master only; 0 reverb/gate/noise-reduction. **→ Fix:** re-export dry VO and re-run `mix`.

### 4C: Technical Spec (ffprobe on `work/final_nocap.mp4`)
- [ ] **48000 Hz stereo**. **→ Fix:** re-run `mix` (it resamples).
- [ ] **AAC 192 kbps** in the MP4; 24-bit WAV master. **→ Fix:** re-mux with `-c:a aac -b:a 192k -ar 48000`.
- [ ] **A/V duration difference ≤ 0.2 s**. **→ Fix:** extend picture with `tpad=stop_mode=clone` or trim the audio tail.
- [ ] **No stream-copy drift**: picture rendered muted (`-an`), muxed once. **→ Fix:** re-render muted and mux the master once.

---

## Stage 5: Final Export Pre-Flight (G6 + G7 + G8 — before upload)

### 5A: Final Media QA (G6 — `qa_check.py` prints `QA GATE: PASS`)
```bash
python scripts/qa_check.py out/final.mp4 --platform shorts --expected-fps 30 --sheet out/qa_sheet.png --json > out/qa_report.json
```
- [ ] Resolution exact for platform (1080×1920 vertical / 1920×1080 YouTube). **→ Fix:** re-render at the right size; never upscale.
- [ ] FPS = target, constant frame rate. **→ Fix:** conform with `fps=30` before encode.
- [ ] H.264, `yuv420p`, SAR 1:1, even dimensions. **→ Fix:** `-c:v libx264 -pix_fmt yuv420p -vf setsar=1`.
- [ ] 0 black frames ≥ 0.2 s, 0 frozen spans ≥ 0.4 s (timestamps in the report). **→ Fix:** add motion/cut at the reported timestamps.
- [ ] LUFS −14.0 ± 1.0 LU, true peak ≤ −1.0 dBTP. **→ Fix:** re-master (Stage 4) — never re-render picture for audio.
- [ ] `craft_score_10 ≥ 6.5` (diagnostics: `edge_energy ≥ 12.0`, `contrast_std ≥ 32.0`). **→ Fix:** add texture/detail, rim light, grade contrast.
- [ ] Warnings reviewed: BT.709 tags, `+faststart`, bitrate ≥ 4 Mbps @ 1080p (target ≥ 8). **→ Fix:** `-colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart -crf 18`.

### 5B: Viral Gate (G7 — `viral_check.py` prints `VIRAL GATE: PASS`)
```bash
python scripts/viral_check.py out/final.mp4 --platform shorts --words work/words.json --out out/viral_report.json --verbose
```
- [ ] `retention_score ≥ 75` and **0 HARD fails**. **→ Fix:** apply `fixes[]` top-down (HARD first); each fix line contains the measured value and the exact change.
- [ ] `caption_coverage ≥ 85 %` (requires `--words`). **→ Fix:** re-run `align_script.py` and `captions_burn.py`.
- [ ] Duration inside the platform window (Shorts 13-20 / 25-35 / 45-58 s, never 61-89 s; TikTok 7-15 / 21-34 s; Reels 7-15 / 15-30 s). **→ Fix:** see Emergency: too long.

### 5C: Critic (G8)
- [ ] **All 8 axes ≥ 8/10**, each with a timestamped observation, recorded in `critic.md`:

  | Axis | Score | Pass? |
  |---|---|---|
  | Hook (0-2 s) | ___/10 | Y/N |
  | Mobile Readability | ___/10 | Y/N |
  | Motion Craft | ___/10 | Y/N |
  | Visual Variety | ___/10 | Y/N |
  | Composition / Safe Zones | ___/10 | Y/N |
  | Text / Fact Accuracy | ___/10 | Y/N |
  | Audio-Visual Sync | ___/10 | Y/N |
  | Authenticity / Anti-Generic | ___/10 | Y/N |

  **→ Fix:** route ONE fix for the lowest axis to its owner (AGENTS.md routing table), re-run G6-G8.
- [ ] **Post-render Viral Score ≥ 15/20** and ≥ the G1 score. **→ Fix:** strengthen the weakest signal in the edit (sharper punchline caption, tighter loop, earlier payoff).
- [ ] **Sound-off ≥ 4/5** (3F re-checked on the final file). **→ Fix:** as 3F.

### 5D: Platform Spec Check
**YouTube Shorts**
- [ ] Duration ≤ 180 s (best ≤ 58 s, never 61-89 s), 9:16 1080×1920. **→ Fix:** trim (Emergency: too long).
- [ ] No end card / outro; last frame loops into frame 1. **→ Fix:** cut the outro, match the final composition to shot 1.

**TikTok**
- [ ] Duration in 7-15 / 21-34 s for max reach (≤ 60 s soft max). **→ Fix:** trim.
- [ ] Right rail (x > 900) and bottom 320 px clear. **→ Fix:** re-burn captions / move text.
- [ ] No watermark from other platforms. **→ Fix:** export from the clean master.

**Instagram Reels**
- [ ] Duration 7-30 s (≤ 90 s). **→ Fix:** trim.
- [ ] Frame 1 works as the cover (not mid-transition); top 220 px + bottom 420 px clear. **→ Fix:** adjust shot 1 / re-burn captions.

**YouTube long-form**
- [ ] Chapters: first at 00:00, ≥ 3, each ≥ 10 s, increasing. **→ Fix:** rewrite the chapter list.
- [ ] Re-hook every 60-90 s; no static > 9 s. **→ Fix:** add a tease line / B-roll at the gap.
- [ ] End-screen elements added in Studio (not rendered). **→ Fix:** remove rendered end cards.

### 5E: Packaging
- [ ] **Title** contains a specific number or named entity and an open question (SKILL.md §4 / §17). **→ Fix:** rewrite with the formula.
- [ ] **Two thumbnail variants** (§16.8), both legible at 320×180, ≤ 4 words. **→ Fix:** build the missing variant from the stills pass.
- [ ] **Description**: keywords in the first 2 lines; timestamps for long-form. **→ Fix:** rewrite the first 2 lines.
- [ ] **3-5 hashtags** (1 niche, 1 broad, 1 platform). **→ Fix:** trim or add.

---

## Self-Correction Rules & Retry Budget

Fix only what failed, nothing more. Each owning agent gets **3 attempts per gate** (one fix per attempt, each logged in `gate_log.md`); after the third FAIL escalate — concept/script → 01, everything else → 10 for routing (see AGENTS.md).

1. **G1 Viral Score < 12**: stop. Rework the concept, not the script.
2. **Hook fails Stranger Test (G2)**: rewrite only the opening sentence(s).
3. **G4 stills fail**: fix and re-still only the failing shots.
4. **Sound-off < 4/5**: add visual text/payoff to the failing beats; do not re-animate.
5. **LUFS off by > 0.5 LU at G5 (> 1 LU at G6)**: re-mix audio only; do not re-render video.
6. **G6/G7 fail**: apply the top fix from the report and re-run only that gate (re-run G7 after any picture change).
7. **G8 axis < 8**: fix that axis only, then re-run G6 + G7 + G8.
8. **Never rebuild from scratch** unless 3+ gates fail simultaneously. Never relax a threshold to pass.

---

## Emergency Fixes

### Emergency: Hook doesn't land (Stranger Test fails)
**Diagnosis**: Opening line is too abstract, too contextual, or starts with explanation.
1. Find the most surprising SINGLE FACT in the script (the one that made you go "wait, really?").
2. Put that fact in sentence 1, stripped of all context (≤ 12 words).
3. Build backward: what minimum context does the viewer need AFTER that fact? That is sentence 2.
4. Re-run `align_script.py` (first word ≤ 0.30 s) and re-judge.

### Emergency: Retention crashes at a specific second
**Diagnosis**: that moment is confusing, slow, or the viewer already got the payoff. Check `viral_report.json` for a static span or silence at that timestamp first.
1. Static span → add a punch-in / B-roll / graphic at that timestamp.
2. Confusing → add a visual clarifier (text overlay, zoom to the relevant detail).
3. Slow → cut to the next concrete action/fact.
4. Payoff already given → move the punchline later or add a "but wait" escalation.

### Emergency: LUFS is wrong (> ±0.5 LU from −14 at G5)
```bash
# Measure
ffmpeg -nostats -i out/final.mp4 -af ebur128=peak=true -f null - 2>&1 | tail -12
# Example: integrated −16.2 LUFS → offset +2.2 dB. Re-master (audio only, picture untouched):
python scripts/audio_studio.py mix --voice input/vo.wav --music input/bed.mp3 --mode short --input-gain 2.2 \
  --out-wav work/master.wav --video-in work/video_muted.mp4 --video-out work/final_nocap.mp4
```

### Emergency: Video is too long for the platform window
Priority cuts (in order):
1. Remove the slowest 3-5 word sentence; re-record or re-align.
2. Trim every VO pause to 0.15-0.28 s.
3. Replace any hold > 2.5 s with a 1.5 s cut.
4. Cut the weakest interrupt beat entirely.
5. Last resort: `atempo` ≤ 1.05 on the VO (≤ 5 %, re-run `align_script.py` afterwards).
```bash
ffmpeg -i input/vo.wav -af atempo=1.05 input/vo_fast.wav
```

### Emergency: Captions in the wrong zone
```bash
# Re-burn at the correct baseline (y=1380 on 1080x1920; landscape default = height − 90)
python scripts/captions_burn.py work/words.json --preset bold-pop --baseline-y 1380 \
  --video-in work/final_nocap.mp4 --video-out out/final.mp4
```

---

*PREFLIGHT.md is part of Video Master Studio — Viral Edition. See SKILL.md §10 (Eight-Gate System) and §18 for the section summary.*
