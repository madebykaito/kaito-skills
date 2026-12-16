#!/usr/bin/env node
// Local telemetry for routed tasks, opt-in prompt capture and the periodic review. Everything stays in
// $KAITO_HOME/telemetry/ on this machine (never the memory folder) and nothing here opens a network connection.
//   telemetry route --session <id> --skill <name> [--chain <csv>] [--kinds <name>=local|user,...] --tier <model> [--plan "<text>"] [--parallel <n>] [--host <h>]
//   telemetry end --session <id> --outcome done|partial|failed|abandoned [--retries <n>] [--correction "<text>"] [--models "<m>=<in>/<out>,..."]
//   telemetry show [--days <n>]
//   capture on|off|status
//   review due | run [--days <n>] | propose --file <json> | list [--all] | show <id> | apply <id> | reject <id>
// Reached through kaito-mem.sh. KAITO_NOW (ISO date and time) fixes the clock for tests.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { redact, detect, locked, sessionCo } from './kaito-ledger.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DAY = 864e5;
const OUTCOMES = ['done', 'partial', 'failed', 'abandoned'];
const KINDS = ['routing', 'pillar', 'skill', 'rule'];
const PILLARS = ['00-start-here', 'founder', 'preferences', 'state', 'entities', 'voice', 'prompt-log'];
const SID = /^[A-Za-z0-9._-]{1,128}$/;
const KEEP_PROMPTS_DAYS = 90, HALF_LIFE = 14, TAIL = 256 * 1024;

// ---- paths, clock and small file helpers ------------------------------------------------------------------------
export function khome(env = process.env) {
  if (env.KAITO_HOME) return env.KAITO_HOME;
  const up = path.resolve(HERE, '..', '..');
  if (path.basename(up) === 'store') return path.dirname(up);
  return path.join(env.HOME || env.USERPROFILE || '', '.kaito');
}
const tdir = (K) => path.join(K, 'telemetry');
export const routesFile = (K) => path.join(tdir(K), 'routes.jsonl');
const promptsFile = (K) => path.join(tdir(K), 'prompts.jsonl');
const turnsFile = (K) => path.join(tdir(K), 'turns.jsonl');
const propDir = (K) => path.join(tdir(K), 'proposals');
const reviewFile = (K) => path.join(tdir(K), 'review.json');
const configFile = (K) => path.join(K, 'config.json');

export function nowMs(env = process.env) {
  if (env.KAITO_NOW) { const d = new Date(env.KAITO_NOW); if (!isNaN(d)) return d.getTime(); }
  return Date.now();
}
const iso = (ms) => new Date(ms).toISOString();
const msOf = (ts) => { const d = new Date(ts); return isNaN(d) ? NaN : d.getTime(); };
function readJson(f) { try { const v = JSON.parse(fs.readFileSync(f, 'utf8')); return v && typeof v === 'object' ? v : null; } catch { return null; } }
function writeAtomic(f, text) {
  fs.mkdirSync(path.dirname(f), { recursive: true });
  const tmp = `${f}.${process.pid}.tmp`;
  try { fs.writeFileSync(tmp, text); fs.renameSync(tmp, f); } catch (err) { try { fs.unlinkSync(tmp); } catch { /* gone */ } throw err; }
}
// jsonl <file> [tailBytes]: the parsed lines; a bad line is skipped. With tailBytes only the end of the file is read.
export function jsonl(f, tailBytes = 0) {
  let text = '';
  try {
    if (tailBytes) {
      const size = fs.statSync(f).size, from = Math.max(0, size - tailBytes);
      const fd = fs.openSync(f, 'r'), buf = Buffer.alloc(size - from);
      try { fs.readSync(fd, buf, 0, buf.length, from); } finally { fs.closeSync(fd); }
      text = buf.toString('utf8');
      if (from > 0) text = text.slice(text.indexOf('\n') + 1);
    } else text = fs.readFileSync(f, 'utf8');
  } catch { return []; }
  const out = [];
  for (const l of text.split('\n')) { if (!l.trim()) continue; try { const o = JSON.parse(l); if (o && typeof o === 'object') out.push(o); } catch { /* skip */ } }
  return out;
}
const append = (f, o) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.appendFileSync(f, JSON.stringify(o) + '\n'); };

export function config(K) { return readJson(configFile(K)) || {}; }
function editConfig(K, fn) {
  const f = configFile(K);
  return locked(`${f}.lock`, () => {
    let text = null;
    try { text = fs.readFileSync(f, 'utf8'); } catch (err) { if (err.code !== 'ENOENT') throw err; }
    const c = text && text.trim() ? JSON.parse(text) : {};
    if (!c || typeof c !== 'object' || Array.isArray(c)) throw new Error(`${f} is not a JSON object`);
    const r = fn(c);
    writeAtomic(f, JSON.stringify(c, null, 2) + '\n');
    return r;
  });
}
const cleanText = (s, max) => redact(String(s ?? ''), '[redacted]').replace(/\s+/g, ' ').trim().slice(0, max);

class Usage extends Error { constructor(m) { super(m); this.code = 2; } }
function opts(argv, spec) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--') && spec.includes(a.slice(2))) {
      if (i + 1 >= argv.length) throw new Usage(`${a} needs a value`);
      o[a.slice(2)] = argv[++i];
    } else if (a === '--all') o.all = true;
    else o._.push(a);
  }
  return o;
}
const int = (v, name, dflt) => {
  if (v === undefined) return dflt;
  if (!/^\d+$/.test(String(v))) throw new Usage(`${name} must be a whole number`);
  return Number(v);
};

