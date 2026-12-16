// Discover installable skills. Each value is a slash-separated path from the catalog root.
// A bundle lists its skills in bundle.json, each as a name or as {name, domain, use}.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const slug = /^[a-z0-9][a-z0-9_-]*$/;
const isText = (value) => typeof value === 'string' && value.trim() !== '';
const hasSkill = (dir) => statSync(join(dir, 'SKILL.md'), { throwIfNoEntry: false })?.isFile();

// Where a skill's route is filed, in the order the routing tables use. router is only helpmekaito.
export const DOMAINS = ['writing', 'frontend', 'motion', 'interface-rules', 'visual-styles', 'pages', 'seo-marketing', 'go-to-market',
  'video', 'media', 'engineering', 'research', 'business'];
export const ROUTER_DOMAIN = 'router';
export const MAX_USE = 110;

// One bundle.json skills entry, a plain name or an object, as {name, domain?, use?}. Throws on a bad one.
export function skillEntry(raw) {
  const entry = typeof raw === 'string' ? { name: raw } : raw;
  if (!entry || typeof entry !== 'object' || Array.isArray(entry) || typeof entry.name !== 'string' || !slug.test(entry.name)) {
    throw new Error(`invalid skill entry ${JSON.stringify(raw)}`);
  }
  const { name, domain, use } = entry;
  if (domain !== undefined && ![...DOMAINS, ROUTER_DOMAIN].includes(domain)) {
    throw new Error(`skill ${name}: unknown domain ${JSON.stringify(domain)}`);
  }
  if (use !== undefined && (!isText(use) || use !== use.trim() || use.length > MAX_USE || /[\r\n]/.test(use))) {
    throw new Error(`skill ${name}: use must be one line of at most ${MAX_USE} characters`);
  }
  return { name, ...(domain === undefined ? {} : { domain }), ...(use === undefined ? {} : { use }) };
}

export function readBundle(dir) {
  const manifest = join(dir, 'bundle.json');
  let bundle;
  try { bundle = JSON.parse(readFileSync(manifest, 'utf8')); }
  catch (error) { throw new Error(`${manifest}: ${error.message}`); }
  return bundle;
}

// skills: name -> path. bundles: bundle names. entries: name -> {path, bundle, domain?, use?}; bundle is null for a flat skill.
// Only real folders count: the store holds links named like skills (store/<skill> -> store/<bundle>/<skill>), which are skipped.
export function skillCatalog(root) {
  const skills = new Map(), bundles = new Set(), entries = new Map();
  function add(name, path, extra = {}) {
    entries.set(name, { path, bundle: null, ...extra });
    if (skills.has(name)) throw new Error(`duplicate skill ${name}: ${skills.get(name)}, ${path}`);
    skills.set(name, path);
  }
  const folders = readdirSync(root, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name));
  for (const entry of folders) {
    const name = entry.name;
    if (!entry.isDirectory() || name === 'gstack' || name === '_gstack-claude' || name === '_gstack-codex' || name.startsWith('.')) continue;
    const dir = join(root, name);
    const standalone = hasSkill(dir);
    const manifest = join(dir, 'bundle.json');
    if (!existsSync(manifest)) {
      if (standalone) {
        if (!slug.test(name)) throw new Error(`${dir}: invalid skill folder name`);
        add(name, name);
      }
      continue;
    }
    const bundle = readBundle(dir);
    if (standalone || !slug.test(name) || bundle?.name !== name || !isText(bundle.source) ||
        !isText(bundle.license) || !Array.isArray(bundle.skills) || !bundle.skills.length) {
      throw new Error(`${manifest}: expected matching name, source, license and a nonempty skills list, with no root SKILL.md`);
    }
    const children = new Set();
    for (const raw of bundle.skills) {
      let item;
      try { item = skillEntry(raw); }
      catch (error) { throw new Error(`${manifest}: ${error.message}`); }
      const skill = item.name;
      if (skill === 'gstack' || children.has(skill) || !hasSkill(join(dir, skill))) {
        throw new Error(`${manifest}: invalid, duplicate or missing skill ${JSON.stringify(raw)}`);
      }
      children.add(skill);
      add(skill, `${name}/${skill}`, { bundle: name, ...(item.domain ? { domain: item.domain } : {}), ...(item.use ? { use: item.use } : {}) });
    }
    for (const child of readdirSync(dir, { withFileTypes: true })) {
      if (child.isDirectory() && hasSkill(join(dir, child.name)) && !children.has(child.name)) {
        throw new Error(`${manifest}: unlisted skill ${child.name}`);
      }
    }
    bundles.add(name);
  }
  return { skills, bundles, entries };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [root = fileURLToPath(new URL('../../', import.meta.url)), name] = process.argv.slice(2);
  try {
    if (existsSync(root)) {
      const { skills } = skillCatalog(root);
      if (name === undefined) for (const path of skills.values()) console.log(path);
      else if (skills.has(name)) console.log(skills.get(name));
    }
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
