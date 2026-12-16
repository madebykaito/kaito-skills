#!/bin/sh
. "$(dirname "$0")/lib.sh"
. "$(dirname "$0")/memory-pillars.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"
CG="$REPO/helpmekaito/scripts/kaito-codegraph.sh"

proj() { P="$(mktemp -d)/$1"; mkdir -p "$P"; P=$(cd "$P" && pwd -P); s=$(sh "$CG" slug "$P"); f="$KAITO_HOME/memory/projects/$s.md"; }
mem() { (cd "$P" && sh "$MEM" "$@"); }
on() { d=$1; shift; (cd "$P" && KAITO_TODAY=$d sh "$MEM" "$@"); }  # on <date> <command...>
noid() { sed 's/ \[[FLR][0-9a-f]\{6,\}\]//g'; }  # where and curate end each entry with its [id]
# gl <line>: a line in the old global.md, as an older kaito wrote it (global writes now go to the pillars)
gl() { mkdir -p "$KAITO_HOME/memory" && printf '%s\n' "$1" >> "$KAITO_HOME/memory/global.md"; }

test_learn_stores_a_line() {
  mk_home; proj app
  on 2026-03-02 learn correction 'use pnpm, not npm (a\tb "q")' || exit 1
  assert_eq "$(cat "$f")" 'learn: correction 1 2026-03-02 use pnpm, not npm (a\tb "q")' line
  assert_eq "$(grep -c "projects/$s.md" "$KAITO_HOME/memory/MEMORY.md")" 1 index
  assert_eq "$(cat "$KAITO_HOME/memory/learning.log")" "2026-03-02 $s correction" log
  # global goes to the preferences pillar, through the write gate
  use_pillars
  out=$(on 2026-03-02 learn preference "short answers" global); assert_eq "$?" 65 gated
  assert_eq "$out" 'rejected: too short (under 20 characters); say what to do and when' gate_reason
  on 2026-03-02 learn preference "keep every answer short and plain" global || exit 1
  pline preferences 'While working' 'keep every answer short and plain' || exit 1
  assert_no "$KAITO_HOME/memory/global.md"
  assert_eq "$(wc -l < "$f" | tr -d ' ')" 1 "global stays out of the project file"
}

test_learn_twice_bumps_count_and_date() {
  mk_home; proj app
  mem note project "uses pnpm for every package" || exit 1
  on 2026-03-02 learn correction "Use pnpm, not npm" || exit 1
  on 2026-03-09 learn worked "  use PNPM not npm. " || exit 1
  assert_eq "$(grep -c '^learn:' "$f")" 1 "one line"
  grep -qx 'learn: correction 2 2026-03-09 Use pnpm, not npm' "$f" || { cat "$f"; exit 1; }
  grep -q 'uses pnpm' "$f" || exit 1
  assert_eq "$(wc -l < "$KAITO_HOME/memory/learning.log" | tr -d ' ')" 2 "every capture is logged"
}

test_learn_usage_and_secrets() {
  mk_home; proj app
  for a in "bogus x" "correction" "correction  " ; do
    # shellcheck disable=SC2086
    (cd "$P" && sh "$MEM" learn $a 2>/dev/null); assert_eq "$?" 2 "usage: $a"
  done
  (mem learn correction x elsewhere 2>/dev/null); assert_eq "$?" 2 scope
  (cd "$P" && KAITO_TODAY=tomorrow sh "$MEM" learn correction x 2>/dev/null); assert_eq "$?" 2 today
  for t in "the token: abc" "key sk-abcdefghijklmnop1234" "ghp_abcdefghijklmnopqrstuvwxyz0123" \
      "AKIAABCDEFGHIJKLMNOP is the id" "hash 0123456789abcdef0123456789abcdef01234567" "-----BEGIN RSA PRIVATE KEY-----"; do
    (mem learn convention "$t" 2>/dev/null); assert_eq "$?" 2 "$t"
  done
  assert_no "$KAITO_HOME/memory"
}

test_where_shows_learnings_capped_and_ranked() {
  mk_home; proj app
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do on 2026-03-01 learn convention "rule $i: item $i has its own lesson" || exit 1; done
  on 2026-03-05 learn correction "newest wins ties" || exit 1
  on 2026-03-02 learn preference "confirmed twice" && on 2026-03-03 learn preference "confirmed twice" || exit 1
  mem set board "trello b1 Main"; mem note project "a plain note about the project" || exit 1
  out=$(on 2026-03-06 where | noid)
  assert_eq "$(echo "$out" | sed -n 4p)" "board: trello b1 Main" "board first"
  assert_eq "$(echo "$out" | grep '^learn:' | sed -n 1p)" "learn: confirmed twice" "most confirmed first"
  assert_eq "$(echo "$out" | grep '^learn:' | sed -n 2p)" "learn: newest wins ties" "then most recent"
  assert_eq "$(echo "$out" | grep -c '^learn:')" 10 cap
  echo "$out" | grep -qx 'more: 4 entries not shown; kaito-mem.sh show \[--topic <t>\] lists them' || { echo "$out"; exit 1; }
  ! echo "$out" | grep -q '^learn_more:' || exit 1
  echo "$out" | grep -q 'a plain note about the project' || exit 1
}

test_curate_flags_duplicate_stale_and_promotion() {
  mk_home; proj app
  assert_eq "$(on 2026-06-01 curate)" "learnings: 0
nothing to curate" empty
  on 2026-03-01 learn failed "codex runner times out on big diffs" || exit 1
  on 2026-05-20 learn convention "tests live in tests/ and run with sh tests/run.sh" || exit 1
  on 2026-05-21 learn convention "tests live in tests and run with tests/run.sh" || exit 1
  for d in 2026-05-10 2026-05-17 2026-05-24; do on $d learn correction "say the route before starting" || exit 1; done
  gl 'learn: preference 1 2026-05-25 British spelling'
  printf '%s\n' "learn: worked 1 2026-05-30 british spelling" >> "$f"  # a hand edit: same text in two files
  before=$(cat "$f")
  out=$(on 2026-06-01 curate | noid)
  echo "$out" | grep -qx 'learnings: 6' || { echo "$out"; exit 1; }
  echo "$out" | grep -qx 'duplicate: convention 1x 2026-05-20 tests live in tests/ and run with sh tests/run.sh || convention 1x 2026-05-21 tests live in tests and run with tests/run.sh' || { echo "$out"; exit 1; }
  echo "$out" | grep -qx 'duplicate: worked 1x 2026-05-30 british spelling || preference 1x 2026-05-25 British spelling' || { echo "$out"; exit 1; }
  assert_eq "$(echo "$out" | grep -c '^duplicate:')" 2 duplicates
  assert_eq "$(echo "$out" | grep '^stale:')" "stale: failed 1x 2026-03-01 codex runner times out on big diffs" stale
  assert_eq "$(echo "$out" | grep '^promote:')" "promote: correction 3x 2026-05-24 say the route before starting" promote
  assert_eq "$(cat "$f")" "$before" "curate changes nothing"
}

test_forget_and_promote() {
  mk_home; proj app
  mem learn correction "say the route before starting" && mem learn failed "codex runner times out" || exit 1
  gl 'learn: preference 1 2026-03-01 British spelling'
  mem forget "CODEX runner: times out!" || exit 1
  ! grep -q codex "$f" || exit 1
  mem promote "say the route before starting" || exit 1
  assert_eq "$(cat "$f")" "rule: say the route before starting" rule
  assert_eq "$(mem where | grep -v '^global: ' | sed -n 4p | noid)" "rule: say the route before starting" "rule printed first"
  mem promote "british spelling" || exit 1
  assert_eq "$(cat "$KAITO_HOME/memory/global.md")" "rule: British spelling" "global rule"
  (mem forget "never captured" 2>/dev/null); assert_eq "$?" 1 missing
  (mem forget 2>/dev/null); assert_eq "$?" 2 usage
  assert_no "$KAITO_HOME/memory/.lock"
}

test_stats_counts_corrections_by_week() {
  mk_home; proj app; a=$s
  on 2026-06-01 learn correction "one" && on 2026-06-08 learn correction "two" && on 2026-06-09 learn correction "two" || exit 1
  on 2026-06-25 learn correction "three" && on 2026-06-28 learn worked "not a correction" || exit 1
  on 2026-05-01 learn correction "too old" || exit 1
  proj other; b=$s
  use_pillars; on 2026-06-27 learn correction "elsewhere the lesson holds in every project" global || exit 1
  out=$(on 2026-06-28 stats)
  assert_eq "$(echo "$out" | sed -n 1p)" "corrections per week, oldest first; the last week ends 2026-06-28" head
  echo "$out" | grep -qx "$a: 1 2 0 1" || { echo "$out"; exit 1; }
  echo "$out" | grep -qx "$b: 0 0 0 1" || { echo "$out"; exit 1; }
  proj third
  on 2026-06-28 stats | grep -qx "$s: 0 0 0 0" || exit 1
}

