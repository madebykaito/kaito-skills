#!/usr/bin/env node
// Memory entries for kaito-mem.sh: parse, rank, print, reconcile, archive and compact. Run it through kaito-mem.sh,
// which finds the project and owner files, holds the memory lock for writes and passes them in KM_* variables.
// Commands: where | skills | scoped skill|path|tool <value> | show | propose | curate | locate <ref> [archive]
//   | put <fact|kind> <project|global|owner> <auto|learn|add|update|confirm|retire> [<ref>] | forget|promote <ref> [<scope>]
//   | vote <ref> +|-|0 | guard <ref> <enforced-by> | archive list|restore <id> | compact [apply] [orphans] [<days>]
//   | ledger close|status|closeout <result>|inbox add|list|drop <n>|clear  (the per-machine closeout state, kaito-ledger.mjs)
// A write never replaces a file here. Each changed file is written to "<file>.<pid>.tmp" beside it and listed in KM_PLAN
// as "mv<TAB>tmp<TAB>file" (archives first); kaito-mem.sh renames them under the lock, so a failed rename keeps the old file.
// Exit codes: 0 ok, 1 failed, 2 usage, 4 no such entry, 3 a memory file could not be read, 65 refused by the write gate.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { Ledger, detect } from './kaito-ledger.mjs';

const E = process.env;
const M = E.KM_M || '';
const TODAY = E.KM_TODAY || '';
const FILES = { owner: E.KM_OF || '', project: E.KM_PF || '', old: E.KM_PO || '', global: M && path.join(M, 'global.md') };
const PARCH = FILES.project && path.join(M, 'projects', '.archive', path.basename(FILES.project));
const ARCH = { owner: FILES.owner && path.join(path.dirname(FILES.owner), '.archive', 'owner.md'), project: PARCH, global: M && path.join(M, '.archive', 'global.md') };
const SHARED = ['project', 'old', 'global'];
const MAXLINE = 300, RULES = 12, LEARN_P = 7, LEARN_G = 3;

class Exit extends Error { constructor(code, msg) { super(msg); this.code = code; } }
const die = (code, msg) => { throw new Exit(code, msg); };
const say = (s) => process.stdout.write(s + '\n');

