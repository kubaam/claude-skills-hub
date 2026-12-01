# audio-sound — Sfx Foley And Music

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `311` domain files across `81` repos).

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


## 环境声
*Source: `syydaniel` | signal=36.4*

两种用法。一种是开场几段实测画面的蒙太奇，每段底下铺对应的环境声（64 期）。另一种是屋里的戏：整条片子底下垫一层窗外的声音（65 期），让房间不那么「真空」，见本节最后。

**找录音。** 先找达芬奇的 Fairlight 音效库（`config.json` 的 `ambience_dirs`，可以加别的文件夹）：

```bash
juzu ambience --find wind
juzu ambience --find train
```

64 期查过，Fairlight 库里没有火车、风、发动机。这些去免费音效网站下，放进这一集的 `sfx/lib/`，旁边写一份 `来源.md`：网址、编号、许可。很多免费音效站允许商用、不用署名，但不许把原文件单独再分发，所以 `sfx/lib/` 不进任何公开仓库。

**分层。** 每段画面三层就够：

- 底子（bed）：风、沙漠、山顶的空气
- 主体（main）：火车喷气、发动机。按主体到镜头的距离做音量和高频：`distance` 写 `[相对切点的秒, 米]`，12 米时音量不变，更远按 12/距离 衰减；高频截止 9 米时 9 kHz，140 米时 1.1 kHz。远处闷，近了亮。
- 点缀（detail）：铁轨咔哒、悬挂的金属响。可以连续铺，也可以用 `hits` 一下一下放在画面里颠簸的那一刻。

每层的 `level` 是它在这段里的 RMS，用来对齐各层。64 期：风 −23，蒸汽喷气 −21，铁轨 −26（再低切 80 Hz），沙漠风 −25，发动机 −20，悬挂响 −27。

**切点跟画面走。** 画面硬切，环境声也硬切（40 毫秒交叉），下一段提前 0.2 秒淡入。第一段不预卷，不然开头会空一下。整段最后 2 秒淡出。

```bash
juzu ambience   # → music/amb/<名字>.wav，统一到 −24 LUFS
```

做完先单独听，再跑 `juzu stems`，它会把环境声摆到比同一时段的配乐低 7 LU。

`semitones` 正数升调、负数降调，用重采样，长度不变。64 期的发动机其实是升了两个半音（当时脚本注释写的是降），听着合适就行，写的时候注意正负。

**屋里的戏：窗外的声音。** 65 期整条片子都在书房里，底下垫了一层隔着玻璃的窗外声：白天是远处街道的车声，夜里是远处的夜间车流。做法：

- 录音挑中频（400 Hz 到 3 kHz）没有突出东西的段落（没有喇叭、人声、鸟叫），18 秒一截，3 秒等功率交叉接成十几分钟的长循环，放进 `sfx/lib/`，写好 `来源.md`。
- `ambience` 里一段一层 `bed`，每层 highpass 80、lowpass 3 kHz 左右（隔着玻璃就是闷的），白天和夜里的切点和导演表里的灯光同一刀，各段从循环的不同位置起（`start`），免得听出重复。
- `under_music` 写 12：比配乐低 12 LU，几乎听不出来，关掉才发现少了东西。

**屋里的戏：四层背景声（78 期起默认）。** 78 期作者听了同一段画面的 A/B（旧的一层窗外声 / 新的四层），定了「用新的四层」。书房的戏都这么做：

```bash
cd set && node tools/campath.mjs --fps 24 && cd ..   # 逐帧机位（导演表改了镜头就重跑）
juzu amb4                                            # → music/amb/room.wav、out/amb4_events.json（先自己读导演表，写 out/amb4_shots.json）
juzu stems
```

`cues.json` 的 `ambience` 里只留一条：`"room": { "at": 0, "dur": "DUR", "script": "amb4", "under_music": 12 }`。写了 `script` 的条目 `ambience` 不再自己拼，`stems` 直接摆 `music/amb/room.wav`。

