#!/usr/bin/env node
// Local and user skills: their routing domain, their record in the telemetry log, and promotion to every repo of this
// user. Run it through kaito-mem.sh (where --skills, skills ...), which passes the project files in KM_* variables.
//   list [<domain>]            the local_skill: and user_skill: lines, best record first
//   merge                      "name<TAB>path<TAB>desc[<TAB>domain]" on stdin -> local_skill: lines, set domains kept
//   undomained                 "needs_domain: <name>: <desc>" for each local skill with no domain
//   target <name> <domain>     "local" or "user": whose domain "skills domain" sets
//   retag <name> <domain>      the project's local_skill: lines with that domain set
//   usertag <name> <domain>    the same for a promoted skill
//   stats repo|all [--skill <name>] [--json]
//   promote <name> [--apply] | demote <name> [--apply]
// A stored line is "local_skill: <name> <path> [domain=<d> ]<description>"; a line without domain= is an older one.
// Promoted skills live in $KAITO_HOME/local-skills/<name>/, with .index.json beside them: {<name>: {domain, desc, from}}.
// Exit codes: 0 ok, 1 refused or failed, 2 usage, 4 no such skill.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { redact, locked } from './kaito-ledger.mjs';
import { jsonl, routesFile, proposals, getProposal, saveProposal, nowMs } from './kaito-telemetry.mjs';

const E = process.env;
const K = E.KM_KHOME || '', M = E.KM_M || '', ROOT = E.KM_ROOT || '';
const PROJECT = [E.KM_PF, E.KM_PO].filter(Boolean);  // this project's file, then an older one still to be folded in
const SLUGS = PROJECT.map((f) => path.basename(f, '.md'));
const USER = path.join(K, 'local-skills'), INDEX = path.join(USER, '.index.json');
export const DOMAINS = ['writing', 'frontend', 'motion', 'interface-rules', 'visual-styles', 'pages', 'seo-marketing', 'video', 'media',
  'engineering', 'research', 'business'];
const OUTCOMES = ['done', 'partial', 'failed', 'abandoned'];
const WEAK_MIN = 3;  // finished tasks before a record can say weak
const NAME = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;  // a name that may become a folder

class Exit extends Error { constructor(code, msg) { super(msg); this.code = code; } }
const die = (code, msg) => { throw new Exit(code, msg); };
const say = (s) => process.stdout.write(s + '\n');
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const readText = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch { return ''; } };
const exists = (f) => { try { return fs.lstatSync(f); } catch { return null; } };

// ---- lines -------------------------------------------------------------------------------------------------------
// parse: the repo's own skill paths first, so a name with a space still splits; then any name and path without one
const LINE = [/^local_skill: (.+?) (\.(?:claude|agents)\/skills\/.*?\/SKILL\.md)(?: domain=([a-z-]+))?(?: (.*))?$/,
  /^local_skill: (\S+) (\S+)(?: domain=([a-z-]+))?(?: (.*))?$/];
function parse(raw) {
  const m = LINE[0].exec(raw) || LINE[1].exec(raw);
  return m ? { name: m[1], path: m[2], domain: DOMAINS.includes(m[3]) ? m[3] : '', desc: m[4] || '' } : { raw, name: '', domain: '', desc: '' };
}
const store = (s) => s.raw ?? `local_skill: ${s.name} ${s.path}${s.domain ? ` domain=${s.domain}` : ''}${s.desc ? ` ${s.desc}` : ''}`;
const skillsIn = (f) => readText(f).split('\n').map((l) => l.replace(/\r$/, '')).filter((l) => l.startsWith('local_skill:')).map(parse);
const locals = () => PROJECT.flatMap(skillsIn);
function needDomain(d) { if (!DOMAINS.includes(d)) die(2, `kaito-mem: domain must be one of ${DOMAINS.join(', ')}`); }

