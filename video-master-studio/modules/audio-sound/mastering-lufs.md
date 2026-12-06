# audio-sound — Mastering Lufs

Moved: canonical content is in C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/editing/modules/mix-master.md.

Non-project fragments not merged:

## 8. 已做的自检（我听不到声音，全部靠数据）
*Source: `VisualxIntelligence` | signal=24.2*

**验证了什么**
1. **音高**：全部 97 件采样乐器的每个采样都用 yin 测过基频，写进 `index.json`；按八度一致性投票修正了文件名的八度约定（VSCO/VCSL 多数 +12，Karoryfer −12，定音鼓用频谱主振动模）。61 件乐器的首音**单独渲染后用 librosa.pyin 抽查：59/61 在 ±50 音分内，通过者中位偏差 +3.7 音分、最大 16 音分**；2 个“失败”都是已知且核对过的：管钟（虚拟音高，频谱 2:3:4 分音确认击音正确）、`organ`（16′ 音栓，基频低八度）。在成片混音里直接抽查同样 61 个首音：57/61 通过，另外 4 个（钟琴、管钟、二胡、班卓）是被上一件乐器的余音干扰或虚拟音高，单独渲染/频谱核对均正确（钟琴单独渲染频谱峰 = D6 +12 音分）。
2. **物理建模**：11 个预设 × 2–3 个音高全部 pyin 命中（±1 音分内）；古琴 `bend` 的 pyin 轨迹与设定一致（0.8→1.4 s 从 50 滑到 52）；泛音音高正确；琵琶轮指实测 13.3 次/秒（设定 14）；三味线 sawari 开/关的持续段频谱重心 2030 Hz / 1500 Hz；衰减时间 guqin≈4.3 s、pipa≈2.1 s、shamisen≈0.9 s、banjo≈1.0 s（-30 dB 外推的 T60）。
3. **成片数值**：85.5 s、48 kHz 立体声、无 NaN/Inf、峰值 −2.0 dBFS、0 个削波样本；0.5 s RMS 中位 −24 dBFS。
4. **长音延长**：小提琴组/大提琴组/长笛/小号/圆号/单簧管/双簧管/手风琴/风笛/二胡/萨克斯/管风琴渲染 14–25 s 长音，延长段无静音洞、电平与原录音一致（见上条数据）。
5. **所有乐器**都实际加载并渲染过一次（无异常、无 NaN），所有打击变体各打一次，峰值已按变体归一到 ~0.4。

**没法验证的**
- 主观音色是否"像"、混音是否好听、力度层切换是否平滑、延长拼接处是否有可闻的相位/音色跳变——只能靠数据间接判断，建议第一次用时自己耳朵听一下（每件乐器弹一个小动机即可）。
- 物理建模的"民族味"（古琴的松沉、三味线的 sawari 质感）只按物理参数和频谱趋势调过，没有和真实录音做听感对比。
- 微分音、超出采样音域 ±6 半音以上的移调音色。

---

---


## Done when, checked against the original brief
*Source: `qualixar` | signal=23.4*

