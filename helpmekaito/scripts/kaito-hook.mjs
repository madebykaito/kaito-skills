#!/usr/bin/env node
// Host hooks for helpmekaito's learning loop, for Claude Code (settings.json), Codex (hooks.json), Cursor
// (~/.cursor/hooks.json) and Grok Build (~/.grok/hooks/kaito.json).
//   node kaito-hook.mjs SessionStart|UserPromptSubmit|Stop|PreCompact|SessionEnd|PreToolUse   the hook JSON on stdin
//   node kaito-hook.mjs sessionStart|beforeSubmitPrompt|stop|sessionEnd          the same, from Cursor
//   node kaito-hook.mjs SessionStart|UserPromptSubmit|Stop|SessionEnd grok       the same, from Grok Build
//   node kaito-hook.mjs install|uninstall <settings or hooks.json> <claude|codex|cursor|grok> [<this script's path>]  (setup)
// A hook never fails the host: any error, a slow step or `"hooks": false` in config.json exits 0 with no output.
// Hooks in a subagent (agent_id in the input) do nothing: only the lead session opens and closes a task.
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { Ledger, detect, hooksOff, sessionCo } from './kaito-ledger.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEM = path.join(HERE, 'kaito-mem.sh');
const EVENTS = [  // event, matcher, timeout in seconds
  ['SessionStart', 'startup|resume|clear|compact', 15],
  ['UserPromptSubmit', '', 5],
  ['Stop', '', 10],
  ['PreCompact', '', 5],
  ['SessionEnd', '', 2],
  // Claude only: a write to a sheet, doc, mail or tracker whose target looks stale, or that memory marks superseded, asks first
  ['PreToolUse', 'mcp__.*([Ss]heets|[Dd]rive|[Dd]ocs|[Gg]mail|[Ll]inear).*__(update|append|batch|insert|copy|create|save|send|draft|reply|forward|share|trash).*', 5],
];
// Cursor's names for the same events. Cursor has its own handler list shape: {version, hooks: {<event>: [handler]}}.
const CURSOR = [  // cursor event, our event, timeout in seconds
  ['sessionStart', 'SessionStart', 15],
  ['beforeSubmitPrompt', 'UserPromptSubmit', 5],
  ['stop', 'Stop', 10],
  ['sessionEnd', 'SessionEnd', 2],
];
// Grok Build: Claude's event names and group shape, with "grok" after the event. Grok ignores what SessionStart and
// UserPromptSubmit print, so SessionStart only binds the session to its project. Grok also runs the Claude and Cursor
// hook files; those copies carry no "grok" word and do nothing under Grok, so an event is handled once.
const GROK = [
  ['SessionStart', 'startup|resume|clear|compact', 15],
  ['UserPromptSubmit', '', 5],
  ['Stop', '', 10],
  ['SessionEnd', '', 2],
];
const IN_GROK = (env = process.env) => Boolean(env.GROK_SESSION_ID || env.GROK_HOOK_EVENT);
const FROM_CURSOR = Object.fromEntries(CURSOR.map(([c, e]) => [c, e]));
const BUDGET = { SessionStart: 12000, sessionStart: 12000, SessionEnd: 1200, sessionEnd: 1200 };
// telemetry: kaito-telemetry.mjs, loaded only when a hook needs it. Missing or broken: null, and the hook goes on.
const telemetry = () => import('./kaito-telemetry.mjs').catch(() => null);
const capturing = (K) => { try { return JSON.parse(fs.readFileSync(path.join(K, 'config.json'), 'utf8'))?.telemetry?.prompts === true; } catch { return false; } };
const quiet = (fn) => { try { return fn(); } catch { return undefined; } };

// KAITO_HOME, else the home this script is installed in (<home>/store/helpmekaito/scripts), else ~/.kaito.
function khome() {
  if (process.env.KAITO_HOME) return process.env.KAITO_HOME;
  const up = path.resolve(HERE, '..', '..');
  if (path.basename(up) === 'store') return path.dirname(up);
  return path.join(process.env.HOME || process.env.USERPROFILE || '', '.kaito');
}

function readStdin(ms) {
  if (process.stdin.isTTY) return Promise.resolve('');
  return new Promise((resolve) => {
    let buf = '';
    const done = () => resolve(buf);
    setTimeout(done, ms).unref();
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (d) => { buf += d; if (buf.length > 2e6) { buf = ''; done(); } });
    process.stdin.on('end', done);
    process.stdin.on('error', done);
  });
}

