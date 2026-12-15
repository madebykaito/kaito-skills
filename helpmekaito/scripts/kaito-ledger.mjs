// Per-machine closeout state, shared by kaito-memory.mjs (through kaito-mem.sh) and kaito-hook.mjs. Nothing here
// touches the memory folder. Files, beside each other in $KAITO_HOME/closeout/:
//   <slug>         one line per routed task, "<date> open|closed|missed", or "<date> <session tag> open|closed|missed"
//                  for a task a host session started (older copies wrote the first form only)
//   <slug>.task    JSON {v: 2, tasks: {<session id, or - for none>: task}}: start, entry ids `where` printed, votes,
//                  routed, state, owner. Older copies kept one task object here; it is read as that task.
//   <slug>.inbox   possible corrections from the user's prompts, "<date><TAB><session or -><TAB><owner or -><TAB><excerpt>"
//                  (older copies: "<date><TAB><excerpt>")
//   sessions.json  session id -> the <slug> file its SessionStart hook opened, so later hooks skip the slug lookup
// Each session has its own task: a second session in the same project never marks the first one missed, and its
// closeout, votes and Stop marker are its own. A caller with no session id uses the session-less task, or the newest
// open task started within the reuse window. Writes take <slug>.lock, so two sessions never lose each other's update.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export const WINDOW_MIN = 15;
const MAX_IDS = 40, MAX_INBOX = 20, MAX_SESSIONS = 30, MAX_TASKS = 20, EXCERPT = 200;

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const SID = /^[A-Za-z0-9._-]{1,128}$/;
const day = (s) => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 864e5;
const pad = (n) => String(n).padStart(2, '0');
const localDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const tagOf = (sid) => (sid ? 's' + crypto.createHash('sha1').update(sid).digest('hex').slice(0, 8) : '');

// clock: KAITO_NOW (an ISO date and time) fixes both; KAITO_TODAY alone gives a date with no time, so the
// reuse window is off (tests and backfills that only set the day keep the old one-start-one-task behavior).
// KM_TODAY is the date kaito-mem.sh works with; the time is still the real one.
export function clock(env = process.env) {
  if (env.KAITO_NOW) {
    const d = new Date(env.KAITO_NOW);
    if (!isNaN(d)) return { ms: d.getTime(), date: env.KM_TODAY || env.KAITO_TODAY || env.KAITO_NOW.slice(0, 10) };
  }
  if (env.KAITO_TODAY) return { ms: null, date: env.KAITO_TODAY };
  const d = new Date();
  return { ms: d.getTime(), date: env.KM_TODAY || localDate(d) };
}

function readText(f) { try { return fs.readFileSync(f, 'utf8'); } catch { return null; } }
function writeAtomic(f, text) {
  fs.mkdirSync(path.dirname(f), { recursive: true });
  const tmp = `${f}.${process.pid}.tmp`;
  try { fs.writeFileSync(tmp, text); fs.renameSync(tmp, f); } catch (err) { try { fs.unlinkSync(tmp); } catch { /* gone */ } throw err; }
}
function readJson(f) { try { const v = JSON.parse(fs.readFileSync(f, 'utf8')); return v && typeof v === 'object' ? v : null; } catch { return null; } }
const lines = (f) => (readText(f) || '').split('\n').map((l) => l.replace(/\r$/, '')).filter(Boolean);
const sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);

// locked <dir> <fn>: run fn holding a mkdir lock. A lock older than 10 seconds is left over (a write takes
// milliseconds) and moved aside; after 2 seconds of waiting it throws, and the caller treats that as best effort.
export function locked(dir, fn) {
  const until = Date.now() + 2000;
  for (;;) {
    try { fs.mkdirSync(dir); break; } catch (err) {
      if (err.code === 'ENOENT') { fs.mkdirSync(path.dirname(dir), { recursive: true }); continue; }
      if (err.code !== 'EEXIST') throw err;
      try {
        if (Date.now() - fs.statSync(dir).mtimeMs > 10000) {
          const g = `${dir}.${process.pid}.stale`;
          fs.renameSync(dir, g); fs.rmSync(g, { recursive: true, force: true }); continue;
        }
      } catch { /* another writer moved it first */ }
      if (Date.now() > until) throw new Error('closeout state is busy');
      sleep(20);
    }
  }
  try { return fn(); } finally { try { fs.rmdirSync(dir); } catch { /* gone */ } }
}

