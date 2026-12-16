#!/bin/sh
# Cross-project memory in $KAITO_HOME/memory (or memory.path). See references/memory.md.
# Usage: kaito-mem.sh dir | slug | label | backup [--label <text>] | restore <date|path> [--yes] | global migrate
#   | where [task] [--session <id>] | where --skills [--domain <d>] | where --skill <name> | where --path <file> | where --tool <name>
#   | note global|project|owner "<text>"         | capture <kind> [global] < lesson    (both reconcile and pass the write gate)
#   | learn <kind> "<text>" [global]             | propose ["<text>"]                  | apply add|update|confirm|retire ...
#   | forget|promote "<id or text>" [global|project|owner] | vote <id> +|-|0 | guard <id> "<enforced by>" | show
#   | archive list|restore <id> | curate | compact [--apply] [--days <n>] [--orphans] | stats | merge <old-slug>
#   | closeout saved|nothing_to_save|skipped|status | inbox list [--all]|add|drop <n>|clear (add reads a user prompt on stdin)
#   | codegraph-decision yes|no | set board|brief_fp "<value>" | local-skills (name<TAB>path<TAB>desc[<TAB>domain] lines on stdin)
#   | brief <fp> (brief_fp and the local_skill lines on stdin, in one write)
#   | skills domain <name> <domain> | skills stats [--repo|--all] [--skill <name>] [--json]
#   | skills promote|demote <name> [--apply] (a local skill copied to $KAITO_HOME/local-skills, kaito-skills.mjs)
#   | pillars status|init|migrate|gaps|set|rm|confirm|state|load|export ... (the seven pillar files, kaito-pillars.mjs)
#   | telemetry route|end|show | capture on|off|status | review due|run|propose|list|show|apply|reject (kaito-telemetry.mjs)
# kinds: correction|preference|worked|failed|convention. Options anywhere on the line: --owner <id> (one business owner's
# memory; from business/scripts/kaito-owner.mjs, no other owner's memory is read), --topic <kebab>, --scope <s>[,<s>]
# (project, global, path:<glob>, skill:<name>, tool:<name>), --replaces "<id or text>", --force (skips the write gate,
# never the secret check, and never for a global write: that is a line in handoff/preferences.md), --section "<heading>"
# (a global write's section in preferences.md), --src <word>, --type fact|learn|rule (show), --session <id> (the host session: where, vote,
# closeout and inbox act on that session's task and items), --hook (where task from kaito-hook.mjs: opens the session,
# not yet a routed task), --all (inbox list: every session's and owner's items, labelled).
# The project file is keyed on the repo's network remote (origin, else the first remote) when it has one, else on the
# checkout path. Entry work (parse, rank, reconcile, archive, compact) is in kaito-memory.mjs; this script finds the
# files, holds the lock and renames what the engine wrote.
set -eu
here=$(dirname "$0")
# pillars: its own options and no project lookup, so the session hook's status check stays cheap. pillars load --skill
# also records the route (telemetry route) and runs where --skill, which marks the task as routed and prints the
# lessons scoped to that skill after the pillars.
if [ "${1:-}" = pillars ]; then
  shift
  [ "${1:-}" = load ] || exec node "$here/kaito-pillars.mjs" "$@"
  # load also takes the route's --tier, --plan, --chain, --parallel and --kind, so one command records the route too.
  n=$#; i=0; sk=""; sid=""; tier=""; plan=""; chain=""; par=""; kind=""; prev=""
  while [ "$i" -lt "$n" ]; do
    a=$1; shift; i=$((i + 1))
    case "$prev" in
      --tier) tier=$a; prev=""; continue ;; --plan) plan=$a; prev=""; continue ;;
      --chain) chain=$a; prev=""; continue ;; --parallel) par=$a; prev=""; continue ;; --kind) kind=$a; prev=""; continue ;;
      --skill) sk=$a ;; --session) sid=$a ;;
    esac
    case "$a" in --tier|--plan|--chain|--parallel|--kind) prev=$a; continue ;; esac
    case "$prev" in --skill|--session|--pillars|--task|--budget|--core) prev="" ;; *) prev=$a ;; esac
    set -- "$@" "$a"
  done
  [ -n "$sk" ] || exec node "$here/kaito-pillars.mjs" "$@"
  # kinds: the copy each skill ran, from this repo (local) or the user store (user); --kind is the router's choice, else
  # it is found, and a weak local or user copy counts as store. The record counts each copy apart.
  kinds=$(sh "$0" skills kinds "$sk${chain:+,$chain}" "$kind" < /dev/null 2>/dev/null) || kinds=""
  KAITO_HOME="${KAITO_HOME:-$HOME/.kaito}" node "$here/kaito-telemetry.mjs" telemetry route --skill "$sk" --tier "${tier:-session}" ${kinds:+--kinds "$kinds"} \
    ${sid:+--session "$sid"} ${plan:+--plan "$plan"} ${chain:+--chain "$chain"} ${par:+--parallel "$par"} > /dev/null 2>&1 || :
  prc=0; node "$here/kaito-pillars.mjs" "$@" || prc=$?
  sh "$0" where --skill "$sk" ${sid:+--session "$sid"} < /dev/null || :
  exit "$prc"
fi
K="${KAITO_HOME:-$HOME/.kaito}"
# Telemetry, prompt capture and the review live in kaito-telemetry.mjs and take their own options.
# capture <kind> stays the lesson command below; only capture on|off|status is prompt capture.
case "${1:-}:${2:-}" in telemetry:*|review:*|capture:on|capture:off|capture:status) KAITO_HOME=$K exec node "$here/kaito-telemetry.mjs" "$@" ;; esac
# Take the options out of the arguments, wherever they are.
OWN=""; ow=0; TOPIC=""; SCOPE=""; REPL=""; TASK=""; SRC=""; TYPE=""; DAYS=""; SKILL=""; QPATH=""; TOOL=""; LABEL=""; SECTION=""; DOMAIN=""
FORCE=""; APPLY=0; ORPH=0; SKILLS=0; HOOK=0; SID=""; ALL=""; YES=0; JSON=""; REPO=""; n=$#; i=0
while [ "$i" -lt "$n" ]; do
  a=$1; shift; i=$((i + 1))
  case "$a" in
    --owner|--topic|--scope|--replaces|--supersedes|--task|--src|--type|--days|--skill|--path|--tool|--session|--label|--section|--domain)
      if [ "$i" -ge "$n" ] || [ -z "$1" ]; then
        [ "$a" = --owner ] && echo "kaito-mem: --owner needs one owner id" >&2 || echo "kaito-mem: $a needs a value" >&2; exit 2
      fi
      v=$1; shift; i=$((i + 1))
      case "$a" in
        --owner) [ "$ow" = 0 ] || { echo "kaito-mem: --owner needs one owner id" >&2; exit 2; }; OWN=$v; ow=1 ;;
        --topic) TOPIC=$v ;; --scope) SCOPE=$v ;; --replaces|--supersedes) REPL=$v ;; --task) TASK=$v ;; --src) SRC=$v ;; --type) TYPE=$v ;;
        --days) DAYS=$v ;; --skill) SKILL=$v ;; --path) QPATH=$v ;; --tool) TOOL=$v ;; --label) LABEL=$v ;; --section) SECTION=$v ;; --domain) DOMAIN=$v ;;
        --session) case "$v" in *[!A-Za-z0-9._-]*) ;; *) SID=$v ;; esac ;;  # anything else is not an id: ignored
      esac ;;
    --force) FORCE=1 ;; --apply) APPLY=1 ;; --orphans) ORPH=1 ;; --skills) SKILLS=1 ;; --hook) HOOK=1 ;; --all) ALL=1 ;; --yes) YES=1 ;;
    --json) JSON=1 ;; --repo) REPO=1 ;;
    *) set -- "$@" "$a" ;;
  esac
