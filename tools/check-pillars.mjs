#!/usr/bin/env node
// Checks the `pillars:` frontmatter key on every SKILL.md and SKILL.md.tmpl under a root (default: the repo).
// The key is one line, the last line of the frontmatter: `pillars: [entities, voice]`, values from VALID, no repeats.
// A gstack SKILL.md.tmpl and the SKILL.md generated beside it must carry the same key (or both none).
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const VALID = new Set(['entities', 'voice', 'prompt-log']);
const ignored = new Set(['.git', '.codegraph', 'node_modules', 'dist', '_gstack-claude', '_gstack-codex']);
const root = process.argv[2] ?? fileURLToPath(new URL('../', import.meta.url));
const errors = [];
const counts = { files: 0, keyed: 0, pairs: 0 };

// frontmatter lines of a file, or null when it has none
function frontmatter(text) {
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  if (lines[0] !== '---') return null;
  const end = lines.indexOf('---', 1);
  return end < 0 ? null : lines.slice(1, end);
}

// the key's value as written ('entities, voice'), '' when absent, null when malformed; records errors
function pillarsOf(file) {
  const fm = frontmatter(readFileSync(file, 'utf8'));
  if (!fm) return '';
  const at = fm.flatMap((l, i) => (/^pillars\s*:/.test(l) ? [i] : []));
  if (!at.length) return '';
  const rel = path.relative(root, file);
  if (at.length > 1) { errors.push(`${rel}: more than one pillars key`); return null; }
  if (at[0] !== fm.length - 1) errors.push(`${rel}: pillars must be the last frontmatter line`);
  const m = /^pillars:[ \t]*\[([^\]]*)\][ \t]*$/.exec(fm[at[0]]);
  if (!m) { errors.push(`${rel}: pillars must be one line like pillars: [entities, voice]`); return null; }
  const names = m[1].split(',').map((s) => s.trim()).filter(Boolean);
  if (!names.length) errors.push(`${rel}: pillars list is empty`);
  for (const n of names) if (!VALID.has(n)) errors.push(`${rel}: invalid pillar "${n}" (valid: ${[...VALID].join(', ')})`);
  if (new Set(names).size !== names.length) errors.push(`${rel}: a pillar is listed twice`);
  return names.join(', ');
}

function walk(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, entry.name);
    if (entry.isDirectory()) { if (!ignored.has(entry.name)) walk(file); continue; }
    if (entry.name === 'SKILL.md') {
      counts.files++;
      if (pillarsOf(file)) counts.keyed++;
    } else if (entry.name === 'SKILL.md.tmpl') {
      counts.files++;
      const gen = path.join(dir, 'SKILL.md');
      const a = pillarsOf(file);
      if (!existsSync(gen)) continue;
      counts.pairs++;
      const b = pillarsOf(gen);
      if (a !== null && b !== null && a !== b) {
        errors.push(`${path.relative(root, file)}: pillars [${a}] but the generated SKILL.md has [${b}]`);
      }
    }
  }
}

try { walk(root); } catch (error) { errors.push(error.message); }
for (const e of new Set(errors)) console.error(e);
if (errors.length || !counts.files) process.exitCode = 1;
else console.log(`pillars ok (${counts.keyed} skills keyed, ${counts.files} files, ${counts.pairs} tmpl pairs)`);