// host: the agent host, from --host or the environment the host sets for its commands
function hostOf(given, env = process.env) {
  if (given) return String(given).toLowerCase().replace(/[^a-z0-9._-]/g, '').slice(0, 32) || 'unknown';
  // Cursor and Codex first: a run started from inside a Claude Code shell inherits Claude's variables.
  if (env.GROK_SESSION_ID || env.GROK_HOOK_EVENT) return 'grok';
  if (env.CURSOR_AGENT || env.CURSOR_TRACE_ID) return 'cursor';
  if (env.CODEX_THREAD_ID || env.CODEX_SANDBOX || env.CODEX_MANAGED_BY_NPM) return 'codex';
  if (env.CLAUDECODE || env.CLAUDE_CODE_ENTRYPOINT) return 'claude';
  if (env.OPENCODE || env.OPENCODE_SESSION) return 'opencode';
  if (env.GEMINI_CLI) return 'gemini';
  return 'unknown';
}
// slug: the project slug the session hook opened, else kaito-mem.sh slug in the working folder
function slugOf(K, sid) {
  const co = sessionCo(K, sid);
  if (co) return path.basename(co);
  try {
    const r = spawnSync('sh', [memScript(), 'slug'], { encoding: 'utf8', timeout: 5000, env: { ...process.env, KAITO_HOME: K }, stdio: ['ignore', 'pipe', 'ignore'] });
    return r.status === 0 ? r.stdout.trim() : '';
  } catch { return ''; }
}
const memScript = () => process.env.KAITO_MEM_SH || path.join(HERE, 'kaito-mem.sh');

// ---- route and end ------------------------------------------------------------------------------------------------
// open routes of a session: route events with no end, or only a missed end (a real end may still close them)
function openRoutes(events, sid) {
  const ended = new Map();
  for (const e of events) if (e.t === 'end' && e.sid === sid) ended.set(e.seq, e.outcome === 'missed' ? 'missed' : 'real');
  return events.filter((e) => e.t === 'route' && e.sid === sid && ended.get(e.seq) !== 'real')
    .map((r) => ({ route: r, missed: ended.get(r.seq) === 'missed' }));
}

function route(argv, K) {
  const o = opts(argv, ['session', 'skill', 'chain', 'kinds', 'tier', 'plan', 'parallel', 'host']);
  if (!o.session || !SID.test(o.session)) throw new Usage('--session <id> is required (letters, digits, . _ -)');
  if (!o.skill) throw new Usage('--skill <name> is required');
  if (!o.tier) throw new Usage('--tier <model> is required');
  const ms = nowMs(), sid = o.session;
  const events = jsonl(routesFile(K), TAIL);
  for (const { route: r, missed } of openRoutes(events, sid)) if (!missed) append(routesFile(K), missedEvent(r, ms));
  // seq: past this session's every route, not only those in the tail, so a seq is never used twice
  const seq = maxSeq(routesFile(K), sid) + 1;
  const kinds = {};  // which copy ran: a name not listed ran as a store skill
  for (const kv of String(o.kinds || '').split(',')) {
    const m = /^\s*([^=,]+?)\s*=\s*(local|user)\s*$/.exec(kv);
    if (m) kinds[m[1].slice(0, 80)] = m[2]; else if (kv.trim()) throw new Usage('--kinds takes "<name>=local|user,..."');
  }
  const ev = {
    t: 'route', ts: iso(ms), sid, seq, skill: String(o.skill).slice(0, 80),
    chain: o.chain ? String(o.chain).split(',').map((s) => s.trim()).filter(Boolean).slice(0, 12) : [],
    tier: String(o.tier).slice(0, 80), plan: cleanText(o.plan || '', 400), parallel: int(o.parallel, '--parallel', 1),
    host: hostOf(o.host), slug: slugOf(K, sid), ...(Object.keys(kinds).length ? { kinds } : {}),
  };
  append(routesFile(K), ev);
  console.log(`route: session ${sid} seq ${seq} skill ${ev.skill} tier ${ev.tier}`);
}

// maxSeq: the highest seq of a session's routes in the whole log; only lines that name the session are parsed
function maxSeq(f, sid) {
  let text = ''; try { text = fs.readFileSync(f, 'utf8'); } catch { return 0; }
  const tag = `"sid":${JSON.stringify(sid)}`;
  let max = 0;
  for (const l of text.split('\n')) {
    if (!l.includes(tag)) continue;
    try { const e = JSON.parse(l); if (e?.t === 'route' && e.sid === sid && Number.isInteger(e.seq) && e.seq > max) max = e.seq; } catch { /* skip */ }
  }
  return max;
}

const missedEvent = (r, ms) => ({ t: 'end', ts: iso(ms), sid: r.sid, seq: r.seq, outcome: 'missed', retries: 0, correction: '',
  ms: Math.max(0, ms - msOf(r.ts)) || 0, tokens: {}, est: false });

// missed <K> <sid>: the hooks (Stop, SessionEnd) close every route of the session that never ended. Quiet, cheap.
export function missed(K, sid, env = process.env) {
  if (!sid || !fs.existsSync(routesFile(K))) return 0;
  const ms = nowMs(env);
  let n = 0;
  for (const { route: r, missed: m } of openRoutes(jsonl(routesFile(K), TAIL), sid)) {
    if (m) continue;
    append(routesFile(K), missedEvent(r, ms)); n++;
  }
  return n;
}