// window: minutes a second start with no session id reuses an open task. closeout.window_minutes in config.json.
export function windowMin(config) {
  const c = readJson(config || '');
  const w = Number(c?.closeout?.window_minutes);
  return Number.isFinite(w) && w >= 0 ? w : WINDOW_MIN;
}
export function hooksOff(config) { return readJson(config || '')?.hooks === false; }

export class Ledger {
  constructor(co, { config = '', khome = '', env = process.env } = {}) {
    this.co = co; this.taskFile = `${co}.task`; this.inboxFile = `${co}.inbox`; this.lockDir = `${co}.lock`;
    this.config = config; this.khome = khome; this.now = clock(env);
  }
  // tasks: {key: task}. key is the session id, or '-' for a caller with none. A v1 file is its one task.
  tasks() {
    const j = readJson(this.taskFile);
    if (!j) return {};
    if (j.v === 2 && j.tasks && typeof j.tasks === 'object') return j.tasks;
    if (j.state) return { [j.sid && SID.test(j.sid) ? j.sid : '-']: { ...j, tag: j.tag ?? '', seq: 1, stopped: (j.stopped || []).includes(j.sid) } };
    return {};
  }
  saveTasks(ts) {
    const keep = Object.entries(ts).sort((a, b) => (b[1].state === 'open') - (a[1].state === 'open') || (b[1].seq || 0) - (a[1].seq || 0)).slice(0, MAX_TASKS);
    writeAtomic(this.taskFile, JSON.stringify({ v: 2, tasks: Object.fromEntries(keep) }) + '\n');
  }
  // edit: change the tasks under the lock, and write them only when they changed. Nothing is made for a project with
  // no closeout state unless make is set (a start).
  edit(fn, make = false) {
    if (!make && !fs.existsSync(this.taskFile) && !fs.existsSync(this.co)) return fn({});
    return locked(this.lockDir, () => {
      const ts = this.tasks(), before = JSON.stringify(ts);
      const r = fn(ts);
      if (JSON.stringify(ts) !== before) this.saveTasks(ts);
      return r;
    });
  }
  near(t) {
    const { ms } = this.now;
    return ms != null && t.ms != null && ms >= t.ms && ms - t.ms <= windowMin(this.config) * 6e4;
  }
  // mine: the key of the caller's task. With a session id: its own task, else the open session-less one. Without:
  // the open session-less task, else the newest open task (with near, only one started within the window), else the
  // newest task (a vote after the closeout), else '-'.
  mine(ts, sid, near = false) {
    if (sid) return ts[sid] ? sid : ts['-']?.state === 'open' ? '-' : sid;
    if (ts['-']?.state === 'open') return '-';
    const by = (a, b) => (b[1].seq || 0) - (a[1].seq || 0);
    const open = Object.entries(ts).filter(([, t]) => t.state === 'open' && (!near || this.near(t))).sort(by);
    if (open.length || near) return open.length ? open[0][0] : '-';
    const any = Object.entries(ts).sort(by);
    return any.length ? any[0][0] : '-';
  }
  seq(ts) { return Math.max(0, ...Object.values(ts).map((t) => t.seq || 0)) + 1; }
  task(sid = '') { const ts = this.tasks(); return ts[this.mine(ts, sid)] || null; }

  // start: a routed task (where task, where --skill) or a session (the SessionStart hook, routed=false).
  // Returns the date of an earlier routed task of the same caller that had no closeout, or ''.
  start({ sid = '', routed = true, owner = '' } = {}) {
    return this.edit((ts) => {
      const { ms, date } = this.now;
      if (sid) {
        let t = ts[sid];
        if (!(t && t.state === 'open') && ts['-']?.state === 'open' && this.near(ts['-'])) {  // adopt a session-less start
          t = ts['-']; delete ts['-']; t.sid = sid; ts[sid] = t;
        }
        if (t && t.state === 'open') {
          if (owner) t.owner = owner;
          if (routed && !t.routed) { t.routed = true; this.line('start', t); }
          if (!routed) this.session(sid);
          return '';
        }
        const n = { v: 2, seq: this.seq(ts), date, ms, sid, tag: tagOf(sid), ids: [], votes: {}, routed, state: 'open', owner };
        if (routed) this.line('start', n);
        ts[sid] = n;
        if (!routed) this.session(sid);
        return '';
      }
      const s0 = ts['-'];
      if (s0 && s0.state === 'open' && this.near(s0)) {
        if (owner) s0.owner = owner;
        if (routed && !s0.routed) { s0.routed = true; this.line('start', s0); }
        return '';
      }
      if (!(s0 && s0.state === 'open')) {  // a task some session started a moment ago: a skill or subagent ran where task again
        const k = this.mine(ts, '', true);
        if (k !== '-' && ts[k]) { const t = ts[k]; if (owner) t.owner = owner; if (routed && !t.routed) { t.routed = true; this.line('start', t); } return ''; }
      }
      let miss = '';
      if (s0 && s0.state === 'open') { s0.state = 'missed'; if (s0.routed) miss = this.line('miss', s0); }
      else miss = this.line('miss', { tag: '' });  // an open line an older copy left, with no task
      const n = { v: 2, seq: this.seq(ts), date, ms, sid: '', tag: '', ids: [], votes: {}, routed, state: 'open', owner };
      if (routed) this.line('start', n);
      ts['-'] = n;
      return miss;
    }, true);
  }

