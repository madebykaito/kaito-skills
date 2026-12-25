#!/usr/bin/env node
// route-eval: a manual, pre-release check of how well a model routes. Not run by tests/run.sh or CI.
//   node tools/route-eval.mjs --cmd "<shell command>" [--fixtures <file>] [--root <dir>] [--domain <name>]
//                             [--limit <n>] [--timeout <seconds>] [--min <percent>] [--json]
// For each fixture prompt it builds what the router would read, one step at a time, and asks the model to choose:
//   step 1  the domain list from helpmekaito/SKILL.md         -> a domain
//   step 2  that domain's table                               -> a skill, or a bundle when a row links an index
//   step 3  the bundle index (only when step 2 chose a bundle) -> a skill
// --cmd is a shell command. It gets the step text on stdin and prints the model's answer on stdout. Any model
// runner works; this tool holds no SDK and no key. Exits 2 without --cmd, 1 when --min is not met.
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { DOMAINS, bundleIndex, fileReader, parseDomain } from '../helpmekaito/scripts/kaito-routes.mjs';

const REPO = fileURLToPath(new URL('../', import.meta.url));

function usage(msg, code = 2) {
  if (msg) console.error(msg);
  console.error('usage: route-eval.mjs --cmd "<shell command that reads the step text on stdin and prints the answer>"\n' +
    '                      [--fixtures <file>] [--root <dir>] [--domain <name>] [--limit <n>] [--timeout <seconds>]\n' +
    '                      [--min <percent>] [--json]');
  process.exit(code);
}

const opts = { cmd: null, fixtures: null, root: REPO, domain: null, limit: Infinity, timeout: 120, min: null, json: false };
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  const val = () => (i + 1 < argv.length ? argv[++i] : usage(`${a} needs a value`));
  if (a === '--cmd') opts.cmd = val();
  else if (a === '--fixtures') opts.fixtures = val();
  else if (a === '--root') opts.root = path.resolve(val());
  else if (a === '--domain') opts.domain = val();
  else if (a === '--limit') opts.limit = Number(val());
  else if (a === '--timeout') opts.timeout = Number(val());
  else if (a === '--min') opts.min = Number(val());
  else if (a === '--json') opts.json = true;
  else if (a === '-h' || a === '--help') usage(null, 0);
  else usage(`unknown option ${a}`);
}
if (!opts.cmd || !opts.cmd.trim()) usage();
if (![opts.limit, opts.timeout].every((n) => n > 0) || (opts.min !== null && !(opts.min >= 0 && opts.min <= 100))) usage('--limit and --timeout must be positive, --min 0 to 100');
if (opts.domain && !DOMAINS.includes(opts.domain)) usage(`unknown domain ${opts.domain}`);

const read = fileReader(opts.root);
const fixturesFile = opts.fixtures ?? path.join(opts.root, 'tests/fixtures/routes/prompts.json');
let fixtures;
try { fixtures = JSON.parse(readFileSync(fixturesFile, 'utf8')); } catch (e) { usage(`cannot read fixtures ${fixturesFile}: ${e.message}`); }
if (!Array.isArray(fixtures) || !fixtures.length) usage(`${fixturesFile}: expected a nonempty array`);
fixtures.forEach((f, i) => {
  if (typeof f?.prompt !== 'string' || !f.prompt.trim() || typeof f.skill !== 'string' || !DOMAINS.includes(f.domain)) {
    usage(`${fixturesFile}: entry ${i} needs a prompt, a skill and one of the twelve domains`);
  }
});
if (opts.domain) fixtures = fixtures.filter((f) => f.domain === opts.domain);
fixtures = fixtures.slice(0, opts.limit);
if (!fixtures.length) usage('no fixtures selected');

const router = read('helpmekaito/SKILL.md');
const section = /^## 2\. Domain\n([\s\S]*?)(?=^## )/m.exec(router ?? '');
if (!section) usage(`${opts.root}: helpmekaito/SKILL.md has no "## 2. Domain" section`);
const domainList = section[1].trim();

const tokens = (answer) => (answer.toLowerCase().match(/[a-z][a-z0-9-]*/g) ?? []);
// The answer's choice: a backticked word that is one of `choices`, else the first plain word that is; else null.
const pick = (answer, choices) => {
  const quoted = [...answer.toLowerCase().matchAll(/`\/?([a-z][a-z0-9-]*)`/g)].map((m) => m[1]);
  return quoted.find((t) => choices.has(t)) ?? tokens(answer).find((t) => choices.has(t)) ?? null;
};

function ask(text) {
  const r = spawnSync('sh', ['-c', opts.cmd], { input: text, encoding: 'utf8', timeout: opts.timeout * 1000, maxBuffer: 16 << 20 });
  // A command may answer and exit without reading all of stdin. The write then fails with EPIPE; its answer still counts.
  const failed = r.error && !(r.error.code === 'EPIPE' && r.status === 0);
  if (failed || r.status !== 0) {
    return { error: failed ? r.error.message : `exit ${r.status}${r.stderr ? `: ${r.stderr.trim().split('\n').pop()}` : ''}` };
  }
  return { answer: r.stdout.trim() };
}

