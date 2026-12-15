#!/usr/bin/env node
// Regroup skills into bundles as tools/bundle-map.json says, then write every bundle.json and tools/standalone.json.
//   node tools/move-skills.mjs [--root <dir>] [--dry-run]   (a dry run lists the folder moves and stops)
// Safe to rerun: on a tree that is already moved it only rewrites the manifests from tools/skill-use.json.
// A first run does four things in order:
//   1. git mv each skill folder to <bundle>/<skill> (plain rename outside a git repo) and drop the dissolved bundles;
//   2. keep one LICENSE or NOTICE per bundle when every copy in it is identical, per-skill copies when they differ;
//   3. fix relative links and paths in text files that pointed at a moved folder;
//   4. write the manifests. An existing bundle.json keeps its source and license; a new one takes them from
//      BUNDLE_SOURCES below or from <root>/tools/bundle-sources.json.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, rmdirSync, statSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { MAX_USE, skillEntry } from '../helpmekaito/scripts/kaito-catalog.mjs';

const KAITO = { source: 'Kaito Junior', license: 'MIT' };
const BUNDLE_SOURCES = {
  motion: { source: '[emilkowalski/skills](https://github.com/emilkowalski/skills) commit `8191efe18fc813cc77854c0b7dc10960d18130fa`, Emil Kowalski', license: 'MIT' },
  effects: { source: '[MengTo/Skills](https://github.com/MengTo/Skills), Meng To', license: 'MIT' },
  hyperframes: { source: '[heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) v0.10.40 (refreshed core skills and pinned CLI), HeyGen, Inc.', license: 'Apache-2.0' },
  research: { source: '[leiverkus/research-superpowers](https://github.com/leiverkus/research-superpowers) v0.50.1, Patrick Leiverkus', license: 'MIT' },
  growth: { source: '[coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) commit `0e8a5183e8c9837db26a5645cdb536912c548ceb`, Corey Haines', license: 'MIT' },
  anthropic: { source: '[anthropics/skills](https://github.com/anthropics/skills) commit `c82f95bc9d46711013adb11f692bcd915f559ce0` (`skills/<name>`), Anthropic. `frontend-design` carries only the Anthropic attribution, with no pinned commit', license: 'Apache-2.0, also in each skill\'s `LICENSE.txt`' },
  taste: { source: '[leonxlnx/taste-skill](https://github.com/leonxlnx/taste-skill), Leonxlnx. `design-taste-frontend` is v2.5.1 (`skills/taste-skill`). `stitch-design-taste`, `image-to-code`, `imagegen-frontend-web`, `imagegen-frontend-mobile` and `brandkit` are the last versions before upstream moved them to [Leonxlnx/taste-skill-classics](https://github.com/Leonxlnx/taste-skill-classics) and [Leonxlnx/imagegen-skills](https://github.com/Leonxlnx/imagegen-skills) on 2026-10-19', license: 'MIT' },
  bora: { source: '[boraoztunc/skills](https://github.com/boraoztunc/skills), Bora Öztunç', license: 'MIT, stated in its README; the repository ships no license file of its own' },
  superpowers: { source: '[obra/superpowers](https://github.com/obra/superpowers) v7.1.0 commit `522986dabe61efd8bee711a6ffe30df679cf6195`, Jesse Vincent', license: 'MIT' },
  vercel: { source: '[vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills), Vercel. `vercel-react-best-practices` is at commit `18e8440f8e9eebe072fe1617bf19af957e942a97`. `web-design-guidelines` 1.1.0 is at commit `53b6e3ddf96b3fa83af97b1783ed805b582ad3a7` of the same repo, with rules bundled from [vercel-labs/web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines) commit `434b7f91364665f2f733b310ec54809bf8f37937`', license: 'MIT' },
  performance: { source: 'brotzky/performance-skills (the repository is no longer public)', license: 'not confirmed: no license text was vendored' },
  studio: KAITO,
  ops: KAITO,
  sales: KAITO,
  marketing: KAITO,
  instagram: KAITO,
  better: { source: '[jakubkrehel/skills](https://github.com/jakubkrehel/skills) commit `f8457b0f6c786ae1342d20ecd85ef8e332d652a2`, Jakub Krehel', license: 'MIT' },
  higgsfield: { source: '[higgsfield-ai/skills](https://github.com/higgsfield-ai/skills), Higgsfield AI', license: 'MIT' },
  ponytail: { source: '[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) v5.4.0 commit `4b36f09c2754e7663f93afe1ee8b79b684e59356`, DietrichGebert', license: 'MIT' },
};
const LICENSE_FILES = ['LICENSE', 'NOTICE'];  // LICENSE.txt stays beside its skill: a SKILL.md names it in its frontmatter
const SKIP_DIRS = new Set(['.git', '.codegraph', 'node_modules', 'dist']);
const TEXT_LIMIT = 4 * 1024 * 1024;