  // line start|miss|close <task>: the per-task line file. start adds the task's open line; miss and close change the
  // last open line with the task's tag. Returns the missed task's date on miss.
  line(how, t) {
    const ls = lines(this.co);
    const tag = t.tag || '';
    let i = ls.length - 1;
    for (; i >= 0; i--) { const w = ls[i].split(' '); if (w[w.length - 1] === 'open' && (w.length === 3 ? w[1] : '') === tag) break; }
    let miss = '';
    if (how === 'start') ls.push(tag ? `${this.now.date} ${tag} open` : `${this.now.date} open`);
    else if (i < 0) return '';
    else if (how === 'close') ls[i] = ls[i].replace(/ open$/, ' closed');
    else { ls[i] = ls[i].replace(/ open$/, ' missed'); miss = ls[i].split(' ')[0]; }
    const keep = how !== 'start' ? ls : ls.filter((l) => { const d = l.split(' ')[0]; return DATE.test(d) && day(this.now.date) - day(d) <= 28; });
    writeAtomic(this.co, keep.length ? keep.join('\n') + '\n' : '');
    return miss;
  }

  // route: a skill or file was chosen. The caller's open task becomes routed; with skill and none open a task starts.
  route(skill, sid = '', owner = '') {
    const r = this.edit((ts) => {
      const k = this.mine(ts, sid), t = ts[k];
      if (!(t && t.state === 'open')) return false;
      if (owner) t.owner = owner;
      if (!t.routed) { t.routed = true; this.line('start', t); }
      return true;
    });
    if (!r && skill) this.start({ sid, routed: true, owner });
  }
  close(sid = '') {
    this.edit((ts) => {
      const t = ts[this.mine(ts, sid)];
      if (t && t.state === 'open') { if (t.routed) this.line('close', t); t.state = 'closed'; }
      else if (!sid && !Object.keys(ts).length) this.line('close', { tag: '' });  // an older copy's open line
    });
  }
  addIds(ids, sid = '') {
    if (!ids.length) return;
    this.edit((ts) => {
      const t = ts[this.mine(ts, sid)];
      if (!t || t.state !== 'open') return;
      const have = new Set(t.ids || []);
      t.ids = [...(t.ids || []), ...ids.filter((x) => !have.has(x))].slice(-MAX_IDS);
    });
  }
  // the task a vote on id belongs to: the caller's open task when it loaded id
  voteTask(ts, id, sid) { const t = ts[this.mine(ts, sid)]; return t && (t.ids || []).includes(id) ? t : null; }
  voteOf(id, sid = '') { const t = this.voteTask(this.tasks(), id, sid); return t ? (t.votes || {})[id] || ((t.voted || []).includes(id) ? '?' : '') : ''; }
  voted(id, v, sid = '') {
    this.edit((ts) => { const t = this.voteTask(ts, id, sid); if (t) t.votes = { ...(t.votes || {}), [id]: v }; });
  }
  unvoted(sid = '') {
    const t = this.task(sid);
    return t ? (t.ids || []).filter((x) => !(x in (t.votes || {})) && !(t.voted || []).includes(x)) : [];
  }

