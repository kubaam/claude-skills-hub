// RicksClips 3D headless GPU renderer: serves shared /engine/* and per-reel /reel/* without copying 250 GLBs.
// Usage:
//   node ricks3d_render.mjs <engine_dir> <reel_dir> stills <t1,t2,...>
//   node ricks3d_render.mjs <engine_dir> <reel_dir> video <out.mp4> [w=1080] [h=1920] [fps=30]
import { createRequire } from 'module';
import http from 'http';
import fs from 'fs';
import path from 'path';
import { spawn } from 'child_process';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const [, , ENGINE_DIR, REEL_DIR, MODE, ARG1, W_ARG = '1080', H_ARG = '1920', FPS_ARG = '30'] = process.argv;
if (!ENGINE_DIR || !REEL_DIR || !MODE) {
  console.error('Usage: node ricks3d_render.mjs <engine_dir> <reel_dir> <stills|video> <arg> [w] [h] [fps]');
  process.exit(2);
}

const MIME = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.json': 'application/json',
  '.css': 'text/css',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf',
};

const engRoot = path.resolve(ENGINE_DIR);
const reelRoot = path.resolve(REEL_DIR);

const srv = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
  let full;
  if (urlPath.startsWith('/reel/')) {
    const rel = urlPath.slice('/reel/'.length);
    if (rel === 'words.json' && !fs.existsSync(path.join(reelRoot, 'words.json'))) {
      full = path.join(reelRoot, 'audio', 'words_new.json');
    } else {
      full = path.join(reelRoot, rel);
    }
    if (!full.startsWith(reelRoot)) { res.writeHead(403); return res.end(); }
  } else {
    const rel = urlPath.startsWith('/engine/') ? urlPath.slice('/engine/'.length) : urlPath.replace(/^\/+/, '');
    full = path.join(engRoot, rel);
    if (!full.startsWith(engRoot)) { res.writeHead(403); return res.end(); }
  }
  if (!fs.existsSync(full) || fs.statSync(full).isDirectory()) {
    res.writeHead(404); return res.end();
  }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(full).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(full).pipe(res);
});

await new Promise(resolve => srv.listen(0, '127.0.0.1', resolve));
const port = srv.address().port;

const glArgs = process.env.RICKS3D_GL === 'd3d11'
  ? ['--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle', '--use-angle=d3d11']
  : ['--enable-webgl', '--ignore-gpu-blocklist', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'];

const browser = await chromium.launch({
  ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}),
  headless: true,
  args: [...glArgs, '--disable-dev-shm-usage'],
});

const W = Number(W_ARG), H = Number(H_ARG), FPS = Number(FPS_ARG);
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('pageerror', e => console.error('[3d-pageerr]', e.message));
page.on('requestfailed', r => console.error('[3d-reqfail]', r.url(), r.failure()?.errorText));

await page.goto(`http://127.0.0.1:${port}/engine/studio.html?w=${W}&h=${H}`, { waitUntil: 'load' });
await page.waitForFunction('window.ready === true', { timeout: 180000 });

if (MODE === 'stills') {
  const times = String(ARG1).split(',').map(Number);
  const stillsDir = path.join(reelRoot, 'stills');
  fs.mkdirSync(stillsDir, { recursive: true });
  for (const t of times) {
    const d = await page.evaluate(ts => window.frame(ts), t);
    fs.writeFileSync(path.join(stillsDir, `s_${t.toFixed(2)}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
  }
  console.log(`rendered ${times.length} 3D stills`);
} else {
  const outPath = path.resolve(reelRoot, ARG1 || 'silent.mp4');
  const total = await page.evaluate(() => window.TOTAL_FRAMES);
  const ff = spawn(
    'ffmpeg',
    ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', outPath],
    { stdio: ['pipe', 'inherit', 'inherit'] }
  );
  const t0 = Date.now();
  for (let f = 0; f < total; f++) {
    const d = await page.evaluate(fr => window.renderFrame(fr), f);
    if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) {
      await new Promise(r => ff.stdin.once('drain', r));
    }
    if ((f + 1) % 60 === 0 || f === total - 1) {
      console.log(`3D frame ${f + 1}/${total} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    }
  }
  ff.stdin.end();
  const code = await new Promise(r => ff.on('close', r));
  if (code !== 0) process.exit(code);
}

await browser.close();
srv.close();