| 层 | 是什么 | 怎么放 |
|---|---|---|
| 1 屋里底噪 | Fairlight「Exhaust Fan On Run Off」中间平稳的一段，低通 1.5 kHz | 几乎居中，夜里比白天响 5 dB（外面安静了），不跟镜头 |
| 2 窗外底子 | 白天城市声加很轻的鸟叫，黄昏更闷、鸟叫再低 3 dB，夜里夜间车流（三条 `amb_*.wav`，做法见表下） | 跟着导演表的 LIGHT 换；同一类光连着换（白天换低太阳、夜里补光调暗）不换段，慢慢换的光跟着慢慢交叉 |
| 3 窗外的事 | 车开过、自行车、一阵风吹树叶、一群鸟飞走、远处关车门 | 每 26 到 44 秒一个，最响的那一下落在两句话之间的空当里；同一种至少隔 180 秒；音高、远近、左右每次略不同 |
| 4 屋里细节 | 台灯开关、小卡落地时桌面闷闷的一下 | 台灯真的开了或关了才响（夜里、黄昏亮着，白天关着）；落地跟着 KAKA 的 hop |

第 2 层的三条窗外录音要先拼好放进这一集的 `sfx/lib/`（做过一次就从上一集连 `来源.md` 一起拷过来）。都是从干净的几段里随机取 14–24 秒的块，3 秒等功率交叉拼成 10 分钟，最近用过的地方不马上再用，这样听不出循环：

- `amb_day_city.wav`：Fairlight「Ext City Ambience, Car Drive-Bys, Pedestrian, Air」，只取 1–27.5 秒和 43.5–114.5 秒（28–42 秒有行人说话）。别用「Daytime Ambience with Car Drive-Bys and Crow」，整条都有乌鸦。
- `amb_day_birds.wav`：freesound 409145「London Birds」（CC0），整条随机取块。
- `amb_night_city.wav`：Fairlight「Magnolia Night Traffic Car Bus B」，去掉 50–63 秒那辆特别响的公交，取 1–49 秒和 64–190 秒。

三条规则：

- **跟镜头走。** 窗在 x = 0 的墙上。逐帧算镜头离窗多远、窗在镜头哪边：距离每翻一倍轻 3.5 dB（最多 ±4 dB），亮暗在两个低通版本之间交叉；窗在左边声音就偏左，左右最多差约 6 dB（pan 0.45×，最多 0.4）。背对窗再轻 3 dB，只算背对，侧着不算。第 4 层按台灯、小卡的位置摆左右。
- **跟话走。** 台词空当超过 1.5 秒、章节换段、片尾，第 2、3 层慢慢抬 3.5 dB，起落都 0.6 秒以上，不「泵」。
- **每次都不一样，但能重现。** 随机数种子默认 78（`--seed` 换一套），重跑结果一样。

第 3、4 层都压在 3 kHz 以下，喇叭、狗叫、人声都不放。混进去以后背景声比配乐低 12 LU。交片前跑 `juzu cutcheck`，再量一下 12 kHz 以上（作者听得出切音和「呲呲」声）。

要让作者挑的话就做 A/B：同一段画面，除了背景声别的都一样，各出一条（78 期就是这么定下四层的）。

---


## 2. Pipeline and gate
*Source: `VisualxIntelligence` | signal=35.7*

**One command: `npm run sound`** (`node scripts/sound.mjs`). It needs no setting: it finds a Python with the mix's packages (scripts/py.mjs first, then the interpreter an earlier run found and the earshot virtualenv) and earshot (kit.py: the interpreter an earlier run found, `~/earshot/.venv`, a 0.4 checkout beside an older one; what works is remembered in `~/.cinetic/tools.json`). It analyses and fits a licensed track that is not cut yet (never an edit already there), exports the cues, writes the kit from the launch preset when there is none, casts it when this film's actions are not cast (`--recast` casts again), renders it (cached), plans and mixes. A hero sound the track buries is cast once more without it. A step that cannot run says why and falls back: a timeline that does not import keeps the last cues; no earshot and no rendered takes play the bed alone (`PARTIAL`). Its last line: `PASS` / `FAIL` / `PARTIAL`, the loudness, how many of the picture's events land as hits, and the ending. `npm run sound -- --bed-only` is the edited track alone, before any cue exists. The steps it runs, one by one:

