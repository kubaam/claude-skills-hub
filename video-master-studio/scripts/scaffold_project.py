#!/usr/bin/env python3
"""
Scaffold a 100% self-contained, deterministic video project directory
(config.json, shots.json retention skeleton, bible.md, index.html with window.seek(t), render.mjs,
package.json, README.md with every gate command). Engines: 3d-studio (three.js) and 2d-canvas.
Both renderers write work/video_muted.mp4 (H.264, yuv420p, BT.709, faststart).

Usage:
  python scripts/scaffold_project.py projects/octopus --platform shorts --engine 2d-canvas --duration 30
"""

import argparse
import json
import sys
from pathlib import Path

INDEX_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: #0B0A0C; }}
  canvas {{ display: block; width: {width}px; height: {height}px; }}
</style>
</head>
<body>
<canvas id="stage" width="{width}" height="{height}"></canvas>
<script>
const W = {width}, H = {height}, FPS = {fps}, DURATION = {duration};
const canvas = document.getElementById("stage");
const ctx = canvas.getContext("2d");

function mulberry32(seed) {{
  let a = seed >>> 0;
  return () => {{
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }};
}}

function easeOutCubic(x) {{ return 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3); }}

// Pure function of time t (seconds) - deterministic across random-access seeking.
// Starter obeys the viral floor: visual change by 0.3 s (punch-in), a reframe every 3 s (<= 4 s static),
// filled + shaded character (never bare stick limbs), hook text inside the 9:16 safe zone (y >= 220).
const BEAT = 3.0;
function drawBackground(t) {{
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, "#1B2A4A"); g.addColorStop(0.55, "#3B2F5C"); g.addColorStop(1, "#F2A65A");
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  // Parallax hills (two depth layers) give depth + secondary motion
  [[0.78, "#2A2246", 0.15], [0.86, "#17142B", 0.35]].forEach(([y, col, k]) => {{
    ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(0, H);
    for (let x = 0; x <= W; x += 20) ctx.lineTo(x, H * y + Math.sin(x * 0.006 + t * k) * H * 0.02);
    ctx.lineTo(W, H); ctx.fill();
  }});
}}
function drawCharacter(cx, cy, s, t) {{
  const bob = Math.sin(t * 2.5) * 6 * s;
  ctx.save(); ctx.translate(cx, cy + bob); ctx.scale(s, s);
  ctx.lineWidth = 10; ctx.strokeStyle = "#1A1220"; ctx.lineJoin = "round";
  // Filled bean body with shading + rim light
  const body = ctx.createLinearGradient(-120, -200, 120, 200);
  body.addColorStop(0, "#FFB86B"); body.addColorStop(1, "#E0663A");
  ctx.fillStyle = body;
  ctx.beginPath(); ctx.ellipse(0, 0, 120, 190, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = "rgba(255,240,220,0.65)"; ctx.lineWidth = 6;
  ctx.beginPath(); ctx.ellipse(-8, -6, 100, 172, 0, Math.PI * 1.1, Math.PI * 1.45); ctx.stroke();
  // Eyes with blink + pupils that track a target
  const blink = (t % 3.1) > 2.98 ? 0.12 : 1.0, look = Math.sin(t * 0.9) * 8;
  [-42, 42].forEach((ex) => {{
    ctx.fillStyle = "#FFFFFF"; ctx.strokeStyle = "#1A1220"; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.ellipse(ex, -70, 30, 36 * blink, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#1A1220"; ctx.beginPath(); ctx.ellipse(ex + look, -64, 12, 14 * blink, 0, 0, Math.PI * 2); ctx.fill();
  }});
  ctx.restore();
}}
function drawHook(t) {{
  const pop = easeOutCubic((t - 0.15) / 0.25);
  if (pop <= 0) return;
  ctx.save(); ctx.translate(W / 2, Math.max(220, H * 0.16) + 60); ctx.scale(0.8 + 0.2 * pop, 0.8 + 0.2 * pop);
  ctx.font = `900 ${{Math.round(W * 0.085)}}px sans-serif`; ctx.textAlign = "center";
  ctx.lineWidth = 14; ctx.strokeStyle = "#000"; ctx.fillStyle = "#FFE14D";
  ctx.strokeText("REPLACE THIS HOOK", 0, 0); ctx.fillText("REPLACE THIS HOOK", 0, 0);
  ctx.restore();
}}
window.renderFrame = function(frame) {{
  const t = frame / FPS;
  const beat = Math.floor(t / BEAT), local = t - beat * BEAT;
  // Punch-in at 0.3 s, then alternate framing every BEAT seconds (hard reframe = visual change)
  const base = [1.0, 1.18, 1.08, 1.28][beat % 4];
  const punch = beat === 0 ? 1.0 + 0.15 * easeOutCubic((t - 0.3) / 0.3) : base + 0.03 * local / BEAT;
  ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(punch, punch); ctx.translate(-W / 2, -H / 2);
  drawBackground(t);
  drawCharacter(W * (beat % 2 ? 0.42 : 0.55), H * 0.58, W / 1080, t);
  ctx.restore();
  drawHook(t);
}};

window.seek = function(t) {{
  window.renderFrame(Math.round(t * FPS));
}};
window.ready = true;
window.seek(0);
</script>
</body>
</html>
"""

RENDER_MJS_TEMPLATE = """import { chromium } from 'playwright-core';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const cfg = JSON.parse(fs.readFileSync('config.json', 'utf8'));
const totalFrames = Math.round(cfg.duration * cfg.fps);
const outFrames = 'build/frames';
fs.mkdirSync(outFrames, { recursive: true });
fs.mkdirSync('work', { recursive: true });

const CHROME_PATH = process.env.CHROME_PATH || '';
const browser = await chromium.launch({
  executablePath: CHROME_PATH && fs.existsSync(CHROME_PATH) ? CHROME_PATH : undefined,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage']
});
const page = await browser.newPage({ viewport: { width: cfg.width, height: cfg.height } });
await page.goto('file://' + path.resolve('index.html'));
await page.waitForFunction(() => window.ready === true);

if (process.argv.includes('--preview-stills')) {
  // G4 stills: one frame at the midpoint of every shot in shots.json
  const shots = JSON.parse(fs.readFileSync('shots.json', 'utf8')).shots || [];
  fs.mkdirSync('work/preview_stills', { recursive: true });
  for (let i = 0; i < shots.length; i++) {
    await page.evaluate((f) => window.renderFrame(f), Math.round(((shots[i].start + shots[i].end) / 2) * cfg.fps));
    await page.screenshot({ path: `work/preview_stills/shot_${String(i + 1).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 92 });
  }
  await browser.close();
  console.log(`Wrote ${shots.length} preview stills to work/preview_stills`);
  process.exit(0);
}

for (let f = 0; f < totalFrames; f++) {
  const fp = path.join(outFrames, `f${String(f).padStart(5, '0')}.jpg`);
  if (process.env.RESUME === '1' && fs.existsSync(fp)) continue;
  await page.evaluate((idx) => window.renderFrame(idx), f);
  await page.screenshot({ path: fp, type: 'jpeg', quality: 95 });
}
await browser.close();

execSync(
  `ffmpeg -y -hide_banner -loglevel error -framerate ${cfg.fps} -i ${outFrames}/f%05d.jpg -vf "scale=in_range=full:out_range=tv,format=yuv420p" -c:v libx264 -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -crf 17 -an -movflags +faststart work/video_muted.mp4`,
  { stdio: 'inherit' }
);
console.log('Rendered work/video_muted.mp4 (' + totalFrames + ' frames)');
"""


INDEX_3D_STUDIO_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: #050811; }}
  canvas {{ display: block; width: {width}px; height: {height}px; }}
</style>
</head>
<body>
<canvas id="gl" width="{width}" height="{height}"></canvas>
<script type="module">
import * as THREE from './node_modules/three/build/three.module.js';
import {{
  easeOutCubic, makePaintedSkyDome, makeAsphaltPBR, makeWoodPlankPBR, setupStudioLighting,
  makeLightCone, makeParticles, updateParticles, StudioPostFX,
  makeRicksToonActor, makeSpeechBubble3D, makeDiegeticBoard3D,
  makeLowPolyCharacter, makeZackCutawayRig, makeFernMannequin, makeEvidenceCard3D
}} from './studio_engine.mjs';

const W = {width}, H = {height}, FPS = {fps}, DURATION = {duration}, ARCHETYPE = '{archetype}';
const canvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: true }});
renderer.setSize(W, H, false);
renderer.setPixelRatio(1);
window.__glOk = Boolean(renderer.getContext());

const scene = new THREE.Scene();
const skyPreset = ARCHETYPE === 'ricks-toon' ? 'ricks_day' : (ARCHETYPE === 'zack-cutaway' ? 'zack_studio' : (ARCHETYPE === 'fern-doc' ? 'fern_noir' : '{style}'));
scene.fog = new THREE.FogExp2(ARCHETYPE === 'fern-doc' ? '#04070d' : '#101828', ARCHETYPE === 'ricks-toon' ? 0.006 : 0.014);
scene.add(makePaintedSkyDome(THREE, skyPreset));
setupStudioLighting(THREE, renderer, scene, skyPreset);

const pbr = ARCHETYPE === 'lowpoly-story' ? makeWoodPlankPBR(THREE, 8) : makeAsphaltPBR(THREE, 8);
const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(60, 60),
  new THREE.MeshStandardMaterial({{ map: pbr.map, roughnessMap: pbr.roughnessMap || null, bumpMap: pbr.bumpMap, bumpScale: 0.06, metalness: 0.08 }})
);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

let heroRig;
if (ARCHETYPE === 'lowpoly-story') {{
  heroRig = makeLowPolyCharacter(THREE, {{ shirt: '#ea580c', hat: 'cap' }});
  heroRig.position.set(0.15, 0, 0.25);
}} else if (ARCHETYPE === 'zack-cutaway') {{
  heroRig = makeZackCutawayRig(THREE, {{ outerCol: '#dc2626', innerCol: '#38bdf8', radius: 0.88 }});
  heroRig.position.set(0.05, 1.45, 0.2);
}} else if (ARCHETYPE === 'fern-doc') {{
  heroRig = makeFernMannequin(THREE, {{ rimColor: '#38bdf8' }});
  heroRig.position.set(-0.35, 0, 0.25);
  const card = makeEvidenceCard3D(THREE, {{ title: 'CASE FILE', metric: '99.4%', sub: 'ANOMALY VERIFIED', width: 1.85 }});
  card.position.set(0.25, 2.55, -0.4);
  scene.add(card);
}} else {{
  heroRig = makeRicksToonActor(THREE, {{ shirt: '#22c55e', expr: 'smug', prop: 'cash', worldHeight: 2.25 }});
  heroRig.position.set(-0.1, 0, 0.2);
  const bubble = makeSpeechBubble3D(THREE, 'Wait, that works?!', {{ width: 1.75, tail: 'bottom-left' }});
  bubble.position.set(0.15, 2.68, 0.25);
  scene.add(bubble);
}}
scene.add(heroRig);

if (ARCHETYPE !== 'fern-doc') {{
  const board = makeDiegeticBoard3D(THREE, {{ label: 'VERIFIED STAT', value: '10,000', sub: 'PROVEN METRIC', theme: ARCHETYPE === 'zack-cutaway' ? 'cyan' : 'navy', width: 1.65 }});
  board.position.set(-0.32, 0.0, -1.9);
  board.rotation.y = 0.22;
  scene.add(board);
}}

const cone = makeLightCone(THREE, ARCHETYPE === 'fern-doc' ? '#38bdf8' : '#fde68a', 2.4, 6.0, 0.20);
cone.position.set(0, 5.5, 0);
scene.add(cone);

const dust = makeParticles(THREE, 180, [10, 6, 10], 'dust', 42);
scene.add(dust);

const camera = new THREE.PerspectiveCamera(48, W / H, 0.1, 150);
const post = new StudioPostFX(THREE, renderer, W, H, {{
  inkStrength: ARCHETYPE === 'ricks-toon' ? 0.35 : 0.0,
  dofBlur: ARCHETYPE === 'ricks-toon' ? 0.20 : 0.0,
  bloomStrength: ARCHETYPE === 'fern-doc' ? 0.42 : 0.22,
}});

window.renderFrame = function(frame) {{
  const t = Math.min(DURATION, Math.max(0, frame / FPS));
  const beat = Math.floor(t / 2.2);
  const lt = t - beat * 2.2;
  const push = easeOutCubic(Math.min(1, lt / 0.35));
  if (beat % 2 === 0) {{
    camera.position.set(0.18 - 0.12 * push, 1.62, 5.15 - 0.55 * push);
    camera.lookAt(0, 1.42, -0.2);
  }} else {{
    camera.position.set(-0.45 + 0.20 * push, 1.85, 5.65 - 0.50 * push);
    camera.lookAt(-0.1, 1.38, -0.35);
  }}
  if (ARCHETYPE === 'ricks-toon' && heroRig.userData.update) {{
    heroRig.userData.update({{ t, expr: beat % 2 === 0 ? 'smug' : 'panic', mouth: ['ah', 'oh', 'ee'][Math.floor(t * 9) % 3] }});
  }} else if (ARCHETYPE === 'zack-cutaway') {{
    heroRig.rotation.y = t * 0.8;
  }} else {{
    heroRig.rotation.y = Math.sin(t * 0.7) * 0.25;
  }}
  updateParticles(dust, t);
  post.render(scene, camera);
}};

window.seek = function(t) {{ window.renderFrame(Math.round(t * FPS)); }};
window.ready = true;
window.seek(0);
</script>
</body>
</html>
"""

RENDER_3D_MJS_TEMPLATE = """import {{ chromium }} from 'playwright-core';
import {{ execSync }} from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const cfg = JSON.parse(fs.readFileSync(path.join(ROOT, 'config.json'), 'utf8'));
const shots = JSON.parse(fs.readFileSync(path.join(ROOT, 'shots.json'), 'utf8'));
const previewOnly = process.argv.includes('--preview-stills');
const CHROME_PATH = process.env.CHROME_PATH || process.env.EDGE_PATH || '';  // optional system Chrome/Edge
const MIME = {{ '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8', '.mjs': 'application/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8' }};

const server = http.createServer((req, res) => {{
  const rel = ((req.url || '/').split('?')[0] === '/' ? 'index.html' : (req.url || '/').split('?')[0].replace(/^\\/+/, ''));
  const full = path.resolve(ROOT, rel);
  if (!full.startsWith(ROOT) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {{ res.writeHead(404); res.end(); return; }}
  res.writeHead(200, {{ 'Content-Type': MIME[path.extname(full).toLowerCase()] || 'application/octet-stream' }});
  fs.createReadStream(full).pipe(res);
}});

await new Promise((r) => server.listen(0, '127.0.0.1', r));
const baseUrl = `http://127.0.0.1:${{server.address().port}}/`;
const browser = await chromium.launch({{
  executablePath: CHROME_PATH && fs.existsSync(CHROME_PATH) ? CHROME_PATH : undefined,
  headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage']
}});
const page = await browser.newPage({{ viewport: {{ width: cfg.width, height: cfg.height }}, deviceScaleFactor: 1 }});
await page.goto(baseUrl, {{ waitUntil: 'networkidle' }});
await page.waitForFunction(() => window.ready === true, {{ timeout: 20000 }});

if (previewOnly) {{
  const list = Array.isArray(shots) ? shots : (shots.shots || []);
  fs.mkdirSync('work/preview_stills', {{ recursive: true }});
  for (let i = 0; i < list.length; i++) {{
    const s = list[i];
    await page.evaluate((f) => window.renderFrame(f), Math.round(((s.start + s.end) * 0.5) * cfg.fps));
    await page.screenshot({{ path: `work/preview_stills/shot_${{String(i + 1).padStart(2, '0')}}.jpg`, type: 'jpeg', quality: 92 }});
  }}
}} else {{
  const totalFrames = Math.round(cfg.duration * cfg.fps);
  fs.mkdirSync('build/frames', {{ recursive: true }});
  fs.mkdirSync('work', {{ recursive: true }});
  for (let f = 0; f < totalFrames; f++) {{
    const fp = `build/frames/f${{String(f).padStart(5, '0')}}.jpg`;
    if (process.env.RESUME === '1' && fs.existsSync(fp)) continue;
    await page.evaluate((idx) => window.renderFrame(idx), f);
    await page.screenshot({{ path: fp, type: 'jpeg', quality: 92 }});
  }}
  execSync(`ffmpeg -y -hide_banner -loglevel error -framerate ${{cfg.fps}} -i build/frames/f%05d.jpg -vf "scale=in_range=full:out_range=tv,format=yuv420p" -c:v libx264 -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -crf 17 -an -movflags +faststart work/video_muted.mp4`, {{ stdio: 'inherit' }});
}}
await browser.close();
server.close();
"""


PLATFORM_ASPECT = {"shorts": "9:16", "tiktok": "9:16", "reels": "9:16", "youtube": "16:9"}

README_TEMPLATE = """# {title}

Engine: {engine} | {width}x{height} @ {fps} fps | {duration}s | platform: {platform}

## Setup
    npm install            # three + playwright-core (see package.json)
    npx playwright install chromium   # or set CHROME_PATH to a system Chrome/Edge

## Pipeline (run from this folder; SKILL = path to video-master-studio)
1. Fill bible.md (Fact Ledger, Cast) and shots.json (one beat per <= 4 s on vertical).
2. Stills gate (G4):   node render.mjs --preview-stills && python $SKILL/scripts/sheet.py work/preview_stills --out work/stills_sheet.jpg
3. Render:             node render.mjs                       -> work/video_muted.mp4
4. Align VO (G2):      python $SKILL/scripts/align_script.py input/vo.wav input/script.txt --out-dir work --format {pace}
5. Master audio (G5):  python $SKILL/scripts/audio_studio.py mix --voice input/vo.wav --music input/bed.mp3 --mode {mode} --out-wav work/master.wav --video-in work/video_muted.mp4 --video-out work/final_nocap.mp4
6. Captions:           python $SKILL/scripts/captions_burn.py work/words.json --video-in work/final_nocap.mp4 --video-out out/final.mp4
7. Media QA (G6):      python $SKILL/scripts/qa_check.py out/final.mp4 --platform {platform} --expected-fps {fps} --sheet out/qa_sheet.png
8. Viral Gate (G7):    python $SKILL/scripts/viral_check.py out/final.mp4 --platform {platform} --words work/words.json --out out/viral_report.json

Every command must end with a PASS line. Never publish on a FAIL.
"""


def beat_skeleton(duration: float, style: str, vertical: bool) -> list:
    """Retention skeleton: hook 0-3 s, setup 3-8 s, escalation beats ~2.2 s (vertical, <= 4 s) / 9 s (landscape), payoff, loop."""
    shots = [{"id": "S01_hook", "start": 0.0, "end": round(min(2.4, duration), 2), "role": "hook",
              "line": "", "visual_change_by_sec": 0.3, "shot_size": "hook_mcu",
              "camera": {"type": "punch_in", "from": 1.0, "to": 1.15, "ease": "easeOutCubic"},
              "light": style, "sfx": ["impact@0.0"]}]
    t, n, step = 2.4, 2, 2.2 if vertical else 9.0
    while t < duration - 0.01:
        end = round(min(duration, t + step), 2)
        role = "setup" if n == 2 else ("payoff_loop" if end >= duration - 0.01 else "escalation")
        shots.append({"id": f"S{n:02d}_{role}", "start": round(t, 2), "end": end, "role": role, "line": "",
                      "shot_size": ["wide", "mcu", "cu", "ots"][n % 4],
                      "camera": {"type": ["drift", "push_in", "whip", "tilt"][n % 4]}, "light": style,
                      "sfx": ["whoosh@0.0"]})
        t, n = end, n + 1
    return shots


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold a self-contained deterministic video project (config, shots, bible, index.html with "
                    "window.seek(t), render.mjs, package.json, README with gate commands).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("project_dir", type=Path, help="Target project directory to create (must be empty unless --force)")
    parser.add_argument("--title", default="Untitled Film", help="Project title")
    parser.add_argument("--platform", choices=sorted(PLATFORM_ASPECT), default="shorts",
                        help="Delivery platform; sets the default aspect and the gate commands in README.md")
    parser.add_argument("--aspect", choices=["9:16", "16:9", "1:1"], default=None, help="Override aspect ratio")
    parser.add_argument("--fps", type=int, default=30, help="Frame rate (24, 25, 30, 50 or 60)")
    parser.add_argument("--duration", type=float, default=15.0, help="Length in seconds (> 0; Shorts sweet spots 13-20/25-35/45-58)")
    parser.add_argument("--style", default="dusk", help="3D look preset: dusk|midnight|sunny|alley|court|neon|ricks_day|zack_studio|lowpoly_warm|fern_noir")
    parser.add_argument("--engine", choices=["3d-studio", "2d-canvas"], default="3d-studio", help="Starter engine")
    parser.add_argument("--archetype", choices=["ricks-toon", "lowpoly-story", "zack-cutaway", "fern-doc"], default="ricks-toon",
                        help="31-channel reference archetype for 3d-studio starter")
    parser.add_argument("--force", action="store_true", help="Allow writing into a non-empty directory (overwrites files)")
    args = parser.parse_args()

    def die(msg: str) -> int:
        print(f"ERROR: {msg}", file=sys.stderr)
        print(f"SCAFFOLD: FAIL ({msg})")
        return 2

    if args.duration <= 0 or args.duration > 3600:
        return die("--duration must be > 0 and <= 3600 s")
    if args.fps not in (24, 25, 30, 50, 60):
        return die("--fps must be one of 24, 25, 30, 50, 60")
    valid_styles = ("dusk", "midnight", "sunny", "alley", "court", "neon", "ricks_day", "zack_studio", "lowpoly_warm", "fern_noir")
    if args.style not in valid_styles:
        return die(f"--style must be {'|'.join(valid_styles)}")
    p = args.project_dir
    if p.exists() and not p.is_dir():
        return die(f"{p} exists and is not a directory")
    if p.is_dir() and any(p.iterdir()) and not args.force:
        return die(f"{p} is not empty — choose a new folder or pass --force")

    aspect = args.aspect or PLATFORM_ASPECT[args.platform]
    dims = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}[aspect]
    vertical = dims[1] > dims[0]
    for sub in ("input", "build", "work", "out", "stills"):
        (p / sub).mkdir(parents=True, exist_ok=True)

    config = {
        "title": args.title,
        "platform": args.platform,
        "aspect": aspect,
        "width": dims[0],
        "height": dims[1],
        "fps": args.fps,
        "duration": args.duration,
        "style": args.style,
        "engine": args.engine,
        "loudness_lufs": -14.0,
        "max_dbtp": -1.0,
        "max_static_sec": 4.0 if vertical else 9.0,
        "safe_zone": {"top": 220, "caption_baseline_y": [1320, 1420], "x": [60, 930]} if vertical else
                     {"title_safe_pct": 90},
    }
    (p / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    shots = {"title": args.title, "duration": args.duration, "shots": beat_skeleton(args.duration, args.style, vertical)}
    (p / "shots.json").write_text(json.dumps(shots, indent=2), encoding="utf-8")

    bible = (
        f"# Bible — {args.title}\n\n"
        f"- **Format:** {aspect} ({dims[0]}x{dims[1]} @ {args.fps} fps), platform {args.platform}\n"
        f"- **Engine / Style:** {args.engine} / {args.style}\n\n"
        "## Viral Idea Score (G1, must be >= 12/20 before scripting)\n"
        "| Paradox | Emotion | Identity | Punchline | Rewatch | Total |\n|---|---|---|---|---|---|\n\n"
        "## Hook (first 3 s: visual change by 0.5 s, >= 6 spoken words)\n\n"
        "## Fact Ledger\n| Claim | Source | Status (verified/inferred/conceptual) |\n|---|---|---|\n\n"
        "## Cast\n| id | role | verbatim_identity (40-60w) | signature_prop_hex |\n|---|---|---|---|\n"
    )
    (p / "bible.md").write_text(bible, encoding="utf-8")
    pkg = {"name": "".join(c if c.isalnum() else "-" for c in args.title.lower()).strip("-") or "video-project",
           "private": True, "type": "module",
           "scripts": {"stills": "node render.mjs --preview-stills", "render": "node render.mjs"},
           "dependencies": {"playwright-core": "^1.47.0", **({"three": "^0.169.0"} if args.engine == "3d-studio" else {})}}
    (p / "package.json").write_text(json.dumps(pkg, indent=2), encoding="utf-8")
    (p / "README.md").write_text(README_TEMPLATE.format(
        title=args.title, engine=args.engine, width=dims[0], height=dims[1], fps=args.fps, duration=args.duration,
        platform=args.platform, pace="long" if args.platform == "youtube" else "short",
        mode="explainer" if args.platform == "youtube" else "short"), encoding="utf-8")

    if args.engine == "3d-studio":
        studio_src = Path(__file__).resolve().parent.parent / "templates" / "3d-threejs" / "studio_engine.mjs"
        if studio_src.is_file():
            (p / "studio_engine.mjs").write_text(studio_src.read_text(encoding="utf-8"), encoding="utf-8")
        (p / "index.html").write_text(
            INDEX_3D_STUDIO_TEMPLATE.format(
                title=args.title, width=dims[0], height=dims[1], fps=args.fps, duration=args.duration, style=args.style,
                archetype=args.archetype
            ),
            encoding="utf-8",
        )
        (p / "render.mjs").write_text(RENDER_3D_MJS_TEMPLATE.format(), encoding="utf-8")
    else:
        (p / "index.html").write_text(
            INDEX_HTML_TEMPLATE.format(
                title=args.title, width=dims[0], height=dims[1], fps=args.fps, duration=args.duration
            ),
            encoding="utf-8",
        )
        (p / "render.mjs").write_text(RENDER_MJS_TEMPLATE, encoding="utf-8")

    expected = ["config.json", "shots.json", "bible.md", "index.html", "render.mjs", "package.json", "README.md"]
    if args.engine == "3d-studio":
        expected.append("studio_engine.mjs")
    missing = [f for f in expected if not (p / f).is_file()]
    print(f"SCAFFOLD: {'PASS' if not missing else 'FAIL'} — {args.engine} project at {p} ({dims[0]}x{dims[1]} @ "
          f"{args.fps}fps, {args.duration}s, {len(shots['shots'])} beats)" + (f" | missing: {missing}" if missing else ""))
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