// index: what is promoted. A read that only lists skips a broken file; a write stops on it, so it is never wiped.
function index(strict = false) {
  let text;
  try { text = fs.readFileSync(INDEX, 'utf8'); } catch (err) { if (strict && err.code !== 'ENOENT') throw err; return {}; }
  try { const v = JSON.parse(text); if (v && typeof v === 'object' && !Array.isArray(v)) return v; } catch { /* below */ }
  return strict ? die(1, `kaito-mem: ${INDEX} is not a JSON object; fix it first, nothing was changed`) : {};
}
function saveIndex(x) {
  const tmp = `${INDEX}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(x, null, 2) + '\n'); fs.renameSync(tmp, INDEX);
}
const entry = (x, name) => (Object.hasOwn(x, name) && x[name] && typeof x[name] === 'object' ? x[name] : null);
const isUser = (x, name) => NAME.test(name) && !!entry(x, name) && fs.existsSync(path.join(USER, name, 'SKILL.md'));
function users() {
  const x = index();
  return Object.keys(x).filter((n) => isUser(x, n)).sort().map((name) => ({ name, path: path.join(USER, name, 'SKILL.md'),
    domain: DOMAINS.includes(x[name].domain) ? x[name].domain : '', desc: String(x[name].desc || '').replace(/\s+/g, ' ') }));
}

// ---- the record --------------------------------------------------------------------------------------------------
// runs: one per route row that names a skill, with its end. Only the four real outcomes end a task: a missed, unknown
// or absent one leaves it open. Rows of another shape are skipped.
function runs() {
  const events = jsonl(routesFile(K)), ends = new Map();
  for (const e of events) if (e.t === 'end' && OUTCOMES.includes(e.outcome)) ends.set(`${e.sid}#${e.seq}`, e);
  const names = (r) => [...new Set([r.skill, ...(Array.isArray(r.chain) ? r.chain : [])].filter((s) => typeof s === 'string')
    .map((s) => s.replace(/\s+/g, ' ').trim()).filter(Boolean))];
  return events.filter((e) => e.t === 'route' && e.sid).map((r) => ({ names: names(r), slug: typeof r.slug === 'string' ? r.slug : '',
    ts: typeof r.ts === 'string' && !isNaN(new Date(r.ts)) ? new Date(r.ts).toISOString() : '', end: ends.get(`${r.sid}#${r.seq}`) || null }));
}
const blank = () => ({ routed: 0, done: 0, partial: 0, failed: 0, abandoned: 0, open: 0, retries: 0, corrections: 0, last: '' });
function add(t, r) {
  t.routed++;
  if (r.end) {
    t[r.end.outcome]++;
    const n = Number(r.end.retries); if (Number.isInteger(n) && n > 0) t.retries += n;
    if (typeof r.end.correction === 'string' && r.end.correction.trim()) t.corrections++;
  } else t.open++;
  if (r.ts > t.last) t.last = r.ts;
}
function tally(rs, name, inRepo) { const t = blank(); for (const r of rs) if (r.names.includes(name) && inRepo(r.slug)) add(t, r); return t; }
const finished = (t) => OUTCOMES.reduce((a, o) => a + t[o], 0);
// mark: "weak" needs WEAK_MIN finished tasks with under half of them done. Fewer finished tasks are "new", none is "".
function mark(t) {
  const n = finished(t);
  if (!n) return '';
  return `${n < WEAK_MIN ? 'new' : t.done * 2 < n ? 'weak' : 'ok'} ${t.done}/${n}`;
}
// best first: ok, then unproven, then weak; in a group the higher share of done (no record counts as half), then more tasks
const group = (t) => ({ ok: 0, weak: 2 }[mark(t).split(' ')[0]] ?? 1);
const share = (t) => (finished(t) ? t.done / finished(t) : 0.5);
const byRecord = (a, b) => group(a.rec) - group(b.rec) || share(b.rec) - share(a.rec) || finished(b.rec) - finished(a.rec);

// localNames: slug -> the names that repo lists as its own
function localNames(all) {
  const out = new Map(SLUGS.map((s) => [s, new Set(locals().map((x) => x.name))]));
  if (!all) return out;
  let fsl; try { fsl = fs.readdirSync(path.join(M, 'projects')); } catch { fsl = []; }
  for (const f of fsl) if (f.endsWith('.md') && !out.has(f.slice(0, -3))) out.set(f.slice(0, -3), new Set(skillsIn(path.join(M, 'projects', f)).map((x) => x.name)));
  return out;
}

