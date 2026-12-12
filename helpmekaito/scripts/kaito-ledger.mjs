// Per-machine closeout state, shared by kaito-memory.mjs (through kaito-mem.sh) and kaito-hook.mjs. Nothing here
// touches the memory folder. Files, beside each other in $KAITO_HOME/closeout/:
//   <slug>         one line per routed task, "<date> open|closed|missed" (the format older copies wrote)
//   <slug>.task    JSON of the latest task: start, session id, entry ids `where` printed, votes, routed, state
//   <slug>.inbox   possible corrections from the user's prompts, "<date><TAB><excerpt>"
//   sessions.json  session id -> the <slug> file its SessionStart hook opened, so later hooks skip the slug lookup
import fs from 'node:fs';
import path from 'node:path';

export const WINDOW_MIN = 15;
const MAX_IDS = 40, MAX_INBOX = 20, MAX_SESSIONS = 30, EXCERPT = 200;

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const day = (s) => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 864e5;
const pad = (n) => String(n).padStart(2, '0');
const localDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

// clock: KAITO_NOW (an ISO date and time) fixes both; KAITO_TODAY alone gives a date with no time, so the
// reuse window is off (tests and backfills that only set the day keep the old one-start-one-task behavior).
export function clock(env = process.env) {
  if (env.KAITO_NOW) {
    const d = new Date(env.KAITO_NOW);
    if (!isNaN(d)) return { ms: d.getTime(), date: env.KM_TODAY || env.KAITO_TODAY || env.KAITO_NOW.slice(0, 10) };
  }
  if (env.KAITO_TODAY || env.KM_TODAY) return { ms: null, date: env.KM_TODAY || env.KAITO_TODAY };
  const d = new Date();
  return { ms: d.getTime(), date: localDate(d) };
}

function readText(f) { try { return fs.readFileSync(f, 'utf8'); } catch { return null; } }
function writeAtomic(f, text) {
  fs.mkdirSync(path.dirname(f), { recursive: true });
  const tmp = `${f}.${process.pid}.tmp`;
  try { fs.writeFileSync(tmp, text); fs.renameSync(tmp, f); } catch (err) { try { fs.unlinkSync(tmp); } catch { /* gone */ } throw err; }
}
function readJson(f) { try { const v = JSON.parse(fs.readFileSync(f, 'utf8')); return v && typeof v === 'object' ? v : null; } catch { return null; } }
const lines = (f) => (readText(f) || '').split('\n').map((l) => l.replace(/\r$/, '')).filter(Boolean);

// window: minutes a second start with no session id reuses an open task. closeout.window_minutes in config.json.
export function windowMin(config) {
  const c = readJson(config || '');
  const w = Number(c?.closeout?.window_minutes);
  return Number.isFinite(w) && w >= 0 ? w : WINDOW_MIN;
}
export function hooksOff(config) { return readJson(config || '')?.hooks === false; }

export class Ledger {
  constructor(co, { config = '', khome = '', env = process.env } = {}) {
    this.co = co; this.taskFile = `${co}.task`; this.inboxFile = `${co}.inbox`;
    this.config = config; this.khome = khome; this.now = clock(env);
  }
  task() { return readJson(this.taskFile); }
  save(t) { writeAtomic(this.taskFile, JSON.stringify(t) + '\n'); }

  // start: a routed task (where task, where --skill) or a session (the SessionStart hook, routed=false).
  // Returns the date of an earlier routed task that had no closeout, or ''.
  start({ sid = '', routed = true } = {}) {
    const t = this.task();
    const { ms, date } = this.now;
    const open = t && t.state === 'open';
    const w = windowMin(this.config) * 6e4;
    const near = open && ms != null && t.ms != null && ms >= t.ms && ms - t.ms <= w;
    const same = open && sid && t.sid === sid;
    if (same || (near && (!sid || !t.sid))) {
      if (sid && !t.sid) t.sid = sid;
      if (sid && !routed) t.last_sid = sid;
      if (routed && !t.routed) { t.routed = true; this.line('start'); }
      this.save(t);
      if (sid && !routed) this.session(sid);
      return '';
    }
    const miss = this.line(routed ? 'start' : 'miss');
    const last = !routed && sid ? sid : t?.last_sid || '';
    this.save({ v: 1, date, ms, sid: sid || last, last_sid: last, ids: [], voted: [], routed, state: 'open', stopped: t?.stopped || [] });
    if (sid && !routed) this.session(sid);
    return miss;
  }

  // line start|miss|close: the per-task line file. start marks an open line missed and adds today's; miss only
  // marks; close closes the open line. Returns the missed task's date on start and miss.
  line(how) {
    const ls = lines(this.co);
    const n = ls.length, last = n ? ls[n - 1] : '';
    let miss = '';
    if (/ open$/.test(last)) {
      if (how === 'close') ls[n - 1] = last.replace(/ open$/, ' closed');
      else { ls[n - 1] = last.replace(/ open$/, ' missed'); miss = last.split(' ')[0]; }
    } else if (how !== 'start') return '';
    if (how === 'start') ls.push(`${this.now.date} open`);
    const keep = how === 'close' ? ls : ls.filter((l) => { const d = l.split(' ')[0]; return DATE.test(d) && day(this.now.date) - day(d) <= 28; });
    writeAtomic(this.co, keep.length ? keep.join('\n') + '\n' : '');
    return miss;
  }