```bash
# Step 3 (references/music.md): music.mjs search / sheet / get, then track.py analyze / edit / grid / check  (npm run music)
npx tsx scripts/export-cues.ts                       # src/sync.ts -> out/cues.json        (npm run cues)
python3 scripts/audio/kit.py cast                    # each action its own sound (bank or library) -> audio/kit.json
python3 scripts/audio/kit.py render                  # audio/kit.json -> audio/kit/ takes   (npm run kit, cached)
python3 scripts/audio/plan.py                        # out/qa/sfx_plan.json + out/qa/cues_sounded.json (npm run plan)
python3 scripts/audio/score.py --cues out/cues.json --score audio/score.json \
    --out public/audio/soundtrack.wav --stems out/stems --json out/qa/score.json   # (npm run audio: plan, then score)
python3 scripts/audio/score.py ... --bed-only        # the edited track alone (no out/cues.json needed: the edit gives the length)
python3 scripts/audio/listen.py                      # earshot's ears: out/qa/listen.json + sound_sheet.png (npm run listen)
python3 scripts/audio/kit.py check                   # the kit against the film's cues + earshot's audit of every take
python3 scripts/audio/master.py --measure public/audio/soundtrack.wav   # loudness, true peak, LRA, PLR of any WAV
python3 scripts/audio/credits.py                     # Step 8: CREDITS.md + CREDITS_description.txt (npm run credits)
```

`plan.py` decides every effect before anything is mixed (role, take, start, gain over the bed, width, runs, the hits the track carries, the stop-downs) and `score.py` renders exactly that plan over the staged, edited track (an effects-only film renders its kit at `level_db`). It writes a 48 kHz, 24-bit stereo WAV exactly `TOTAL / FPS` seconds long, the stems (`bed.wav` as played and `sfx.wav`, which sum to the premix) and the report. `render.sh --audio` muxes it (`references/finishing.md` §6); never let Remotion encode the audio. `render.sh --build-audio` runs cues, kit, plan and score first.

**The track only ever plays through `score.py`.** The timeline cut every act to the edit's film-time grid, and the edit puts bar 1's downbeat at its `film_t0` (0.25 s by default), its joins on their attacks and its ending on the track's own decay. A film whose effects are not made yet renders the edited track alone with `score.py --bed-only` (the same bed, staging and master as the full mix, no kit read). Never cut the track by hand with ffmpeg: a cut from the first segment's `src_from` at 0 s drops `film_t0` and puts every downbeat 250 ms early against the cuts, and an intermediate lossy encode can add its priming pad on top (2048 samples at 44.1 kHz is 46 ms of silence); the mux lag gate passes it anyway, because the WAV and the MP4 agree with each other.