test_learnings_stay_in_their_project() {
  mk_home; proj one
  use_pillars
  mem learn convention "only in project one" && mem learn preference "the same lesson holds everywhere" global || exit 1
  proj two
  out=$(mem where)
  ! echo "$out" | grep -q 'only in project one' || { echo "$out"; exit 1; }
  # a global learning is a pillar line: pillars load prints it, where does not
  ! echo "$out" | grep -q 'holds everywhere' || { echo "$out"; exit 1; }
  pline preferences 'While working' 'the same lesson holds everywhere' || exit 1
  assert_eq "$(mem curate | sed -n 1p)" "learnings: 1" curate
  (mem forget "only in project one" 2>/dev/null); assert_eq "$?" 1 "cannot forget another project's learning"
}

test_failed_rewrite_changes_nothing() {
  skip_on_win "chmod cannot make a file unreadable" && return 0
  [ "$(id -u)" != 0 ] || { echo "skip: root reads any file"; return 0; }
  mk_home; proj app
  mem note project "a fact about this project" && mem learn worked "keep me" || exit 1
  before=$(cat "$f"); log=$(cat "$KAITO_HOME/memory/learning.log")
  chmod 000 "$f"
  (mem learn correction "new one" 2>/dev/null); a=$?
  (mem forget "keep me" 2>/dev/null); b=$?
  (mem promote "keep me" project 2>/dev/null); c=$?
  chmod 644 "$f"
  assert_eq "$a$b$c" 111 "exit codes"
  assert_eq "$(cat "$f")" "$before" "file kept"
  assert_eq "$(cat "$KAITO_HOME/memory/learning.log")" "$log" "nothing logged"
  assert_eq "$(ls "$KAITO_HOME/memory/projects" | wc -l | tr -d ' ')" 1 "no temp file left"
  assert_no "$KAITO_HOME/memory/.lock"
}

test_forget_and_promote_take_a_scope() {
  mk_home; proj app
  mem learn preference "short answers" && gl 'learn: preference 1 2026-03-01 short answers' || exit 1
  mem forget "short answers" global || exit 1
  grep -q 'short answers' "$f" || exit 1
  ! grep -q 'short answers' "$KAITO_HOME/memory/global.md" || exit 1
  gl 'learn: worked 1 2026-03-01 only global'
  (mem promote "only global" project 2>/dev/null); assert_eq "$?" 1 "not in the project"
  mem promote "short answers" project || exit 1
  grep -qx 'rule: short answers' "$f" || exit 1
  (mem forget "only global" elsewhere 2>/dev/null); assert_eq "$?" 2 "bad scope"
  grep -q 'only global' "$KAITO_HOME/memory/global.md" || exit 1
}

test_norm_keeps_tech_names_apart() {
  mk_home; proj app
  mem learn convention "Use C#" && mem learn convention "Use C++" && mem learn convention "use c" || exit 1
  mem learn convention "target .NET 8" && mem learn convention "target NET 8" || exit 1
  assert_eq "$(grep -c '^learn:' "$f")" 5 "five different learnings"
  mem learn convention "Build with Node.js." && mem learn convention "build with node.js" || exit 1
  grep -q '^learn: convention 2 .* Build with Node.js.$' "$f" || { cat "$f"; exit 1; }
  ! mem curate | grep -q 'duplicate: .*C#.*C++' || exit 1
}

test_more_secret_shapes() {
  mk_home; proj app
  for t in "ci uses glpat-abcdefghij1234567890" "send Bearer abcd+efgh/ijkl=mnop"; do
    (mem learn convention "$t" 2>/dev/null); assert_eq "$?" 2 "$t"
  done
  (mem note project "send Bearer abcd+efgh/ijkl=mnop" 2>/dev/null); assert_eq "$?" 2 note
  assert_no "$KAITO_HOME/memory"
}

test_crlf_lines_still_match() {
  mk_home; proj app; mkdir -p "$KAITO_HOME/memory/projects"
  printf 'learn: correction 1 2026-03-01 use pnpm\r\nlearn: worked 1 2026-03-01 drop me\r\n' > "$f"
  on 2026-03-05 learn correction "use pnpm" || exit 1
  assert_eq "$(grep -c pnpm "$f")" 1 "bumped, not added"
  assert_eq "$(mem where | grep pnpm | noid)" "learn: use pnpm" "no CR shown"
  assert_eq "$(mem where | noid | grep -c 'drop me$')" 1 "CR line shown clean"
  mem forget "drop me" || exit 1
  ! grep -q 'drop me' "$f" || exit 1
}

test_stats_with_a_space_in_the_slug() {
  mk_home; proj "my app"
  case "$s" in *" "*) ;; *) echo "slug has no space: $s"; exit 1 ;; esac
  on 2026-06-27 learn correction "one" || exit 1
  grep -q '^learn: correction 1 2026-06-27 one$' "$f" || exit 1
  on 2026-06-28 stats | grep -qx "$s: 0 0 0 1" || { on 2026-06-28 stats; exit 1; }
}

test_last_line_without_newline() {
  mk_home; proj app; mkdir -p "$KAITO_HOME/memory/projects"
  printf 'learn: worked 1 2026-03-01 project last line' > "$f"
  printf 'learn: preference 1 2026-03-01 first global line\n' > "$KAITO_HOME/memory/global.md"
  out=$(mem where | noid)
  echo "$out" | grep -qx 'learn: project last line' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^global: 1 entries in global.md' || { echo "$out"; exit 1; }
  assert_eq "$(mem curate | sed -n 1p)" "learnings: 2" curate
}

# D4: capture used to answer already_present forever, so counts never rose. Now a later day confirms it once.
test_capture_confirms_once_per_day() {
  mk_home; proj app
  out=$(printf '%s\n' 'the staging deploy uses pnpm' | (cd "$P" && KAITO_TODAY=2026-06-28 sh "$MEM" capture convention)) || exit 1
  assert_eq "$out" saved first
  grep -qx 'learn: convention 1 2026-06-28 the staging deploy uses pnpm' "$f" || { cat "$f"; exit 1; }
  out=$(printf '%s\n' 'the staging deploy uses pnpm' | (cd "$P" && KAITO_TODAY=2026-06-28 sh "$MEM" capture worked)) || exit 1
  assert_eq "$out" already_present same_day
  grep -qx 'learn: convention 1 2026-06-28 the staging deploy uses pnpm' "$f" || { cat "$f"; exit 1; }
  out=$(printf '%s\n' 'the staging deploy uses pnpm' | (cd "$P" && KAITO_TODAY=2026-07-01 sh "$MEM" capture worked)) || exit 1
  assert_eq "$out" confirmed later_day
  grep -qx 'learn: convention 2 2026-07-01 the staging deploy uses pnpm' "$f" || { cat "$f"; exit 1; }
  out=$(printf '%s\n' 'The staging deploy uses pnpm.' | (cd "$P" && KAITO_TODAY=2026-07-01 sh "$MEM" capture worked)) || exit 1
  assert_eq "$out" already_present retry
  assert_eq "$(grep -c '^learn:' "$f")" 1 one_line
  assert_eq "$(cat "$KAITO_HOME/memory/learning.log")" "2026-06-28 $s convention
2026-07-01 $s worked" log
  # stale, then captured again: curate stops calling it stale
  on 2026-08-15 curate | grep -q '^stale: ' || exit 1
  printf '%s\n' 'the staging deploy uses pnpm' | on 2026-08-15 capture convention >/dev/null || exit 1
  ! on 2026-08-15 curate | grep -q '^stale: ' || exit 1
  assert_no "$KAITO_HOME/memory/.lock"
}

test_capture_scopes_and_rejects_bad_input() {
  mk_home; proj app; use_pillars
  out=$(printf '%s\n' 'keep status updates short' | (cd "$P" && KAITO_TODAY=2026-06-28 sh "$MEM" capture preference global)) || exit 1
  assert_eq "$out" saved global
  pline preferences 'While working' 'keep status updates short' || exit 1
  out=$(printf '%s\n' 'Keep status updates short.' | (cd "$P" && KAITO_TODAY=2026-06-29 sh "$MEM" capture correction global)) || exit 1
  assert_eq "$out" confirmed global_again
  out=$(printf '%s\n' 'use `const x = 1;` in every file' | (cd "$P" && sh "$MEM" capture preference global --force)); assert_eq "$?" 65 code
  assert_eq "$out" 'rejected: reads like code; say the rule in words' code_reason
  (printf '%s\n' 'token: abc' | (cd "$P" && sh "$MEM" capture convention) >/dev/null 2>&1); assert_eq "$?" 2 secret
  (printf '\n' | (cd "$P" && sh "$MEM" capture convention) >/dev/null 2>&1); assert_eq "$?" 2 empty
  (printf '%s\n' x | (cd "$P" && sh "$MEM" capture bogus) >/dev/null 2>&1); assert_eq "$?" 2 kind
  (printf '%s\n' x | (cd "$P" && sh "$MEM" capture worked global) >/dev/null 2>&1); assert_eq "$?" 2 global_scope
}

