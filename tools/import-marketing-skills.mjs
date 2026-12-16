#!/usr/bin/env node
// Vendors kostja94/marketing-skills into mkt-* bundles of at most MAX skills each, so every bundle index stays
// small enough for the route ceiling. Rerun it to sync with upstream: use lines already in a bundle.json are kept.
//   node tools/import-marketing-skills.mjs <upstream checkout> [--successors <dir>] [--staging <dir>] [--dry]
// Three kinds of upstream skill are not vendored as they are:
// - Same name as an existing kaito skill: copied to the staging folder (when given) and listed, so the pair can be
//   merged by hand into the existing skill.
// - Merged into an existing kaito skill under another name: listed in tools/marketing-merged.json and skipped.
// - Moved upstream (`status: moved`): an empty pointer to a successor repo. The pointer is skipped and the successor
//   repo is vendored whole from <successors>/<repo> as its own bundle, mkt-<repo>.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { MAX_USE, skillCatalog } from '../helpmekaito/scripts/kaito-catalog.mjs';

export const MAX = 20;
const DOMAIN = { pages: 'frontend', components: 'frontend', content: 'writing' };  // every other category: go-to-market
const SUCCESSORS = { bricks: 'frontend', pagina: 'frontend', 'open-analytics': 'go-to-market' };  // repo -> domain
const args = process.argv.slice(2);
const flag = (name) => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, 2)[1]; };
const staging = flag('--staging'), successors = flag('--successors');
const dry = args.includes('--dry');
const up = path.resolve(args.find((a) => !a.startsWith('--')) ?? '');
const root = fileURLToPath(new URL('../', import.meta.url));
if (!existsSync(path.join(up, 'skills'))) { console.error('usage: import-marketing-skills.mjs <upstream checkout> [--successors <dir>] [--staging <dir>] [--dry]'); process.exit(2); }