| Requirement | Status | Evidence |
|---|---|---|
| final.mp4 1080x1920, 30 fps, exactly 15.0 s, H.264 + AAC | met | `check_delivery.sh --size 1080x1920`: h264, yuv420p, 1080x1920, 30/1, duration 15.000000s, aac 48 kHz stereo, -14.0 LUFS, true peak -1.5 dBTP. Result: PASS |
| Background #101114, text #F7F5F0, accent #FFB224, Space Grotesk Bold | met | CSS tokens in `index.html`. Stills show Space Grotesk loaded from `vendor/fonts` (its flagged "1" and open "y" in `t_005.50s.png`, `t_003.00s.png`), not a fallback face |
| Every line spelled exactly | met | Read in `checks/t_001.00s.png` ("Your animations feel cheap?", set on three rows), `t_003.00s.png` ("3 rules." / "15 seconds."), `t_005.50s.png`, `t_008.50s.png`, `t_011.50s.png` (rules 1 to 3, one row each) and `t_014.50s.png` ("Save this.") |
| First frame (0.0 s) already shows the hook text, and it is moving | met | `checks/t_000.00s.png` shows the full hook (ink x 206-743, y 655-957). `t_000.10s.png` differs: y 651-953, so it has drifted 4 px up in 0.1 s (power2.out drift from t = 0) |
| Hook at 96 px, "3 rules. 15 seconds." at 80 px, "Save this." at 120 px | met | `index.html`: `#t1` 96 px, `#t2` 80 px, `#t6` 120 px. Rules are 60 px (the brief gives no size) |
| Stills at 1.0, 3.0, 5.5, 8.5, 11.5, 14.5 s: all text and the dot inside the safe box | met | `bounds.py --safe top=288,bottom=672,left=64,right=192`, inside = true on every one. Boxes: 1.0 s x 206-743, y 629-931; 3.0 s x 250-698, y 694-843; 5.5 s x 193-756, y 543-787; 8.5 s x 222-771, y 543-787; 11.5 s x 148-802, y 543-787; 14.5 s x 199-750, y 723-810. Also true at 0.0 s, 4.3 s, 8.6 s (dot right edge x 885 of the 887 limit) and 14.9 s |
| Every line at most 824 px wide, centred in the box | met | Ink widths (`bounds.py` per line): hook rows 204, 504, 538; "3 rules." block 449; rule lines 564, 508, 655; "Save this." 552. Widest is 655. Ink centres fall at x 474.5-475 against the box centre 476 |
| Rule 1 eases out: at 4.6 s the dot has covered more than half | met | `t_004.60s.png`: dot centre x 398.5. Start centre 86, rest centre 475.5, so it has covered 312.5 of 389.5 px = 80 % (power3.out at one third of the way predicts 80 %) |
| Rule 2 eases in: at 7.8 s the dot has covered less than a fifth | met | `t_007.80s.png`: dot centre x 480.5, rest 475.5, end 865.5. It has covered 5 of 390 px = 1.3 % (power3.in at one third predicts 1.2 %) |
| Rule 3 is linear: 10.5, 11.0 and 11.5 s show the same 90 degree step (within 5) | met | Dot centres (orbit centre 475.5, 767.5): 10.5 s (555.5, 767.5), 11.0 s (475.5, 847.5), 11.5 s (395.5, 767.5). Angles 0.0, 90.0, 180.0 degrees: each step 90.0. Orbit radius 80 px (a 160 px circle) |
| "Save this." fully on screen and unmoving from 13.3 s to 15.0 s | met | Ink box x 199-750, y 723-810 at 13.3, 14.0, 14.5 and 14.9 s, identical to the pixel. `freezedetect` reports a freeze from 13.13 s to the end. Fully on screen at 13.3 s (`t_013.30s.png`) |
| Captions: none | met | No caption layer in `index.html`; the only text is the six lines |
| Sound: quiet bed with a tick at 2.0, 4.0, 7.0, 10.0, 13.0 s | met | Level above 1.5 kHz in a 0.1 s window: 1.5 s -35.8 dB, 2.0 s -3.8, 3.0 s -37.9, 4.0 s -2.6, 5.5 s -21.1, 7.0 s -2.7, 8.5 s -14.0, 10.0 s -3.7, 11.5 s -11.9, 13.0 s -4.0, 14.0 s -21.2. Each tick is 10 dB or more above the bed around it |

---


## 9. Navigation Patterns (HIGH)
*Source: `AThevon` | signal=22.3*

- `bottom-nav-limit` - Bottom navigation max 5 items; use labels with icons (Material Design)
- `drawer-usage` - Use drawer/sidebar for secondary navigation, not primary actions (Material Design)
- `back-behavior` - Back navigation must be predictable and consistent; preserve scroll/state (Apple HIG, MD)
- `deep-linking` - All key screens must be reachable via deep link / URL for sharing and notifications (Apple HIG, MD)
- `tab-bar-ios` - iOS: use bottom Tab Bar for top-level navigation (Apple HIG)
- `top-app-bar-android` - Android: use Top App Bar with navigation icon for primary structure (Material Design)
- `nav-label-icon` - Navigation items must have both icon and text label; icon-only nav harms discoverability (MD)
- `nav-state-active` - Current location must be visually highlighted (color, weight, indicator) in navigation (HIG, MD)
- `nav-hierarchy` - Primary nav (tabs/bottom bar) vs secondary nav (drawer/settings) must be clearly separated (MD)
- `modal-escape` - Modals and sheets must offer a clear close/dismiss affordance; swipe-down to dismiss on mobile (Apple HIG)
- `search-accessible` - Search must be easily reachable (top bar or tab); provide recent/suggested queries (MD)
- `breadcrumb-web` - Web: use breadcrumbs for 3+ level deep hierarchies to aid orientation (MD)
- `state-preservation` - Navigating back must restore previous scroll position, filter state, and input (HIG, MD)
- `gesture-nav-support` - Support system gesture navigation (iOS swipe-back, Android predictive back) without conflict (HIG, MD)
- `tab-badge` - Use badges on nav items sparingly to indicate unread/pending; clear after user visits (HIG, MD)
- `overflow-menu` - When actions exceed available space, use overflow/more menu instead of cramming (MD)
- `bottom-nav-top-level` - Bottom nav is for top-level screens only; never nest sub-navigation inside it (MD)
- `adaptive-navigation` - Large screens (≥1024px) prefer sidebar; small screens use bottom/top nav (Material Adaptive)
- `back-stack-integrity` - Never silently reset the navigation stack or unexpectedly jump to home (HIG, MD)
- `navigation-consistency` - Navigation placement must stay the same across all pages; don't change by page type
- `avoid-mixed-patterns` - Don't mix Tab + Sidebar + Bottom Nav at the same hierarchy level
- `modal-vs-navigation` - Modals must not be used for primary navigation flows; they break the user's path (HIG)
- `focus-on-route-change` - After page transition, move focus to main content region for screen reader users (WCAG)
- `persistent-nav` - Core navigation must remain reachable from deep pages; don't hide it entirely in sub-flows (HIG, MD)
- `destructive-nav-separation` - Dangerous actions (delete account, logout) must be visually and spatially separated from normal nav items (HIG, MD)
- `empty-nav-state` - When a nav destination is unavailable, explain why instead of silently hiding it (MD)

