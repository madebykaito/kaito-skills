#!/usr/bin/env node
// Full backup and restore of the memory folder. Run through kaito-mem.sh backup|restore, which holds the memory lock.
//   backup --memory <dir> [--local-skills <dir>] --self <kaito-mem.sh> [--label <text>]
//   restore --memory <dir> [--local-skills <dir>] --self <kaito-mem.sh> --ref <date|path> [--yes]
// A backup is a sibling folder memory-backup-<date>[-<label>][-<n>] with kaito-backup.json: version, file count, bytes
// and the size and sha256 of every file. It is built in a .partial folder, each file written and synced, then every
// file is read back and checked against the manifest before the folder gets its name and success is printed. A synced
// folder (iCloud) can hold files that are not downloaded yet: those stop the backup instead of being skipped.
// Restore checks the backup against its manifest, copies it beside the memory folder and checks the copy, then moves
// the memory folder to memory-pre-restore-<timestamp> and puts the copy in its place. Without --yes it changes nothing.
// The promoted skills ($KAITO_HOME/local-skills) go into the backup's .local-skills folder, listed under local_skills in
// the manifest, and come back the same way (the old folder moves to local-skills-pre-restore-<timestamp>). A backup
// with none of them, such as an older one, leaves that folder alone.
// Exit codes: 0 ok, 1 failed or refused, 2 usage, 4 no such backup.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { userDirProblem } from './kaito-skills.mjs';

