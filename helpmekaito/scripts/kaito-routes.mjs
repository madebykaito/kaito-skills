// Routing helpers shared by check-routes.sh, tools/measure-route.mjs and tools/route-eval.mjs.
// The router reads three things at most: helpmekaito/SKILL.md, one domain table, and one bundle index when a
// domain row links to one. This file parses the tables, resolves bundle members and checks the routes.
//   node kaito-routes.mjs check <helpmekaito-dir>
import { existsSync, readFileSync, readdirSync, realpathSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { skillCatalog } from './kaito-catalog.mjs';

// Order of the router's domain list: a skill reachable from several domains is measured in the first.
export const DOMAINS = ['writing', 'frontend', 'motion', 'interface-rules', 'visual-styles', 'pages', 'seo-marketing', 'go-to-market',
  'video', 'media', 'engineering', 'research', 'business'];
export const CAP = 15;  // most skill rows in one domain table

// Skills that two domain tables may both name in a row, each with the reason. Add one only after reading both rows.
export const ALLOWED_DOUBLES = {
  'shot-judge': 'writing.md only says what stop-slop does not cover; the skill is in media.md',
};

const NAME = /`\/?([a-z][a-z0-9-]*)`/g;
const BUNDLE_LINK = /\]\(\.\.\/bundles\/([a-z0-9][a-z0-9_-]*)\.md(?:#[^)]*)?\)/g;
const isSep = (l) => /^\|[-: |]+\|?\s*$/.test(l ?? '');

// Rows are table lines. A header is a table line followed by a separator. dataRows counts the skill rows.
// prose holds the other non-heading lines; overlap holds the bullet lines and "Overlap" lines among them.
export function parseDomain(text) {
  const lines = (text ?? '').replace(/\r\n/g, '\n').split('\n');
  const rows = [], prose = [];
  lines.forEach((line, i) => {
    if (!line.startsWith('|')) {
      if (line.trim() && !line.startsWith('#')) prose.push(line);
      return;
    }
    const sep = isSep(line);
    rows.push({
      line, sep, header: !sep && isSep(lines[i + 1]),
      names: [...line.matchAll(NAME)].map((m) => m[1]),
      bundles: [...line.matchAll(BUNDLE_LINK)].map((m) => m[1]),
    });
  });
  return {
    rows, prose,
    overlap: prose.filter((l) => /^(- |Overlap)/.test(l)),
    dataRows: rows.filter((r) => !r.sep && !r.header).length,
    bundles: [...new Set(rows.flatMap((r) => r.bundles))],
  };
}

function description(skillText) {
  const lines = (skillText ?? '').replace(/\r\n/g, '\n').split('\n');
  if (lines[0] !== '---') return '';
  const end = lines.indexOf('---', 1);
  const fm = end < 0 ? [] : lines.slice(1, end);
  const i = fm.findIndex((l) => /^description:/.test(l));
  if (i < 0) return '';
  let d = fm[i].replace(/^description:\s*/, '');
  if (/^[>|][-+]?$/.test(d)) d = (fm[i + 1] ?? '').trim();
  return d.replace(/^["']|["']$/g, '');
}

// A use line is short: the route budget assumes about 50 characters. Without one, take the first sentence of the
// description, cut at a word near 50 characters.
export const USE_CHARS = 50;
const firstSentence = (s) => {
  const lead = s.replace(/^(use this skill |use when |when )?(the user |someone |you )?(wants to |wants |asks to |needs to )?/i, '');
  const one = (/^(.+?[.!?])(\s|$)/.exec(lead)?.[1] ?? lead).trim();
  if (one.length <= USE_CHARS) return one;
  const cut = one.slice(0, USE_CHARS);
  return cut.slice(0, Math.max(cut.lastIndexOf(' '), 30)).replace(/[,;:(]$/, '');
};

// Members of a bundle, from <bundle>/bundle.json. An entry is a name or {name, domain, use}. A member without a
// `use` line gets the first sentence of its description. read(rel) returns text or null.
export function bundleMembers(read, bundle) {
  const text = read(`${bundle}/bundle.json`);
  if (text == null) return null;
  let manifest;
  try { manifest = JSON.parse(text); } catch { return null; }
  const members = (manifest.skills ?? []).map((s) => (typeof s === 'string' ? { name: s } : s)).filter((s) => s?.name);
  return {
    source: manifest.source ?? '',
    members: members.map((s) => ({
      name: s.name,
      domain: s.domain ?? null,
      use: s.use || firstSentence(description(read(`${bundle}/${s.name}/SKILL.md`))) || s.name,
    })),
  };
}

// The text the router reads for a bundle: the generated index when it is on disk, else the same shape built from
// bundle.json. Returns {text, generated} or null when the bundle does not exist.
export function bundleIndex(read, bundle) {
  const file = read(`helpmekaito/references/bundles/${bundle}.md`);
  if (file != null) return { text: file, generated: true };
  const b = bundleMembers(read, bundle);
  if (!b) return null;
  const rows = b.members.map((m) => `| ${m.use} | \`${m.name}\` |`).join('\n');
  const text = `# ${bundle}\n\nFrom ${b.source || 'the bundle'}.\n\n| Use when the user wants to | Skill |\n|---|---|\n${rows}\n`;
  return { text, generated: false };
}

// How the router reaches `skill` from a parsed domain table: a row names it (2 reads: router, table), or a row
// links a bundle that has it as a member (3 reads: router, table, index). Null when it cannot.
export function routeOf(parsed, read, skill) {
  if (parsed.rows.some((r) => !r.sep && r.names.includes(skill))) return { via: 'row', reads: 2 };
  for (const bundle of parsed.bundles) {
    if (bundleMembers(read, bundle)?.members.some((m) => m.name === skill)) return { via: 'bundle', bundle, reads: 3 };
  }
  return null;
}

// Parsed domain tables from read(rel), for every domain.
export function readDomains(read) {
  return new Map(DOMAINS.map((d) => [d, parseDomain(read(`helpmekaito/references/domains/${d}.md`))]));
}

export function fileReader(root) {
  return (rel) => {
    const p = path.join(root, rel);
    return existsSync(p) ? readFileSync(p, 'utf8') : null;
  };
}

// check-routes: returns {lines, bad}. `here` is the helpmekaito folder (in the repo or in the store).
export function checkRoutes(here) {
  const store = path.dirname(here);
  const maps = path.join(here, 'references', 'domains');
  const lines = [];
  let bad = false;
  const fail = (m) => { lines.push(m); bad = true; };

  const { skills, bundles } = skillCatalog(store);
  const catalog = new Map(skills);
  if (existsSync(path.join(store, 'gstack', 'SKILL.md'))) catalog.set('gstack', 'gstack');

  const files = existsSync(maps) ? readdirSync(maps).filter((f) => f.endsWith('.md')).sort() : [];
  const domains = new Map(files.map((f) => [f.slice(0, -3), parseDomain(readFileSync(path.join(maps, f), 'utf8'))]));
  const rowNames = new Set(), linked = new Set();
  for (const [domain, p] of domains) {
    for (const r of p.rows) r.names.forEach((n) => rowNames.add(n));
    for (const b of p.bundles) {
      linked.add(b);
      if (!bundles.has(b)) fail(`missing bundle: ${domain}.md links bundle ${b}, which does not exist`);
    }
    if (p.dataRows > CAP) fail(`domain over cap: ${domain}.md has ${p.dataRows} skill rows, the most is ${CAP}; collapse a family into a bundle row`);
  }

  // A skill is routed when a row names it or it is in a bundle that a row links. A bundle member that declares a
  // domain in bundle.json must be routed from that domain's own table: a row naming it, or a link to its bundle.
  const read = fileReader(store);
  const declared = new Map();  // skill -> domain from its bundle.json entry
  for (const b of bundles) for (const m of bundleMembers(read, b)?.members ?? []) if (m.domain) declared.set(m.name, m.domain);
  for (const [name, rel] of catalog) {
    if (name === path.basename(here)) continue;
    const bundle = rel.includes('/') ? rel.split('/')[0] : null;
    const d = declared.get(name);
    if (d) {
      const own = domains.get(d);
      if (own?.rows.some((r) => !r.sep && r.names.includes(name)) || (bundle && own?.bundles.includes(bundle))) continue;
      fail(`unmapped skill: ${name} (domain ${d})`);
      continue;
    }
    if (rowNames.has(name) || (bundle && linked.has(bundle))) continue;
    fail(`unmapped skill: ${name} (no domain row names it, and no domain row links its bundle)`);
  }

  const recipes = path.join(here, 'references', 'recipes.md');
  const recipeText = existsSync(recipes) ? readFileSync(recipes, 'utf8') : '';
  const named = new Set(rowNames);
  for (const m of recipeText.matchAll(NAME)) named.add(m[1]);
  const gstackFile = (n) => {
    let f = path.join(store, 'gstack', n, 'SKILL.md');
    if (!existsSync(f) && n === 'gstack-ship') f = path.join(store, 'gstack', 'ship', 'SKILL.md');  // ship/ is the gstack-ship skill, the one renamed folder
    return f;
  };
  const userOnly = [], hooks = [];
  for (const n of [...named].sort()) {
    const f = catalog.has(n) ? path.join(store, catalog.get(n), 'SKILL.md') : gstackFile(n);
    if (!existsSync(f)) { fail(`mapped but missing: ${n}`); continue; }
    const text = readFileSync(f, 'utf8').split('\n');
    const close = text.findIndex((l, i) => i > 0 && l.startsWith('---'));
    const fm = text[0]?.startsWith('---') ? text.slice(1, close < 0 ? text.length : close) : [];
    if (fm.some((l) => /^disable-model-invocation: *true/.test(l))) userOnly.push(n);
    if (fm.some((l) => l.startsWith('hooks:'))) hooks.push(n);
  }

  // A skill named in rows of two tables needs an overlap rule that mentions it, or a reviewed entry above.
  const where = new Map();
  for (const [domain, p] of domains) {
    for (const r of p.rows) for (const n of r.names) {
      if (!catalog.has(n) && !existsSync(gstackFile(n))) continue;
      if (!where.has(n)) where.set(n, new Set());
      where.get(n).add(domain);
    }
  }
  for (const [n, set] of [...where].sort()) {
    if (set.size < 2 || Object.hasOwn(ALLOWED_DOUBLES, n)) continue;
    if ([...set].some((d) => domains.get(d).overlap.some((l) => l.includes(`\`${n}\``)))) continue;
    fail(`double route: ${n} is in rows of ${[...set].map((d) => `${d}.md`).join(' and ')} and no overlap rule mentions it; add a rule or list it in ALLOWED_DOUBLES`);
  }

  if (userOnly.length) lines.push(`user-only: ${userOnly.join(' ')}`);
  if (hooks.length) lines.push(`hooks: ${hooks.join(' ')}`);
  if (!bad) lines.push('routes ok');
  return { lines, bad };
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [cmd, here] = process.argv.slice(2);
  if (cmd !== 'check' || !here) { console.error('usage: kaito-routes.mjs check <helpmekaito-dir>'); process.exit(2); }
  try {
    const { lines, bad } = checkRoutes(path.resolve(here));
    for (const l of lines) console.log(l);
    process.exitCode = bad ? 1 : 0;
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
