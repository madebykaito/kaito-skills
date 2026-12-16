#!/usr/bin/env node
// Local and user skills: their routing domain, their record in the telemetry log, and promotion to every repo of this
// user. Run it through kaito-mem.sh (where --skills, skills ...), which passes the project files in KM_* variables.
//   kinds <name>[,<name>...]   "<name>=local|user,..." for the names a route would load from this repo or the user store
//   list [<domain>]            the local_skill: and user_skill: lines, best record first
//   merge                      "name<TAB>path<TAB>desc[<TAB>domain]" on stdin -> local_skill: lines, set domains kept
//   undomained                 "needs_domain: <name>: <desc>" for each local skill with no domain
//   target <name> <domain>     "local" or "user": whose domain "skills domain" sets
//   retag <name> <domain>      the project's local_skill: lines with that domain set
//   usertag <name> <domain>    the same for a promoted skill
//   stats repo|all [--skill <name>] [--json]
//   promote <name> [--apply] | demote <name> [--apply]
// A stored line is "local_skill: <name> <path> <description>", with "<TAB>domain=<d>" at the end once a domain is set.
// Older writers turned every tab into a space, so only a tab starts a domain: an old description is never read as one.
// Promoted skills live in $KAITO_HOME/local-skills/<name>/, with .index.json beside them: {<name>: {domain, desc, from}}.
// A route row's "kinds" ({<name>: local|user}) says which copy ran; a name it does not list ran as a store skill.
// Exit codes: 0 ok, 1 refused or failed, 2 usage, 4 no such skill.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { redact, locked } from './kaito-ledger.mjs';
import { jsonl, routesFile, proposals, getProposal, saveProposal, proposalLock, nowMs } from './kaito-telemetry.mjs';