  // gate: the Stop hook. True once per session while a routed task of this session is open.
  gate(sid) {
    if (!sid) return false;
    return this.edit((ts) => {
      const t = ts[sid];
      if (!t || t.state !== 'open' || !t.routed || t.stopped) return false;
      t.stopped = true;
      return true;
    });
  }
  end(sid) { if (sid) this.edit((ts) => { const t = ts[sid]; if (t && !t.ended) t.ended = this.now.date; }); }
  session(sid) {
    if (!this.khome) return;
    const f = path.join(this.khome, 'closeout', 'sessions.json');
    locked(`${f}.lock`, () => {
      const s = readJson(f) || {};
      s[sid] = { co: this.co, at: this.now.ms || 0 };
      const keep = Object.entries(s).sort((a, b) => (b[1]?.at || 0) - (a[1]?.at || 0)).slice(0, MAX_SESSIONS);
      writeAtomic(f, JSON.stringify(Object.fromEntries(keep)) + '\n');
    });
  }

  // The inbox. Each item keeps the session that saw it and that session's owner. A caller sees its own items: with a
  // session id, that session's (and older unscoped ones when it has no owner); without one, the items of its owner,
  // or with no owner the items no owner has. inbox(null) is everything, for a labelled listing.
  inboxAll() {
    const ts = this.tasks();
    return lines(this.inboxFile).map((l) => {
      const p = l.split('\t');
      if (p.length >= 4) { const sid = p[1] === '-' ? '' : p[1]; return { date: p[0], sid, owner: p[2] === '-' ? ts[sid]?.owner || '' : p[2], text: p.slice(3).join(' '), raw: l }; }
      const i = l.indexOf('\t');
      return { date: l.slice(0, i), sid: '', owner: '', text: l.slice(i + 1), raw: l };
    }).filter((x) => x.text && x.date);
  }
  static sees({ sid = '', owner = '' }, x) { return sid ? x.sid === sid || (!x.sid && x.owner === owner) : x.owner === owner; }
  inbox(scope = {}) { const all = this.inboxAll(); return scope ? all.filter((x) => Ledger.sees(scope, x)) : all; }
  inboxAdd(text, sid = '', owner = '') {
    const x = clean(text).slice(0, EXCERPT);
    if (!x) return false;
    return locked(`${this.inboxFile}.lock`, () => {
      const all = this.inboxAll();
      if (all.some((e) => e.text === x && e.sid === sid)) return false;
      const o = owner || (sid && this.tasks()[sid]?.owner) || '';
      const ls = [...all.map((e) => e.raw), `${this.now.date}\t${sid || '-'}\t${o || '-'}\t${x}`].slice(-MAX_INBOX);
      writeAtomic(this.inboxFile, ls.join('\n') + '\n');
      return true;
    });
  }
  // inboxKeep: rewrite the inbox without the caller's items that drop returns true for
  inboxKeep(scope, drop) {
    return locked(`${this.inboxFile}.lock`, () => {
      const all = this.inboxAll();
      let k = 0;
      const rest = all.filter((x) => !(Ledger.sees(scope, x) && drop(x, ++k)));
      if (rest.length === all.length) return false;
      if (rest.length) writeAtomic(this.inboxFile, rest.map((e) => e.raw).join('\n') + '\n');
      else try { fs.unlinkSync(this.inboxFile); } catch { /* gone */ }
      return true;
    });
  }
  inboxDrop(n, scope = {}) { return n >= 1 && n <= this.inbox(scope).length && this.inboxKeep(scope, (x, k) => k === n); }
  inboxClear(scope = {}) { this.inboxKeep(scope, () => true); }

  status(sid = '', owner = '') {
    const t = this.task(sid);
    const open = !!t && t.state === 'open';
    return [
      `open=${open ? 'yes' : 'no'}`,
      `routed=${t?.routed ? 'yes' : 'no'}`,
      `session=${t?.sid || '-'}`,
      `start=${t?.date || '-'}${t?.ms ? ' ' + new Date(t.ms).toTimeString().slice(0, 5) : ''}`,
      `loaded=${(t?.ids || []).join(' ')}`,
      `unvoted=${this.unvoted(sid).join(' ')}`,
      `inbox=${this.inbox({ sid, owner }).length}`,
    ];
  }
}

// sessionCo: the <slug> path a session's SessionStart hook opened. Only a plain file name in <khome>/closeout counts:
// sessions.json is a file on disk, not trusted to name a path.
export function sessionCo(khome, sid) {
  if (!khome || !sid) return '';
  const co = readJson(path.join(khome, 'closeout', 'sessions.json'))?.[sid]?.co;
  if (typeof co !== 'string' || path.dirname(co) !== path.join(khome, 'closeout') || !/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(path.basename(co))) return '';
  return co;
}