const args = process.argv.slice(2);
const flag = (name) => args.includes(name);
const rootArg = args.indexOf('--root') >= 0 ? args[args.indexOf('--root') + 1] : null;
const root = path.resolve(rootArg ?? fileURLToPath(new URL('../', import.meta.url)));
const dry = flag('--dry-run');
const inGit = existsSync(path.join(root, '.git'));
const abs = (...p) => path.join(root, ...p);
const readJson = (file) => JSON.parse(readFileSync(file, 'utf8'));
const sha = (file) => createHash('sha256').update(readFileSync(file)).digest('hex');
const isFile = (p) => statSync(p, { throwIfNoEntry: false })?.isFile();
const isDir = (p) => statSync(p, { throwIfNoEntry: false })?.isDirectory();
const fail = (message) => { console.error(`move-skills: ${message}`); process.exit(1); };
const names = (entries) => entries.map((entry) => (typeof entry === 'string' ? entry : entry.name));

function git(...argv) { execFileSync('git', ['-C', root, ...argv], { stdio: ['ignore', 'pipe', 'inherit'] }); }
function move(from, to) {
  if (dry) { console.log(`mv ${from} ${to}`); return; }
  mkdirSync(path.dirname(abs(to)), { recursive: true });
  if (inGit) { try { git('mv', from, to); return; } catch { /* untracked: fall through to a plain rename */ } }
  renameSync(abs(from), abs(to));
}
function remove(file) {
  if (dry) { console.log(`rm ${file}`); return; }
  if (inGit) { try { git('rm', '-q', '-f', '--', file); return; } catch { /* untracked */ } }
  rmSync(abs(file), { force: true });
}

const mapFile = abs('tools/bundle-map.json');
if (!isFile(mapFile)) fail(`${mapFile} not found`);
const map = readJson(mapFile);
const useFile = abs('tools/skill-use.json');
if (!isFile(useFile)) fail(`${useFile} not found`);
const use = readJson(useFile);
const sources = { ...BUNDLE_SOURCES, ...(isFile(abs('tools/bundle-sources.json')) ? readJson(abs('tools/bundle-sources.json')) : {}) };

// Where each skill is now: flat at the top, or inside a bundle folder.
const here = new Map();
for (const entry of readdirSync(root, { withFileTypes: true })) {
  if (!entry.isDirectory() || entry.name.startsWith('.') || SKIP_DIRS.has(entry.name)) continue;
  const dir = abs(entry.name);
  if (isFile(path.join(dir, 'SKILL.md'))) here.set(entry.name, entry.name);
  if (isFile(path.join(dir, 'bundle.json'))) {
    for (const name of names(readJson(path.join(dir, 'bundle.json')).skills ?? [])) {
      if (isDir(path.join(dir, name))) here.set(name, `${entry.name}/${name}`);
    }
  }
}

// A rerun after an interrupted move: skills already in a bundle folder that has no manifest yet.
for (const [bundle, list] of Object.entries(map.bundles)) {
  for (const name of list ?? []) if (isFile(abs(bundle, name, 'SKILL.md'))) here.set(name, `${bundle}/${name}`);
}

