#!/usr/bin/env node
// measure-route: bytes and tokens (bytes/4) that a routed task loads before and with the target skill.
//   node tools/measure-route.mjs [--baseline[=<ref>]] [--json] <skill>[@<domain>]...
// Without --baseline it measures the working tree. With --baseline it also measures a git ref (default v1.8.1)
// through `git show`, so the old and the current numbers come from one tool.
// Parts per route: hook (session hook output budget), router (files the router reads on every routed task),
// domain (the one domain file that names the skill or links its bundle), bundle (the bundle index, when a domain
// row links one: the generated file if it exists, else built from the members' use lines), pillars (pillar
// ceilings for the skill), overhead (the sum, the ceiling is 5000 tokens), skill (the target SKILL.md) and total.
// reads counts the files the router opens: router, domain table, and the bundle index when there is one.
// `skill@domain` starts from that domain instead of the first one that reaches the skill. Exits 1 when a current
// route's overhead is over the ceiling.
import { execFileSync } from 'node:child_process';
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { DOMAINS, bundleIndex, parseDomain, routeOf } from '../helpmekaito/scripts/kaito-routes.mjs';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const CEILING_TOKENS = 5000;
// Pillar ceilings in bytes (contract defaults; config pillars.budget overrides them per machine).
const PILLAR = { total: 8000, founder: 1600, preferences: 2400, state: 2000, optional: 2400 };
// Fixed text the SessionStart hook prints around the memory block (the preamble line), and in the pillar
// layout the `pillars:` status line and the `review: due` line at their longest.
const HOOK_PREAMBLE = 372, HOOK_PILLAR_LINES = 80;
const HOOK_WHERE_PILLARS = 2400;  // where --hook budget in the pillar layout
// The session hook also prints the core sections of preferences (ceiling, then the label line and the two newlines). A
// router that passes --after-hook gets them left out of the load, which takes the same bytes off its ceilings.
const HOOK_RULES = 1600, HOOK_RULES_LABEL = 103;

function usage(msg) {
  if (msg) console.error(msg);
  console.error('usage: measure-route.mjs [--baseline[=<ref>]] [--json] <skill>[@<domain>]...');
  process.exit(2);
}

// A source of files: the working tree, or a git ref read through git show.
function tree() {
  let files;
  return {
    label: 'current (working tree)',
    read: (p) => (existsSync(path.join(ROOT, p)) && statSync(path.join(ROOT, p)).isFile() ? readFileSync(path.join(ROOT, p), 'utf8') : null),
    list: () => files ??= (() => {
      const out = [];
      const walk = (rel) => {
        for (const e of readdirSync(path.join(ROOT, rel), { withFileTypes: true })) {
          if (e.name === '.git' || e.name === 'node_modules') continue;
          const r = rel ? `${rel}/${e.name}` : e.name;
          if (e.isDirectory()) walk(r); else out.push(r);
        }
      };
      walk('');
      return out;
    })(),
  };
}

function gitRef(ref) {
  const git = (...args) => execFileSync('git', ['-C', ROOT, ...args], { encoding: 'utf8', maxBuffer: 64 << 20, stdio: ['ignore', 'pipe', 'pipe'] });
  try { git('rev-parse', '--verify', '--quiet', `${ref}^{commit}`); } catch { usage(`unknown git ref: ${ref}`); }
  let files;
  return {
    label: `baseline (${ref})`,
    read: (p) => { try { return git('show', `${ref}:${p}`); } catch { return null; } },
    list: () => (files ??= git('ls-tree', '-r', '--name-only', ref).split('\n').filter(Boolean)),
  };
}

const bytes = (s) => (s == null ? 0 : Buffer.byteLength(s, 'utf8'));
const tokens = (b) => Math.round(b / 4);

function frontmatter(text) {
  const lines = (text ?? '').replace(/\r\n/g, '\n').split('\n');
  if (lines[0] !== '---') return [];
  const end = lines.indexOf('---', 1);
  return end < 0 ? [] : lines.slice(1, end);
}

function skillFile(src, name) {
  const files = src.list().filter((f) => f.endsWith('/SKILL.md') && !f.startsWith('_gstack-'));
  const hits = files.filter((f) => f === `${name}/SKILL.md` || f.endsWith(`/${name}/SKILL.md`));
  return hits.find((f) => !f.startsWith('gstack/')) ?? hits.find((f) => f === `gstack/${name}/SKILL.md`) ??
    (name === 'gstack-ship' ? files.find((f) => f === 'gstack/ship/SKILL.md') : undefined);
}

// Where the router finds the skill: the first domain (or the forced one) whose table names it in a row, or links a
// bundle that has it as a member. Null when no domain reaches it.
function routeFor(src, name, forced) {
  for (const d of forced ? [forced] : DOMAINS) {
    const file = `helpmekaito/references/domains/${d}.md`;
    const text = src.read(file);
    if (text == null) { if (forced) usage(`${src.label}: no domain ${d}`); continue; }
    const hit = routeOf(parseDomain(text), (p) => src.read(p), name);
    if (hit) return { domain: d, file, ...hit };
  }
  if (forced) usage(`${src.label}: ${name} is not reachable from domain ${forced}`);
  return null;
}