done
OF=""; OM=""
if [ -n "$OWN" ]; then
  case "$OWN" in *[!a-z0-9-]*|-*|*-|*--*) echo "kaito-mem: owner id must be kebab-case: $OWN" >&2; exit 2 ;; esac
  # business sits beside helpmekaito in the store or the repo; a host's skills folder may link helpmekaito alone
  oc="$(cd "$here" && pwd -P)/../../ops/business/scripts/kaito-owner.mjs"
  [ -f "$oc" ] || oc="$K/store/business/scripts/kaito-owner.mjs"
  [ -f "$oc" ] || { echo "kaito-mem: --owner needs the business skill; run ./setup in kaito-skills" >&2; exit 2; }
  orc=0; ro=$(node "$oc" resolve --owner "$OWN") || orc=$?
  [ "$orc" = 0 ] || exit "$orc"  # kaito-owner said why on stderr: 4 not found, 1 a broken record
  OM=$(printf '%s\n' "$ro" | sed -n 's/^memory=//p')
  [ -n "$OM" ] || { echo "kaito-mem: kaito-owner printed no memory folder for $OWN" >&2; exit 1; }
  ! command -v cygpath > /dev/null 2>&1 || OM=$(cygpath -u "$OM")  # Git Bash: node prints C:\..., the code below wants /c/...
  OF="$OM/owner.md"  # one file per owner: facts, rule: and learn: lines, the same format as a project file
  # a link could point at another owner's file: refuse it rather than follow it
  for x in "$OM" "$OF" "$OM/learning.log"; do
    [ ! -L "$x" ] && { [ ! -f "$x" ] || [ -z "$(find "$x" -links +1 2>/dev/null)" ]; } ||
      { echo "kaito-mem: $OWN's memory must be a real folder and files, not links: $x" >&2; exit 1; }
  done
fi
# memory.path in config moves the memory folder; default $K/memory. A missing helper means the default.
M=$(node "$here/kaito-json.mjs" get "$K/config.json" memory.path 2>/dev/null | tr -d '"') || M=""
case "$M" in "~") M=$HOME ;; "~/"*) M="$HOME/${M#"~/"}" ;; "") M="$K/memory" ;; esac
[ "${1:-}" != dir ] || { echo "$M"; exit 0; }  # kaito-obsidian.sh calls dir during a mirror: no migration, no writes
RO="memory is read-only here; to allow Codex writes run setup and answer yes to codexwrite"
. "$here/kaito-memory-lock.sh"
# backup and restore come first: a backup copies the memory folder as it is, before any migration step writes to it
case "${1:-}" in
  backup|restore)
    case "$1:$#" in backup:1|restore:2) ;; *) echo "usage: kaito-mem.sh backup [--label <text>] | restore <date|path> [--yes]" >&2; exit 2 ;; esac
    self="$(cd "$here" && pwd -P)/kaito-mem.sh"
    set -- "$1" --memory "$M" --local-skills "$K/local-skills" --self "$self" ${2:+--ref "$2"} ${LABEL:+--label "$LABEL"}
    [ "$YES" = 0 ] || set -- "$@" --yes
    brc=0
    (
      # a dry-run restore only reads; a backup of read-only memory goes on without the lock
      if [ -d "$M" ] && { [ "$1" = backup ] || [ "$YES" = 1 ]; }; then
        lrc=0; memory_lock "$M" || lrc=$?
        case "$lrc:$1" in 0:*|73:backup) ;; 74:*) echo "kaito-mem: memory is busy; nothing was changed" >&2; exit 74 ;;
          73:*) echo "kaito-mem: $RO" >&2; exit 73 ;; *) exit "$lrc" ;; esac
      fi
      node "$here/kaito-backup.mjs" "$@"
    ) || brc=$?
    exit "$brc" ;;
esac

hash8() { printf %s "$1" | { shasum 2>/dev/null || sha1sum; } | cut -c1-8; }
g=1; p=$(git rev-parse --show-toplevel 2>/dev/null) || { g=0; p=$(pwd); }
p=$(cd "$p" && pwd -P)
hm=$(cd "$HOME" 2>/dev/null && pwd -P) || hm=""
ws=0  # outside git: a folder of repos is a workspace, not a project; a subfolder uses the nearest project above it
if [ "$g" = 0 ] && [ "$p" != / ] && [ "$p" != "$hm" ]; then
  for x in "$p"/*/.git; do [ ! -e "$x" ] || ws=$((ws + 1)); done
  q=$p
  while [ "$ws" = 0 ]; do
    q=$(dirname "$q")
    [ "$q" != / ] && [ "$q" != "$hm" ] || break
    [ ! -f "$M/projects/${q##*/}-$(hash8 "$q").md" ] || { p=$q; break; }
  done