// ---- the correction detector ---------------------------------------------------------------------------------
// Secrets are cut out before anything is stored: the shapes kaito-mem.sh refuses, plus an email with a password after
// it and a whole private key block, replaced by [secret] (or the mark given). kaito-telemetry.mjs reuses them.
export const SECRETS = [
  /-----BEGIN[^\n-]*-----[\s\S]*?(?:-----END[^\n-]*-----|$)/g,
  /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\s*(?::|\/|\s+pass(?:word)?\s*[:=]?)\s*\S+/gi,
  /((["'])[A-Za-z0-9_.-]*(?:api[_ -]?key|token|passw(?:or)?d|pwd|secret)\2\s*[:=]\s*)(?:"(?:[^"\\\n]|\\.)+"|'(?:[^'\\\n]|\\.)+')/gi,  // "password": "x", to its closing quote
  /((?:api[_ -]?key|token|passw(?:or)?d|pwd|secret)\s*(?::|=|is\s))\s*\S+/gi,
  /(bearer\s+)[A-Za-z0-9._+/=-]{12,}/gi,
  /-----BEGIN[\s\S]*/g,
  /(?:sk-[A-Za-z0-9_-]{16,}|glpat-[A-Za-z0-9_-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\S+|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|eyJ[A-Za-z0-9_-]{10,}\.\S*)/g,
];
export function redact(s, mark = '[secret]') {
  let x = String(s);
  for (const re of SECRETS) x = x.replace(re, (m, keep) => (typeof keep === 'string' ? keep.trimEnd() + ' ' : '') + mark);
  return x.replace(/[A-Za-z0-9_+=-]{32,}/g, (m) => (/[0-9]/.test(m) && /[A-Za-z]/.test(m) ? mark : m));
}
function clean(s) { return redact(String(s)).replace(/\s+/g, ' ').trim(); }

// Phrasing a user corrects with. Each runs on one sentence at a time.
const START = [
  /^(no|nope|nah|wrong)\b[,.!:;-]/i,                     // "no, use pnpm"
  /^(don'?t|do not|never)\s+\w/i,                         // "don't touch the config"
  /^stop\s+(\w+ing|it|that|this)\b/i,                     // "stop adding comments", not "stop the server"
  /^(that'?s|this is|it'?s)\s+(wrong|not (right|what))/i,
];
const ANY = [
  /\bI (said|told you|asked( you)?( to| for)?)\b/i,
  /\byou (forgot|missed|ignored|broke|keep|didn'?t|did not|were supposed)\b/i,
  /\b(wrong|not|n't|still|same)\b[^.!?]{0,40}\bagain\b/i,  // "wrong file again", not "run it again"
  /\bagain\b[^.!?]{0,30}\b(wrong|broken|failing|forgot)\b/i,
  /\bnot\s+[\w.@/-]+\s*[,;]?\s*(use|but|it'?s|it is)\s+[\w.@/-]+/i,  // "not npm, use pnpm"
  /\b(use|it'?s)\s+[\w.@/-]+\s*,?\s+not\s+[\w.@/-]+/i,               // "use pnpm, not npm"
  /\b(use|do|try|put)\s[^.!?]{1,40}\binstead\b/i,
];
const NOT = /^(no (worries|problem|rush|thanks|thank you)|don'?t worry|never ?mind)\b/i;

// detect: an excerpt of the sentence that reads like a correction, at most 200 characters, or ''.
export function detect(prompt) {
  if (typeof prompt !== 'string' || !prompt.trim()) return '';
  let p = prompt.slice(0, 4000)
    .replace(/<pasted_content[\s\S]*?<\/pasted_content[^>]*>/gi, ' ')
    .replace(/<([a-z_-]+)[^>]*>[\s\S]*?<\/\1>/gi, ' ')
    .replace(/```[\s\S]*?```/g, ' ');
  p = p.trim();
  if (!p || p.startsWith('<') || p.startsWith('/')) return '';  // tool and agent reports, slash commands
  const sentences = p.split(/(?<=[.!?])\s+|\n+/).map((s) => s.replace(/^[\s>*"'-]+/, '').trim()).filter(Boolean).slice(0, 12);
  for (const s of sentences) {
    if (NOT.test(s)) continue;
    if (START.some((re) => re.test(s)) || ANY.some((re) => re.test(s))) return clean(s).slice(0, EXCERPT);
  }
  return '';
}