function measure(src, name, forced) {
  const router = src.read('helpmekaito/SKILL.md');
  if (router == null) usage(`${src.label}: no helpmekaito/SKILL.md`);
  const pillarLayout = router.includes('pillars load');
  const rules = pillarLayout && (src.read('helpmekaito/scripts/kaito-hook.mjs') ?? '').includes("'--core', 'preferences'") ? HOOK_RULES : 0;
  const saved = router.includes('--after-hook') ? rules : 0;
  const parts = [];
  const add = (part, b, detail) => parts.push({ part, bytes: b, tokens: tokens(b), detail });

  if (pillarLayout) {
    add('hook', HOOK_PREAMBLE + HOOK_WHERE_PILLARS + HOOK_PILLAR_LINES + (rules && rules + HOOK_RULES_LABEL),
      `where --hook budget ${HOOK_WHERE_PILLARS} + preamble + status lines${rules ? ` + user rules ${rules} and label` : ''}`);
  } else {
    const mem = src.read('helpmekaito/scripts/kaito-memory.mjs') ?? '';
    const where = Number(/b >= 1000 \? b : (\d+)/.exec(mem)?.[1]) || 6000;
    add('hook', HOOK_PREAMBLE + where, `where budget ${where} + preamble`);
  }

  // Files read on every routed task. Old layout: the router, learning.md at each closeout and project.md in a
  // git repo. Pillar layout: the router only; the rest load when their branch fires.
  const always = pillarLayout ? ['helpmekaito/SKILL.md']
    : ['helpmekaito/SKILL.md', 'helpmekaito/references/learning.md', 'helpmekaito/references/project.md'];
  const routerBytes = always.reduce((n, p) => n + bytes(src.read(p)), 0);
  add('router', routerBytes, always.map((p) => p.replace('helpmekaito/', '')).join(' + '));

  const route = routeFor(src, name, forced);
  add('domain', bytes(route && src.read(route.file)), route ? path.basename(route.file) : 'none');
  const index = route?.via === 'bundle' ? bundleIndex((p) => src.read(p), route.bundle) : null;
  const indexRows = index ? index.text.split('\n').filter((l) => l.startsWith('|')).length - 2 : 0;
  add('bundle', bytes(index?.text), index ? `${route.bundle} index (${index.generated ? 'generated file' : `estimated from ${indexRows} use lines`})` : 'none');

  const sf = skillFile(src, name);
  if (!sf) usage(`${src.label}: no skill ${name}`);
  const skillText = src.read(sf);
  if (pillarLayout) {
    const key = frontmatter(skillText).find((l) => /^pillars:/.test(l));
    const opt = key ? key.replace(/^pillars:\s*\[|\]\s*$/g, '').split(',').map((s) => s.trim()).filter(Boolean) : [];
    const b = Math.min(PILLAR.total - saved, PILLAR.founder + PILLAR.preferences + PILLAR.state + opt.length * PILLAR.optional - saved);
    add('pillars', b, ['founder', 'preferences', 'state', ...opt].join(', ') + ` (ceiling, total cap ${PILLAR.total - saved}${saved ? ', less what the hook printed' : ''})`);
  } else {
    add('pillars', 0, 'none loaded by the router (hand-read handoff files are not in the repo)');
  }

  const overhead = parts.reduce((n, p) => n + p.bytes, 0);
  add('overhead', overhead, `before the skill; ceiling ${CEILING_TOKENS} tokens`);
  const skill = bytes(skillText);
  add('skill', skill, sf);
  add('total', overhead + skill, 'overhead + skill');
  const reads = 1 + (route ? 1 : 0) + (index ? 1 : 0);
  return { skill: name, layout: pillarLayout ? 'pillars' : 'old', domain: route?.domain ?? null, via: route?.via ?? null, reads,
    overhead_ok: tokens(overhead) <= CEILING_TOKENS, parts };
}

const args = process.argv.slice(2);
let json = false, baseline = null;
const skills = [];
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--json') json = true;
  else if (a === '--baseline') baseline = 'v1.8.1';
  else if (a.startsWith('--baseline=')) baseline = a.slice(11);
  else if (a.startsWith('-')) usage(`unknown option ${a}`);
  else skills.push(a.split('@'));
}
if (!skills.length) usage();

const sources = baseline ? [gitRef(baseline), tree()] : [tree()];
const report = sources.map((src) => ({ source: src.label, routes: skills.map(([s, d]) => measure(src, s, d)) }));

if (json) {
  console.log(JSON.stringify(report, null, 2));
} else {
  for (const r of report) {
    console.log(`== ${r.source}`);
    for (const route of r.routes) {
      console.log(`route ${route.skill} (${route.layout} layout)`);
      console.log(`  reads: ${route.reads} (router${route.domain ? `, ${route.domain} table` : ''}${route.via === 'bundle' ? ', bundle index' : ''})`);
      for (const p of route.parts) {
        console.log(`  ${p.part.padEnd(9)}${String(p.bytes).padStart(7)} bytes${String(p.tokens).padStart(6)} tokens  ${p.detail}`);
      }
    }
  }
}
if (report.at(-1).routes.some((r) => !r.overhead_ok)) process.exitCode = 1;
