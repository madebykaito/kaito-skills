#!/usr/bin/env node
// Layout rules: every top-level skill folder is a bundle or is listed in tools/standalone.json, every skill has a
// domain and a use line, and no two skills share a use line.
import { existsSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ROUTER_DOMAIN, skillCatalog, skillEntry } from '../helpmekaito/scripts/kaito-catalog.mjs';

const problems = [];
try {
  const root = path.resolve(process.argv[2] ?? fileURLToPath(new URL('../', import.meta.url)));
  const { entries } = skillCatalog(root);
  const file = path.join(root, 'tools/standalone.json');
  if (!existsSync(file)) throw new Error('tools/standalone.json not found');
  const listed = JSON.parse(readFileSync(file, 'utf8')).skills;
  if (!Array.isArray(listed)) throw new Error('tools/standalone.json: expected a skills array');

  const skills = new Map();  // name -> {name, domain, use, where}
  for (const [name, entry] of entries) {
    if (entry.bundle) skills.set(name, { ...entry, name, where: `${entry.bundle}/bundle.json` });
  }
  const standalone = new Set();
  for (const raw of listed) {
    let entry;
    try { entry = skillEntry(raw); } catch (error) { problems.push(`tools/standalone.json: ${error.message}`); continue; }
    if (standalone.has(entry.name)) { problems.push(`tools/standalone.json: duplicate skill ${entry.name}`); continue; }
    standalone.add(entry.name);
    if (!statSync(path.join(root, entry.name, 'SKILL.md'), { throwIfNoEntry: false })?.isFile()) {
      problems.push(`tools/standalone.json: ${entry.name} has no folder with a SKILL.md`);
    }
    if (skills.has(entry.name)) problems.push(`${entry.name} is in tools/standalone.json and in ${skills.get(entry.name).path}`);
    else skills.set(entry.name, { ...entry, where: 'tools/standalone.json' });
  }
  for (const [name, entry] of entries) {
    if (!entry.bundle && !standalone.has(name)) problems.push(`skill ${name} is neither in a bundle nor in tools/standalone.json`);
  }

  const uses = new Map();
  for (const skill of skills.values()) {
    const entry = skill.where;
    if (!skill.domain) problems.push(`${entry}: ${skill.name} needs a domain`);
    else if (skill.domain === ROUTER_DOMAIN && skill.name !== 'helpmekaito') problems.push(`${entry}: ${skill.name}: the ${ROUTER_DOMAIN} domain is only for helpmekaito`);
    else if (skill.name === 'helpmekaito' && skill.domain !== ROUTER_DOMAIN) problems.push(`${entry}: helpmekaito must have the ${ROUTER_DOMAIN} domain`);
    if (!skill.use) problems.push(`${entry}: ${skill.name} needs a use line`);
    else {
      if (!uses.has(skill.use)) uses.set(skill.use, []);
      uses.get(skill.use).push(skill.name);
    }
  }
  for (const [use, names] of uses) {
    if (names.length > 1) problems.push(`use line shared by ${names.join(', ')}: ${use}`);
  }
} catch (error) {
  problems.push(error.message);
}
if (problems.length) {
  for (const problem of problems) console.error(problem);
  process.exitCode = 1;
} else console.log('layout ok');