test_capture_reports_live_lock_contention_without_removing_the_lock() {
  mk_home; proj app
  mkdir -p "$KAITO_HOME/memory/.lock"
  printf '%s\n' "$$" > "$KAITO_HOME/memory/.lock/owner"
  (printf '%s\n' 'would race a live writer' | (cd "$P" && sh "$MEM" capture convention) >/dev/null 2>&1); assert_eq "$?" 74 lock
  assert_file "$KAITO_HOME/memory/.lock/owner"
  assert_eq "$(cat "$KAITO_HOME/memory/.lock/owner")" "$$" owner
  rm "$KAITO_HOME/memory/.lock/owner"; rmdir "$KAITO_HOME/memory/.lock"
  assert_no "$f"
}

test_note_and_learn_report_a_busy_lock() {
  mk_home; proj app
  mkdir -p "$KAITO_HOME/memory/.lock"
  printf '%s\n' "$$" > "$KAITO_HOME/memory/.lock/owner"
  out=$(mem note project 'blocked note' 2>&1); assert_eq "$?" 74 note_busy
  assert_eq "$out" 'kaito-mem: memory is busy; nothing was saved' note_msg
  (mem learn convention 'blocked learning' >/dev/null 2>&1); assert_eq "$?" 74 learn_busy
  (mem set brief_fp abc >/dev/null 2>&1); assert_eq "$?" 74 set_busy
  rm "$KAITO_HOME/memory/.lock/owner"; rmdir "$KAITO_HOME/memory/.lock"
  assert_no "$f"
}

test_parallel_capture_commits_one_record() {
  mk_home; proj app
  capture_one() { printf '%s\n' 'use the shared audit command' | mem capture convention; }
  capture_one > "$P/first" & first=$!
  capture_one > "$P/second" & second=$!
  wait "$first" && wait "$second" || exit 1
  assert_eq "$(sort "$P/first" "$P/second" | paste -sd ' ' -)" 'already_present saved' receipts
  assert_eq "$(grep -c '^learn: convention 1 ' "$f")" 1 one_record
  assert_eq "$(wc -l < "$KAITO_HOME/memory/learning.log" | tr -d ' ')" 1 one_log_entry
}

test_capture_recovers_after_failed_replace() {
  mk_home; proj app
  mem note project 'keep this original note' || exit 1
  before=$(cat "$f")
  mv_shim "$P/fail-bin"  # no KAITO_MV_FAIL_*: every rename fails
  out=$(printf '%s\n' 'retry after a failed replace' | PATH="$P/fail-bin:$PATH" mem capture convention 2>/dev/null)
  assert_eq "$?" 1 failed_replace
  assert_eq "$out" '' no_receipt
  assert_eq "$(cat "$f")" "$before" original_note
  assert_no "$KAITO_HOME/memory/.lock"
  out=$(printf '%s\n' 'retry after a failed replace' | mem capture convention) || exit 1
  assert_eq "$out" saved retried
}

test_capture_reports_read_only_without_success() {
  skip_on_win "chmod cannot make a folder read-only" && return 0
  [ "$(id -u)" != 0 ] || { echo "skip: root ignores read-only folders"; return 0; }
  mk_home; proj app
  mkdir -p "$KAITO_HOME/memory/projects"
  chmod 555 "$KAITO_HOME/memory"
  out=$(printf '%s\n' 'cannot save this' | mem capture convention 2>"$P/error")
  status=$?
  chmod 755 "$KAITO_HOME/memory"
  assert_eq "$status" 73 denied
  assert_eq "$out" '' no_receipt
  grep -q 'memory is read-only' "$P/error" || exit 1
  assert_no "$f"
}

test_where_budget_keeps_rules_and_counts_the_rest() {
  mk_home; proj app
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do on 2026-03-01 learn convention "lesson $i: step $i stands alone" || exit 1; done
  mem learn worked "a project rule" && mem promote "a project rule" || exit 1
  { i=0; while [ $i -lt 40 ]; do i=$((i + 1)); printf 's%s\tp%s\td\n' $i $i; done; } | mem local-skills || exit 1
  i=0; while [ $i -lt 80 ]; do i=$((i + 1)); printf -- '- 2026-02-%02d long fact %s %s\n' $((i % 28 + 1)) $i "$(printf 'x%.0s' $(seq 1 120))"; done >> "$f"
  printf 'learn: worked 1 2026-03-02 %s\n' "$(printf 'long%.0s ' $(seq 1 150))" >> "$f"  # 750 characters, by hand
  mem note project "a plain note that is the newest fact" || exit 1
  out=$(mem where)
  assert_eq "$(printf '%s\n' "$out" | grep '^learn: long' | awk '{ print (length($0) <= 300) }')" 1 "long line cut"
  [ "$(printf '%s\n' "$out" | wc -c)" -le 6000 ] || { echo "over budget: $(printf '%s\n' "$out" | wc -c)"; exit 1; }
  echo "$out" | noid | grep -qx 'rule: a project rule' || { echo "$out"; exit 1; }
  assert_eq "$(echo "$out" | grep -c '^learn:')" 10 learnings
  assert_eq "$(echo "$out" | grep -c '^local_skill:')" 0 skills
  echo "$out" | grep -q '^- a plain note that is the newest fact \[' || { echo "newest fact cut"; exit 1; }
  echo "$out" | tail -n 1 | grep -q '^more: [0-9]* entries not shown' || { echo "$out"; exit 1; }
  # a smaller budget in config cuts more, never the header or the rules
  mkdir -p "$KAITO_HOME"; printf '{"memory":{"where_bytes":1500}}' > "$KAITO_HOME/config.json"
  out=$(mem where)
  [ "$(printf '%s\n' "$out" | wc -c)" -le 1500 ] || { echo "over the configured budget"; exit 1; }
  echo "$out" | grep -q '^rule: a project rule' || exit 1
}

# ---- reconcile, gate, archive, vote, compact (1.8.0) ----
cap() { d=$1; shift; t=$1; shift; printf '%s\n' "$t" | (cd "$P" && KAITO_TODAY=$d sh "$MEM" capture "$@"); }  # cap <date> "<text>" <kind> [args]
idof() { grep -F -- "$1" "$f" | sed -n 's/.*id=\([FLR][0-9a-f]\{6,\}\).*/\1/p' | head -n 1; }
arch() { printf '%s\n' "$KAITO_HOME/memory/projects/.archive/$s.md"; }

test_gate_rejects_and_force_overrides() {
  mk_home; proj app
  for t in 'too short' "$(printf 'long %.0s' $(seq 1 70))" 'see KAI-123 for why the build breaks' 'the fix landed in 3f9a2c1d on main' \
      'the release work is done and shipped' 'merged into main after the review' 'PR #42 changes how the build runs' \
      'the importer is currently broken on csv' 'we fixed the importer today for real' 'in this session the cache was cold' \
      'the invoice was issued and filed for June' 'config sits in /Users/example/app/config.json'; do
    out=$(cap 2026-06-01 "$t" convention); rc=$?
    assert_eq "$rc" 65 "$t"
    case "$out" in "rejected: "*) ;; *) echo "receipt for $t: $out"; exit 1 ;; esac
    (mem note project "$t" >/dev/null); assert_eq "$?" 65 "note $t"
  done
  assert_no "$f"
  # UTF-8 and the like are not tickets; --force passes the gate but never the secret check
  assert_eq "$(cap 2026-06-01 'write every csv export as UTF-8' convention)" saved utf8
  assert_eq "$(cap 2026-06-01 'merged branches need a rebase first' convention --force)" saved force
  mem note project 'deploy is done by hand' --force || exit 1
  grep -q 'deploy is done by hand' "$f" || exit 1
  (cap 2026-06-01 'the api token: abc is in the vault' convention --force >/dev/null 2>&1); assert_eq "$?" 2 secret
}

test_topic_update_for_note_and_capture() {
  mk_home; proj app
  on 2026-06-01 note project 'tests run with npm test here' --topic test-command || exit 1
  on 2026-06-02 note project 'tests run with pnpm test here' --topic test-command || exit 1
  assert_eq "$(grep -c 'test here' "$f")" 1 "one fact per topic"
  grep -q '^- 2026-06-02 tests run with pnpm test here <!-- id=F[0-9a-f]* topic=test-command supersedes=F' "$f" || { cat "$f"; exit 1; }
  grep -q '^- 2026-06-01 tests run with npm test here <!-- .*why=superseded' "$(arch)" || exit 1
  assert_eq "$(cap 2026-06-03 'release tags are cut from main' convention --topic release)" saved first
  assert_eq "$(cap 2026-06-04 'release tags are cut from the release branch' convention --topic release)" updated update
  assert_eq "$(grep -c 'release' "$f")" 1 "one learning per topic"
  out=$(on 2026-06-04 where)
  ! echo "$out" | grep -q 'with npm test\|from main' || { echo "$out"; exit 1; }
  # another scope is another topic slot
  assert_eq "$(cap 2026-06-04 'release notes go in docs/releases' convention --topic release --scope path:docs/**)" saved scoped
}

