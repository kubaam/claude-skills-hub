// Fast deterministic multi-worker Playwright renderer for canvas/HTML reels.
// Usage:
//   node parallel_render.mjs stills 0.15,1.62,...
//   node parallel_render.mjs video out_silent.mp4 [workers=4]
import { createRequire } from 'module';
import { spawn } from 'child_process';
import fs from 'fs';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

(async () => {
  const mode = process.argv[2];
  const launchOpts = {
    ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}),
    args: ['--allow-file-access-from-files', '--disable-dev-shm-usage'],
  };
  const browser = await chromium.launch(launchOpts);
  const url = 'file://' + process.cwd().replace(/\\/g, '/') + '/web/index.html';

  async function initPage() {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    page.on('pageerror', e => console.error('[pageerr]', e.message));
    await page.goto(url, { waitUntil: 'load' });
    await page.evaluate(async () => {
      try {
        await document.fonts.load('700 40px Poppins');
        await document.fonts.load('700 40px Lora');
        await document.fonts.load('600 40px Lora');
        await document.fonts.ready;
      } catch (_) {}
    });
    return page;
  }

  if (mode === 'stills') {
    const page = await initPage();
    const times = process.argv[3].split(',').map(Number);
    fs.mkdirSync('stills', { recursive: true });
    for (const t of times) {
      const f = Math.max(0, Math.round(t * 30));
      const d = await page.evaluate(fr => { window.renderFrame(fr); return window.grab(0.92); }, f);
      fs.writeFileSync(`stills/s_${t.toFixed(2)}.jpg`, Buffer.from(d.split(',')[1], 'base64'));
    }
    await page.close();
    await browser.close();
    return;
  }

  const outF = process.argv[3] || 'silent.mp4';
  const workers = Math.max(1, Math.min(8, Number(process.argv[4] || process.env.RENDER_WORKERS || 4)));
  const pages = await Promise.all(Array.from({ length: workers }, () => initPage()));
  const total = await pages[0].evaluate(() => window.TOTAL_FRAMES);

  const ff = spawn(
    'ffmpeg',
    [
      '-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg',
      '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', outF,
    ],
    { stdio: ['pipe', 'inherit', 'inherit'] }
  );

  const BATCH = 16;
  const t0 = Date.now();
  for (let base = 0; base < total; base += BATCH * workers) {
    const chunkJobs = [];
    for (let w = 0; w < workers; w++) {
      const startF = base + w * BATCH;
      if (startF >= total) break;
      const endF = Math.min(total, startF + BATCH);
      chunkJobs.push(
        pages[w].evaluate(({ s, e }) => {
          const out = [];
          for (let f = s; f < e; f++) {
            window.renderFrame(f);
            out.push(window.grab(0.95).split(',')[1]);
          }
          return out;
        }, { s: startF, e: endF })
      );
    }
    const batches = await Promise.all(chunkJobs);
    for (const arr of batches) {
      for (const b64 of arr) {
        if (!ff.stdin.write(Buffer.from(b64, 'base64'))) {
          await new Promise(r => ff.stdin.once('drain', r));
        }
      }
    }
    const done = Math.min(total, base + BATCH * workers);
    if (done % (BATCH * workers * 2) === 0 || done === total) {
      console.log(`frame ${done}/${total} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
    }
  }

  ff.stdin.end();
  const code = await new Promise(r => ff.on('close', r));
  await Promise.all(pages.map(p => p.close()));
  await browser.close();
  if (code !== 0) process.exit(code);
})();
