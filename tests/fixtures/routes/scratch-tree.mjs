#!/usr/bin/env node
// scratch-tree.mjs <repo> <dest>: builds a repo-shaped tree for the routing tests where the effects, growth and
// research bundles exist, even before the folders are moved in <repo>. Only SKILL.md files, bundle.json files,
// the router, its scripts and references, and the two route tools are copied. A bundle that already exists in
// <repo> is copied as it is; a missing one is made from tools/bundle-map.json. Nothing is written to <repo>.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [repo, dest] = process.argv.slice(2).map((p) => p && path.resolve(p));
if (!repo || !dest) { console.error('usage: scratch-tree.mjs <repo> <dest>'); process.exit(2); }
const { skillCatalog } = await import(pathToFileURL(path.join(repo, 'helpmekaito/scripts/kaito-catalog.mjs')));
const WANT = { effects: 'visual-styles', growth: 'seo-marketing', research: 'research' };  // bundle -> its domain

const copy = (rel) => {
  if (!existsSync(path.join(repo, rel))) return;
  mkdirSync(path.dirname(path.join(dest, rel)), { recursive: true });
  cpSync(path.join(repo, rel), path.join(dest, rel), { recursive: true });
};
const first = (text) => {
  const m = /^description:\s*(.*)$/m.exec(text);
  const d = (m?.[1] ?? '').replace(/^["']|["']$/g, '');
  return (/^(.{20,160}?[.!?])(\s|$)/.exec(d)?.[1] ?? d.slice(0, 160)).trim() || 'use it';
};

rmSync(dest, { recursive: true, force: true });
mkdirSync(dest, { recursive: true });
for (const rel of ['helpmekaito/SKILL.md', 'helpmekaito/scripts', 'helpmekaito/references', 'tools/measure-route.mjs',
  'tools/route-eval.mjs', 'tests/fixtures/routes']) copy(rel);
copy('gstack/SKILL.md');
for (const e of readdirSync(path.join(repo, 'gstack'), { withFileTypes: true })) if (e.isDirectory()) copy(`gstack/${e.name}/SKILL.md`);

const { skills, bundles } = skillCatalog(repo);
const map = JSON.parse(readFileSync(path.join(repo, 'tools/bundle-map.json'), 'utf8')).bundles;
const make = Object.keys(WANT).filter((b) => !bundles.has(b));
const moved = new Map();  // skill -> new bundle
for (const b of make) for (const s of map[b]) moved.set(s, b);

for (const [name, rel] of skills) {
  if (name === 'helpmekaito') continue;
  copy(`${rel}/SKILL.md`);
  if (moved.has(name)) {
    mkdirSync(path.join(dest, moved.get(name), name), { recursive: true });
    cpSync(path.join(dest, rel, 'SKILL.md'), path.join(dest, moved.get(name), name, 'SKILL.md'));
    rmSync(path.join(dest, rel), { recursive: true, force: true });
  }
}
// Bundles that stay: copy their manifest, unless every member moved out.
for (const b of bundles) {
  const members = [...skills].filter(([, rel]) => rel.startsWith(`${b}/`)).map(([n]) => n);
  if (members.length && members.every((n) => moved.has(n))) { rmSync(path.join(dest, b), { recursive: true, force: true }); continue; }
  copy(`${b}/bundle.json`);
}

// New bundle.json files: the object form {name, domain, use} when the catalog takes it, else plain names.
for (const b of make) {
  mkdirSync(path.join(dest, b), { recursive: true });
  const write = (skillsList) => writeFileSync(path.join(dest, b, 'bundle.json'),
    JSON.stringify({ name: b, source: 'scratch fixture', license: 'MIT', skills: skillsList }, null, 2));
  write(map[b].map((name) => ({ name, domain: WANT[b], use: first(readFileSync(path.join(dest, b, name, 'SKILL.md'), 'utf8')) })));
  try { skillCatalog(dest); } catch { write(map[b]); }
}
skillCatalog(dest);  // the tree must load
