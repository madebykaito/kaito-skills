#!/usr/bin/env node
// Memory entries for kaito-mem.sh: parse, rank, print, reconcile, archive and compact. Run it through kaito-mem.sh,
// which finds the project and owner files, holds the memory lock for writes and passes them in KM_* variables.
// Commands: where | scoped skill|path|tool <value> | show | propose | curate | locate <ref> [archive]
//   | put <fact|kind> <project|global|owner> <auto|learn|add|update|confirm|retire> [<ref>] | forget|promote <ref> [<scope>]
//   | vote <ref> +|-|0 | guard <ref> <enforced-by> | archive list|restore <id> | compact [apply] [orphans] [<days>]
//   | gmigrate plan|apply | ledger close|status|closeout <result>|inbox add|list|drop <n>|clear  (kaito-ledger.mjs)
// Global memory lives in the pillars (handoff/*.md): plain prose with no ids. A global write is planned as a
// "pset<TAB>pillar<TAB>section<TAB>line" step (and a forget as "prm<TAB>pillar<TAB>line") that kaito-mem.sh runs through
// "kaito-mem.sh pillars set|rm" after the lock is released. Counters for pillar lines live in handoff/.meta.json.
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
const ARCH = { owner: FILES.owner && path.join(path.dirname(FILES.owner), '.archive', 'owner.md'), project: PARCH, global: M && path.join(M, '.archive', 'global.md'),
  pillar: M && path.join(M, '.archive', 'pillars.md') };
const SHARED = ['project', 'old', 'global'];
const MAXLINE = 300, RULES = 12, LEARN_P = 10;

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
const ORDER = ['id', 'topic', 'scope', 'seen', 'help', 'harm', 'confirmed', 'src', 'status', 'enforced-by', 'supersedes', 'archived', 'why', 'by', 'section', 'inferred'];
const PFX = { fact: 'F', learn: 'L', rule: 'R' };
// Metadata is only the last comment, in the shape fmt writes: id= first, known keys, valid values. Anything else,
// such as a comment the user wrote at the end of a lesson, is text.
const META = /[ \t]*<!--[ \t]+(id=[^<>]*?)[ \t]+-->[ \t]*$/;
const IDRE = /^[FLR][0-9a-f]{6,16}$/;
const NUM = /^\d+$/, DAY = /^\d{4}-\d{2}-\d{2}$/;
const VALID = { id: IDRE, supersedes: IDRE, by: IDRE, seen: NUM, help: NUM, harm: NUM, confirmed: DAY, archived: DAY, status: /^guarded$/, topic: /^[a-z0-9][a-z0-9-]*$/, section: /^[a-z0-9][a-z0-9-]*$/, inferred: /^yes$/ };
function metaOf(line) {
  const m = line.match(META);
  if (!m) return null;
  const meta = {};
  for (const kv of m[1].split(/[ \t]+/)) {
    const i = kv.indexOf('='), k = kv.slice(0, i), v = kv.slice(i + 1);
    if (i < 1 || !ORDER.includes(k) || !v || k in meta || (VALID[k] && !VALID[k].test(v))) return null;
    meta[k] = v;
  }
  return { at: m.index, meta };
}