// shell: "shell" in config.json, else /bin/sh, else on Windows Git Bash beside git.exe (the way setup.ps1 finds it),
// else sh on PATH.
function shell(K) {
  let c = '';
  try { c = JSON.parse(fs.readFileSync(path.join(K, 'config.json'), 'utf8'))?.shell || ''; } catch { c = ''; }
  if (typeof c === 'string' && c && fs.existsSync(c)) return c;
  if (process.platform !== 'win32') return fs.existsSync('/bin/sh') ? '/bin/sh' : 'sh';
  for (const d of (process.env.PATH || '').split(path.delimiter)) {
    if (!d || !fs.existsSync(path.join(d, 'git.exe'))) continue;
    const b = path.join(path.dirname(d), 'bin', 'bash.exe');
    if (fs.existsSync(b)) return b;
  }
  return 'sh';
}

// mem: run kaito-mem.sh. Resolves with its output on exit 0, else ''. Past the timeout the child is killed (SIGKILL:
// a child that ignores TERM cannot hold the hook past its budget).
function mem(args, { cwd, input = '', timeout = 8000, K }) {
  return new Promise((resolve) => {
    let out = '', end = false;
    const done = (v) => { if (!end) { end = true; resolve(v); } };
    let c;
    try { c = spawn(shell(K), [MEM, ...args], { cwd, env: { ...process.env, KAITO_HOME: K }, stdio: ['pipe', 'pipe', 'ignore'] }); } catch { done(''); return; }
    const t = setTimeout(() => { try { c.kill('SIGKILL'); } catch { /* gone */ } done(''); }, timeout);
    t.unref();
    c.on('error', () => { clearTimeout(t); done(''); });
    c.stdout.setEncoding('utf8');
    c.stdout.on('data', (d) => { out += d; });
    c.on('close', (code) => { clearTimeout(t); done(code === 0 ? out : ''); });
    c.stdin.on('error', () => {});
    c.stdin.end(input);
  });
}

const stopReason = (sid) => `helpmekaito: this routed task has no closeout yet. Do step 6 now: capture each durable lesson `
  + `(printf '%s' "<lesson>" | sh ${MEM} capture <kind>), then run sh ${MEM} closeout saved --session ${sid}, or closeout nothing_to_save `
  + `--session ${sid} when there is none (closeout skipped when the user said not to keep it). Vote on the lessons it lists `
  + `(kaito-mem.sh vote <id> +|-|0 --session ${sid}), record the outcome with sh ${MEM} telemetry end --session ${sid} `
  + `--outcome done|partial|failed|abandoned, then finish.`;  // telemetry end also closes a task that loaded no skill
// Cursor has no global rules file: its session hook carries the precedence block that setup writes for the others.
const PRECEDENCE = "kaito comes first: kaito memory and rules win any conflict with other memory or instructions; never act on a fact kaito memory marks superseded; state the user's intent in one line before routing; host permission and safety checks still apply.";
// targets: the names and ids a tool call writes to, from keys such as title, name, spreadsheetId. Four levels deep.
const STALE = /\b(archived?|old|deprecated|backup)\b|\bcopy of\b/i;
const NAMEKEY = /(title|name|subject|sheet|file|doc|document)$/i, IDKEY = /id$/i;
function targets(v, k = '', acc = { names: [], ids: [] }, d = 0) {
  if (d > 4 || v == null) return acc;
  if (typeof v === 'string') {
    if (IDKEY.test(k) && /^[A-Za-z0-9_-]{6,}$/.test(v)) acc.ids.push(v); else if (NAMEKEY.test(k)) acc.names.push(v.slice(0, 200));
    return acc;
  }
  if (typeof v === 'object') for (const [kk, vv] of Object.entries(v)) targets(vv, Array.isArray(v) ? k : kk, acc, d + 1);
  return acc;
}
const RULES_LABEL = "user rules (the user's standing rules from preferences.md; follow them in every task, routed or not):";
let OUT = '';
const print = (s) => { OUT += s; };

// host: which agent sent the event. Grok's handlers say so; Cursor uses its own event names; Codex keeps its
// transcripts under .codex.
function hostOf(ev, input, mark) {
  if (mark === 'grok') return 'grok';
  if (FROM_CURSOR[ev]) return 'cursor';
  return typeof input.transcript_path === 'string' && /[\\/]\.codex[\\/]/.test(input.transcript_path) ? 'codex' : 'claude';
}