const step = (n, what, body, prompt) => `STEP ${n} of 3: ${what}\n\n${body}\n\nTask: ${prompt}\n`;

function route(fx) {
  const out = { ...fx, chosenDomain: null, chosenBundle: null, chosen: null, stage: null, error: null };
  const fail = (stage, r) => { out.stage = stage; out.error = r.error; out.chosen ??= '(error)'; return out; };

  let r = ask(step(1, 'choose the domain. Answer with one domain name only.', domainList, fx.prompt));
  if (r.error) return fail('step 1', r);
  out.chosenDomain = pick(r.answer, new Set(DOMAINS));
  if (!out.chosenDomain) { out.stage = 'step 1'; out.chosen = '(no domain)'; return out; }

  const table = read(`helpmekaito/references/domains/${out.chosenDomain}.md`) ?? '';
  const parsed = parseDomain(table);
  const named = new Set([...table.matchAll(/`\/?([a-z][a-z0-9-]*)`/g)].map((m) => m[1]));
  const bundles = new Set(parsed.bundles);
  r = ask(step(2, `choose from the ${out.chosenDomain} domain table. Answer with one skill name, or the bundle name when the row you want links a bundle index.`, table, fx.prompt));
  if (r.error) return fail('step 2', r);
  const hit = pick(r.answer, new Set([...named, ...bundles]));
  if (!hit) { out.stage = 'step 2'; out.chosen = tokens(r.answer)[0] ?? '(empty)'; return out; }
  if (!bundles.has(hit) || named.has(hit)) { out.chosen = hit; return out; }

  out.chosenBundle = hit;
  const index = bundleIndex(read, hit);
  if (!index) { out.stage = 'step 3'; out.chosen = `(no index for ${hit})`; return out; }
  const members = new Set([...index.text.matchAll(/`([a-z][a-z0-9-]*)`/g)].map((m) => m[1]));
  r = ask(step(3, `choose from the ${hit} bundle index. Answer with one skill name only.`, index.text, fx.prompt));
  if (r.error) return fail('step 3', r);
  out.chosen = pick(r.answer, members);
  if (!out.chosen) { out.stage = 'step 3'; out.chosen = tokens(r.answer)[0] ?? '(empty)'; }
  return out;
}

const results = [];
for (const [i, fx] of fixtures.entries()) {
  const res = route(fx);
  res.skillOk = res.chosen === fx.skill;
  res.domainOk = res.chosenDomain === fx.domain;
  res.ok = res.skillOk && res.domainOk;  // a right skill from the wrong domain is a miss: the router would not have read it
  results.push(res);
  process.stderr.write(`[${i + 1}/${fixtures.length}] ${res.ok ? 'ok' : 'miss'}\n`);
}

const pct = (a, b) => (b ? (100 * a / b).toFixed(1) : '0.0');
const correct = results.filter((r) => r.ok).length;
const domainOk = results.filter((r) => r.domainOk).length;
const skillOk = results.filter((r) => r.skillOk).length;
const perDomain = DOMAINS.map((d) => {
  const rs = results.filter((r) => r.domain === d);
  return { domain: d, total: rs.length, correct: rs.filter((r) => r.ok).length };
}).filter((d) => d.total);
const errors = results.filter((r) => r.error).length;
const misses = results.filter((r) => !r.ok);
const accuracy = Number(pct(correct, results.length));

if (opts.json) {
  console.log(JSON.stringify({ total: results.length, correct, accuracy, domain_accuracy: Number(pct(domainOk, results.length)),
    skill_accuracy: Number(pct(skillOk, results.length)), errors,
    per_domain: perDomain, misses: misses.map((m) => ({ prompt: m.prompt, domain: m.domain, expected: m.skill, chosen: m.chosen,
      chosen_domain: m.chosenDomain, chosen_bundle: m.chosenBundle, stage: m.stage, error: m.error })) }, null, 2));
} else {
  console.log(`accuracy: ${correct}/${results.length} (${pct(correct, results.length)}%)`);
  console.log(`domain accuracy: ${domainOk}/${results.length} (${pct(domainOk, results.length)}%)`);
  console.log(`skill accuracy: ${skillOk}/${results.length} (${pct(skillOk, results.length)}%)`);
  if (errors) console.log(`command errors: ${errors}`);
  console.log('per domain:');
  for (const d of perDomain) console.log(`  ${d.domain.padEnd(16)} ${String(d.correct).padStart(3)}/${String(d.total).padEnd(3)} ${pct(d.correct, d.total).padStart(6)}%`);
  console.log(misses.length ? 'misses:' : 'misses: none');
  for (const m of misses) {
    const why = m.error ? `${m.stage} failed: ${m.error}` : m.stage ? `${m.stage}: no listed name in the answer`
      : !m.domainOk ? `domain ${m.chosenDomain}` : 'wrong skill';
    console.log(`  expected ${m.skill}, chosen ${m.chosen} (${m.domain}; ${why}): ${m.prompt}`);
  }
}
if (opts.min !== null && accuracy < opts.min) {
  console.error(`accuracy ${accuracy}% is under --min ${opts.min}%`);
  process.exitCode = 1;
}