  // route: a skill or file was chosen. An open task becomes routed; with skill and no open task a new one starts.
  route(skill) {
    const t = this.task();
    if (t && t.state === 'open') {
      if (!t.routed) { t.routed = true; this.line('start'); this.save(t); }
      return;
    }
    if (skill) this.start({ routed: true });
  }
  close() {
    this.line('close');
    const t = this.task();
    if (t && t.state === 'open') { t.state = 'closed'; this.save(t); }
  }
  addIds(ids) {
    const t = this.task();
    if (!t || t.state !== 'open' || !ids.length) return;
    const have = new Set(t.ids || []);
    const add = ids.filter((x) => !have.has(x));
    if (!add.length) return;
    t.ids = [...(t.ids || []), ...add].slice(-MAX_IDS);
    this.save(t);
  }
  voted(id) {
    const t = this.task();
    if (!t || !(t.ids || []).includes(id) || (t.voted || []).includes(id)) return;
    t.voted = [...(t.voted || []), id];
    this.save(t);
  }
  unvoted() { const t = this.task(); return t ? (t.ids || []).filter((x) => !(t.voted || []).includes(x)) : []; }

  // gate: the Stop hook. True once per session while a routed task of this session is open.
  gate(sid) {
    const t = this.task();
    if (!sid || !t || t.state !== 'open' || !t.routed || t.sid !== sid) return false;
    if ((t.stopped || []).includes(sid)) return false;
    t.stopped = [...(t.stopped || []), sid].slice(-20);
    this.save(t);
    return true;
  }
  end(sid) {
    const t = this.task();
    if (t && sid && t.sid === sid && !t.ended) { t.ended = this.now.date; this.save(t); }
  }
  session(sid) {
    if (!this.khome) return;
    const f = path.join(this.khome, 'closeout', 'sessions.json');
    const s = readJson(f) || {};
    s[sid] = { co: this.co, at: this.now.ms || 0 };
    const keep = Object.entries(s).sort((a, b) => (b[1]?.at || 0) - (a[1]?.at || 0)).slice(0, MAX_SESSIONS);
    writeAtomic(f, JSON.stringify(Object.fromEntries(keep)) + '\n');
  }

  inbox() {
    return lines(this.inboxFile).map((l) => { const i = l.indexOf('\t'); return { date: l.slice(0, i), text: l.slice(i + 1) }; }).filter((x) => x.text);
  }
  inboxAdd(text) {
    const x = clean(text).slice(0, EXCERPT);
    if (!x) return false;
    const all = this.inbox();
    if (all.some((e) => e.text === x)) return false;
    all.push({ date: this.now.date, text: x });
    writeAtomic(this.inboxFile, all.slice(-MAX_INBOX).map((e) => `${e.date}\t${e.text}`).join('\n') + '\n');
    return true;
  }
  inboxDrop(n) {
    const all = this.inbox();
    if (!(n >= 1 && n <= all.length)) return false;
    all.splice(n - 1, 1);
    if (all.length) writeAtomic(this.inboxFile, all.map((e) => `${e.date}\t${e.text}`).join('\n') + '\n');
    else try { fs.unlinkSync(this.inboxFile); } catch { /* gone */ }
    return true;
  }
  inboxClear() { try { fs.unlinkSync(this.inboxFile); } catch { /* gone */ } }

  status() {
    const t = this.task();
    const open = !!t && t.state === 'open';
    return [
      `open=${open ? 'yes' : 'no'}`,
      `routed=${t?.routed ? 'yes' : 'no'}`,
      `session=${t?.sid || '-'}`,
      `start=${t?.date || '-'}${t?.ms ? ' ' + new Date(t.ms).toTimeString().slice(0, 5) : ''}`,
      `loaded=${(t?.ids || []).join(' ')}`,
      `unvoted=${this.unvoted().join(' ')}`,
      `inbox=${this.inbox().length}`,
    ];
  }
}

export function sessionCo(khome, sid) {
  if (!khome || !sid) return '';
  return readJson(path.join(khome, 'closeout', 'sessions.json'))?.[sid]?.co || '';
}

// ---- the correction detector ---------------------------------------------------------------------------------
// Secrets are cut out before anything is stored: the shapes kaito-mem.sh refuses, replaced by [secret].
const SECRETS = [
  /((?:api[_ -]?key|token|passw(?:or)?d|secret)\s*(?::|=|is\s))\s*\S+/gi,
  /(bearer\s+)[A-Za-z0-9._+/=-]{12,}/gi,
  /-----BEGIN[\s\S]*/g,
  /(?:sk-[A-Za-z0-9_-]{16,}|glpat-[A-Za-z0-9_-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\S+|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|eyJ[A-Za-z0-9_-]{10,}\.\S*)/g,
];
export function redact(s) {
  let x = s;
  for (const re of SECRETS) x = x.replace(re, (m, keep) => (typeof keep === 'string' ? keep + ' ' : '') + '[secret]');
  return x.replace(/[A-Za-z0-9_+=-]{32,}/g, (m) => (/[0-9]/.test(m) && /[A-Za-z]/.test(m) ? '[secret]' : m));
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