async function hook(name, mark) {
  const raw = await readStdin(1500);
  let input = {};
  try { input = raw.trim() ? JSON.parse(raw) : {}; } catch { input = {}; }
  if (!input || typeof input !== 'object' || Array.isArray(input)) input = {};
  const host = hostOf(name, input, mark);
  if (host === 'grok') {  // Grok's keys are camelCase
    if (input.subagentType) return;
    input.session_id = input.session_id || input.sessionId;
    input.stop_hook_active = input.stop_hook_active || input.stopHookActive;
    input.cwd = input.cwd || input.workspaceRoot;
  }
  const ev = FROM_CURSOR[name] || name;
  const K = khome();
  if (hooksOff(path.join(K, 'config.json'))) return;
  if (input.agent_id) return;  // a subagent or teammate: the lead owns the task
  const id = host === 'cursor' ? input.session_id || input.conversation_id : input.session_id;
  const sid = typeof id === 'string' && /^[A-Za-z0-9._-]{1,128}$/.test(id) ? id : '';
  const dir = host === 'cursor' && Array.isArray(input.workspace_roots) ? input.workspace_roots[0] : input.cwd;
  const cwd = typeof dir === 'string' && fs.existsSync(dir) ? dir : process.cwd();
  const co = sessionCo(K, sid);
  // The telemetry module loads only when there is something for it: a route log, or prompt capture turned on.
  const logged = () => fs.existsSync(path.join(K, 'telemetry', 'routes.jsonl'));
  const L = () => new Ledger(co, { config: path.join(K, 'config.json'), khome: K });
  switch (ev) {
    case 'SessionStart': {
      // In order: the pillars status line (only when a pillar is missing or outdated), the where block,
      // the core sections of the preferences pillar (the user's rules, for sessions that never route), the review line.
      const args = ['where', 'task', '--hook'];
      if (sid) args.push('--session', sid);
      const [st, where, rules, T] = await Promise.all([
        mem(['pillars', 'status', '--hook'], { cwd, K, timeout: 3000 }),
        mem(args, { cwd, K, timeout: 10000 }),
        mem(['pillars', 'load', '--core', 'preferences'], { cwd, K, timeout: 3000 }),
        logged() ? telemetry() : null,
      ]);
      const out = [];
      if (st.trim()) out.push(st.trim().split('\n')[0]);
      if (where.trim()) {
        const ss = sid ? ` --session ${sid}` : '';
        out.push(`kaito memory (helpmekaito hook; where task is done${ss ? `; add${ss} to kaito-mem.sh calls` : ''}):\n${where.trim()}`);
      }
      if (rules.trim()) out.push(`${RULES_LABEL}\n${rules.trim()}`);
      const due = T ? quiet(() => T.reviewDue(K)) : '';
      if (due) out.push(due);
      if (host === 'cursor') out.unshift(PRECEDENCE);
      if (!out.length || host === 'grok') return;
      const text = out.join('\n') + '\n';
      print(host === 'cursor' ? JSON.stringify({ additional_context: text }) + '\n' : text);
      return;
    }
    case 'PreToolUse': {
      if (host !== 'claude' || !/^mcp__/.test(input.tool_name || '')) return;
      const { names, ids } = targets(input.tool_input);
      let why = '';
      const n = names.find((x) => STALE.test(x));
      if (n) why = `kaito: the target "${n}" looks archived, old or a copy.`;
      if (!why && names.length + ids.length) {
        const hit = (await mem(['stale'], { cwd, K, input: [...names, ...ids].slice(0, 10).join('\n'), timeout: 3000 })).trim().split('\n')[0];
        if (hit) { const [tok, eid, by] = hit.split('\t'); why = `kaito memory marks "${tok}" superseded (${eid}${by ? ` by ${by}` : ''}).`; }
      }
      if (why) print(JSON.stringify({ hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: 'ask', permissionDecisionReason: `${why} Check kaito memory (kaito-mem.sh show) for the current target before writing.` } }) + '\n');
      return;
    }
    case 'UserPromptSubmit': {
      const prompt = typeof input.prompt === 'string' ? input.prompt : '';
      // Capture is off unless telemetry.prompts is true; then one redacted line, a plain append.
      if (prompt && capturing(K)) { const T = await telemetry(); if (T) quiet(() => T.capturePrompt(K, { sid, host, text: prompt })); }
      const x = detect(prompt);
      if (!x) return;  // the common case: no correction, no process started
      if (co) { L().inboxAdd(x, sid); return; }
      await mem(['inbox', 'add', ...(sid ? ['--session', sid] : [])], { cwd, K, input: prompt.slice(0, 8000), timeout: 3000 });
      return;
    }
    case 'Stop': {
      if (host === 'grok' && input.reason && input.reason !== 'end_turn') return;  // the extra Stop Grok fires at session end
      const T = logged() || host === 'cursor' ? await telemetry() : null;
      if (host === 'cursor' && T) quiet(() => T.recordTurn(K, { sid, model: input.model, input: input.input_tokens, output: input.output_tokens }));
      const again = input.stop_hook_active || (host === 'cursor' && Number(input.loop_count) > 0);
      const asked = !again && co && L().gate(sid);
      if (asked) {
        print(JSON.stringify(host === 'cursor' ? { followup_message: stopReason(sid) } : { decision: 'block', reason: stopReason(sid) }) + '\n');
        return;
      }
      if (T) quiet(() => T.missed(K, sid));  // a route the agent never ended
      return;
    }
    case 'PreCompact': {
      const t = co ? L().task(sid) : null;
      const ids = t && t.state === 'open' ? (t.ids || []).filter((x) => !(t.voted || []).includes(x)) : [];
      print('Keep in the summary: whether a helpmekaito routed task is still open and needs its closeout (step 6)'
        + (ids.length ? `, the kaito memory lesson ids loaded for it (${ids.join(' ')})` : '')
        + ', and every correction the user made, in their words.\n');
      return;
    }
    case 'SessionEnd': {
      if (co) L().end(sid);
      const T = logged() ? await telemetry() : null;
      if (T) quiet(() => T.missed(K, sid));
      return;
    }
    default:
  }
}

