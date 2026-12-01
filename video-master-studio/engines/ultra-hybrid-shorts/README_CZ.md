# ULTRA-HYBRID shorts: rychlej start

## 1. Nahrání do Claude
- **Claude.ai**: Settings → Capabilities → zapni "Create and edit files". Pak Customize → Skills (nebo Plugins) →
  Upload → vyber `ultra-hybrid-shorts.zip` (nerozbaluj ho) → zapni toggle → novej chat.
- **Claude Code**: rozbal zip do `%USERPROFILE%\.claude\skills\` (Mac `~/.claude/skills/`), aby existoval
  `...\skills\ultra-hybrid-shorts\SKILL.md`. Restartuj Claude Code.

## 2. Co potřebuješ na PC (jednou)
1. Node.js 20+ LTS z nodejs.org.
2. Python 3.10+ z python.org (při instalaci zaškrtni "Add to PATH"), pak v terminálu:
   `pip install numpy pillow faster-whisper`
3. ffmpeg: `winget install Gyan.FFmpeg` (Mac: `brew install ffmpeg`).
4. Ve složce `code\`: `npm ci`.

## 3. Render
- Windows: dvojklik na `code\render.bat`. Mac: `code/render.command`.
- Vybereš video, projdou checky, pak 1 = Preview (540x960), 2 = Video (1080x1920), 3 = Basic (bez premium looku,
  nejrychlejší). Výstup jde do `code\out\` jako `_v1`, `_v2`… nic se nepřepisuje.
- Když je v `code\work\<video>\mix_raw.wav` zvuk, skript ho rovnou namixuje na -14 LUFS a udělá QA.
- Když render padá na GPU: nastav `set REMOTION_GL=swangle` a spusť znova (pomalejší, ale jede všude).

## 4. Jak s tím mluvit
Napiš Claudovi třeba "udělej short o tom, proč se mosty houpou". Jede podle SKILL.md: nápad → scénář (čeká na OK)
→ plán (čeká na OK) → build → checky → render u tebe → critic → v2, v3… Jinej formát (stickman, What If, Vox
koláž, explainer, Blender) řekni rovnou, vezme modul z `modules\`.

Tenhle balík obsahuje tvůj soukromej animated-shorts-kit, tak ho nikam veřejně nedávej.
