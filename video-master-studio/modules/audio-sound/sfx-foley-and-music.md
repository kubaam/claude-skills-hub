# audio-sound — Sfx Foley And Music

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/mix-master.md.

Non-project fragments not merged:

## Task 1: `mix.py` safe to drive, uv required
*Source: `AmirSbss` | signal=46.8*

**Files:**
- Modify: `skills/spotlight/scripts/mix.py` (`mix()`, new `src()` and `level()` helpers, constants)
- Modify: `skills/spotlight/scripts/doctor.sh`
- Test: `tests/test_mix.py` (new `edges()` case), `tests/test_doctor.sh`

**Interfaces:**
- Produces:
  - `mix.json` paths are relative to `mix.json`'s folder (absolute and `~` paths also work).
  - `clips[].gain_db` now means *dB relative to the bed level* (`music.gain_lufs`, default −23 LUFS), default `CLIP_DB = -15`.
  - Report lines are `music runs out at <s>s, <s>s before the end: …`, `sfx <n> <name> @ <t>s  skipped: …`, `voice <n> @ <t>s runs <s>s past the end: trimmed` and `clip <n> <name> @ <t>s -> <LUFS> LUFS (<gain> dB)`.
  - `level(target, measured)` returns the gain in dB, or 0.0 when `measured` is silent.

- [ ] **Step 1: Write the failing edge-case test.** In `tests/test_mix.py`, add `import shutil` to the imports, and call `edges(d)` at the end of the `with` block in `main()`, after the sfx 3 assertions:

```python
def edges(d):
    # mix.json in its own folder with relative paths, run from somewhere else: a video longer than its music,
    # an effect on the very last frames, a voice line that runs past the end
    w = d / "work dir"
    w.mkdir()
    for f in ("music.wav", "click.wav", "voice.wav", "clip.wav"):
        shutil.copy(d / f, w / f)
    (w / "mix.json").write_text(json.dumps({
        "music": {"file": "music.wav", "gain_lufs": -23},
        "sfx": [{"file": "click.wav", "t": 13.97}],
        "voice": [{"file": "voice.wav", "t": 13.0}],
        "duration": 14.0}))
    r = subprocess.run([sys.executable, MIXPY, w / "mix.json"], capture_output=True, text=True, cwd="/")
    assert r.returncode == 0, (r.stdout, r.stderr)
    report = (w / "mix-report.txt").read_text()
    assert "music runs out at 12.00s, 2.00s before the end" in report, report
    assert re.search(r"^sfx 1 click\.wav @ 13\.97s  skipped", report, re.M), report
    assert "voice 1 @ 13.00s runs 1.00s past the end: trimmed" in report, report

    # no music, no duration: the length covers the whole clip and the whole voice line, plus 0.5 s
    (w / "mix.json").write_text(json.dumps({
        "clips": [{"file": "clip.wav", "t": 0.5, "gain_db": -6}],
        "voice": [{"file": "voice.wav", "t": 3.0}]}))
    r = subprocess.run([sys.executable, MIXPY, w / "mix.json"], capture_output=True, text=True, cwd="/")
    assert r.returncode == 0, (r.stdout, r.stderr)
    out, _ = sf.read(w / "mix.wav", always_2d=True)
    assert len(out) == round(5.5 * SR), len(out) / SR
    assert rms_db(win(out, 3.2, 4.8)) > -20, "the voice line is missing or cut"
    # the live clip lands 6 dB under the -23 LUFS bed level, and fades in instead of starting on a step
    from mix import integrated_lufs
    with tempfile.TemporaryDirectory() as t2:
        lufs = integrated_lufs(win(out, 0.6, 1.9), t2, "clip")
    assert abs(lufs - (-29.0)) <= 1.0, lufs
    assert np.max(np.abs(win(out, 0.5, 0.5 + 10 / SR))) < 0.05 * np.max(np.abs(win(out, 1.0, 1.1))), "clip edge clicks"
```

- [ ] **Step 2: Run it and watch it fail**

Run: `uv run --project skills/spotlight/scripts python tests/test_mix.py`
Expected: FAIL. `mix.py` exits non-zero with `cannot read`/`No such file` for `music.wav` (relative paths resolve from `/`).

- [ ] **Step 3: Implement.** In `skills/spotlight/scripts/mix.py`:

1. Below `BODY = 0.15 ...`, add:
```python
CLIP_DB = -15.0           # live clip audio, in dB relative to the bed level: present but under the music
CLIP_FADE = 0.06          # clips fade in and out, so their edges never click
SILENT = -60.0            # a measure at or below this is silence (ebur128 gates at -70): never level it up
```
2. After `integrated_lufs`, add:
```python
def level(target, measured):
    # the gain that brings a measured level to target; silence stays silence instead of a +40 dB blow-up
    return target - measured if math.isfinite(measured) and measured > SILENT else 0.0
```
3. Replace the top of `mix()`, from `outdir = Path(outdir)` through `report = [f"duration {duration:.2f}s"]`, with:
```python
    outdir = Path(outdir)

    def src(f):  # relative to mix.json, wherever mix.py runs from
        return outdir / Path(f).expanduser()

    with tempfile.TemporaryDirectory(prefix="spotlight mix ") as tmp:
        music = cfg.get("music") or {}
        track = decode(src(music["file"]), tmp, "music") if music.get("file") else None
        start = round(float(music.get("start") or 0) * SR) if track is n

*(truncated for brevity)*

---


## Sound engineering: placing effects with real-sfx
*Source: `SallyRS` | signal=41.2*

Every library effect, in either path, is made here. The work is done by the scripts of [real-sfx](https://github.com/Clipwing/skills/tree/main/skills/real-sfx) by Alexander Korbanov at Clipwing (MIT), kept in this skill's folder: `<real-sfx>` below is `<skill>/real-sfx`. They pick real recordings from the user's own sound library, place each on its frame and write the effects track. This skill decides which moments get a sound, checks each pick, sets the levels against the music and keeps the sources list. Read `real-sfx-scripts.md` before the first run: it says what each script prints and what to do about it, and has the event kinds, a kind real-sfx doesn't know, typing, searching the library, and a sound's settings and levels.

**Set it up once per machine.** Its settings and what it learns go in `~/.config/real-sfx/`, never in its folder: the plugin installs each version of this skill in a new folder, so anything written there is left behind on the next update.

```bash
mkdir -p ~/.config/real-sfx/styles
cat > ~/.config/real-sfx/env.sh <<'SH'
export REAL_SFX_CONFIG="$HOME/.config/real-sfx/config.json" REAL_SFX_INDEX="$HOME/.config/real-sfx/library_index.json"
export REAL_SFX_TASTE="$HOME/.config/real-sfx/taste.json" REAL_SFX_RATINGS="$HOME/.config/real-sfx/taste_ratings.json"
export REAL_SFX_STEADY="$HOME/.config/real-sfx/ambience_steady.json" REAL_SFX_STYLES="$HOME/.config/real-sfx/styles"
SH
. ~/.config/real-sfx/env.sh
python3 <real-sfx>/scripts/setup.py init --library main="<the user's sound folder>" --index
python3 <real-sfx>/scripts/setup.py check
```

Every shell starts without these settings, so every command that runs a real-sfx script starts with `. ~/.config/real-sfx/env.sh` (the command blocks below do). Without it the scripts read the plugin's own empty settings, and their advice to rebuild the index writes it into the plugin folder. Never use its `--remember` option (it writes into its folder). Ask the user where their sounds are; never point it at a folder they haven't named. The library is a folder of its own outside the project and outside any repository (on one film, `sfx-library/` beside the project folders); only the recordings a film uses are copied into its `assets/audio/effects/` (step 7). With no sound library yet, ask them to download recordings for the planned moments into such a folder first (sources below). The library's own `SOURCES.md` (one row per file with its licence) lets step 7 fill the project's rows. It needs ffmpeg with the `drawtext` and `rubberband` filters (on macOS, Homebrew's `ffmpeg-full`, first in `PATH`), and numpy for some of its scripts.

**The steps,** from the project folder, with real-sfx's working files in `build/audio/sfx/`:

1. **The plan.** `build/audio/sound-plan.json`, written at stage 7 (The sound plan, above).
2. **Hand over the plan:**

   ```bash
   python3 <skill>/scripts/sound_handoff.py events build/audio/sound-plan.json --out build/audio/sfx/events.json --duration <film seconds>
   ```

   It writes the library moments as real-sfx's event list. It flags (exit 2) a sound on text or the logo, a kind real-sfx doesn't know, a named recording for a typing run (name it with `from_cues.py --kind key=slices:<ids>` instead), and more than five library effects. Answer each line: change the plan, or tell the user. The plan's times are final film times: after a retime, move every `t` through the map (`build-and-qa.md`, Retiming) before running this again.
3. **Place them:**

   ```bash
   . ~/.config/real-sfx/env.sh
   python3 <real-sfx>/scripts/from_hyperframes.py build/ --out build/audio/sfx/hf-moments.json --video output/cut-v3-silent.mp4
   python3 <real-sfx>/scripts/from_cues.py build/audio/sfx/events.json --video output/cut-v3-silent.mp4 --out build/audio/sfx/cues.json \
     --ui library --ui-pitch off --no-stems --moments build/audio/sfx/hf-moments.json   # plus any --kind (real-sfx-scripts.md)
   python3 <skill>/scripts/sound_handoff.py pins build/audio/sound-plan.json --cues build/audio/sfx/cues.json --out build/audio/sfx/pins.json
   python3 <real-sfx>/scripts/sheet.py apply build/audio/sfx/cues.json build/audio/sfx/pins.json
   ```

   `output/cut-v3-silent.mp4` is the HyperFrames render before any sound is added; if the render has sound, make a silent copy first (`ffmpeg -i output/cut-v3.mp4 -an -c:v copy output/cut-v3-silent.mp4`). `from_hyperframes.py` reads every scene start and move out of the composition; `from_cues.py` then lists the strong pic

*(truncated for brevity)*

---


## Task 3: Implement the Phase A and Phase B Reference Contracts
*Source: `kaomei` | signal=33.3*

**Files:**
- Create: `skills/directing-stickman-videos/references/storyboard-template.md`
- Create: `skills/directing-stickman-videos/references/omni-flash-prompt-contract.md`
- Modify: `tests/reports/forward.md`

**Interfaces:**
- Consumes: Setup and approval state machine from `SKILL.md`
- Produces: Exact Phase A table fields, aspect-ratio composition rules, Phase B prompt order, and quality checklists

- [ ] **Step 1: Write the Phase A template as a positive output recipe**

Create `references/storyboard-template.md` with these sections and requirements:

```markdown
# Director's Proposal Contract