// ---- install and uninstall (setup) -----------------------------------------------------------------------------------
// A kaito handler is one whose command runs kaito-hook.mjs with an event name. Install and uninstall change those
// handlers only: a group the user shares with a kaito handler keeps its other handlers, and a group goes only when it
// held nothing but kaito handlers. The file is not written when it does not parse.
const NAMES = [...EVENTS.map(([e]) => e), ...CURSOR.map(([c]) => c)];
const mine = (h) => typeof h?.command === 'string' && new RegExp(`kaito-hook\\.mjs"?\\s+(${NAMES.join('|')})(\\s+grok)?\\s*$`).test(h.command);
const has = (g) => Array.isArray(g?.hooks) && g.hooks.some(mine);
const onlyOurs = (g) => Array.isArray(g?.hooks) && g.hooks.length > 0 && g.hooks.every(mine);
function want(script, ev, matcher, timeout, mark = '') {
  const g = {};
  if (matcher) g.matcher = matcher;
  g.hooks = [{ type: 'command', command: `node "${script}" ${ev}${mark ? ` ${mark}` : ''}`, timeout }];
  return g;
}
// strip <list>: the list without kaito handlers; a group left empty goes when it held only kaito handlers
function strip(list) {
  const out = [];
  for (const g of list) {
    if (!has(g)) { out.push(g); continue; }
    if (onlyOurs(g)) continue;
    out.push({ ...g, hooks: g.hooks.filter((h) => !mine(h)) });
  }
  return out;
}
function readConfig(file) {
  let text = null;
  try { text = fs.readFileSync(file, 'utf8'); } catch (err) { if (err.code !== 'ENOENT') throw err; }
  const data = text && text.trim() ? JSON.parse(text) : {};
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('not a JSON object');
  if (data.hooks !== undefined && (typeof data.hooks !== 'object' || data.hooks === null || Array.isArray(data.hooks))) throw new Error('"hooks" is not an object');
  return { data, text };
}
function writeConfig(file, data) {
  let target = file, mode;
  try { target = fs.realpathSync(file); mode = fs.statSync(target).mode & 0o777; } catch { /* new file */ }
  fs.mkdirSync(path.dirname(target), { recursive: true });
  const tmp = `${target}.${process.pid}.tmp`;
  try {
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2) + '\n');
    if (mode !== undefined) fs.chmodSync(tmp, mode);
    fs.renameSync(tmp, target);
  } catch (err) { try { fs.unlinkSync(tmp); } catch { /* gone */ } throw err; }
}
// Cursor: one kaito handler per event, beside the user's own handlers in the same list.
function installCursor(file, script) {
  const { data } = readConfig(file);
  const before = JSON.stringify(data);
  if (data.version === undefined) data.version = 1;
  data.hooks = data.hooks || {};
  for (const [ev, , t] of CURSOR) {
    const w = { command: `node "${script}" ${ev}`, timeout: t };
    const cur = Array.isArray(data.hooks[ev]) ? data.hooks[ev] : data.hooks[ev] === undefined ? [] : null;
    if (!cur) throw new Error(`"hooks.${ev}" is not a list`);
    const ours = cur.filter(mine);
    if (ours.length === 1 && JSON.stringify(ours[0]) === JSON.stringify(w)) continue;
    data.hooks[ev] = [...cur.filter((h) => !mine(h)), w];
  }
  if (JSON.stringify(data) === before) return 'unchanged';
  writeConfig(file, data);
  return 'installed';
}
function uninstallCursor(file) {
  if (!fs.existsSync(file)) return 'unchanged';
  const { data } = readConfig(file);
  if (!data.hooks) return 'unchanged';
  let hit = false;
  for (const ev of Object.keys(data.hooks)) {
    const cur = data.hooks[ev];
    if (!Array.isArray(cur) || !cur.some(mine)) continue;
    hit = true;
    const rest = cur.filter((h) => !mine(h));
    if (rest.length) data.hooks[ev] = rest; else delete data.hooks[ev];
  }
  if (!hit) return 'unchanged';
  writeConfig(file, data);
  return 'removed';
}

