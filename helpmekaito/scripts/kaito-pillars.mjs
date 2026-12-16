#!/usr/bin/env node
// The seven memory pillars in <memory root>/handoff/: check, create, migrate, edit, load and export them.
// Run it through kaito-mem.sh pillars <command>. Commands:
//   status [--hook] | init | migrate | gaps
//   | set <pillar> "<section>" "<line>" [--inferred] [--replace "<match>"] | rm <pillar> "<match>"
//   | confirm <pillar> ["<match>"|--all] | state --file <path>
//   | load [--skill <name>] [--pillars <csv>] [--task "<text>"] [--session <id>] [--budget <bytes>] [--after-hook]
//   | load --core <pillar> [--budget <bytes>]
//   | export [--task "<text>"] [--pillars <csv>] [--out <file>]
// load --core prints one pillar's core sections and nothing else; the session hook runs it for preferences. load
// --after-hook leaves out what the hook printed of those preferences sections (a core rule the hook cut at its limit
// still loads) and takes the printed bytes off the ceilings.
// Writes take the memory lock (<memory root>/.lock, the format of kaito-memory-lock.sh), write a temp file beside the
// target and rename it. Exit codes: 0 ok, 1 failed, 2 usage or refused, 4 no such line, 73 read-only, 74 busy.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const E = process.env;
const HERE = path.dirname(fileURLToPath(import.meta.url));
const TEMPLATES = path.join(HERE, '..', 'references', 'pillars');
const REPO = path.resolve(HERE, '..', '..');
const LAYOUT = 1;
const NAMES = ['00-start-here', 'founder', 'preferences', 'state', 'entities', 'voice', 'prompt-log'];
const BASE = ['founder', 'preferences', 'state'];
const OPTIONAL = ['entities', 'voice', 'prompt-log'];
const STATE_MAX = 4096;
const CEIL = { total: 8000, hook: 1600, founder: 1600, preferences: 2400, state: 2000, entities: 2400, voice: 2400, 'prompt-log': 2400 };
const SECTIONS = {
  '00-start-here': ['What to load', 'Which source wins', 'Where a new fact goes', 'Boundaries'],
  founder: ['Who', 'Accounts', 'People', 'Machine and tools', 'Where credentials live', 'Working hours', 'How the user works with agents', 'Not yet recorded'],
  preferences: ['Before acting', 'While working', 'Delegating to other agents', 'Tickets', 'Writing', 'Design and documents', 'Approval and safety', 'Memory'],
  state: ['Priorities', 'In flight', 'Waiting on the user', 'Scheduled automations'],
  entities: ['Ownership', 'Glossary', 'Decision log', 'Do not mix', 'Unconfirmed or contradictory'],
  voice: ['Core voice', 'By channel', 'Habits and knacks', 'Never', 'Real examples'],
  'prompt-log': ['Recurring asks', 'Reusable prompts', 'Corrections and frustrations', 'How they phrase things'],
};
// Core sections always load. The rest load when the task names them: a keyword below, a word of the heading, an
// entity H2 name, or the bold label of one paragraph or bullet (that item alone).
const CORE = {
  founder: ['Who', 'How the user works with agents'],
  preferences: ['Before acting', 'While working', 'Approval and safety'],
  state: ['Priorities', 'In flight', 'Waiting on the user'],
  entities: ['Ownership', 'Do not mix'],
  voice: ['Core voice', 'Never'],
  'prompt-log': ['Recurring asks', 'How they phrase things'],
};
const KEYS = {
  Accounts: ['account', 'login', 'github', 'google', 'domain', 'billing', 'subscription'],
  People: ['people', 'person', 'team', 'partner', 'contact', 'colleague', 'family', 'cofounder'],
  'Machine and tools': ['machine', 'mac', 'laptop', 'tool', 'install', 'setup', 'terminal', 'editor', 'gpu', 'local'],
  'Where credentials live': ['credential', 'password', 'secret', 'key', 'keys', 'token', 'auth', 'keychain', 'env'],
  'Working hours': ['hours', 'meeting', 'calendar', 'timezone', 'availab', 'weekend', 'deadline'],
  'Delegating to other agents': ['delegat', 'agent', 'subagent', 'model', 'parallel', 'tier', 'opus', 'sonnet', 'haiku', 'fable', 'codex', 'gemini'],
  Tickets: ['ticket', 'issue', 'linear', 'tracker', 'backlog', 'sprint', 'due'],
  Writing: ['writ', 'draft', 'email', 'reply', 'copy', 'post', 'message', 'readme', 'blog', 'caption', 'tweet', 'docs'],
  'Design and documents': ['design', 'ui', 'page', 'site', 'landing', 'deck', 'slide', 'pdf', 'document', 'layout', 'font', 'color', 'colour'],
  Memory: ['memory', 'remember', 'note', 'pillar', 'learn'],
  'Scheduled automations': ['schedul', 'cron', 'automat', 'recurring', 'daily', 'weekly'],
  Glossary: ['glossary', 'term', 'acronym'],
  'Decision log': ['decision', 'decided', 'decide', 'why'],
  'Unconfirmed or contradictory': ['unconfirmed', 'contradict', 'conflict', 'verify'],
  'Habits and knacks': ['habit', 'knack', 'phrase', 'style', 'tone'],
  'Real examples': ['example', 'sample'],
  'Reusable prompts': ['prompt', 'template', 'reuse'],
  'Corrections and frustrations': ['correct', 'wrong', 'frustrat', 'again', 'mistake'],
};
const SYN = { email: ['mail', 'inbox', 'reply', 'newsletter'], instagram: ['ig', 'insta', 'reel', 'reels', 'story', 'stories'],
  x: ['twitter', 'tweet', 'tweets', 'thread'], twitter: ['x', 'tweet', 'tweets'], linkedin: ['li'], whatsapp: ['wa'], blog: ['article'] };