const members = new Map();  // bundle -> skill names in the order of the manifest
const owner = new Map();    // skill -> bundle
for (const [bundle, list] of Object.entries(map.bundles)) {
  const current = list ?? names(isFile(abs(bundle, 'bundle.json')) ? readJson(abs(bundle, 'bundle.json')).skills : []);
  if (!current.length) fail(`bundle ${bundle} has no members`);
  members.set(bundle, current);
  for (const skill of current) {
    if (owner.has(skill)) fail(`${skill} is in both ${owner.get(skill)} and ${bundle}`);
    owner.set(skill, bundle);
  }
}
for (const skill of map.standalone) {
  if (owner.has(skill)) fail(`${skill} is both standalone and in ${owner.get(skill)}`);
  owner.set(skill, null);
}
const unmapped = [...here.keys()].filter((skill) => !owner.has(skill) && skill !== 'gstack');
if (unmapped.length) fail(`not in tools/bundle-map.json: ${unmapped.join(', ')}`);
for (const skill of owner.keys()) if (!here.has(skill) && skill !== 'gstack') fail(`skill ${skill} is in the map but has no folder`);

// 1. Moves.
const moves = [];  // {from, to}, repo-relative
for (const [skill, bundle] of owner) {
  if (!bundle || !here.has(skill)) continue;
  const to = `${bundle}/${skill}`;
  if (here.get(skill) !== to) moves.push({ from: here.get(skill), to });
}
const clash = moves.find((m) => existsSync(abs(m.to)));
if (clash) fail(`${clash.to} already exists`);
for (const m of moves) move(m.from, m.to);
if (dry) { console.log(`would move ${moves.length} folders; a dry run stops here`); process.exit(0); }
// A bundle that is not in the map is dissolved once its skills are out.
for (const entry of readdirSync(root, { withFileTypes: true })) {
  if (!entry.isDirectory() || map.bundles[entry.name] !== undefined || !isFile(abs(entry.name, 'bundle.json'))) continue;
  remove(`${entry.name}/bundle.json`);
  if (!dry && isDir(abs(entry.name))) { try { rmdirSync(abs(entry.name)); } catch { fail(`${entry.name} still holds files after its skills moved`); } }
}

// 2. One LICENSE or NOTICE per bundle when every copy is identical.
for (const [bundle, list] of members) {
  for (const base of LICENSE_FILES) {
    const copies = list.map((skill) => `${bundle}/${skill}/${base}`).filter((p) => (dry ? existsSync(abs(p)) : isFile(abs(p))));
    if (!copies.length || new Set(copies.map((p) => sha(abs(p)))).size > 1) continue;
    const at = `${bundle}/${base}`;
    if (existsSync(abs(at))) { if (sha(abs(at)) !== sha(abs(copies[0]))) continue; }
    else move(copies[0], at);
    for (const copy of copies) if (existsSync(abs(copy))) remove(copy);
  }
}