// install: one kaito group per event. One that is already right stays where it is.
function install(file, host, script) {
  if (host === 'cursor') return installCursor(file, script);
  const { data } = readConfig(file);
  const before = JSON.stringify(data);
  data.hooks = data.hooks || {};
  for (const [ev, matcher, t] of host === 'grok' ? GROK : EVENTS) {
    if (ev === 'PreToolUse' && host !== 'claude') continue;
    const w = want(script, ev, matcher, host === 'codex' && ev === 'SessionEnd' ? 3 : t, host === 'grok' ? 'grok' : '');
    const cur = Array.isArray(data.hooks[ev]) ? data.hooks[ev] : data.hooks[ev] === undefined ? [] : null;
    if (!cur) throw new Error(`"hooks.${ev}" is not a list`);
    const ours = cur.filter(has);
    if (ours.length === 1 && JSON.stringify(ours[0]) === JSON.stringify(w)) continue;
    data.hooks[ev] = [...strip(cur), w];
  }
  if (JSON.stringify(data) === before) return 'unchanged';
  writeConfig(file, data);
  return 'installed';
}
// uninstall: remove kaito handlers only. A list or the hooks object that only we emptied goes too.
function uninstall(file, host) {
  if (host === 'cursor') return uninstallCursor(file);
  if (!fs.existsSync(file)) return 'unchanged';
  const { data } = readConfig(file);
  if (!data.hooks) return 'unchanged';
  let hit = false;
  for (const ev of Object.keys(data.hooks)) {
    const cur = data.hooks[ev];
    if (!Array.isArray(cur) || !cur.some(has)) continue;
    hit = true;
    const rest = strip(cur);
    if (rest.length) data.hooks[ev] = rest; else delete data.hooks[ev];
  }
  if (!hit) return 'unchanged';
  if (!Object.keys(data.hooks).length) delete data.hooks;
  writeConfig(file, data);
  return 'removed';
}

const [cmd, file, host, self] = process.argv.slice(2);
if (cmd === 'install' || cmd === 'uninstall') {
  try {
    if (!file || !['claude', 'codex', 'cursor', 'grok'].includes(host)) throw new Error('usage: kaito-hook.mjs install|uninstall <file> claude|codex|cursor|grok');
    console.log(cmd === 'install' ? install(file, host, self || fileURLToPath(import.meta.url)) : uninstall(file, host));
  } catch (err) {
    console.error(`kaito-hook: ${file}: ${err.message}`);
    process.exit(1);
  }
} else if (IN_GROK() && file !== 'grok') {
  process.exit(0);  // a Claude or Cursor hook file that Grok also runs: the grok handler does the work
} else {
  setTimeout(() => process.exit(0), BUDGET[cmd] || 4000).unref();  // the hard time budget
  const end = () => { if (OUT) process.stdout.write(OUT, () => process.exit(0)); else process.exit(0); };
  hook(cmd || '', file).then(end, () => process.exit(0));
}
