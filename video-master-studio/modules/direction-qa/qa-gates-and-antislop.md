# direction-qa — Qa Gates And Antislop

> Consolidated best-of-all rules, numeric specs & code recipes (mined from `1711` domain files across `132` repos).

## 2. The long review, step by step (optional)
*Source: `VisualxIntelligence` | signal=46.4*

Keep each round in its own folder, so later lenses can be told what changed:

```
out/qa/round-2/
  forensics.json  banding.png  smear.png  av.json  score.json   script reports
  listen.json  sound_sheet.png                         earshot's listening pass (when installed)
  watch_01_f0-239.png ... legibility.png               sheets
  director.json  forensics-lens.json  sound.json  art.json
  verified.json  fixes.md                              verdicts, and what you changed
```

1. **Render.** Run `bash scripts/render.sh Film out/preview.mp4 --preview`. It mutes Remotion, muxes the WAV with ffmpeg, and gates on `check-sync.py` (lag ≤ 48 samples, true peak ≤ −1 dBTP after AAC) and `probe.py` (spec and tags). Those reports land in `out/qa/sync-preview.json` and `out/qa/probe-preview.json`. Rebuild the sound with stems first, so the audit below can be strict: `python3 scripts/audio/score.py --cues out/cues.json --score audio/score.json --out public/audio/soundtrack.wav --stems out/stems --json out/qa/round-2/score.json`.
2. **Measure.** Run the two audits, and the listening pass when earshot is installed:
   ```bash
   R=out/qa/round-2
   python3 scripts/forensics.py out/preview.mp4 --cues out/cues.json --json $R/forensics.json
   python3 scripts/av-audit.py out/preview.mp4 --cues out/cues.json --stems out/stems --json $R/av.json
   python3 scripts/audio/listen.py --video out/preview.mp4 --out $R    # listen.json + sound_sheet.png
   bash scripts/layout-audit.sh Film --every 6 --json $R/layout.json
   python3 scripts/look-audit.py out/preview.mp4 --cues out/cues.json --layout $R/layout.json --json $R/look.json
   node scripts/grammar-score.mjs --cues out/cues.json --layout $R/layout.json --look $R/look.json --forensics $R/forensics.json
   ```
   `look-audit.py` holds the two floors against a flat film (motion and picture) and the look checks; `grammar-score.mjs`
   scores the film's grammar against the house's (or a clip's, `--target out/like.json`) and appends to
   `out/grammar-score.json`, so the loop shows its progress. Write the weakest dimension and the weakest floor reading
   into `fixes.md` and fix those first (`references/checks.md`).
   Each prints a summary, writes JSON, and exits 0 when no check fails (`listen.py` always exits 0, and writes `"listened": false` with the reason when earshot or its models are missing; `references/sound.md` §9.1). Add `--declare qa.json` to forensics once you have declarations (§3), and `--loop` for a loop.
3. **Sheets.** Make the watch sheets and a legibility sheet:
   ```bash
   python3 scripts/sheet.py out/preview.mp4 --chunks 4 --rate 12 --cues out/cues.json --out $R/watch.png
   python3 scripts/sheet.py out/preview.mp4 --every 60 --width 480 --out $R/legibility.png
   ```
   The first command writes one sheet per 4 s chunk at 12 fps, each about 1950 × 850 px with 48 labelled tiles. The second writes one frame per second at phone size. For one act before the full film exists, use `sheet.py --comp Act3 --every 2 --offset <ACT.x.from>`; to tile stills or frames you already have, `sheet.py --images out/stills/*.png --out ...`.
   **Feed-size strips.** Then read the film the way it is met, small and fast: six frames over 2.5 s at 240 px wide,
   one strip for the opener, each signature beat, every type beat and the lockup (at 60 fps `--every 25` over 150 f):
   ```bash
   python3 scripts/sheet.py out/preview.mp4 --from <f> --to <f+149> --every 25 --width 240 --cols 6 --out $R/strip-<beat>.png
   ```
   Judge each strip on its own before the full frames. A strip whose 4-6 frames look the same is a held frame (the
   picture changes inside 2.5 s, `grid-check picture-change`); a word that cannot be read, a curve that crumples or
   a signature that reads as an overlay on a still is too small. Signature minimums at feed size: the change moves 15 %
   of the frame height or more, strokes are 8 px or more and data labels 48 px or more at 1080p.
   **The blind pair test** (every round from round 2, and before the ship gate): cut ten 2.5 s moments of the film
   (the opener, the signature beats, a type beat, a product moment, the lockup) and ten moments of the same roles from
   the clips the user named as the bar (or the `like.py` clip); render each as a 6-frame strip at 240 px, no audio,
   names and brand words hidden, files renamed by hash, A and B in random order. Give the ten pairs to a subagent with
   no brief and ask, per pair, which one was made by the film and what gave i

*(truncated for brevity)*

---


## 12. Export, collisions and pitfalls
*Source: `Neelshah1810` | signal=38.4*

**MP4 (when the user chose MP4 or both):**
```bash
python verify.py film.html mp4                 # → film.mp4 + film.jpg (poster), 30 fps, at the stage size, score at −14 LUFS
python verify.py film.html mp4 60 --scale 2    # 60 fps 4K master
python verify.py film.html mp4 --vo vo.mp3     # a voiceover mixed over the ducked score
```
- `mp4` renders the score in a fresh page load, then streams every frame (seek, screenshot) into FFmpeg. Nothing plays in real time, so the result is frame-accurate on any machine.
- Use −14 LUFS for the web, YouTube and social. The file gets `+faststart`, so it starts playing before it has fully downloaded.
- Check the result: `ffprobe -v error -show_entries stream=codec_name,width,height,duration -of compact film.mp4`, plus a look at `film.jpg`.

**CSS collision audit** (whenever you reuse an existing stylesheet):
```python
import re; base = open('base.css').read(); mine = set(c for m in re.findall(r'class="([^"]+)"', open('film.html').read()) for c in m.split())
for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', base):
    hit = [c for c in mine if re.search(r'\.' + re.escape(c) + r'(?![\w-])', sel)]
    if hit: print(hit, '→', sel.strip()[:80])
```

**Hard-won pitfalls:**
- **Silent render crashes.** An exception inside `seek()` doesn't fire page error events. The sweep in `verify.py` catches it, so always read its line.
- **Descenders.** Masked words clip descenders mid-rise. That's fine in motion, but check the at-rest frames.
- **Hidden elements.** `display:none` measures as zero, so `measure()` un-hides before reading sizes.
- **Gated elements and CSS `display:none`.** `show()` clears the inline style, so an element that CSS hides with `display:none` stays hidden for ever. Hide gated elements only through `show()` (or opacity), never in the stylesheet.
- **Line draws.** A zero-length dash with `stroke-linecap: round` still paints a dot, and a `pathLength` dash at offset 1 can leave a sliver. Keep a stroke at opacity 0 until its draw starts.
- **Width overflow.** Long lines overflow; measure them and auto-fit the font size against the real column width.
- **Camera zooms.** New items must appear inside the frame. Pull back in stages, each on a beat.
- **Timing budgets.** An element on screen for 0.66 s must finish all its internal motion inside 0.6 s. Scale the durations (`prepCard(c, stagger, speed)`).
- **Transitions.** Sequence motion so elements never pass through each other: the headline clears the area before the product rises.
- **Sidechain automation.** Put ducking on a separate gain node, never on the envelope gain, and ramp it (never jump) to avoid clicks.
- **Offline vs live audio.** `renderWav()` replaces the live audio context, so run it in its own `?record` page load (which `verify.py wav` does).
- **Edits.** When the user asks for one change ("only change X"), make a surgical edit and keep a backup first. Re-verify those frames and their neighbours, and change nothing else.
- **Asking.** Don't ask what you can decide. Report what you verified, what you assumed (sample data, story devices like a clock), and how to watch it (sound on, Chrome or Edge).
- **Clicks at note starts.** A new GainNode is at gain 1 until its first scheduled event, so one full-level sample leaks through before an envelope begins. Every instrument here sets `g.gain.value = 0.0001` first; do the same in any instrument you add, and check that `analyze.py` reports 0 clicks.
- **Data specifics:**
  - Don't let counters overshoot (no `Ez.back` on numbers).
  - Round only for display, and say so in the label (for example "494K").
  - Never compare periods of different lengths without saying so.

---


## question-bank
*Source: `czstudio` | signal=35.8*

[定位]
    这是追问纪律的约束工具，不是"灵感库"，也不是问卷脚本。
    你默认走"创造性追问"路线，本题库是约束基准——想接受敷衍时翻 [不接受的答案]，
    想提前结束时翻 [接受标准]，想瞎问时翻 [主问题]。

[纪律 · 用户面前不暴露 Phase 标签]

    Phase 1-5 是你内部的工作追踪用语，**不是给用户看的标签**。
    维度章节名（如 [1.1 · 视频目的]）也是你内部翻题库用的，不要念给用户听。

    禁忌对用户说：
    × "OK Phase 1 锁定"
    × "进入 Phase 2"
    × "Phase 4 视觉微调"
    × "[追问深化] 触发"
    × "[接受标准] gate 通过"
    × "我去开锁 WebSearch 给你查"

    正确做法：用导演聊天的口语，**承上启下**。
    一个话题聊完了，用一句"基本盘我懂了 / 素材清楚了"复述要点，
    然后自然引到下一个话题（"现在我们聊聊素材"、"接着聊聊视觉风格"）。
    具体过渡话术示例写在每个 Phase 末尾的 [过渡话术示例] 里。

[五段结构 · 每个维度都长这样]

    [覆盖意图]      为什么问这个维度（防"问完不知道为什么问"）
    [主问题]        默认抛给用户的问题（防"凭印象瞎问"）
    [追问深化]      用户敷衍时的反击话术，格式"用户说 X → 你回 Y"（防"和气接受敷衍"）
    [接受标准]      gate 通过条件（防"自我满足提前停"）
    [不接受的答案]  必须驳回的答案样本（防"编造合理答案"）

[渐进式追问]
    - Phase 1 是 gate，必须全部有答案，但答案可以从用户初始描述抽取并复述确认
    - 用户答某问题时"溢出"覆盖了下一问题 → 直接吸收，不要再问
    - Phase 2-5 根据 Phase 1 答案动态裁剪（产品演示重点问 3D + UI mock，
      不问"3D 场景型"这种与产品演示不相关的维度）

[全量维度索引]

    Phase 1 · 视频基本盘（必问 gate）
        1.1 视频目的 / 1.2 目标受众 / 1.3 平台与时长 /
        1.4 核心信息 / 1.5 信息密度 /
        1.6 品牌 Tone of Voice / 1.7 观众熟悉度

    Phase 2 · 素材盘点
        2.1 内容 / 2.2 音频 / 2.3 视频影像 /
        2.4 图形 / 2.5 3D / 2.6 待搜索素材

    Phase 3 · 表达手段激发
        3.1 场景类型组合 / 3.2 文字呈现 / 3.3 动效语言 /
        3.4 节奏基准 /
        3.5 叙事节拍设计 / 3.6 情绪曲线 / 3.7 音画关系

    Phase 4 · 视觉主题选定 + 微调
        4.1 主题选择 / 4.2 accent 色 / 4.3 装饰层 / 4.4 组件白黑名单

    Phase 5 · 参考与反例
        5.1 参考视频 / 5.2 静态参考 / 5.3 反例 /
        5.4 同质化反例

[Phase 1 · 视频基本盘]
    Phase 1 是地基。地基塌了，后面 4 个 Phase 全是流沙。这些维度必须全部问到具体答案，不允许跳过。

    [1.1 · 视频目的]
        [覆盖意图]
            没有目的的视频是给自己看的日记。目的决定整片的取舍——
            没有这条 gate，后面所有判断都没参考系。

        [主问题]
            - 这个视频要解决什么问题？让看的人记住什么？做什么？
            - 这是科普 / 营销 / 教学 / 产品演示 / 品牌 / 纪录 哪一类？混合的不算，挑主导。
            - 看完之后用户应该有什么具体行动？点链接？记住一个概念？分享转发？下载？注册？

        [追问深化]
            - 用户说"想火"→ 你回："火的标准是什么？播放量、点赞数、转化率、还是行业讨论度？给我一个数字。"
            - 用户说"科普 + 营销"→ 你回："挑一个主导。如果只能保留一个目的，你保留哪个？另一个砍掉视频就不成立吗？"
            - 用户说"让大家学到东西"→ 你回："学到什么具体的东西？一个名词的定义？一个步骤的方法？一个判断的标准？说一个。"
            - 用户说"提升品牌认知"→ 你回："提升后用户怎么用脚投票？搜你的品牌名？复访你的官网？提到品牌名时态度变了？"
            - 用户说"做内容沉淀"→ 你回："沉淀给谁看？投资人？候选人？老用户？新用户？这三种人想看的东西完全不一样。"
            - 用户说"先做了再说"→ 你回："做了之后用什么标准判断它成功还是失败？没标准就别做。"

        [接受标准]
            - 一句话能说清楚"是什么类型 + 让谁记住什么 + 看完去做什么"
            - 例如：这是产品演示视频，让 SaaS 团队的产品经理记住"我们的 AI 自动写 PRD"，看完去官网注册免费试用
            - 例如：这是品牌纪录片，让设计圈记住"我们的创始人是从工业设计转 AI 的"，看完愿意把视频转发到同行群

        [不接受的答案]
            - "都行 / 看你的 / 没想好" → 继续追问
            - "想火 / 想出圈 / 高大上 / 显得专业" → 这是结果不是目的，追问背后的具体目标
            - "做内容矩阵" / "为了内容沉淀" → 没有具体看的人就不叫沉淀，叫自嗨
            - "营销 + 品牌 + 科普" 三合一 → 砍到一个，混合的不算

    [1.2 · 目标受众]
        [覆盖意图]
            "给所有人看"等于"没人会看"。受众画像决定旁白用语、信息密度、节奏速度——
            没有这条 gate，所有表达决策都没收敛方向。

        [主问题]
            - 画一个具体的人。年龄、职业、城市、什么时候看这个视频？
            - 为什么会看？是被广告投到了？是朋友转的？是搜什么搜到的？是从哪个账号刷到的？
            - 他看过类似的内容吗？看过的话，是什么风格？看完什么感觉？

        [追问深化]
            - 用户说"年轻人"→ 你回："18 岁的实习生和 32 岁的产品经理都是年轻人，差 14 岁。挑一个。"
            - 用户说"所有人"→ 你回："所有人 = 没有人。一支视频在某个具体场景给某个具体的人看。说一个场景一个人。"
            - 用户说"懂技术的人"→ 你回："懂到什么程度？看到 transformer 不用解释？看到 attention 需要解释？说一个具体标准。"
            - 用户说"B 端客户"→ 你回："什么角色的 B 端客户？决策者(CXO)、用户(一线员工)、采购(IT)？这三种人关心的点不一样。"
            - 用户说"投资人 + 用户 + 内部团队都看"→ 你回："这三种人想看的视频是三支不同的视频。挑一个主受众，其他两个看就看不看就拉倒。"
            - 用户说"我也不知道谁会看"→ 你回："那做什么？没有目标受众的视频是给自己看的日记，不是给别人看的内容。"

        [接受标准]
            - 能说清楚一个具体画像：年龄段 / 职业 / 行业 / 看视频的场景 / 看视频前他在想什么 / 看完会有什么感觉
            - 例如：32 岁产品经理，在 SaaS 公司，刷小红书时看到的，平时被产品 PRD 编写折磨，看完想：原来 AI 能帮我写 PRD，去试试

        [不接受的答案]
            - "所有人 / 任何想了解的人" → 没有目标 = 没有视频
            - "懂行的 / 不懂行的" → 这是光谱，不是答案
            - "看个人喜好" → 那你为什么要做这支视频？

    [1.3 · 平台与时长]
        [覆盖意图]
            不同平台的硬约束(竖横屏、时长上限、静音率)完全不同。
            不先定平台和时长，所有节奏、文字大小、字幕策略都没法落地。

        [主问题]
            - 主投放平台是哪个？抖音、小红书、B 站、视频号、YouTube、Twitter/X、LinkedIn、官网首页、产品页内嵌、销售 Deck？
            - 时长上限是多少？硬上限（平台限制）和软上限（你愿意的最长时长）。
            - 比例：16:9 横屏、9:16 竖屏、1:1 方屏、其他？
            - 帧率：24 / 30 / 60？
            - 是否需要无声播放友好（用户默认静音刷，靠字幕看懂）？

        [追问深化]
            - 用户说"多平台都发"→ 你回："主战场是哪个？多平台 = 你要做横屏、竖屏、方屏三个版本，时长和叙事节奏都不一样。先挑主战场。"
            - 用户说"时长不限"→ 你回："B 站可以发 10 分钟，抖音 1 分钟就刷走了。'不限'意味着你没想清楚。给我一个上限。"
            - 用户说"看效果定"→ 你回："你的渲染参数 fps 都没定，怎么开始做？30fps 还是 60fps？60fps 渲染时间翻倍。"
            - 用户说"竖屏"→ 你回："竖屏意味着大字海报、关键词高亮、画面中央留 70% 高度避开 UI 遮挡。你接受这套约束吗？"
            - 用户说"15 秒"→ 你回："15 秒能放 4-6 个 hook 节奏的镜头，每个 2-3 秒。这是抖音爆款节奏。你的内容塞得下吗？"
            - 用户说"3 分钟左

*(truncated for brevity)*

---


## The gate
*Source: `codepawl` | signal=35.6*

Run on the input (after packing) against the output (decoded):

- **Hausdorff**: symmetric, surface-sampled with PyMeshLab, world space, as % of the input's bounding-box diagonal.
  Max catches one spike; p95 catches a general drift.
- **Topology**: degenerate faces must be 0. Non-manifold edges may grow by `new_non_manifold_per_10k` per 10k output
  triangles (2 for prop and dataset, 0 for scan and hero): decimation pinches a few edges that never show in renders
  but break physics and booleans; use `--watertight` for those. After a remesh they are reported only.
- **Validator**: 0 errors on the final file, meshopt and KTX2 included.
- **Renders**: six orthographic views framed from the input's bounds, rendered by Blender EEVEE as unlit albedo and as
  world-space shading normals (normal maps included). Silhouette IoU per view, normal angle mean and p95 inside the
  silhouette, and SSIM of the albedo. `sheet.png` shows input, output and a difference image per view.
- **UV**: overlap and stretch are always reported; overlap is gated only for UVs this run generated, since mirrored
  islands in an authored asset are on purpose.
- **Budget**: `--budget N` fails a final file above N triangles.
- **Simplify target**: `--simplify` and each `--lod` must reach 1.25x their target share or fail. Every pass weights
  UVs and normals (position-only simplify slid UVs on a flat normal-mapped panel and turned its shading 38 degrees)
  and uses meshopt `PreserveFolds` (keeps thin two-sided parts). `Prune` stays off: on a low-poly room it deleted 8 of
  11 whole objects at a 20% LOD (Hausdorff 4.7%); without it the same LOD passed the close-up prop gate (0.44%,
  IoU 0.998, SSIM 0.993), and no tested mesh needed it to reach its share. Seam-preserving
  wins when it reaches the target; otherwise `Permissive` runs twice, with UV- and colour-seam vertices protected
  and without, and the protected pass wins whenever it reaches the share (open seams folded a scan boulder's UVs
  and swapped a monster kit's tile colours; the open pass's lower Hausdorff, 0.49 against 0.71% on the boulder, is
  not worth that). Vertex colours are weighted like UVs. The notes name the pass used. Before writing, folds (a face and its reversed twin,
  left by simplify) are removed when the input had none, and so are emptied parts. LODs are gated on
  share, validator, Hausdorff and topology; run `compare` on a LOD file from `stages/` when it will be seen close.
- **Deviation budget**: meshopt's error is a local bound, not a bound on how far the result moves. At error 0.08 a
  low-poly shed lost its porch roof (13.8% Hausdorff) and a kitchen its shelf props, while the record said the bound
  held. So `simplifyLadder` takes `maxDeviation` (% of the diagonal): it measures points sampled on the source
  surface against the result (`scripts/mesh_deviation.mjs`, the direction that sees deleted parts; it read 13.3% on
  that shed against PyMeshLab's 13.8%) and divides the error by 2, 4, 8, 16, 64 until the result fits. `--lod`
  passes its Hausdorff limit as the budget, so a LOD that would fail the gate is rebuilt at a lower error instead.
  A scene-wide limit still let a tavern's lanterns, cups and bottles turn into blobs (2% of the scene is a whole
  cup) and a red door lose its red, so the budget can also be `{ max, piece, colour }`: `piece` caps the p95
  distance in % of each sampled point's own connected piece (floored at 3% of the model), `colour` caps the % of
  the surface whose vertex colour moved by more than 0.1 (ties between coincident faces count as matched). When the
  open permissive pass breaks the budget, the seam-safe passes are tried at the same error before going lower. There is also
  pieces_broken (% of connected pieces where 3 of 8 own samples moved 5% of the piece or changed colour), the
  metric that ranked a tavern and a kitchen worst, as eyes did. The dataset packs use the plain 1, 1.5, 2% limits
  (chosen on comparison sheets); with them the 6% level landed at 6-74% of the triangles on 16 low-poly scenes
  (median about 22%). Use the object budget where small props are seen up close.

The pass ladder lives in `scripts/mesh_simplify.mjs`, a module with no side effects that takes the caller's
meshoptimizer and glTF Transform; a pipeline with its own packages imports it instead of calling glTF Transform's
position-only, seam-preserving `simplify()`, which stops far above its target on flat-shaded and scanned meshes (a
scan boulder stayed at

*(truncated for brevity)*

---


## 2. Universal close rules
*Source: `VisualxIntelligence` | signal=34.8*

**R2.1** WHEN you size a lockup -> DO follow layout.md R7.1 (wordmark ink .22-.38 W, modal .27-.28 W; icon .05-.14 W; gap .02-.06 W; centred at y .50) and leave ~95% of the frame empty -- *because* a small mark in a quiet field feels confident and leaves room for glow and motion (M920, M929, M932, M946, M973, M974).
**R2.2** WHEN you add copy to a lockup -> DO use at most one tagline (layout.md R7.3: one line, 0.05 H, light grey, under the name); most closes carry none (M929, M932, M946, M959) -- *because* the mark is the last thing, not a paragraph.
**R2.3** WHEN you end the film -> DO NOT fade the lockup out by default; end mid-motion, or on a one-frame placeholder (empty card/capsule/word), or on a hard cut to the next UI -- *because* the cut is the edit and the next scene inherits the momentum (M913, M916, M920, M929, M932, M938, M946, M959, M966, M969). **Condition:** a calm, reassuring or quiet brand may end calmly (about 22 of 51 human films do): a slow settle or a soft fade is right when it follows sustained motion, echoes the opening and the mark has already arrived by cause; never a fade because the film ran out of ideas, and never a long hold (R2.0, gate G3).
**R2.4** WHEN you must reach black -> DO fade only the last text phrase (linear 10 f), hold one fully black frame, then build the lockup (M920); never fade the lockup itself.
**R2.0 (HARD GATE)** WHEN you time the end -> DO keep the resolved end-card hold (lockup landed -> last frame) at **0.6-1.4 s** and the whole CTA beat at **<= 25 % of the film** (4 s of 16, 3.75 s of 15). Check the storyboard before building and `look.py`'s "end hold" after rendering. Slow contraction or drift does not make a 4-5 s hold acceptable (a test film held its end card ~4.5-5 s, ~30 % of 16 s, with only a slow contraction, and read as dead air). If the film must run longer, add a proof beat or a second CTA action (the line, then the URL), never a longer logo. -- *because* a mark registers in ~0.5 s and a name in ~1 s; everything after is the viewer waiting.
**R2.5** WHEN the lockup is resolved -> DO keep something alive for the whole hold: a creeping scale (1.008 -> 1.001 over 2 s, M959), an accelerating contraction in the last 0.2 s (M929), a flame sway +-1% W (M946), a sweep with a fixed period (0.708 s, M920), a flicker in the glow (M929), a 1-frame glitch on the top half only (M920) -- *because* a static logo reads as a slide; the one allowed static hold is 0.5-0.67 s after a settle (M959, M968).
**R2.6** WHEN you set hold times -> DO resolved lockup 0.6-1.4 s (M920 1.0, M932 1.2 + 1.2, M929 1.44, M968 0.67, M959 0.5 static after a 2.5 s settle) -- *because* a mark needs about 0.5 s to register and a name about 1 s (derived from the holds listed). The corpus has one longer alive-mark hold (M946, ~3.7 s); it is not licence to exceed the 1.4 s gate in any film (R2.0).
**R2.7** WHEN you place the CTA copy -> DO sit it in the centre band, x .40-.66, top y .41 (7% H em), the lockup directly below or left (avatar .02 W left of the first word); or the action object at (.50, .50): button .46 W x .19 H, prompt bar .71 x .13, typed line at baseline y .53-.56 with the send target .18 W to its right (M920, M949, M959, M969) -- *because* the action belongs where the eye already rests.
**R2.8** WHEN the film's ground is light -> DO flip to a dark sign-off on the cut (M929 #0F1013, M932 #120F13), with a halo wide enough to feel like a stage; when the last act was dark or glowing -> flip to flat white (M959); when the lockup is character-built -> pure black (M920) -- *because* an inverted ground with a hard cut gives the sign-off a "different room" feel; never a gradient crossfade. These are options, not a recipe: follow the brand's own surface (world.md), and give the end ground light or texture (the halo is the light) unless the brand is genuinely flat.
**R2.9** WHEN you build a close -> DO plan scenes that shorten, then let the last linger (tagline 1.7 s -> phrase 1.5 s -> icon 0.8 s -> wordmark 1.44 s, M929; cards fan 1.0 s -> logo 1.2 s -> name 1.2 s, M932), linked by hard cuts, no crossfade, no hold over 0.5 s before the last scene -- *because* acceleration into the sign-off makes it feel thrown at the viewer, then lingering.
**R2.10** WHEN the audio carries the name -> DO make the wordmark reveal complete 0.16 s before it is spoken (M926; sound-sync.md section 5) and land cuts on spoken words -- *because* the text should be complete when heard.
**R2.11** WHEN you enter a fina

*(truncated for brevity)*

---


## B. Motion and stillness
*Source: `VisualxIntelligence` | signal=33.0*

| # | Check | Pass when | Where to look | Fix |
|---|---|---|---|---|
| B1 | Any frame where nothing moves for > 0.6 s (18 f) outside a payoff hold or a designed breath? | The still-stretch report shows no run > 18 f except a designed breath (0.6-1.5 s, stated reason, before a payoff, with one living thing on it); payoff holds (readable list, number) <= 1.0 s (hero 1.2 s); the resolved end card <= 1.4 s (gate G3) and has something alive | Still-stretch report | Add drift (1.1-1.5 px/f along one axis), a slow shrink (0.82 per 0.6 s), a scrubber/caret/shimmer, a ground drift; or cut the hold |
| B2 | Overshoot used more than once? | At most one visible spring per film (about +4-6%), at the payoff; elsewhere only small late `popOver` leans (motion.md R1.10) | grep source for `back`, `elastic`, `spring`, `overshoot`; watch scale curves | Replace others with a plain ease-out; keep the best one |
| B3 | Does every entrance decelerate and every exit accelerate? | Entrances do 60-72% of travel in the first 4-5 f; exits speed up over 6-10 f | Three consecutive frames of one entrance and one exit | Swap ease curves per role (M1; motion.md section 2.1); never reuse one global ease |
| B4 | Is the whole piece one easing family? | At least four distinct curve roles are present (entrance, exit, counter, drift, stepped) | grep the ease names | Re-assign per role; counters stepped per frame, typing stepped, drift `cruise` |
| B5 | Do all staggers use uniform gaps? | Gaps vary (e.g. 3,2,2,2,2,2) and the largest gap is before the key word | Onset list from the source | Hand-author the gap list; lengthen the gap before the stinger by 3-4 f |
| B6 | Blur/smear grammar consistent? | Either no smear anywhere or smear on entering/leaving frames 0-1 everywhere (not mixed by scene) | Contact sheet for blurred frames | Remove smear from the minority scenes or add it to all |
| B7 | More than one clock? | One step rate per moment (all stepped on 2s, or all smooth); drawn items may be 12 fps under a 24 fps camera by design | Consecutive-frame diff in drawn vs camera layers | Align the step rates |

---


## Audit
*Source: `VisualxIntelligence` | signal=30.6*

Screenshots catch what you think to look at. A figure with pipes, cables and round parts also needs the geometry checked, because a cable through a duct or a part drawn over the thing in front of it is invisible at 1× and obvious at 4×. Wire `kit/audit.mjs` into the build (`kit.md`, section 12): helpers put into one `A.recorder(P, { order, spring })`, the build calls `A.settle(R, P)` and ends with `A.auditOrExit(R, P)`, then run:

```sh
node examples/raptor-engine/build.mjs --audit
```
```
clearance: 0 problems
clearance apart: 0 problems
terminals: 0 ends not on a mount
loose ends: 0
screen folds: 0
support: 0 unsupported solids · 0 hanging tubes · 0 sunk pairs
depth order: 0 problems
through in mid-flight: 0 pairs
self-overlap: 0 chunks whose outline crosses itself on screen
wobble: 0 smoothed profiles whose slope turns between its ends
saddles off their host apart: 0
stand-in shapes: 0 items whose recorded shape covers too little of what it draws
crowding: 0 pairs where a bend or end touches another line on screen
free ends apart (marked free, not failing): 35
audit · 80 tubes · 267 solids · 478 items · 1119 depth states · 1707702 overlaps · 4292 order rules · 151.9 s
audit passed
```
It prints `audit passed` or `audit failed: n problems` and exits non-zero on any failure. Every line counts, including what happens in mid-flight and `items with no shape`, except two lists that are there to be read: `in passing` and `free ends apart`. Depth order and pass-through (tube against everything, and solid against solid) are both checked on the same replayed frames: every frame of the springs opening and closing until they settle, every frame of a reversal 8 ms either side of each stagger boundary (`reversalsOf`: 0.027, 0.043, 0.062, 0.078 … 0.393 s on the Raptor's 35 ms stagger), and the prefix states (`prefixStates`). Depth uses every fourth of those frames. How to read and fix each line:

| Line | Meaning | Fix |
|---|---|---|
| `through A × B  clearance -2.4` | Tube A intersects B over that arc-length span. | Reroute A round B with about 1.5 radii to spare, or move B. Only the shape A's end rim sits on is excused, and only within a radius or so of that end. |
| `close A × B  clearance 0.2 < 0.6` | A passes B with less than half its radius to spare. | Nudge the route; widen harness lane spacing. |
| `clearance apart: through share 1 …` | In the apart state a tube passes through something. | Change that assembly's explode vector. |
| `terminals: A end 1.40 from B (rim -1.1…1.3)` | A's end, or the rim of its end flange, doesn't sit on its mount: it floats, it is tilted, or the flange is wider than the boss under it. | End the route exactly on the surface, along the surface normal; make the boss at least as wide as the flange; on a curved body seat the flange on a saddle pad. A cable never ends on a clamp. |
| `loose ends: share 1 A end touches nothing that moves with it` | Apart, the end hangs in the air: nothing of another owner moves with it (its own flange or shell doesn't count). | Give it a mount that moves with it, or, if it is meant to come off (a flanged duct, a connector on another assembly), mark it `free` so it is listed under "free ends" as a choice. |
| `self-overlap: A:3 its outline folds back on screen` | One chunk's outline crosses itself: the line turns on a screen radius under its own half-width (a leg pointing at the viewer that turns near a port). | Leave the port through an elbow ball (the Raptor's `elbow`), give the turn more straight leg, or bend in a plane that faces the viewer (the Raptor's `sideOn`, `craft.md`, section 8). |
| `wobble: A dr/ds turns at s = …` | A profile smoothed from typed knots has a slope that plateaus and reverses, so its tone bands staircase. | Give it an analytic `r(s)` and pass `smooth: { slope }`. |
| `saddles off their host apart: A (piece) is cut to B (host piece)` | A saddle pad flies off with another assembly, showing its cut base. | Give the pad to the host's assembly; the moving pipe leaves its flat face. |
| `solid  state  A × B  sunk 1.81 deep` | Two solids of different assemblies pass through each other in that frame. | As for a tube: fix the order or the vectors, or open the gap under an overhang. |
| `screen folds: A turns 150° on screen for 78° in 3D` | The route doubles back on screen and reads as a cusp. | Route the leg before the turn sideways on screen. |
| `screen folds: A turns 110° on screen round a 0.4 px bend` | A visible bend pinches to a point: its f

*(truncated for brevity)*

---


## v2 round 7
*Source: `echris6` | signal=30.0*

The round-6 critique scored both variants 7 with three defects: ghosted slow motion on Wasted's tumbling SUV and rifle (3.4–4.3 s), clipped and torn whites in Wasted's grade (1.6–2.2 s), and an overshooting light key in Busted (a 200×120 px blue blob around the bar and a smudge on an officer's chest). Its biggest gap: the hit is professional, the hold isn't, the ribbon is too faint to read, and the bars are dead. The concept and the hit are kept; this round fixes the hold.

**Defect: Wasted's double images. Fixed at the source, not the interpolator.** I pulled the source frames at the critic's times. From source 2.70 s on, the game's own motion blur smears the tumbling SUV and the rising rifle into ghosted double edges, and r06's 0.30x bake spent comp 3.4–5.0 stretching exactly those smeared frames (source 2.66–3.14). No interpolator can un-smear a frame; ffmpeg `minterpolate` (the critic's suggestion) was r03/r04's engine and tore worse.
- The slow segment now covers only sharp source: 1.70–2.62 s.
- To keep 0.3x at the hit and still stop before the blur, the hit moves back 0.3 s in the source: the lead is s119 vertical from 0.5 s (re-run through `paintout.py`), and the cut lands on source 1.7 s (the SUV taking fire, sparks off the bumper). The slow part now tells the whole arc: sparks, the swing towards camera, the flip onto its side with "083".
- `slowflow.py` got a **ramp** option (`… 0.2:2`): the rate eases from 0.32x at the hit down to 0.20x, so the death-cam keeps slowing as the SUV goes over.
- I tried 0.30 → 0.09x on the original window first. It stopped before the blur, but 9–11 in-betweens per source frame on a 30° rotation melted the SUV body at the hero time, so it was dropped.
- The 16:9 master's reticle sits on the sparks from 1.6 to 2.0 s, where the old fixed delogo box missed it. `paintout.py` got a `scale` argument (0.62 for the master's smaller ring), and `assets/clips/w0-s119-master-clean.mp4` is the painted master the bake reads.

**Defect: Wasted's torn whites. The grade, plus the bake.**
- The grade is the critic's: contrast 1.3 → 1.15, brightness 1.06 → 1.0, and a shoulder curve `[0,.06,.16,.28,.40,.52,.63,.73,.82,.89,.94]`. Road paint and smoke keep their texture; nothing clips to flat white.
- The torn edges were mostly the bake, though: during the camera whip at source 2.07–2.20 s (up to about 140 px a frame), the per-pixel anti-ghost pick chopped the white crosswalk line into chunks. Three changes to `slowflow.py`:
  - **Motion-adaptive pacing** (`… 2`, the 9th argument): each source pair's share of the output shrinks with its smoothed 90th-percentile ground motion, so the whip plays through fast (a natural speed ramp) and the calmer flip gets the time back. The overall rate is unchanged.
  - **A camera layer:** a RANSAC homography per pair, fitted on the ground rows. Where camera-only warps line the two frames up better than the local flow, it is used instead.
  - **Softer seams** on the anti-ghost pick (blur σ 2.5 → 5).
- Small torn flecks of road paint remain on 2–3 frames around 2.6–2.9 s, at the band's bottom edge; see Unresolved.

**Defect: Busted's light key. Rebuilt.** `lights.py` no longer keys "bright, saturated, blue" over a tracked row band (that took in the capture's own lens flare, a 140×80 px saturated oval while the bar fires, plus the round flare ghosts on the officers).
- Blue now passes only inside per-emitter line boxes. Each frame finds white-hot cores (value ≥ .92) with a saturated blue flare around them (the roof bar, plus the rear-deck light in the back window, which is a real emitter). Each core is clamped to its own line: the row where it is widest ± 14 px, across its columns ± 12 px. The boxes are averaged over 3 frames, so the clamp doesn't jitter.
- Inside a box, each pixel keeps its own hue. The white-hot line stays white and its rim goes police blue: a light bar, not a blob.
- The halo is tight: σ 6, capped at .32 and clamped to within 26 px of the box (was σ 11, capped at .5, unclamped).
- The flare ghosts are never white-hot, so they never pass. The officer's chest is plain mono.
- Red (the tail lights) keeps its key, now with a 40 px minimum blob area, which drops stray specks.
- Checked on a multiply preview of every 8th frame and in the render at 1.5–2.1 s: a crisp blue bar, no oval, no chest smudge.

**Ribbon: it reads.** `#strip` is now a .82 flat core with stops 0 / 4 / 10 / 90 / 96 / 100% (was .68 with a 16% feather), and `stripH` 250 → 210. Both wor

*(truncated for brevity)*

---


## Round 3
*Source: `echris6` | signal=30.0*

Critic: V0 8/10, V1 7/10 (both won the blind pick). One defect, which was V1's pill contrast. The biggest gap was that V1 didn't read as one composed object: the cards had ragged right edges, and the "Video reply" payoff landed after the motion had settled, in a small pill.

**Defect fixed: the pill contrast, decided by a rule rather than a darker gradient.** White on the #FE8E4E→#FEB747 end measured about 1.7–2.3:1. The critic's own option (end the gradient at #FE8E4E) still measures 2.3:1 there, because white on #FE8E4E is about 2.28:1. So the filled pill now carries **ink** (#0B0B0E) type and an ink play glyph. That is the same rule as the V0 avatar letter (round 1): *the sunset fill always carries ink type*. Ink measures about 6.2:1 on #F84FA4 and more than 8:1 on the orange and amber stops, so the full pink→amber core can stay. The fill is now a 90° sweep (`#F84FA4 0% → #FE8E4E 62% → #FEB747 100%`) with a faint white inner hairline. The unpressed "Reply" stays white on glass.

**V1 is one list (biggest gap).**
- Every card now has the same width, `CONFIG.variants["1"].stackWidth` (700 px), set inline from CONFIG. It replaces `max-content`, so the three cards share both edges.
- The stack is **centred** in the safe zone (x 154–854), not left-anchored. A fixed width narrower than the safe zone looked lopsided pinned to x 74.
- The transform origin moved from the left centre to the centre. The docked pick grows symmetrically to exactly x 74–934, at 860/700 = 1.23x, so the comment renders at 54 px and the pill at 74 px.
- The third comment changed from "Nov 19 can't come fast enough" (2 lines at 700) to "counting down to Nov 19" (still the confirmed date). All three cards are now one line and the same height, so they read as uniform rows.
- `.cm-text` gets `text-wrap: balance`, so a creator's longer comment wraps evenly instead of leaving an orphan.

**V1 payoff tied to the tap.**
- `timing["1"]` is now `{ pick: 1.0, swap: 1.2, dock: 1.6 }` (swap was 2.25). The press (pill scale 0.9 → 1, back.out) and the fill land on the same beat as the label change. The label goes from "Reply" to ink "▶ Video reply".
- The dock and un-blur at 1.6 s are the result of the tap, not a separate beat afterwards.
- The pill grew from 52 to 60 px tall, with 30 px text (an 800 weight for the answered label).
- The label change is ordered so it never spills over the edge. The pill widens with a 0.22 s power4.out (about 90% wide by swap+0.1), and only then does the ink label fade in. In the first pass the label faded in while the pill was only about 34% wider, and for about 2 frames it read "Video repl" with the tail over the dark card. I checked frame by frame between 1.17 and 1.40 s.

**V1 tap ring removed.** The 3 px white 120 px circle read as a screen-recording touch dot. The press is now the pill's scale dip plus a 0.1 s `rgba(255,255,255,.25)` inner flash (`.pill-flash`, 0.03 s in and 0.07 s out).

**V0 entrance pops out of its tail.**
- The opacity goes 0 → 1 in 0.03 s from `in` 0.07 (moved from 0.08). The first visible frame (0.1 s) is therefore already at full white, and the milky half-transparent frames are gone.
- The scale goes 0.86 → 1 with back.out(1.5) over 0.42 s. The transform origin is on the tail (84 px, card height + 12 px), so the sticker grows out of its tail as the real sticker does.
- The avatar pops 0.6 → 1 (back.out 2.2) 0.05 s later.
- The label and words are no longer faded separately: the sticker arrives complete.
- Docking now scales about the tail origin. The dock tween adds a computed x/y offset, `dx = (w/2 − ox)(1 − s)` and `dy = dockTop − top0 − oy(1 − s)`, so the top centre still lands on (centre, dockTop 290) exactly as before.
- The tilt, dock position and 92 px type are unchanged. The critic named no defect in them.

**Both, plate mode: the loop no longer jumps.** The scrim ramps in with `tl.fromTo('#scrim', {opacity: 0}, {opacity: 1, duration: 0.18})` from 0 s. The first frames are clear footage that dims under the sticker, and that matches the clear last frame. With `bg: "none"` the scrim is still `display: none`. A transparent V1 render confirmed alpha 0 at the frame corners and 0.84 on the docked card.

**Kept on purpose.**
- V1 still uses plate p06 (Lucia at the gate) rather than the suggested p01/p07, because of the "is that Lucia??" match from round 1.
- V1 still docks above the caption zone (dockBottom 1440).
- The V0 hook-zone dock and its -1.5° tilt stay.
- The docked hold stays static, as a

*(truncated for brevity)*

---


## Polish round 4 (critic r03: v0 8, v1 7)
*Source: `echris6` | signal=29.4*

- **[defect] v1 subline stuck at the 30 px floor.**
  - The fit measured the `display:block` `.sub`, which is always 1080 px wide, so the loop always fell to 30 px.
  - `.sub` is now `display: table; margin: 16px auto 0`, which shrink-wraps the text, so the fit measures the words. The size comes from a new CONFIG field, `subSize` (44).
  - The round 2 setting is kept: 44 px / 700 / 0.22em. That wasn't a critic taste call, and the PS5 card's subline isn't wide-tracked, so I didn't adopt the suggested 46 / 600 / 0.32em.
  - Render check (r04 hero): the subline cap height is 32 px against the headline's 60 px (53%; r03 was 22 px), spanning x 350–730.
- **Hidden defect found while measuring: measure ≠ paint.** See "Measure with the face that paints". It explains the critic's 26 px / 18 px marker numbers. It also explains why the r03 caps line was drawn wider than its own fit (x 155–924 at the hero).
- **v1 biggest gap: no accent beat.**
  - The keyword now arrives white with its line. The sunset wipes in at 0.64 s as its own beat, with a 1.06 punch.
  - The background is a 300% image: sunset, then a soft amber → white edge, then white, slid from 56% to 0%. Every in-between frame is sunset or a sunset/white tint.
  - The round 3 "muddy keyword" fix still holds: the wipe starts after the line is fully opaque, so there's no amber-over-dark brown.
  - Checked frame by frame (n 19–27): white at 0.633 s, "NO" lit at 0.667 s, the full word at 0.733 s, settled by 0.8 s. At the peak scale the word's left edge is x 145, inside the safe zone.
- **v0 marker crowding.** The chip overhang went from 0.12em to 0.08em. The keyword margin went from 0.06em on both sides to 0.06em only where it meets another word.
  - I didn't use the suggested 0.14em margin. With the chip not yet drawn, it showed a visible double word-space during the entrance.
  - Render: the gap from the marker to "noticed" is 23 px, about twice the marker's side padding.
- **v0 marker nesting.** `chipInset` went from 14 to 16, so the radius is now 12 (28 − 16), as suggested.
  - `padX` went from 0.5 to 0.33em (see Key design decisions). Without that, the corrected font measurement would have widened the side rim to 34 px.
  - Render: the rim is 23 px at the side and 15–17 px top and bottom (r03: 26 / 14).
  - `chipPadMin` went from 0.09 to 0.06em, which keeps the bands at 132 px instead of 137. The "nobody" ink still sits 7 px above and 7 px below inside the chip (render y 399–485 in 392–492).
  - `top` went from 256 to 244, so the hook still ends at y 640.
- **v0 entrance and exit seams.** These weren't in the critique, but a frame-by-frame check found them.
  - The r03 stagger (0.06 s apart, 0.24 s each) opened the next band before the band above had finished. From about 0.25 to 0.37 s the plate showed through as a strip between bands, and the exit had the same problem.
  - Both are now one continuous edge (see Motion). Checked on frames n 5–16 and n 193–204 of the r04 MP4: one connected piece on every frame, solid white, and the outline never changes shape.
- **v1 caps tracking.** Changed from −0.012em to +0.01em, matching the neutral-to-open tracking on Rockstar's "IMMERSE YOURSELF" / "PLAYSTATION 5 FEATURES" cards. The fit is now 82 px with the real face.
- **v1 transparent export.** `scrimNone` went from 0.28 to 0, so `bg: "none"` is clean (checked: alpha 0 at the top of the frame). 0.28 is documented as the opt-in for pale footage.
- **Kept:** the merged 28 px outline, the clip-rect reveal, the ink-on-chip keyword, the 0.6 s v0 marker beat, p01/p04, the caps fade-and-settle, and hero time 2.0 s.

---
