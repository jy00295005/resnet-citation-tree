// Render docs/index.html?record frame by frame with headless Chrome and encode with ffmpeg.
//   node render.mjs                     full film -> out/resnet-tree-1080p.mp4 (silent)
//   node render.mjs --stills 1,5,12     PNG stills at those seconds -> out/still-*.png
//   node render.mjs --w 720 --h 900     other frame sizes (CSS px; output = size x scale)
//   node render.mjs --page roots        film the six-roots page instead of the ResNet tree
import { chromium } from 'playwright-core';
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
const here = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const W = +arg('w', 1280), H = +arg('h', 720), SCALE = +arg('scale', 1.5), FPS = +arg('fps', 60);
const stills = arg('stills', '') ? arg('stills').split(',').map(Number) : null;
const out = path.join(here, 'out'); mkdirSync(out, { recursive: true });
const name = arg('name', `resnet-tree-${Math.round(H * SCALE)}p`);

const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await (await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: SCALE })).newPage();
page.on('pageerror', e => { console.error('PAGE ERROR', e.message); process.exitCode = 1; });
const pageFile = arg('page', '') ? path.join(arg('page'), 'index.html') : 'index.html';   // --page roots -> docs/roots/index.html
await page.goto(pathToFileURL(path.join(here, '..', 'docs', pageFile)).href + '?record');
await page.waitForFunction('window.__ready===true', null, { timeout: 60000 });
const dur = await page.evaluate('window.__dur');
const shot = async t => { await page.evaluate(ms => window.__frame(ms), t); return page.screenshot({ type: 'png' }); };

if (stills) {
  for (const s of stills.sort((a, b) => a - b)) { writeFileSync(path.join(out, `still-${String(s).padStart(4, '0')}.png`), await shot(s * 1000)); console.log('still', s); }
} else {
  const file = path.join(out, name + '.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', file], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(dur / 1000 * FPS);
  for (let i = 0; i < n; i++) {
    const png = await shot(i * 1000 / FPS);
    if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log(`frame ${i}/${n}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  console.log('wrote', file);
}
await browser.close();
