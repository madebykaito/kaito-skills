#!/usr/bin/env node
// Vendors kostja94/marketing-skills into mkt-* bundles of at most MAX skills each, so every bundle index stays
// small enough for the route ceiling. Rerun it to sync with upstream: use lines already in a bundle.json are kept.
//   node tools/import-marketing-skills.mjs <upstream checkout> [--staging <dir>] [--dry]
// A skill whose name an existing kaito skill already has is not vendored. It is copied to the staging folder
// (when given) and listed, so the pair can be merged by hand into the existing skill. A skill merged into an existing
// one under a different name is listed in tools/marketing-merged.json and skipped.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { MAX_USE, skillCatalog } from '../helpmekaito/scripts/kaito-catalog.mjs';

export const MAX = 20;
const DOMAIN = { pages: 'pages', components: 'pages', content: 'writing' };  // every other category: seo-marketing
const args = process.argv.slice(2);
const flag = (name) => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, 2)[1]; };
const staging = flag('--staging');
const dry = args.includes('--dry');
const up = path.resolve(args.find((a) => !a.startsWith('--')) ?? '');
const root = fileURLToPath(new URL('../', import.meta.url));
if (!existsSync(path.join(up, 'skills'))) { console.error('usage: import-marketing-skills.mjs <upstream checkout> [--staging <dir>] [--dry]'); process.exit(2); }

const sha = execFileSync('git', ['-C', up, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
const source = `[kostja94/marketing-skills](https://github.com/kostja94/marketing-skills) commit \`${sha}\`, kostja94`;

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

// Skills that kaito had before any mkt-* bundle: a name clash with one of these is a merge, not a vendored copy.
const { entries } = skillCatalog(root);
const taken = new Set([...entries].filter(([, e]) => !e.bundle?.startsWith('mkt-')).map(([name]) => name));

// Upstream skills folded into an existing kaito skill under another name: {"<upstream name>": "<kaito skill>"}.
const mergedFile = path.join(root, 'tools/marketing-merged.json');
const merged = existsSync(mergedFile) ? JSON.parse(readFileSync(mergedFile, 'utf8')) : {};
const skills = [], clashes = [];
for (const dir of find(path.join(up, 'skills')).sort()) {
  const parts = path.relative(path.join(up, 'skills'), dir).split(path.sep);
  const text = readFileSync(path.join(dir, 'SKILL.md'), 'utf8');
  const name = field(text, 'name'), description = field(text, 'description');
  if (!name || !description) throw new Error(`${dir}: no name or description`);
  const skill = { name, dir, cat: parts[0], sub: parts.length > 2 ? parts[1] : '', description };
  if (merged[name]) { if (!taken.has(merged[name])) throw new Error(`tools/marketing-merged.json: ${name} points at ${merged[name]}, which is not a kaito skill`); continue; }
  (taken.has(name) ? clashes : skills).push(skill);
}

// One bundle per category. A category over MAX is split along its upstream subfolders, packed in order.
const bundles = new Map();
for (const cat of [...new Set(skills.map((s) => s.cat))]) {
  const all = skills.filter((s) => s.cat === cat);
  if (all.length <= MAX) { bundles.set(`mkt-${cat}`, all); continue; }
  const groups = [...new Set(all.map((s) => s.sub))].map((sub) => all.filter((s) => s.sub === sub));
  const packs = [];
  for (const group of groups) {
    for (let i = 0; i < group.length; i += MAX) {
      const part = group.slice(i, i + MAX), last = packs.at(-1);
      if (last && last.length + part.length <= MAX) last.push(...part); else packs.push([...part]);
    }
  }
  packs.forEach((pack) => bundles.set(`mkt-${cat}-${pack[0].sub || "core"}`, pack));
}

const seen = new Set([...entries].filter(([, e]) => !e.bundle?.startsWith('mkt-')).map(([, e]) => e.use));
for (const [bundle, list] of bundles) {
  const dir = path.join(root, bundle), manifest = path.join(dir, 'bundle.json');
  const kept = new Map(existsSync(manifest) ? JSON.parse(readFileSync(manifest, 'utf8')).skills.map((s) => [s.name, s.use]) : []);
  const rows = list.map((s) => {
    let use = kept.get(s.name) ?? draftUse(s.description);
    if (seen.has(use)) use = `${use} (${s.name})`.slice(0, MAX_USE);
    seen.add(use);
    return { name: s.name, domain: DOMAIN[s.cat] ?? 'seo-marketing', use };
  });
  console.log(`${bundle}\t${list.length}\t${[...new Set(list.map((s) => s.sub).filter(Boolean))].join(',')}`);
  if (dry) continue;
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  for (const s of list) cpSync(s.dir, path.join(dir, s.name), { recursive: true });
  cpSync(path.join(up, 'LICENSE'), path.join(dir, 'LICENSE'));
  const body = rows.map((r) => `    ${JSON.stringify(r)}`).join(',\n');
  writeFileSync(manifest, `{\n  "name": ${JSON.stringify(bundle)},\n  "source": ${JSON.stringify(source)},\n  "license": "MIT",\n  "skills": [\n${body}\n  ]\n}\n`);
}
for (const s of clashes) {
  console.log(`clash\t${s.name}\t${path.relative(up, s.dir)}`);
  if (staging && !dry) cpSync(s.dir, path.join(staging, s.name), { recursive: true });
}
console.log(`skills=${skills.length} bundles=${bundles.size} clashes=${clashes.length}`);