test_replaces_updates_in_one_step() {
  mk_home; proj app
  cap 2026-06-01 'deploys go out on Fridays after lunch' convention >/dev/null || exit 1
  old=$(on 2026-06-01 where | sed -n 's/.*Fridays.* \[\(L[0-9a-f]*\)\]$/\1/p')
  [ -n "$old" ] || exit 1
  assert_eq "$(cap 2026-06-02 'deploys go out on Mondays before noon' correction --replaces "$old")" updated by_id
  grep -q "Mondays before noon <!-- id=L[0-9a-f]* supersedes=$old" "$f" || { cat "$f"; exit 1; }
  ! grep -q Fridays "$f" || exit 1
  # by text, and a retry of the same update is idempotent
  assert_eq "$(cap 2026-06-03 'deploys go out on Tuesdays at nine' correction --replaces 'Deploys go out on Mondays before noon.')" updated by_text
  assert_eq "$(cap 2026-06-03 'deploys go out on Tuesdays at nine' correction --replaces 'Deploys go out on Mondays before noon.')" already_present retry
  (cap 2026-06-03 'nothing like this was ever saved' correction --replaces Lffffff >/dev/null 2>&1); assert_eq "$?" 1 missing
  assert_eq "$(grep -c '^learn:' "$f")" 1 one
}

test_correction_supersedes_contradicted_fact() {
  mk_home; proj app
  on 2026-06-01 note project 'the content calendar lives in the sheet Lumen Calendar Main' || exit 1
  id=$(on 2026-06-01 where | sed -n 's/^- the content calendar.* \[\(F[0-9a-f]*\)\]$/\1/p')
  [ -n "$id" ] || exit 1
  out=$(cap 2026-06-02 'the content calendar lives in the sheet Lumen Calendar Q4, not Lumen Calendar Main which is archived' correction)
  echo "$out" | grep -q "^superseded: $id" || { echo "$out"; exit 1; }
  w=$(on 2026-06-02 where)
  ! echo "$w" | grep -q "\[$id\]" || { echo "$w"; exit 1; }
  echo "$w" | grep '^learn:' | head -n 1 | grep -q 'Lumen Calendar Q4' || { echo "$w"; exit 1; }
  on 2026-06-02 archive list | grep -q "^\[$id\] .*why=superseded" || { on 2026-06-02 archive list; exit 1; }
  # no negation word, or little overlap: nothing is superseded
  assert_eq "$(cap 2026-06-03 'release notes are written in the changelog first' correction)" saved plain
  assert_eq "$(cap 2026-06-03 'never run the migration on a weekend afternoon' correction)" saved unrelated
}

# A correction never retires an entry that agrees with it; the facts and lessons it contradicts go.
test_correction_keeps_agreeing_entry() {
  mk_home; proj app
  on 2026-06-01 note project 'the creator roster lives in the sheet Lumen Roster Main' || exit 1
  fid=$(on 2026-06-01 where | sed -n 's/^- the creator roster.* \[\(F[0-9a-f]*\)\]$/\1/p')
  [ -n "$fid" ] || exit 1
  assert_eq "$(cap 2026-06-01 'the creator roster lives in the sheet Lumen Roster Main for every campaign' worked)" saved learn
  lid=$(on 2026-06-01 show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*Lumen Roster Main for every campaign.*/\1/p' | head -n 1)
  [ -n "$lid" ] || { on 2026-06-01 show; exit 1; }
  assert_eq "$(cap 2026-06-02 'the creator roster lives in the sheet Lumen Roster Q4, not the sheet Lumen Roster Main which is archived' correction | head -n 1)" saved first
  cid=$(on 2026-06-02 show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*Lumen Roster Q4, not the sheet.*/\1/p' | head -n 1)
  [ -n "$cid" ] || { on 2026-06-02 show; exit 1; }
  al=$(on 2026-06-02 archive list)
  echo "$al" | grep -q "^\[$fid\] .*why=superseded" || { echo "fact stayed: $al"; exit 1; }
  echo "$al" | grep -q "^\[$lid\] .*why=superseded" || { echo "learn stayed: $al"; exit 1; }
  # the same thing said again in other words: the first correction agrees and stays
  out=$(cap 2026-06-03 'the creator roster is in the sheet Lumen Roster Q4 and not in the sheet Lumen Roster Main, that one is archived' correction)
  case "$out" in *superseded*) echo "agreeing entry retired: $out"; exit 1 ;; esac
  on 2026-06-03 archive list | grep -q "^\[$cid\]" && { echo "agreeing correction archived"; exit 1; }
  on 2026-06-03 where | grep -q "\[$cid\]" || { on 2026-06-03 where; exit 1; }
}

test_correction_replaces_a_fact() {
  mk_home; proj app
  on 2026-06-01 note project 'invoices are sent from the Lumen billing inbox' || exit 1
  fid=$(on 2026-06-01 where | sed -n 's/^- invoices are sent.* \[\(F[0-9a-f]*\)\]$/\1/p')
  [ -n "$fid" ] || exit 1
  assert_eq "$(cap 2026-06-02 'invoices go out from the Lumen finance inbox' correction --replaces "$fid")" updated by_fact_id
  on 2026-06-02 archive list | grep -q "^\[$fid\] .*why=superseded" || { on 2026-06-02 archive list; exit 1; }
}

test_forget_a_fact_and_restore_it() {
  mk_home; proj app
  on 2026-06-01 note project 'the docs site builds with mkdocs' || exit 1
  id=$(on 2026-06-01 where | sed -n 's/^- the docs site.* \[\(F[0-9a-f]*\)\]$/\1/p')
  [ -n "$id" ] || exit 1
  assert_eq "$(on 2026-06-02 forget "$id")" "retired $id" forget_by_id
  ! grep -q mkdocs "$f" || exit 1
  on 2026-06-02 archive list | grep -q "^\[$id\] project fact .*why=retired: the docs site builds with mkdocs$" || { on 2026-06-02 archive list; exit 1; }
  ! on 2026-06-02 where | grep -q mkdocs || exit 1
  assert_eq "$(on 2026-06-03 archive restore "$id")" "restored $id" restore
  grep -qx -- '- 2026-06-01 the docs site builds with mkdocs' "$f" || { cat "$f"; exit 1; }
  ! grep -q mkdocs "$(arch)" || exit 1
  mem forget 'The docs site builds with MkDocs.' >/dev/null || exit 1
  ! grep -q mkdocs "$f" || exit 1
  mem learn worked 'keep the rule around' && mem promote 'keep the rule around' && mem forget 'keep the rule around' >/dev/null || exit 1
  ! grep -q 'keep the rule' "$f" || exit 1
}

test_confirm_counts_distinct_days_and_promote_eligibility() {
  mk_home; proj app
  cap 2026-06-01 'run the smoke test before every release' convention >/dev/null || exit 1
  cap 2026-06-01 'run the smoke test before every release' convention >/dev/null || exit 1
  ! on 2026-06-01 curate | grep -q '^promote:' || { echo "promotable after one day"; exit 1; }
  # near the same words on another day confirms the saved text, it adds nothing
  assert_eq "$(cap 2026-06-05 'Run the smoke test before every single release.' worked)" confirmed near
  grep -qx 'learn: convention 2 2026-06-05 run the smoke test before every release' "$f" || { cat "$f"; exit 1; }
  on 2026-06-05 curate | grep -q '^promote: convention 2x 2026-06-05 run the smoke test before every release \[L' || exit 1
  mem promote 'run the smoke test before every release' >/dev/null || exit 1
  grep -q '^rule: run the smoke test before every release <!-- id=R[0-9a-f]* seen=2 -->$' "$f" || { cat "$f"; exit 1; }
}

test_vote_and_retire_candidates() {
  mk_home; proj app
  cap 2026-06-01 'use the fast runner for unit tests' worked >/dev/null || exit 1
  cap 2026-06-01 'ask before deleting generated files' preference >/dev/null || exit 1
  a=$(on 2026-06-01 where | sed -n 's/^learn: use the fast.* \[\(L[0-9a-f]*\)\]$/\1/p')
  b=$(on 2026-06-01 where | sed -n 's/^learn: ask before.* \[\(L[0-9a-f]*\)\]$/\1/p')
  assert_eq "$(mem vote "$a" +)" "voted $a help=1 harm=0" plus
  assert_eq "$(mem vote "$a" +)" "voted $a help=2 harm=0" plus2
  before=$(cat "$f")
  assert_eq "$(mem vote "$a" 0)" "voted $a help=2 harm=0" zero
  assert_eq "$(cat "$f")" "$before" "0 changes nothing"
  mem vote "$b" - >/dev/null && mem vote "$b" - >/dev/null || exit 1
  grep -q "^learn: worked 1 2026-06-01 use the fast runner for unit tests <!-- id=$a help=2 -->$" "$f" || { cat "$f"; exit 1; }
  out=$(on 2026-06-02 curate)
  echo "$out" | grep -q "^promote: worked 1x .*\[$a\]$" || { echo "$out"; exit 1; }
  echo "$out" | grep -q "^retire: preference 1x .*\[$b\]$" || { echo "$out"; exit 1; }
  # help ranks first in where
  assert_eq "$(on 2026-06-02 where | grep '^learn:' | sed -n 1p)" "learn: use the fast runner for unit tests [$a]" rank
  (mem vote "$a" x 2>/dev/null); assert_eq "$?" 2 usage
  (mem vote Lffffff + 2>/dev/null); assert_eq "$?" 1 missing
}

test_where_leaves_global_rules_and_learnings_to_the_pillars() {
  mk_home; proj app
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do on 2026-06-0$((i % 9 + 1)) learn convention "red$i green$i blue$i matter here" || exit 1; done
  gl 'learn: preference 4 2026-06-09 keep answers short and plain'; gl 'rule: say the route before starting'; gl '- 2026-06-01 a global fact'
  out=$(on 2026-06-10 where)
  ! echo "$out" | grep -q 'short and plain\|say the route\|a global fact' || { echo "$out"; exit 1; }
  assert_eq "$(echo "$out" | grep -c '^learn:')" 10 "ten project learnings"
  echo "$out" | grep -qx 'global: 3 entries in global.md belong in the pillars; run kaito-mem.sh global migrate' || { echo "$out"; exit 1; }
}

test_old_format_files_load_and_reconcile() {
  mk_home; proj app; mkdir -p "$KAITO_HOME/memory/projects"
  printf '%s\n' 'board: trello b1 Main' 'brief_fp: 0123abcd' 'codegraph: yes' 'rule: always say the route before starting work' \
    'learn: correction 3 2026-01-01 use pnpm, not npm' '- 2026-01-02 the api lives in server/' > "$f"
  out=$(on 2026-06-01 where)
  echo "$out" | grep -q '^rule: always say the route before starting work \[R' && echo "$out" | grep -q '^learn: use pnpm, not npm \[L' &&
    echo "$out" | grep -q '^- the api lives in server/ \[F' || { echo "$out"; exit 1; }
  ! echo "$out" | grep -q 0123abcd || exit 1
  assert_eq "$(cap 2026-06-01 'Use pnpm and not npm' worked)" confirmed old_line
  grep -qx 'learn: correction 4 2026-06-01 use pnpm, not npm' "$f" || { cat "$f"; exit 1; }
  assert_eq "$(cap 2026-06-01 'always say the route before starting work' convention)" confirmed rule
  grep -q '^rule: always say the route before starting work <!-- id=R[0-9a-f]* seen=2 confirmed=2026-06-01 -->$' "$f" || { cat "$f"; exit 1; }
  on 2026-06-01 note project 'the api lives in server/' || exit 1
  assert_eq "$(grep -c 'api lives' "$f")" 1 "note confirms the old fact"
}

test_where_skill_and_path_scopes() {
  mk_home; proj app
  cap 2026-06-01 'run node tools/check-layout.mjs after moving files' convention --scope 'path:tools/**' >/dev/null || exit 1
  cap 2026-06-01 'frontend work: ask for the brand colors first' preference --scope 'skill:frontend-design,project' >/dev/null || exit 1
  cap 2026-06-01 'the release script needs a clean tree' convention --scope tool:release >/dev/null || exit 1
  out=$(on 2026-06-01 where)
  ! echo "$out" | grep -q 'check-layout\|clean tree' || { echo "scoped entry in default where: $out"; exit 1; }
  echo "$out" | grep -q 'brand colors' || { echo "project plus skill scope missing: $out"; exit 1; }
  assert_eq "$(on 2026-06-01 where --path tools/a/b.mjs | sed 's/ \[.*//')" 'learn: run node tools/check-layout.mjs after moving files' path
  assert_eq "$(on 2026-06-01 where --path "$P/tools/x.mjs" | grep -c check-layout)" 1 abs_path
  assert_eq "$(on 2026-06-01 where --path src/x.mjs)" '' no_match
  assert_eq "$(on 2026-06-01 where --skill frontend-design | sed 's/ \[.*//')" 'learn: frontend work: ask for the brand colors first' skill
  assert_eq "$(on 2026-06-01 where --tool release | grep -c 'clean tree')" 1 tool
  assert_eq "$(on 2026-06-01 where --skill nothing-here; echo "rc=$?")" 'rc=0' empty
}

test_propose_and_apply() {
  mk_home; proj app
  cap 2026-06-01 'build the docs with make docs before a release' convention --topic docs-build >/dev/null || exit 1
  id=$(on 2026-06-01 where | sed -n 's/^learn: build the docs.* \[\(L[0-9a-f]*\)\]$/\1/p')
  out=$(mem propose 'build the docs with make docs before release')
  echo "$out" | grep -q "^match: \[$id\] project learn overlap=0.8" || { echo "$out"; exit 1; }
  assert_eq "$(echo "$out" | tail -n 1)" "suggest: confirm $id" suggest
  out=$(printf '%s' 'docs build with mkdocs now' | mem propose --topic docs-build)
  assert_eq "$(echo "$out" | tail -n 1)" "suggest: update $id" suggest_topic
  assert_eq "$(mem propose 'a completely different lesson about invoices')" 'suggest: add' add
  r=$(printf '%s' 'docs build with mkdocs build now' | on 2026-06-02 apply update "$id")
  case "$r" in "updated $id -> L"*) ;; *) echo "$r"; exit 1 ;; esac
  new=${r##* }
  assert_eq "$(on 2026-06-03 apply confirm "$new")" "confirmed $new" confirm
  assert_eq "$(on 2026-06-03 apply confirm "$new")" "already_present $new" confirm_again
  r=$(printf '%s' 'the changelog lists every user facing change' | on 2026-06-03 apply add convention)
  case "$r" in "saved L"*) ;; *) echo "$r"; exit 1 ;; esac
  assert_eq "$(on 2026-06-03 apply retire "${r##* }")" "retired ${r##* }" retire
  ! grep -q changelog "$f" || exit 1
  (printf '%s' 'x' | mem apply add bogus 2>/dev/null); assert_eq "$?" 2 usage
}