fi
# ident: the remote (origin, else the first one) as lower-case host/path, only for a network remote. userinfo, port,
# query and fragment are dropped, so no credential is kept. An ssh host alias resolves through ssh -G. stdin is closed:
# capture reads the lesson from it.
ident() {
  [ "$g" = 1 ] || return 0
  u=$(git -C "$p" remote get-url origin 2>/dev/null </dev/null) || u=""
  if [ -z "$u" ]; then
    rn=$(git -C "$p" remote 2>/dev/null </dev/null | head -n 1) || rn=""
    [ -n "$rn" ] || return 0
    u=$(git -C "$p" remote get-url "$rn" 2>/dev/null </dev/null) || return 0
  fi
  u=${u%%[?#]*}
  case "$u" in *::*|*"["*) return 0 ;; esac  # a remote helper address, or an IPv6 host this does not parse
  case "$u" in
    *://*) sc=$(printf %s "${u%%://*}" | tr 'A-Z' 'a-z'); r=${u#*://}; h=${r%%/*}; r=${r#"$h"}; h=${h##*@}; h=${h%%:*}
      case "$sc" in ""|file|[!a-z]*|*[!a-z0-9+.-]*) return 0 ;; esac ;;
    *:*) h=${u%%:*}; r=${u#*:}; sc=ssh
      case "$h" in */*|*\\*) return 0 ;; esac
      h=${h##*@}; case "$h" in ?) return 0 ;; esac ;;  # one letter is a Windows drive
    *) return 0 ;;
  esac
  case "$sc:$h" in ssh:-*|ssh:) ;; ssh:*)
    x=$(ssh -G "$h" 2>/dev/null </dev/null | sed -n 's/^hostname //p' | head -n 1) || x=""; [ -z "$x" ] || h=$x ;; esac
  while :; do case "$r" in /*) r=${r#/} ;; *) break ;; esac; done
  r=$(printf %s "$r" | tr 'A-Z' 'a-z')
  while :; do case "$r" in */) r=${r%/} ;; *) break ;; esac; done
  r=${r%.git}
  case "$h:$r" in -*|:*|*:|*@*) return 0 ;; esac  # an @ left in the path may be part of a credential
  printf %s "$h/$r" | tr 'A-Z' 'a-z'
}
os=$(sh "$here/kaito-codegraph.sh" slug "$p")  # the checkout slug: codegraph, task caches and locks keep it
id=$(ident) || id=""
s=$os
[ -z "$id" ] || s="$(printf %s "${id##*/}" | sed 's/[^A-Za-z0-9._-]/-/g')-$(hash8 "$id")"
pf="$M/projects/$s.md"
of="$M/projects/$os.md"  # the file of the path key, folded into pf on the next run that can write
ix="- projects/$s.md ${id:-$p}"  # this project's MEMORY.md line
CO="$K/closeout/$s"  # "<start date> open|closed|missed" per routed task, and $CO.task, $CO.inbox (kaito-ledger.mjs)

mirror() {  # best effort, never changes our exit code; a real failure is shown, "disabled" is not
  [ -x "$here/kaito-obsidian.sh" ] || return 0
  for f in "$@"; do
    o=$("$here/kaito-obsidian.sh" push "$f" 2>/dev/null) || :
    case "$o" in ""|*"skipped: disabled"|*"skipped: memory is inside the vault") ;; *) echo "$o" >&2 ;; esac
  done
}
# A narrow check, not a guarantee: it catches "token: x", "password is x", "Bearer x".
nosecret() {
  printf %s "$1" | grep -Eiq '((api[_ -]?key|token|passw(or)?d|secret)[[:space:]]*(:|=|is[[:space:]])|bearer[[:space:]]+[a-z0-9._+/=-]{12,})' &&
    { echo "kaito-mem: refusing to store what looks like a secret" >&2; exit 2; }
  return 0
}
# Token shapes on top of nosecret: vendor key prefixes, PEM blocks, JWTs, and any 32+ character run with letters and digits.
nokey() {
  if printf %s "$1" | grep -Eq '(sk-[A-Za-z0-9_-]{16,}|glpat-[A-Za-z0-9_-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN|eyJ[A-Za-z0-9_-]{10,}\.)' ||
     printf %s "$1" | grep -Eo '[A-Za-z0-9_+=-]{32,}' | grep '[0-9]' | grep -q '[A-Za-z]'; then
    echo "kaito-mem: refusing to store what looks like a secret" >&2; exit 2
  fi
}
# A folder of repos has no project memory of its own: project writes stop here, global and owner writes go on.
wsrefuse() {
  [ "$ws" = 0 ] || { echo "kaito-mem: this folder holds $ws git repos, not one project; cd into a repo for project memory (global and owner memory still work)" >&2; exit 2; }
}
# put <key>[|<key>...] <lines> [<command>...]: replace every "<key>:" line of the project file with <lines> and what the
# command prints, in one rename. The command runs under the lock, so it may read the lines it replaces.
put() {
  wsrefuse
  pk=$1 pl=$2; shift 2
  (
    mkdir -p "$M/projects" || exit 1
    memory_lock "$M" || exit $?
    if [ $# -gt 0 ]; then pn=$("$@") || exit 3; pl=$(printf '%s\n' "$pl" "$pn" | grep -v '^$' || :); fi
    [ -e "$pf" ] || printf "%s\n" "$ix" >> "$M/MEMORY.md"
    { grep -Ev "^($pk):" "$pf" 2>/dev/null || :; [ -z "$pl" ] || printf "%s\n" "$pl"; } > "$pf.$$.tmp"
    memory_lock_held || { rm -f "$pf.$$.tmp"; exit 74; }
    mv "$pf.$$.tmp" "$pf"
  ) 2>/dev/null || wfail $?
  mirror "projects/$s.md" MEMORY.md
}

[ -n "${KAITO_TODAY:-}" ] || [ -z "${KAITO_NOW:-}" ] || KAITO_TODAY=${KAITO_NOW%%T*}  # KAITO_NOW: date and time, tests
today=${KAITO_TODAY:-$(date +%Y-%m-%d)}  # KAITO_TODAY: tests and backfills
case "$today" in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;; *) echo "kaito-mem: KAITO_TODAY must be YYYY-MM-DD" >&2; exit 2 ;; esac
# Shared awk for fold, stats and the closeout record: txt() is a learn line's text without its <!-- metadata -->,
# rest() keeps the metadata, days() is a day number. norm() is the key two texts are compared by: lower case,
# punctuation and spacing folded, but + and # kept and a dot kept inside a word (C++, C#, .NET, Node.js). The
# punctuation set is a string, not a /regex/: busybox awk keeps the backslash of "\/" inside a bracket.
AWKLIB='function rest(l) { sub("\r$", "", l); sub(/^learn:[ \t]+[a-z]+[ \t]+[0-9]+[ \t]+[0-9-]+[ \t]+/, "", l); return l }
function txt(l) { l = rest(l); sub(/[ \t]*<!--[ \t]+id=[^<>]*-->[ \t]*$/, "", l); return l }
function cm(l) { sub("\r$", "", l); if (match(l, /[ \t]*<!--[ \t]+id=[^<>]*-->[ \t]*$/)) return substr(l, RSTART); return "" }
function gd(l) { return cm(l) ~ /[ \t]status=guarded[ \t]/ }
function guard(d, o) { if (!gd(d) && gd(o)) { sub(/[ \t]*<!--[ \t]+id=[^<>]*-->[ \t]*$/, "", d); d = d cm(o) }; return d }
function key(l) { sub("\r$", "", l); if (l ~ /^rule:/) { sub(/^rule:[ \t]*/, "", l); return "R" norm(txt(l)) }
  if (l ~ /^- /) { sub(/^- /, "", l); sub(/^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9][ \t]+/, "", l); return "F" norm(txt(l)) }
  return "X" l }
function norm(x) { x = tolower(x); gsub("[ \t\r!\"$-*,/:-@[-`{-~-]+", " ", x); gsub(/\.+ /, " ", x); sub(/\.+$/, "", x)
  gsub(/  +/, " ", x); sub(/^ /, "", x); sub(/ $/, "", x); return x }
function days(s,  y, m, d) { y = substr(s, 1, 4) + 0; m = substr(s, 6, 2) + 0; d = substr(s, 9, 2) + 0
  if (m < 3) { y--; m += 12 }
  return 365 * y + int(y / 4) - int(y / 100) + int(y / 400) + int((153 * (m - 3) + 2) / 5) + d }'