function list(domain) {
  if (domain) needDomain(domain);
  const fits = (s) => !domain || !s.domain || s.domain === domain;
  const mine = locals(), own = new Set(mine.map((s) => s.name)), us = users().filter((s) => !own.has(s.name));
  const rs = runs();
  for (const s of mine) s.rec = tally(rs, s.name, (slug) => SLUGS.includes(slug));
  if (us.length) {  // a user skill is judged on every repo that has no skill of its own under that name
    const ln = localNames(true);
    for (const s of us) s.rec = tally(rs, s.name, (slug) => !ln.get(slug)?.has(s.name));
  }
  const line = (key, s, unset) => s.raw ?? [`${key}:`, s.name, s.path, s.domain || unset, mark(s.rec) && `[${mark(s.rec)}]`, s.desc].filter(Boolean).join(' ');
  for (const s of mine.filter(fits).sort(byRecord)) say(line('local_skill', s, ''));
  const shown = us.filter(fits).sort(byRecord);
  for (const s of shown) say(line('user_skill', s, '-'));
  if (shown.length) say('to use a user_skill: read the SKILL.md at its path and follow it; the Skill tool does not know it');
}

function stats(argv) {
  const all = argv[0] === 'all', json = argv.includes('--json'), i = argv.indexOf('--skill'), only = i > 0 ? argv[i + 1] : '';
  const ln = localNames(all), x = index(), rows = new Map();
  for (const r of runs()) {
    if (!all && !SLUGS.includes(r.slug)) continue;
    for (const name of r.names) {
      if (only && name !== only) continue;
      const kind = ln.get(r.slug)?.has(name) ? 'local' : isUser(x, name) ? 'user' : 'store';
      const repo = kind === 'local' ? (SLUGS.includes(r.slug) ? SLUGS[0] : r.slug) : '';  // two repos' local skills of one name are two skills
      const k = JSON.stringify([name, kind, repo]);
      if (!rows.has(k)) rows.set(k, { skill: name, kind, repo, ...blank() });
      add(rows.get(k), r);
    }
  }
  const out = [...rows.values()].sort((a, b) => b.routed - a.routed || (a.skill < b.skill ? -1 : a.skill > b.skill ? 1 : a.repo < b.repo ? -1 : 1));
  if (json) { say(JSON.stringify(out, null, 2)); return; }
  if (!out.length) { say(`skills stats: no routed tasks${only ? ` for ${only}` : ''} ${all ? 'on this machine' : 'in this repo'}`); return; }
  const cols = ['skill', 'kind', ...(all ? ['repo'] : []), 'routed', ...OUTCOMES, 'open', 'retries', 'corrections', 'last'];
  const cells = [cols, ...out.map((r) => cols.map((c) => String((c === 'last' ? r.last.slice(0, 10) : r[c]) === '' ? '-' : c === 'last' ? r.last.slice(0, 10) : r[c])))];
  const w = cols.map((_, c) => Math.max(...cells.map((r) => r[c].length)));
  for (const r of cells) say(r.map((c, j) => c.padEnd(w[j])).join('  ').trimEnd());
}

// ---- domains -----------------------------------------------------------------------------------------------------
function merge() {
  const kept = new Map();
  for (const s of locals()) if (s.domain && !kept.has(s.name)) kept.set(s.name, s.domain);
  for (const l of fs.readFileSync(0, 'utf8').split('\n')) {
    if (!l.trim()) continue;
    const [name, p = '', desc = '', dom = ''] = l.split('\t');
    say(store({ name, path: p, desc, domain: DOMAINS.includes(dom) ? dom : kept.get(name) || '' }));
  }
}
function undomained() {
  const need = locals().filter((s) => s.name && !s.domain);
  for (const s of need) say(`needs_domain: ${s.name}${s.desc ? `: ${s.desc}` : ''}`);
  if (need.length) say(`set each from its description: kaito-mem.sh skills domain <name> ${DOMAINS.join('|')}`);
}
function target(name, domain) {
  needDomain(domain);
  if (locals().some((s) => s.name === name)) return say('local');
  if (isUser(index(), name)) return say('user');
  return die(4, `kaito-mem: no local or user skill named ${name}; kaito-mem.sh where --skills lists them`);
}
function retag(name, domain) { for (const s of locals()) say(store(s.name === name ? { ...s, domain } : s)); }
const userLock = (fn) => locked(path.join(K, '.local-skills.lock'), fn);
function usertag(name, domain) { userLock(() => { const x = index(true); x[name] = { ...entry(x, name), domain }; saveIndex(x); }); }