test_compact_dry_run_then_apply() {
  mk_home; proj app; mkdir -p "$KAITO_HOME/memory/projects"
  printf '%s\n' 'learn: convention 2 2026-05-01 run the linter before you push' 'learn: convention 1 2026-05-20 run the linter before you push code' \
    'learn: worked 1 2026-01-01 an old single lesson nobody confirmed' 'learn: worked 1 2026-05-30 a recent single lesson' \
    '- 2026-01-05 an old fact with no topic' '- 2026-05-01 build with make <!-- id=F000001 topic=build -->' \
    '- 2026-05-02 build with make all <!-- id=F000002 topic=build -->' 'rule: keep this rule forever' > "$f"
  printf '%s\n' "- projects/$s.md $P" "- projects/gone-1a2b3c4d.md github.com/example/gone" "- projects/orphan-1a2b3c4d.md $HOME/no-such-folder" > "$KAITO_HOME/memory/MEMORY.md"
  echo 'rule: orphan rule' > "$KAITO_HOME/memory/projects/orphan-1a2b3c4d.md"
  printf '%s\n' "2026-01-01 $s correction" "2026-05-30 $s worked" > "$KAITO_HOME/memory/learning.log"
  : > "$KAITO_HOME/memory/projects/$s 2.md"
  cp "$f" "$HOME/before"
  out=$(on 2026-06-01 compact) || exit 1
  cmp "$f" "$HOME/before" || { echo "dry run changed the file"; exit 1; }
  for want in '^merge: keep \[L[0-9a-f]*\] project, archive \[L[0-9a-f]*\]: run the linter before you push$' \
      '^topic: archive \[F000001\]' '^old: archive \[L[0-9a-f]*\], not confirmed since 2026-01-01' '^old: archive \[F[0-9a-f]*\], not confirmed since 2026-01-05' \
      '^index: drop "- projects/gone-1a2b3c4d.md' '^orphan: projects/orphan-1a2b3c4d.md belongs to' '^log: drop 1 learning.log' '^conflict: projects/.* 2.md' \
      '^compact: 6 changes; run kaito-mem.sh compact --apply'; do
    echo "$out" | grep -q "$want" || { echo "missing $want"; echo "$out"; exit 1; }
  done
  ! echo "$out" | grep -q 'recent single\|keep this rule' || { echo "$out"; exit 1; }
  assert_eq "$(on 2026-06-01 compact)" "$out" deterministic
  on 2026-06-01 compact --apply > "$HOME/applied" || exit 1
  grep -q '^compact: 6 changes made' "$HOME/applied" || { cat "$HOME/applied"; exit 1; }
  cmp "$f.bak" "$HOME/before" || exit 1
  grep -qx 'learn: convention 3 2026-05-20 run the linter before you push code' "$f" || { cat "$f"; exit 1; }
  assert_eq "$(grep -c '^learn:' "$f")" 2 learnings
  grep -q 'build with make all' "$f" && ! grep -q 'build with make <' "$f" && ! grep -q 'old fact' "$f" && grep -q 'keep this rule' "$f" || { cat "$f"; exit 1; }
  assert_eq "$(cat "$KAITO_HOME/memory/MEMORY.md")" "- projects/$s.md $P
- projects/orphan-1a2b3c4d.md $HOME/no-such-folder" index
  assert_eq "$(cat "$KAITO_HOME/memory/learning.log")" "2026-05-30 $s worked" log
  assert_file "$KAITO_HOME/memory/projects/orphan-1a2b3c4d.md"
  on 2026-06-01 compact --apply --orphans | grep -q '^orphan: archive projects/orphan-1a2b3c4d.md' || exit 1
  assert_no "$KAITO_HOME/memory/projects/orphan-1a2b3c4d.md"
  grep -qx 'rule: orphan rule' "$KAITO_HOME/memory/projects/.archive/orphan-1a2b3c4d.md" || exit 1
  ! ls "$KAITO_HOME/memory/projects" | grep -q '\.tmp$' || exit 1
}

