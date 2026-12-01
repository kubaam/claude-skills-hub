# Explainers & Maps (ManimCE, Vox Paper-Collage, Kurzgesagt, Mapcast, Whiteboard, Blueprint)

- **Domain ID**: `explainers`
- **Consolidated Guides**: `3` focused markdown guides (distilled from `1225` raw docs across `135` repos)
- **Curated Production Templates**: `12` best-of-all templates in `templates/explainers/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain explainers --snippet
```

## Consolidated Domain Guides
- [`manim-stem.md`](manim-stem.md) — 11 top-scored deduplicated sections (43 KB)
- [`vox-collage-and-maps.md`](vox-collage-and-maps.md) — 18 top-scored deduplicated sections (45 KB)
- [`whiteboard-and-blueprints.md`](whiteboard-and-blueprints.md) — 15 top-scored deduplicated sections (42 KB)

## Top Curated Templates & Code Recipes
- [`templates/explainers/01_lib.js`](../../templates/explainers/01_lib.js) — Mascot Explainer engine: canvas, palette, math and drawing primitives. (`53 lines`, from `nestedbit`)
- [`templates/explainers/02_style.py`](../../templates/explainers/02_style.py) — """Shared style constants for a Manim video project. (`213 lines`, from `AmitSubhash`)
- [`templates/explainers/03_style.py`](../../templates/explainers/03_style.py) — TRIBE v2 Video - Shared Style Contract (`245 lines`, from `AmitSubhash`)
- [`templates/explainers/04_ink.ts`](../../templates/explainers/04_ink.ts) — ink.ts — pen, paper and the drawing primitives every line-art figure shares. (`189 lines`, from `denim-claw`)
- [`templates/explainers/05_assets.py`](../../templates/explainers/05_assets.py) — """math-concept-film 数据结构资产包（原 ds-algo-film，实测可渲染），全部实测可渲染。 (`314 lines`, from `liangdabiao`)
- [`templates/explainers/06_film_skeleton.py`](../../templates/explainers/06_film_skeleton.py) — """math-concept-film 场景骨架 v2 —— 复制本文件作为新片起点。 (`308 lines`, from `liangdabiao`)
- [`templates/explainers/07_.js`](../../templates/explainers/07_.js) — 片段 · 3b1b / manim 式讲解（t1）：纯黑底，一次只放正在讲的那一个东西；字和公式都是 Write（先描边后填色），缓动一律 smooth。 (`197 lines`, from `Azure12355`)
- [`templates/explainers/08_t1_3b1b.js`](../../templates/explainers/08_t1_3b1b.js) — 片段 · 3b1b / manim 式讲解（t1）：纯黑底，一次只放正在讲的那一个东西；字和公式都是 Write（先描边后填色），缓动一律 smooth。 (`203 lines`, from `alchaincyf`)
- [`templates/explainers/09_.js`](../../templates/explainers/09_.js) — 片段 · 白板手绘（y3，RSA 型）：说一句写一句、讲到东西就画出来。一支马克笔在白板上写字、画图标、画箭头、圈重点，相机跟着往下走，最后拉远看全图。 (`206 lines`, from `Azure12355`)
- [`templates/explainers/10_kit.js`](../../templates/explainers/10_kit.js) — ===================================================================== (`361 lines`, from `haiderfarooq3`)
- [`templates/explainers/11_y3_whiteboard.js`](../../templates/explainers/11_y3_whiteboard.js) — 片段 · 白板手绘（y3，RSA 型）：说一句写一句、讲到东西就画出来。一支马克笔在白板上写字、画图标、画箭头、圈重点，相机跟着往下走，最后拉远看全图。 (`209 lines`, from `alchaincyf`)
- [`templates/explainers/12_stickfig.py`](../../templates/explainers/12_stickfig.py) — """stickfig: reusable stick-figure characters, poses, motions and props for Manim CE. (`744 lines`, from `andifajriimaf`)


## Production Recipe (agent 07)
1. Pull only `verified` / disclosed `conceptual` claims from the `bible.md` Fact Ledger.
2. Map each sentence of `input/script.txt` to one visual step; write `work/visual_claims.md` (timestamp → element → ledger row).
3. Time every reveal to the word that introduces it in `work/words.json` (0-6 frames after, never before).
4. Build the scene (Manim `Text` + Unicode math, Vox collage, map dive, whiteboard) with transforms 0.4-0.8 s and holds 1.5-2.5 s.
5. Stills → `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` (G4); render muted `work/video_muted.mp4`.

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | On-screen facts traced to Fact Ledger | 100 % |
| 2 | Premature reveals | 0 |
| 3 | Simultaneous labels | ≤ 3 |
| 4 | New concepts per 4 s | ≤ 1 |
| 5 | Label size / overlaps | ≥ 40 px (1080 w) / 0 |
| 6 | Hold without move or highlight | ≤ 4 s vertical, ≤ 9 s long-form |
| 7 | Explainer pace (`align_script.py --format explainer`) | 2.5-2.8 wps |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- Open on the paradox visual, not a title card (VIRAL.md §1 Signal 1, §2 C0).
- Every C0-C5 checkpoint has an unanswered "why?" on screen (§2 retention benchmarks).
- Information interrupts: reveal a surprising number every 6-9 s on Shorts (§3).
- End with a verifiable hidden detail or a binary question for comments (§6).

## Anti-Patterns — NEVER
1. Showing a number, chart or map not in the Fact Ledger.
2. Revealing the answer before the narration asks the question.
3. Bullet-point text walls instead of a visual mechanism.
4. LaTeX-dependent Manim objects when `Text` works.
5. More than one accent colour per scene.

## Worked Example
*STEM Short "Why ice floats", 34 s, explainer pace 2.6 wps.*
- s01 0-3 s: ice cube sinking in a glass of oil (paradox) → s02 water molecules lock into hexagons at "spread out" (+2 frames) → s05 density bar chart (ledger row 3, verified).
- `visual_claims.md` 7 rows, 7 ledger matches; max 3 labels; G4 PASS.