**Hits on the picture, the arc and the end (with a track).** The track carries the film; the moments the picture lands
are where the ear must mark a hit. `plan.py` gives each moment (a seam through a shape or a cut, a card or device
landing, the claim, a tap that does the thing, the lockup; weight 0.45 or more) a breath of the music before it: 7 dB
(8 at weight 0.8+) for the musical length nearest 0.4 s within 0.22-0.32 s, back on the frame, inside the stop-down
spacing (2 s apart, 3 in any 10 s), the most important first: the effect then lands as a salient hit (a 100 ms block
6 dB over the 200 ms before

*(truncated for brevity)*

---


## 4. Writing src/sync.ts
*Source: `VisualxIntelligence` | signal=34.7*

`src/sync.ts` default-exports `cues()`, which returns the events. It imports the constants the acts animate with, so every frame is computed. The starter's version is the pattern (excerpt):

```ts
import { DOT_TRAVEL, STATEMENT_SIZE } from './acts/Act1';  // acts export what the sound needs
import { HERO } from './acts/Act2';
import { chainResolves } from './fx/Chain';
import { peak, settleOf } from './lib/sync';
import { ACT, CUE, TOTAL, W } from './timeline';

const panX = (x: number) => Math.max(-0.8, Math.min(0.8, ((x - W / 2) / (W / 2)) * 0.8));
/** A move from a to b on `ease`: a whoosh as long as the move, apex on its velocity peak. */
const move = (m: { from: number; to: number; ease: (t: number) => number }, weight: number, pan: number, id: string) => {
  const apex = peak(m.from, m.to, m.ease);
  return { f: apex, kind: 'whoosh', weight, pan, dur: m.to - m.from, apexFrac: (apex - m.from) / (m.to - m.from), id };
};

export default function cues() {
  return [
    ...chainResolves('statement', { size: STATEMENT_SIZE })                  // each fragment comes to rest: one soft sound
      .map((f, i) => ({ f, kind: 'text', weight: 0.8, id: `fragment${i + 1}` })),
    move(DOT_TRAVEL, 1, -0.5, 'dot-flight'),                                  // flies left
    { f: settleOf(DOT_TRAVEL.from, DOT_TRAVEL.to, DOT_TRAVEL.ease), kind: 'tock', weight: 0.7, id: 'dot-seats' },
    { f: CUE.pieceA, kind: 'land', weight: 1, pan: panX(HERO.x + 150), id: 'dome' }, // spring started by delayTo
    { f: CUE.lockup, kind: 'hit', weight: 1, structural: true, id: 'lockup' }, // a stop-down, then one clean element
  ];
}
```

Where the sound goes (the helpers and their spring numbers are in `references/timing-grid.md`):

| Picture event | Frame | Helper |
|---|---|---|
| Landing, impact, lock-in | contact: the first frame the spring reaches 1.0 (0.92 if it is nearly at rest) | `hit(start, cfg, 1)` |
| Tween into contact | its last frame | — |
| Pop-in | 50% of its travel | `hit(start, cfg, 0.5)` |
| Tween that settles | the 97% frame, never the last frame | `settleOf(a, b, ease)` |
| Text or a wordmark arriving | the frame it becomes readable: the `settleOf` of its reveal (a chain fragment: `chainResolves()`), never the tween's end or the next bar line | `settleOf`, `chainResolves(id, {size})` |
| Whoosh (camera-scale moves, logo zooms) | apex on the velocity peak, length = the move, its onset 100–450 ms before the apex | `peak(a, b, ease)` |
| A cut on the music | the track's accent within a frame (`MUSIC.accentNear(f)`, `snapToAccent(f, tol)` in `lib/sync.ts`) | `references/music.md` §7 |

The role's offset is applied by `plan.py`, never folded into the cue frame: the picture's frame stays the truth, and taps, knocks, clicks and bell notes lead it by their designed few milliseconds while pop-in thumps and whoosh peaks land after.

- **Name each event by what it does:** `id: 'c2:card-3-lands'`, `'s:theme-toggle'`, `'m:circle-morph'`, or an `action` field: the cast gives each action its own sound (§1).
- **Every sound has a visible cause; not every picture event gets a sound.** Sound discrete state changes (a press, an insert, a lock, a counter landing, the logo assembling) and leave continuous motion silent (scrolls, streaming text, progress bars, rolling counters, hovers). With a track, 3–13 designed effects per 10 s; an effects-led passage runs denser. Effects cluster where the music is sparse (a cold open, typing, the logo build) and thin out once the full groove plays.
- **Coverage is all or nothing.** Once a class of action is sounded, every instance gets the same sound at the same level.
- **Most cuts carry no sound of their own.** The music carries them; cut them on its accents (`references/music.md` §7). A whoosh (about 2 a film) goes only on a camera-scale move or a logo zoom; a hit (about 2 a film) is structural.
- **One gesture at a time.** A cut that lands on a strong accent of the track is carried by it: a `hit` or `drop` there gets no take (`plan.py` marks it `carried`; `force: true` overrides). Designed hits go where the music has nothing, after a stop-down; UI sounds go on discrete state changes.
- **Move the picture, not the sound.** When a hit belongs on the beat, start the spring at `beat − delayTo(cfg, 1)`. Audio that leads its picture by more than ~45 ms reads as "sound first", except a role's designed lead.
- **Text: one sound per fragment.** A `text` event on the frame each fragment resolves (§5.7), never o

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


## 13. House numbers
*Source: `VisualxIntelligence` | signal=33.0*

**Loudness and arc**
- −14 LUFS integrated with a track (−16 for a sting of 8 s or less), −18 effects-only; −1 dBTP after the encode (the WAV holds −1.5); PLR 12–16 dB.
- LRA 5–8 LU for a film with a track of 20 s or more.
- The loudest moment is the payoff, 2–3 LU or more over the median momentary loudness, about 75–90% into the film; the end card 8–20 dB under it.
- The intro runs 5–12 LU under the body for 2–3 s; the first sound arrives by 0.15–0.45 s.

**The track**
- Edited at bar lines only: at least 2 bars per segment, at most one splice per 8 film bars; joins 8 ms before the incoming attack, the outgoing bar on 60 ms (150 ms when it sustains); no click, the attack within ±2 ms of the film downbeat, a step under 3 LU unless it is the entry.
- The bed staged to −18 LUFS before the mix; no EQ, no saturation, no glue on it.
- A mid-film dip from the track's own break, about 5 LU down at 40–80% of the runtime.

**Effects**
- 3–13 effects per 10 s with a track, at most 10 in any 10 s (restraint); most hard cuts silent; about 2 whooshes and 2 hits a film.
- Each action of a film its own sound, each sound one action; no take heard twice within 3 s while its role has another; none of the previous film's signature sounds, never an earlier film's set.
- About 16 effects in 20 s of a music-led film and nearly as many distinct sounds, of 7–8 kinds: a sound seldom plays more than twice.
- By action: a line landing a soft rounded pop or a drop, about 0.2 s, 8–9 dB over the bed, mostly in runs; a card arriving a pop, a low pop-in thump or a ding; a UI click a pop, a knock or a short sub; a whip or a camera move a pop, a tick or a fast whoosh; a morph a pop, a sub or a short boom, about 10 dB over the bed; a counter seldom sounded (a knock or a click when it is); the name reveal the loudest effect, 11–12 dB over the bed, about 0.25 s (a pop, a whoosh, a sub or a pluck); the last sound short (about 0.1 s), about 5 dB over what is left of the bed.
- Over the bed: ticks and taps 3 dB, text and snap 4, keys and clicks 6.5, drop 7, hit and bell 7.5, land and riser 8, pop 8.5, whooshes 8.5–9, swell 9.5; the overall median 3–10 dB.
- Offsets: taps −60 ms, knocks −40, bells −20, clicks −11; pops +4, keys +8, snaps +9, landings +30, whoosh peaks +3 to +37, swell peaks +42, riser peaks −23.
- Run gaps: ticks and snaps 66 ms, clicks 85, keys 87, bells and text 110, pops 114, light taps 115, landings 159.
- Stop-downs: 6–12 dB for 0.3–0.5 s, at most 3 in 10 s, 2 s apart; a full stop of 0.2–0.7 s before the lockup.
- Tuned: at most 2 pitched effects in any 4 s; no tonal effect past 1.5 s.
- The lockup element after a stop: −9 to −6 dBFS peak (about −7.5), 2 LU or more under the payoff.

**Typing**
- Sounded keys at most about 12 per second; above 25 chars/s one take per word, or silence.
- Never two keys within 60 ms; level σ 2.5 dB, no jump over 5 dB between neighbours; dry, centred.

**Sync**
- The picture may lead its sound by 1–3 f; a sound never leads its picture by more than 45 ms, except a role's designed offset.
- On the delivered file every effect's sync point sits within ±1 frame of its cue frame (its role's designed offset aside) and the music within ±1 frame of where the edit puts it: `check-sync.py` measures both.
- Judge sync only against onsets 6 dB or more over the bed.

