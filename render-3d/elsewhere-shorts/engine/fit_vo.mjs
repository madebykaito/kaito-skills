// Time every shot to the voiceover. Finds the pauses in vo.mp3 and gives each shot
// the stretch of audio that holds its line, so captions and cuts land on the voice.
//   node fit_vo.mjs ../projects/<slug>/shotlist.json
import fs from 'node:fs'; import path from 'node:path'; import { spawnSync } from 'node:child_process';
const listPath = path.resolve(process.argv[2]); const list = JSON.parse(fs.readFileSync(listPath, 'utf8'));
const vo = path.resolve(path.dirname(listPath), list.audio || 'vo.mp3');
if (!fs.existsSync(vo)) { console.error('No voiceover found at', vo); process.exit(1); }
const run = a => { const r = spawnSync('ffmpeg', a, { encoding: 'utf8' }); return (r.stderr || '') + (r.stdout || ''); };
const log = run(['-hide_banner', '-i', vo, '-af', 'silencedetect=noise=-38dB:d=0.18', '-f', 'null', '-']);
const total = +log.match(/Duration: (\d+):(\d+):([\d.]+)/).slice(1).reduce((a, x, i) => a + x * [3600, 60, 1][i], 0);
const sil = []; let st = null;
for (const ln of log.split('\n')) { const a = ln.match(/silence_start: ([\d.]+)/), b = ln.match(/silence_end: ([\d.]+)/); if (a) st = +a[1]; if (b && st != null) { sil.push([st, +b[1]]); st = null; } }
const speechStart = sil.length && sil[0][0] < 0.05 ? sil[0][1] : 0;
const words = list.shots.map(s => (s.vo || '').split(/\s+/).filter(Boolean).length), all = words.reduce((a, b) => a + b, 0);
// pick one pause per cut, nearest to where the word count says the cut should be
let cum = 0, cuts = [], used = new Set();
for (let i = 0; i < list.shots.length - 1; i++) {
  cum += words[i]; const want = speechStart + (total - speechStart) * cum / all;
  let best = null; sil.forEach((s, k) => { if (used.has(k) || s[0] <= (cuts.at(-1) ?? 0)) return; const mid = (s[0] + s[1]) / 2; if (!best || Math.abs(mid - want) < Math.abs(best.mid - want)) best = { k, mid, s }; });
  if (best) { used.add(best.k); cuts.push(best.mid); } else cuts.push(want);
}
// better: every sentence end is a pause. take the (sentences - 1) longest pauses, in time order,
// and cut each shot after its last sentence. falls back to the word-count guess above.
const sents = list.shots.map(s => ((s.vo || '').match(/[^.!?]+[.!?]+/g) || [s.vo || '']).length), nS = sents.reduce((a, b) => a + b, 0);
const inner = sil.filter(([a, b]) => a > speechStart + .05 && b < total - .05);
if (inner.length >= nS - 1) {
  const top = [...inner].sort((x, y) => (y[1] - y[0]) - (x[1] - x[0])).slice(0, nS - 1).sort((x, y) => x[0] - y[0]);
  let k = 0; cuts = list.shots.slice(0, -1).map((s, i) => { k += sents[i]; const [a, b] = top[k - 1]; return (a + b) / 2; });
  console.log('timed by sentences (' + nS + ')');
}
const bounds = [0, ...cuts, total + 0.8];
list.shots.forEach((s, i) => {
  s.dur = +(bounds[i + 1] - bounds[i]).toFixed(3);
  const inner = sil.filter(([a, b]) => a > bounds[i] && b < bounds[i + 1]);
  const talkA = (i === 0 ? speechStart : (sil.find(([a, b]) => Math.abs((a + b) / 2 - bounds[i]) < .01)?.[1] ?? bounds[i])) - bounds[i];
  const lastSil = sil.find(([a]) => a > bounds[i] + talkA && a <= bounds[i + 1] + .01 && Math.abs(a - (cuts[i] ?? total)) < .6);
  s.voStart = +Math.max(0, talkA).toFixed(3); s.voEndPad = +Math.max(.1, s.dur - ((lastSil ? lastSil[0] : Math.min(total, bounds[i + 1])) - bounds[i])).toFixed(3);
  delete s.words; void inner;
});
fs.writeFileSync(listPath, JSON.stringify(list, null, 1));
console.log(`voiceover ${total.toFixed(1)}s, ${list.shots.length} shots timed:`); list.shots.forEach((s, i) => console.log(String(i).padStart(2), s.dur.toFixed(2) + 's', s.vo));