# rewrite <file> <awk args>: call inside a locked subshell. The file is replaced only when it was read and awk
# exited 0. awk exit 4 ("no match") is passed on; any other failure is exit 3. Either way the file stays as it was.
rewrite() {
  case "$1" in /*) rf=$1 ;; *) rf="$M/$1" ;; esac; shift
  [ -r "$rf" ] || exit 3
  rc=0; LC_ALL=C awk "$@" "$rf" > "$rf.$$.tmp" || rc=$?
  [ "$rc" = 0 ] && memory_lock_held && mv "$rf.$$.tmp" "$rf" && return 0
  rm -f "$rf.$$.tmp"; [ "$rc" != 4 ] || exit 4; exit 3
}
# wfail <status of a write subshell>: 3 is a failed rewrite, 74 a busy lock, anything else is memory we may not write.
wfail() {
  case "$1" in 74) echo "kaito-mem: memory is busy; nothing was saved" >&2; exit 74 ;; 3|1) echo "kaito-mem: could not rewrite the memory file; nothing was changed" >&2; exit 1 ;; *) echo "$RO"; exit 0 ;; esac
}
# fold <old-slug>: merge projects/<old-slug>.md into this project's file, re-key the index and the log, retire it last.
# Call inside a locked subshell; every step checks its own status (errexit is off there). A rerun after a crash
# converges: the merge keeps the higher count, never a sum, and skips lines already present. Facts and rules compare
# by their normalized text, without date or metadata.
fold() {
  ol=$1; o="$M/projects/$ol.md"
  [ -f "$o" ] || exit 0
  if [ -f "$pf" ]; then set -- f=n "$pf" f=o "$o"; else set -- f=o "$o"; fi
  LC_ALL=C awk "$AWKLIB"'
    { sub("\r$", "") }
    f == "n" { o[++n] = $0
      if (/^learn:/) { k = norm(txt($0)); if (!(k in L)) { L[k] = n; kd[n] = $2; c[n] = $3 + 0; d[n] = $4 } }
      else if (/^brief_fp:/) bf = 1
      else if (/^codegraph:/) cg = 1
      else if (/^local_skill:/) nl[n] = 1
      else seen[key($0)] = n
      next }
    /^(tracker|board|tracking):/ { next }
    /^learn:/ { k = norm(txt($0))
      if (k in L) { i = L[k]; if ($3 + 0 > c[i]) { c[i] = $3 + 0; up[i] = 1 }; if ($4 > d[i]) { d[i] = $4; up[i] = 1 }
        if (!gd(o[i]) && gd($0)) { o[i] = guard(o[i], $0); up[i] = 1 } }
      else { o[++n] = $0; L[k] = n; kd[n] = $2; c[n] = $3 + 0; d[n] = $4 }
      next }
    /^(brief_fp|local_skill):/ { o[++n] = $0; ol[n] = 1; if (/^brief_fp:/) obf = 1; next }
    /^codegraph:/ { if (!cg) { o[++n] = $0; cg = 1 }; next }
    $0 != "" && (key($0) in seen) { j = seen[key($0)]; if (j) o[j] = guard(o[j], $0); next }  # the guard wins
    $0 != "" { o[++n] = $0; seen[key($0)] = n }
    END { theirs = !bf && obf  # brief_fp and local_skill lines come from one file
      for (i = 1; i <= n; i++) {
        if (theirs && (i in nl)) continue
        if (!theirs && (i in ol)) continue
        if (i in up) print "learn: " kd[i] " " c[i] " " d[i] " " rest(o[i]); else print o[i] } }' "$@" > "$pf.$$.tmp" 2>/dev/null &&
    { memory_lock_held || { rm -f "$pf.$$.tmp"; exit 74; }; } && mv "$pf.$$.tmp" "$pf" 2>/dev/null || { rm -f "$pf.$$.tmp" 2>/dev/null; exit 1; }
  KAITO_TODAY=$today node "$here/kaito-trackers.mjs" "$pf" merge "$o" >/dev/null || exit 1
  { [ -e "$M/MEMORY.md" ] || : > "$M/MEMORY.md"; } 2>/dev/null || exit 1
  MA="- projects/$ol.md" MB="- projects/$s.md" MI=$ix; export MA MB MI
  rewrite MEMORY.md '
    { x = $0; sub("\r$", "", x) }
    x == ENVIRON["MA"] || index(x, ENVIRON["MA"] " ") == 1 { next }
    x == ENVIRON["MB"] || index(x, ENVIRON["MB"] " ") == 1 { if (!hit) print ENVIRON["MI"]; hit = 1; next }
    { print }
    END { if (!hit) print ENVIRON["MI"] }' 2>/dev/null
  if [ -f "$M/learning.log" ]; then
    MO=$ol MN=$s; export MO MN
    rewrite learning.log '
      { x = $0; sub("\r$", "", x); q = x; sub(/^[^ ]+ /, "", q); sub(/ [^ ]+$/, "", q) }
      NF >= 3 && q == ENVIRON["MO"] { k = split(x, a, " "); print a[1] " " ENVIRON["MN"] " " a[k]; next }
      { print }' 2>/dev/null
  fi
  mkdir -p "$M/projects/.migrated" 2>/dev/null || exit 1
  b="$M/projects/.migrated/$ol.md"; i=0
  while [ -e "$b" ]; do i=$((i + 1)); b="$M/projects/.migrated/$ol.md.$i"; done
  memory_lock_held || exit 74
  mv "$o" "$b" 2>/dev/null || exit 1
}
# migrate: fold the path-keyed file in when it is pending. Silent; when it cannot run, reads include the old file.
migrate() {
  [ "$s" != "$os" ] && [ -f "$of" ] && [ "$ws" = 0 ] || return 0
  ( memory_lock "$M" || exit $?; fold "$os" ) || return 0  # stderr kept for a tracker conflict warning
  mirror "projects/$s.md" MEMORY.md
}
# co close: the task was assessed. Best effort: silent, never changes the command's result. The start is in where.
co() { engine ledger close >/dev/null 2>&1 || :; }
# curated: remember that curate or compact ran here, so where stays quiet about it for a week. Best effort.
curated() { { mkdir -p "$K/closeout" && printf '%s\n' "$today" > "$CO.curated"; } 2>/dev/null || :; }

case "${1:-}:$APPLY" in closeout:*|compact:0) ;; *) migrate ;; esac  # a compact dry run writes nothing
po=""; [ "$s" = "$os" ] || [ ! -f "$of" ] || po=$of  # still pending: reads include it, writes go to pf

KM_M=$M KM_PF=$pf KM_PO=$po KM_OF=$OF KM_TODAY=$today KM_ROOT=$p KM_CONFIG="$K/config.json" KM_CURATED="$CO.curated"
KM_TOPIC=$TOPIC KM_SCOPE=$SCOPE KM_REPLACES=$REPL KM_SRC=$SRC KM_TYPE=$TYPE KM_FORCE=$FORCE
KM_CO=$CO KM_KHOME=$K KM_SID=$SID KM_OWN=$OWN KM_ALL=$ALL KM_SELF="$(cd "$here" && pwd)/kaito-mem.sh" KM_START=""
KM_SECTION=$SECTION KM_HOOK=""; [ "$HOOK" = 0 ] || KM_HOOK=1
export KM_M KM_PF KM_PO KM_OF KM_TODAY KM_ROOT KM_CONFIG KM_CURATED KM_TOPIC KM_SCOPE KM_REPLACES KM_SRC KM_TYPE KM_FORCE
export KM_CO KM_KHOME KM_SID KM_OWN KM_ALL KM_SELF KM_START KM_SECTION KM_HOOK
engine() { node "$here/kaito-memory.mjs" "$@"; }
skl() { node "$here/kaito-skills.mjs" "$@"; }
sklmerge() { printf '%s\n' "$in" | skl merge; }  # the lines in $in, each with the domain it had or brings
# target project|global|owner: where a write goes. fp is the file, LD the folder locked, MK the folder made,
# KM_LOG the learning.log and KM_LS the name it counts the write under.
target() {
  case "$1" in
    owner) fp=$OF; LD=$OM; MK=$OM; KM_LOG="$OM/learning.log"; KM_LS="owner:$OWN" ;;
    global) fp="$M/global.md"; LD=$M; MK=$M; KM_LOG="$M/learning.log"; KM_LS=$s ;;
    *) wsrefuse; fp=$pf; LD=$M; MK="$M/projects"; KM_LOG="$M/learning.log"; KM_LS=$s ;;
  esac
  export KM_LOG KM_LS
}
# commit <plan>: carry out what the engine planned, under the lock: renames first, then the log line and the index
# line. A lost lock (74) or a failed rename stops it and removes the temp files: 1 when nothing was renamed yet, 5 when
# an earlier rename landed (the copy that keeps the data is renamed first, so a rerun finishes the job).
commit() {
  [ -s "$1" ] || return 0
  cm=0
  while IFS='	' read -r op a b; do
    case "$op" in
      mv) cr=0; memory_lock_held || cr=74
        [ "$cr" != 0 ] || mv "$a" "$b" || cr=1
        if [ "$cr" != 0 ]; then
          sed -n 's/^mv	\([^	]*\)	.*/\1/p' "$1" | while IFS= read -r x; do rm -f "$x"; done
          [ "$cm" = 0 ] || return 5; return "$cr"
        fi
        cm=1 ;;
      rm) rm -f "$a" ;;
      log) printf '%s\n' "$b" >> "$a" || echo "kaito-mem: warning: the learning log was not updated" >&2 ;;
      index) printf '%s\n' "$ix" >> "$M/MEMORY.md" || echo "kaito-mem: warning: the project index was not updated" >&2 ;;
    esac
  done < "$1"
}
# mirrorplan <plan>: mirror the memory files a write changed; archives are never mirrored.
mirrorplan() {
  while IFS='	' read -r op a b; do
    case "$op:$b" in mv:"$M"/*/.archive/*|mv:"$M"/.archive/*|mv:"$M"/handoff/.meta.json) ;; mv:"$M"/*) mirror "${b#"$M"/}" ;; index:*) mirror MEMORY.md ;; esac
  done < "$1"
}
# pillars_ok: the pillar engine is installed. Global memory lives in the pillars; without it a global write does nothing.
pillars_ok() { [ -f "$here/kaito-pillars.mjs" ]; }
# pillarops <plan>: run the pset and prm steps the engine planned through kaito-mem.sh pillars set|rm, after the lock
# is released (the pillar engine takes it). Sets prc: 0 ok, 65 a line was refused, else the failing status. With
# PKEEP=1 (global migrate) a refused line is skipped and the rest go on.
pillarops() {
  prc=0
  grep -q '^p\(set\|rm\)	' "$1" 2>/dev/null || return 0
  { [ -f "$M/handoff/preferences.md" ] && [ -f "$M/handoff/founder.md" ]; } || sh "$here/kaito-mem.sh" pillars init > /dev/null 2>&1 < /dev/null || :
  while IFS='	' read -r op a b c d; do
    src=0; inf=""; case "$c" in *" (inferred)") inf=--inferred ;; esac  # pillars set takes the mark as an option
    case "$op" in
      pset) if [ -n "$d" ]; then sh "$here/kaito-mem.sh" pillars set "$a" "$b" "$c" $inf --replace "$d" < /dev/null > /dev/null || src=$?
            else sh "$here/kaito-mem.sh" pillars set "$a" "$b" "$c" $inf < /dev/null > /dev/null || src=$?; fi ;;
      prm) sh "$here/kaito-mem.sh" pillars rm "$a" "$b" < /dev/null > /dev/null || src=$? ;;
      *) continue ;;
    esac
    case "$src:${PKEEP:-0}" in 0:*) mirror "handoff/$a.md" < /dev/null ;; 2:1|65:1) ;; 2:*|65:*) prc=65; return 0 ;; *) prc=$src; return 0 ;; esac
  done < "$1"
}
# wr <lock folder> <folder to make> <engine args>: one write. Sets rc and out (the engine's receipt).
wr() {
  wl=$1; wm=$2; shift 2
  plan=$(mktemp "${TMPDIR:-/tmp}/kaito-mem.XXXXXX") || { rc=1; out=""; return 0; }
  rc=0
  out=$(
    mkdir -p "$wm" 2>/dev/null || exit 73
    memory_lock "$wl" || exit $?
    nrc=0; r=$(KM_PLAN=$plan engine "$@") || nrc=$?
    if [ "$nrc" = 0 ]; then commit "$plan" || exit $?; fi
    [ -z "$r" ] || printf '%s\n' "$r"
    exit "$nrc"
  ) || rc=$?
  [ "$rc" != 0 ] || [ "$wl" != "$M" ] || mirrorplan "$plan"
  if [ "$rc" = 0 ]; then
    pillarops "$plan"
    case "$prc" in 0) ;; 65) rc=65; out="rejected: the pillar engine refused the line" ;; *) rc=1; out="" ;; esac
  fi
  rm -f "$plan"
}
# wdone <how> [<what was lost>]: report a write. quiet (note, learn): nothing on success, and read-only memory is not
# an error. receipt (capture): the first word of the receipt. full (apply, forget, vote, ...): the whole receipt.
wdone() {
  case "$rc:$1" in
    0:quiet) ;;
    0:receipt) printf '%s\n' "${out%% *}"
      case "$out" in *" superseded "*) printf 'superseded: %s (undo: kaito-mem.sh archive restore <id>)\n' "${out#* superseded }" ;; esac ;;
    0:*) printf '%s\n' "$out" ;;
    65:*) printf '%s\n' "$out"; exit 65 ;;
    2:*) exit 2 ;;
    4:*) exit 1 ;;  # not found: the engine said so
    73:quiet) echo "$RO"; exit 0 ;;
    73:*) echo "$RO" >&2; exit 73 ;;
    74:*) echo "kaito-mem: memory is busy; ${2:-nothing was saved}" >&2; exit 74 ;;
    5:*) echo "kaito-mem: the write stopped part way: the copy that keeps the entry was saved, the rest was not; run the same command again to finish" >&2; exit 1 ;;
    *:quiet) echo "kaito-mem: could not rewrite the memory file; nothing was changed" >&2; exit 1 ;;
    *) echo "kaito-mem: could not write the memory file; ${2:-nothing was changed}" >&2; exit 1 ;;
  esac
}
KINDS='correction|preference|worked|failed|convention'
iskind() { case "$1" in correction|preference|worked|failed|convention) return 0 ;; esac; return 1; }
# where reads the owner file too; with --owner a ref is looked up in the owner's memory, else in the shared files
lockfor() { if [ -n "$OWN" ] && [ "$(engine locate "$1" ${2:-} 2>/dev/null)" = owner ]; then KM_DOMAIN=owner; LD=$OM; else KM_DOMAIN=shared; LD=$M; fi; export KM_DOMAIN; }

# kids [<task>]: child repos of a workspace folder that have kaito project memory; with a task, only the ones it names.
# At most 5.
kids() {
  kn=0
  for x in "$p"/*/.git; do
    [ -e "$x" ] || continue; d=${x%/.git}; b=${d##*/}
    [ -z "${1:-}" ] || printf %s "$1" | grep -qiwF -- "$b" || continue
    cs=$(cd "$d" && KAITO_HOME="$K" sh "$here/kaito-mem.sh" slug < /dev/null 2>/dev/null) || continue
    co=$(sh "$here/kaito-codegraph.sh" slug "$(cd "$d" && pwd -P)")
    [ -f "$M/projects/$cs.md" ] || [ -f "$M/projects/$co.md" ] || continue
    echo "$d"; kn=$((kn + 1)); [ "$kn" -lt 5 ] || break
  done
}

case "${1:-}" in
  slug) echo "$s" ;;
  label) echo "${id:-$p}" ;;
  where)
    if [ "$SKILLS" = 1 ]; then skl list "$DOMAIN"; exit; fi
    [ -z "$DOMAIN" ] || { echo "usage: kaito-mem.sh where --skills --domain <domain>" >&2; exit 2; }
    if [ -n "$SKILL$QPATH$TOOL" ]; then
      if [ -n "$SKILL" ]; then engine scoped skill "$SKILL"; elif [ -n "$QPATH" ]; then engine scoped path "$QPATH"; else engine scoped tool "$TOOL"; fi
      exit
    fi
    # where task: a routed task starts (an earlier one still open had no closeout); --hook: the session hook opens it
    if [ $# -eq 2 ] && [ "$2" = task ]; then KM_START=task; [ "$HOOK" = 0 ] || KM_START=hook; fi
    self="$(cd "$here" && pwd -P)/kaito-mem.sh"
    # a workspace folder (several repos): the owner bound to it, and the memory of each child repo kaito knows
    if [ "$ws" != 0 ] && [ -z "$OWN" ]; then
      oc="$(cd "$here" && pwd -P)/../../ops/business/scripts/kaito-owner.mjs"; [ -f "$oc" ] || oc="$K/store/business/scripts/kaito-owner.mjs"
      r=$( [ -f "$oc" ] && node "$oc" resolve --cwd "$p" 2>/dev/null) || r=""
      case "$(printf '%s\n' "$r" | sed -n 's/^via=//p')" in binding*)
        ow=$(printf '%s\n' "$r" | sed -n 's/^owner=//p')
        [ -z "$ow" ] || { wt=""; [ $# -eq 2 ] && [ "$2" = task ] && wt=task; set -- where $wt
          [ "$HOOK" = 0 ] || set -- "$@" --hook; [ -z "$SID" ] || set -- "$@" --session "$SID"; [ -z "$TASK" ] || set -- "$@" --task "$TASK"
          exec sh "$self" "$@" --owner "$ow"; } ;;
      esac
    fi
    kl=""
    if [ "$ws" != 0 ]; then kl=$(kids "$TASK"); [ -n "$kl" ] || [ -z "$TASK" ] || kl=$(kids ""); fi
    if [ "$g" = 0 ] || [ "$p" = / ] || [ "$p" = "$hm" ]; then i=n/a
    elif [ -e "$p/.codegraph" ]; then i=yes; else i=no; fi  # a dangling link is not an index
    KM_HEAD=$(printf "%s\n" "slug=$s" "project_file=$pf" "indexed=$i"
      [ -z "$OWN" ] || printf "%s\n" "owner=$OWN" "owner_file=$OF"
      [ "$ws" = 0 ] || echo "workspace: $ws repos; project memory below for $(printf '%s' "$kl" | grep -c .) of them; project writes need cd into one repo")
    export KM_HEAD
    engine where
    if [ -n "$kl" ]; then
      kc=$(printf '%s\n' "$kl" | grep -c .); cb=${KM_BYTES:-0}; [ "$cb" -gt 0 ] || { [ "$HOOK" = 1 ] && cb=2400 || cb=6000; }
      cb=$((cb / kc)); [ "$cb" -ge 1000 ] || cb=1000
      printf '%s\n' "$kl" | while IFS= read -r d; do echo "repo: ${d##*/}"; (cd "$d" && KAITO_HOME="$K" KM_BYTES=$cb sh "$self" where < /dev/null) || :; done
    fi
    ;;
  note)
    [ $# -eq 3 ] || { echo "usage: kaito-mem.sh note global|project \"<text>\" [--topic <t>] [--scope <s>] [--force] | note owner \"<text>\" --owner <id>" >&2; exit 2; }
    nosecret "$3"; nokey "$3"
    # with --owner only the owner's file: a global or project note would be read in every other owner's tasks
    case "$2:$OWN" in global:|project:) ;; owner:?*) ;; *) echo "kaito-mem: use note global|project without --owner, or note owner with --owner <id>" >&2; exit 2 ;; esac
    [ "$2" != global ] || pillars_ok || exit 0
    target "$2"
    KM_TEXT=$(printf %s "$3" | tr '\n\r' '  '); export KM_TEXT  # one note, one line: no injected lines
    wr "$LD" "$MK" put fact "$2" auto
    [ "$rc" = 2 ] || co close  # a note is an assessed closeout too
    wdone quiet
    ;;
  codegraph-decision)
    case "${2:-}" in yes|no) ;; *) echo "usage: kaito-mem.sh codegraph-decision yes|no" >&2; exit 2 ;; esac
    put codegraph "codegraph: $2"
    ;;
  set)
    case "${2:-}" in board|brief_fp) [ $# -eq 3 ] || exit 2 ;; *) echo "usage: kaito-mem.sh set board|brief_fp \"<value>\"" >&2; exit 2 ;; esac
    nosecret "$3"
    put "$2" "$2: $(printf %s "$3" | tr '\n\r' '  ')"
    ;;
  local-skills)
    in=$(tr -d '\r' | grep -v '^[[:space:]]*$' || :)
    nosecret "$in"
    put local_skill "" sklmerge
    ;;
  skills)
    case "${2:-}:$#" in kinds:3|kinds:4) skl kinds "$3" "${4:-}"; exit ;; esac
    su="usage: kaito-mem.sh skills domain <name> <domain> | skills stats [--repo|--all] [--skill <name>] [--json] | skills promote|demote <name> [--apply]"
    case "${2:-}:$#" in
      domain:4)
        t=$(skl target "$3" "$4") || exit $?
        if [ "$t" = user ]; then skl usertag "$3" "$4"; else put local_skill "" skl retag "$3" "$4"; fi
        echo "domain: $3 $4" ;;
      stats:2)
        [ -z "$ALL" ] || [ -z "$REPO" ] || { echo "$su" >&2; exit 2; }
        w=repo; [ -z "$ALL" ] || w=all
        skl stats "$w" ${SKILL:+--skill "$SKILL"} ${JSON:+--json} ;;
      promote:3|demote:3|promote:5)
        [ "$2" = demote ] || wsrefuse
        case "$#:${4:-}" in 3:|5:--id) ;; *) echo "$su" >&2; exit 2 ;; esac
        set -- "$2" "$3" ${5:+--id "$5"}; [ "$APPLY" = 0 ] || set -- "$@" --apply
        skl "$@" ;;
      *) echo "$su" >&2; exit 2 ;;
    esac
    ;;
  brief)
    [ $# -eq 2 ] && [ -n "$2" ] || { echo "usage: kaito-mem.sh brief <fp> < local skills (name<TAB>path<TAB>desc[<TAB>domain] lines)" >&2; exit 2; }
    in=$(tr -d '\r' | grep -v '^[[:space:]]*$' || :)
    nosecret "$2"; nosecret "$in"
    put 'brief_fp|local_skill' "brief_fp: $(printf %s "$2" | tr '\n\r' '  ')" sklmerge
    skl undomained
    ;;
  learn)
    ok=1; t=$(printf %s "${3:-}" | tr '\n\r' '  ')
    iskind "${2:-}" || ok=0
    case "${4:-project}" in project|global) ;; *) ok=0 ;; esac
    [ -z "$OWN" ] || [ "${4:-project}" = project ] || ok=0  # an owner lesson is the owner's, never global
    [ "$ok" = 1 ] && [ -n "$(printf %s "$t" | tr -d ' ')" ] ||
      { echo "usage: kaito-mem.sh learn $KINDS \"<text>\" [global] | learn <kind> \"<text>\" --owner <id>" >&2; exit 2; }
    nosecret "$t"; nokey "$t"
    w=${4:-project}; [ -z "$OWN" ] || w=owner
    [ "$w" != global ] || pillars_ok || exit 0
    target "$w"; KM_TEXT=$t; export KM_TEXT
    wr "$LD" "$MK" put "$2" "$w" learn
    [ "$rc" = 2 ] || co close
    wdone quiet
    ;;
  capture)
    ok=1; t=$(tr '\n\r' '  ' | sed 's/[[:space:]]*$//')
    iskind "${2:-}" || ok=0
    w=${3:-project}
    case ",$SCOPE," in *,global,*) w=global ;; esac
    case "$w" in project|global) ;; *) ok=0 ;; esac
    case "$w:${2:-}" in global:correction|global:preference|project:*) ;; *) ok=0 ;; esac
    [ -z "$OWN" ] || [ "$w" = project ] || ok=0  # an owner lesson is the owner's, never global
    [ "$ok" = 1 ] && [ -n "$(printf %s "$t" | tr -d ' ')" ] ||
      { echo "usage: kaito-mem.sh capture $KINDS [global] [--topic <t>] [--scope <s>] [--replaces <id>] [--force] < lesson | capture <kind> --owner <id> < lesson" >&2; exit 2; }
    nosecret "$t"; nokey "$t"
    [ -z "$OWN" ] || w=owner
    [ "$w" != global ] || pillars_ok || exit 0
    target "$w"; KM_TEXT=$t; export KM_TEXT
    wr "$LD" "$MK" put "$2" "$w" auto
    [ "$rc" = 2 ] || co close  # the lesson was assessed: saved, confirmed, rejected or blocked
    wdone receipt "capture was not saved"
    ;;
  propose)
    KM_TEXT=${2:-}; [ -n "$KM_TEXT" ] || [ -t 0 ] || KM_TEXT=$(tr '\n\r' '  '); export KM_TEXT
    engine propose
    ;;
  apply)
    op=$(printf %s "${2:-}" | tr 'A-Z' 'a-z')
    case "$op" in
      add)
        w=${4:-project}; case ",$SCOPE," in *,global,*) w=global ;; esac
        ok=1; [ "${3:-}" = fact ] || iskind "${3:-}" || ok=0
        case "$w" in project|global) ;; *) ok=0 ;; esac
        [ "$ok" = 1 ] || { echo "usage: kaito-mem.sh apply add fact|$KINDS [global] [--topic <t>] [--scope <s>] [--force] < text" >&2; exit 2; }
        if [ -n "$OWN" ]; then
          [ "$w" = project ] || { echo "kaito-mem: an owner entry is the owner's, never global" >&2; exit 2; }
          w=owner
        fi
        t=$(tr '\n\r' '  ' | sed 's/[[:space:]]*$//'); nosecret "$t"; nokey "$t"
        [ "$w" != global ] || pillars_ok || exit 0
        target "$w"; KM_TEXT=$t; export KM_TEXT
        wr "$LD" "$MK" put "$3" "$w" add ;;
      update|confirm|retire)
        [ -n "${3:-}" ] || { echo "usage: kaito-mem.sh apply update <id> < text | apply confirm|retire <id>" >&2; exit 2; }
        KM_TEXT=""; if [ "$op" = update ]; then KM_TEXT=$(tr '\n\r' '  ' | sed 's/[[:space:]]*$//'); nosecret "$KM_TEXT"; nokey "$KM_TEXT"; fi
        export KM_TEXT
        lockfor "$3"; w=project; [ "$KM_DOMAIN" = shared ] || w=owner
        KM_LOG="$LD/learning.log"; KM_LS=$s; [ "$w" = project ] || KM_LS="owner:$OWN"; export KM_LOG KM_LS
        wr "$LD" "$LD" put - "$w" "$op" "$3" ;;
      *) echo "usage: kaito-mem.sh apply add|update|confirm|retire ..." >&2; exit 2 ;;
    esac
    [ "$rc" = 2 ] || co close
    wdone full
    ;;
  guard)
    [ -n "${2:-}" ] && [ -n "${3:-}" ] && [ $# -eq 3 ] || { echo "usage: kaito-mem.sh guard <id> \"<enforced by: a path or a short note>\"" >&2; exit 2; }
    lockfor "$2"
    wr "$LD" "$LD" guard "$2" "$3"
    wdone full
    ;;
  inbox)
    case "${2:-list}:$#" in
      list:[12]|clear:2|drop:3) engine ledger inbox "${2:-list}" "${3:-}" ;;
      add:2) KM_TEXT=$(head -c 8000); export KM_TEXT; engine ledger inbox add ;;
      *) echo "usage: kaito-mem.sh inbox list|drop <n>|clear | inbox add < user prompt" >&2; exit 2 ;;
    esac
    ;;
  forget|promote)
    case "${3:-}:$OWN" in :*|global:|project:|owner:?*) ;; *) set -- "$1" "" ;; esac
    [ -n "${2:-}" ] || { echo "usage: kaito-mem.sh $1 \"<id or text>\" [global|project] | $1 \"<id or text>\" [owner] --owner <id>" >&2; exit 2; }
    LD=$M; [ -z "$OWN" ] || LD=$OM
    wr "$LD" "$LD" "$1" "$2" "${3:-}"
    wdone full
    ;;
  vote)
    case "${3:-}" in +|-|0) ;; *) echo "usage: kaito-mem.sh vote <id> +|-|0" >&2; exit 2 ;; esac
    [ -n "${2:-}" ] || { echo "usage: kaito-mem.sh vote <id> +|-|0" >&2; exit 2; }
    lockfor "$2"
    wr "$LD" "$LD" vote "$2" "$3"
    if [ "$rc" = 0 ]; then vid=${out#voted }; engine ledger voted "${vid%% *}" "$3" >/dev/null 2>&1 || :; fi
    wdone full
    ;;
  global)
    [ "${2:-}" = migrate ] && [ $# -eq 2 ] || { echo "usage: kaito-mem.sh global migrate" >&2; exit 2; }
    pillars_ok || exit 0
    [ -f "$M/global.md" ] || { echo "global migrate: nothing to migrate; there is no global.md"; exit 0; }
    PKEEP=1; wr "$M" "$M" gmigrate plan; PKEEP=0  # adds the new lines to the pillars; a line the pillar engine refuses is reported below
    [ "$rc" = 0 ] || wdone full "global.md was kept"
    wr "$M" "$M" gmigrate apply
    wdone full "global.md was kept"
    ;;
  show) engine show ;;
  archive)
    case "${2:-list}" in
      list) engine archive list ;;
      restore)
        [ -n "${3:-}" ] || { echo "usage: kaito-mem.sh archive list | archive restore <id>" >&2; exit 2; }
        lockfor "$3" archive
        wr "$LD" "$LD" archive restore "$3"
        # a pillar line is back in its pillar now: the second run drops the archived copy
        case "$rc:$out" in "0:restored "*" to "*.md#*) r=$out; wr "$LD" "$LD" archive restore "$3"; [ "$rc" != 0 ] || out=$r ;; esac
        wdone full ;;
      *) echo "usage: kaito-mem.sh archive list | archive restore <id>" >&2; exit 2 ;;
    esac
    ;;
  curate) engine curate; curated ;;
  compact)
    case "$DAYS" in ""|*[!0-9]*) [ -z "$DAYS" ] || { echo "usage: kaito-mem.sh compact [--apply] [--days <n>] [--orphans]" >&2; exit 2; } ;; esac
    set -- compact; [ "$APPLY" = 0 ] || set -- "$@" apply; [ "$ORPH" = 0 ] || set -- "$@" orphans; [ -z "$DAYS" ] || set -- "$@" "$DAYS"
    if [ "$APPLY" = 0 ]; then engine "$@"; exit; fi
    LD=$M; [ -z "$OWN" ] || LD=$OM
    wr "$LD" "$LD" "$@"
    [ "$rc" != 0 ] || curated
    wdone full
    ;;
  stats)
    echo "corrections per week, oldest first; the last week ends $today"
    { echo "$today $s -"; cat "$M/learning.log" 2>/dev/null || :; } | LC_ALL=C awk -v today="$today" "$AWKLIB"'
      NF >= 3 { p = $0; sub(/^[^ ]+ /, "", p); sub(/ [^ ]+$/, "", p)  # date first, kind last: a slug may hold spaces
        seen[p] = 1; a = days(today) - days($1); if ($NF == "correction" && a >= 0 && a < 28) c[p, 3 - int(a / 7)]++ }
      END { for (p in seen) print p ": " c[p, 0] + 0 " " c[p, 1] + 0 " " c[p, 2] + 0 " " c[p, 3] + 0 }' | sort
    { cat "$CO" 2>/dev/null || :; } | LC_ALL=C awk -v today="$today" "$AWKLIB"'
      { sub("\r$", ""); a = days(today) - days($1) }
      $1 ~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$/ && a >= 0 && a < 28 { if ($NF == "missed") n++; if ($NF == "missed" || $NF == "closed") m++ }
      END { print "closeouts not recorded: " n + 0 " of " m + 0 " routed tasks started in the last 28 days" }'
    ;;
  closeout)
    case "$#:${2:-}" in 2:saved|2:nothing_to_save|2:skipped) ;; 2:status) engine ledger status; exit ;;
      *) echo "usage: kaito-mem.sh closeout saved|nothing_to_save|skipped|status" >&2; exit 2 ;; esac
    engine ledger closeout "$2" 2>/dev/null || echo "$2"  # closes the task, then lists unvoted lessons and the inbox
    ;;
  merge)
    case "${2:-}" in ""|*/*|*..*) echo "usage: kaito-mem.sh merge <old-slug> (a projects/ file name without .md)" >&2; exit 2 ;; esac
    [ "$2" != "$s" ] && [ ! "$M/projects/$2.md" -ef "$pf" ] || { echo "kaito-mem: $2 is this project's own file" >&2; exit 2; }
    [ "$2" != "$os" ] || [ -f "$of" ] || { echo "merged: $2 -> $s"; exit 0; }  # the run above already folded it in
    [ -f "$M/projects/$2.md" ] || { echo "kaito-mem: no such project file: projects/$2.md" >&2; exit 2; }
    wsrefuse
    rc=0; ( memory_lock "$M" || exit $?; fold "$2" ) || rc=$?
    case "$rc" in
      0) mirror "projects/$s.md" MEMORY.md; echo "merged: $2 -> $s" ;;
      73) echo "$RO" >&2; exit 73 ;;
      74) echo "kaito-mem: memory is busy; nothing was merged" >&2; exit 74 ;;
      *) echo "kaito-mem: the merge did not finish; projects/$2.md was kept, run it again" >&2; exit 1 ;;
    esac
    ;;
  stale) KM_TEXT=$(head -c 4000); export KM_TEXT; engine stale ;;  # names on stdin: the ones memory marks superseded
  *) echo "usage: kaito-mem.sh dir | slug | label | where [task] [--task <text>] | stale (names on stdin) | where --skills [--domain <d>]|--skill <n>|--path <f>|--tool <n> | note global|project|owner \"<text>\" | capture <kind> [global] < lesson | learn <kind> \"<text>\" [global] | propose | apply add|update|confirm|retire | forget|promote \"<id or text>\" [global|project|owner] | vote <id> +|-|0 | show | archive list|restore <id> | curate | compact [--apply] | guard <id> \"<by>\" | stats | merge <old-slug> | closeout saved|nothing_to_save|skipped|status | inbox list [--all]|add|drop <n>|clear | brief <fp> | codegraph-decision yes|no | set board|brief_fp \"<value>\" | local-skills | skills domain|stats|promote|demote | pillars status|init|migrate|gaps|set|rm|confirm|state|load|export | telemetry route|end|show | capture on|off|status | review due|run|propose|list|show|apply|reject; add --owner <id> for one business owner's memory" >&2; exit 2 ;;
esac