---


## 7. Placement and levels
*Source: `VisualxIntelligence` | signal=30.2*

Every effect is placed and levelled by `plan.py`, with the helpers of `scripts/audio/mixkeys.py` (the level model of earshot 0.4's kit lock, number for number):

- **Level over the bed.** A role's `bed_db` is where the mix's loudest 50 ms at the effect sits over the bed: over the median 50 ms K-weighted level of the music in the second before the effect's sync point (as it plays: with its stop-downs, silences and end fade). The take alone goes to bed + 10·log10(10^(bed_db/10) − 1) − its `l50_lufs`, never past a −1 dBFS peak (a clamped take is named in the report). A stop-down target reads the bed before its own stop-down, so the breath never makes the hit quieter. The weight adds 20·log10(w) within −12..+6 dB.
- **No bed under it.** Before the track starts, inside a stop or a silence, after a hit ending's release: the film's reference bed (the median bed level over its cues) plus `quiet_db` (default −7: an element in silence reads louder than the same element over a bed; the lockup after a stop then peaks near −7.5 dBFS in a −14 LUFS master).
- **Effects-only:** the role's `level_db` × weight, each take trimmed toward its role's median loudness.

| Role | dB over the bed (`bed_db`) | Offset (`offset_ms`) | Run gap (`min_gap_ms`) | Width |
|---|---|---|---|---|
| ticks, light taps | 3 | 0 / −60 | 66 / 115 | ticks 0.1 (wide) |
| text, snap | 4 | 0 / +9 | 110 / 66 | — |
| keys, clicks | 6.5 | +8 / −11 | 87 / 85 | — |
| drop | 7 | 0 | — | — |
| hit, bell | 7.5 | 0 / −20 | — / 110 | bell 0.6 |
| land, riser | 8 | +30 / peak −23 | 159 / — | — |
| pop | 8.5 | +4 | 114 | — |
| whooshes | 8.5–9 | peak +3 / +37 | — | travel |
| swell | 9.5 | peak +42 | — | travel |

Taps, knocks, clicks and bell notes lead the cut by a few milliseconds; pop-in thumps and whoosh and swell peaks land after. `offset_ms` moves the take's sync point, never the cue frame.

- **Runs.** Three or more events of one role within 250 ms of each other are a run: spaced to the role's `min_gap_ms`, and a run ends on an accent (`click.confirm`, `land` or `drop`), or the report says so.
- **Width.** Roles with a `width` keep the stereo earshot rendered them with (L/R correlation 0.1 for ticks, 0.6 for bells); whooshes, risers and swells travel along the cue's `pan`; every other effect is mono (as dual mono at unity: the level model's own measure) within ±0.15 of the centre.
- **Density.** 3–13 effects per 10 s in a music-led film (a typing run counts once); 18–30 under a brand's voice-over; 30–38 in an effects-led passage. Restraint keeps every 10 s at 10 or fewer by silencing whole light actions (§1).
- **Takes.** The least recently played take of the role, never one heard within 3 s while the role has another.
- **One gesture.** A `hit` or `drop` within a frame of a strong `low` or `mid` track accent (6 dB or more over its bed) is carried by the track; a heavy designed effect within 30 ms of a strong accent warns.