function parseModels(s) {
  const out = {};
  for (const part of String(s).split(',').map((x) => x.trim()).filter(Boolean)) {
    const m = /^(.+?)=(\d+)\/(\d+)$/.exec(part);
    if (!m) throw new Usage(`--models takes "<model>=<in>/<out>,...", not "${part}"`);
    const t = out[m[1]] || (out[m[1]] = { in: 0, out: 0 });
    t.in += Number(m[2]); t.out += Number(m[3]);
  }
  return out;
}

const RUNNER_OF = { claude: ['claude'], codex: ['codex'], opencode: ['opencode'], gemini: ['gemini'] };
// hostTokens: input and output tokens per model from the host's own logs, for one session between two times.
// Rows that carry session ids count only for this session; the window alone is used for logs with no ids.
export async function hostTokens(K, r, fromMs, toMs) {
  const tok = {};
  const add = (model, i, o) => { const t = tok[model] || (tok[model] = { in: 0, out: 0 }); t.in += i; t.out += o; };
  if (r.host === 'cursor') {  // Cursor's stop hook hands each turn's counts to kaito-hook.mjs, which keeps them here
    for (const x of jsonl(turnsFile(K), TAIL)) {
      const t = msOf(x.ts);
      if (x.sid === r.sid && t >= fromMs && t <= toMs + 1000) add(x.model || 'unknown', x.in || 0, x.out || 0);
    }
    return tok;
  }
  let READERS;
  try { ({ READERS } = await import(pathToFileURL(path.join(HERE, 'kaito-usage.mjs')).href)); } catch { return tok; }
  const names = RUNNER_OF[r.host] || ['claude', 'codex', 'opencode', 'gemini'];
  let rows = [];
  for (const n of names) {
    let res; try { res = await READERS[n](fromMs - 60000); } catch { continue; }
    if (!res || res.error) continue;
    rows.push(...res.rows.filter((x) => { const t = msOf(x.ts); return t >= fromMs - 1000 && t <= toMs + 1000; }).map((x) => ({ ...x, runner: n })));
  }
  // Rows that carry session ids are counted only for this session: other sessions running at the same time must not
  // be added in. The window alone is used only for logs that have no session ids at all.
  if (rows.some((x) => x.sid)) rows = rows.filter((x) => x.sid === r.sid || !x.sid && !rows.some((y) => y.sid && y.runner === x.runner));
  for (const x of rows) add(String(x.model), (x.input || 0) + (x.cacheRead || 0) + (x.cacheWrite || 0), x.output || 0);
  return tok;
}

// pillarsFor: the pillars events of a route: same session (or no session and the same skill), inside its window
function pillarsFor(events, r, toMs) {
  const from = msOf(r.ts);
  return events.filter((e) => e.t === 'pillars' && (e.sid ? e.sid === r.sid : e.skill === r.skill)
    && msOf(e.ts) >= from - 1000 && msOf(e.ts) <= toMs + 1000);
}

async function end(argv, K) {
  const o = opts(argv, ['session', 'outcome', 'retries', 'correction', 'models']);
  if (!o.session || !SID.test(o.session)) throw new Usage('--session <id> is required');
  if (!OUTCOMES.includes(o.outcome)) throw new Usage(`--outcome must be one of ${OUTCOMES.join('|')}`);
  const retries = int(o.retries, '--retries', 0);
  const models = o.models !== undefined ? parseModels(o.models) : null;
  const events = jsonl(routesFile(K), TAIL);
  const open = openRoutes(events, o.session);
  const ms = nowMs();
  let r = open.length ? open[open.length - 1].route : null;
  if (!r) {
    // Every route of the session has its end: a second end records nothing, so a retry never counts a task twice.
    if (maxSeq(routesFile(K), o.session) > 0) { console.log(`end: session ${o.session} has no open route; nothing recorded`); return; }
    // No route at all: the router did the task itself and loaded no skill. Record it as a direct route, then end it.
    r = { t: 'route', ts: iso(ms), sid: o.session, seq: 1, skill: 'helpmekaito', chain: [], tier: 'session', plan: '', parallel: 1,
      host: hostOf(), slug: slugOf(K, o.session), direct: true };
    append(routesFile(K), r);
    console.log(`route: session ${r.sid} seq 1 skill helpmekaito tier session (direct)`);
  }
  const from = msOf(r.ts);
  let tokens = models || {}, est = false;
  if (!models) {
    tokens = await hostTokens(K, r, from, ms);
    if (!Object.keys(tokens).length) {  // no host log to read (Cursor without counts, a web chat): estimate
      const bytes = pillarsFor(events, r, ms).reduce((a, e) => a + (Number(e.bytes) || 0), 0);
      tokens = bytes ? { [r.tier]: { in: Math.ceil(bytes / 4), out: 0 } } : {};
      est = true;
    }
  }
  const ev = { t: 'end', ts: iso(ms), sid: r.sid, seq: r.seq, outcome: o.outcome, retries,
    correction: cleanText(o.correction || '', 300), ms: Math.max(0, ms - from), tokens, est };
  append(routesFile(K), ev);
  const sum = Object.entries(tokens).map(([m, t]) => `${m}=${t.in}/${t.out}`).join(',') || 'none';
  console.log(`end: session ${r.sid} seq ${r.seq} ${o.outcome} ${ev.ms}ms tokens ${sum}${est ? ' (estimate)' : ''}`);
}

