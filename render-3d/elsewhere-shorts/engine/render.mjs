// Render a shotlist to MP4 (one file per shot, then joined), or test stills.
//   node render.mjs ../projects/demo/shotlist.json                   -> ../projects/demo/out/final.mp4
//   node render.mjs ../projects/demo/shotlist.json --stills 0:2,5:1  -> still_<shot>_<sec>.jpg for checking
//   options: --workers 3   --only 4,5 (re-render some shots)   --chrome "C:\path\chrome.exe"
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn, execFileSync } from 'node:child_process';
import { chromium } from 'playwright-core'; import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2); const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const listPath = path.resolve(args[0]); const list = JSON.parse(fs.readFileSync(listPath, 'utf8'));
const proj = path.dirname(listPath), outDir = path.join(proj, 'out'); fs.mkdirSync(outDir, { recursive: true });
const FPS = list.fps || 30, root = path.dirname(fileURLToPath(import.meta.url));
const types = { '.html': 'text/html', '.js': 'text/javascript', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404).end(); return; } r.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(ok => srv.listen(0, ok)); const url = `http://127.0.0.1:${srv.address().port}/index.html`;

const chromePaths = [opt('chrome'), process.env.CHROME, '/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe'].filter(Boolean);
const executablePath = chromePaths.find(p => fs.existsSync(p));
const browser = await chromium.launch({ executablePath, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
async function newPage() { const pg = await browser.newPage({ viewport: { width: 400, height: 700 } }); pg.on('pageerror', e => console.error('page error:', e.message)); await pg.goto(url); await pg.waitForFunction('window.FERN_READY'); await pg.evaluate(([l, nc]) => { window.NOCAP = nc; return FERN.load(l); }, [list, args.includes('--nocap')]); return pg; }

if (opt('stills')) {
  const pg = await newPage();
  for (const s of opt('stills').split(',')) { const [i, t] = s.split(':').map(Number); const d = await pg.evaluate(([i, t]) => FERN.frame(i, t), [i, t]); const f = path.join(outDir, `still_${i}_${t}.jpg`); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); console.log(f); }
  await browser.close(); srv.close(); process.exit(0);
}

const only = opt('only') ? opt('only').split(',').map(Number) : list.shots.map((_, i) => i);
const queue = [...only]; const workers = +opt('workers', 3);
async function renderShot(pg, i) {
  const n = Math.round(list.shots[i].dur * FPS), tmp = path.join(outDir, `shot_${String(i).padStart(2, '0')}.part.mp4`), fin = tmp.replace('.part', '');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'noise=alls=4:allf=t,vignette=PI/4.5,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-r', String(FPS), tmp]);
  for (let f = 0; f < n; f++) { const d = await pg.evaluate(([i, t]) => FERN.frame(i, t), [i, f / FPS]); if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(ok => ff.stdin.once('drain', ok)); }
  ff.stdin.end(); await new Promise((ok, no) => ff.on('close', c => c === 0 ? ok() : no(new Error('ffmpeg failed on shot ' + i))));
  fs.renameSync(tmp, fin); console.log('shot', i, 'done', n, 'frames');
}
await Promise.all(Array.from({ length: Math.min(workers, queue.length) }, async () => { const pg = await newPage(); while (queue.length) await renderShot(pg, queue.shift()); await pg.close(); }));
await browser.close(); srv.close();

// join shots, then add voiceover + room tone
const files = list.shots.map((_, i) => `file 'shot_${String(i).padStart(2, '0')}.mp4'`).join('\n'); fs.writeFileSync(path.join(outDir, 'shots.txt'), files);
const silent = path.join(outDir, 'silent.mp4'); execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(outDir, 'shots.txt'), '-c', 'copy', silent]);
const total = list.shots.reduce((a, s) => a + s.dur, 0), final = path.join(outDir, 'final.mp4');
const tone = `anoisesrc=color=brown:amplitude=0.06:d=${total},lowpass=f=320,volume=0.7[n];sine=f=55:d=${total},volume=0.05[s];[n][s]amix=inputs=2:normalize=0,afade=t=in:d=1,afade=t=out:st=${total - 1.5}:d=1.5[bed]`;
const vo = list.audio ? path.resolve(proj, list.audio) : null;
const a = ['-y', '-loglevel', 'error', '-i', silent];
if (vo && fs.existsSync(vo)) a.push('-i', vo, '-filter_complex', `${tone};[1:a]volume=1.0[v];[bed][v]amix=inputs=2:normalize=0:duration=first[a]`, '-map', '0:v', '-map', '[a]');
else a.push('-filter_complex', `${tone};[bed]anull[a]`, '-map', '0:v', '-map', '[a]');
a.push('-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', String(total), '-movflags', '+faststart', final);
execFileSync('ffmpeg', a); console.log('done:', final);