## Header, in this order
1. English title and reference-language title
2. Core message and hook
3. Aspect ratio and light/dark theme
4. Narrator, speaking pace, word count, and estimated duration
5. Three accent colors with semantic roles
6. BGM recommendation, emotional turn, tone, and narrative arc

## Storyboard
Produce exactly six rows:

| Time | Narrative purpose | Stick-figure scene | Motion, camera, and transition | English VO | Reference translation | BGM / SFX |
|---|---|---|---|---|---|---|

Each row contains three sequential beats, at least four relevant visual devices, one dominant accent, and an ending state inherited by the next row. Keep total English VO at 130–150 words.

## Narrative patterns
- Motivational: strong hook → recognition → escalation → reframe → action → payoff and CTA
- Educational: surprising hook → setup → mechanism → consequence → practical meaning → takeaway

## Composition
- 16:9: left-center-right staging, lateral tracking, horizontal match cuts, deliberate negative space.
- 9:16: depth, vertical reveals, stacked motion, foreground passes, interface-safe text.
- 1:1: compact center-weighted action and short travel paths.

## Confirmation ending
End by asking the user to approve, revise a named scene, or change a global setting. Do not include final model prompts.

## Phase A checks
- Source, ratio, and theme are known.
- Six rows and 130–150 English words are present.
- Every row has three beats, four visual devices, audio, and a transition.
- No more than three saturated accent colors are used.
- No unsupported factual detail was added.
```

- [ ] **Step 2: Write the standalone Omni prompt contract**

Create `references/omni-flash-prompt-contract.md` with this exact prompt order:

```markdown
# Omni Flash Production Prompt Contract

## Production package order
1. Global continuity block
2. Six standalone English prompts
3. Stitching guide
4. Voice and music continuity note

## Standalone prompt order
1. Output specification: approximately ten seconds, chosen aspect ratio, 720p target, 24 FPS, synchronized audio
2. Background and base line-art polarity
3. Circular head, no face, no clothing, stable proportions, uniform medium line weight
4. Three-color palette and semantic roles
5. First-frame continuity state
6. `[0–3s]`, `[3–7s]`, and `[7–10s]` visual beats
7. Exact English dialogue in quotation marks
8. Identical narrator description and delivery
9. BGM, synchronized SFX, and voice-first mixing
10. Final-frame transition state
11. Negative constraints

Use this style language:

“rapid scene changes, kinetic motion-graphic transformations, and frequent visual events, while preserving an identical stick-figure design, constant line weight, and strict temporal consistency”

The negative block forbids photorealism, unwanted 3D rendering, facial features, clothing drift, extra limbs, malformed anatomy, broken line work, changed line weight, unintended characters, irrelevant spectacle, random text, captions, subtitles, logos, watermarks, and any altered, omitted, repeated, or added dialogue.

## Prompt checks
- Exactly six prompts follow current Phase A approval.
- Each is understandable without reading another prompt.
- Every ending matches the next opening.
- Each prompt repeats ratio, theme, character, palette, voice, audio, and negative locks.
- Only explicitly requested short English text may appear on screen.

## Audio continuity note
Independent text-only generations may vary in voice and music. Recommend a shared voice reference when supported; otherwise repeat the exact voice description. For maximum consistency, use model-generated SFX with one external voiceover and BGM track during assembly.
```

- [ ] **Step 3: Run application tests with the references loaded**

Dispatch fresh subagents for the Chinese motivational and English science cases in `tests/scenarios/application-c

*(truncated for brevity)*

---


