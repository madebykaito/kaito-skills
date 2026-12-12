#!/usr/bin/env node
// Host hooks for helpmekaito's learning loop, for Claude Code (settings.json) and Codex (hooks.json).
//   node kaito-hook.mjs SessionStart|UserPromptSubmit|Stop|PreCompact|SessionEnd   the hook JSON on stdin
//   node kaito-hook.mjs install|uninstall <settings or hooks.json> <claude|codex> [<this script's path>]  (setup)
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
];
const BUDGET = { SessionStart: 12000, SessionEnd: 1200 };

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
  + `(kaito-mem.sh vote <id> +|-|0 --session ${sid}), then finish.`;
let OUT = '';
const print = (s) => { OUT += s; };

async function hook(ev) {
  const raw = await readStdin(1500);
  let input = {};
  try { input = raw.trim() ? JSON.parse(raw) : {}; } catch { input = {}; }
  const K = khome();
  if (hooksOff(path.join(K, 'config.json'))) return;
  if (input.agent_id) return;  // a subagent or teammate: the lead owns the task
  const sid = typeof input.session_id === 'string' && /^[A-Za-z0-9._-]{1,128}$/.test(input.session_id) ? input.session_id : '';
  const cwd = typeof input.cwd === 'string' && fs.existsSync(input.cwd) ? input.cwd : process.cwd();
  const co = sessionCo(K, sid);
  const L = () => new Ledger(co, { config: path.join(K, 'config.json'), khome: K });
  switch (ev) {
    case 'SessionStart': {
      const args = ['where', 'task', '--hook'];
      if (sid) args.push('--session', sid);
      const out = (await mem(args, { cwd, K, timeout: 10000 })).trim();
      if (!out) return;
      const ss = sid ? ` --session ${sid}` : '';
      print('kaito memory (helpmekaito; loaded by the session hook, so this session needs no `kaito-mem.sh where task` '
        + `for its first task; run \`kaito-mem.sh where --skill <name>${ss}\` when you load a skill, and end each routed task `
        + `with the closeout, step 6, adding${ss || ' nothing'} to closeout, vote and inbox):\n` + out + '\n');
      return;
    }
    case 'UserPromptSubmit': {
      if (!detect(input.prompt)) return;  // the common case: no correction, no process started
      if (co) { const x = detect(input.prompt); L().inboxAdd(x, sid); return; }
      await mem(['inbox', 'add', ...(sid ? ['--session', sid] : [])], { cwd, K, input: String(input.prompt).slice(0, 8000), timeout: 3000 });
      return;
    }
    case 'Stop': {
      if (input.stop_hook_active || !co) return;
      if (L().gate(sid)) print(JSON.stringify({ decision: 'block', reason: stopReason(sid) }) + '\n');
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
    case 'SessionEnd':
      if (co) L().end(sid);
      return;
    default:
  }
}

// ---- install and uninstall (setup) -----------------------------------------------------------------------------------
// A kaito handler is one whose command runs kaito-hook.mjs with an event name. Install and uninstall change those
// handlers only: a group the user shares with a kaito handler keeps its other handlers, and a group goes only when it
// held nothing but kaito handlers. The file is not written when it does not parse.
const NAMES = EVENTS.map(([e]) => e);
const mine = (h) => typeof h?.command === 'string' && new RegExp(`kaito-hook\\.mjs"?\\s+(${NAMES.join('|')})\\s*$`).test(h.command);
const has = (g) => Array.isArray(g?.hooks) && g.hooks.some(mine);
const onlyOurs = (g) => Array.isArray(g?.hooks) && g.hooks.length > 0 && g.hooks.every(mine);
function want(script, ev, matcher, timeout) {
  const g = {};
  if (matcher) g.matcher = matcher;
  g.hooks = [{ type: 'command', command: `node "${script}" ${ev}`, timeout }];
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
// install: one kaito group per event. One that is already right stays where it is.
function install(file, host, script) {
  const { data } = readConfig(file);
  const before = JSON.stringify(data);
  data.hooks = data.hooks || {};
  for (const [ev, matcher, t] of EVENTS) {
    const w = want(script, ev, matcher, host === 'codex' && ev === 'SessionEnd' ? 3 : t);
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
function uninstall(file) {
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
    if (!file || !['claude', 'codex'].includes(host)) throw new Error('usage: kaito-hook.mjs install|uninstall <file> claude|codex');
    console.log(cmd === 'install' ? install(file, host, self || fileURLToPath(import.meta.url)) : uninstall(file));
  } catch (err) {
    console.error(`kaito-hook: ${file}: ${err.message}`);
    process.exit(1);
  }
} else {
  setTimeout(() => process.exit(0), BUDGET[cmd] || 4000).unref();  // the hard time budget
  const end = () => { if (OUT) process.stdout.write(OUT, () => process.exit(0)); else process.exit(0); };
  hook(cmd || '').then(end, () => process.exit(0));
}