const MANIFEST = 'kaito-backup.json', SKILLS = '.local-skills';
class Exit extends Error { constructor(code, msg) { super(msg); this.code = code; } }
const die = (code, msg) => { throw new Exit(code, msg); };
const say = (s) => process.stdout.write(s + '\n');
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const q = (s) => `'${String(s).replace(/'/g, `'\\''`)}'`;  // a path the shell reads back as one word

function args(argv) {
  const o = { cmd: argv[0] || '' };
  for (let i = 1; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--yes') o.yes = true;
    else if (['--memory', '--local-skills', '--self', '--label', '--ref'].includes(a) && i + 1 < argv.length) o[a.slice(2)] = argv[++i];
    else die(2, `kaito-backup: unknown argument ${a}`);
  }
  return o;
}
const NOW = process.env.KAITO_NOW ? new Date(process.env.KAITO_NOW) : new Date();
const pad = (n) => String(n).padStart(2, '0');
function today() {
  const t = process.env.KAITO_TODAY;
  if (t && /^\d{4}-\d{2}-\d{2}$/.test(t)) return t;
  const d = isNaN(NOW) ? new Date() : NOW;
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}
function stamp() {
  const d = isNaN(NOW) ? new Date() : NOW;
  return `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}-${pad(d.getHours())}${pad(d.getMinutes())}${pad(d.getSeconds())}`;
}
const real = (p) => { try { return fs.realpathSync(p); } catch { return path.resolve(p); } };
// free <dir> <base>: base, else base-2, base-3, ... (no file or folder of that name, and no .partial one)
function free(dir, base) {
  let n = base;
  for (let i = 2; fs.existsSync(path.join(dir, n)) || fs.existsSync(path.join(dir, `${n}.partial`)); i++) n = `${base}-${i}`;
  return path.join(dir, n);
}

// walk: every folder, file and link under root, sorted. The lock, temp files of a crashed write and Finder's .DS_Store
// are left out. iCloud placeholders (.<name>.icloud: a file not downloaded) are collected so the caller can stop.
// plain (the promoted skills): every entry is kept as it is, since a skill's own files may have any name.
const SKIP = (name) => name === '.lock' || name === '.DS_Store' || /\.\d+\.tmp$/.test(name);
function walk(root, top = true, plain = false) {
  const out = { dirs: [], files: [], links: [], cloud: [] };
  const go = (rel) => {
    let names;
    try { names = fs.readdirSync(path.join(root, rel)); } catch (err) { die(1, `kaito-backup: could not read ${path.join(root, rel)}: ${err.code || err.message}`); }
    for (const n of names.sort()) {
      if (!plain && (SKIP(n) || (top && rel === '' && n === MANIFEST))) continue;
      const r = rel ? `${rel}/${n}` : n;
      if (!plain && /^\..+\.icloud$/.test(n)) { out.cloud.push(rel ? `${rel}/${n.slice(1, -7)}` : n.slice(1, -7)); continue; }
      const st = fs.lstatSync(path.join(root, r));
      if (st.isSymbolicLink()) out.links.push({ path: r, link: fs.readlinkSync(path.join(root, r)) });
      else if (st.isDirectory()) { out.dirs.push(r); go(r); } else if (st.isFile()) out.files.push(r);
    }
  };
  go('');
  return out;
}
function writeSynced(f, buf, mode) {
  fs.mkdirSync(path.dirname(f), { recursive: true });
  const fd = fs.openSync(f, 'wx', mode & 0o777 || 0o644);
  try { let o = 0; while (o < buf.length) o += fs.writeSync(fd, buf, o, buf.length - o); fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
}
// copyTree: the dirs, files and links of a manifest from src to dst. Each file is checked against the manifest as it
// is read, so a source that changed or a placeholder that came back empty stops the copy.
// fresh: dst must not exist yet (made here, never a link already there), so nothing is written through a link.
function copyTree(src, dst, man, fresh = false) {
  if (fresh) fs.mkdirSync(dst); else fs.mkdirSync(dst, { recursive: true });
  for (const d of man.dirs) fs.mkdirSync(path.join(dst, d), { recursive: true });
  for (const f of man.entries) {
    const from = path.join(src, f.path);
    const buf = fs.readFileSync(from);
    if (buf.length !== f.size || sha(buf) !== f.sha256) die(1, `kaito-backup: ${f.path} changed while it was copied; nothing was changed, run it again`);
    writeSynced(path.join(dst, f.path), buf, f.mode);
    if (f.mtimeMs) try { fs.utimesSync(path.join(dst, f.path), new Date(), new Date(f.mtimeMs)); } catch { /* the time is a nicety */ }
  }
  for (const l of man.links) { fs.mkdirSync(path.dirname(path.join(dst, l.path)), { recursive: true }); fs.symlinkSync(l.link, path.join(dst, l.path)); }
}
// check <dir> <manifest>: the problems found, at most a few. Every file is read back and hashed.
function check(dir, man) {
  const bad = [];
  let bytes = 0;
  for (const f of man.entries) {
    let buf;
    try { buf = fs.readFileSync(path.join(dir, f.path)); } catch { bad.push(`${f.path} is missing`); continue; }
    bytes += buf.length;
    if (buf.length !== f.size) bad.push(`${f.path} has ${buf.length} bytes, the manifest says ${f.size}`);
    else if (sha(buf) !== f.sha256) bad.push(`${f.path} does not match its sha256`);
  }
  for (const l of man.links) {
    let t = null;
    try { t = fs.readlinkSync(path.join(dir, l.path)); } catch { /* missing */ }
    if (t !== l.link) bad.push(`link ${l.path} is missing or changed`);
  }
  for (const d of man.dirs) if (!fs.existsSync(path.join(dir, d))) bad.push(`folder ${d} is missing`);
  if (man.entries.length !== man.files) bad.push(`the manifest lists ${man.entries.length} files but counts ${man.files}`);
  if (!bad.length && bytes !== man.bytes) bad.push(`the files hold ${bytes} bytes, the manifest says ${man.bytes}`);
  return bad;
}
// checkAll: the memory files and the promoted skills of a backup
const checkAll = (dir, man) => [...check(dir, man), ...(man.local_skills ? check(path.join(dir, SKILLS), man.local_skills).map((b) => `local skills: ${b}`) : [])];
// readManifest: the manifest of a backup folder, with every path checked to stay inside it
function readManifest(dir) {
  let man;
  try { man = JSON.parse(fs.readFileSync(path.join(dir, MANIFEST), 'utf8')); } catch { return null; }
  return validManifest(man) && (man.local_skills === undefined || validManifest({ version: 1, ...man.local_skills })) ? man : null;
}
function validManifest(man) {
  const safe = (p) => typeof p === 'string' && p && !path.isAbsolute(p) && !p.split(/[\\/]/).some((x) => x === '..' || x === '');
  // the memory files never use the name the promoted skills are kept under
  const mine = (p) => safe(p) && p.split(/[\\/]/)[0] !== SKILLS;
  if (!man || !['entries', 'dirs', 'links'].every((k) => Array.isArray(man[k]))) return null;
  if (!man.entries.every((f) => mine(f.path)) || !man.dirs.every(mine) || !man.links.every((l) => mine(l.path))) return null;
  if (!man || man.version !== 1 || !Array.isArray(man.entries) || !Array.isArray(man.dirs) || !Array.isArray(man.links)) return false;
  if (!Number.isInteger(man.files) || !Number.isInteger(man.bytes)) return false;
  if (!man.entries.every((f) => safe(f.path) && Number.isInteger(f.size) && /^[0-9a-f]{64}$/.test(f.sha256 || ''))) return false;
  if (!man.dirs.every(safe) || !man.links.every((l) => safe(l.path) && typeof l.link === 'string')) return false;
  return true;
}
// survey <dir> <walk>: the manifest fields of a folder, every file read and hashed
function survey(dir, t) {
  const man = { files: 0, bytes: 0, dirs: t.dirs, links: t.links, entries: [] };
  for (const r of t.files) {
    const f = path.join(dir, r);
    let buf;
    try { buf = fs.readFileSync(f); } catch (err) { die(1, `kaito-backup: could not read ${f} (${err.code || err.message}); if it is in iCloud, download it first. Nothing was backed up`); }
    const st = fs.statSync(f);
    man.entries.push({ path: r, size: buf.length, sha256: sha(buf), mode: st.mode & 0o777, mtimeMs: Math.round(st.mtimeMs) });
    man.files++; man.bytes += buf.length;
  }
  return man;
}
// skillsOf: the promoted skills folder, or '' when there is none (or it sits inside the memory folder already)
function skillsOf(o, M) {
  const d = o['local-skills'] ? real(o['local-skills']) : '';
  return d && fs.existsSync(d) && fs.statSync(d).isDirectory() && !(d + path.sep).startsWith(M + path.sep) ? d : '';
}

function backup(o) {
  const M = real(o.memory);
  if (!fs.existsSync(M) || !fs.statSync(M).isDirectory()) die(1, `kaito-backup: there is no memory folder at ${M}`);
  if (o.label !== undefined && !/^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$/.test(o.label)) die(2, 'kaito-backup: --label takes up to 40 letters, digits, dots, dashes or underscores');
  if (fs.existsSync(path.join(M, SKILLS)) || (() => { try { return fs.lstatSync(path.join(M, SKILLS)); } catch { return null; } })()) {
    die(1, `kaito-backup: ${path.join(M, SKILLS)} is in the memory folder, but a backup keeps the promoted skills under that name; move it out, then run the backup again`);
  }
  const t = walk(M);
  if (t.cloud.length) {
    die(1, [`kaito-backup: ${t.cloud.length} files are in iCloud but not downloaded to this Mac, so nothing was backed up:`,
      ...t.cloud.slice(0, 5).map((x) => `  ${x}`), ...(t.cloud.length > 5 ? [`  and ${t.cloud.length - 5} more`] : []),
      `Download them (Finder: right-click the folder, Download Now; or brctl download ${q(M)}), then run the backup again.`].join('\n'));
  }
  const dst = free(path.dirname(M), `memory-backup-${today()}${o.label ? `-${o.label}` : ''}`);
  const tmp = `${dst}.partial`;
  const man = { version: 1, created: (isNaN(NOW) ? new Date() : NOW).toISOString(), source: M, ...survey(M, t) };
  const L = skillsOf(o, M);
  if (L) man.local_skills = survey(L, walk(L, false, true));
  try {
    copyTree(M, tmp, man);
    if (L) copyTree(L, path.join(tmp, SKILLS), man.local_skills, true);
    writeSynced(path.join(tmp, MANIFEST), Buffer.from(JSON.stringify(man, null, 1) + '\n'), 0o644);
    const back = readManifest(tmp);
    const bad = back ? checkAll(tmp, back) : ['the manifest could not be read back'];
    if (bad.length) die(1, `kaito-backup: the copy does not match its manifest, so it was removed: ${bad.slice(0, 3).join('; ')}`);
    fs.renameSync(tmp, dst);
  } catch (err) {
    fs.rmSync(tmp, { recursive: true, force: true });
    if (err instanceof Exit) throw err;
    die(1, `kaito-backup: could not write the backup (${err.code || err.message}); nothing was backed up`);
  }
  say(`backup: ${dst}`);
  say(`files=${man.files} bytes=${man.bytes} verified`);
  say(`restore: sh ${q(o.self)} restore ${q(dst)} --yes`);
  if (L) say(`local skills: files=${man.local_skills.files} bytes=${man.local_skills.bytes} verified`);
  return 0;
}

// find: a backup folder from a date (the one memory-backup-<date>* beside the memory folder) or a path
function find(M, ref) {
  const parent = path.dirname(M);
  if (/^\d{4}-\d{2}-\d{2}$/.test(ref)) {
    let names = [];
    try { names = fs.readdirSync(parent); } catch { names = []; }
    const hits = names.filter((n) => (n === `memory-backup-${ref}` || n.startsWith(`memory-backup-${ref}-`)) && !n.endsWith('.partial'))
      .map((n) => path.join(parent, n)).filter((p) => fs.existsSync(path.join(p, MANIFEST))).sort();
    if (!hits.length) die(4, `kaito-backup: no backup from ${ref} beside ${M}`);
    if (hits.length > 1) die(2, [`kaito-backup: ${hits.length} backups from ${ref}; pass the path of the one you mean:`, ...hits.map((h) => `  ${h}`)].join('\n'));
    return hits[0];
  }
  let p = ref;
  if (p === '~' || p.startsWith('~/')) p = path.join(os.homedir(), p.slice(1));
  p = path.resolve(p);
  if (!fs.existsSync(p) || !fs.statSync(p).isDirectory()) die(4, `kaito-backup: no backup folder at ${p}`);
  return real(p);
}

function restore(o) {
  if (!o.ref) die(2, 'usage: kaito-mem.sh restore <date|path> [--yes]');
  const M = real(o.memory);
  const src = find(M, o.ref);
  if (src === M) die(2, 'kaito-backup: that is the memory folder itself, not a backup');
  const man = readManifest(src);
  if (!man) die(1, `kaito-backup: restore refused: ${src} has no readable ${MANIFEST}; nothing was changed`);
  const bad = checkAll(src, man);
  if (bad.length) die(1, [`kaito-backup: restore refused: the backup does not match its manifest; nothing was changed`, ...bad.slice(0, 5).map((b) => `  ${b}`)].join('\n'));
  const has = fs.existsSync(M);
  const pre = free(path.dirname(M), `memory-pre-restore-${stamp()}`);
  const sk = o['local-skills'] ? man.local_skills : undefined, L = sk ? path.resolve(o['local-skills']) : '';
  const why = sk ? userDirProblem(L) : '';
  if (why) die(1, `kaito-backup: restore refused: ${why}; nothing was changed`);
  const hasL = !!L && fs.existsSync(L), preL = L && free(path.dirname(L), `local-skills-pre-restore-${stamp()}`);
  if (!o.yes) {
    say(`backup: ${src} verified, files=${man.files} bytes=${man.bytes}`);
    if (has) say(`would move: ${M} -> ${pre}`);
    say(`would restore: ${man.files} files into ${M}`);
    if (hasL) say(`would move: ${L} -> ${preL}`);
    if (sk) say(`would restore: ${sk.files} local skill files into ${L}`);
    say('nothing was changed; add --yes to restore');
    return 0;
  }
  const tmp = free(path.dirname(M), `.memory-restore-${process.pid}`), tmpL = L && free(path.dirname(L), `.local-skills-restore-${process.pid}`);
  const drop = () => { for (const d of [tmp, tmpL]) if (d) fs.rmSync(d, { recursive: true, force: true }); };
  try {
    copyTree(src, tmp, man);
    if (sk) copyTree(path.join(src, SKILLS), tmpL, sk, true);
    const b2 = [...check(tmp, man), ...(sk ? check(tmpL, sk) : [])];
    if (b2.length) die(1, `kaito-backup: the restored copy does not match the manifest; nothing was changed: ${b2.slice(0, 3).join('; ')}`);
  } catch (err) {
    drop();
    if (err instanceof Exit) throw err;
    die(1, `kaito-backup: could not copy the backup (${err.code || err.message}); nothing was changed`);
  }
  // The skills go first: they can be put back if the memory folder cannot be replaced.
  let placed = false, aside = false;
  const undoL = () => {
    if (placed) fs.rmSync(L, { recursive: true, force: true });
    if (aside) try { fs.renameSync(preL, L); } catch { process.stderr.write(`kaito-backup: your local skills are at ${preL}; move that folder to ${L}\n`); }
  };
  if (sk) {
    try { if (hasL) { fs.renameSync(L, preL); aside = true; } fs.renameSync(tmpL, L); placed = true; } catch (err) {
      undoL(); drop();
      die(1, `kaito-backup: could not replace the local skills (${err.code || err.message}); nothing was changed`);
    }
  }
  if (has) {
    try { fs.renameSync(M, pre); } catch (err) {
      undoL(); drop();
      die(1, `kaito-backup: could not move the memory folder aside (${err.code || err.message}); nothing was changed`);
    }
  }
  try { fs.renameSync(tmp, M); } catch (err) {
    undoL();
    if (has) try { fs.renameSync(pre, M); } catch { die(1, `kaito-backup: the restore stopped: the memory folder is at ${pre} and the restored copy at ${tmp}; move one of them to ${M}`); }
    fs.rmSync(tmp, { recursive: true, force: true });
    die(1, `kaito-backup: could not put the backup in place (${err.code || err.message}); nothing was changed`);
  }
  if (has) fs.rmSync(path.join(pre, '.lock'), { recursive: true, force: true });  // this restore's own lock moved with it
  say(`restored: ${src} -> ${M}, files=${man.files} bytes=${man.bytes} verified`);
  if (has) say(`previous memory: ${pre}`);
  if (sk) say(`restored local skills: ${L}, files=${sk.files} bytes=${sk.bytes} verified`);
  if (aside) say(`previous local skills: ${preL}`);
  return 0;
}

try {
  const o = args(process.argv.slice(2));
  if (!o.memory || !o.self) die(2, 'usage: kaito-backup.mjs backup|restore --memory <dir> --self <kaito-mem.sh> ...');
  if (o.cmd === 'backup') process.exitCode = backup(o);
  else if (o.cmd === 'restore') process.exitCode = restore(o);
  else die(2, 'usage: kaito-mem.sh backup [--label <text>] | restore <date|path> [--yes]');
} catch (err) {
  if (!(err instanceof Exit)) throw err;
  if (err.message) process.stderr.write(err.message + '\n');
  process.exitCode = err.code;
}