---


## On-screen text
*Source: `AmirSbss` | signal=22.1*

| Time | Text | Source |
|---|---|---|
| 0–3.6 | Why does spotlight check its own videos? | The user's brief, "Why spotlight checks its own videos", as a question (authored hook) |
| 3.7 | 01 · Measured | Chapter label (authored), from quality-bar.md heading "## Measured" |
| 3.85 | It measures every render | Authored chapter title; README.md "renders, measures the result"; quality-bar.md "`footage.py check` measures the first block" |
| 6.45 | Frozen time · ≤ 1 s per 30 s | quality-bar.md, Measured table: "Frozen time \| ≤ 1 s per 30 s; …" |
| 7.35 | Loudness · −14 LUFS | quality-bar.md: "Loudness \| −14 LUFS integrated (±1); …" |
| 8.4 | Frames · Exactly duration × 30 | quality-bar.md: "Frames \| Exactly duration × 30" |
| 10.15 | README demo · frozen | check-readme-demo.json is the README demo's check (its `file` is examples/demo/video.mp4; the path is not shown) |
| 10.3 | Bar chart: Frozen "0.8s", Budget "0.72s" | check-readme-demo.json `frozen.total` 0.8, `frozen.budget` 0.72; the strings "0.8s" / "0.72s" are verbatim from its `warnings[0]` |
| 12.9 | frozen 0.8s, over the budget of 0.72s (1s per 30s) | check-readme-demo.json `warnings[0]`, verbatim (a warning: `failures` is `[]`) |
| 18.4 | 02 · A draft | check-brag-draft.json (file name: a brag draft) |
| 18.55 | The numbers passed | Authored title for check-brag-draft.json `failures: []`, `holds: []` (it has one warning, about loudness range, so not "every check") |
| 18.8 | "holds": [] / "failures": [] | check-brag-draft.json `frozen.holds` and `failures`, verbatim |
| 25.9 | Critic · round 1 | critic-round-1-brag.md title "Critic 1: …"; it reviews the same render as check-brag-draft.json (its Sound section quotes "-14.0 LUFS, TP -2.4, LRA 1.4", the draft's numbers) |
| 26.05 | A critic sees the rest | Authored chapter title; README.md "has a second agent critique it before you see it" |
| 26.4 | Dead air in the hook. | critic-round-1-brag.md, §3: "**Dead air in the hook.**" |
| 29.9 | The same words appear twice | critic-round-1-brag.md, §1 S2: "The same words appear twice, in two serifs." |
| 31.3 | Five of eight are buried · effects | critic-round-1-brag.md, §3 Effects: "But five of eight are buried, in-band against the bed" (capitalised) |
| 34.3 | Verdict | Authored label for the critic's closing verdict line below |
| 34.65 | ONE MORE PASS. | critic-round-1-brag.md, last line: "**ONE MORE PASS.**" |
| throughout | Source: <file> (under each claim) | The input file each claim on that screen is quoted from, named as in `inputs/` |
| 36.95 | 03 · The loop | Chapter label (authored) |
| 37.0–46.3 | Render → Measure → Fresh critic → Fix → (back to Render) … SHIP | README.md "How it works": "After the render, a fresh agent that didn't build the video looks through its frames and measurements and writes down what's wrong. The builder fixes those things, and another fresh agent confirms the fixes."; critic.md "Stop at SHIP" |
| 43.5 | 3 rounds max | README.md "This goes on for up to three rounds."; critic.md "At most 3 rounds." |
| 48.35 | A video ships only after it passes its own checks | README.md, Ground rules, verbatim (sentence continues ": nothing sits still …") |
| 48.9 | README.md · Ground rules | file and heading |
| 53.05 | spotlight | README.md title |
| 53.35 | github.com/AmirSbss/spotlight | The user's request ("End on github.com/AmirSbss/spotlight"); README.md install lines name `AmirSbss/spotlight` |
| 53.2 | Point your AI agent at a website, some footage or a topic, and get back a finished short video. | README.md line 3, verbatim |
| backdrops | the scrolled files | README.md, quality-bar.md, the three check JSONs (keys loudness/frozen/warnings/failures only), README minus its badge, image and examples/ link lines, critic-round-1-brag.md, rendered verbatim |

---


## 3.6 Acting (frames @30)
*Source: `Harishisonline` | signal=20.2*

- Anticipation 3-5 f before every big move; overshoot 10-15% then settle 4-6 f.
- Head leads body by 2-3 f; eyes lead head by 2 f on looks.
- Shock: 2 f hold, 4 f snap back (head + shoulders up 8 cm), eyes pop to circles on frame of snap.
- Run cycle: 12 f per stride (2.5 strides/s), arms pump +/-60 deg, body lean 10-15 deg, 2-3 cm bob.
- Cry: shoulder shudder 3 Hz amp 2 deg, tear drop decal slides over 20 f.
- Laugh (chief): head tilt back 15 deg, torso bounce 4 Hz, eyes closed arcs.
- Every character always has idle breath (chest scale 1.00-1.02 over 75 f) and blinks every 2-4 s.

---


## 人声和出镜视频
*Source: `Azure12355` | signal=19.2*

```sh
SRC=<录制原件>.MOV
# 人声：先测响度，增益调到 −19 LUFS（ep26：原片 −22.7 LUFS → +3.6 dB）
ffmpeg -nostats -i "$SRC" -vn -af ebur128 -f null - 2>&1 | grep -E '^\s+I:'
ffmpeg -y -i "$SRC" -vn -af "volume=<增益>dB,alimiter=limit=0.8:level=false" -ar 48000 -ac 2 -c:a pcm_s16le public/audio/<期>/voice.wav
# 出镜视频：居中裁方形、720×720、30fps、H.264、去音轨（小窗静音，人声只走 voice.wav）
ffmpeg -y -i "$SRC" -an -vf "crop='min(iw,ih)':'min(iw,ih)',scale=720:720,fps=30" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -movflags +faststart public/footage/<期>/host.mp4
```

人物不在画面正中时，把 `crop` 的 x / y 偏移写上（`crop=w:h:x:y`），保证脸在方框上三分之一。

---


## Sources
*Source: `VisualxIntelligence` | signal=18.8*

- Envato, *UI sound design with AI* — LUFS targets by class, duration bands, mono, the 0–5 ms trim.
- Toptal, *A Quick Guide to Designing UX Sounds* — the 300 ms-over-animation rule; mid-range guidance.
- uisfx.com, *UI Sound Design* — subordinate to speech, urgency by timbre not volume, one-shots vs loops.
- EBU R 128 (−23 LUFS, −1 dBTP max) and streaming practice (≈ −14 LUFS): platform reference levels, not what launch films ship at (medians −18.1 LUFS for 28 Skale client films and −18.4 for 18 acclaimed films, measured by AgentsORG 2026-09-28, `docs/research/launch-films/`).
- Related: [[duration-table]], [[sound-palette]].

---


## sources
*Source: `GODGOD126` | signal=18.3*

本片：手把手复刻 Vibe 知识大赏 · 完整 HTML 视频，150 秒。
原声与人物：10月27日(1).mov 的既有129.033秒精剪媒体；Astra 修正版单行字幕。人声音轨增益设为+3 dB（相对于原口播音轨，送入既有混音限幅前）；口播剪辑和内容不变，结束时改为姓名与结语的大字排版。
口播背景音乐：用户提供的 D:/AI启蒙课/营销/素材/通用bgm.mp3，使用前129.033333秒，素材增益+10.7 dB，开头0.65秒淡入，127.55–129.033333秒淡出；本地依赖 assets/bgm-voice-bed.wav，48kHz双声道PCM。该素材文件实测平均-19.0 dBFS、综合响度-17.8 LUFS、真峰值-4.4 dBFS；按最新试听反馈，播放时音乐轨再降低10 dB，送入混音前平均约-29.0 dBFS。此曲在口播结束时停止，129.9秒开始的完整马里奥演示不叠加此BGM。
开场六作品与后续举例：本项目 Anthropic、西游记、奥卡姆剃刀、黑洞、减肥的真相、马里奥剪辑台。原项目不修改；奥卡姆、马里奥使用已有 960×540 / 30 fps 视频缓存。
86种风格：Futurepedia / AI Style Atlas，来自所选 Skill 的已归档原始视频和封面。https://www.futurepedia.io/resources/ai-style-atlas/view
86个真实视频分别缩小后合成一条 1920×720 / 30 fps、8秒动态素材；每张卡片对应独立原视频。最终只解码这一条视频，所有飞入位置由主时间轴控制。
具体参考：013 Product Launch Reveal、046 Glassmorphism UI、083 International Typographic Style；内容演示还使用 021 Ukiyo-e Woodblock 的原始视频、提示词摘句、源代码片段和各风格原始封面。
四张热度截图来自相邻项目 用codex做出opus5.5/素材；图中数字为爱心数，不作为已验证播放量。1000万是口播表达的概念动画，不是六个作品的实际指标。
Codex 图标：依用户要求采用官方 ChatGPT 黑色结形图标。本机 OpenAI 官方应用 app.asar /webview/assets/openai_logo_regular-ceb75a1754fa.svg，原样保存为 assets/chatgpt-logo.svg。
Codex 操作画面为重绘演示，非真实操作录屏。模型胶囊、向上展开菜单与输入框参照当前官方图；按口播显示 GPT-6 Astra · Max，不展示企业专属 Daybreak 开关。
官方模型选择器：https://developers.openai.com/images/codex/daybreak/daybreak-model-picker-v2.webp
官方界面资料：https://learn.chatgpt.com/use-cases/getting-started-with-daybreak-blue
官方 Skills 入口与调用方式：https://learn.chatgpt.com/docs/build-skills
官方桌面产品选择器：https://learn.chatgpt.com/docs/use-chatgpt
GitHub 卡片为 2026-10-27 实际公开页面截图，原图保留；网址：https://github.com/GODGOD126/opus-5-5-86-styles-in-motion
440 MB 沿用原口播对 Skill 大小的表达；选题段不使用虚构流量数据。
壁纸：此前经确认的 Codex ImageGen 原生米白苹果风格壁纸，未重新生成或编辑。
粗圆大字：阿里妈妈方圆体 VF 完整可变 TTF（1.001，7043 字形），wght 700 / BEVL 100，并用同色描边强化饱满度；未修改字体文件，口播字幕字体不变。
字体官网：https://www.alibabafonts.com/#/more
字体文件镜像：https://github.com/huiikeung/jsdelivr/blob/main/AlimamaFangYuanTiVF-Thin.ttf
字体授权：https://www.yuque.com/alimama_ai-font/vfse9w/fco5g1gifud8lls2?singleDoc
音效：本地 sound-kit.js 合成库；按甩出、落位、文件汇聚、点击与关键切换编写独立时间表。无逐字提示音、循环装饰音或逐个86卡片的敲击声。
提示词翻页：前代 claude-opus-5-5-style 技能已归档的 Motion Engineering 制作提示词，作者 rari / @0xwhrrari；仅展示原文摘录，不将其表述为用户逐字输入的聊天记录。
原文：https://x.com/0xwhrrari/status/2105643919119696297
86种风格原始示例与源码：Futurepedia · AI Style Atlas。原归档版权标注 © 2026 Futurepedia LLC. All rights reserved. 片尾画面已署名。
片尾完整马里奥：本地马里奥剪辑台原场景，1600×900 / 30 fps / 20秒，原始时间0–20秒完整导出，无变速；从全片129.9秒播放。包含原项目完整音乐与动作音效。
片尾音乐："Pinball Spring 160" — Kevin MacLeod (incompetech.com)，CC BY 4.0。
曲目：https://incompetech.com/music/royalty-free/index.html?Search=Search&isrc=USUAN1100742
许可：https://creativecommons.org/licenses/by/4.0/
沿用原项目的20秒节选、音量与淡入淡出，详细说明见 works/mario/assets/music-credits.txt。原项目未修改。

---