test_curate_due_is_quiet_until_needed() {
  mk_home; proj app
  on 2026-06-01 learn convention 'use pnpm for installs everywhere' || exit 1
  ! on 2026-06-02 where | grep -q '^curate_due:' || exit 1
  on 2026-06-02 learn convention 'use pnpm for all installs everywhere' || exit 1
  on 2026-06-02 where | grep -qx 'curate_due: 1 duplicate, 0 stale, 0 to retire; run kaito-mem.sh curate' || { on 2026-06-02 where; exit 1; }
  on 2026-06-02 curate >/dev/null || exit 1
  ! on 2026-06-05 where | grep -q '^curate_due:' || exit 1
  on 2026-06-10 where | grep -q '^curate_due:' || exit 1
}

# The guard ladder: a mechanical rule is suggested for a check; guard marks it and where stops loading it.
test_curate_suggests_a_guard_for_mechanical_or_broken_rules() {
  mk_home; proj app
  on 2026-06-01 learn convention 'run node tools/check-layout.mjs before commit' &&
    mem promote 'run node tools/check-layout.mjs before commit' &&
    on 2026-06-01 learn preference 'keep replies to the user short and plain' &&
    mem promote 'keep replies to the user short and plain' &&
    on 2026-06-01 learn preference 'answer in the language the user wrote in' || exit 1
  id=$(mem show --type rule | sed -n 's/^\[\(R[0-9a-f]*\)\] .*check-layout.*/\1/p'); [ -n "$id" ] || exit 1
  out=$(on 2026-06-02 curate) || exit 1
  assert_eq "$(printf '%s\n' "$out" | grep -c '^guard:')" 1 one_mechanical
  printf '%s\n' "$out" | grep -qxF "guard: run node tools/check-layout.mjs before commit [$id]; consider a checklist line in <skill>/SKILL.md or a check script/hook, then kaito-mem.sh guard $id <path or note>" || { echo "$out"; exit 1; }
  plain=$(mem show --type rule | sed -n 's/^\[\(R[0-9a-f]*\)\] .*short and plain$/\1/p')
  mem vote "$plain" - >/dev/null || exit 1
  printf '%s\n' "$(on 2026-06-02 curate)" | grep -q "^guard: keep replies to the user short and plain \[$plain\] harm=1;" || exit 1
}

test_guard_marks_an_entry_and_where_stops_loading_it() {
  mk_home; proj app
  on 2026-06-01 learn convention 'run node tools/check-layout.mjs before commit' &&
    mem promote 'run node tools/check-layout.mjs before commit' || exit 1
  id=$(mem show --type rule | sed -n 's/^\[\(R[0-9a-f]*\)\].*/\1/p')
  mem where | grep -q "check-layout" || exit 1
  assert_eq "$(mem guard "$id" 'tools/check-layout.mjs in CI')" "guarded $id enforced-by=tools/check-layout.mjs_in_CI" receipt
  if mem where | grep -q "check-layout"; then exit 1; fi
  mem show | grep -qF "[$id] project rule seen=1 help=0 harm=0 status=guarded enforced-by=tools/check-layout.mjs_in_CI: run node tools/check-layout.mjs before commit" || { mem show; exit 1; }
  if on 2026-06-02 curate | grep -q '^guard:'; then exit 1; fi
  out=$(on 2026-12-01 compact) || exit 1
  if printf '%s\n' "$out" | grep -q "$id"; then echo "$out"; exit 1; fi
  mem guard Rffffff 'x' 2>/dev/null; assert_eq "$?" 1 missing
  mem guard "$id" 2>/dev/null; assert_eq "$?" 2 usage
}

# ---- review fixes (1.8.0) ----
# failing <glob> <command...>: run a kaito-mem.sh command whose renames into a file matching <glob> fail
failing() { g=$1; shift; mv_shim "$HOME/fail"; (PATH="$HOME/fail:$PATH"; KAITO_MV_FAIL_TO=$g; export PATH KAITO_MV_FAIL_TO; "$@"); }

# B1: a restore writes the live copy first; a failed rename never loses the entry, and a retry finishes it
test_failed_restore_keeps_the_entry() {
  mk_home; proj app
  g="$KAITO_HOME/memory/global.md"; ga="$KAITO_HOME/memory/.archive/global.md"
  gl 'learn: preference 1 2026-06-01 keep every answer short and plain' 
  id=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*short and plain$/\1/p'); [ -n "$id" ] || exit 1
  on 2026-06-02 forget "$id" >/dev/null || exit 1
  out=$(failing '*/memory/global.md' on 2026-06-03 archive restore "$id" 2>&1); assert_eq "$?" 1 live_failed
  case "$out" in *'nothing was changed'*) ;; *) echo "$out"; exit 1 ;; esac
  grep -q 'short and plain' "$ga" || { echo "archive lost it"; exit 1; }
  if grep -q 'short and plain' "$g"; then exit 1; fi
  out=$(failing '*/.archive/global.md' on 2026-06-03 archive restore "$id" 2>&1); assert_eq "$?" 1 archive_failed
  case "$out" in *'part way'*) ;; *) echo "$out"; exit 1 ;; esac
  grep -q 'short and plain' "$g" && grep -q 'short and plain' "$ga" || exit 1
  assert_eq "$(on 2026-06-03 archive restore "$id")" "restored $id" retry
  assert_eq "$(grep -c 'short and plain' "$g")" 1 one_live
  if grep -q 'short and plain' "$ga"; then exit 1; fi
}

# S1: a retried update archives the old record once; a restore merges into a live copy of the same lesson
test_archive_is_idempotent_and_restore_merges() {
  mk_home; proj app
  cap 2026-06-01 'release tags are cut from main' convention --topic release >/dev/null || exit 1
  (failing "*/projects/$s.md" cap 2026-06-02 'release tags are cut from the release branch' convention --topic release >/dev/null 2>&1); assert_eq "$?" 1 partial
  assert_eq "$(cap 2026-06-02 'release tags are cut from the release branch' convention --topic release)" updated retry
  assert_eq "$(grep -c 'cut from main' "$(arch)")" 1 one_archived_copy
  id=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*release branch$/\1/p'); [ -n "$id" ] || exit 1
  on 2026-06-03 forget "$id" >/dev/null || exit 1
  assert_eq "$(cap 2026-06-04 'release tags are cut from the release branch' convention)" saved again
  new=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*release branch$/\1/p')
  [ -n "$new" ] && [ "$new" != "$id" ] || { echo "the new entry took the archived id $id"; exit 1; }
  assert_eq "$(on 2026-06-05 archive restore "$id")" "restored $id into $new" merged
  assert_eq "$(mem show | grep -c 'release branch$')" 1 one_live
  mem show | grep -q "^\[$new\] project learn convention seen=2 " || { mem show; exit 1; }
}

# S3: a comment at the end of the text stays text; ids are longer, never reused, and an ambiguous one is refused
test_comment_text_round_trips_and_ids_are_unique() {
  mk_home; proj app
  mem note project 'Preserve the generated comment <!-- status=guarded -->' || exit 1
  mem show | grep -qF 'confirmed=' || :
  mem show | grep -q ': Preserve the generated comment <!-- status=guarded -->$' || { mem show; exit 1; }
  mem where | grep -q '^- Preserve the generated comment <!-- status=guarded --> \[F[0-9a-f]\{8\}\]$' || { mem where; exit 1; }
  mem note project 'keep the trailing note <!-- id=F12345678 -->' --force || exit 1
  mem show | grep -q ': keep the trailing note <!-- id=F12345678 -->$' || { cat "$f"; exit 1; }
  # two older entries whose 6-character ids collide: the short id is refused, each 8-character id works
  printf '%s\n' '- 2026-06-01 keep the build manifest for fixture 47s' '- 2026-06-01 keep the build manifest for fixture 5nb' >> "$f"
  (mem forget F222971 > /dev/null 2> "$HOME/err"); assert_eq "$?" 2 ambiguous
  grep -q 'F222971 matches 2 entries' "$HOME/err" && grep -q 'fixture 47s' "$HOME/err" && grep -q 'fixture 5nb' "$HOME/err" || { cat "$HOME/err"; exit 1; }
  assert_eq "$(grep -c 'build manifest' "$f")" 2 both_kept
  a=$(mem show | sed -n 's/^\[\(F[0-9a-f]*\)\] .*fixture 47s$/\1/p')
  assert_eq "${#a}" 9 long_id
  assert_eq "$(mem forget "$a")" "retired $a" by_long_id
  grep -q 'fixture 5nb' "$f" && ! grep -q 'fixture 47s' "$f" || exit 1
}