const E = process.env;
const K = E.KM_KHOME || '', M = E.KM_M || '', ROOT = E.KM_ROOT || '';
const PROJECT = [E.KM_PF, E.KM_PO].filter(Boolean);  // this project's file, then an older one still to be folded in
const SLUGS = PROJECT.map((f) => path.basename(f, '.md'));
const USER = path.join(K, 'local-skills'), INDEX = path.join(USER, '.index.json');
export const DOMAINS = ['writing', 'frontend', 'motion', 'interface-rules', 'visual-styles', 'pages', 'seo-marketing', 'go-to-market', 'video', 'media',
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
const LINE = [/^local_skill: (.+?) (\.(?:claude|agents)\/skills\/.*?\/SKILL\.md)(?: (.*))?$/, /^local_skill: (\S+) (\S+)(?: (.*))?$/];
function parse(raw) {
  const t = /\tdomain=([a-z-]*)$/.exec(raw), body = t ? raw.slice(0, t.index) : raw;
  const m = LINE[0].exec(body) || LINE[1].exec(body);
  return m ? { name: m[1], path: m[2], domain: t && DOMAINS.includes(t[1]) ? t[1] : '', desc: m[3] || '' } : { raw, name: '', domain: '', desc: '' };
}
const store = (s) => s.raw ?? `local_skill: ${s.name} ${s.path}${s.desc ? ` ${s.desc}` : ''}${s.domain ? `\tdomain=${s.domain}` : ''}`;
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
// onDisk: the folder names in local-skills as they are written, so NOTES never stands for notes on a case-blind disk
function onDisk() { try { return new Set(fs.readdirSync(USER)); } catch { return new Set(); } }
const isUser = (x, name, disk = onDisk()) => NAME.test(name) && !!entry(x, name) && disk.has(name) && fs.existsSync(path.join(USER, name, 'SKILL.md'));
function users() {
  const x = index(), disk = onDisk();
  return Object.keys(x).filter((n) => isUser(x, n, disk)).sort().map((name) => ({ name, path: path.join(USER, name, 'SKILL.md'),
    domain: DOMAINS.includes(x[name].domain) ? x[name].domain : '', desc: String(x[name].desc || '').replace(/\s+/g, ' ') }));
}

// ---- the record --------------------------------------------------------------------------------------------------
// runs: one per route row that names a skill, with its end. Only the four real outcomes end a task: a missed, unknown
// or absent one leaves it open. Rows of another shape are skipped. In file order, an end closes at most one route of
// its session and seq: the latest one still open (a seq used again after the writer lost sight of the first), or, for
// rows with no seq, the first one still open, so they pair one to one in order.
function runs() {
  const out = [], open = new Map();
  const names = (r) => [...new Set([r.skill, ...(Array.isArray(r.chain) ? r.chain : [])].filter((s) => typeof s === 'string')
    .map((s) => s.replace(/\s+/g, ' ').trim()).filter(Boolean))];
  const key = (e) => (Number.isInteger(e.seq) ? `${e.sid}#${e.seq}` : `${e.sid}#?`);
  for (const e of jsonl(routesFile(K))) {
    if (typeof e.sid !== 'string' || !e.sid) continue;
    if (e.t === 'route') {
      const kinds = e.kinds && typeof e.kinds === 'object' && !Array.isArray(e.kinds) ? e.kinds : {};
      const r = { names: names(e), slug: typeof e.slug === 'string' ? e.slug : '', end: null,
        kind: (n) => (['local', 'user'].includes(kinds[n]) ? kinds[n] : 'store'),
        ts: typeof e.ts === 'string' && !isNaN(new Date(e.ts)) ? new Date(e.ts).toISOString() : '' };
      out.push(r);
      (open.get(key(e)) || open.set(key(e), []).get(key(e))).push(r);
    } else if (e.t === 'end' && OUTCOMES.includes(e.outcome)) {
      const q = open.get(key(e));
      const r = q && (Number.isInteger(e.seq) ? q.pop() : q.shift());
      if (r) r.end = e;
    }
  }
  return out;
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
// tally: the tasks that ran this copy of the skill: its name, its kind, and for a local skill this repo
function tally(rs, name, kind) {
  const t = blank();
  for (const r of rs) if (r.names.includes(name) && r.kind(name) === kind && (kind !== 'local' || SLUGS.includes(r.slug))) add(t, r);
  return t;
}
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


function list(domain) {
  if (domain) needDomain(domain);
  const fits = (s) => !domain || !s.domain || s.domain === domain;
  const mine = locals(), own = new Set(mine.map((s) => s.name)), us = users().filter((s) => !own.has(s.name));
  const rs = runs();
  for (const s of mine) s.rec = tally(rs, s.name, 'local');
  for (const s of us) s.rec = tally(rs, s.name, 'user');  // a user skill is judged on the tasks that ran it, in any repo
  const line = (key, s, unset) => s.raw ?? [`${key}:`, s.name, s.path, s.domain || unset, mark(s.rec) && `[${mark(s.rec)}]`, s.desc].filter(Boolean).join(' ');
  for (const s of mine.filter(fits).sort(byRecord)) say(line('local_skill', s, ''));
  const shown = us.filter(fits).sort(byRecord);
  for (const s of shown) say(line('user_skill', s, '-'));
  if (shown.length) say('to use a user_skill: read the SKILL.md at its path and follow it; the Skill tool does not know it');
}

function stats(argv) {
  const all = argv[0] === 'all', json = argv.includes('--json'), i = argv.indexOf('--skill'), only = i > 0 ? argv[i + 1] : '';
  const rows = new Map();
  for (const r of runs()) {
    if (!all && !SLUGS.includes(r.slug)) continue;
    for (const name of r.names) {
      if (only && name !== only) continue;
      const kind = r.kind(name);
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
// kinds <names> [<chosen>]: the copy each routed skill ran. chosen ("local|user|store" for the first name, or
// "<name>=<kind>,...") is what the router picked; else local before user before store, as list orders them, and a weak
// copy counts as store, since the router passes over it.
function kinds(csv, chosen = '') {
  const names = String(csv || '').split(',').map((n) => n.trim()).filter(Boolean), want = {};
  for (const kv of String(chosen).split(',').filter((v) => v.trim())) {
    const m = /^\s*(?:([^=]+?)\s*=\s*)?(local|user|store)\s*$/.exec(kv);
    if (!m) die(2, 'kaito-mem: --kind takes local|user|store, or <name>=<kind>,...');
    want[m[1] || names[0]] = m[2];
  }
  const own = new Set(locals().map((s) => s.name)), x = index(), disk = onDisk(), rs = runs();
  say(names.map((n) => {
    if (Object.hasOwn(want, n)) return want[n] === 'store' ? '' : `${n}=${want[n]}`;
    const k = own.has(n) ? 'local' : isUser(x, n, disk) ? 'user' : '';
    return k && !mark(tally(rs, n, k)).startsWith('weak') ? `${n}=${k}` : '';
  }).filter(Boolean).join(','));
}
function target(name, domain) {
  needDomain(domain);
  if (locals().some((s) => s.name === name)) return say('local');
  if (isUser(index(), name)) return say('user');
  return die(4, `kaito-mem: no local or user skill named ${name}; kaito-mem.sh where --skills lists them`);
}
function retag(name, domain) { for (const s of locals()) say(store(s.name === name ? { ...s, domain } : s)); }
const userLock = (fn) => locked(path.join(K, '.local-skills.lock'), fn);
function usertag(name, domain) { userHome(); userLock(() => { const x = index(true); x[name] = { ...entry(x, name), domain }; saveIndex(x); }); }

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
const digest = (files) => sha(JSON.stringify(files.map((f) => [f.path, f.mode, sha(f.buf)])));
// text: a file as text, UTF-16 too (a byte order mark, or NULs in every other byte); null for other binary files
function text(f) {
  const b = f.buf;
  if (b[0] === 0xff && b[1] === 0xfe) return b.subarray(2).toString('utf16le');
  if (b[0] === 0xfe && b[1] === 0xff) return Buffer.from(b.subarray(2)).swap16().toString('utf16le');
  if (!b.includes(0)) return b.toString('utf8');
  const h = b.subarray(0, Math.min(b.length, 4096)) , n = h.length >> 1;
  let even = 0, odd = 0;
  for (let i = 0; i + 1 < h.length; i += 2) { if (h[i] === 0) even++; if (h[i + 1] === 0) odd++; }
  if (n && odd >= n * 0.4 && even === 0) return b.subarray(0, b.length & ~1).toString('utf16le');
  if (n && even >= n * 0.4 && odd === 0) return Buffer.from(b.subarray(0, b.length & ~1)).swap16().toString('utf16le');
  return null;
}
const binary = (f) => text(f) === null;
// QUOTED: a quoted credential key with a quoted value ("password": "x", 'client_secret': 'y'), on top of redact
const QUOTED = /(["'])[A-Za-z0-9_.-]*(?:api[_-]?key|token|secret|passw(?:or)?d|pwd|private[_-]?key|credentials?|auth)\1\s*[:=]\s*(?:"(?:[^"\\\n]|\\.)+"|'(?:[^'\\\n]|\\.)+')/i;
const total = (files) => files.reduce((a, f) => a + f.buf.length, 0);
const count = (files) => `${files.length} file${files.length === 1 ? '' : 's'}, ${total(files)} bytes`;
function noSecrets(files) {
  const hits = [];
  for (const f of files) {
    const t = text(f);
    if (t !== null) t.split('\n').forEach((l, i) => { if (redact(l) !== l || QUOTED.test(l)) hits.push(`  ${f.path}:${i + 1}`); });
  }
  if (hits.length) die(1, ['kaito-mem: refused: these lines look like they hold a secret; nothing was proposed or copied:', ...hits].join('\n'));
}
// userDirProblem <dir>: why nothing may be written or deleted in the promoted skills folder, or ''. It must be a real
// folder of its own (not a link, not a file), outside the store and any kaito-skills checkout. kaito-backup.mjs uses it.
export function userDirProblem(dir) {
  const st = exists(dir);
  if (st && (st.isSymbolicLink() || !st.isDirectory())) return `${dir} is a link or a file, not a folder`;
  let d = path.resolve(dir);
  while (!fs.existsSync(d) && d !== path.dirname(d)) d = path.dirname(d);
  for (d = fs.realpathSync(d); ; d = path.dirname(d)) {
    if (fs.existsSync(path.join(d, 'helpmekaito', 'SKILL.md'))) return `${dir} is inside the kaito-skills files at ${d}`;
    if (d === path.dirname(d)) return '';
  }
}
function userHome() { const why = userDirProblem(USER); if (why) die(1, `kaito-mem: refused: ${why}. Nothing was changed`); }
function plan(name) {
  if (!NAME.test(name)) die(2, 'kaito-mem: a promoted skill needs a name of letters, digits, dots, dashes and underscores');
  const s = locals().find((x) => x.name === name && /^\.(claude|agents)\/skills\/[^/]+\/SKILL\.md$/.test(x.path) && fs.existsSync(path.join(ROOT, x.path)));
  if (!s) die(4, `kaito-mem: this repo has no local skill named ${name}; kaito-project.sh record lists the repo's skills again`);
  userHome();
  const from = fs.realpathSync(path.dirname(path.join(ROOT, s.path))), root = fs.realpathSync(ROOT);
  if (!from.startsWith(root + path.sep)) die(1, `kaito-mem: refused: ${path.dirname(s.path)} links to a folder outside this repo. Nothing was changed`);
  const files = collect(from);
  noSecrets(files);
  const clash = [...onDisk()].find((n) => n !== name && n.toLowerCase() === name.toLowerCase());
  if (clash) die(1, `kaito-mem: refused: ${path.join(USER, clash)} differs from ${name} only in case. Nothing was changed`);
  const to = path.join(USER, name), old = onDisk().has(name) ? collect(to, true) : null;
  // the id covers the files and what they would replace: a change in either needs a new proposal and a new yes
  const id = 'P' + sha(JSON.stringify(['promote', name, SLUGS[0], digest(files), old && digest(old)])).slice(0, 8);
  return { s, from, to, files, old, id };
}
function promote(name, apply, want) {
  const p = plan(name), now = new Date(nowMs()).toISOString();
  if (!apply) {
    say(`promote ${name}: ${count(p.files)}`);
    say(`from: ${p.from}`); say(`to: ${p.to}`);
    for (const f of p.files) say(`  ${f.path} ${f.buf.length} bytes${binary(f) ? ' (binary, not checked for secrets)' : ''}`);
    if (p.old) say(`replaces: the copy already there (${count(p.old)})`);
    const m = mark(tally(runs(), name, 'local'));
    const cur = getProposal(K, p.id);
    if (cur?.status === 'applying') {
      if (nowMs() - new Date(cur.applying_since).getTime() < STALE) die(1, `kaito-mem: proposal ${p.id} is being applied now; nothing was changed`);
      recover(name);  // a stale applying: the apply stopped part way, so its partial copy goes and the old copy comes back
    }
    say(`record in this repo: ${m || 'none'}`);
    for (const q of proposals(K)) if (q.kind === 'promote' && q.target === name && q.status === 'open' && q.id !== p.id) saveProposal(K, { ...q, status: 'superseded', decided: now });
    saveProposal(K, { id: p.id, kind: 'promote', target: name, section: '', old: '', new: p.to, evidence: m, root: ROOT, created: now, status: 'open' });
    say(`proposal ${p.id}: nothing was copied. After the user says yes: kaito-mem.sh skills promote ${name} --apply`);
    return;
  }
  if (want && want !== p.id) die(1, `kaito-mem: proposal ${want} is not ${name} as it is now (that would be ${p.id}); propose again. Nothing was copied`);
  // The proposal lock is held only to change the status, never for the copy: open -> applying (a reject now refuses),
  // copy, then applying -> applied, or back to open when the copy fails.
  const busy = (err, what) => (err instanceof Exit ? err : new Exit(1, err.message === 'closeout state is busy' ? `kaito-mem: ${what} is busy; nothing was copied` : `kaito-mem: ${err.message}; nothing was copied`));
  const step = (fn) => { try { return proposalLock(K, p.id, fn); } catch (err) { throw busy(err, `proposal ${p.id}`); } };
  step(() => {
    const q = getProposal(K, p.id);
    if (q?.kind !== 'promote' || q.target !== name || q.status !== 'open') die(1, `kaito-mem: no open proposal for ${name} as it is now; run kaito-mem.sh skills promote ${name}, show it to the user, then --apply. Nothing was copied`);
    saveProposal(K, { ...q, status: 'applying', applying_since: now });
  });
  try { copy(p, name, now); } catch (err) {
    step(() => { const q = getProposal(K, p.id); if (q?.status === 'applying') saveProposal(K, { ...q, status: 'open', applying_since: undefined }); });
    throw busy(err, 'the promoted skills folder');
  }
  step(() => saveProposal(K, { ...getProposal(K, p.id), status: 'applied', applying_since: undefined, decided: now }));
  say(`promoted ${name}: ${count(p.files)} in ${p.to}`);
}
const STALE = 10 * 60e3;  // an applying older than this is a crash, not a copy still running
// recover <name>: after a crash in copy, drop its temp folders and put an old copy that was moved aside back
function recover(name) {
  userHome();
  userLock(() => {
    const left = [...onDisk()].filter((n) => n.startsWith(`.${name}.`) && n.endsWith('.tmp'));
    const old = left.find((n) => n.startsWith(`.${name}.old.`));
    if (old && !onDisk().has(name)) fs.renameSync(path.join(USER, old), path.join(USER, name));
    for (const n of left) if (onDisk().has(n)) fs.rmSync(path.join(USER, n), { recursive: true, force: true });
  });
}
function copy(p, name, now) {
  userLock(() => {
    fs.mkdirSync(USER, { recursive: true });
    const x = index(true), tmp = path.join(USER, `.${name}.${process.pid}.tmp`), aside = path.join(USER, `.${name}.old.${process.pid}.tmp`);
    let moved = false;
    try {
      for (const f of p.files) {
        const d = path.join(tmp, f.path);
        fs.mkdirSync(path.dirname(d), { recursive: true }); fs.writeFileSync(d, f.buf); fs.chmodSync(d, f.mode);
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
}
function demote(name, apply) {
  if (!NAME.test(name)) die(2, 'kaito-mem: not a skill name');
  userHome();
  const dir = path.join(USER, name), st = exists(dir);
  // only a folder this command made: an exact index entry and a folder of exactly that name
  if (!entry(index(), name) || !onDisk().has(name)) die(4, `kaito-mem: ${name} is not a promoted skill; kaito-mem.sh where --skills lists them. Nothing was deleted`);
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
    case 'kinds': return kinds(a[0], a[1] || '');
    case 'merge': return merge();
    case 'undomained': return undomained();
    case 'target': return target(a[0], a[1]);
    case 'retag': return retag(a[0], a[1]);
    case 'usertag': return usertag(a[0], a[1]);
    case 'stats': return stats(a);
    case 'promote': return promote(a[0] || '', a.includes('--apply'), a.includes('--id') ? a[a.indexOf('--id') + 1] || '-' : '');
    case 'demote': return demote(a[0] || '', a.includes('--apply'));
    default: return die(2, `kaito-skills: unknown command ${cmd || ''}`);
  }
}
const isMain = (() => { try { return fs.realpathSync(process.argv[1] || '') === fs.realpathSync(fileURLToPath(import.meta.url)); } catch { return false; } })();
if (isMain) {
  try { main(process.argv.slice(2)); } catch (err) {
    process.stderr.write(err instanceof Exit ? `${err.message}\n` : `kaito-mem: ${err.message}\n`);
    process.exitCode = err instanceof Exit ? err.code : 1;
  }
}