// ---- promote and demote ------------------------------------------------------------------------------------------
// collect: every file under dir, read once, so what is scanned, hashed and copied are the same bytes
function collect(dir, links = false) {
  const out = [];
  const go = (rel) => {
    for (const n of fs.readdirSync(path.join(dir, rel)).sort()) {
      if (n === '.DS_Store' || n === '.git') continue;
      const r = rel ? `${rel}/${n}` : n, st = fs.lstatSync(path.join(dir, r));
      if (st.isDirectory()) go(r);
      else if (st.isFile()) out.push({ path: r, buf: fs.readFileSync(path.join(dir, r)), mode: st.mode & 0o777 });
      else if (!links) die(1, `kaito-mem: refused: ${r} is a link or a special file; only plain files are copied. Nothing was changed`);
    }
  };
  go('');
  return out;
}
const digest = (files) => sha(JSON.stringify(files.map((f) => [f.path, f.mode & 0o100, sha(f.buf)])));
const binary = (f) => f.buf.includes(0);
const total = (files) => files.reduce((a, f) => a + f.buf.length, 0);
const count = (files) => `${files.length} file${files.length === 1 ? '' : 's'}, ${total(files)} bytes`;
function noSecrets(files) {
  const hits = [];
  for (const f of files) if (!binary(f)) f.buf.toString('utf8').split('\n').forEach((l, i) => { if (redact(l) !== l) hits.push(`  ${f.path}:${i + 1}`); });
  if (hits.length) die(1, ['kaito-mem: refused: these lines look like they hold a secret; nothing was proposed or copied:', ...hits].join('\n'));
}
// userHome: local-skills is a real folder of its own, outside the store and any kaito-skills checkout
function userHome() {
  const st = exists(USER);
  if (st && !st.isDirectory()) die(1, `kaito-mem: refused: ${USER} is a link or a file, not a folder. Nothing was changed`);
  if (st === null && !fs.existsSync(K)) return;
  for (let d = fs.realpathSync(st ? USER : K); ; d = path.dirname(d)) {
    if (fs.existsSync(path.join(d, 'helpmekaito', 'SKILL.md'))) die(1, `kaito-mem: refused: ${USER} is inside the kaito-skills files at ${d}. Nothing was changed`);
    if (d === path.dirname(d)) return;
  }
}
function plan(name) {
  if (!NAME.test(name)) die(2, 'kaito-mem: a promoted skill needs a name of letters, digits, dots, dashes and underscores');
  const s = locals().find((x) => x.name === name && /^\.(claude|agents)\/skills\/[^/]+\/SKILL\.md$/.test(x.path) && fs.existsSync(path.join(ROOT, x.path)));
  if (!s) die(4, `kaito-mem: this repo has no local skill named ${name}; kaito-project.sh record lists the repo's skills again`);
  userHome();
  const from = fs.realpathSync(path.dirname(path.join(ROOT, s.path))), root = fs.realpathSync(ROOT);
  if (!from.startsWith(root + path.sep)) die(1, `kaito-mem: refused: ${path.dirname(s.path)} links to a folder outside this repo. Nothing was changed`);
  const files = collect(from);
  noSecrets(files);
  const to = path.join(USER, name), old = exists(to) ? collect(to, true) : null;
  // the id covers the files and what they would replace: a change in either needs a new proposal and a new yes
  const id = 'P' + sha(JSON.stringify(['promote', name, SLUGS[0], digest(files), old && digest(old)])).slice(0, 8);
  return { s, from, to, files, old, id };
}
function promote(name, apply) {
  const p = plan(name), now = new Date(nowMs()).toISOString();
  if (!apply) {
    say(`promote ${name}: ${count(p.files)}`);
    say(`from: ${p.from}`); say(`to: ${p.to}`);
    for (const f of p.files) say(`  ${f.path} ${f.buf.length} bytes${binary(f) ? ' (binary, not checked for secrets)' : ''}`);
    if (p.old) say(`replaces: the copy already there (${count(p.old)})`);
    const m = mark(tally(runs(), name, (slug) => SLUGS.includes(slug)));
    say(`record in this repo: ${m || 'none'}`);
    for (const q of proposals(K)) if (q.kind === 'promote' && q.target === name && q.status === 'open' && q.id !== p.id) saveProposal(K, { ...q, status: 'superseded', decided: now });
    saveProposal(K, { id: p.id, kind: 'promote', target: name, section: '', old: '', new: p.to, evidence: m, root: ROOT, created: now, status: 'open' });
    say(`proposal ${p.id}: nothing was copied. After the user says yes: kaito-mem.sh skills promote ${name} --apply`);
    return;
  }
  const q = getProposal(K, p.id);
  if (q?.kind !== 'promote' || q.status !== 'open') die(1, `kaito-mem: no open proposal for ${name} as it is now; run kaito-mem.sh skills promote ${name}, show it to the user, then --apply. Nothing was copied`);
  userLock(() => {
    fs.mkdirSync(USER, { recursive: true });
    const x = index(true), tmp = path.join(USER, `.${name}.${process.pid}.tmp`), aside = path.join(USER, `.${name}.old.${process.pid}.tmp`);
    let moved = false;
    try {
      for (const f of p.files) {
        const d = path.join(tmp, f.path);
        fs.mkdirSync(path.dirname(d), { recursive: true }); fs.writeFileSync(d, f.buf); fs.chmodSync(d, f.mode | 0o600);
      }
      if (exists(p.to)) { fs.renameSync(p.to, aside); moved = true; }
      fs.renameSync(tmp, p.to);
      x[name] = { domain: p.s.domain, desc: p.s.desc, from: SLUGS[0], promoted: now };
      saveIndex(x);
    } catch (err) {
      fs.rmSync(tmp, { recursive: true, force: true });
      if (moved) { fs.rmSync(p.to, { recursive: true, force: true }); fs.renameSync(aside, p.to); }
      throw err;
    }
    fs.rmSync(aside, { recursive: true, force: true });
  });
  saveProposal(K, { ...q, status: 'applied', decided: now });
  say(`promoted ${name}: ${count(p.files)} in ${p.to}`);
}
function demote(name, apply) {
  if (!NAME.test(name)) die(2, 'kaito-mem: not a skill name');
  userHome();
  const dir = path.join(USER, name), st = exists(dir);
  if (!st) die(4, `kaito-mem: ${name} is not promoted; there is no ${dir}`);
  if (!st.isDirectory()) die(1, `kaito-mem: refused: ${dir} is a link or a file, not a skill folder. Nothing was deleted`);
  const files = collect(dir, true);
  say(`demote ${name}: ${count(files)} in ${dir}`);
  for (const f of files) say(`  ${f.path} ${f.buf.length} bytes`);
  if (!apply) { say(`nothing was deleted. After the user says yes: kaito-mem.sh skills demote ${name} --apply`); return; }
  userLock(() => {
    const x = index(true);
    fs.rmSync(dir, { recursive: true });
    if (Object.hasOwn(x, name)) { delete x[name]; saveIndex(x); }
  });
  say(`demoted ${name}: deleted`);
}

function main([cmd, ...a]) {
  switch (cmd) {
    case 'list': return list(a[0] || '');
    case 'merge': return merge();
    case 'undomained': return undomained();
    case 'target': return target(a[0], a[1]);
    case 'retag': return retag(a[0], a[1]);
    case 'usertag': return usertag(a[0], a[1]);
    case 'stats': return stats(a);
    case 'promote': return promote(a[0] || '', a.includes('--apply'));
    case 'demote': return demote(a[0] || '', a.includes('--apply'));
    default: return die(2, `kaito-skills: unknown command ${cmd || ''}`);
  }
}
try { main(process.argv.slice(2)); } catch (err) {
  process.stderr.write(err instanceof Exit ? `${err.message}\n` : `kaito-mem: ${err.message}\n`);
  process.exitCode = err instanceof Exit ? err.code : 1;
}