const STOP = new Set(['working', 'while', 'before', 'acting', 'other', 'recorded', 'live', 'core', 'real', 'they', 'things', 'asks', 'flight', 'waiting', 'the', 'and', 'for', 'with', 'from', 'what', 'when', 'where', 'who', 'how', 'that', 'this', 'user', 'your', 'into', 'on', 'of', 'to', 'a', 'an', 'in', 'or', 'is', 'it', 'by', 'at']);
const GENERIC = new Set(['co', 'inc', 'ltd', 'llc', 'pvt', 'private', 'limited', 'company', 'group', 'studio', 'labs', 'the', 'and']);
const ENTITY_FIXED = new Set(SECTIONS.entities);

class Exit extends Error { constructor(code, msg) { super(msg); this.code = code; } }
const die = (code, msg) => { throw new Exit(code, msg); };
const say = (s) => process.stdout.write(s + '\n');
const warn = (s) => process.stderr.write(s + '\n');

// ---- homes and config --------------------------------------------------------------------------------------------
const K = E.KAITO_HOME || path.join(os.homedir(), '.kaito');
function config() {
  try { const c = JSON.parse(fs.readFileSync(path.join(K, 'config.json'), 'utf8')); return c && typeof c === 'object' ? c : {}; }
  catch { return {}; }
}
const CFG = config();
function home(p) { return p === '~' ? os.homedir() : p.startsWith('~/') ? path.join(os.homedir(), p.slice(2)) : p; }
const M = typeof CFG.memory?.path === 'string' && CFG.memory.path ? home(CFG.memory.path) : path.join(K, 'memory');
const H = path.join(M, 'handoff');
const FP = path.join(K, 'pillars.json');
const fileOf = (n) => path.join(H, `${n}.md`);
const marker = (n) => `<!-- kaito-pillar: ${n} v${LAYOUT} -->`;
const MARK = /^<!--\s*kaito-pillar:\s*(\S+)\s+v(\d+)\s*-->\s*$/;
const read = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch (e) { if (e.code === 'ENOENT') return null; throw e; } };

// ---- the memory lock (same files and rules as kaito-memory-lock.sh) ----------------------------------------------
const LOCK = path.join(M, '.lock');
let token = '';
const sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
const lockHost = () => E.KAITO_LOCK_HOST || os.hostname().replace(/ /g, '-');
const ownerLine = (d) => { try { return fs.readFileSync(path.join(d, 'owner'), 'utf8').split('\n')[0]; } catch { return ''; } };
const writable = (d) => { try { fs.accessSync(d, fs.constants.W_OK); return true; } catch { return false; } };
function alive(pid) { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } }
function stale(d) {
  const [pid = '', host = '', at = ''] = ownerLine(d).split(' ');
  const max = +(E.KAITO_LOCK_STALE || 300);
  const p = /^\d+$/.test(pid) ? +pid : 0;
  if (p && host && host === lockHost()) return alive(p) ? null : `pid ${p} on ${host} has exited`;
  if (!/^\d+$/.test(at)) {
    const old = (f) => { try { return (Date.now() - fs.statSync(f).mtimeMs) / 1000 > Math.ceil(max / 60) * 60; } catch { return false; } };
    return old(d) || old(path.join(d, 'owner')) ? `pid ${pid || 'unknown'}, older than ${max}s` : null;
  }
  const ageS = Math.floor(Date.now() / 1000) - +at;
  return ageS > max ? `pid ${pid || 'unknown'} on ${host || 'an unknown host'}, ${ageS}s old` : null;
}
function lock() {
  try { fs.mkdirSync(H, { recursive: true }); } catch { die(73, RO); }
  if (!writable(M) || !writable(H)) die(73, RO);
  for (let wait = 0; ;) {
    try { fs.mkdirSync(LOCK); break; } catch (e) { if (e.code !== 'EEXIST') die(73, RO); }
    const seen = ownerLine(LOCK), why = stale(LOCK);
    if (why) {
      const g = `${LOCK}.stale.${process.pid}`;
      try {
        fs.renameSync(LOCK, g);
        if (ownerLine(g) === seen) { fs.rmSync(g, { recursive: true, force: true }); warn(`kaito-mem: removed a stale memory lock (${why})`); }
        else if (fs.existsSync(LOCK)) fs.rmSync(g, { recursive: true, force: true });
        else { try { fs.renameSync(g, LOCK); } catch { fs.rmSync(g, { recursive: true, force: true }); } }
        continue;
      } catch { /* someone else moved it: try again */ }
    }
    if (++wait >= 21) die(74, 'kaito-mem: memory is busy; nothing was saved');
    sleep(100);
  }
  token = `${process.pid}-${Math.floor(Date.now() / 1000)}-${crypto.randomBytes(6).toString('hex')}`;
  try { fs.writeFileSync(path.join(LOCK, 'owner'), `${process.pid} ${lockHost()} ${Math.floor(Date.now() / 1000)} ${token}\n`); }
  catch { try { fs.rmSync(LOCK, { recursive: true, force: true }); } catch {} token = ''; die(1, 'kaito-mem: could not take the memory lock'); }
  process.on('exit', unlock);
}
const held = () => !!token && ownerLine(LOCK).split(' ').pop() === token;
function unlock() {
  if (!held()) return;
  try { fs.rmSync(path.join(LOCK, 'owner')); fs.rmdirSync(LOCK); } catch {}
  token = '';
}
const RO = 'kaito-mem: memory is read-only here; to allow Codex writes run setup and answer yes to codexwrite';
// put: write through a temp file and rename it, only while the lock is still ours.
function put(file, text) {
  const tmp = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, text);
  if (!held()) { fs.rmSync(tmp, { force: true }); die(74, 'kaito-mem: memory is busy; nothing was saved'); }
  fs.renameSync(tmp, file);
}
function mirror(names) {  // best effort, like mirror() in kaito-mem.sh: a real failure is shown, a skip is not
  const ob = path.join(HERE, 'kaito-obsidian.sh');
  if (!fs.existsSync(ob)) return;
  for (const n of names) {
    const r = spawnSync('sh', [ob, 'push', `handoff/${n}.md`], { encoding: 'utf8' });
    const o = (r.stdout || '').trim();
    if (o && !/skipped:/.test(o)) warn(o);  // a skip (disabled, no api_url, a note it does not mirror) is quiet
  }
}