const shaOf = (dir) => execFileSync('git', ['-C', dir, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
const sourceOf = (repo, dir) => `[kostja94/${repo}](https://github.com/kostja94/${repo}) commit \`${shaOf(dir)}\`, kostja94`;

function find(dir, out = []) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    if (e.isDirectory()) find(path.join(dir, e.name), out);
    else if (e.name === 'SKILL.md') out.push(dir);
  }
  return out;
}
const field = (text, key) => new RegExp(`^${key}:[ \\t]*(.*?)\\s*$`, 'm').exec(text)?.[1].replace(/^(['"])(.*)\1$/, '$2');
function draftUse(description) {
  let use = description.split(/\. |; /)[0].replace(/[.\s]+$/, '');
  use = use.charAt(0).toLowerCase() + use.slice(1);
  if (use.length > MAX_USE) use = use.slice(0, MAX_USE).replace(/\s+\S*$/, '');
  return use;
}
function read(repoDir) {  // every skill under <repoDir>/skills
  return find(path.join(repoDir, 'skills')).sort().map((dir) => {
    const parts = path.relative(path.join(repoDir, 'skills'), dir).split(path.sep);
    const text = readFileSync(path.join(dir, 'SKILL.md'), 'utf8');
    const name = field(text, 'name'), description = field(text, 'description');
    if (!name || !description) throw new Error(`${dir}: no name or description`);
    return { name, dir, cat: parts[0], sub: parts.length > 2 ? parts[1] : '', description, moved: /^\s+status:\s*moved\s*$/m.test(text) };
  });
}

// Skills that kaito had before any mkt-* bundle: a name clash with one of these is a merge, not a vendored copy.
const { entries, bundles: existing } = skillCatalog(root);
const own = [...entries].filter(([, e]) => !e.bundle?.startsWith('mkt-'));
const taken = new Set(own.map(([name]) => name));
const mergedFile = path.join(root, 'tools/marketing-merged.json');
const merged = existsSync(mergedFile) ? JSON.parse(readFileSync(mergedFile, 'utf8')) : {};
for (const [from, to] of Object.entries(merged)) {
  if (!taken.has(to)) throw new Error(`tools/marketing-merged.json: ${from} points at ${to}, which is not a kaito skill`);
}
// Use lines written for a skill survive a resync, also when the skill lands in another bundle.
const keptUse = new Map([...entries].filter(([, e]) => e.bundle?.startsWith('mkt-') && e.use).map(([name, e]) => [name, e.use]));

const out = new Map();  // bundle -> { source, from, skills }
const clashes = [], moved = [], picked = new Set();
function sort(skill, list) {
  if (merged[skill.name]) return;
  if (taken.has(skill.name)) { clashes.push(skill); return; }
  if (picked.has(skill.name)) return;  // a successor repo wins over the main repo for the same name
  picked.add(skill.name);
  list.push(skill);
}

// Successor repos first: each is one bundle, and its skills replace the pointers left in the main repo.
for (const [repo, domain] of Object.entries(SUCCESSORS)) {
  const dir = successors && path.join(path.resolve(successors), repo);
  if (!dir || !existsSync(path.join(dir, 'skills'))) continue;
  const list = [];
  for (const skill of read(dir)) sort({ ...skill, domain }, list);
  if (list.length > MAX) throw new Error(`${repo}: ${list.length} skills, over the ${MAX} a bundle may hold`);
  if (list.length) out.set(`mkt-${repo}`, { source: sourceOf(repo, dir), from: dir, skills: list });
}

const main = [];
for (const skill of read(up)) {
  if (skill.moved) { moved.push(skill); continue; }
  sort({ ...skill, domain: DOMAIN[skill.cat] ?? 'go-to-market' }, main);
}
// One bundle per category. A category over MAX is split along its upstream subfolders, packed in order.
for (const cat of [...new Set(main.map((s) => s.cat))]) {
  const all = main.filter((s) => s.cat === cat);
  const packs = [];
  if (all.length <= MAX) packs.push(all);
  else for (const sub of [...new Set(all.map((s) => s.sub))]) {
    const group = all.filter((s) => s.sub === sub);
    for (let i = 0; i < group.length; i += MAX) {
      const part = group.slice(i, i + MAX), last = packs.at(-1);
      if (last && last.length + part.length <= MAX) last.push(...part); else packs.push([...part]);
    }
  }
  for (const pack of packs) {
    const base = packs.length === 1 ? `mkt-${cat}` : `mkt-${cat}-${pack[0].sub || 'core'}`;
    let name = base;
    for (let n = 2; out.has(name); n++) name = `${base}-${n}`; // a subfolder over MAX fills more than one bundle
    out.set(name, { source: sourceOf('marketing-skills', up), from: up, skills: pack });
  }
}

const seen = new Set(own.map(([, e]) => e.use));
for (const [bundle, { source, from, skills }] of out) {
  const rows = skills.map((s) => {
    let use = keptUse.get(s.name) ?? draftUse(s.description);
    if (seen.has(use)) use = `${use} (${s.name})`.slice(0, MAX_USE);
    seen.add(use);
    return { name: s.name, domain: s.domain, use };
  });
  console.log(`${bundle}\t${skills.length}`);
  if (dry) continue;
  const dir = path.join(root, bundle);
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  for (const s of skills) cpSync(s.dir, path.join(dir, s.name), { recursive: true });
  cpSync(path.join(from, 'LICENSE'), path.join(dir, 'LICENSE'));
  const body = rows.map((r) => `    ${JSON.stringify(r)}`).join(',\n');
  writeFileSync(path.join(dir, 'bundle.json'), `{\n  "name": ${JSON.stringify(bundle)},\n  "source": ${JSON.stringify(source)},\n  "license": "MIT",\n  "skills": [\n${body}\n  ]\n}\n`);
}
for (const old of existing) {  // a bundle this run no longer produces
  if (!old.startsWith('mkt-') || out.has(old)) continue;
  console.log(`removed\t${old}`);
  if (!dry) rmSync(path.join(root, old), { recursive: true, force: true });
}
for (const s of clashes) {
  console.log(`clash\t${s.name}`);
  if (staging && !dry) cpSync(s.dir, path.join(staging, s.name), { recursive: true });
}
const count = [...out.values()].reduce((n, b) => n + b.skills.length, 0);
console.log(`skills=${count} bundles=${out.size} clashes=${clashes.length} merged=${Object.keys(merged).length} moved_pointers_skipped=${moved.length}`);