// tasks: one row per route, joined with its end (a real end over a missed one) and its pillars events
export function tasks(events) {
  const routes = events.filter((e) => e.t === 'route' && e.sid);
  const ends = new Map();
  for (const e of events) {
    if (e.t !== 'end') continue;
    const k = `${e.sid}#${e.seq}`, old = ends.get(k);
    if (!old || old.outcome === 'missed' || e.outcome !== 'missed') ends.set(k, e);
  }
  return routes.map((r) => {
    const e = ends.get(`${r.sid}#${r.seq}`) || null;
    const next = routes.find((x) => x.sid === r.sid && x.seq === r.seq + 1);
    const to = e ? msOf(e.ts) : next ? msOf(next.ts) : Infinity;
    const p = pillarsFor(events, r, to);
    const sections = [...new Set(p.flatMap((x) => (Array.isArray(x.sections) ? x.sections.map(String) : [])))];
    return { route: r, end: e, sections, bytes: p.reduce((a, x) => a + (Number(x.bytes) || 0), 0) };
  });
}
const tokSum = (t) => Object.values(t || {}).reduce((a, x) => a + (x.in || 0) + (x.out || 0), 0);

function table(rows) {
  const w = rows[0].map((_, i) => Math.max(...rows.map((r) => String(r[i]).length)));
  return rows.map((r) => r.map((c, i) => String(c).padEnd(w[i])).join('  ').trimEnd()).join('\n');
}

function show(argv, K) {
  const o = opts(argv, ['days']);
  const days = int(o.days, '--days', 7), since = nowMs() - days * DAY;
  const ts = tasks(jsonl(routesFile(K))).filter((x) => msOf(x.route.ts) >= since);
  if (!ts.length) { console.log(`telemetry: no routed tasks in the last ${days} days`); return; }
  const rows = [['when', 'session', 'seq', 'skill', 'tier', 'host', 'outcome', 'retries', 'secs', 'tokens in/out', 'pillars']];
  for (const { route: r, end: e, sections, bytes } of ts) {
    const tok = e ? Object.entries(e.tokens || {}).map(([m, t]) => `${m} ${t.in}/${t.out}`).join(', ') : '';
    rows.push([r.ts.slice(0, 16).replace('T', ' '), r.sid.slice(0, 12), r.seq, r.skill + (r.chain?.length ? `+${r.chain.join('+')}` : ''),
      r.tier, r.host || '-', e ? e.outcome : 'open', e ? e.retries : '-', e ? Math.round(e.ms / 1000) : '-',
      tok ? (e.est ? `~${tok} (est)` : tok) : '-', sections.length ? `${sections.length} sections ${bytes}B` : '-']);
  }
  console.log(`Routed tasks in the last ${days} days, from ${routesFile(K)}. Times are UTC.`);
  console.log(table(rows));
  const corr = ts.filter((x) => x.end?.correction).map((x) => `  ${x.route.sid.slice(0, 12)}#${x.route.seq}: ${x.end.correction}`);
  if (corr.length) console.log(['corrections:', ...corr].join('\n'));
}

// ---- capture ------------------------------------------------------------------------------------------------------
export const captureOn = (K) => config(K)?.telemetry?.prompts === true;

// prune <K>: drop captured prompts older than 90 days. At most once a day unless forced.
export function prune(K, force = false, env = process.env) {
  const f = promptsFile(K), stamp = path.join(tdir(K), '.pruned');
  const ms = nowMs(env);
  if (!fs.existsSync(f)) return 0;
  if (!force) { try { if (ms - fs.statSync(stamp).mtimeMs < DAY && !env.KAITO_NOW) return 0; } catch { /* never pruned */ } }
  const cut = ms - KEEP_PROMPTS_DAYS * DAY;
  return locked(`${f}.lock`, () => {
    const ls = fs.readFileSync(f, 'utf8').split('\n').filter(Boolean);
    const keep = ls.filter((l) => { try { return msOf(JSON.parse(l).ts) >= cut; } catch { return false; } });
    if (keep.length !== ls.length) {
      if (keep.length) writeAtomic(f, keep.join('\n') + '\n'); else fs.unlinkSync(f);
    }
    try { fs.writeFileSync(stamp, ''); } catch { /* best effort */ }
    return ls.length - keep.length;
  });
}

