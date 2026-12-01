# AI Video & Hybrid Dioramas (Google Flow, Veo 3.1, Seedance 2.0/2.5, Continuity Laws)

- **Domain ID**: `ai-video-prompts`
- **Consolidated Guides**: `2` focused markdown guides (distilled from `77` raw docs across `18` repos)
- **Curated Production Templates**: `10` best-of-all templates in `templates/ai-video-prompts/`

## Quick Query
```bash
python scripts/query_skill.py "<keyword>" --domain ai-video-prompts --snippet
```

## Consolidated Domain Guides
- [`prompt-templates.md`](prompt-templates.md) — 23 top-scored deduplicated sections (46 KB)
- [`continuity-and-models.md`](continuity-and-models.md) — 51 top-scored deduplicated sections (46 KB)

## Top Curated Templates & Code Recipes
- [`templates/ai-video-prompts/01_DeckDealFlyin.tsx`](../../templates/ai-video-prompts/01_DeckDealFlyin.tsx) — the camera chases the deal, and stops once the board is full. (`307 lines`, from `howznguyen`)
- [`templates/ai-video-prompts/02_verify-a6-guidance.py`](../../templates/ai-video-prompts/02_verify-a6-guidance.py) — usr/bin/env python3 (`83 lines`, from `kaomei`)
- [`templates/ai-video-prompts/03_host.mjs`](../../templates/ai-video-prompts/03_host.mjs) — @typedef {import("./hosts.js").ShareHost} ShareHost (`48 lines`, from `heygen-com`)
- [`templates/ai-video-prompts/04__lib.js`](../../templates/ai-video-prompts/04__lib.js) — Shared by the arcane effects: a dithered light ramp, closed-form motes and streaks for loops, crackling (`160 lines`, from `patch-gg`)
- [`templates/ai-video-prompts/05_walkthrough-demo.ts`](../../templates/ai-video-prompts/05_walkthrough-demo.ts) — accent: { name: 'Brand colour', type: 'color' as const, default: '#3b6cf6' }, (`174 lines`, from `mografy`)
- [`templates/ai-video-prompts/06_spell-charge.js`](../../templates/ai-video-prompts/06_spell-charge.js) — The charge recipe (motes spiralling in, pulse rings collapsing onto a layered ball with flickering rays, short (`134 lines`, from `patch-gg`)
- [`templates/ai-video-prompts/07_slack-emoji.mjs`](../../templates/ai-video-prompts/07_slack-emoji.mjs) — The most used Slack emoji shortcodes, mapped to the emoji the reader saw. (`43 lines`, from `logitsolutionsai`)
- [`templates/ai-video-prompts/08_installFacts.ts`](../../templates/ai-video-prompts/08_installFacts.ts) — Four-part build from a managed-cache path (`152.0.7928.2`); absent for a system Chrome. (`34 lines`, from `heygen-com`)
- [`templates/ai-video-prompts/09_demo.js`](../../templates/ai-video-prompts/09_demo.js) — demo.js: "The fallen star", an 11-second example that exercises the kit. It is one idea, not a template: don't (`163 lines`, from `JohnHeibel`)
- [`templates/ai-video-prompts/10_hero.js`](../../templates/ai-video-prompts/10_hero.js) — plays from the reel clock, so a card that moves between scenes keeps playing the same frames. Pure in t. (`101 lines`, from `awesomejun`)



## Production Recipe (AI clips for agents 03-07, conformed by 09)
1. **Stills first:** generate one key still per shot in `shots.json` → `work/preview_stills/sNN.png`; build `python scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg` and pass G4 before spending on video generation.
2. **Prompt each shot** with the fixed order: subject (identical wording every shot) → action (one verb) → camera (one move) → lens/light → style lock → duration. Use the still as the image reference.
3. **Apply the 4 continuity laws:** same character sheet + wardrobe text in every prompt; same lighting direction / time of day; same palette and style tokens; screen direction preserved across cuts (no 180° flips).
4. **Generate 2-3 takes per shot**, pick the one with zero artifacts, trim to the motion peak.
5. **Conform** every clip: `ffmpeg -i take.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,format=yuv420p" -c:v libx264 -crf 18 -an work/clips/sNN.mp4`.
6. Hand clips to agent 09; after the edit, run `python scripts/viral_check.py out/final.mp4 --platform shorts --words work/words.json --verbose`.

## Quality Gates (measurable)
| # | Check | PASS |
|---|---|---|
| 1 | Stills approved before video generation (G4) | 100 % of shots |
| 2 | Continuity laws held across adjacent shots | 4 / 4 |
| 3 | Visible artifacts (extra fingers, melting text, face drift, flicker) | 0 |
| 4 | Clip conform | 1080×1920, 30 fps CFR, SAR 1:1, yuv420p |
| 5 | Motion in first 0.5 s of every clip | yes |
| 6 | AI-generated readable text on screen | 0 (add text in post) |
| 7 | Final `viral_check.py` | `VIRAL GATE: PASS` |

## Viral Rules (from [`modules/viral/VIRAL.md`](../viral/VIRAL.md))
- Prompt the hook shot for an impossible or paradoxical image that reads in 1 frame (VIRAL.md §1 Signal 1).
- Prompt camera moves as built-in interrupts: snap zoom, whip pan, scale reveal every 6-9 s (§3).
- Plant a hidden prop early that pays off at the end for re-watches (§5 Recipe 1 Hidden Prop).
- Avoid the generic "AI look" (glossy, symmetrical, slow-mo drift), which audiences scroll past (§9).

## Anti-Patterns — NEVER
1. Generating video before the stills sheet passes G4.
2. Changing the character description between shots ("a man" → "a guy in a jacket").
3. Multiple actions or camera moves in one prompt.
4. Letting the model render captions, logos or UI text.
5. Using raw model output without conforming fps / resolution / pixel format.
6. Slow, motionless "establishing" clips longer than 1.5 s on vertical.

## Worked Example
*Reels, 22 s, 6 AI shots.*
- Stills s01-s06 → sheet passes G4 (0 safe-zone issues).
- Prompt lock: "a red-haired courier in a yellow raincoat, neon-wet street, cyan/magenta palette, 35 mm, handheld".
- 3 takes each; s04 rejected twice for hand artifacts, take 3 clean.
- Conformed to 1080×1920/30; edit by agent 09; `viral_check.py --platform reels` → `VIRAL GATE: PASS` (84).
