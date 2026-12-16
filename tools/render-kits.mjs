#!/usr/bin/env node
// Render kits: video skills that draw with an engine (Blender, Three.js, canvas, Python) or a cloud model.
// Each kit folder holds a render.json manifest (studio/render-flow/references/manifest.md). The manifest is the one
// source for the kit's bundle.json row, so a new kit is a new folder plus a sync.
//   node tools/render-kits.mjs import <folder of kit zips>   unpack new kits into their bundle, never overwrites a kit
//   node tools/render-kits.mjs sync                          check every manifest, rewrite the bundle.json files
//   node tools/render-kits.mjs sync --check                  write nothing, exit 1 on a bad manifest or stale bundle.json
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
export const ENGINES = ['blender', 'three', 'canvas', 'python', 'cloud', 'prompt'];
export const VOICE = ['none', 'builtin', 'external'];
export const MAX = 20, USE_MAX = 60;
const BUNDLES = {
  'render-3d': 'Blender and Three.js kits',
  'render-2d': 'canvas and Python drawing kits',
  'render-cloud': 'kits that need a cloud model account',
};
// zip base name -> bundle. A zip not listed here is refused, so a new kit is a deliberate choice of bundle.
const HOME = {
  '3d-science-shorts': 'render-3d', 'armor-test-studio': 'render-3d', 'couple-story-skill': 'render-3d',
  'fake-game-ad': 'render-3d', 'history-i-guess': 'render-3d', 'in-this-town-skill': 'render-3d',
  'military-history-explainers': 'render-3d', 'nico-elsewhere-kit': 'render-3d', 'popup-book-studio': 'render-3d',
  'rule-world-studio': 'render-3d', 'stickfit-reel-skill': 'render-3d', 'stickman-advanced': 'render-3d',
  'stickman-whatif-studio': 'render-3d', 'story-video-studio': 'render-3d', 'street-scam': 'render-3d',
  'whatif-3d-studio': 'render-3d',
  'anime-anatomy-skill': 'render-2d', 'dark-story-reels': 'render-2d', 'doodle-love-story': 'render-2d',
  'explainer-reel-studio': 'render-2d', 'map-stories': 'render-2d', 'mindset-race': 'render-2d',
  'moment-reel': 'render-2d', 'motion-design-studio': 'render-2d', 'perfect-loop': 'render-2d',
  'riddle-studio': 'render-2d', 'science-shorts-studio': 'render-2d',
  'ai-history-shorts': 'render-cloud', 'ai-ugc-skill': 'render-cloud', 'cinematic-ai-film-skill': 'render-cloud',
  'self-install-reel-skill': 'render-cloud', 'zack-style-explainer-skill': 'render-cloud',
};
const DROP = new Set(['__MACOSX', '.DS_Store', '__pycache__', 'node_modules', '.git', '.github', 'tests', 'test', 'dist', 'build']);
const field = (text, key) => new RegExp(`^${key}:[ \\t]*(.*?)\\s*$`, 'm').exec(text)?.[1].replace(/^(['"])(.*)\1$/, '$2');

function findSkill(dir, depth = 0) {  // shallowest folder with a SKILL.md
  if (existsSync(path.join(dir, 'SKILL.md'))) return dir;
  if (depth > 3) return null;
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    if (!e.isDirectory() || DROP.has(e.name)) continue;
    const hit = findSkill(path.join(dir, e.name), depth + 1);
    if (hit) return hit;
  }
  return null;
}

function importKits(from) {
  for (const zip of readdirSync(from).filter((f) => f.endsWith('.zip')).sort()) {
    const base = zip.slice(0, -4);
    if (/ \(\d+\)$/.test(base)) { console.log(`skip\t${zip}\tduplicate download`); continue; }
    const bundle = HOME[base];
    if (!bundle) { console.log(`refused\t${zip}\tadd it to HOME in tools/render-kits.mjs`); process.exitCode = 1; continue; }
    const tmp = mkdtempSync(path.join(tmpdir(), 'kit-'));
    execFileSync('unzip', ['-qo', path.join(from, zip), '-d', tmp]);
    const tops = readdirSync(tmp, { withFileTypes: true }).filter((e) => e.isDirectory() && !DROP.has(e.name));
    const src = findSkill(tmp) ?? (tops.length === 1 ? path.join(tmp, tops[0].name) : tmp);
    const skillFile = path.join(src, 'SKILL.md');
    const name = (existsSync(skillFile) && field(readFileSync(skillFile, 'utf8'), 'name')) || base.replace(/-(skill|kit)$/, '');
    const dest = path.join(root, bundle, name);
    if (existsSync(dest)) { console.log(`kept\t${bundle}/${name}`); rmSync(tmp, { recursive: true }); continue; }
    mkdirSync(path.dirname(dest), { recursive: true });
    cpSync(src, dest, { recursive: true, filter: (file) => !DROP.has(path.basename(file)) && !file.endsWith('.pyc') });
    if (!existsSync(path.join(dest, 'SKILL.md'))) {
      // The kit ships a README and a guide but no SKILL.md. Start one from the README; the kit's owner rewrites it.
      const readme = existsSync(path.join(dest, 'README.md')) ? readFileSync(path.join(dest, 'README.md'), 'utf8') : '';
      const para = readme.split(/\n\s*\n/).map((p) => p.replace(/\s+/g, ' ').trim()).find((p) => p && !/^[#>!\[<|`-]/.test(p)) ?? name;
      writeFileSync(path.join(dest, 'SKILL.md'), `---\nname: ${name}\ndescription: ${JSON.stringify(para.slice(0, 400))}\n---\n\n# ${name}\n\nRead [README.md](README.md) first.\n`);
    }
    if (!existsSync(path.join(dest, 'render.json'))) {
      const use = `make a ${name.replace(/-/g, ' ')} video`.slice(0, USE_MAX);
      writeFileSync(path.join(dest, 'render.json'), `${JSON.stringify({ version: 1, use }, null, 2)}\n`);
    }
    rmSync(tmp, { recursive: true });
    console.log(`added\t${bundle}/${name}`);
  }
}

// Returns the problems in one manifest. `full` is false for a kit that was imported and not yet described.
export function checkManifest(m, where) {
  const bad = [], text = (v) => typeof v === 'string' && v.trim() !== '';
  const need = (ok, msg) => { if (!ok) bad.push(`${where}: ${msg}`); };
  need(m.version === 1, 'version must be 1');
  need(text(m.use) && m.use.length <= USE_MAX && !/[\r\n]/.test(m.use), `use must be one line of at most ${USE_MAX} characters`);
  need(ENGINES.includes(m.engine), `engine must be one of ${ENGINES.join(', ')}`);
  need(Array.isArray(m.needs) && m.needs.every(text), 'needs must list the programs the kit runs');
  need(Array.isArray(m.accounts) && m.accounts.every(text), 'accounts must list the paid accounts or keys, or be empty');
  need((m.engine === 'cloud') === (m.accounts?.length > 0), 'engine cloud and a nonempty accounts list go together');
  need(m.setup === null || text(m.setup), 'setup must be a command or null');
  need(text(m.story), 'story must say which file the agent writes for one video');
  need(text(m.render), 'render must be the command that makes the video');
  need(m.draft === null || text(m.draft), 'draft must be the fast low-resolution variant of render, or null');
  need(m.proof === null || (text(m.proof?.cmd) && text(m.proof?.out)), 'proof must be {cmd, out} for the shipped example, or null');
  need(m.engine === 'cloud' || m.engine === 'prompt' || m.proof !== null, 'an engine kit needs a proof command');
  need(VOICE.includes(m.voice), `voice must be one of ${VOICE.join(', ')}`);
  need(m.voice_in === null || text(m.voice_in), 'voice_in must say how to hand the kit a finished voice file, or null');
  need(/^\d+:\d+$/.test(m.aspect ?? ''), 'aspect must look like 9:16');
  need(Array.isArray(m.fits) && m.fits.length > 0 && m.fits.every(text), 'fits must list what the format suits');
  need(text(m.look), 'look must describe the visual style in one line');
  return bad;
}

export function kits() {
  const list = [];
  for (const bundle of Object.keys(BUNDLES)) {
    const dir = path.join(root, bundle);
    if (!existsSync(dir)) continue;
    for (const e of readdirSync(dir, { withFileTypes: true })) {
      const file = path.join(dir, e.name, 'render.json');
      if (e.isDirectory() && existsSync(file)) list.push({ bundle, name: e.name, file, manifest: JSON.parse(readFileSync(file, 'utf8')) });
    }
  }
  return list.sort((a, b) => a.name.localeCompare(b.name));
}

function sync(check) {
  const problems = [], all = kits();
  for (const kit of all) problems.push(...checkManifest(kit.manifest, `${kit.bundle}/${kit.name}/render.json`));
  for (const [bundle, what] of Object.entries(BUNDLES)) {
    const mine = all.filter((k) => k.bundle === bundle);
    if (!mine.length) continue;
    if (mine.length > MAX) problems.push(`${bundle}: ${mine.length} kits, over the ${MAX} a bundle index may hold; open a new bundle`);
    const file = path.join(root, bundle, 'bundle.json');
    const rows = mine.map((k) => `    ${JSON.stringify({ name: k.name, domain: 'video', use: k.manifest.use })}`).join(',\n');
    const source = `Creator video kits (${what}); author and license per kit in ${bundle}/AUTHORS.md`;
    const text = `{\n  "name": "${bundle}",\n  "source": ${JSON.stringify(source)},\n  "license": "Per kit, see AUTHORS.md",\n  "skills": [\n${rows}\n  ]\n}\n`;
    const stale = !existsSync(file) || readFileSync(file, 'utf8') !== text;
    if (stale && check) problems.push(`out of date: ${bundle}/bundle.json (run: node tools/render-kits.mjs sync)`);
    else if (stale) writeFileSync(file, text);
  }
  for (const p of problems) console.error(p);
  if (problems.length) process.exitCode = 1;
  else console.log(`render kits ok (${all.length})`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [cmd, arg] = process.argv.slice(2);
  if (cmd === 'import' && arg && statSync(arg, { throwIfNoEntry: false })?.isDirectory()) importKits(path.resolve(arg));
  else if (cmd === 'sync') sync(arg === '--check');
  else { console.error('usage: render-kits.mjs import <folder of zips> | sync [--check]'); process.exitCode = 2; }
}