// capturePrompt: the UserPromptSubmit hook. Off unless telemetry.prompts is true; secrets become [redacted].
export function capturePrompt(K, { sid = '', host = '', text = '' }, env = process.env) {
  if (!captureOn(K) || typeof text !== 'string' || !text.trim()) return false;
  // Only what the user typed: harness notices and injected reminders are not prompts.
  if (/^\s*(<(task-notification|system-reminder|local-command-stdout|command-message)\b|\[SYSTEM NOTIFICATION)/.test(text)) return false;
  const co = sessionCo(K, sid);
  append(promptsFile(K), { ts: iso(nowMs(env)), sid, host, slug: co ? path.basename(co) : '', text: redact(text.slice(0, 8000), '[redacted]') });
  prune(K, false, env);
  return true;
}

function capture(argv, K) {
  const [sub] = argv;
  if (sub === 'on' || sub === 'off') {
    editConfig(K, (c) => { c.telemetry = c.telemetry && typeof c.telemetry === 'object' ? c.telemetry : {}; c.telemetry.prompts = sub === 'on'; });
    console.log(sub === 'on'
      ? `capture: on. Prompts are kept in ${promptsFile(K)} for ${KEEP_PROMPTS_DAYS} days with secrets replaced by [redacted]. They never leave this machine.`
      : 'capture: off. Prompts are no longer kept; lines already kept stay until they are 90 days old or you delete the file.');
    return;
  }
  if (sub === 'status') {
    prune(K, true);
    const n = fs.existsSync(promptsFile(K)) ? fs.readFileSync(promptsFile(K), 'utf8').split('\n').filter(Boolean).length : 0;
    console.log(`capture: ${captureOn(K) ? 'on' : 'off'}, ${n} prompt${n === 1 ? '' : 's'} kept in ${promptsFile(K)} (${KEEP_PROMPTS_DAYS}-day retention)`);
    return;
  }
  throw new Usage('usage: kaito-mem.sh capture on|off|status');
}

// ---- review -------------------------------------------------------------------------------------------------------
// reviewDue: "review: due" when telemetry.review_days (default 7) have passed since the last review (or since the first
// logged event, before any review) and the log has events. Cheap: reads review.json and the first line of the log.
export function reviewDue(K, env = process.env) {
  const f = routesFile(K);
  let head = '';
  try {
    const fd = fs.openSync(f, 'r'), buf = Buffer.alloc(4096);
    try { head = buf.toString('utf8', 0, fs.readSync(fd, buf, 0, 4096, 0)); } finally { fs.closeSync(fd); }
  } catch { return ''; }
  const first = head.split('\n')[0];
  if (!first.trim()) return '';
  let last = msOf(readJson(reviewFile(K))?.last);
  if (isNaN(last)) { try { last = msOf(JSON.parse(first).ts); } catch { return ''; } }
  const d = Number(config(K)?.telemetry?.review_days);
  const days = Number.isFinite(d) && d > 0 ? d : 7;
  return !isNaN(last) && nowMs(env) - last >= days * DAY ? 'review: due' : '';
}

const weight = (ts, now) => Math.pow(0.5, Math.max(0, now - msOf(ts)) / DAY / HALF_LIFE);
const fmt = (w) => w.toFixed(1);
const norm = (s) => String(s).toLowerCase().replace(/[^a-z0-9#+ ]+/g, ' ').replace(/\s+/g, ' ').trim();

// catalog: every skill name in the repo or store this script runs from (folders with a SKILL.md, two levels deep)
function catalog() {
  const root = path.resolve(HERE, '..', '..'), names = new Set();
  const visit = (dir, depth) => {
    let es; try { es = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const e of es) {
      if (!e.isDirectory() || e.name.startsWith('.') || ['node_modules', 'tests', 'tools', 'docs'].includes(e.name)) continue;
      const d = path.join(dir, e.name), f = path.join(d, 'SKILL.md');
      if (fs.existsSync(f)) {
        const m = /^name:\s*["']?([A-Za-z0-9:_-]+)/m.exec(fs.readFileSync(f, 'utf8').slice(0, 2000));
        names.add(m ? m[1] : e.name);
      }
      if (depth < 2) visit(d, depth + 1);
    }
  };
  visit(root, 0);
  return [...names].sort();
}

function memoryRoot(K) {
  let m = config(K)?.memory?.path;
  if (typeof m !== 'string' || !m) return path.join(K, 'memory');
  const home = process.env.HOME || '';
  if (m === '~') m = home; else if (m.startsWith('~/')) m = path.join(home, m.slice(2));
  return m;
}
// HOOK_SECTIONS: what the session hook prints, so a load --after-hook (after_hook in its event) does not list them
const HOOK_SECTIONS = ['preferences#Before acting', 'preferences#While working', 'preferences#Approval and safety'];
// sections: "<pillar>#<H2>" for every pillar file in the memory's handoff folder, else the shipped templates
function pillarSections(K) {
  const dirs = [path.join(memoryRoot(K), 'handoff'), path.join(HERE, '..', 'references', 'pillars')];
  for (const d of dirs) {
    const out = [];
    for (const p of PILLARS.filter((x) => x !== '00-start-here')) {
      let text; try { text = fs.readFileSync(path.join(d, `${p}.md`), 'utf8'); } catch { continue; }
      for (const m of text.matchAll(/^##\s+(.+?)\s*$/gm)) out.push(`${p}#${m[1]}`);
    }
    if (out.length) return { dir: d, sections: out };
  }
  return { dir: '', sections: [] };
}

// phrases: 3- and 4-word runs that recur across prompts, longest first, weighted to newer prompts
const STOP = new Set('a an the and or but to of in on for with is it this that be are was i you we me my our your at as by from so do can please just'.split(' '));
function phrases(prompts, now) {
  const grams = new Map();
  prompts.forEach((p, i) => {
    const w = norm(p.text).split(' ').filter(Boolean).slice(0, 200);
    const seen = new Set();
    for (const n of [4, 3]) {
      for (let j = 0; j + n <= w.length; j++) {
        const g = w.slice(j, j + n);
        if (g.filter((x) => !STOP.has(x)).length < 2 || seen.has(g.join(' '))) continue;
        seen.add(g.join(' '));
        const e = grams.get(g.join(' ')) || grams.set(g.join(' '), { ids: new Set(), w: 0 }).get(g.join(' '));
        e.ids.add(i); e.w += weight(p.ts, now);
      }
    }
  });
  const rec = [...grams].filter(([, e]) => e.ids.size >= 2)
    .sort((a, b) => b[0].split(' ').length - a[0].split(' ').length || b[1].w - a[1].w || (a[0] < b[0] ? -1 : 1));
  const kept = [];
  for (const [g, e] of rec) {
    if (kept.some(([k, f]) => k.includes(g) && f.ids.size === e.ids.size)) continue;  // a part of a longer phrase
    kept.push([g, e]);
  }
  return kept.sort((a, b) => b[1].w - a[1].w || (a[0] < b[0] ? -1 : 1)).slice(0, 10);
}

function reviewRun(argv, K) {
  const o = opts(argv, ['days']);
  const days = int(o.days, '--days', 90), now = nowMs(), since = now - days * DAY;
  prune(K, true);
  const events = jsonl(routesFile(K)).filter((e) => msOf(e.ts) >= since);
  const prompts = jsonl(promptsFile(K)).filter((p) => typeof p.text === 'string' && msOf(p.ts) >= since);
  const ts = tasks(events);
  const out = [];
  out.push(`review: ${ts.length} routed task${ts.length === 1 ? '' : 's'} and ${prompts.length} captured prompt${prompts.length === 1 ? '' : 's'} from the last ${days} days.`);
  out.push(`Weighting: each event counts 0.5^(age in days / ${HALF_LIFE}): today 1.0, ${HALF_LIFE} days ago 0.5, ${HALF_LIFE * 2} days ago 0.25. Counts below are these weights summed.`);
  out.push('Turn each finding into a proposal (review propose --file <json>); nothing changes until the user says apply <id>.');

  // skills chosen and never chosen
  const chosen = new Map();
  for (const { route: r } of ts) for (const s of [r.skill, ...(r.chain || [])]) chosen.set(s, (chosen.get(s) || 0) + weight(r.ts, now));
  out.push('', '## Skills chosen');
  if (chosen.size) for (const [s, w] of [...chosen].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))) out.push(`- ${s}: ${fmt(w)}`);
  else out.push('- none');
  const never = catalog().filter((s) => !chosen.has(s));
  out.push('', `## Skills never chosen (${never.length})`);
  out.push(never.length ? `- ${never.slice(0, 80).join(', ')}${never.length > 80 ? `, and ${never.length - 80} more` : ''}` : '- none');

  // pillar sections never loaded
  const pev = events.filter((e) => e.t === 'pillars');
  const loaded = new Set(pev.flatMap((e) => [...(Array.isArray(e.sections) ? e.sections : []), ...(e.after_hook ? HOOK_SECTIONS : [])]).map((s) => norm(s)));
  const { dir, sections } = pillarSections(K);
  out.push('', '## Pillar sections never loaded');
  if (!sections.length) out.push('- no pillar files found');
  else {
    const miss = sections.filter((s) => !loaded.has(norm(s)) && !loaded.has(norm(s.split('#')[0])));
    out.push(...(miss.length ? miss.map((s) => `- ${s}`) : ['- none']), `  (sections read from ${dir})`);
  }

  // tasks with retries or a bad outcome
  out.push('', '## Tasks with retries or a failed, abandoned or missed outcome');
  const bad = ts.filter((x) => x.end && (x.end.retries > 0 || ['failed', 'abandoned', 'missed'].includes(x.end.outcome)));
  if (bad.length) for (const { route: r, end: e } of bad) out.push(`- ${r.ts.slice(0, 10)} ${r.skill} (${r.tier}): ${e.outcome}, ${e.retries} retr${e.retries === 1 ? 'y' : 'ies'}${e.correction ? `; correction: ${e.correction}` : ''}`);
  else out.push('- none');

  // corrections seen twice or more: closeout corrections and corrections in captured prompts
  const corr = new Map();
  const addC = (text, t, src) => {
    const k = norm(text); if (!k) return;
    const e = corr.get(k) || corr.set(k, { text, n: 0, w: 0, src: new Set() }).get(k);
    e.n++; e.w += weight(t, now); e.src.add(src);
  };
  for (const x of ts) if (x.end?.correction) addC(x.end.correction, x.end.ts, 'end');
  for (const p of prompts) { const d = detect(p.text); if (d) addC(d, p.ts, 'prompt'); }
  out.push('', '## Corrections seen twice or more');
  const twice = [...corr.values()].filter((e) => e.n >= 2).sort((a, b) => b.w - a.w || (a.text < b.text ? -1 : 1));
  out.push(...(twice.length ? twice.map((e) => `- "${e.text}" seen ${e.n} times, weight ${fmt(e.w)} (${[...e.src].sort().join(', ')})`) : ['- none']));

  // token and tier outliers
  out.push('', '## Token and tier outliers');
  const withTok = ts.filter((x) => x.end && tokSum(x.end.tokens) > 0);
  const sorted = withTok.map((x) => tokSum(x.end.tokens)).sort((a, b) => a - b);
  const median = sorted.length ? sorted[Math.floor((sorted.length - 1) / 2)] : 0;
  const lines = [];
  if (withTok.length >= 3) {
    for (const x of withTok) if (tokSum(x.end.tokens) > 3 * median) lines.push(`- ${x.route.ts.slice(0, 10)} ${x.route.skill} (${x.route.tier}): ${tokSum(x.end.tokens)} tokens, over 3x the median of ${median}${x.end.est ? ' (estimate)' : ''}`);
  }
  const tiers = new Map();
  for (const { route: r } of ts) { const m = tiers.get(r.skill) || tiers.set(r.skill, new Map()).get(r.skill); m.set(r.tier, (m.get(r.tier) || 0) + 1); }
  for (const [s, m] of [...tiers].sort((a, b) => (a[0] < b[0] ? -1 : 1))) {
    if (m.size > 1) lines.push(`- ${s} ran on ${m.size} tiers: ${[...m].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).map(([t, n]) => `${t} ${n}`).join(', ')}`);
  }
  out.push(...(lines.length ? lines : ['- none']));

  // prompt digest
  out.push('', '## Prompt digest (newer prompts weigh more)');
  if (!prompts.length) out.push(captureOn(K) ? '- no prompts captured yet' : '- capture is off (capture on to keep prompts)');
  else {
    const ph = phrases(prompts, now);
    out.push('Recurring phrases:', ...(ph.length ? ph.map(([g, e]) => `- "${g}" in ${e.ids.size} prompts, weight ${fmt(e.w)}`) : ['- none']));
    const short = new Map();
    for (const p of prompts) {
      const k = norm(p.text);
      if (!k || k.split(' ').length > 3) continue;
      const e = short.get(k) || short.set(k, { n: 0, w: 0 }).get(k); e.n++; e.w += weight(p.ts, now);
    }
    const sh = [...short].filter(([, e]) => e.n >= 2).sort((a, b) => b[1].w - a[1].w || (a[0] < b[0] ? -1 : 1));
    out.push('Shorthand:', ...(sh.length ? sh.map(([k, e]) => `- "${k}" ${e.n} times, weight ${fmt(e.w)}`) : ['- none']));
    const pc = prompts.map((p) => [detect(p.text), p.ts]).filter(([d]) => d);
    out.push('Corrections in prompts:', ...(pc.length ? pc.slice(-10).map(([d, t]) => `- ${t.slice(0, 10)}: ${d}`) : ['- none']));
  }
  console.log(out.join('\n'));
  writeAtomic(reviewFile(K), JSON.stringify({ last: iso(now) }) + '\n');
}

const pid = (p) => 'P' + crypto.createHash('sha1').update([p.kind, p.target, p.section || '', p.old || '', p.new || ''].join('\u0000')).digest('hex').slice(0, 8);
const clean1 = (v, max = 600) => (v === undefined || v === null ? '' : String(v).replace(/\s+/g, ' ').trim().slice(0, max));

function validate(p) {
  if (!p || typeof p !== 'object') return 'not an object';
  if (!KINDS.includes(p.kind)) return `kind must be one of ${KINDS.join('|')}`;
  const target = clean1(p.target, 120), nw = clean1(p.new), old = clean1(p.old);
  if (!target && p.kind !== 'rule') return 'target is required';
  if (!nw && !old) return 'new or old is required';
  if (p.kind === 'pillar' || p.kind === 'rule') {
    const t = target || 'preferences';
    if (!PILLARS.includes(t)) return `target must be a pillar (${PILLARS.join(', ')})`;
    if (nw && !clean1(p.section, 120) && p.kind === 'pillar') return 'section is required to add a pillar line';
  }
  if (p.kind === 'routing' || p.kind === 'skill') { if (!/^[A-Za-z0-9:._ -]+$/.test(target)) return 'target must be a skill name or a short label'; }
  for (const v of [nw, old, clean1(p.evidence)]) if (redact(v) !== v) return 'it looks like it holds a secret';
  if (/```/.test(nw)) return 'code blocks are not allowed';
  return '';
}

function propose(argv, K) {
  const o = opts(argv, ['file']);
  if (!o.file) throw new Usage('usage: kaito-mem.sh review propose --file <json>');
  let data;
  try { data = JSON.parse(fs.readFileSync(o.file, 'utf8')); } catch (err) { console.error(`kaito-telemetry: ${o.file}: ${err.message}`); process.exit(1); }
  const list = Array.isArray(data) ? data : Array.isArray(data?.proposals) ? data.proposals : [data];
  let bad = 0;
  list.forEach((p, i) => {
    const why = validate(p);
    if (why) { console.error(`kaito-telemetry: proposal ${i + 1} skipped: ${why}`); bad++; return; }
    const q = { kind: p.kind, target: clean1(p.target, 120) || (p.kind === 'rule' ? 'preferences' : ''), section: clean1(p.section, 120),
      old: clean1(p.old), new: clean1(p.new), evidence: clean1(p.evidence) };
    q.id = pid(q);
    const f = path.join(propDir(K), `${q.id}.json`);
    if (fs.existsSync(f)) { console.log(`${q.id} exists`); return; }
    writeAtomic(f, JSON.stringify({ id: q.id, ...q, created: iso(nowMs()), status: 'open' }, null, 2) + '\n');
    console.log(`${q.id} ${q.kind} ${q.target}${q.section ? ` "${q.section}"` : ''}: ${q.new ? `"${q.new}"` : `remove "${q.old}"`}`);
  });
  if (bad) process.exit(1);
}

export function proposals(K) {
  let fs_; try { fs_ = fs.readdirSync(propDir(K)); } catch { return []; }
  return fs_.filter((f) => /^P[0-9a-f]{8}\.json$/.test(f)).map((f) => readJson(path.join(propDir(K), f))).filter(Boolean)
    .sort((a, b) => (a.created < b.created ? -1 : a.created > b.created ? 1 : a.id < b.id ? -1 : 1));
}
export function getProposal(K, id) {
  if (!/^P[0-9a-f]{8}$/.test(id || '')) return null;
  return readJson(path.join(propDir(K), `${id}.json`));
}
// proposalLock: held while a proposal's status changes, so an apply and a reject never both win
export const proposalLock = (K, id, fn) => locked(path.join(propDir(K), `${id}.lock`), fn);
export const saveProposal = (K, p) => writeAtomic(path.join(propDir(K), `${p.id}.json`), JSON.stringify(p, null, 2) + '\n');

function mem(args, cwd) {
  const r = spawnSync('sh', [memScript(), ...args], { encoding: 'utf8', timeout: 30000, env: process.env, cwd });
  return { code: r.status ?? 1, out: (r.stdout || '').trim(), err: (r.stderr || '').trim() };
}

function apply(id, K) {
  const p = getProposal(K, id);
  if (!p) { console.error(`kaito-telemetry: no proposal ${id || '(none given)'}; review list shows the ids. Nothing was changed.`); process.exit(1); }
  if (p.status !== 'open') { console.error(`kaito-telemetry: ${id} is already ${p.status}; nothing was changed.`); process.exit(1); }
  if (p.kind === 'promote') {  // made by kaito-mem.sh skills promote, which checks the files again and closes the proposal
    const r = mem(['skills', 'promote', p.target, '--apply', '--id', p.id], p.root);
    if (r.code !== 0) { console.error(`kaito-telemetry: ${r.err || `could not run in ${p.root}`}. ${id} was not applied.`); process.exit(1); }
    console.log(`${r.out}\napplied ${id}`);
    return;
  }
  if (p.kind === 'pillar' || p.kind === 'rule') {
    const probe = mem(['pillars', 'status']);
    if (probe.code !== 0) {
      console.error(`kaito-telemetry: kaito-mem.sh pillars is not available here (exit ${probe.code}); update kaito-skills, then apply ${id} again. Nothing was changed.`);
      process.exit(3);
    }
    const target = p.target || 'preferences', section = p.section || 'While working';
    const args = p.new ? ['pillars', 'set', target, section, p.new, ...(p.old ? ['--replace', p.old] : [])] : ['pillars', 'rm', target, p.old];
    const r = mem(args);
    if (r.code !== 0) { console.error(`kaito-telemetry: kaito-mem.sh ${args.slice(0, 2).join(' ')} failed (exit ${r.code})${r.err ? `: ${r.err}` : ''}. ${id} stays open.`); process.exit(1); }
    if (r.out) console.log(r.out);
  } else {
    editConfig(K, (c) => {
      if (p.kind === 'routing') {
        c.routing = c.routing && typeof c.routing === 'object' ? c.routing : {};
        if (p.new) c.routing[p.target] = p.new; else delete c.routing[p.target];
      } else {
        c.skills = c.skills && typeof c.skills === 'object' ? c.skills : {};
        const s = c.skills[p.target] && typeof c.skills[p.target] === 'object' ? c.skills[p.target] : (c.skills[p.target] = {});
        const k = p.section || 'note';
        if (p.new) s[k] = p.new; else { delete s[k]; if (!Object.keys(s).length) delete c.skills[p.target]; }
      }
    });
    console.log(`${p.kind} ${p.target}: written to ${configFile(K)}`);
  }
  saveProposal(K, { ...p, status: 'applied', decided: iso(nowMs()) });
  console.log(`applied ${id}`);
}

function review(argv, K) {
  const [sub, ...rest] = argv;
  switch (sub) {
    case 'due': { const d = reviewDue(K); if (d) console.log(d); return; }
    case 'run': return reviewRun(rest, K);
    case 'propose': return propose(rest, K);
    case 'list': {
      const all = rest.includes('--all'), ps = proposals(K).filter((p) => all || p.status === 'open');
      if (!ps.length) { console.log(all ? 'review: no proposals' : 'review: no open proposals'); return; }
      for (const p of ps) console.log(`${p.id} ${p.status} ${p.kind} ${p.target}${p.section ? ` "${p.section}"` : ''}: ${p.new ? `"${p.new}"` : `remove "${p.old}"`}`);
      return;
    }
    case 'show': {
      const p = getProposal(K, rest[0]);
      if (!p) { console.error(`kaito-telemetry: no proposal ${rest[0] || '(none given)'}`); process.exit(1); }
      console.log(JSON.stringify(p, null, 2)); return;
    }
    case 'apply': return apply(rest[0], K);
    case 'reject': {
      if (!getProposal(K, rest[0])) { console.error(`kaito-telemetry: no proposal ${rest[0] || '(none given)'}; nothing was changed.`); process.exit(1); }
      let was = '';
      proposalLock(K, rest[0], () => {  // read again under the lock: an apply that holds it finishes first
        const p = getProposal(K, rest[0]);
        if (p.status !== 'open') { was = p.status; return; }
        saveProposal(K, { ...p, status: 'rejected', decided: iso(nowMs()) });
      });
      if (was) { console.error(`kaito-telemetry: ${rest[0]} is already ${was}`); process.exit(1); }
      console.log(`rejected ${rest[0]}`); return;
    }
    default: throw new Usage('usage: kaito-mem.sh review due|run [--days <n>]|propose --file <json>|list [--all]|show <id>|apply <id>|reject <id>');
  }
}

// recordTurn: Cursor's stop hook passes the turn's token counts; kept for telemetry end when telemetry is in use
export function recordTurn(K, { sid, model, input, output }, env = process.env) {
  if (!sid || !fs.existsSync(tdir(K))) return;
  const i = Number(input) || 0, o = Number(output) || 0;
  if (!i && !o) return;
  append(turnsFile(K), { ts: iso(nowMs(env)), sid, model: String(model || 'unknown').slice(0, 80), in: i, out: o });
}

async function main(argv) {
  const K = khome();
  const [cmd, ...rest] = argv;
  try {
    if (cmd === 'telemetry') {
      const [sub, ...r] = rest;
      if (sub === 'route') return route(r, K);
      if (sub === 'end') return await end(r, K);
      if (sub === 'show') return show(r, K);
      throw new Usage('usage: kaito-mem.sh telemetry route|end|show');
    }
    if (cmd === 'capture') return capture(rest, K);
    if (cmd === 'review') return review(rest, K);
    throw new Usage('usage: kaito-mem.sh telemetry route|end|show | capture on|off|status | review due|run|propose|list|show|apply|reject');
  } catch (err) {
    if (err instanceof Usage) { console.error(`kaito-telemetry: ${err.message}`); process.exit(2); }
    console.error(`kaito-telemetry: ${err.message}`);
    process.exit(1);
  }
}

const isMain = (() => { try { return fs.realpathSync(process.argv[1] || '') === fs.realpathSync(fileURLToPath(import.meta.url)); } catch { return false; } })();
if (isMain) await main(process.argv.slice(2));