# S4: the same text in another scope is its own entry; --replaces and apply update act on the entry they name
test_exact_match_respects_scope_and_targets() {
  mk_home; proj app
  assert_eq "$(cap 2026-06-01 'run the check script before you push' convention --scope 'path:docs/**')" saved docs
  assert_eq "$(cap 2026-06-01 'run the check script before you push' convention --scope 'path:build/**')" saved build
  assert_eq "$(on 2026-06-01 where --path build/check.sh | grep -c 'check script')" 1 build_path
  assert_eq "$(on 2026-06-01 where --path docs/a.md | grep -c 'check script')" 1 docs_path
  assert_eq "$(mem show | grep 'check script' | cut -d' ' -f1 | sort -u | wc -l | tr -d ' ')" 2 two_ids
  cap 2026-06-01 'use pnpm for installs in this repo' convention >/dev/null && cap 2026-06-01 'use npm ci for every install in ci jobs' convention >/dev/null || exit 1
  x=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*in ci jobs$/\1/p')
  r=$(cap 2026-06-02 'use pnpm for installs in this repo' convention --replaces "$x")
  assert_eq "$r" updated replaces_first
  if grep -q 'in ci jobs' "$f"; then exit 1; fi
  cap 2026-06-02 'deploy with the blue pipeline on weekdays' convention >/dev/null && cap 2026-06-02 'ship docs with the green pipeline on fridays' convention >/dev/null || exit 1
  b=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*blue pipeline on weekdays$/\1/p')
  r=$(printf '%s' 'ship docs with the green pipeline on fridays' | on 2026-06-03 apply update "$b")
  case "$r" in "updated $b -> L"*) ;; *) echo "$r"; exit 1 ;; esac
}

# S6: one confirm per UTC day, and the confirm date never moves back
test_confirm_is_once_per_utc_day() {
  mk_home; proj app
  cap 2026-12-11 'run the smoke test before every release' convention >/dev/null || exit 1
  assert_eq "$(cap 2026-12-12 'run the smoke test before every release' convention)" confirmed first
  assert_eq "$(cap 2026-12-11 'run the smoke test before every release' convention)" already_present earlier_day
  assert_eq "$(cap 2026-12-12 'run the smoke test before every release' convention)" already_present same_day
  grep -qx 'learn: convention 2 2026-12-12 run the smoke test before every release' "$f" || { cat "$f"; exit 1; }
  # one moment, two time zones: one day
  c() { printf '%s\n' 'check the lockfile before you merge' | (cd "$P" && KAITO_NOW=$1 sh "$MEM" capture convention); }
  assert_eq "$(c 2026-12-12T23:30:00-05:00)" saved west
  assert_eq "$(c 2026-12-13T04:30:00Z)" already_present utc
}

# S7: the budget covers the header and the more: line, rules leave room for facts
test_where_budget_leaves_room_for_facts() {
  mk_home; proj app
  mkdir -p "$KAITO_HOME/memory/projects"; printf '{"memory":{"where_bytes":1000}}' > "$KAITO_HOME/config.json"
  long() { printf '%s ' "$1"; printf 'word%.0s ' $(seq 1 "${2:-55}"); }
  for r in alpha bravo charlie; do printf 'rule: %s\n' "$(long "$r" 25)" >> "$f"; done
  i=0; while [ $i -lt 7 ]; do i=$((i + 1)); printf 'learn: worked 3 2026-06-01 %s\n' "$(long "lesson$i")" >> "$f"; done
  mem note project 'the newest short fact here' || exit 1
  mem set board "trello b1 $(printf 'x%.0s' $(seq 1 1500))" || exit 1
  out=$(mem where)
  [ "$(printf '%s\n' "$out" | wc -c)" -le 1000 ] || { echo "over budget: $(printf '%s\n' "$out" | wc -c)"; exit 1; }
  echo "$out" | grep -q '^rule: alpha' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^- the newest short fact here \[' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^board: trello b1 x*\.\.\.$' || { echo "$out"; exit 1; }
  echo "$out" | tail -n 1 | grep -q '^more: ' || exit 1
}

# B3: the guard wins over an older writer's unguarded copy, in where, compact and a fold
test_guard_wins_over_copies() {
  mk_home; proj app
  g="$KAITO_HOME/memory/global.md"
  gl 'learn: preference 1 2026-06-01 answer in the language the user wrote in' 
  id=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\] .*user wrote in$/\1/p')
  mem guard "$id" 'hooks/lang-check.sh' >/dev/null || exit 1
  printf '%s\n' 'learn: preference 1 2026-06-02 answer in the language the user wrote in' >> "$g"  # an older writer's copy
  if mem where | grep -q 'user wrote in'; then mem where; exit 1; fi
  on 2026-12-01 compact --apply >/dev/null || exit 1
  assert_eq "$(grep -c 'user wrote in' "$g")" 1 one_left
  grep -q 'user wrote in <!-- id=L[0-9a-f]* .*status=guarded enforced-by=hooks/lang-check.sh' "$g" || { cat "$g"; exit 1; }
  if mem where | grep -q 'user wrote in'; then exit 1; fi
  # fold: an old project file's guard is kept on the line it merges into
  mkdir -p "$KAITO_HOME/memory/projects"
  printf '%s\n' 'rule: run node tools/check-layout.mjs before commit' 'learn: convention 2 2026-06-01 rebuild the docs index after moving files' > "$f"
  printf '%s\n' 'rule: run node tools/check-layout.mjs before commit <!-- id=R1234567a status=guarded enforced-by=ci -->' \
    'learn: convention 1 2026-06-01 rebuild the docs index after moving files <!-- id=L1234567b status=guarded enforced-by=ci -->' > "$KAITO_HOME/memory/projects/old-1a2b3c4d.md"
  mem merge old-1a2b3c4d >/dev/null || exit 1
  assert_eq "$(grep -c 'status=guarded enforced-by=ci' "$f")" 2 both_guarded
  grep -qx 'learn: convention 2 2026-06-01 rebuild the docs index after moving files <!-- id=L1234567b status=guarded enforced-by=ci -->' "$f" || { cat "$f"; exit 1; }
  if mem where | grep -q 'check-layout\|docs index'; then mem where; exit 1; fi
}

# B5: orphan cleanup takes only a plain file in projects/, never one outside the memory folder or behind a link
test_orphan_cleanup_stays_inside_the_memory_folder() {
  mk_home; proj app; M="$KAITO_HOME/memory"; mkdir -p "$M/projects"
  echo keep-me > "$HOME/important.md"
  printf '%s\n' "- projects/../../important.md $HOME/no-such-folder" "- projects/linked-1a2b3c4d.md $HOME/gone" > "$M/MEMORY.md"
  ln -s "$HOME/important.md" "$M/projects/linked-1a2b3c4d.md"
  out=$(on 2026-06-01 compact --apply --orphans) || exit 1
  assert_eq "$(cat "$HOME/important.md")" keep-me outside_kept
  assert_eq "$(find "$M" -name 'important.md*' | wc -l | tr -d ' ')" 0 nothing_copied_in
  [ -L "$M/projects/linked-1a2b3c4d.md" ] || exit 1
  echo "$out" | grep -q '^index: skip "- projects/../../important.md' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^index: skip "- projects/linked-1a2b3c4d.md' || { echo "$out"; exit 1; }  # the link leads outside
  assert_no "$M/projects/.archive/linked-1a2b3c4d.md"
}

# S2: a dry run writes nothing, even with a pending migration; each file is planned once; an orphan keeps a .bak
test_compact_dry_run_writes_nothing_and_plans_once() {
  mk_home; proj app; M="$KAITO_HOME/memory"; mkdir -p "$M/projects"
  git -C "$P" init -q && git -C "$P" remote add origin https://example.com/team/app.git || exit 1
  ns=$(mem slug); [ "$ns" != "$s" ] || exit 1
  printf '%s\n' 'learn: convention 1 2026-01-01 an old lesson under the path key' > "$f"  # f: the path-keyed file
  printf '%s\n' "- projects/$s.md $P" > "$M/MEMORY.md"
  find "$M" -type f | sort | xargs cksum > "$HOME/before"
  on 2026-06-01 compact >/dev/null || exit 1
  find "$M" -type f | sort | xargs cksum | cmp - "$HOME/before" || { echo "dry run wrote"; exit 1; }
  # this project's own file listed as an orphan, with a duplicate to merge: planned once, applied once
  on 2026-06-01 where >/dev/null || exit 1  # folds the path-keyed file in
  pf="$M/projects/$ns.md"
  printf '%s\n' 'learn: convention 1 2026-05-01 run the linter before you push' 'learn: convention 1 2026-05-02 run the linter before you push code' >> "$pf"
  printf '%s\n' "- projects/$ns.md $HOME/moved-away" "- projects/other-1a2b3c4d.md $HOME/gone" > "$M/MEMORY.md"
  echo 'rule: other rule' > "$M/projects/other-1a2b3c4d.md"
  out=$(on 2026-06-01 compact --apply --orphans) || { echo "$out"; exit 1; }
  echo "$out" | grep -q "^orphan: projects/$ns.md is listed twice or is this project's file; left as it is" || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^merge: keep' || { echo "$out"; exit 1; }
  assert_eq "$(grep -c 'run the linter' "$pf")" 1 merged
  assert_file "$M/projects/other-1a2b3c4d.md.bak"
  assert_no "$M/projects/other-1a2b3c4d.md"
  ! ls -a "$M/projects" "$M/projects/.archive" | grep -q '\.tmp$' || exit 1
}

