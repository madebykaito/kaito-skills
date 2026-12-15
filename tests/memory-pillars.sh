#!/bin/sh
# Pillar helpers for the memory tests. Source after lib.sh and mk_home.
# use_pillars: point MEM at a copy of the scripts folder whose kaito-mem.sh has "pillars set|rm|init". When the real
# pillar engine is in the repo (kaito-pillars.mjs) the copy uses it. Before it is, the copy gets a small fixture engine
# and a dispatch line for it; every call is logged to $KAITO_HOME/pillars.calls as tab-separated arguments.
# PM is the memory folder. pline <pillar> <section> <text>: the line is in that section of handoff/<pillar>.md (with or without a bullet).

use_pillars() {
  _pd="$HOME/kaito-scripts"; rm -rf "$_pd"; cp -R "$REPO/helpmekaito/scripts" "$_pd" || exit 1  # a copy: tests may swap helpers
  MEM="$_pd/kaito-mem.sh"; PM=$(sh "$MEM" dir)
  if [ -f "$_pd/kaito-pillars.mjs" ]; then
    FAKE_PILLARS=0
    (cd "${P:-$HOME}" && sh "$MEM" pillars init > /dev/null) || exit 1
    return 0
  fi
  FAKE_PILLARS=1
  awk '{ if ($0 == "  slug) echo \"$s\" ;;") print "  pillars) shift; node \"$here/kaito-pillars.mjs\" \"$M\" \"$@\"; exit ;;"; print }' \
    "$REPO/helpmekaito/scripts/kaito-mem.sh" > "$_pd/kaito-mem.sh" || exit 1
  grep -q '^  pillars) ' "$_pd/kaito-mem.sh" || { echo "  could not add the pillars fixture"; exit 1; }
  cat > "$_pd/kaito-pillars.mjs" <<'EOF'
// Test fixture: the pillar engine's set, rm and init, as the shared contract defines them.
import fs from 'node:fs';
import path from 'node:path';
const [M, cmd, ...a] = process.argv.slice(2);
const dir = path.join(M, 'handoff');
const S = {
  founder: ['Who', 'Accounts', 'People', 'Machine and tools', 'Where credentials live', 'Working hours', 'How the user works with agents', 'Not yet recorded'],
  preferences: ['Before acting', 'While working', 'Delegating to other agents', 'Tickets', 'Writing', 'Design and documents', 'Approval and safety', 'Memory'],
  state: ['Priorities', 'In flight', 'Waiting on the user', 'Scheduled automations'],
  entities: ['Ownership', 'Glossary', 'Decision log', 'Do not mix', 'Unconfirmed or contradictory'],
  voice: ['Core voice', 'By channel', 'Habits and knacks', 'Never', 'Real examples'],
  'prompt-log': ['Recurring asks', 'Reusable prompts', 'Corrections and frustrations', 'How they phrase things'],
  '00-start-here': ['What to load', 'Which source wins', 'Where a new fact goes', 'Boundaries'],
};
const file = (p) => path.join(dir, `${p}.md`);
const log = () => fs.appendFileSync(path.join(process.env.KAITO_HOME, 'pillars.calls'), [cmd, ...a].join('\t') + '\n');
const init = () => {
  fs.mkdirSync(dir, { recursive: true });
  for (const [p, secs] of Object.entries(S)) {
    if (fs.existsSync(file(p))) continue;
    fs.writeFileSync(file(p), [`# ${p}`, '', 'Fixture.', '', ...secs.flatMap((x) => [`## ${x}`, '', '_Hint._', '']), `<!-- kaito-pillar: ${p} v1 -->`, ''].join('\n'));
  }
};
const lines = (p) => fs.readFileSync(file(p), 'utf8').split('\n');
const put = (p, ls) => { fs.writeFileSync(`${file(p)}.tmp`, ls.join('\n')); fs.renameSync(`${file(p)}.tmp`, file(p)); };
const text = (l) => l.replace(/^- /, '');
if (cmd === 'init') { init(); process.exit(0); }
log();
if (cmd === 'set') {
  const [p, sec, line] = a; const ri = a.indexOf('--replace'); const rep = ri >= 0 ? a[ri + 1] : '';
  if (/token|password|```/i.test(line)) { console.error('refused'); process.exit(65); }
  init();
  const ls = lines(p);
  if (rep) { const i = ls.findIndex((l) => text(l) === rep); if (i >= 0) { ls[i] = `- ${line}`; put(p, ls); process.exit(0); } }
  if (ls.some((l) => text(l) === line)) process.exit(0);
  let i = ls.findIndex((l) => l === `## ${sec}`);
  if (i < 0) { console.error(`no section ${sec}`); process.exit(2); }
  let j = i + 1; while (j < ls.length && !/^## |^<!-- kaito-pillar/.test(ls[j])) j++;
  while (j > i + 1 && ls[j - 1] === '') j--;
  ls.splice(j, 0, `- ${line}`);
  put(p, ls); process.exit(0);
}
if (cmd === 'rm') {
  const [p, match] = a; const ls = lines(p); const i = ls.findIndex((l) => text(l) === match);
  if (i < 0) { console.error('no such line'); process.exit(4); }
  ls.splice(i, 1); put(p, ls); process.exit(0);
}
process.exit(2);
EOF
  node "$_pd/kaito-pillars.mjs" "$PM" init || exit 1
}

pline() {
  [ -f "$PM/handoff/$1.md" ] || return 1
  awk -v sec="## $2" -v t="$3" '
    /^## / { in_sec = ($0 == sec); next }
    in_sec { l = $0; sub(/^[-*] /, "", l); if (l == t) found = 1 }
    END { exit !found }' "$PM/handoff/$1.md"
}
# side <id>: the sidecar record of one id, as compact JSON ("null" when there is none)
side() { node -e 'const fs=require("fs");let d={};try{d=JSON.parse(fs.readFileSync(process.argv[1],"utf8"))}catch{};console.log(JSON.stringify(d[process.argv[2]]??null))' "$PM/handoff/.meta.json" "$1"; }