---


## Task 4: `sound.md` and the skill text
*Source: `AmirSbss` | signal=29.3*

**Files:**
- Create: `skills/spotlight/references/sound.md`
- Modify: `skills/spotlight/SKILL.md` (options table, line 33 "Read exactly one mode file…", §3 Plan, §5 Sound, §6 Encode, §8 Deliver)
- Modify: `skills/spotlight/references/explain.md:15`, `skills/spotlight/references/critic.md:14`, `skills/spotlight/references/promo.md` (any mention of music only from the inputs)
- Test: `tests/test_docs.py`

**Interfaces:**
- Consumes: the asset names from Task 2, the `voice.py` CLI from Task 3, and the `mix.py` report lines from Task 1.

- [ ] **Step 1: Write the failing doc checks.** In `tests/test_docs.py`, before `print("docs: all checks passed")`, add:

```python
    # P2: sound is a real step, not a promise
    assert "sound.md" in refs, "references/sound.md is missing"
    for flag in ("--voice", "--no-sfx", "--music"):
        assert flag in skill, f"SKILL.md options don't name {flag}"
    assert "music-only.mp4" in skill, "SKILL.md doesn't deliver music-only.mp4"
    assert "phase 2" not in every.lower(), "a doc still says phase 2 is coming"
    mixes = re.findall(r"[^\n`]*scripts/mix\.py[^\n`]*", every)
    assert mixes and all("uv run --project" in m for m in mixes), mixes
    for path in set(re.findall(r"assets/(?:music|sfx)/[\w.-]+\.(?:mp3|ogg|wav|json|md)", every)):
        assert (SK / path).exists(), f"docs name {path}, which doesn't exist"
    sound = refs["sound.md"]
    for p in sorted((SK / "assets/music").glob("*.mp3")) + sorted((SK / "assets/sfx").glob("*.ogg")):
        assert p.name in sound, f"sound.md never offers {p.name}"
    voice = (SK / "scripts/voice.py").read_text()
    assert "voice.py" in sound and "durations.json" in sound and "lines.json" in sound
    for lang in re.findall(r'^\s+"([a-z]{2})": "', voice, re.M):
        assert f"`{lang}`" in sound, f"sound.md's voice table misses {lang}"
```

Run: `python3 tests/test_docs.py`
Expected: FAIL with `references/sound.md is missing`.

- [ ] **Step 2: Write `skills/spotlight/references/sound.md`.** Fill the two tables from the real files: the music table's mood, fit, tempo (from `cues/*.json`) and length, and the effects table's names and descriptions (from `assets/sfx/LICENSES.md`). Fill the voice table from `VOICES` in `voice.py`. Structure and wording:

```markdown
# Sound

Music, effects and narration, all mixed by one script. Run from `$OUT/work`:
`uv run --project <skill-dir>/scripts python <skill-dir>/scripts/mix.py mix.json` → `mix.wav`, `music-only.wav`, `mix-report.txt`.
The first run downloads its Python packages (about a minute).

## Music

The user's track always wins (`--music <file>`, or an audio file in the inputs). `--music none` renders silence. Otherwise pick one bundled track by what the buyer's *customers* would want to hear, not by "tech launch":

| File | Mood | Fits | Tempo | Length |
|---|---|---|---|---|
| `assets/music/calm.mp3` | … | services, clinics, explainers in `clear` | … BPM | … s |
| … one row per bundled track … |

`assets/music/cues/<name>.json` holds each track's per-second loudness, tempo and strong cues (the output of `$F track --json`), so you can choose the window without measuring. For a user's track, run `python3 $F track <file>`.
- Start where the track already moves (a pulse even when chill), so frame 0 isn't a fade from nothing. Let the lift land on the reveal or the CTA, and cut on its beats for energetic tones.
- No vocals and no epic risers. The music must not fade before the end card lands: `fade_out` covers the last seconds of `duration`, so keep it ≤ 1 s and make sure the end card is already up when it starts.
- The window must reach the end. If `mix-report.txt` says `music runs out`, start earlier or pick a longer track.

## Effects (`--no-sfx` turns them off)

| File | Use |
|---|---|
| `assets/sfx/whoosh-1.ogg` | … |
| … one row per bundled effect … |

- One short, soft whoosh per *real* transition (a scene change, not every cut).
- Clean UI ticks only on simulated actions: a click, typing, a toggle.
- A pop on a pin, a badge or a number landing.
- A soft chime on a confirmation (done, sent, booked).
- Density follows the tone. Deadpan, premium, polished, clear and documentary are sparse (2–4 in a 20 s video); chaotic and energetic are dense.
- Never a sting over a music resolve, and nothing on the end card's last second.
- Put each effect's `t` on the frame the action happens (`frame / 30`). `mix.py` sets every gain itself; leave `target_db` and `cap_db` out unless the report says an e

*(truncated for brevity)*

---


## Your lens
*Source: `VisualxIntelligence` | signal=29.1*

You cannot listen, so you measure, and earshot listens for you. You judge whether the sound makes the picture feel better: locked, levelled, restrained, cut to the music, with an arc.

0. **Source.** Read `score.json` `music` and `sfx`.
   - Generated music of any kind (a synth bed, a pad, a drone, a band made in code) is a **P0**: cinetic makes no music. The track is licensed, and every film has one: a new film with `"music": "none"` is a **P0** too.
   - A film with a track whose licence record is missing, unconfirmed (no `licence_seen`) or, for CC BY, without its credit line is a **P0** for delivery (`credits.py`, `deliver.sh` refuse it).
   - The kit is cast for this film: `audio/kit.json` holds a `cast` block, each action of the film its own sound, the previous film's signature sounds avoided. A preset kit that was never cast (the same whoosh and pop as every film) is a **P1**: `kit.py cast`, then render, plan and score again.
   - `"draft": true` (placeholder voices) is never delivered: a **P0** for delivery. `sfx.missing` lists cues no kit take sounds: give each role a sound. `off` lists cues of roles the kit leaves off (fine for `suck`, and for `riser`, `swell` in a kit that leaves them off). A `vendored kit (stale)` source plays takes older than `audio/kit.json`.
1. **Lock.** Read `av.json` `sync` (strict, with `--stems`; `intended` names the `cues_sounded.json` it judged against): the hit rate, the median and p90 offsets, and the misses.
   - A median offset beyond ±1 f is a systematic lag: check the mux and the priming (`sync.json`).
   - Each miss is a sound that is missing, early or late. Read the event's code in `src/sync.ts` and say which. Common causes: a spring cued on its settle instead of its pop (0.5) or contact (0.92-1.0); a whoosh apex off the velocity peak; a picture change that starts at `cue` instead of `cue − 1`. A role's designed offset is not a miss: the intended times already carry it.
   - `stray_sfx_onsets_f` lists sounds with no picture reason, or events missing from cues.json.
   - Cross-check with `listen.json` `sync`: two independent readings that agree are a fact; when only one flags a cue, open `sound_sheet.png` at that time.
2. **Picture against music.** With a track, read `av.json` `music_sync`: every structural cue and act boundary within ±1 f of a downbeat attack, an entry, a stop's end or the ending (the reveal, the payoff or the lockup off is a **P1**, a **P0** on a feed deliverable); near misses (a hard cut 2–4 f off a strong accent) are a **P2**: move it onto the accent or well clear of it. `av.json` `visual` lists isolated events whose picture peak sits away from the sound, and the film's biggest picture changes with no audio onset at all within ±3 f. Not every picture event gets a sound: most cuts are carried by the music, and continuous motion stays silent. What should hold:
   - cuts land on the track's accents, not the bare bar grid, and not on every downbeat; big moves peak on an accent;
   - the biggest reveal comes after a dip (a break, a stop or a stop-down) and lands on the track's entry;
   - designed effects sit on discrete state changes, 3–13 per 10 s with a track (`score.json` `density`), clustered where the music is sparse; a sounded class of action is sounded every time at one level (partial coverage is a **P1**); whooshes, about 2 a film, only on camera-scale moves and logo zooms.
3. **Levels.** With a track, read `score.json` `over_bed`: each role's median within ±2 dB of its `bed_db` (per-effect misses on a kick or in a gap are a **P2**; a whole role off is a **P1**), the overall median 3–10 dB. `stop_downs`: every hit, drop and swell target has a measured dip of 6 dB or more (`measured_dip_db`) and the bed back within 3 dB on the hit; a missing breath before the payoff is a **P1**. `no_duck.ok` must be true: a duck under the effects is a **P0** (the music never ducks). `one_gesture`: a heavy effect on the track's own accent is a **P1** (let the track carry it). Read `av.json` `masking`: each effect over the bed in its best band by its role's margin (3 dB for roles 4 dB or less over the bed, 6 dB for the rest); name the masked ones that matter: key hits, the payoff, the logo.
4. **Arc and finish.**
   - Integrated loudness on the film's target ±1 LUFS (−14, −16 for a sting of 8 s or less; −18 only for an old effects-only project, which a new film never is), true peak at most −1 dBTP after AAC; the limiter under 1.5 dB at the payoff.
   - The LRA 5–8 LU f

*(truncated for brevity)*

---