function parse(raw, doc, n) {
  const line = raw.replace(/\r$/, '');
  const e = { raw: line, doc, src: doc.kind, n, meta: {}, type: 'fact', text: '', date: '', kind: '', seen: 1 };
  if (!line.trim()) { e.type = 'blank'; return e; }
  if (KEYED.test(line)) { e.type = 'key'; e.key = line.slice(0, line.indexOf(':')); return e; }
  let body = line;
  const m = metaOf(line);
  if (m) { body = line.slice(0, m.at); e.meta = m.meta; }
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
// contradicted: a correction supersedes older active facts and lessons it contradicts. It must say "not", "instead",
// "archived" and the like, and share half its words with them (or their topic). An entry that is negated too says the
// same thing in the same way: it agrees and stays. At most 3, most similar first.
const NEG = /\b(not|never|no longer|instead|stop|wrong|stale|outdated|old|archived?|deprecated|replaced|moved)\b|n't\b/i;
function contradicted(text, pool, topic) {
  if (!NEG.test(text)) return [];
  return pool.filter((e) => (e.type === 'fact' || e.type === 'learn') && !guarded(e) && !NEG.test(e.text) && ((topic && e.meta.topic === topic) || overlap(text, e.text) >= 0.5))
    .sort((x, y) => overlap(text, y.text) - overlap(text, x.text) || x.n - y.n).slice(0, 3);
}
const conf = (e) => (e.type === 'learn' ? e.date : e.meta.confirmed || e.date || '');
const help = (e) => +e.meta.help || 0;
const harm = (e) => +e.meta.harm || 0;
const home = (src) => (src === 'global' || src === 'pillar' ? 'global' : 'project');
const scopes = (e) => (e.meta.scope ? e.meta.scope.split(',') : [home(e.src)]);
const scopeKey = (e) => [...scopes(e)].sort().join(',');
const inDefault = (e) => scopes(e).some((s) => s === 'project' || s === 'global');
// ids: a letter and 8 hex characters of the text's hash. Entries saved before 1.8.0 had 6; an entry with no stored id
// still answers to its 6-character id, and a stored short id is kept.
const hash = (s, n) => crypto.createHash('sha1').update(s).digest('hex').slice(0, n);
const ownId = (e) => PFX[e.type] + hash(norm(e.text), 8);
const idOf = (e) => e.meta.id || ownId(e);
// a pillar line answers to its hash with any letter: a promote turns L into R
const hasId = (e, r) => idOf(e) === r || (!e.meta.id && PFX[e.type] + hash(norm(e.text), 6) === r)
  || (e.src === 'pillar' && r.length === 9 && idOf(e).slice(1) === r.slice(1));
const fileName = (src, e) => (src === 'old' ? 'project' : src === 'pillar' ? `handoff/${e?.doc?.pillar || 'pillars'}` : src);

function fmt(e) {
  const body = e.type === 'learn' ? `learn: ${e.kind} ${e.seen} ${e.date} ${e.text}` : e.type === 'rule' ? `rule: ${e.text}`
    : e.date ? `- ${e.date} ${e.text}` : `- ${e.text}`;
  const m = { ...e.meta };
  if (e.type === 'learn') { delete m.seen; delete m.confirmed; } else if (e.seen > 1) m.seen = String(e.seen); else delete m.seen;
  for (const k of ['help', 'harm']) if (!(+m[k] > 0)) delete m[k];
  if (m.scope === home(e.src)) delete m.scope;
  if (m.confirmed && m.confirmed === e.date) delete m.confirmed;
  for (const k of Object.keys(m)) if (m[k] === '' || m[k] == null) delete m[k];
  const own = ownId(e);
  // the id the text gives anyway needs no comment, unless the text itself ends in something that reads as one
  if (!metaOf(body) && (!Object.keys(m).length || (Object.keys(m).length === 1 && m.id === own))) return body;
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
  if (kind === 'pillar' && !arch) return pillarAll();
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
const touch = (e) => { e.mod = true; if (e.src === 'pillar') sideDoc().dirty = true; else e.doc.dirty = true; };

const raws = new Map();  // MEMORY.md and learning.log: plain lines
function rawDoc(f) {
  if (!raws.has(f)) {
    const t = readText(f); const lines = (t || '').split('\n');
    if (lines[lines.length - 1] === '') lines.pop();
    raws.set(f, { f, existed: t !== null, lines: lines.map((l) => l.replace(/\r$/, '')), dirty: false });
  }
  return raws.get(f);
}

// ---- pillars and their sidecar -------------------------------------------------------------------------------------
// The pillars are plain Markdown in <memory>/handoff/. Each bullet or prose line under an H2 is one entry; headings,
// italic hint lines, the layout marker and code blocks are not. A line's id is a letter and 8 hex characters of the hash
// of its text (" (inferred)" left off). handoff/.meta.json maps that id to {seen, help, harm, confirmed, src}; the
// letter says what it is (L a learning, R a rule, F a fact). Prose is never written here: see the pset and prm steps.
const PDIR = M && path.join(M, 'handoff');
const PILLARS = ['founder', 'preferences', 'state', 'entities', 'voice', 'prompt-log'];
const PREF = ['Before acting', 'While working', 'Delegating to other agents', 'Tickets', 'Writing', 'Design and documents', 'Approval and safety', 'Memory'];
const SIDEF = PDIR && path.join(PDIR, '.meta.json');
const INFERRED = / \(inferred\)$/;
let SIDE = null;
function sideDoc() {
  if (SIDE) return SIDE;
  const t = readText(SIDEF);
  let data = {};
  if (t !== null && t.trim()) {
    try { data = JSON.parse(t); } catch { if (STRICT) die(3, `kaito-mem: could not read ${SIDEF}; it is not valid JSON`); data = {}; }
    if (!data || typeof data !== 'object' || Array.isArray(data)) data = {};
  }
  SIDE = { f: SIDEF, existed: t !== null, data, dirty: false, side: true };
  raws.set(SIDEF, SIDE);
  return SIDE;
}
const rec = (h) => { const d = sideDoc().data; const k = ['R', 'L', 'F'].map((p) => p + h).find((x) => x in d); return k ? [k, d[k]] : [null, null]; };
function pdoc(name) {
  const f = path.join(PDIR, `${name}.md`);
  if (docs.has(f)) return docs.get(f);
  const text = readText(f);
  const doc = { f, kind: 'pillar', pillar: name, arch: false, existed: text !== null, dirty: false, entries: [] };
  docs.set(f, doc);
  let sec = '', code = false;
  (text || '').split('\n').forEach((raw, i) => {
    const l = raw.replace(/\r$/, ''), t = l.trim();
    if (/^(```|~~~)/.test(t)) { code = !code; return; }
    let m;
    if (code || !t || /^#\s/.test(t) || /^<!--.*-->$/.test(t)) return;
    if ((m = t.match(/^#{2,}\s+(.*)$/))) { sec = m[1].trim(); return; }
    let body;
    if ((m = t.match(/^(?:[-*+]|\d+\.)\s+(.*)$/))) body = m[1];
    else if (/^(_[^_].*_|\*[^*\s].*\*)$/.test(t) && !/^\*\*/.test(t)) return;  // an italic hint line
    else body = t;
    body = body.trim();
    const clean = body.replace(INFERRED, '');
    if (!clean) return;
    const h = hash(norm(clean), 8);
    const [k, r] = rec(h);
    const type = k ? { R: 'rule', L: 'learn', F: 'fact' }[k[0]] : name === 'preferences' ? 'rule' : 'fact';
    const e = { raw: l, line: body, doc, src: 'pillar', section: sec, n: i, text: clean, inferred: INFERRED.test(body), type,
      kind: (r && r.src) || 'pillar', tracked: !!k, meta: { id: k || PFX[type] + h }, seen: (r && +r.seen) || 1, date: '' };
    if (r) {
      for (const x of ['help', 'harm']) if (+r[x] > 0) e.meta[x] = String(+r[x]);
      if (DAY.test(r.confirmed || '')) { e.meta.confirmed = r.confirmed; if (type === 'learn') e.date = r.confirmed; }
      if (r.src) e.meta.src = r.src;
    }
    doc.entries.push(e);
  });
  return doc;
}
let PALL = null;
function pillarAll() {
  if (!M) return { entries: [] };
  return (PALL ||= { kind: 'pillar', entries: PILLARS.flatMap((n) => pdoc(n).entries) });
}
// sync: each changed pillar entry back into the sidecar, under its id; a promote drops the record under the old letter
function syncSide() {
  if (!SIDE || !SIDE.dirty) return;
  const d = SIDE.data;
  for (const e of pillarAll().entries) {
    if (!e.mod) continue;
    const id = idOf(e);
    for (const p of ['R', 'L', 'F']) if (p + id.slice(1) !== id) delete d[p + id.slice(1)];
    if (e.gone) { delete d[id]; continue; }
    d[id] = { seen: e.seen, help: help(e), harm: harm(e), confirmed: conf(e) || '', src: e.meta.src || (e.kind !== 'pillar' ? e.kind : '') };
  }
  const keys = Object.keys(d).sort();
  SIDE.lines = JSON.stringify(Object.fromEntries(keys.map((k) => [k, d[k]])), null, 1).split('\n');
}
// section: --section when given (matched to a known heading when it names one), else the heading whose words the text
// uses most, else "While working"
const SECWORDS = [
  ['Delegating to other agents', /\b(delegat\w*|subagents?|agents?|models?|opus|sonnet|haiku|fable|codex|gemini|parallel|tiers?)\b/gi],
  ['Tickets', /\b(tickets?|trackers?|linear|jira|trello|plane|asana|issues?|due dates?|backlog|sprints?)\b/gi],
  ['Approval and safety', /\b(approv\w*|permission|destructive|delet\w*|secrets?|credentials?|force[- ]push\w*|safety|risky|irreversible)\b/gi],
  ['Memory', /\b(memory|remember|kaito-mem|learnings?)\b/gi],
  ['Writing', /\b(writ\w*|emails?|repl(?:y|ies)|drafts?|tone|wording|spelling|em dash\w*|copy|prose|sentences?|messages?)\b/gi],
  ['Design and documents', /\b(design\w*|ui|layout|fonts?|colou?rs?|pdfs?|decks?|slides?|documents?|pages?|typography|width)\b/gi],
  ['Before acting', /\b(before (?:any|each|every|acting|starting|work\w*)|plans?|ask first)\b/gi],
];
function section(text) {
  const want = (E.KM_SECTION || '').replace(/\s+/g, ' ').trim();
  if (want) {
    if (want.length > 60 || /[\n#]/.test(want)) die(2, `kaito-mem: --section takes a heading of the pillar: ${want}`);
    return PREF.find((x) => x.toLowerCase() === want.toLowerCase()) || want;
  }
  let best = 'While working', bs = 0;
  for (const [name, re] of SECWORDS) { const n = (text.match(re) || []).length; if (n > bs) { best = name; bs = n; } }
  return best;
}
// a pillar line is prose: no code
function codeGate(t) {
  if (/```|~~~/.test(t)) return 'holds a code block; keep code in the repo';
  if (/=>|\b(function|def|class|const|let|var|import)\s+[A-Za-z_$][\w$]*\s*[=({:]|[;{}]\s*$/.test(t)) return 'reads like code; say the rule in words';
  return '';
}
const pset = (pillar, sec, line, replace = '') => plan.push(['pset', pillar, sec, line, replace].join('\t').replace(/\t+$/, ''));

const plan = [];
// A file that gains entries (gain) is renamed before one that loses them (lose): an archive before the file an entry
// left, the live file before the archive a restore empties. A failed rename then leaves a copy, never a loss.
const order = (d) => (d.lose && !d.gain ? 2 : d.lose ? 1 : 0);
function flush() {
  const out = [];
  const tmps = [];
  try {
    syncSide();
    const all = [...docs.values(), ...raws.values()].filter((d) => d.dirty && !(d.kind === 'pillar' && !d.arch)).sort((a, b) => order(a) - order(b));
    const seen = new Set();
    for (const d of all) if (seen.has(d.f)) die(1, `kaito-mem: ${d.f} was planned twice; nothing was changed`); else seen.add(d.f);
    const write = (f, lines) => {
      fs.mkdirSync(path.dirname(f), { recursive: true });
      const tmp = `${f}.${process.pid}.tmp`;
      tmps.push(tmp);
      fs.writeFileSync(tmp, lines.length ? lines.join('\n') + '\n' : '');
      out.push(`mv\t${tmp}\t${f}`);
    };
    for (const d of all) write(d.f, d.lines || d.entries.filter((e) => !e.gone).map((e) => (e.mod ? fmt(e) : e.raw)));
  } catch (err) {
    if (err instanceof Exit) throw err;
    for (const t of tmps) try { fs.unlinkSync(t); } catch { /* gone already */ }
    die(1, `kaito-mem: could not write a temp file: ${err.message}`);
  }
  out.push(...plan);
  if (E.KM_PLAN) fs.writeFileSync(E.KM_PLAN, out.length ? out.join('\n') + '\n' : '');
}

// ---- finding entries -------------------------------------------------------------------------------------------------
const cleanRef = (r) => r.trim().replace(/^\[(.*)\]$/, '$1');
const looksId = (r) => IDRE.test(r);
function find(ref, kinds, types, arch = false) {
  const r = cleanRef(ref);
  const pool = kinds.flatMap((k) => (load(k, arch)?.entries || []).filter((e) => isEntry(e) && (!types || types.includes(e.type))));
  if (looksId(r)) {
    const hits = pool.filter((e) => hasId(e, r));
    if (hits.length > 1) die(2, [`kaito-mem: ${r} matches ${hits.length} entries; use the id or text of the one you mean:`, ...hits.map((e) => `  ${describe(e)}`)].join('\n'));
    if (hits.length) return hits[0];
  }
  const n = norm(r);
  return n ? pool.find((e) => norm(e.text) === n) : undefined;
}
const same = (a, b) => a.type === b.type && norm(a.text) === norm(b.text) && scopeKey(a) === scopeKey(b);
function archive(e, why, by) {
  const a = load(e.src === 'old' ? 'project' : e.src, true);  // the pending path-keyed file archives with the project
  e.gone = true;
  if (e.src === 'pillar') {  // the line leaves its pillar through kaito-mem.sh pillars rm, unless a replace takes its place
    e.mod = true; sideDoc().dirty = true; sideDoc().lose = true;
    if (why !== 'superseded') plan.push(`prm\t${e.doc.pillar}\t${e.line}`);
  } else { e.doc.dirty = true; e.doc.lose = true; }
  // a retried write finds its record already archived: one copy is enough
  if (a.entries.some((x) => isEntry(x) && idOf(x) === idOf(e) && same(x, e))) return;
  const c = { ...e, doc: a, meta: { ...e.meta, id: idOf(e), archived: TODAY, why }, mod: true, gone: false, n: a.entries.length };
  if (e.src === 'pillar') { c.src = 'global'; c.meta.src = `handoff-${e.doc.pillar}`; c.meta.section = slugOf(e.section); if (e.inferred) c.meta.inferred = 'yes'; if (c.type === 'learn' && !c.date) c.date = CDAY; }
  if (by) c.meta.by = by;
  a.entries.push(c); a.dirty = true; a.gain = true;
}
// usedIds: every id a live or archived entry answers to, so a new entry never takes one
function usedIds() {
  const ids = new Set();
  for (const k of ['project', 'old', 'global', 'owner']) {
    for (const arch of [false, true]) {
      for (const e of (load(k, arch)?.entries || []).filter(isEntry)) { ids.add(idOf(e)); if (!e.meta.id) ids.add(PFX[e.type] + hash(norm(e.text), 6)); }
    }
  }
  return ids;
}
function fresh(doc, type, kind, text, opts = {}) {
  const e = { doc, src: doc.kind, type, kind, text, seen: 1, date: CDAY, meta: {}, mod: true, n: doc.entries.length };
  if (opts.topic) e.meta.topic = opts.topic;
  if (opts.scope) e.meta.scope = opts.scope;
  if (opts.supersedes) e.meta.supersedes = opts.supersedes;
  if (opts.src) e.meta.src = opts.src;
  const used = usedIds();
  let id = ownId(e);
  for (let n = 10; used.has(id) && n <= 40; n += 2) id = PFX[type] + hash(norm(text), n);
  if (used.has(id)) die(1, 'kaito-mem: no free id for this entry; nothing was saved');
  if (id !== ownId(e) || opts.supersedes || opts.topic || (opts.scope && opts.scope !== home(doc.kind)) || opts.src) e.meta.id = id;
  doc.gain = true;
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
  const src = E.KM_SRC || '';
  if (src && !/^[A-Za-z0-9._-]{1,40}$/.test(src)) die(2, `kaito-mem: --src takes one word: ${src}`);
  return { topic, scope, src };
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
// CDAY: the confirm boundary is the UTC day, so one moment is one day in every time zone. KAITO_NOW and KAITO_TODAY
// (tests and backfills) fix it.
const NOWD = E.KAITO_NOW ? new Date(E.KAITO_NOW) : null;
const CDAY = NOWD && !isNaN(NOWD) ? NOWD.toISOString().slice(0, 10) : E.KAITO_TODAY || new Date().toISOString().slice(0, 10);
function confirm(e, kind) {
  if (conf(e) >= CDAY) return `already_present ${idOf(e)}`;  // once per day, and the date never moves back
  e.seen += 1;
  if (e.type === 'learn') e.date = CDAY; else e.meta.confirmed = CDAY;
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
  if (target === 'global' && mode !== 'confirm' && mode !== 'retire' && mode !== 'update') return pput(type, kind, text, mode, o);
  const domain = target === 'owner' ? ['owner'] : [...SHARED, 'pillar'];
  if (mode === 'confirm' || mode === 'retire' || mode === 'update') {
    const e = find(ref, domain);
    if (!e) die(4, `kaito-mem: no entry ${ref}; copy its id from kaito-mem.sh where or show`);
    if (mode === 'retire') { archive(e, 'retired'); return done(`retired ${idOf(e)}`); }
    if (mode === 'confirm') { const r = confirm(e, e.kind); return done(r); }
    if (e.src === 'pillar') {
      const why = gate(text) || codeGate(text); if (why) { say(`rejected: ${why}`); return 65; }
      if (norm(e.text) === norm(text)) return done(confirm(e, e.kind));
      return done(pupdate(e, e.type, e.kind, text), e.kind);
    }
    if (!E.KM_FORCE) { const why = gate(text); if (why) { say(`rejected: ${why}`); return 65; } }
    const doc = e.doc.kind === 'old' ? load('project') : e.doc;
    if (norm(e.text) === norm(text)) return done(confirm(e, e.kind));  // a retried update: this entry has the text
    return done(update(e, doc, e.type, e.kind, text, o), e.kind);
  }
  if (!text) die(2, 'kaito-mem: nothing to save');
  if (mode !== 'learn' && !E.KM_FORCE) { const why = gate(text); if (why) { say(`rejected: ${why}`); return 65; } }
  const doc = load(target);
  const own = target === 'project' ? ['project', 'old'] : [target];
  const types = type === 'fact' ? ['fact'] : ['learn', 'rule'];
  const homeScope = o.scope || home(target);
  // fits: an entry in this write's scope. A project or global write also reaches global.md's unscoped entries.
  const fits = (e) => scopeKey(e) === homeScope || (e.src === 'global' && !e.meta.scope && (homeScope === 'project' || homeScope === 'global'));
  const reach = target === 'project' ? SHARED : own;
  const exact = (ts) => { const n = norm(text); return [...own, ...reach].flatMap(live).find((e) => ts.includes(e.type) && fits(e) && norm(e.text) === n); };
  if (mode === 'learn') {  // an explicit confirmation: the same text again counts every time
    const e = exact(['learn']);
    if (e) { e.seen += 1; if (TODAY > e.date) e.date = TODAY; touch(e); return done(`confirmed ${idOf(e)}`, kind); }
  }
  if (mode === 'auto') {
    if (E.KM_REPLACES) {  // the named entry first; a retry finds the new text already saved
      // a correction may name the stale fact it replaces
      const old = find(E.KM_REPLACES, target === 'owner' ? ['owner'] : SHARED, kind === 'correction' ? [...types, 'fact'] : types);
      if (old && norm(old.text) === norm(text)) return done(confirm(old, kind));
      if (old) return done(update(old, doc, type, kind, text, o), kind);
      const again = exact(types);
      if (again) return done(confirm(again, kind));
      die(4, `kaito-mem: --replaces found no entry "${E.KM_REPLACES}"; nothing was saved`);
    }
    const hit = exact(types);  // the same text in the same scope confirms it
    if (hit) return done(confirm(hit, kind));
  }
  if (mode === 'auto' || mode === 'learn') {
    if (o.topic) {
      const t = own.flatMap(live).find((e) => types.includes(e.type) && e.meta.topic === o.topic && scopeKey(e) === homeScope);
      if (t) return done(update(t, doc, type, kind, text, o), kind);
    }
  }
  if (mode === 'auto') {
    let best = null, bs = 0;
    for (const e of reach.flatMap(live)) {
      if (!types.includes(e.type) || !fits(e)) continue;
      const s = overlap(text, e.text);
      if (s > bs) { best = e; bs = s; }
    }
    if (best && bs >= 0.8) return done(confirm(best, kind));
  }
  const gone = kind === 'correction' && mode === 'auto' ? contradicted(text, own.flatMap(live).filter(fits), o.topic) : [];
  const e = fresh(doc, type, kind, text, gone.length ? { ...o, supersedes: idOf(gone[0]) } : o);
  doc.entries.push(e); doc.dirty = true;
  if (gone.length) {
    for (const x of gone) archive(x, 'superseded', idOf(e));
    return done(`saved ${idOf(e)} superseded ${gone.map(idOf).join(' ')}`, kind);
  }
  return done(`saved ${idOf(e)}`, kind);
}

// pput: a global write. It lands in preferences.md as one prose line, after the write gate and the code check (--force
// skips neither). The same text, or 80% of the same words (auto), confirms the line instead.
const bump = (e) => { e.seen += 1; if (e.type === 'learn') { if (CDAY > e.date) e.date = CDAY; } else if (CDAY > (e.meta.confirmed || '')) e.meta.confirmed = CDAY; touch(e); };
function scoped1(text, scope) {
  const s = (scope || '').split(',').filter((x) => x && x !== 'global' && x !== 'project');
  if (!s.length) return text;
  const say1 = (x) => (x.startsWith('skill:') ? `the ${x.slice(6)} skill` : x.startsWith('tool:') ? x.slice(5) : `files matching ${x.slice(5)}`);
  return `When working with ${s.map(say1).join(' or ')}: ${text}`;
}
function padd(pillar, sec, type, text, src, replace = '') {
  const d = sideDoc();
  const id = PFX[type] + hash(norm(text), 8);
  for (const p of ['R', 'L', 'F']) delete d.data[p + id.slice(1)];
  d.data[id] = { seen: 1, help: 0, harm: 0, confirmed: CDAY, src: src || '' };
  d.dirty = true; d.gain = true;
  pset(pillar, sec, text, replace);
  return `saved ${id}`;
}
function pupdate(old, type, kind, text) {
  const r = padd(old.doc.pillar, old.section || section(text), type, text, E.KM_SRC || (kind !== 'pillar' ? kind : ''), old.line);
  archive(old, 'superseded', r.slice(6));
  return `updated ${idOf(old)} -> ${r.slice(6)}`;
}
function pput(type, kind, raw, mode, o) {
  STRICT = true;
  if (!raw) die(2, 'kaito-mem: nothing to save');
  const why = gate(raw) || codeGate(raw);
  if (why) { say(`rejected: ${why}`); return 65; }
  const text = scoped1(raw, o.scope);
  const P = pdoc('preferences').entries, n = norm(text);
  const exact = () => P.find((e) => norm(e.text) === n);
  if (E.KM_REPLACES) {
    const old = find(E.KM_REPLACES, ['pillar']);
    if (old && norm(old.text) === n) return done(confirm(old, kind));
    if (old) return done(pupdate(old, type, kind, text), kind);
    const again = exact();
    if (again) return done(confirm(again, kind));
    die(4, `kaito-mem: --replaces found no line "${E.KM_REPLACES}"; nothing was saved`);
  }
  const hit = exact();
  if (hit && mode === 'learn') { bump(hit); return done(`confirmed ${idOf(hit)}`, kind); }  // an explicit learn counts every time
  if (hit) return done(confirm(hit, kind));
  if (mode === 'auto') {
    let best = null, bs = 0;
    for (const e of P) { const s = overlap(text, e.text); if (s > bs) { best = e; bs = s; } }
    if (best && bs >= 0.8) return done(confirm(best, kind));
  }
  return done(padd('preferences', section(text), type, text, o.src || kind), kind);
}

function scopeKinds(scope, owner) {
  if (owner) return scope === '' || scope === 'owner' ? ['owner'] : null;
  return { '': [...SHARED, 'pillar'], project: ['project', 'old'], global: ['global', 'pillar'] }[scope] || null;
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
  const e = find(ref, E.KM_DOMAIN === 'owner' ? ['owner'] : [...SHARED, 'pillar']);
  if (!e) die(4, `kaito-mem: no entry ${ref}; copy its id from kaito-mem.sh where or show`);
  // one vote per task and entry: a second vote in the same task replaces the first. kaito-mem.sh records the vote in
  // the ledger after the memory write landed, so a failed write leaves the lesson unvoted.
  const prev = quiet(() => ledger().voteOf(idOf(e), E.KM_SID || '')) || '';
  const n = { help: help(e), harm: harm(e) };
  if (prev === '+') n.help = Math.max(0, n.help - 1);
  if (prev === '-') n.harm = Math.max(0, n.harm - 1);
  if (v === '+') n.help += 1;
  if (v === '-') n.harm += 1;
  if (n.help !== help(e) || n.harm !== harm(e)) { e.meta.help = String(n.help); e.meta.harm = String(n.harm); touch(e); }
  return done(`voted ${idOf(e)} help=${help(e)} harm=${harm(e)}`);
}
// guard <ref> <by>: a check, checklist line or hook now enforces this entry. where stops loading it; show lists it.
function guard(ref, by) {
  STRICT = true;
  const v = (by || '').trim().replace(/\s+/g, '_');
  if (!ref || !v || v.length > 120 || /[<>]/.test(v)) die(2, 'usage: kaito-mem.sh guard <id> <enforced-by path or note> (at most 120 characters)');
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
  if (find(ref, arch ? SHARED : [...SHARED, 'pillar'], null, arch)) { say('shared'); return 0; }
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

// off: guarded, or the same lesson as a guarded one (the same text, or 80% of the same words in the same scope), such as
// a copy an older writer appended without the guard. The guard wins: where loads none of them.
let SHADOW = null;
const equiv = (a, b) => norm(a.text) === norm(b.text) || (scopeKey(a) === scopeKey(b) && overlap(a.text, b.text) >= 0.8);
function off(e) {
  if (guarded(e)) return true;
  if (!SHADOW) {
    const all = ['project', 'old', 'owner', 'global'].flatMap(live).filter((x) => x.type === 'learn' || x.type === 'rule');
    const gs = all.filter(guarded);
    SHADOW = new Set(gs.length ? all.filter((x) => !guarded(x) && gs.some((g) => equiv(g, x))) : []);
  }
  return SHADOW.has(e);
}

// body: rules, then up to ten learnings, then facts newest first, one per topic. Global rules and learnings are not
// here: they live in the pillars, which kaito-mem.sh pillars load prints. Each item has a group (g) and a pick order
// (p): emit chooses by p within the budget, then prints in list order.
function body(ok) {
  const P = [...live('project'), ...live('old')], O = live('owner');
  const pick = (xs, t) => xs.filter((e) => e.type === t && !off(e) && ok(e));
  const items = [];
  let hidden = 0;
  const rules = [...pick(P, 'rule'), ...pick(O, 'rule')];
  for (const e of rules.slice(0, RULES)) items.push({ l: line(e), entry: true, id: idOf(e), g: 'rule', p: 0 });
  if (rules.length > RULES) items.push({ l: `rules_more: ${rules.length - RULES}; kaito-mem.sh show --type rule`, g: 'rule', p: 0 });
  const lead = (e) => (e.kind === 'correction' && e.meta.supersedes && age(e.date) <= 14 ? 1 : 0);  // a fresh superseding correction first
  const lp = [...pick(P, 'learn'), ...pick(O, 'learn')].sort((x, y) => lead(y) - lead(x) || rank(x, y));
  const np = Math.min(lp.length, LEARN_P);
  hidden += lp.length - np;
  for (const e of lp.slice(0, np)) items.push({ l: line(e), entry: true, id: idOf(e), g: 'learn', p: 2 });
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
  const fo = one(pick(O, 'fact')), fp = one(pick(P, 'fact'));
  for (const e of [...fo, ...fp]) items.push({ l: line(e), entry: true, g: 'fact', p: 3 });
  return { items, hidden };
}
// budget: memory.where_bytes (default 6000); the session hook's where uses memory.hook_bytes (default 2400)
function budget() {
  let b = Number(E.KM_BYTES) || 0;
  const key = E.KM_HOOK ? 'hook_bytes' : 'where_bytes';
  if (!b && E.KM_CONFIG) {
    try { b = Number(JSON.parse(fs.readFileSync(E.KM_CONFIG, 'utf8'))?.memory?.[key]) || 0; } catch { b = 0; }
  }
  return b >= 1000 ? b : E.KM_HOOK ? 2400 : 6000;
}
const cut = (l, n) => { if (Buffer.byteLength(l) <= n) return l; let t = l.slice(0, n - 3); while (Buffer.byteLength(t) > n - 3) t = t.slice(0, -1); return t + '...'; };
// emit: the header (each field line cut to MAXLINE), then the items that fit in the budget, the more: line included. The
// header is held to the budget too: the path lines always print, other header lines while they fit, the rest are
// counted in the more: line. Rules take at most half of the room and rules with learnings at most 80%, so facts always
// get some. A line that does not fit is skipped, not the end: a shorter one after it may still fit.
function emit(head, { items, hidden }) {
  const size = (l) => Buffer.byteLength(l) + 1;
  const B = budget() - 100;  // 100: the more: line
  const KEEP = /^(slug|project_file|indexed|owner|owner_file)=/;
  let hb = head.filter((l) => KEEP.test(l)).reduce((a, l) => a + size(l), 0), hdrop = 0;
  const hl = [];
  for (const l0 of head) {
    if (KEEP.test(l0)) { hl.push(l0); continue; }  // paths stay whole: scripts read them
    const l = cut(l0, MAXLINE);
    if (hb + size(l) > B) { hdrop++; continue; }
    hb += size(l); hl.push(l);
  }
  const room = B - hb;
  const caps = { rule: Math.floor(room * 0.5), learn: Math.floor(room * 0.8) };
  let all = 0, rules = 0, rl = 0;
  const chosen = new Set();
  for (const x of items.map((x, i) => ({ x, i })).sort((a, b) => a.x.p - b.x.p || a.i - b.i)) {
    const n = size(x.x.l);
    if (all + n > room) continue;
    if (x.x.g === 'rule' && rules + n > caps.rule) continue;
    if (x.x.g !== 'fact' && rl + n > caps.learn) continue;
    all += n; if (x.x.g === 'rule') rules += n; if (x.x.g !== 'fact') rl += n;
    chosen.add(x.i);
  }
  const shown = items.filter((x, i) => chosen.has(i));
  const out = [...hl, ...shown.map((x) => x.l)];
  const more = hidden + items.filter((x, i) => x.entry && !chosen.has(i)).length;
  if (hdrop) out.push(`more: ${hdrop} header lines${more ? ` and ${more} entries` : ''} not shown; kaito-mem.sh where prints them`);
  else if (more) out.push(`more: ${more} entries not shown; kaito-mem.sh show [--topic <t>] lists them`);
  if (out.length) process.stdout.write(out.join('\n') + '\n');
  return shown.filter((x) => x.id).map((x) => x.id);  // the learnings and rules printed
}

// within <p>: p, with links resolved as far as it exists, is inside the memory folder
function within(p) {
  let root;
  try { root = fs.realpathSync(M); } catch { return false; }
  let q = path.resolve(p);
  const tail = [];
  for (;;) {
    try { fs.lstatSync(q); break; } catch { tail.unshift(path.basename(q)); const up = path.dirname(q); if (up === q) return false; q = up; }
  }
  let r;
  try { r = fs.realpathSync(q); } catch { return false; }
  const full = path.join(r, ...tail);
  return full === root || full.startsWith(root + path.sep);
}
const isLink = (p) => { try { return fs.lstatSync(p).isSymbolicLink(); } catch { return false; } };

const CONFLICT = /( \d+\.md$| \(\d+\)\.md$|conflicted copy|\.sync-conflict-)/i;
function conflicts() {
  const hits = [];
  const dirs = [[M, ''], [M && path.join(M, 'projects'), 'projects/'], [PDIR, 'handoff/']];
  if (FILES.owner) dirs.push([path.dirname(FILES.owner), 'owner/']);
  for (const [d, pre] of dirs) {
    if (!d) continue;
    let names = [];
    try { names = fs.readdirSync(d); } catch { continue; }
    for (const n of names.sort()) if (CONFLICT.test(n)) hits.push(pre + n);
  }
  return hits;
}

// tracked: the pillar lines the sidecar counts (the ones saved, migrated, voted or confirmed through kaito-mem.sh)
const tracked = () => (FILES.owner ? [] : live('pillar').filter((e) => e.tracked || e.mod));
function learnings() { return [...['project', 'old', 'owner', 'global'].flatMap(live), ...tracked()].filter((e) => e.type === 'learn' && !off(e)); }
// A rule that reads like a mechanical check (a command, a path glob, always/never, before a commit), or one broken
// although it was loaded (harm >= 1), is a candidate for the next rung: a skill checklist line, a script or a hook.
const MECH = /`[^`]+`|\b(npm|pnpm|yarn|bun|npx|node|sh|bash|git|make|cargo|go|python3?|pytest|pip|uv|docker|kubectl)\s+[a-z][a-z-]+|\*\*?\/|\/\*|\balways run\b|\bnever\b|\bbefore (commit|committing|push|pushing|merge|merging|release|releasing|deploy|deploying)\b/i;
function guardable() {
  return ['project', 'old', 'owner', 'global'].flatMap(live).filter((e) => e.type === 'rule' && !off(e) && (MECH.test(e.text) || harm(e) >= 1));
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
const SID = E.KM_SID || '', OWNER = E.KM_OWN || '';
const SCOPE = { sid: SID, owner: OWNER };  // whose inbox items and task this caller sees
const short = (t, n) => (t.length > n ? t.slice(0, n - 3).trimEnd() + '...' : t);
const MISS = (d) => [`closeout_missed: a task started ${d} has no recorded closeout and may still be running`,
  'closeout_backfill: if this session did that task, capture its lessons now (kaito-mem.sh capture <kind>); this task still ends with its own closeout'];

function where() {
  const head = (E.KM_HEAD || '').split('\n').filter(Boolean);
  const miss = E.KM_START ? quiet(() => ledger().start({ sid: SID, routed: E.KM_START !== 'hook', owner: OWNER })) : '';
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
  const gn = live('global').length;
  if (gn) head.push(`global: ${gn} entries in global.md belong in the pillars; run kaito-mem.sh global migrate`);
  const ids = emit(head, body(inDefault));
  quiet(() => ledger().addIds(ids, SID));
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
  quiet(() => ledger().route(what === 'skill', SID, OWNER));  // a chosen skill starts or marks a routed task; a file or tool only marks
  const b = body(ok);
  if (b.items.length) { const ids = emit([], b); quiet(() => ledger().addIds(ids, SID)); }
  return 0;
}
function describe(e) {
  const bits = [`[${idOf(e)}]`, fileName(e.src, e), e.type === 'learn' ? `learn ${e.kind}` : e.type, `seen=${e.seen}`, `help=${help(e)}`, `harm=${harm(e)}`];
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
  if (!topic) for (const e of tracked()) if (!type || e.type === type) say(describe(e));
  return 0;
}
const slugOf = (h) => (h || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
// restorePillar: a forgotten pillar line goes back to its pillar and section through a pset step. The archive keeps its
// copy until the line is in the pillar: kaito-mem.sh runs the restore a second time, which finds the line and drops it.
function restorePillar(e) {
  const id = idOf(e), pillar = PILLARS.find((p) => e.meta.src === `handoff-${p}`) || 'preferences';
  const twin = pdoc(pillar).entries.find((x) => norm(x.text) === norm(e.text));
  if (twin) {
    e.gone = true; e.doc.dirty = true; e.doc.lose = true;
    if (twin.seen === e.seen && help(twin) === help(e) && harm(twin) === harm(e) && conf(twin) === conf(e)) return done(`restored ${id}`);
    twin.seen += e.seen;
    if (help(e)) twin.meta.help = String(help(twin) + help(e));
    if (harm(e)) twin.meta.harm = String(harm(twin) + harm(e));
    touch(twin);
    return done(`restored ${id} into ${idOf(twin)}`);
  }
  const heads = [...(readText(path.join(PDIR, `${pillar}.md`)) || '').matchAll(/^##\s+(.+?)\s*$/gm)].map((m) => m[1]);
  const sec = heads.find((h) => slugOf(h) === e.meta.section) || (pillar === 'preferences' ? section(e.text) : heads[0]);
  if (!sec) die(1, `kaito-mem: ${pillar}.md has no section to restore ${id} to`);
  const d = sideDoc();
  for (const p of ['R', 'L', 'F']) delete d.data[p + id.slice(1)];
  d.data[id] = { seen: e.seen, help: help(e), harm: harm(e), confirmed: conf(e) || '', src: e.type === 'learn' ? e.kind : '' };
  d.dirty = true; d.gain = true;
  pset(pillar, sec, e.meta.inferred ? `${e.text} (inferred)` : e.text);
  return done(`restored ${id} to ${pillar}.md#${sec}`);
}
function archiveCmd(sub, ref) {
  const kinds = FILES.owner ? ['owner', 'project', 'global'] : ['project', 'global', 'pillar'];  // pillar: forgotten pillar lines
  if (sub === 'list') {
    for (const k of kinds) for (const e of (load(k, true)?.entries || []).filter(isEntry)) say(describe(e));
    return 0;
  }
  if (sub !== 'restore' || !ref) die(2, 'usage: kaito-mem.sh archive list | archive restore <id>');
  STRICT = true;
  const e = find(ref, E.KM_DOMAIN === 'owner' ? ['owner'] : kinds, null, true);
  if (!e) die(4, `kaito-mem: no archived entry ${ref}; see kaito-mem.sh archive list`);
  if (e.src === 'pillar') return restorePillar(e);
  const doc = load(e.src === 'old' ? 'project' : e.src);
  const back = { ...e, doc, mod: true, gone: false, n: doc.entries.length, meta: { ...e.meta } };
  for (const k of ['archived', 'why', 'by']) delete back.meta[k];
  e.gone = true; e.doc.dirty = true; e.doc.lose = true;
  const twin = doc.entries.filter(isEntry).find((x) => same(x, back));
  if (!twin) { doc.entries.push(back); doc.dirty = true; doc.gain = true; return done(`restored ${idOf(back)}`); }
  // the live file already has it: a retry of this restore (the same record) or the same lesson saved again (merged)
  const retry = idOf(twin) === idOf(back) && twin.seen === back.seen && help(twin) === help(back) && harm(twin) === harm(back) && conf(twin) === conf(back);
  if (retry) return done(`restored ${idOf(back)}`);
  twin.seen += back.seen;
  if (help(back)) twin.meta.help = String(help(twin) + help(back));
  if (harm(back)) twin.meta.harm = String(harm(twin) + harm(back));
  if (guarded(back) && !guarded(twin)) { twin.meta.status = 'guarded'; twin.meta['enforced-by'] = back.meta['enforced-by']; twin.meta.id = idOf(twin); }
  touch(twin); doc.gain = true;
  return done(`restored ${idOf(back)} into ${idOf(twin)}`);
}
function propose() {
  const text = (E.KM_TEXT || '').replace(/\s+/g, ' ').trim();
  const o = opts();
  if (!text && !o.topic) die(2, 'usage: kaito-mem.sh propose ["<text>"] [--topic <t>] [--scope <s>] (or the text on standard input)');
  const want = o.scope || 'project';
  const all = [...['owner', 'project', 'old', 'global'].flatMap(live), ...(FILES.owner ? [] : pdoc('preferences').entries)];
  const scored = all.map((e) => ({ e, s: text ? overlap(text, e.text) : 0, t: !!o.topic && e.meta.topic === o.topic }))
    .filter((x) => x.t || x.s >= 0.5)
    .sort((a, b) => (b.t - a.t) || (b.s - a.s) || newest(a.e, b.e)).slice(0, 5);
  for (const { e, s } of scored) say(`match: [${idOf(e)}] ${fileName(e.src, e)} ${e.type} overlap=${s.toFixed(2)}${e.meta.topic ? ` topic=${e.meta.topic}` : ''}: ${e.text}`);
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
      if (guarded(e) && !guarded(k2)) {  // the guard wins: the survivor keeps it and what enforces it
        k2.meta.id = idOf(k2); k2.meta.status = 'guarded'; k2.meta['enforced-by'] = e.meta['enforced-by'];
      }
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
      if (off(e)) continue;  // not loaded, so never confirmed: the record of what a check enforces stays
      if ((e.type === 'learn' && e.seen === 1 && !help(e)) || (e.type === 'fact' && !e.meta.topic)) {
        archive(e, 'old');
        acts.push(`old: archive [${idOf(e)}], not confirmed since ${c}: ${e.text}`);
      }
    }
  }
  const gone = [];  // orphan files to remove after their archive is written
  if (!FILES.owner && M) {
    const ix = rawDoc(path.join(M, 'MEMORY.md'));
    ix.lose = true;
    const keepLines = [];
    const done1 = new Set([...docs.keys()]);  // a file planned once: this project's own files are never orphans
    for (const l of ix.lines) {
      const m = l.match(/^- projects\/(.+?\.md)(?: (.*))?$/);
      if (!m) { keepLines.push(l); continue; }
      // only a plain file name directly in projects/, inside the memory folder after links are resolved
      const f = path.join(M, 'projects', m[1]);
      if (!/^[A-Za-z0-9][A-Za-z0-9._-]*\.md$/.test(m[1]) || !within(f)) { acts.push(`index: skip "${l}", not a file name inside projects/`); keepLines.push(l); continue; }
      if (!fs.existsSync(f)) { acts.push(`index: drop "${l}", its file is gone`); ix.dirty = true; continue; }
      const where = m[2] || '';
      if ((where.startsWith('/') || /^[A-Za-z]:[\\/]/.test(where)) && !fs.existsSync(where)) {
        const a = path.join(M, 'projects', '.archive', m[1]);
        if (orphans && (done1.has(f) || done1.has(a))) { acts.push(`orphan: projects/${m[1]} is listed twice or is this project's file; left as it is`); keepLines.push(l); continue; }
        if (orphans && (fs.lstatSync(f).isSymbolicLink() || !within(a) || isLink(a))) { acts.push(`orphan: projects/${m[1]} or its archive is a link; left as it is`); keepLines.push(l); continue; }
        if (orphans) {
          done1.add(f); done1.add(a);
          const lines = (readText(f) || '').split('\n').filter((x) => x.trim()).map((x) => x.replace(/\r$/, ''));
          const ad = rawDoc(a); ad.lines.push(...lines.filter((x) => !ad.lines.includes(x))); ad.dirty = true; ad.gain = true;
          gone.push(f);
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
    if (kept.length !== log.lines.length) { acts.push(`log: drop ${log.lines.length - kept.length} learning.log lines older than 90 days`); log.lines = kept; log.dirty = true; log.lose = true; }
  }
  for (const c of conflicts()) acts.push(`conflict: ${c} is a sync conflict copy; merge it by hand, then delete it`);
  for (const a of acts) say(a);
  const changes = acts.filter((a) => !a.startsWith('conflict:') && !/^index: skip|left as it is$/.test(a) && !(a.startsWith('orphan:') && !orphans)).length;
  if (!changes) { say('compact: nothing to change'); return 0; }
  if (!apply) { say(`compact: ${changes} changes; run kaito-mem.sh compact --apply to make them`); return 0; }
  for (const d of [...docs.values(), ...raws.values()]) {
    if (d.dirty && !d.arch && d.existed && !d.f.includes(`${path.sep}.archive${path.sep}`)) fs.copyFileSync(d.f, `${d.f}.bak`);
  }
  for (const f of gone) fs.copyFileSync(f, `${f}.bak`);  // an orphan file is removed, so it keeps a .bak too
  return done(`compact: ${changes} changes made; the old files are kept as .bak`);
}

// gmigrate plan|apply: move every live global.md entry into the pillars. plan prints a pset step for each line to add
// (kaito-mem.sh runs them); apply then matches each entry to its line, adds its counters to the sidecar and archives
// global.md whole as .archive/global-<date>.md. Rules, corrections and preferences go to preferences.md, facts to
// founder.md "Machine and tools". An entry with the same text as a line, or 80% of its words, merges into it.
function gmigrate(phase) {
  STRICT = phase === 'apply';
  delete E.KM_SECTION;  // each entry finds its own section
  const gd = load('global');
  if (!gd || !gd.existed) { say('global migrate: nothing to migrate; there is no global.md'); return 0; }
  const planned = { founder: [], preferences: [] };
  const map = [];
  for (const e of gd.entries.filter(isEntry)) {
    const pillar = e.type === 'fact' ? 'founder' : 'preferences';
    const text = scoped1(e.text, e.meta.scope);
    const pool = [...pdoc(pillar).entries, ...planned[pillar]];
    let m = pool.find((x) => norm(x.text) === norm(text)), how = 'moved';
    if (!m) {
      let bs = 0, b = null;
      for (const x of pool) { const sc = overlap(text, x.text); if (sc > bs) { bs = sc; b = x; } }
      if (bs >= 0.8) { m = b; how = 'merged'; }
    }
    if (!m) {
      const why = codeGate(text);
      if (why) { map.push({ e, why }); continue; }
      m = { text, section: pillar === 'founder' ? 'Machine and tools' : section(text), pillar, planned: true };
      planned[pillar].push(m);
    }
    map.push({ e, m, how, pillar });
  }
  if (phase === 'plan') {
    for (const x of [...planned.founder, ...planned.preferences]) pset(x.pillar, x.section, x.text);
    flush();
    return 0;
  }
  const rel = (f) => path.relative(M, f);
  let dst = path.join(M, '.archive', `global-${TODAY}.md`);
  for (let i = 2; fs.existsSync(dst); i++) dst = path.join(M, '.archive', `global-${TODAY}-${i}.md`);
  const ord = { fact: 0, learn: 1, rule: 2 };
  const agg = new Map();
  let moved = 0, merged = 0, kept = 0;
  for (const x of map) {
    if (x.why || x.m.planned) {
      kept++;
      say(`not moved [${idOf(x.e)}]: ${x.why || 'the pillar refused the line'}; it stays in ${rel(dst)}: ${short(x.e.text, 80)}`);
      continue;
    }
    if (!agg.has(x.m)) agg.set(x.m, []);
    agg.get(x.m).push(x.e);
    if (x.how === 'merged') merged++; else moved++;
    say(`${x.how} [${idOf(x.e)}] -> ${x.pillar}.md ${x.m.section || ''}`.trimEnd());
  }
  for (const [p, es] of agg) {
    const t = es.reduce((a, e) => (ord[e.type] > ord[a] ? e.type : a), p.tracked ? p.type : 'fact');
    const c = [p.tracked ? conf(p) : '', ...es.map(conf)].filter(Boolean).sort().pop() || TODAY;
    p.seen = (p.tracked ? p.seen : 0) + es.reduce((a, e) => a + e.seen, 0);
    p.meta.help = String((p.tracked ? help(p) : 0) + es.reduce((a, e) => a + help(e), 0));
    p.meta.harm = String((p.tracked ? harm(p) : 0) + es.reduce((a, e) => a + harm(e), 0));
    p.type = t; p.meta.id = PFX[t] + idOf(p).slice(1);
    const lk = es.find((e) => e.type === 'learn');
    if (lk && (!p.tracked || p.kind === 'pillar')) p.kind = lk.kind;
    p.meta.src = p.meta.src || es.find((e) => e.meta.src)?.meta.src || (lk ? lk.kind : 'global');
    if (t === 'learn') p.date = c; else p.meta.confirmed = c;
    touch(p);
  }
  const ad = rawDoc(dst);
  ad.lines = gd.entries.map((e) => e.raw); ad.dirty = true; ad.gain = true;
  plan.push(`rm\t${FILES.global}`);
  return done(`global migrate: ${map.length} entries, ${moved} moved, ${merged} merged, ${kept} not moved; global.md is now ${rel(dst)}`);
}

// ledger close|status|closeout <result>|inbox add|list|drop <n>|clear
// DEST: where each kind of new fact goes, printed by every closeout so no reference file is read for it
const DEST = ['destinations: one home per kind of new fact',
  '  rule or correction: preferences.md; printf \'%s\' "<text>" | kaito-mem.sh capture correction global',
  '  repo fact: the project file; kaito-mem.sh note project "<text>"',
  '  change in what is open: state.md; kaito-mem.sh pillars state --file <file>',
  '  entity change: entities.md; kaito-mem.sh pillars set entities "<section>" "<line>"',
  '  wording habit: voice.md; kaito-mem.sh pillars set voice "<section>" "<line>"'];
function lessonsByOverlap(text) {
  let best = null, bs = 0;
  for (const e of [...['owner', 'project', 'old', 'global'].flatMap(live), ...(FILES.owner ? [] : pdoc('preferences').entries)]) {
    if ((e.type !== 'learn' && e.type !== 'rule') || off(e)) continue;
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
  const all = [...['owner', 'project', 'old', 'global'].flatMap(live), ...tracked()];
  const un = L.unvoted(SID).map((id) => [id, all.find((e) => idOf(e) === id)]).filter(([, e]) => e);
  if (un.length) {
    say('vote: lessons loaded for this task; kaito-mem.sh vote <id> + if it helped, - if it misled you, 0 if it did not matter (unvoted ones stay as they are)');
    for (const [id, e] of un.slice(0, 8)) say(`  [${id}] ${short(e.text, 100)}`);
    if (un.length > 8) say(`  and ${un.length - 8} more; kaito-mem.sh closeout status lists them`);
  }
  const items = L.inbox(SCOPE);
  if (items.length) {
    const sc = `${SID ? ` --session ${SID}` : ''}${OWNER ? ` --owner ${OWNER}` : ''}`;
    say(`inbox: ${items.length} possible correction${items.length > 1 ? 's' : ''} from the user's prompts; capture each lasting one with printf '%s' "<what to do instead>" | kaito-mem.sh capture correction --src correction, then kaito-mem.sh inbox clear${sc} (inbox drop <n>${sc} drops a false one)`);
    for (const l of inboxLines(items.slice(0, 5))) say(l);
    if (items.length > 5) say(`  and ${items.length - 5} more; kaito-mem.sh inbox list shows them`);
  }
  if ((un.length || items.length) && E.KM_SELF) say(`kaito-mem.sh: ${E.KM_SELF}`);
}
function ledgerCmd(sub, op, arg) {
  const L = ledger();
  switch (sub) {
    case 'close': quiet(() => L.close(SID)); return 0;
    case 'status': for (const l of L.status(SID, OWNER)) say(l); return 0;
    case 'closeout': quiet(() => L.close(SID)); say(op); if (op !== 'skipped') for (const l of DEST) say(l); quiet(() => review(L)); return 0;
    case 'voted': quiet(() => L.voted(op, arg, SID)); return 0;  // after a vote landed in memory (kaito-mem.sh)
    case 'inbox':
      if (op === 'add') {
        const x = detect(E.KM_TEXT || '');
        say(x && L.inboxAdd(x, SID, OWNER) ? 'added' : 'nothing to add');
        return 0;
      }
      if (op === 'list' || !op) {
        if (E.KM_ALL) {  // everything on this machine for this project, each item labelled with its session and owner
          const all = L.inbox(null);
          if (!all.length) say('inbox: empty');
          all.forEach((x, i) => say(`  ${i + 1}. ${x.date} [session ${x.sid || '-'}, owner ${x.owner || '-'}] ${x.text}`));
          return 0;
        }
        const items = L.inbox(SCOPE); if (!items.length) say('inbox: empty'); for (const l of inboxLines(items)) say(l); return 0;
      }
      if (op === 'drop') { if (!L.inboxDrop(Number(arg), SCOPE)) die(2, 'usage: kaito-mem.sh inbox drop <n> (a number from inbox list, with the same --session and --owner)'); say(`dropped ${arg}`); return 0; }
      if (op === 'clear') { L.inboxClear(SCOPE); say('cleared'); return 0; }
      die(2, 'usage: kaito-mem.sh inbox list [--all]|add|drop <n>|clear');
      break;
    default: die(2, 'usage: kaito-memory ledger close|status|closeout <result>|voted <id> <v>|inbox ...');
  }
  return 0;
}

// ---- main ----------------------------------------------------------------------------------------------------------
// stale: of the names and ids on stdin (KM_TEXT, one per line), print each one an archived superseded entry names:
// <name>\t<that entry's id>\t<the id that replaced it>. The PreToolUse hook asks before a write to it.
function stale() {
  const T = [...new Set((E.KM_TEXT || '').split('\n').map((t) => t.trim()).filter((t) => t.length >= 6))].slice(0, 10);
  const arch = ['project', 'global', ...(FILES.owner ? ['owner'] : [])].flatMap((k) => (load(k, true)?.entries || []).filter((e) => isEntry(e) && e.meta.why === 'superseded'));
  const cur = ['project', 'old', 'global', ...(FILES.owner ? ['owner'] : [])].flatMap(live);
  for (const t of T) {
    const l = t.toLowerCase();
    if (cur.some((e) => e.text.toLowerCase().includes(l))) continue;  // a live entry still names it: current, not stale
    const h = arch.find((e) => e.text.toLowerCase().includes(l));
    if (h) say(`${t}\t${idOf(h)}\t${h.meta.by || ''}`);
  }
  return 0;
}
function main(argv) {
  const [cmd, a, b, c, d] = argv;
  switch (cmd) {
    case 'where': return where();
    case 'stale': return stale();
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
    case 'gmigrate': return gmigrate(a === 'apply' ? 'apply' : 'plan');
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