// ---- the secret and code gates (the patterns of nosecret and nokey in kaito-mem.sh) ------------------------------
function gate(text) {
  const t = String(text);
  if (/((api[_ -]?key|token|passw(or)?d|secret)\s*(:|=|is\s)|bearer\s+[a-z0-9._+/=-]{12,})/i.test(t) ||
      /(sk-[A-Za-z0-9_-]{16,}|glpat-[A-Za-z0-9_-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN|eyJ[A-Za-z0-9_-]{10,}\.)/.test(t) ||
      (t.match(/[A-Za-z0-9_+=-]{32,}/g) || []).some((r) => /[0-9]/.test(r) && /[A-Za-z]/.test(r)))
    die(2, 'kaito-mem: refusing to store what looks like a secret');
  if (/^\s*(```|~~~)/m.test(t)) die(2, 'kaito-mem: refusing a code block; pillars hold prose, keep code in the repo');
}

// ---- parse and print a pillar ------------------------------------------------------------------------------------
// { pre: lines before the first H2, sections: [{ heading, body: lines }], mark: { name, v } | null }
function parse(text) {
  const lines = text.replace(/\r/g, '').split('\n');
  while (lines.length && lines[lines.length - 1].trim() === '') lines.pop();
  let mark = null;
  if (lines.length) {
    const m = lines[lines.length - 1].match(MARK);
    if (m) { mark = { name: m[1], v: +m[2] }; lines.pop(); while (lines.length && lines[lines.length - 1].trim() === '') lines.pop(); }
  }
  const doc = { pre: [], sections: [], mark };
  let cur = null, fence = false;
  for (const l of lines) {
    if (/^\s*(```|~~~)/.test(l)) fence = !fence;
    const h = !fence && l.match(/^##\s+(.+?)\s*#*\s*$/);
    if (h) { cur = { heading: h[1], body: [] }; doc.sections.push(cur); continue; }
    (cur ? cur.body : doc.pre).push(l);
  }
  return doc;
}
function print(doc, name) {
  const out = [...doc.pre];
  for (const s of doc.sections) {
    while (out.length && out[out.length - 1].trim() === '') out.pop();
    if (out.length) out.push('');
    out.push(`## ${s.heading}`, ...s.body);
  }
  while (out.length && out[out.length - 1].trim() === '') out.pop();
  if (out.length) out.push('');
  out.push(doc.mark && doc.mark.v > LAYOUT ? `<!-- kaito-pillar: ${name} v${doc.mark.v} -->` : marker(name));
  return out.join('\n') + '\n';
}
const isHint = (l) => /^_[^_].*_\s*$/.test(l.trim()) || /^\*[^*\s].*\*\s*$/.test(l.trim());
const keyOf = (h) => h.trim().toLowerCase();
const findSection = (doc, h) => doc.sections.find((s) => keyOf(s.heading) === keyOf(h));
// items: a bullet with its indented lines, or a paragraph. The hint (the first non-blank line, in italics) is not one.
function items(body) {
  const out = []; let cur = null, gap = false, first = true, fence = false;
  for (const l of body) {
    if (!fence && l.trim() === '') { gap = true; cur = cur && cur.para ? null : cur; continue; }
    if (first && isHint(l)) { first = false; gap = false; continue; }
    first = false;
    const opens = /^\s*(```|~~~)/.test(l);
    const bullet = !fence && /^ {0,1}([-*+]|\d+\.)\s/.test(l);
    const cont = fence || (cur && (/^\s{2,}\S/.test(l) || (!bullet && !gap && cur)));
    if (opens) fence = !fence;
    if (cont && cur) { cur.lines.push(l); gap = false; continue; }
    cur = { lines: [l], gap: gap && out.length > 0, para: !bullet };
    out.push(cur); gap = false;
  }
  for (const it of out) {
    it.inferred = it.lines.some((l) => /\(inferred\)\s*$/.test(l));
    const b = it.lines[0].match(/^\s*(?:(?:[-*+]|\d+\.)\s+)?\*\*([^*]+?)\*\*/);
    it.label = b ? b[1].replace(/[:.]\s*$/, '').trim() : '';
  }
  return out;
}
const isEmpty = (s) => items(s.body).length === 0;
const render = (its) => its.map((it, i) => (it.gap && i ? '\n' : '') + it.lines.join('\n')).join('\n');
const contentLines = (doc) => doc.sections.flatMap((s) => s.body.map((l, i) => ({ s, i, l })))
  .filter(({ l }) => l.trim() && !isHint(l));

// ---- templates ---------------------------------------------------------------------------------------------------
function template(name) {
  const t = read(path.join(TEMPLATES, `${name}.md`));
  if (t == null) die(1, `kaito-mem: the pillar template is missing: references/pillars/${name}.md`);
  return t;
}
function hintOf(name, heading) {
  const s = findSection(parse(template(name)), heading);
  return s ? s.body.find((l) => l.trim()) || '' : '';
}

// ---- fingerprint and status --------------------------------------------------------------------------------------
function loadFp() {
  try { const j = JSON.parse(fs.readFileSync(FP, 'utf8')); return j && j.layout === LAYOUT && j.files ? j : { layout: LAYOUT, files: {} }; }
  catch { return { layout: LAYOUT, files: {} }; }
}
function current(file, name) {
  const t = read(file); if (t == null) return false;
  const m = parse(t).mark;
  return !!m && m.name === name && m.v >= LAYOUT;
}
function saveFp(fp) {
  if (!fs.existsSync(K)) return;
  try { const tmp = `${FP}.${process.pid}.tmp`; fs.writeFileSync(tmp, JSON.stringify(fp) + '\n'); fs.renameSync(tmp, FP); } catch {}
}
// scan: { missing, outdated } using the fingerprint; a file whose size and mtime match is not read.
function scan(refresh) {
  const fp = loadFp(); const next = { layout: LAYOUT, files: {} };
  const missing = [], outdated = []; let changed = !!refresh;
  for (const n of NAMES) {
    let st; try { st = fs.statSync(fileOf(n)); } catch { missing.push(n); if (fp.files[n]) changed = true; continue; }
    const old = fp.files[n];
    let ok;
    if (!refresh && old && old.size === st.size && old.mtimeMs === st.mtimeMs) ok = !!old.ok;
    else { ok = current(fileOf(n), n); changed = true; }
    next.files[n] = { size: st.size, mtimeMs: st.mtimeMs, ok };
    if (!ok) outdated.push(n);
  }
  if (changed) saveFp(next);
  return { missing, outdated };
}
function status() {
  const { missing, outdated } = scan(false);
  if (missing.length === NAMES.length) return say('pillars: new');
  const parts = [];
  if (missing.length) parts.push(`missing=${missing.join(',')}`);
  if (outdated.length) parts.push(`outdated=${outdated.join(',')}`);
  if (parts.length) say(`pillars: ${parts.join(' ')}`);
}

// ---- init, migrate, gaps -----------------------------------------------------------------------------------------
function sources() {
  const out = [];
  const add = (p) => { try { if (fs.statSync(p)) out.push(p); } catch {} };
  add(path.join(M, 'global.md'));
  try { for (const f of fs.readdirSync(path.join(M, 'projects')).sort()) if (f.endsWith('.md')) add(path.join(M, 'projects', f)); } catch {}
  add(path.join(M, 'MEMORY.md'));
  add(path.join(os.homedir(), '.claude', 'CLAUDE.md'));
  add(path.join(E.CODEX_HOME || path.join(os.homedir(), '.codex'), 'AGENTS.md'));
  for (const f of ['CLAUDE.md', 'AGENTS.md', 'README.md']) add(path.join(process.cwd(), f));
  if (CFG.obsidian?.enabled === true && typeof CFG.obsidian.vault_root === 'string' && CFG.obsidian.vault_root) add(home(CFG.obsidian.vault_root));
  return [...new Set(out)];
}
function gapList() {
  const empty = [], inferred = [];
  for (const n of NAMES) {
    const t = read(fileOf(n)); if (t == null) continue;
    const doc = parse(t);
    for (const h of SECTIONS[n]) if (!findSection(doc, h)) empty.push(`${n}#${h}`);
    for (const s of doc.sections) {
      if (isEmpty(s)) empty.push(`${n}#${s.heading}`);
      for (const it of items(s.body)) for (const l of it.lines) if (/\(inferred\)\s*$/.test(l)) inferred.push(`${n}#${s.heading}: ${l.trim()}`);
    }
  }
  return { empty, inferred };
}
function ensure(name) {  // call under the lock: create a missing pillar from its template
  if (fs.existsSync(fileOf(name))) return false;
  put(fileOf(name), template(name)); return true;
}
function init() {
  lock();
  const made = NAMES.filter((n) => ensure(n));
  unlock(); scan(true); if (made.length) mirror(made);
  say(`created: ${made.length ? made.join(',') : 'none'}`);
  say('sources:'); for (const s of sources()) say(`- ${s}`);
  const g = gapList();
  say('gaps:'); for (const x of g.empty) say(`- ${x}`);
}
function migrateDoc(name, text) {
  const doc = parse(text), tpl = parse(template(name));
  if (!doc.pre.some((l) => /^#\s/.test(l))) doc.pre = [...tpl.pre, ...(doc.pre.some((l) => l.trim()) ? ['', ...doc.pre] : [])];
  const want = SECTIONS[name];
  for (let w = 0; w < want.length; w++) {
    if (findSection(doc, want[w])) continue;
    const add = { heading: want[w], body: [...(findSection(tpl, want[w])?.body || [hintOf(name, want[w]), ''])] };
    // after the nearest earlier known section; else before the nearest later one; else at the end
    let at = -1;
    for (let p = w - 1; p >= 0 && at < 0; p--) { const i = doc.sections.findIndex((s) => keyOf(s.heading) === keyOf(want[p])); if (i >= 0) at = i + 1; }
    if (at >= 0 && name === 'entities') while (at < doc.sections.length && !ENTITY_FIXED.has(doc.sections[at].heading)) at++;
    if (name === 'entities' && w === 0) at = 0;  // Ownership opens the file, before the entities
    if (at < 0) for (let p = w + 1; p < want.length && at < 0; p++) { const i = doc.sections.findIndex((s) => keyOf(s.heading) === keyOf(want[p])); if (i >= 0) at = i; }
    if (at < 0) at = doc.sections.length;
    doc.sections.splice(at, 0, add);
  }
  if (!doc.mark || doc.mark.v < LAYOUT || doc.mark.name !== name) doc.mark = { name, v: LAYOUT };
  return print(doc, name);
}
function migrate() {
  lock();
  const done = [];
  for (const n of NAMES) {
    const t = read(fileOf(n)); if (t == null || current(fileOf(n), n)) continue;
    const next = migrateDoc(n, t);
    if (next !== t) { put(fileOf(n), next); done.push(n); }
  }
  unlock(); scan(true); if (done.length) mirror(done);
  say(`migrated: ${done.length ? done.join(',') : 'none'}`);
}
function gaps() {
  const g = gapList();
  if (!g.empty.length && !g.inferred.length) return say('gaps: none');
  for (const x of g.empty) say(`empty: ${x}`);
  for (const x of g.inferred) say(`inferred: ${x}`);
}

// ---- set, rm, confirm, state -------------------------------------------------------------------------------------
function pillarArg(p) { if (!NAMES.includes(p)) die(2, `kaito-mem: no such pillar: ${p} (one of ${NAMES.join(', ')})`); return p; }
const oneLine = (s) => String(s).replace(/[\r\n]+/g, ' ').replace(/\s+$/, '');
const sameText = (a, b) => a.replace(/\s*\(inferred\)\s*$/, '').replace(/^\s*[-*+]\s+/, '').trim().toLowerCase() ===
  b.replace(/\s*\(inferred\)\s*$/, '').replace(/^\s*[-*+]\s+/, '').trim().toLowerCase();
// lineMatches: the lines that hold the match; when the match is the whole of one or more lines, those lines only.
function lineMatches(doc, match, onlyInferred) {
  const q = match.toLowerCase();
  const hits = contentLines(doc).filter(({ l }) => l.toLowerCase().includes(q) && (!onlyInferred || /\(inferred\)\s*$/.test(l)));
  const whole = hits.filter(({ l }) => sameText(l, match));
  return whole.length ? whole : hits;
}
function edit(name, fn) {
  lock();
  ensure(name);
  const before = read(fileOf(name));
  const doc = parse(before);
  const msg = fn(doc);
  const next = print(doc, name);
  if (name === 'state' && Buffer.byteLength(next) > STATE_MAX) die(2, `kaito-mem: state.md would be ${Buffer.byteLength(next)} bytes; keep it under ${STATE_MAX}`);
  if (next !== before) put(fileOf(name), next);
  unlock(); scan(true); if (next !== before) mirror([name]);
  say(msg);
}
function set(a) {
  const [name, heading, raw] = a.pos;
  if (!name || !heading || raw == null || a.pos.length !== 3) die(2, 'usage: kaito-mem.sh pillars set <pillar> "<section>" "<line>" [--inferred] [--replace "<match>"]');
  pillarArg(name);
  let text = oneLine(raw).replace(/\s*\(inferred\)\s*$/, '').trim();
  if (!text) die(2, 'kaito-mem: the line is empty');
  gate(text); if (/`{3}|~{3}/.test(text)) die(2, 'kaito-mem: refusing a code block; pillars hold prose, keep code in the repo');
  gate(heading);
  if (/<!--/.test(text)) die(2, 'kaito-mem: pillar lines hold plain prose, no comments or metadata');
  if (!/^([-*+]\s|\d+\.\s|\*\*|\|)/.test(text)) text = `- ${text}`;
  if (a.inferred) text += ' (inferred)';
  edit(name, (doc) => {
    if (a.replace != null) {
      const hits = lineMatches(doc, a.replace, false);
      if (!hits.length) die(4, `kaito-mem: no line in ${name}.md matches: ${a.replace}`);
      if (hits.length > 1) die(2, `kaito-mem: ${hits.length} lines in ${name}.md match; use a longer match:\n${hits.map((h) => '  ' + h.l.trim()).join('\n')}`);
      hits[0].s.body[hits[0].i] = text;
      return `replaced: ${name}#${hits[0].s.heading}`;
    }
    let s = findSection(doc, heading);
    if (!s) {
      if (name !== 'entities') die(2, `kaito-mem: ${name}.md has no section "${heading}" (${doc.sections.map((x) => x.heading).join(', ')})`);
      // a new entity: its own H2, before the fixed sections that close the file
      s = { heading: oneLine(heading).trim(), body: [''] };
      let at = doc.sections.findIndex((x) => ['glossary', 'decision log', 'do not mix', 'unconfirmed or contradictory'].includes(keyOf(x.heading)));
      if (at < 0) at = doc.sections.length;
      doc.sections.splice(at, 0, s);
    }
    const dup = s.body.findIndex((l) => l.trim() && sameText(l, text));
    if (dup >= 0) {
      if (s.body[dup] === text) return `exists: ${name}#${s.heading}`;
      s.body[dup] = text; return `replaced: ${name}#${s.heading}`;
    }
    const hint = s.body.findIndex((l) => l.trim());
    if (hint >= 0 && isHint(s.body[hint]) && isEmpty(s)) s.body.splice(hint, 1);  // a filled section needs no hint
    let last = -1; s.body.forEach((l, i) => { if (l.trim()) last = i; });
    s.body.splice(last + 1, 0, text);
    if (s.body[s.body.length - 1].trim() !== '') s.body.push('');
    return `set: ${name}#${s.heading}`;
  });
}
function rm(a) {
  const [name, match] = a.pos;
  if (!name || !match || a.pos.length !== 2) die(2, 'usage: kaito-mem.sh pillars rm <pillar> "<match>"');
  pillarArg(name);
  if (!fs.existsSync(fileOf(name))) die(4, `kaito-mem: ${name}.md does not exist yet`);
  edit(name, (doc) => {
    const hits = lineMatches(doc, match, false);
    if (!hits.length) die(4, `kaito-mem: no line in ${name}.md matches: ${match}`);
    if (hits.length > 1) die(2, `kaito-mem: ${hits.length} lines in ${name}.md match; use a longer match:\n${hits.map((h) => '  ' + h.l.trim()).join('\n')}`);
    hits[0].s.body.splice(hits[0].i, 1);
    if (isEmpty(hits[0].s)) {  // an emptied section gets its hint back
      const h = hintOf(name, hits[0].s.heading);
      const b = hits[0].s.body.filter((l) => l.trim());
      if (h && !b.length) hits[0].s.body = [h, ''];
    }
    return `removed: ${name}#${hits[0].s.heading}`;
  });
}
function confirm(a) {
  const [name, match] = a.pos;
  if (!name || a.pos.length > 2) die(2, 'usage: kaito-mem.sh pillars confirm <pillar> ["<match>"|--all]');
  pillarArg(name);
  const t = read(fileOf(name)); if (t == null) die(4, `kaito-mem: ${name}.md does not exist yet`);
  if (!match && !a.all) {  // no match: list what could be confirmed
    const hits = lineMatches(parse(t), '', true);
    if (!hits.length) return say(`inferred: none in ${name}.md`);
    for (const h of hits) say(`inferred: ${name}#${h.s.heading}: ${h.l.trim()}`);
    return;
  }
  edit(name, (doc) => {
    const hits = lineMatches(doc, match || '', true);
    if (!hits.length) die(4, `kaito-mem: no inferred line in ${name}.md matches${match ? ': ' + match : ''}`);
    if (hits.length > 1 && !a.all) die(2, `kaito-mem: ${hits.length} inferred lines match; use a longer match or --all`);
    for (const h of hits) h.s.body[h.i] = h.l.replace(/\s*\(inferred\)\s*$/, '');
    return `confirmed: ${hits.length} in ${name}.md`;
  });
}
function state(a) {
  if (!a.file || a.pos.length) die(2, 'usage: kaito-mem.sh pillars state --file <path>');
  let body;
  try { body = fs.readFileSync(a.file, 'utf8'); } catch { die(2, `kaito-mem: cannot read ${a.file}`); }
  gate(body);
  if (/<!--/.test(body)) die(2, 'kaito-mem: state.md holds plain prose, no comments or metadata');
  const lines = body.replace(/\r/g, '').split('\n');
  while (lines.length && !lines[0].trim()) lines.shift();
  if (lines.length && /^#\s/.test(lines[0])) lines.shift();  // the H1 stays the file's own
  const nb = parse(lines.join('\n'));
  if (!nb.sections.length) die(2, 'kaito-mem: the new state needs its ## sections (Priorities, In flight, Waiting on the user, Scheduled automations)');
  edit('state', (doc) => {
    doc.sections = nb.sections;
    return 'state: replaced';
  });
}

// ---- section selection for load and export -----------------------------------------------------------------------
const words = (s) => s.toLowerCase().split(/[^a-z0-9@]+/).filter(Boolean);
function taskOf(text) { const w = words(text || ''); return { w, set: new Set(w), str: ` ${w.join(' ')} ` }; }
const hasWord = (task, k) => task.set.has(k) || (k.length >= 4 && task.w.some((x) => x.startsWith(k)));
const hasPhrase = (task, p) => { const w = words(p); return w.length > 0 && task.str.includes(` ${w.join(' ')} `); };
function headingHit(task, h) {
  if (hasPhrase(task, h)) return true;
  if (words(h).some((x) => x.length >= 4 && !STOP.has(x) && hasWord(task, x))) return true;
  return (KEYS[h] || []).some((k) => hasWord(task, k));
}
function labelHit(task, label) {
  if (!label) return false;
  if (hasPhrase(task, label)) return true;
  return words(label).filter((x) => !STOP.has(x)).some((x) => task.set.has(x) || (x.length >= 4 && hasWord(task, x)) || (SYN[x] || []).some((y) => task.set.has(y)));
}
function entityNames(h) {
  const base = h.replace(/\s*\(.*?\)\s*/g, ' ').trim();
  const names = [base, words(base).filter((x) => !GENERIC.has(x)).join(' ')];
  for (const m of h.matchAll(/\(([^)]+)\)/g)) names.push(...m[1].split(/[,/]/).map((x) => x.trim()).filter(Boolean));
  return names;
}
function entityHit(task, h) {
  return entityNames(h).some((n) => hasPhrase(task, n) || words(n).some((x) => x.length >= 4 && !GENERIC.has(x) && task.set.has(x)));
}
function budget(override) {
  const c = { ...CEIL }; const b = CFG.pillars?.budget;
  if (typeof b === 'number' && b > 0) c.total = b;
  else if (b && typeof b === 'object') for (const k of Object.keys(c)) if (Number.isFinite(b[k]) && b[k] > 0) c[k] = b[k];
  if (override != null) { if (!/^\d+$/.test(String(override)) || +override <= 0) die(2, 'kaito-mem: --budget needs a byte count'); c.total = +override; }
  return c;
}
function block(title, parts) {  // parts: [{ heading, its }]
  const out = [title];
  for (const p of parts) if (p.its.length) out.push('', `## ${p.heading}`, render(p.its));
  return out.join('\n');
}
const bytes = (s) => Buffer.byteLength(s);
// select: the text one pillar contributes, within its ceiling, and the sections it used. only: 'core' takes the core
// sections alone, 'rest' takes every other section. printed: with 'rest', the text the session hook already showed;
// a core item the hook cut at its byte limit is not in it, so it loads here and no rule is lost between the two.
function select(name, task, ceil, only, printed) {
  const t = read(fileOf(name)); if (t == null) return null;
  const doc = parse(t);
  const title = doc.pre.find((l) => /^#\s/.test(l)) || `# ${name}`;
  const core = new Set((CORE[name] || []).map(keyOf));
  const shown = only === 'rest' && printed != null ? new Set(printed.split('\n')) : null;
  const all = doc.sections.map((s) => ({ heading: s.heading, its: items(s.body) }))
    .map((p) => (shown && core.has(keyOf(p.heading)) ? { ...p, its: p.its.filter((it) => !it.lines.every((l) => shown.has(l))) } : p))
    .filter((p) => p.its.length && (!only || (shown && core.has(keyOf(p.heading))) || core.has(keyOf(p.heading)) === (only === 'core')));
  if (!all.length) return null;
  const done = (parts) => { const text = block(title, parts); return { text, sections: parts.filter((p) => p.its.length).map((p) => `${name}#${p.heading}`) }; };
  const whole = done(all);
  if (bytes(whole.text) <= ceil) return whole;
  const ents = name === 'entities' ? all.filter((p) => !ENTITY_FIXED.has(p.heading) && entityHit(task, p.heading)) : [];
  const entNames = ents.flatMap((p) => entityNames(p.heading));
  const parts = [];
  for (const p of all) {
    const k = keyOf(p.heading);
    const entity = name === 'entities' && !ENTITY_FIXED.has(p.heading);
    if (core.has(k)) { parts.push({ ...p, core: true }); continue; }
    if (entity) { if (ents.includes(p)) parts.push({ ...p, core: false }); continue; }
    if (headingHit(task, p.heading)) { parts.push({ ...p, core: false }); continue; }
    // one item alone: its bold label names something in the task, or it mentions a named entity
    const its = p.its.filter((it) => labelHit(task, it.label) || entNames.some((n) => hasPhrase(taskOf(it.lines.join(' ')), n)));
    if (its.length) parts.push({ heading: p.heading, its, core: false });
  }
  const size = () => bytes(block(title, parts));
  // trim: inferred lines first (matched sections, then core)
  for (const want of [false, true]) {
    for (let i = parts.length - 1; i >= 0 && size() > ceil; i--) {
      if (parts[i].core !== want) continue;
      for (let j = parts[i].its.length - 1; j >= 0 && size() > ceil; j--) if (parts[i].its[j].inferred) parts[i].its = parts[i].its.filter((_, x) => x !== j);
    }
  }
  // then cut items from the end: matched sections first, last section first, then core sections the same way
  for (const want of [false, true]) {
    for (let i = parts.length - 1; i >= 0 && size() > ceil; i--) {
      if (parts[i].core !== want) continue;
      while (parts[i].its.length && size() > ceil) parts[i].its = parts[i].its.slice(0, -1);
    }
  }
  if (!parts.some((p) => p.its.length) || size() > ceil) return null;
  return done(parts);
}
function skillPillars(name) {
  if (!name || !/^[a-z0-9][a-z0-9._-]*$/i.test(name)) return [];
  for (const root of [path.join(K, 'store'), REPO]) {
    const cands = [path.join(root, name, 'SKILL.md')];
    try { for (const d of fs.readdirSync(root, { withFileTypes: true })) if (d.isDirectory() && !d.name.startsWith('.')) cands.push(path.join(root, d.name, name, 'SKILL.md')); } catch {}
    for (const f of cands) {
      const t = read(f); if (t == null) continue;
      const fm = t.replace(/\r/g, '').match(/^---\n([\s\S]*?)\n---/);
      if (!fm) return [];
      const l = fm[1].split('\n').find((x) => /^pillars:\s*/.test(x));
      if (!l) return [];
      return l.replace(/^pillars:\s*/, '').replace(/^\[|\]\s*$/g, '').split(',').map((x) => x.trim().replace(/^['"]|['"]$/g, '')).filter((x) => OPTIONAL.includes(x));
    }
  }
  return [];
}
function wanted(a) {
  const extra = (a.pillars || '').split(',').map((x) => x.trim()).filter(Boolean);
  for (const x of extra) if (![...BASE, ...OPTIONAL].includes(x)) die(2, `kaito-mem: --pillars takes ${[...BASE, ...OPTIONAL].join(', ')}; not ${x}`);
  const set = new Set([...BASE, ...skillPillars(a.skill), ...extra]);
  return [...BASE, ...OPTIONAL].filter((n) => set.has(n));
}
// coreOf: the core sections of one pillar, within the session hook's ceiling. null when they hold only hint lines.
function coreOf(name, override) {
  const c = budget();
  return select(name, taskOf(''), override == null ? Math.min(c.hook, c.total) : budget(override).total, 'core');
}
function gather(a, afterHook) {
  const c = budget(a.budget), task = taskOf(a.task);
  const hook = afterHook ? coreOf('preferences')?.text || '' : null;
  if (afterHook) {  // the hook already printed these bytes, so the task's ceilings shrink by them
    const used = bytes(hook);
    // The core rules the hook cut get their own room on top of the pillar's ceiling: a standing rule is never
    // dropped to make space for an optional section. The total ceiling still holds.
    const cut = Math.max(0, bytes(select('preferences', task, Infinity, 'core')?.text || '') - used);
    c.preferences += cut - used;
    if (a.budget == null) c.total -= used;  // an explicit --budget is for this output alone
  }
  let left = c.total; const blocks = [], sections = [];
  for (const n of wanted(a)) {
    const r = select(n, task, Math.min(c[n], left), afterHook && n === 'preferences' ? 'rest' : '', hook);
    if (!r) continue;
    blocks.push(r.text); sections.push(...r.sections);
    left -= bytes(r.text) + (blocks.length > 1 ? 2 : 0);
  }
  const text = blocks.join('\n\n');
  return { text, sections, bytes: bytes(text) };
}
function load(a) {
  if (a.core != null) {
    if (!CORE[a.core]) die(2, `kaito-mem: --core takes one of ${Object.keys(CORE).join(', ')}; not ${a.core}`);
    const r = coreOf(a.core, a.budget);
    if (r) say(r.text);
    return;
  }
  const g = gather(a, a.afterHook);
  if (g.text) say(g.text);
  say(`loaded: ${g.sections.length ? g.sections.join(',') : 'none'} bytes=${g.bytes}`);
  const td = path.join(K, 'telemetry');
  try {
    if (fs.statSync(td).isDirectory()) {
      const sid = /^[A-Za-z0-9._-]+$/.test(a.session || '') ? a.session : '';
      fs.appendFileSync(path.join(td, 'routes.jsonl'), JSON.stringify({ t: 'pillars', ts: new Date().toISOString(), sid, skill: a.skill || '', sections: g.sections, bytes: g.bytes, ...(a.afterHook ? { after_hook: true } : {}) }) + '\n');
    }
  } catch {}
}
const EXPORT_HEAD = `# My working context

How to use this: these are my notes about who I am, how I like work done, what is open now and the businesses I run. Read them before you answer and follow them. Treat a line that ends in "(inferred)" as a guess, not a fact. What I say in this chat wins over these notes.`;
const EXPORT_TAIL = `# Where a new fact goes

Do not keep a new fact only in this chat. When we finish, hand me back each new or changed fact as one exact line, with the file and section it goes in:

- founder.md: who I am, my accounts, people and tools.
- preferences.md: a rule or correction about how I want work done.
- state.md: a change in what is open, waiting or scheduled (this file is rewritten whole).
- entities.md: a business, client or product, or a decision about one.
- voice.md: how I write, by channel.
- prompt-log.md: a recurring ask or a way I phrase things.

Never include a password, key or token. Mark a guess with "(inferred)".`;
function exportCmd(a) {
  const g = gather(a);
  const text = [EXPORT_HEAD, g.text || '(No pillar files yet.)', EXPORT_TAIL].join('\n\n') + '\n';
  if (!a.out) return process.stdout.write(text);
  const out = path.resolve(a.out), tmp = `${out}.${process.pid}.tmp`;
  try { fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(tmp, text); fs.renameSync(tmp, out); }
  catch { try { fs.rmSync(tmp, { force: true }); } catch {} die(1, `kaito-mem: could not write ${out}`); }
  say(`exported: ${out} bytes=${bytes(text)}`);
}

// ---- arguments ---------------------------------------------------------------------------------------------------
function args(argv) {
  const a = { pos: [] };
  const val = { '--skill': 'skill', '--pillars': 'pillars', '--task': 'task', '--session': 'session', '--budget': 'budget', '--core': 'core', '--out': 'out', '--file': 'file', '--replace': 'replace' };
  for (let i = 0; i < argv.length; i++) {
    const x = argv[i];
    if (val[x]) { if (i + 1 >= argv.length) die(2, `kaito-mem: ${x} needs a value`); a[val[x]] = argv[++i]; }
    else if (x === '--inferred') a.inferred = true;
    else if (x === '--all') a.all = true;
    else if (x === '--hook') a.hook = true;
    else if (x === '--after-hook') a.afterHook = true;
    else if (x.startsWith('--')) die(2, `kaito-mem: unknown option ${x}`);
    else a.pos.push(x);
  }
  return a;
}
const USAGE = 'usage: kaito-mem.sh pillars status [--hook] | init | migrate | gaps | set <pillar> "<section>" "<line>" [--inferred] [--replace "<match>"] | rm <pillar> "<match>" | confirm <pillar> ["<match>"|--all] | state --file <path> | load [--skill <name>] [--pillars <csv>] [--task "<text>"] [--session <id>] [--budget <bytes>] [--after-hook] | load --core <pillar> [--budget <bytes>] | export [--task "<text>"] [--pillars <csv>] [--out <file>]';

try {
  const [cmd, ...rest] = process.argv.slice(2);
  const a = args(rest);
  switch (cmd) {
    case 'status': try { status(); } catch {} break;  // status never fails the hook
    case 'init': init(); break;
    case 'migrate': migrate(); break;
    case 'gaps': gaps(); break;
    case 'set': set(a); break;
    case 'rm': rm(a); break;
    case 'confirm': confirm(a); break;
    case 'state': state(a); break;
    case 'load': load(a); break;
    case 'export': exportCmd(a); break;
    default: die(2, USAGE);
  }
} catch (e) {
  if (e instanceof Exit) { if (e.message) warn(e.message); unlock(); process.exit(e.code); }
  warn(`kaito-mem: ${e.message}`); unlock(); process.exit(1);
}