// 3. Paths in text files. Old location of a path: undo the moves; new location: apply them.
const bySize = [...moves].sort((a, b) => b.from.length - a.from.length);
const toNew = (p) => {
  for (const m of bySize) if (p === m.from || p.startsWith(`${m.from}/`)) return m.to + p.slice(m.from.length);
  return p;
};
const toOld = (p) => {
  for (const m of moves) if (p === m.to || p.startsWith(`${m.to}/`)) return m.from + p.slice(m.to.length);
  return p;
};
const linkToken = /(?<![A-Za-z0-9_.@~$}\-/])((?:\.\.\/)+|\.\/)([A-Za-z0-9_@][A-Za-z0-9_@.+/-]*)/g;
const mdTarget = /\]\(([A-Za-z0-9_@][A-Za-z0-9_@.+/-]*)([)#])/g;

function retarget(file, token, isMd) {
  const trailing = /[.\-]+$/.exec(token)?.[0] ?? '';
  const bare = trailing ? token.slice(0, -trailing.length) : token;
  const dirOld = path.posix.dirname(toOld(file));
  const oldTarget = path.posix.normalize(path.posix.join(dirOld, bare));
  if (oldTarget.startsWith('..') || path.posix.isAbsolute(oldTarget)) return null;
  const newTarget = toNew(oldTarget);
  if (!existsSync(abs(newTarget))) return null;
  let rel = path.posix.relative(path.posix.dirname(file), newTarget) || '.';
  if (rel === (path.posix.relative(dirOld, oldTarget) || '.')) return null;  // file and target moved together
  if (bare.endsWith('/') && !rel.endsWith('/')) rel += '/';
  if ((bare.startsWith('./') || bare.startsWith('../')) && !rel.startsWith('.')) rel = `./${rel}`;
  if (isMd && !bare.startsWith('.') && rel.startsWith('./')) rel = rel.slice(2);
  return rel === bare ? null : rel + trailing;
}

function textFiles() {
  if (inGit) {
    return execFileSync('git', ['-C', root, 'ls-files', '-co', '--exclude-standard'], { maxBuffer: 1 << 28 }).toString().split('\n')
      .filter(Boolean).filter((f) => isFile(abs(f)));
  }
  const out = [];
  (function walk(dir) {
    for (const entry of readdirSync(abs(dir), { withFileTypes: true })) {
      const rel = dir ? `${dir}/${entry.name}` : entry.name;
      if (entry.isDirectory()) { if (!SKIP_DIRS.has(entry.name)) walk(rel); }
      else if (entry.isFile()) out.push(rel);
    }
  })('');
  return out;
}

const edits = [];  // computed first and written after, so a failure leaves the files alone
if (moves.length) {
  for (const file of textFiles()) {
    if (file.startsWith('tools/bundle-')) continue;
    let size;
    try { size = statSync(abs(file)).size; } catch { continue; }
    if (size > TEXT_LIMIT) continue;
    const buffer = readFileSync(abs(file));
    if (buffer.includes(0)) continue;
    const text = buffer.toString('utf8');
    if (file === '.claude-plugin/marketplace.json') {  // plugin skill paths are relative to the repository root
      const next = text.replace(/"\.\/([A-Za-z0-9_@][^"]*)"/g, (all, p) => (toNew(p) === p ? all : `"./${toNew(p)}"`));
      if (next !== text) edits.push([file, next]);
      continue;
    }
    const isMd = /\.(md|mdx)$/i.test(file);
    let next = text.replace(linkToken, (all, lead, rest) => {
      const rel = retarget(file, lead + rest, false);
      return rel ?? all;
    });
    if (isMd) next = next.replace(mdTarget, (all, target, end) => {
      const rel = retarget(file, target, true);
      return rel ? `](${rel}${end}` : all;
    });
    if (next !== text) edits.push([file, next]);
  }
}
for (const [file, next] of edits) writeFileSync(abs(file), next);
const rewritten = edits.length;

// 4. Manifests.
const line = (entry) => `    ${JSON.stringify(entry).replace(/":/g, '": ').replace(/,"/g, ', "')}`;
const missing = [];
const describe = (skill) => {
  const info = use[skill];
  if (!info) { missing.push(skill); return null; }
  try { return skillEntry({ name: skill, domain: info.domain, use: info.use }); }
  catch (error) { fail(error.message); }
};
const written = [];
for (const [bundle, list] of members) {
  const file = abs(bundle, 'bundle.json');
  const previous = isFile(file) ? readJson(file) : null;
  const migrated = previous && Array.isArray(previous.skills) && previous.skills.every((s) => typeof s === 'object');
  const meta = migrated ? previous : (sources[bundle] ?? previous);
  if (!meta?.source || !meta?.license) fail(`no source and license for bundle ${bundle}; add it to tools/bundle-sources.json`);
  const rows = list.map(describe).filter(Boolean);
  const text = `{\n  "name": ${JSON.stringify(bundle)},\n  "source": ${JSON.stringify(meta.source)},\n  "license": ${JSON.stringify(meta.license)},\n  "skills": [\n${rows.map(line).join(',\n')}\n  ]\n}\n`;
  written.push([file, text]);
}
const standaloneRows = map.standalone.map(describe).filter(Boolean);
written.push([abs('tools/standalone.json'), `{\n  "skills": [\n${standaloneRows.map(line).join(',\n')}\n  ]\n}\n`]);
if (missing.length) fail(`no entry in tools/skill-use.json for: ${missing.join(', ')}`);
let changed = 0;
for (const [file, text] of written) {
  if (existsSync(file) && readFileSync(file, 'utf8') === text) continue;
  changed++;
  if (dry) console.log(`write ${path.relative(root, file)}`);
  else writeFileSync(file, text);
}
console.log(`${dry ? 'would move' : 'moved'} ${moves.length} folders, rewrote ${rewritten} files, wrote ${changed} manifests (use lines up to ${MAX_USE} characters)`);