// norm: the key two texts compare by. Lower case, punctuation and spacing folded; + and # kept, and a dot kept inside
// a word (C++, C#, .NET, Node.js). The same set as the awk norm() in kaito-mem.sh.
const norm = (x) => x.toLowerCase().replace(/[ \t\r!"$-*,/:-@[-`{-~-]+/g, ' ').replace(/\.+ /g, ' ').replace(/\.+$/, '')
  .replace(/ {2,}/g, ' ').trim();
const toks = (t) => new Set(norm(t).split(' ').filter(Boolean));
function overlap(a, b) {
  const A = toks(a), B = toks(b); let both = 0;
  for (const x of A) if (B.has(x)) both++;
  const all = A.size + B.size - both;
  return all ? both / all : 1;
}
const days = (s) => (/^\d{4}-\d{2}-\d{2}$/.test(s) ? Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 864e5 : NaN);
const age = (s) => days(TODAY) - days(s);
const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

// ---- lines and entries -------------------------------------------------------------------------------------------
// Facts "- <date> <text>", learnings "learn: <kind> <seen> <confirmed> <text>" and rules "rule: <text>" may end in
// "<!-- id=... topic=... -->". Keyed lines (tracker:, board:, brief_fp:, ...) are kept as they are.
const KEYED = /^(tracker|tracking|board|brief_fp|local_skill|codegraph):/;
const META = /[ \t]*<!--((?:\s*[a-z][a-z-]*=\S*)+)\s*-->[ \t]*$/;
const ORDER = ['id', 'topic', 'scope', 'seen', 'help', 'harm', 'confirmed', 'src', 'status', 'enforced-by', 'supersedes', 'archived', 'why', 'by'];
const PFX = { fact: 'F', learn: 'L', rule: 'R' };

function parse(raw, doc, n) {
  const line = raw.replace(/\r$/, '');
  const e = { raw: line, doc, src: doc.kind, n, meta: {}, type: 'fact', text: '', date: '', kind: '', seen: 1 };
  if (!line.trim()) { e.type = 'blank'; return e; }
  if (KEYED.test(line)) { e.type = 'key'; e.key = line.slice(0, line.indexOf(':')); return e; }
  let body = line;
  const m = line.match(META);
  if (m) {
    body = line.slice(0, m.index);
    for (const kv of m[1].trim().split(/\s+/)) { const i = kv.indexOf('='); e.meta[kv.slice(0, i)] = kv.slice(i + 1); }
  }
  let r;
  if ((r = body.match(/^learn:[ \t]+([a-z]+)[ \t]+([0-9]+)[ \t]+([0-9-]+)[ \t]+(.*)$/))) Object.assign(e, { type: 'learn', kind: r[1], seen: +r[2], date: r[3], text: r[4] });
  else if ((r = body.match(/^rule:[ \t]*(.*)$/))) Object.assign(e, { type: 'rule', text: r[1] });
  else if ((r = body.match(/^- (\d{4}-\d{2}-\d{2})[ \t]+(.*)$/))) Object.assign(e, { date: r[1], text: r[2] });
  else if ((r = body.match(/^- (.*)$/))) e.text = r[1];
  else e.text = body;
  e.text = e.text.trim();
  if (e.type !== 'learn') e.seen = +e.meta.seen || 1;
  return e;
}
const isEntry = (e) => !e.gone && (e.type === 'fact' || e.type === 'learn' || e.type === 'rule');
const guarded = (e) => e.meta.status === 'guarded';  // a check enforces it now: kept and shown, never loaded
const conf = (e) => (e.type === 'learn' ? e.date : e.meta.confirmed || e.date || '');
const help = (e) => +e.meta.help || 0;
const harm = (e) => +e.meta.harm || 0;
const home = (src) => (src === 'global' ? 'global' : 'project');
const scopes = (e) => (e.meta.scope ? e.meta.scope.split(',') : [home(e.src)]);
const scopeKey = (e) => [...scopes(e)].sort().join(',');
const inDefault = (e) => scopes(e).some((s) => s === 'project' || s === 'global');
const hash = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 6);
const idOf = (e) => e.meta.id || PFX[e.type] + hash(norm(e.text));
const fileName = (src) => (src === 'old' ? 'project' : src);

function fmt(e) {
  const body = e.type === 'learn' ? `learn: ${e.kind} ${e.seen} ${e.date} ${e.text}` : e.type === 'rule' ? `rule: ${e.text}`
    : e.date ? `- ${e.date} ${e.text}` : `- ${e.text}`;
  const m = { ...e.meta };
  if (e.type === 'learn') { delete m.seen; delete m.confirmed; } else if (e.seen > 1) m.seen = String(e.seen); else delete m.seen;
  for (const k of ['help', 'harm']) if (!(+m[k] > 0)) delete m[k];
  if (m.scope === home(e.src)) delete m.scope;
  if (m.confirmed && m.confirmed === e.date) delete m.confirmed;
  for (const k of Object.keys(m)) if (m[k] === '' || m[k] == null) delete m[k];
  const own = PFX[e.type] + hash(norm(e.text));
  if (!Object.keys(m).length || (Object.keys(m).length === 1 && m.id === own)) return body;  // the id the text gives anyway
  m.id = m.id || own;
  const keys = Object.keys(m).sort((a, b) => ((ORDER.indexOf(a) + 1 || 99) - (ORDER.indexOf(b) + 1 || 99)) || cmp(a, b));
  return `${body} <!-- ${keys.map((k) => `${k}=${m[k]}`).join(' ')} -->`;
}

// ---- files ---------------------------------------------------------------------------------------------------------
let STRICT = false;  // writes stop on a file they cannot read; reads skip it
const docs = new Map();
function readText(f) {
  try { return fs.readFileSync(f, 'utf8'); } catch (err) {
    if (err.code !== 'ENOENT' && STRICT) die(3, `kaito-mem: could not read ${f}`);
    return null;
  }
}
function load(kind, arch = false) {
  const f = arch ? ARCH[kind] : FILES[kind];
  if (!f) return null;
  if (docs.has(f)) return docs.get(f);
  const text = readText(f);
  const doc = { f, kind, arch, existed: text !== null, dirty: false, entries: [] };
  const lines = (text || '').split('\n');
  if (lines[lines.length - 1] === '') lines.pop();
  doc.entries = lines.map((l, i) => parse(l, doc, i));
  docs.set(f, doc);
  return doc;
}
const live = (kind) => (load(kind)?.entries || []).filter(isEntry);
const keyed = (kind) => (load(kind)?.entries || []).filter((e) => e.type === 'key');
const touch = (e) => { e.mod = true; e.doc.dirty = true; };

const raws = new Map();  // MEMORY.md and learning.log: plain lines
function rawDoc(f) {
  if (!raws.has(f)) {
    const t = readText(f); const lines = (t || '').split('\n');
    if (lines[lines.length - 1] === '') lines.pop();
    raws.set(f, { f, existed: t !== null, lines: lines.map((l) => l.replace(/\r$/, '')), dirty: false });
  }
  return raws.get(f);
}

const plan = [];
function flush() {
  const out = [];
  const tmps = [];
  try {
    // an archive lands before the file it came from: a crash leaves a copy, never a loss
    const ds = [...docs.values()].filter((d) => d.dirty).sort((a, b) => (b.arch ? 1 : 0) - (a.arch ? 1 : 0));
    const write = (f, lines) => {
      fs.mkdirSync(path.dirname(f), { recursive: true });
      const tmp = `${f}.${process.pid}.tmp`;
      tmps.push(tmp);
      fs.writeFileSync(tmp, lines.length ? lines.join('\n') + '\n' : '');
      out.push(`mv\t${tmp}\t${f}`);
    };
    for (const d of ds) write(d.f, d.entries.filter((e) => !e.gone).map((e) => (e.mod ? fmt(e) : e.raw)));
    for (const r of raws.values()) if (r.dirty) write(r.f, r.lines);
  } catch (err) {
    for (const t of tmps) try { fs.unlinkSync(t); } catch { /* gone already */ }
    die(1, `kaito-mem: could not write a temp file: ${err.message}`);
  }
  out.push(...plan);
  if (E.KM_PLAN) fs.writeFileSync(E.KM_PLAN, out.length ? out.join('\n') + '\n' : '');
}

// ---- finding entries -------------------------------------------------------------------------------------------------
const cleanRef = (r) => r.trim().replace(/^\[(.*)\]$/, '$1');
const looksId = (r) => /^[FLR][0-9a-f]{6}$/.test(r);
function find(ref, kinds, types, arch = false) {
  const r = cleanRef(ref);
  const pool = kinds.flatMap((k) => (load(k, arch)?.entries || []).filter((e) => isEntry(e) && (!types || types.includes(e.type))));
  if (looksId(r)) { const hit = pool.find((e) => idOf(e) === r); if (hit) return hit; }
  const n = norm(r);
  return n ? pool.find((e) => norm(e.text) === n) : undefined;
}
function archive(e, why, by) {
  const a = load(e.src === 'old' ? 'project' : e.src, true);  // the pending path-keyed file archives with the project
  const c = { ...e, doc: a, meta: { ...e.meta, id: idOf(e), archived: TODAY, why }, mod: true, n: a.entries.length };
  if (by) c.meta.by = by;
  a.entries.push(c); a.dirty = true;
  e.gone = true; e.doc.dirty = true;
}
function fresh(doc, type, kind, text, opts = {}) {
  const e = { doc, src: doc.kind, type, kind, text, seen: 1, date: TODAY, meta: {}, mod: true, n: doc.entries.length };
  if (opts.topic) e.meta.topic = opts.topic;
  if (opts.scope) e.meta.scope = opts.scope;
  if (opts.supersedes) e.meta.supersedes = opts.supersedes;
  if (opts.src) e.meta.src = opts.src;
  if (opts.supersedes || opts.topic || (opts.scope && opts.scope !== home(doc.kind)) || opts.src) e.meta.id = idOf(e);
  return e;
}

// ---- the write gate ----------------------------------------------------------------------------------------------
const NOT_TICKETS = /^(UTF|ISO|SHA|RFC|AES|ES|PEP|ECMA|IEC|TLS|SSL|HTTP|MP|EN)-/;
function gate(t) {
  if (t.length < 20) return 'too short (under 20 characters); say what to do and when';
  if (t.length > 300) return 'too long (over 300 characters); keep one lesson in one or two sentences';
  for (const m of t.match(/\b[A-Z]{2,}-[0-9]+\b/g) || []) if (!NOT_TICKETS.test(m)) return `holds a ticket id (${m}); store what stays true, not the ticket`;
  for (const m of t.match(/\b[0-9a-fA-F]{7,}\b/g) || []) if (/[0-9]/.test(m) && /[a-fA-F]/.test(m)) return `holds a commit-like hash (${m})`;
  const st = t.match(/\b(done|completed|merged|wip|currently|today|this session|issued and filed)\b|\bPR #?[0-9]+/i);
  if (st) return `reads like task status ("${st[0]}"); store what stays true`;
  const h = os.homedir();
  if (/(^|[\s"'`(=:])(\/Users\/[^/\s]+|\/home\/[^/\s]+|[A-Za-z]:\\Users\\)/.test(t) || (h.length > 1 && t.includes(h))) return 'holds an absolute home path; use a path inside the repo';
  return '';
}

function opts() {
  const topic = E.KM_TOPIC || '';
  if (topic && !/^[a-z0-9][a-z0-9-]{0,39}$/.test(topic)) die(2, `kaito-mem: --topic must be kebab-case: ${topic}`);
  let scope = '';
  if (E.KM_SCOPE) {
    const parts = [...new Set(E.KM_SCOPE.split(',').map((s) => s.trim()).filter(Boolean))].sort();
    for (const s of parts) if (!/^(project|global|path:[^\s,]+|skill:[A-Za-z0-9._:-]+|tool:[A-Za-z0-9._:-]+)$/.test(s)) die(2, `kaito-mem: --scope takes project, global, path:<glob>, skill:<name> or tool:<name>: ${s}`);
    scope = parts.join(',');
  }
  return { topic, scope, src: E.KM_SRC || '' };
}

// ---- writes ----------------------------------------------------------------------------------------------------------
function logLine(kind) { if (E.KM_LOG) plan.push(`log\t${E.KM_LOG}\t${TODAY} ${E.KM_LS} ${kind}`); }
function done(receipt, kind) {
  if (kind) logLine(kind);
  const pd = [...docs.values()].find((d) => d.kind === 'project' && !d.arch);
  if (pd && pd.dirty && !pd.existed) plan.push('index');
  flush();
  say(receipt);
  return 0;
}
function confirm(e, kind) {
  if (conf(e) === TODAY) return `already_present ${idOf(e)}`;
  e.seen += 1;
  if (e.type === 'learn') e.date = TODAY; else e.meta.confirmed = TODAY;
  touch(e);
  if (kind && e.type === 'learn') logLine(kind);
  return `confirmed ${idOf(e)}`;
}
function update(old, doc, type, kind, text, o) {
  const e = fresh(doc, type, kind, text, { topic: o.topic || old.meta.topic, scope: o.scope || old.meta.scope, supersedes: idOf(old), src: o.src });
  if (old.doc === doc) { const i = doc.entries.indexOf(old); doc.entries.splice(i + 1, 0, e); } else doc.entries.push(e);
  doc.dirty = true;
  archive(old, 'superseded', idOf(e));
  return `updated ${idOf(old)} -> ${idOf(e)}`;
}

// put <fact|kind> <target> <mode> [ref]: note, capture, learn and apply.
function put(what, target, mode, ref) {
  STRICT = true;
  const type = what === 'fact' ? 'fact' : 'learn';
  const kind = type === 'learn' ? what : '';
  const text = (E.KM_TEXT || '').replace(/\s+/g, ' ').trim();
  const o = opts();
  const domain = target === 'owner' ? ['owner'] : SHARED;
  if (mode === 'confirm' || mode === 'retire' || mode === 'update') {
    const e = find(ref, domain);
    if (!e) die(4, `kaito-mem: no entry ${ref}; copy its id from kaito-mem.sh where or show`);
    if (mode === 'retire') { archive(e, 'retired'); return done(`retired ${idOf(e)}`); }
    if (mode === 'confirm') { const r = confirm(e, e.kind); return done(r); }
    if (!E.KM_FORCE) { const why = gate(text); if (why) { say(`rejected: ${why}`); return 65; } }
    const doc = e.doc.kind === 'old' ? load('project') : e.doc;
    const same = find(text, [doc.kind], [e.type]);
    if (same) return done(confirm(same, same.kind));  // a retried update: the new text is already there
    return done(update(e, doc, e.type, e.kind, text, o), e.kind);
  }
  if (!text) die(2, 'kaito-mem: nothing to save');
  if (mode !== 'learn' && !E.KM_FORCE) { const why = gate(text); if (why) { say(`rejected: ${why}`); return 65; } }
  const doc = load(target);
  const own = target === 'project' ? ['project', 'old'] : [target];
  const types = type === 'fact' ? ['fact'] : ['learn', 'rule'];
  const homeScope = o.scope || home(target);
  if (mode === 'learn') {  // an explicit confirmation: the same text again counts every time
    const e = find(text, own, ['learn']);
    if (e) { e.seen += 1; e.date = TODAY; touch(e); return done(`confirmed ${idOf(e)}`, kind); }
  }
  if (mode === 'auto') {
    // the same text anywhere this write may reach confirms it; a project write also reaches global.md
    const reach = target === 'project' ? SHARED : own;
    const same = find(text, own, types) || find(text, reach, types);
    if (same) return done(confirm(same, kind));
    if (E.KM_REPLACES) {
      const old = find(E.KM_REPLACES, target === 'owner' ? ['owner'] : SHARED, types);
      if (!old) die(4, `kaito-mem: --replaces found no entry "${E.KM_REPLACES}"; nothing was saved`);
      return done(update(old, doc, type, kind, text, o), kind);
    }
  }
  if (mode === 'auto' || mode === 'learn') {
    if (o.topic) {
      const t = own.flatMap(live).find((e) => types.includes(e.type) && e.meta.topic === o.topic && scopeKey(e) === homeScope);
      if (t) return done(update(t, doc, type, kind, text, o), kind);
    }
  }
  if (mode === 'auto') {
    const reach = target === 'project' ? SHARED : own;
    let best = null, bs = 0;
    for (const e of reach.flatMap(live)) {
      if (!types.includes(e.type) || scopeKey(e) !== homeScope && !(e.src === 'global' && !e.meta.scope)) continue;
      const s = overlap(text, e.text);
      if (s > bs) { best = e; bs = s; }
    }
    if (best && bs >= 0.8) return done(confirm(best, kind));
  }
  const e = fresh(doc, type, kind, text, o);
  doc.entries.push(e); doc.dirty = true;
  return done(`saved ${idOf(e)}`, kind);
}

function scopeKinds(scope, owner) {
  if (owner) return scope === '' || scope === 'owner' ? ['owner'] : null;
  return { '': SHARED, project: ['project', 'old'], global: ['global'] }[scope] || null;
}
function forget(ref, scope) {
  STRICT = true;
  const kinds = scopeKinds(scope, !!FILES.owner);
  if (!kinds) die(2, 'usage: kaito-mem.sh forget|promote "<id or text>" [global|project] | ... [owner] --owner <id>');
  const e = find(ref, kinds);
  if (!e) die(4, 'kaito-mem: no such entry; copy its id or text from kaito-mem.sh where, show or curate');
  archive(e, 'retired');
  return done(`retired ${idOf(e)}`);
}
function promote(ref, scope) {
  STRICT = true;
  const kinds = scopeKinds(scope, !!FILES.owner);
  if (!kinds) die(2, 'usage: kaito-mem.sh forget|promote "<id or text>" [global|project] | ... [owner] --owner <id>');
  const e = find(ref, kinds, ['learn']);
  if (!e) die(4, 'kaito-mem: no such learning; copy its id or text from kaito-mem.sh curate');
  const old = idOf(e);
  e.type = 'rule';
  if (e.meta.id) e.meta.id = 'R' + e.meta.id.slice(1);
  touch(e);
  return done(`promoted ${old} -> ${idOf(e)}`);
}
function vote(ref, v) {
  STRICT = true;
  if (!['+', '-', '0'].includes(v)) die(2, 'usage: kaito-mem.sh vote <id> +|-|0');
  const e = find(ref, E.KM_DOMAIN === 'owner' ? ['owner'] : SHARED);
  if (!e) die(4, `kaito-mem: no entry ${ref}; copy its id from kaito-mem.sh where or show`);
  if (v === '+') e.meta.help = String(help(e) + 1);
  if (v === '-') e.meta.harm = String(harm(e) + 1);
  if (v !== '0') touch(e);
  done(`voted ${idOf(e)} help=${help(e)} harm=${harm(e)}`);
  quiet(() => ledger().voted(idOf(e)));
  return 0;
}
// guard <ref> <by>: a check, checklist line or hook now enforces this entry. where stops loading it; show lists it.
function guard(ref, by) {
  STRICT = true;
  const v = (by || '').trim().replace(/\s+/g, '_');
  if (!ref || !v || v.length > 120 || v.includes('-->')) die(2, 'usage: kaito-mem.sh guard <id> <enforced-by path or note> (at most 120 characters)');
  const e = find(ref, E.KM_DOMAIN === 'owner' ? ['owner'] : SHARED);
  if (!e) die(4, `kaito-mem: no entry ${ref}; copy its id from kaito-mem.sh where, show or curate`);
  if (e.type === 'fact') die(2, 'kaito-mem: guard takes a learning or a rule, not a fact');
  e.meta.id = idOf(e);
  e.meta.status = 'guarded'; e.meta['enforced-by'] = v;
  touch(e);
  return done(`guarded ${idOf(e)} enforced-by=${v}`);
}
function locate(ref, arch) {
  if (FILES.owner && find(ref, ['owner'], null, arch)) { say('owner'); return 0; }
  if (find(ref, SHARED, null, arch)) { say('shared'); return 0; }
  die(4, `kaito-mem: no entry ${ref}; copy its id from kaito-mem.sh where${arch ? ', show or archive list' : ' or show'}`);
}

// ---- reading ---------------------------------------------------------------------------------------------------------
function line(e) {
  const tag = ` [${idOf(e)}]`;
  const pre = e.type === 'learn' ? 'learn: ' : e.type === 'rule' ? 'rule: ' : '- ';
  let t = e.text;
  const room = MAXLINE - pre.length - tag.length;
  if (t.length > room) t = t.slice(0, room - 3).trimEnd() + '...';
  return pre + t + tag;
}
const rank = (a, b) => (help(b) - harm(b)) - (help(a) - harm(a)) || b.seen - a.seen || cmp(conf(b), conf(a)) || b.n - a.n;
const newest = (a, b) => cmp(conf(b), conf(a)) || b.n - a.n;

// body: rules, then learnings (reserved project and global slots), then facts newest first, one per topic.
function body(ok) {
  const P = [...live('project'), ...live('old')], O = live('owner'), G = live('global');
  const pick = (xs, t) => xs.filter((e) => e.type === t && !guarded(e) && ok(e));
  const items = [];
  let hidden = 0;
  const rules = [...pick(P, 'rule'), ...pick(O, 'rule'), ...pick(G, 'rule')];
  for (const e of rules.slice(0, RULES)) items.push({ l: line(e), entry: true, id: idOf(e) });
  if (rules.length > RULES) items.push({ l: `rules_more: ${rules.length - RULES}; kaito-mem.sh show --type rule` });
  const lp = [...pick(P, 'learn'), ...pick(O, 'learn')].sort(rank), lg = pick(G, 'learn').sort(rank);
  let np = Math.min(lp.length, LEARN_P), ng = Math.min(lg.length, LEARN_G);
  np = Math.min(lp.length, LEARN_P + LEARN_G - ng); ng = Math.min(lg.length, LEARN_P + LEARN_G - np);
  hidden += lp.length - np + lg.length - ng;
  for (const e of [...lp.slice(0, np), ...lg.slice(0, ng)].sort(rank)) items.push({ l: line(e), entry: true, id: idOf(e) });
  const one = (xs) => {
    const keys = new Set(); const r = [];
    for (const e of xs.sort(newest)) {
      const k = e.meta.topic ? `${e.meta.topic}|${scopeKey(e)}` : '';
      if (k && keys.has(k)) { hidden++; continue; }
      if (k) keys.add(k);
      r.push(e);
    }
    return r;
  };
  const fo = one(pick(O, 'fact')), fp = one(pick(P, 'fact')), fg = one(pick(G, 'fact'));
  for (const e of [...fo, ...fp.slice(0, 15), ...fg.slice(0, 5), ...fp.slice(15), ...fg.slice(5)]) items.push({ l: line(e), entry: true });
  return { items, hidden };
}
function budget() {
  let b = Number(E.KM_BYTES) || 0;
  if (!b && E.KM_CONFIG) {
    try { b = Number(JSON.parse(fs.readFileSync(E.KM_CONFIG, 'utf8'))?.memory?.where_bytes) || 0; } catch { b = 0; }
  }
  return b >= 1000 ? b : 6000;
}
function emit(head, { items, hidden }) {
  const out = []; let used = 0;
  const add = (l) => { out.push(l); used += Buffer.byteLength(l) + 1; };
  head.forEach(add);
  const max = budget() - 100;  // room for the more: line
  let i = 0;
  for (; i < items.length; i++) { if (used + Buffer.byteLength(items[i].l) + 1 > max) break; add(items[i].l); }
  const more = hidden + items.slice(i).filter((x) => x.entry).length;
  if (more) add(`more: ${more} entries not shown; kaito-mem.sh show [--topic <t>] lists them`);
  if (out.length) process.stdout.write(out.join('\n') + '\n');
  return items.slice(0, i).filter((x) => x.id).map((x) => x.id);  // the learnings and rules printed
}

const CONFLICT = /( \d+\.md$| \(\d+\)\.md$|conflicted copy|\.sync-conflict-)/i;
function conflicts() {
  const hits = [];
  const dirs = [[M, ''], [M && path.join(M, 'projects'), 'projects/']];
  if (FILES.owner) dirs.push([path.dirname(FILES.owner), 'owner/']);
  for (const [d, pre] of dirs) {
    if (!d) continue;
    let names = [];
    try { names = fs.readdirSync(d); } catch { continue; }
    for (const n of names.sort()) if (CONFLICT.test(n)) hits.push(pre + n);
  }
  return hits;
}

function learnings() { return ['project', 'old', 'owner', 'global'].flatMap(live).filter((e) => e.type === 'learn' && !guarded(e)); }
// A rule that reads like a mechanical check (a command, a path glob, always/never, before a commit), or one broken
// although it was loaded (harm >= 1), is a candidate for the next rung: a skill checklist line, a script or a hook.
const MECH = /`[^`]+`|\b(npm|pnpm|yarn|bun|npx|node|sh|bash|git|make|cargo|go|python3?|pytest|pip|uv|docker|kubectl)\s+[a-z][a-z-]+|\*\*?\/|\/\*|\balways run\b|\bnever\b|\bbefore (commit|committing|push|pushing|merge|merging|release|releasing|deploy|deploying)\b/i;
function guardable() {
  return ['project', 'old', 'owner', 'global'].flatMap(live).filter((e) => e.type === 'rule' && !guarded(e) && (MECH.test(e.text) || harm(e) >= 1));
}
function curateScan() {
  const L = learnings();
  const dups = [];
  for (let i = 0; i < L.length; i++) {
    for (let j = i + 1; j < L.length; j++) if (overlap(L[i].text, L[j].text) >= 0.6) dups.push([L[i], L[j]]);
  }
  return {
    L, dups,
    stale: L.filter((e) => age(e.date) >= 30),
    promote: L.filter((e) => e.seen >= 2 || help(e) >= 2),
    retire: L.filter((e) => harm(e) >= 2 && harm(e) > help(e)),
  };
}
function curateDue() {
  let last = '';
  try { last = fs.readFileSync(E.KM_CURATED || '', 'utf8').trim(); } catch { last = ''; }
  if (last && age(last) < 7) return '';
  const r = curateScan();
  if (!(r.dups.length || r.retire.length || r.stale.length >= 5)) return '';
  return `curate_due: ${r.dups.length} duplicate, ${r.stale.length} stale, ${r.retire.length} to retire; run kaito-mem.sh curate`;
}

// ---- the closeout ledger ---------------------------------------------------------------------------------------------
let LEDGER = null;
function ledger() {
  if (!E.KM_CO) throw new Error('no closeout state');
  return (LEDGER ||= new Ledger(E.KM_CO, { config: E.KM_CONFIG || '', khome: E.KM_KHOME || '' }));
}
function quiet(fn) { try { return fn(); } catch { return undefined; } }  // the ledger is best effort, never the result
const short = (t, n) => (t.length > n ? t.slice(0, n - 3).trimEnd() + '...' : t);
const MISS = (d) => [`closeout_missed: a task started ${d} has no recorded closeout and may still be running`,
  'closeout_backfill: if this session did that task, capture its lessons now (kaito-mem.sh capture <kind>); this task still ends with its own closeout'];

function where() {
  const head = (E.KM_HEAD || '').split('\n').filter(Boolean);
  const miss = E.KM_START ? quiet(() => ledger().start({ sid: E.KM_SID || '', routed: E.KM_START !== 'hook' })) : '';
  if (miss) { const w = head.findIndex((l) => l.startsWith('workspace:')); head.splice(w < 0 ? head.length : w, 0, ...MISS(miss)); }
  const K = [...keyed('project'), ...keyed('old')];
  for (const e of K) if (/^(tracker|tracking|board)$/.test(e.key)) head.push(e.raw);
  const cg = K.find((e) => e.key === 'codegraph');
  if (cg) head.push(cg.raw);
  const ns = K.filter((e) => e.key === 'local_skill').length;
  if (ns) head.push(`local_skills: ${ns}; kaito-mem.sh where --skills lists them`);
  const cf = conflicts();
  if (cf.length) head.push(`conflicts: ${cf.length} sync conflict copies (${cf.slice(0, 3).join(', ')}${cf.length > 3 ? ', ...' : ''}); merge them by hand, then delete them`);
  const due = curateDue();
  if (due) head.push(due);
  const ids = emit(head, body(inDefault));
  quiet(() => ledger().addIds(ids));
  return 0;
}
function globRe(g) {
  let s = '';
  for (let i = 0; i < g.length; i++) {
    const c = g[i];
    if (c === '*' && g[i + 1] === '*') { i++; if (g[i + 1] === '/') { i++; s += '(?:.*/)?'; } else s += '.*'; }
    else if (c === '*') s += '[^/]*';
    else if (c === '?') s += '[^/]';
    else s += c.replace(/[.+^${}()|[\]\\]/g, '\\$&');
  }
  return new RegExp(`^${s}$`);
}
function scoped(what, value) {
  if (!['skill', 'path', 'tool'].includes(what) || !value) die(2, 'usage: kaito-mem.sh where --skill <name> | --path <file> | --tool <name>');
  let ok;
  if (what === 'path') {
    let rel = value;
    const root = E.KM_ROOT || '';
    if (path.isAbsolute(rel) && root && (rel === root || rel.startsWith(root + '/'))) rel = rel.slice(root.length + 1);
    rel = rel.replace(/^\.\//, '');
    ok = (e) => scopes(e).some((s) => s.startsWith('path:') && globRe(s.slice(5)).test(rel));
  } else ok = (e) => scopes(e).includes(`${what}:${value}`);
  quiet(() => ledger().route(what === 'skill'));  // a chosen skill starts or marks a routed task; a file or tool only marks
  const b = body(ok);
  if (b.items.length) { const ids = emit([], b); quiet(() => ledger().addIds(ids)); }
  return 0;
}
function skills() {
  for (const e of [...keyed('project'), ...keyed('old')]) if (e.key === 'local_skill') say(e.raw);
  return 0;
}
function describe(e) {
  const bits = [`[${idOf(e)}]`, fileName(e.src), e.type === 'learn' ? `learn ${e.kind}` : e.type, `seen=${e.seen}`, `help=${help(e)}`, `harm=${harm(e)}`];
  if (conf(e)) bits.push(`confirmed=${conf(e)}`);
  if (e.meta.topic) bits.push(`topic=${e.meta.topic}`);
  if (e.meta.scope) bits.push(`scope=${e.meta.scope}`);
  for (const k of ['status', 'enforced-by', 'supersedes', 'archived', 'why', 'by']) if (e.meta[k]) bits.push(`${k}=${e.meta[k]}`);
  return `${bits.join(' ')}: ${e.text}`;
}
function show(topic, type) {
  for (const k of ['owner', 'project', 'old', 'global']) {
    for (const e of live(k)) if ((!topic || e.meta.topic === topic) && (!type || e.type === type)) say(describe(e));
  }
  return 0;
}
function archiveCmd(sub, ref) {
  const kinds = FILES.owner ? ['owner', 'project', 'global'] : ['project', 'global'];
  if (sub === 'list') {
    for (const k of kinds) for (const e of (load(k, true)?.entries || []).filter(isEntry)) say(describe(e));
    return 0;
  }
  if (sub !== 'restore' || !ref) die(2, 'usage: kaito-mem.sh archive list | archive restore <id>');
  STRICT = true;
  const e = find(ref, E.KM_DOMAIN === 'owner' ? ['owner'] : ['project', 'global'], null, true);
  if (!e) die(4, `kaito-mem: no archived entry ${ref}; see kaito-mem.sh archive list`);
  const doc = load(e.src === 'old' ? 'project' : e.src);
  const back = { ...e, doc, mod: true, n: doc.entries.length, meta: { ...e.meta } };
  for (const k of ['archived', 'why', 'by']) delete back.meta[k];
  doc.entries.push(back); doc.dirty = true;
  e.gone = true; e.doc.dirty = true;
  return done(`restored ${idOf(back)}`);
}
function propose() {
  const text = (E.KM_TEXT || '').replace(/\s+/g, ' ').trim();
  const o = opts();
  if (!text && !o.topic) die(2, 'usage: kaito-mem.sh propose ["<text>"] [--topic <t>] [--scope <s>] (or the text on standard input)');
  const want = o.scope || 'project';
  const all = ['owner', 'project', 'old', 'global'].flatMap(live);
  const scored = all.map((e) => ({ e, s: text ? overlap(text, e.text) : 0, t: !!o.topic && e.meta.topic === o.topic }))
    .filter((x) => x.t || x.s >= 0.5)
    .sort((a, b) => (b.t - a.t) || (b.s - a.s) || newest(a.e, b.e)).slice(0, 5);
  for (const { e, s } of scored) say(`match: [${idOf(e)}] ${fileName(e.src)} ${e.type} overlap=${s.toFixed(2)}${e.meta.topic ? ` topic=${e.meta.topic}` : ''}: ${e.text}`);
  const top = scored.find((x) => x.t && (scopeKey(x.e) === want || (x.e.src === 'global' && want === 'global')));
  const near = scored.find((x) => x.s >= 0.8);
  if (scored.find((x) => x.s === 1)) say(`suggest: confirm ${idOf(scored.find((x) => x.s === 1).e)}`);
  else if (top) say(`suggest: update ${idOf(top.e)}`);
  else if (near) say(`suggest: confirm ${idOf(near.e)}`);
  else say('suggest: add');
  return 0;
}
function curate() {
  const r = curateScan();
  const show1 = (e) => `${e.kind} ${e.seen}x ${e.date} ${e.text} [${idOf(e)}]`;
  say(`learnings: ${r.L.length}`);
  for (const [a, b] of r.dups) say(`duplicate: ${show1(a)} || ${show1(b)}`);
  for (const e of r.stale) say(`stale: ${show1(e)}`);
  for (const e of r.promote) say(`promote: ${show1(e)}`);
  for (const e of r.retire) say(`retire: ${show1(e)}`);
  const g = guardable();
  for (const e of g) {
    const sk = scopes(e).find((x) => x.startsWith('skill:'));
    say(`guard: ${e.text} [${idOf(e)}]${harm(e) ? ` harm=${harm(e)}` : ''}; consider a checklist line in ${sk ? sk.slice(6) : '<skill>'}/SKILL.md or a check script/hook, then kaito-mem.sh guard ${idOf(e)} <path or note>`);
  }
  if (!r.dups.length && !r.stale.length && !r.promote.length && !r.retire.length && !g.length) say('nothing to curate');
  return 0;
}

// compact: deterministic clean-up. Dry run unless apply; apply writes "<file>.bak" copies first.
function compact(apply, orphans, maxAge) {
  STRICT = true;
  const acts = [];
  const kinds = FILES.owner ? ['owner'] : ['project', 'global'];
  for (const k of kinds) {
    const d = load(k);
    if (!d || !d.existed) continue;
    const L = d.entries.filter(isEntry).sort(newest);
    const keep = [];
    for (const e of L) {  // near duplicates of one type and scope: keep the newest text, add up the counts
      const k2 = keep.find((x) => x.type === e.type && scopeKey(x) === scopeKey(e) && overlap(x.text, e.text) >= 0.8);
      if (!k2) { keep.push(e); continue; }
      k2.seen += e.seen;
      if (help(e)) k2.meta.help = String(help(k2) + help(e));
      if (harm(e)) k2.meta.harm = String(harm(k2) + harm(e));
      touch(k2);
      archive(e, 'merged', idOf(k2));
      acts.push(`merge: keep [${idOf(k2)}] ${fileName(k)}, archive [${idOf(e)}]: ${e.text}`);
    }
    const topics = new Set();
    for (const e of d.entries.filter((x) => isEntry(x) && x.type === 'fact' && x.meta.topic).sort(newest)) {
      const key = `${e.meta.topic}|${scopeKey(e)}`;
      if (!topics.has(key)) { topics.add(key); continue; }
      archive(e, 'topic');
      acts.push(`topic: archive [${idOf(e)}], a newer fact has topic ${e.meta.topic}: ${e.text}`);
    }
    for (const e of d.entries.filter(isEntry)) {
      const c = conf(e);
      if (!(age(c) > maxAge)) continue;
      if (guarded(e)) continue;  // not loaded, so never confirmed: the record of what a check enforces stays
      if ((e.type === 'learn' && e.seen === 1 && !help(e)) || (e.type === 'fact' && !e.meta.topic)) {
        archive(e, 'old');
        acts.push(`old: archive [${idOf(e)}], not confirmed since ${c}: ${e.text}`);
      }
    }
  }
  if (!FILES.owner && M) {
    const ix = rawDoc(path.join(M, 'MEMORY.md'));
    const keepLines = [];
    for (const l of ix.lines) {
      const m = l.match(/^- projects\/(.+?\.md)(?: (.*))?$/);
      if (!m) { keepLines.push(l); continue; }
      const f = path.join(M, 'projects', m[1]);
      if (!fs.existsSync(f)) { acts.push(`index: drop "${l}", its file is gone`); ix.dirty = true; continue; }
      const where = m[2] || '';
      if ((where.startsWith('/') || /^[A-Za-z]:[\\/]/.test(where)) && !fs.existsSync(where)) {
        if (orphans) {
          const a = path.join(M, 'projects', '.archive', m[1]);
          const lines = (readText(f) || '').split('\n').filter((x) => x.trim()).map((x) => x.replace(/\r$/, ''));
          const ad = rawDoc(a); ad.lines.push(...lines); ad.dirty = true;
          plan.push(`rm\t${f}`);
          acts.push(`orphan: archive projects/${m[1]}, its folder ${where} is gone`);
          ix.dirty = true;
          continue;
        }
        acts.push(`orphan: projects/${m[1]} belongs to ${where}, which is gone; add --orphans to archive it`);
      }
      keepLines.push(l);
    }
    ix.lines = keepLines;
    const log = rawDoc(path.join(M, 'learning.log'));
    const kept = log.lines.filter((l) => !(age(l.slice(0, 10)) > 90));
    if (kept.length !== log.lines.length) { acts.push(`log: drop ${log.lines.length - kept.length} learning.log lines older than 90 days`); log.lines = kept; log.dirty = true; }
  }
  for (const c of conflicts()) acts.push(`conflict: ${c} is a sync conflict copy; merge it by hand, then delete it`);
  for (const a of acts) say(a);
  const changes = acts.filter((a) => !a.startsWith('conflict:') && !(a.startsWith('orphan:') && !orphans)).length;
  if (!changes) { say('compact: nothing to change'); return 0; }
  if (!apply) { say(`compact: ${changes} changes; run kaito-mem.sh compact --apply to make them`); return 0; }
  for (const d of [...docs.values(), ...raws.values()]) {
    if (d.dirty && !d.arch && d.existed && !d.f.includes(`${path.sep}.archive${path.sep}`)) fs.copyFileSync(d.f, `${d.f}.bak`);
  }
  return done(`compact: ${changes} changes made; the old files are kept as .bak`);
}

// ledger close|status|closeout <result>|inbox add|list|drop <n>|clear
function lessonsByOverlap(text) {
  let best = null, bs = 0;
  for (const e of ['owner', 'project', 'old', 'global'].flatMap(live)) {
    if ((e.type !== 'learn' && e.type !== 'rule') || guarded(e)) continue;
    const s = overlap(text, e.text);
    if (s > bs) { best = e; bs = s; }
  }
  return bs >= 0.3 ? best : null;
}
function inboxLines(items) {
  return items.map((x, i) => {
    const m = lessonsByOverlap(x.text);
    return `  ${i + 1}. ${x.date} ${x.text}${m ? ` [matches ${idOf(m)}: vote it - if the user corrected it]` : ''}`;
  });
}
function review(L) {
  const all = ['owner', 'project', 'old', 'global'].flatMap(live);
  const un = L.unvoted().map((id) => [id, all.find((e) => idOf(e) === id)]).filter(([, e]) => e);
  if (un.length) {
    say('vote: lessons loaded for this task; kaito-mem.sh vote <id> + if it helped, - if it misled you, 0 if it did not matter (unvoted ones stay as they are)');
    for (const [id, e] of un.slice(0, 8)) say(`  [${id}] ${short(e.text, 100)}`);
    if (un.length > 8) say(`  and ${un.length - 8} more; kaito-mem.sh closeout status lists them`);
  }
  const items = L.inbox();
  if (items.length) {
    say(`inbox: ${items.length} possible correction${items.length > 1 ? 's' : ''} from the user's prompts; capture each lasting one with printf '%s' "<what to do instead>" | kaito-mem.sh capture correction --src correction, then kaito-mem.sh inbox clear (inbox drop <n> drops a false one)`);
    for (const l of inboxLines(items.slice(0, 5))) say(l);
    if (items.length > 5) say(`  and ${items.length - 5} more; kaito-mem.sh inbox list shows them`);
  }
  if ((un.length || items.length) && E.KM_SELF) say(`kaito-mem.sh: ${E.KM_SELF}`);
}
function ledgerCmd(sub, op, arg) {
  const L = ledger();
  switch (sub) {
    case 'close': quiet(() => L.close()); return 0;
    case 'status': for (const l of L.status()) say(l); return 0;
    case 'closeout': quiet(() => L.close()); say(op); quiet(() => review(L)); return 0;
    case 'inbox':
      if (op === 'add') {
        const x = detect(E.KM_TEXT || '');
        say(x && L.inboxAdd(x) ? 'added' : 'nothing to add');
        return 0;
      }
      if (op === 'list' || !op) { const items = L.inbox(); if (!items.length) say('inbox: empty'); for (const l of inboxLines(items)) say(l); return 0; }
      if (op === 'drop') { if (!L.inboxDrop(Number(arg))) die(2, 'usage: kaito-mem.sh inbox drop <n> (a number from inbox list)'); say(`dropped ${arg}`); return 0; }
      if (op === 'clear') { L.inboxClear(); say('cleared'); return 0; }
      die(2, 'usage: kaito-mem.sh inbox list|add|drop <n>|clear');
      break;
    default: die(2, 'usage: kaito-memory ledger close|status|closeout <result>|inbox ...');
  }
  return 0;
}

// ---- main ----------------------------------------------------------------------------------------------------------
function main(argv) {
  const [cmd, a, b, c, d] = argv;
  switch (cmd) {
    case 'where': return where();
    case 'skills': return skills();
    case 'scoped': return scoped(a, b);
    case 'show': return show(E.KM_TOPIC || '', E.KM_TYPE || '');
    case 'propose': return propose();
    case 'curate': return curate();
    case 'locate': return locate(a || '', b === 'archive');
    case 'put': return put(a, b, c, d);
    case 'forget': return forget(a || '', b || '');
    case 'promote': return promote(a || '', b || '');
    case 'vote': return vote(a || '', b || '');
    case 'guard': return guard(a || '', b || '');
    case 'ledger': return ledgerCmd(a, b, c);
    case 'archive': return archiveCmd(a, b);
    case 'compact': return compact(argv.includes('apply'), argv.includes('orphans'), Number(argv.find((x) => /^\d+$/.test(x))) || 60);
    default: die(2, `kaito-memory: unknown command ${cmd || ''}`);
  }
}
try {
  process.exitCode = main(process.argv.slice(2)) || 0;
} catch (err) {
  if (!(err instanceof Exit)) throw err;
  if (err.message) process.stderr.write(err.message + '\n');
  process.exitCode = err.code;
}