# ---- pillars (global memory) ----
test_global_migrate_moves_every_entry_once() {
  mk_home; proj app; use_pillars
  g="$KAITO_HOME/memory/global.md"
  printf '%s\n' '- 2026-05-01 the build machine is a laptop with 48 GB of memory' 'board: trello b1 Old' \
    'rule: say the route before starting work <!-- id=R1111aaaa seen=2 help=2 harm=0 confirmed=2026-06-01 -->' \
    'learn: correction 3 2026-06-02 delegate reviews to a cheaper model tier <!-- id=L2222bbbb help=1 harm=1 -->' \
    'learn: preference 1 2026-06-03 delegate the reviews to a cheaper model tier' \
    'learn: preference 2 2026-06-04 ask for the brand colors first <!-- id=L3333cccc scope=skill:frontend-design,global -->' \
    'learn: worked 1 2026-06-05 keep every email to five short lines' > "$g"
  # a line already in the pillar takes the entry that repeats it, with no new line
  (cd "$P" && sh "$MEM" pillars set preferences 'Writing' 'Keep every email to five short lines.') > /dev/null || exit 1
  before=$(cat "$g")
  out=$(on 2026-06-10 global migrate) || { echo "$out"; exit 1; }
  echo "$out" | tail -n 1 | grep -qx 'global migrate: 6 entries, 5 moved, 1 merged, 0 not moved; global.md is now .archive/global-2026-06-10.md' || { echo "$out"; exit 1; }
  assert_no "$g"
  assert_eq "$(cat "$KAITO_HOME/memory/.archive/global-2026-06-10.md")" "$before" archived_whole
  pline founder 'Machine and tools' 'the build machine is a laptop with 48 GB of memory' || exit 1
  pline preferences 'Before acting' 'say the route before starting work' || exit 1
  pline preferences 'Delegating to other agents' 'delegate reviews to a cheaper model tier' || exit 1
  pline preferences 'Design and documents' 'When working with the frontend-design skill: ask for the brand colors first' || exit 1
  # each entry lands once: the near duplicate and the existing line merged, nothing was added twice
  for t in 'delegate' 'brand colors' 'route before' 'five short lines'; do
    assert_eq "$(grep -c "$t" "$KAITO_HOME/memory/handoff/preferences.md")" 1 "once: $t"
  done
  h() { printf '%s' "$1" | node -e 'const c=require("crypto");let t="";process.stdin.on("data",d=>t+=d).on("end",()=>console.log(c.createHash("sha1").update(t).digest("hex").slice(0,8)))'; }
  assert_eq "$(side "R$(h 'say the route before starting work')")" '{"seen":2,"help":2,"harm":0,"confirmed":"2026-06-01","src":"global"}' rule_counts
  assert_eq "$(side "L$(h 'delegate reviews to a cheaper model tier')")" '{"seen":4,"help":1,"harm":1,"confirmed":"2026-06-03","src":"correction"}' merged_counts
  assert_eq "$(side "L$(h 'keep every email to five short lines')")" '{"seen":1,"help":0,"harm":0,"confirmed":"2026-06-05","src":"worked"}' existing_line
  assert_eq "$(side "F$(h 'the build machine is a laptop with 48 gb of memory')" | sed 's/^{"seen":1,.*/ok/')" ok fact
  assert_eq "$(on 2026-06-10 global migrate)" 'global migrate: nothing to migrate; there is no global.md' again
  ! mem where | grep -q '^global:' || exit 1
}

test_sidecar_survives_a_vote_and_a_promote() {
  mk_home; proj app; use_pillars
  t='check the tracker before starting each task'
  on 2026-06-01 learn worked "$t" global && on 2026-06-02 learn worked "$t" global || exit 1
  id=$(mem show | sed -n "s/^\[\(L[0-9a-f]*\)\] handoff\/preferences learn worked seen=2 .*: $t\$/\1/p"); [ -n "$id" ] || { mem show; exit 1; }
  assert_eq "$(side "$id")" '{"seen":2,"help":0,"harm":0,"confirmed":"2026-06-02","src":"worked"}' saved
  mem curate | grep -q "^promote: worked 2x 2026-06-02 $t \[$id\]" || { mem curate; exit 1; }
  assert_eq "$(mem vote "$id" +)" "voted $id help=1 harm=0" vote
  r="R${id#L}"
  assert_eq "$(mem promote "$t")" "promoted $id -> $r" promote
  assert_eq "$(side "$id")" null old_letter_gone
  assert_eq "$(side "$r")" '{"seen":2,"help":1,"harm":0,"confirmed":"2026-06-02","src":"worked"}' kept_counts
  assert_eq "$(mem vote "$id" -)" "voted $r help=1 harm=1" "the old id still finds it"
  pline preferences 'Tickets' "$t" || exit 1
  ! grep -q '\[R\|id=' "$KAITO_HOME/memory/handoff/preferences.md" || { echo "ids in the prose"; exit 1; }
  # --replaces rewrites the line; forget takes it out of the pillar into the archive
  out=$(printf '%s\n' 'check the tracker before starting every task' | on 2026-06-03 capture correction global --replaces "$r") || exit 1
  assert_eq "$out" updated replaced
  ! pline preferences 'Tickets' "$t" || exit 1
  pline preferences 'Tickets' 'check the tracker before starting every task' || exit 1
  assert_eq "$(mem forget 'check the tracker before starting every task' | sed 's/ .*//')" retired forget
  ! grep -q 'check the tracker' "$KAITO_HOME/memory/handoff/preferences.md" || exit 1
  grep -q 'check the tracker before starting every task <!-- id=L' "$KAITO_HOME/memory/.archive/pillars.md" || exit 1
  # archive restore puts the line back in its section with its counts, and takes it out of the archive
  t='check the tracker before starting every task'
  id=$(mem archive list | sed -n "s/^\[\(L[0-9a-f]*\)\] .*why=retired.*: $t\$/\1/p"); [ -n "$id" ] || { mem archive list; exit 1; }
  assert_eq "$(mem archive restore "$id")" "restored $id to preferences.md#Tickets" restored
  pline preferences 'Tickets' "$t" || exit 1
  assert_eq "$(side "$id")" '{"seen":1,"help":0,"harm":0,"confirmed":"2026-06-03","src":"correction"}' restored_counts
  ! mem archive list | grep -q "^\[$id\]" || { mem archive list; exit 1; }
  # a guess comes back as a guess
  (cd "$P" && sh "$MEM" pillars set voice 'Core voice' 'Signs off with a first name only' --inferred) > /dev/null || exit 1
  mem forget 'Signs off with a first name only' > /dev/null || exit 1
  id=$(mem archive list | sed -n 's/^\[\(F[0-9a-f]*\)\] .*: Signs off with a first name only$/\1/p'); [ -n "$id" ] || { mem archive list; exit 1; }
  assert_eq "$(mem archive restore "$id")" "restored $id to voice.md#Core voice" restored_guess
  pline voice 'Core voice' 'Signs off with a first name only (inferred)' || exit 1
}

test_global_write_without_the_pillar_engine_does_nothing() {
  [ ! -f "$REPO/helpmekaito/scripts/kaito-pillars.mjs" ] || { echo "skip: the pillar engine is installed"; return 0; }
  mk_home; proj app
  out=$(on 2026-06-01 learn correction 'keep every answer short and plain' global 2>&1); assert_eq "$?" 0 quiet
  assert_eq "$out" '' no_output
  assert_no "$KAITO_HOME/memory/global.md"
  assert_eq "$(on 2026-06-01 global migrate; echo "rc=$?")" 'rc=0' migrate_quiet
}

test_where_hook_stays_inside_its_budget() {
  mk_home; proj app; mkdir -p "$KAITO_HOME/memory/projects"
  i=0; while [ $i -lt 30 ]; do i=$((i + 1)); printf 'tracker: linear team-%s/project-%s Example team %s | role=official | tracking=always\n' $i $i $i; done > "$f"
  i=0; while [ $i -lt 20 ]; do i=$((i + 1)); printf 'learn: convention 1 2026-06-01 lesson %s %s\n' $i "$(printf 'word%.0s ' $(seq 1 30))"; done >> "$f"
  mem note project 'the newest short fact here' || exit 1
  out=$(mem where task --hook)
  n=$(printf '%s\n' "$out" | wc -c | tr -d ' ')
  [ "$n" -le 2400 ] || { echo "over the hook budget: $n"; exit 1; }
  echo "$out" | sed -n 1p | grep -q '^slug=' && echo "$out" | sed -n 2p | grep -q '^project_file=' || { echo "$out"; exit 1; }
  echo "$out" | tail -n 1 | grep -q '^more: [0-9]* header lines and [0-9]* entries not shown; kaito-mem.sh where prints them$' || { echo "$out"; exit 1; }
  # the full where keeps its own budget; a configured hook budget is used
  [ "$(mem where | wc -c | tr -d ' ')" -gt 2400 ] || exit 1
  printf '{"memory":{"hook_bytes":1200}}' > "$KAITO_HOME/config.json"
  [ "$(mem where task --hook | wc -c | tr -d ' ')" -le 1200 ] || exit 1
}
