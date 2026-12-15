#!/bin/sh
. "$(dirname "$0")/lib.sh"
. "$(dirname "$0")/memory-pillars.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"
CG="$REPO/helpmekaito/scripts/kaito-codegraph.sh"
PROJECT="$REPO/helpmekaito/scripts/kaito-project.sh"

proj() {
  P="$(mktemp -d)/$1"; mkdir -p "$P" || exit 1
  P=$(cd "$P" && pwd -P) || exit 1
  s=$(sh "$CG" slug "$P") || exit 1
  M="$KAITO_HOME/memory"; f="$M/projects/$s.md"; state="$KAITO_HOME/closeout/$s"
}
mem() { (cd "$P" && sh "$MEM" "$@"); }
on() { d=$1; shift; (cd "$P" && KAITO_TODAY=$d sh "$MEM" "$@"); }
miss_line() { printf '%s\n' "closeout_missed: a task started $1 has no recorded closeout and may still be running"; }
BACKFILL='closeout_backfill: if this session did that task, capture its lessons now (kaito-mem.sh capture <kind>); this task still ends with its own closeout'
# dest: the lines every closeout but skipped prints after its result word: one home per kind of new fact
dest() { cat <<'EOF'
destinations: one home per kind of new fact
  rule or correction: preferences.md; printf '%s' "<text>" | kaito-mem.sh capture correction global
  repo fact: the project file; kaito-mem.sh note project "<text>"
  change in what is open: state.md; kaito-mem.sh pillars state --file <file>
  entity change: entities.md; kaito-mem.sh pillars set entities "<section>" "<line>"
  wording habit: voice.md; kaito-mem.sh pillars set voice "<section>" "<line>"
EOF
}
stats_line() { printf '%s\n' "closeouts not recorded: $1 of $2 routed tasks started in the last 28 days"; }

start_task() {
  on 2026-06-27 where task >/dev/null || exit 1
  assert_eq "$(cat "$state")" '2026-06-27 open' started
}

assert_closed_and_clean_restart() {
  assert_eq "$(cat "$state")" '2026-06-27 closed' closed
  on 2026-06-28 where > "$P/plain" || exit 1
  on 2026-06-28 where task > "$P/routed" || exit 1
  cmp "$P/plain" "$P/routed" || exit 1
  assert_eq "$(cat "$state")" '2026-06-27 closed
2026-06-28 open' restarted
}

test_capture_saved_closes_task() {
  mk_home; proj app; start_task
  out=$(printf '%s\n' 'the staging deploy uses pnpm' | on 2026-06-27 capture convention 2>"$P/error") || exit 1
  assert_eq "$out" saved receipt
  assert_eq "$(cat "$P/error")" '' stderr
  assert_eq "$(cat "$f")" 'learn: convention 1 2026-06-27 the staging deploy uses pnpm' learning
  assert_closed_and_clean_restart
}

test_capture_already_present_closes_task() {
  mk_home; proj app
  on 2026-06-27 learn convention 'the staging deploy uses pnpm' || exit 1
  start_task
  cp "$f" "$P/before" || exit 1
  out=$(printf '%s\n' 'the staging deploy uses pnpm' | on 2026-06-27 capture worked 2>"$P/error") || exit 1
  assert_eq "$out" already_present receipt
  assert_eq "$(cat "$P/error")" '' stderr
  cmp "$P/before" "$f" || exit 1
  assert_eq "$(cat "$M/learning.log")" "2026-06-27 $s convention" log
  assert_closed_and_clean_restart
}

test_capture_rejected_by_the_gate_closes_task() {
  mk_home; proj app; start_task
  out=$(printf '%s\n' 'merged the fix for KAI-42 today' | on 2026-06-27 capture convention 2>"$P/error")
  assert_eq "$?" 65 rejected
  case "$out" in "rejected: "*) ;; *) echo "receipt: $out"; exit 1 ;; esac
  assert_eq "$(printf '%s\n' "$out" | wc -l | tr -d ' ')" 1 one_line
  assert_no "$f"
  assert_closed_and_clean_restart
}

test_capture_read_only_closes_task() {
  skip_on_win "chmod cannot make a folder read-only" && return 0
  [ "$(id -u)" != 0 ] || { echo "skip: root ignores read-only folders"; return 0; }
  mk_home; proj app; start_task
  mkdir -p "$M/projects" && chmod 555 "$M" || exit 1
  printf '%s\n' 'cannot save this' | on 2026-06-27 capture convention >"$P/receipt" 2>"$P/error"
  rc=$?
  chmod 755 "$M" || exit 1
  assert_eq "$rc" 73 denied
  cmp /dev/null "$P/receipt" || exit 1
  assert_eq "$(cat "$P/error")" 'memory is read-only here; to allow Codex writes run setup and answer yes to codexwrite' stderr
  assert_no "$f"
  assert_closed_and_clean_restart
}

test_capture_busy_closes_task() {
  mk_home; proj app; start_task
  lock="$M/.lock"
  mkdir -p "$lock" && printf '%s\n' "$$" > "$lock/owner" || exit 1
  printf '%s\n' 'would race a live writer' | on 2026-06-27 capture convention >"$P/receipt" 2>"$P/error"
  assert_eq "$?" 74 busy
  cmp /dev/null "$P/receipt" || exit 1
  assert_eq "$(cat "$P/error")" 'kaito-mem: memory is busy; capture was not saved' stderr
  assert_eq "$(cat "$lock/owner")" "$$" owner
  assert_no "$f"
  assert_closed_and_clean_restart
}

test_capture_failed_replace_closes_task() {
  mk_home; proj app; start_task
  mem note project 'keep this original note' || exit 1
  cp "$f" "$P/original" || exit 1
  mkdir "$P/fail-bin" || exit 1
  real_mv=$(command -v mv) || exit 1
  cat > "$P/fail-bin/mv" <<'STUB'
#!/bin/sh
[ "$2" != "$KAITO_TEST_FAILED_REPLACE" ] || exit 1
exec "$KAITO_TEST_REAL_MV" "$@"
STUB
  chmod +x "$P/fail-bin/mv" || exit 1
  printf '%s\n' 'retry after a failed replace' |
    PATH="$P/fail-bin:$PATH" KAITO_TEST_REAL_MV="$real_mv" KAITO_TEST_FAILED_REPLACE="$f" \
      on 2026-06-27 capture convention >"$P/receipt" 2>"$P/error"
  assert_eq "$?" 1 failed_replace
  cmp /dev/null "$P/receipt" || exit 1
  assert_eq "$(cat "$P/error")" 'kaito-mem: could not write the memory file; capture was not saved' stderr
  cmp "$P/original" "$f" || exit 1
  assert_no "$M/.lock"
  assert_closed_and_clean_restart
}

test_closeout_nothing_to_save_closes_task() {
  mk_home; proj app; start_task
  out=$(on 2026-06-27 closeout nothing_to_save) || exit 1
  assert_eq "$out" "nothing_to_save
$(dest)" receipt
  assert_closed_and_clean_restart
}

test_closeout_skipped_closes_task() {
  mk_home; proj app; start_task
  out=$(on 2026-06-27 closeout skipped) || exit 1
  assert_eq "$out" skipped receipt
  assert_closed_and_clean_restart
}

test_next_routed_task_reports_a_miss() {
  mk_home; proj app
  mem note project 'keep the project notes visible' || exit 1
  on 2026-06-27 where > "$P/plain" || exit 1
  on 2026-06-27 where task > "$P/first" || exit 1
  cmp "$P/plain" "$P/first" || exit 1
  assert_eq "$(cat "$state")" '2026-06-27 open' first_start
  out=$(on 2026-06-28 where task) || exit 1
  assert_eq "$(printf '%s\n' "$out" | sed -n '1,3p')" "slug=$s
project_file=$f
indexed=n/a" headers
  assert_eq "$(printf '%s\n' "$out" | grep '^closeout_missed:')" "$(miss_line 2026-06-27)" warning_once
  assert_eq "$(printf '%s\n' "$out" | sed -n '4p')" "$(miss_line 2026-06-27)" fourth_line
  assert_eq "$(printf '%s\n' "$out" | sed -n '5p')" "$BACKFILL" backfill_line
  printf '%s\n' "$out" | sed '4,5d' > "$P/without-warning" || exit 1
  cmp "$P/plain" "$P/without-warning" || exit 1
  assert_eq "$(cat "$state")" '2026-06-27 missed
2026-06-28 open' second_start
  on 2026-06-28 closeout skipped >/dev/null || exit 1
  on 2026-06-29 where task > "$P/third" || exit 1
  cmp "$P/plain" "$P/third" || exit 1
  assert_eq "$(cat "$state")" '2026-06-27 missed
2026-06-28 closed
2026-06-29 open' third_start
}

test_capture_rejection_keeps_task_open_for_retry() {
  mk_home; proj app; start_task
  cp "$state" "$P/open" || exit 1
  printf '%s\n' 'token: abc' | on 2026-06-27 capture convention >/dev/null 2>&1
  assert_eq "$?" 2 secret
  cmp "$P/open" "$state" || exit 1
  printf '\n' | on 2026-06-27 capture convention >/dev/null 2>&1
  assert_eq "$?" 2 empty
  cmp "$P/open" "$state" || exit 1
  printf '%s\n' 'use pnpm for every install' | on 2026-06-27 capture bogus >/dev/null 2>&1
  assert_eq "$?" 2 kind
  cmp "$P/open" "$state" || exit 1
  assert_no "$f"
  out=$(printf '%s\n' 'use pnpm for every install' | on 2026-06-27 capture convention) || exit 1
  assert_eq "$out" saved retry
  assert_closed_and_clean_restart
}

test_plain_where_ignores_open_tasks_and_other_arguments() {
  mk_home; proj app
  mem note project 'keep this project note' || exit 1
  on 2026-06-27 where > "$P/plain" || exit 1
  assert_no "$KAITO_HOME/closeout"
  start_task
  cp "$state" "$P/open" || exit 1
  on 2026-06-28 where > "$P/after" || exit 1
  cmp "$P/plain" "$P/after" && cmp "$P/open" "$state" || exit 1
  on 2026-06-28 where task extra > "$P/extra" || exit 1
  cmp "$P/plain" "$P/extra" && cmp "$P/open" "$state" || exit 1
  on 2026-06-28 where foo > "$P/foo" || exit 1
  cmp "$P/plain" "$P/foo" && cmp "$P/open" "$state" || exit 1
}

test_non_routed_commands_leave_state_untouched() {
  mk_home; proj app
  for phase in before after; do
    for cmd in dir changed; do
      case "$cmd" in
        dir) assert_eq "$(on 2026-06-28 dir)" "$M" dir ;;
        changed) assert_eq "$(KAITO_TODAY=2026-06-28 sh "$PROJECT" changed "$P")" new changed ;;
      esac
      if [ "$phase" = before ]; then
        assert_no "$KAITO_HOME/closeout"
      else
        diff -r "$P/state-before" "$KAITO_HOME/closeout" || exit 1
      fi
    done
    if [ "$phase" = before ]; then
      start_task
      cp -R "$KAITO_HOME/closeout" "$P/state-before" || exit 1
    fi
  done
}

test_where_cap_preserves_miss_and_priority_order() {
  mk_home; proj app
  mem set board 'trello b1 Main' || exit 1
  { i=0; while [ "$i" -lt 40 ]; do i=$((i + 1)); printf 's%s\tp%s\td\n' "$i" "$i"; done; } > "$P/skills" || exit 1
  mem local-skills < "$P/skills" || exit 1
  for i in 1 2 3 4 5 6 7 8 9 10; do on 2026-06-25 learn convention "red$i green$i blue$i stand alone" || exit 1; done
  on 2026-06-23 learn preference 'confirmed twice' &&
    on 2026-06-24 learn preference 'confirmed twice' &&
    on 2026-06-26 learn correction 'newest wins ties' &&
    on 2026-06-27 learn worked 'a project rule' && mem promote 'a project rule' &&
    mem note project 'a plain note about the project' || exit 1
  start_task
  on 2026-06-28 where > "$P/plain" || exit 1
  on 2026-06-28 where task > "$P/routed" || exit 1
  assert_eq "$(sed -n '4,7p' "$P/routed")" "$(miss_line 2026-06-27)
$BACKFILL
board: trello b1 Main
local_skills: 40; kaito-mem.sh where --skills lists them" first_lines
  assert_eq "$(grep -c '^local_skill:' "$P/routed")" 0 skills
  assert_eq "$(sed -n '8,10p' "$P/routed" | sed 's/ \[[FLR][0-9a-f]*\]$//')" 'rule: a project rule
learn: confirmed twice
learn: newest wins ties' priority
  assert_eq "$(grep -c '^learn:' "$P/routed")" 10 learnings
  assert_eq "$(tail -n 2 "$P/routed" | sed 's/ \[[FLR][0-9a-f]*\]$//')" '- a plain note about the project
more: 2 entries not shown; kaito-mem.sh show [--topic <t>] lists them' end
  sed '4,5d' "$P/routed" > "$P/without-warning" || exit 1
  cmp "$P/plain" "$P/without-warning" || exit 1
}

test_projects_keep_separate_state_including_spaces() {
  mk_home; proj 'my app'
  case "$s" in *" "*) ;; *) echo "slug has no space: $s"; exit 1 ;; esac
  start_task
  first_project=$P; first_state=$state
  proj other
  on 2026-06-28 where > "$P/plain" || exit 1
  on 2026-06-28 where task > "$P/routed" || exit 1
  cmp "$P/plain" "$P/routed" || exit 1
  assert_eq "$(cat "$state")" '2026-06-28 open' second_state
  assert_eq "$(cat "$first_state")" '2026-06-27 open' first_state
  P=$first_project
  out=$(on 2026-06-29 where task) || exit 1
  assert_eq "$(printf '%s\n' "$out" | sed -n '4p')" "$(miss_line 2026-06-27)" first_warning
  on 2026-06-29 closeout skipped >/dev/null || exit 1
  assert_eq "$(cat "$first_state")" '2026-06-27 missed
2026-06-29 closed' first_history
  assert_eq "$(cat "$state")" '2026-06-28 open' second_untouched
}

test_closeout_rejects_missing_and_unknown_words() {
  mk_home; proj app; start_task
  cp "$state" "$P/open" || exit 1
  for word in missing unknown; do
    set -- closeout
    [ "$word" = missing ] || set -- "$@" "$word"
    on 2026-06-27 "$@" >"$P/receipt" 2>"$P/error"
    assert_eq "$?" 2 "$word"
    cmp /dev/null "$P/receipt" || exit 1
    assert_eq "$(cat "$P/error")" 'usage: kaito-mem.sh closeout saved|nothing_to_save|skipped|status' usage
    cmp "$P/open" "$state" || exit 1
  done
}

test_closeout_leaves_memory_and_pending_migration_untouched() {
  mk_home; proj app
  git -C "$P" init -q && git -C "$P" remote add origin https://github.com/example/closeout.git || exit 1
  memory_slug=$(on 2026-06-27 slug) || exit 1
  [ "$memory_slug" != "$s" ] || exit 1
  state="$KAITO_HOME/closeout/$memory_slug"
  start_task
  mkdir -p "$M/projects" || exit 1
  printf '%s\n' 'rule: keep the path-keyed rule' > "$f" &&
    printf '%s\n' "- projects/$s.md $P" > "$M/MEMORY.md" &&
    printf '%s\n' "2026-06-26 $s correction" > "$M/learning.log" &&
    printf '%s\n' 'rule: keep the global rule' > "$M/global.md" &&
    cp -R "$M" "$P/memory-before" || exit 1
  out=$(on 2026-06-27 closeout nothing_to_save) || exit 1
  assert_eq "$out" "nothing_to_save
$(dest)" receipt
  assert_eq "$(cat "$state")" '2026-06-27 closed' closed
  diff -r "$P/memory-before" "$M" || exit 1
}

test_closeout_without_an_open_task_succeeds() {
  mk_home; proj app
  out=$(on 2026-06-27 closeout skipped) || exit 1
  assert_eq "$out" skipped receipt
  assert_no "$KAITO_HOME/closeout"
  assert_no "$M"
  start_task
  on 2026-06-28 closeout skipped >/dev/null || exit 1
  cp "$state" "$P/closed" || exit 1
  out=$(on 2026-06-29 closeout nothing_to_save) || exit 1
  assert_eq "$out" "nothing_to_save
$(dest)" receipt
  cmp "$P/closed" "$state" || exit 1
}

test_read_only_kaito_home_keeps_where_and_capture_working() {
  skip_on_win "chmod cannot make a folder read-only" && return 0
  [ "$(id -u)" != 0 ] || { echo "skip: root ignores read-only folders"; return 0; }
  mk_home; proj app
  mkdir -p "$KAITO_HOME" "$HOME/writable-memory" || exit 1
  printf '%s\n' '{"memory":{"path":"~/writable-memory"}}' > "$KAITO_HOME/config.json" || exit 1
  assert_eq "$(mem dir)" "$HOME/writable-memory" custom_memory
  chmod 555 "$KAITO_HOME" || exit 1
  on 2026-06-27 where >"$P/plain" 2>"$P/plain-error"; plain_rc=$?
  on 2026-06-27 where task >"$P/routed" 2>"$P/routed-error"; routed_rc=$?
  printf '%s\n' 'save outside kaito home' | on 2026-06-27 capture convention >"$P/receipt" 2>"$P/error"
  capture_rc=$?
  chmod 755 "$KAITO_HOME" || exit 1
  assert_eq "$plain_rc" 0 plain
  assert_eq "$routed_rc" 0 routed
  cmp "$P/plain" "$P/routed" && cmp "$P/plain-error" "$P/routed-error" &&
    cmp /dev/null "$P/routed-error" || exit 1
  assert_eq "$capture_rc" 0 capture
  assert_eq "$(cat "$P/receipt")" saved receipt
  cmp /dev/null "$P/error" || exit 1
  assert_eq "$(cat "$HOME/writable-memory/projects/$s.md")" 'learn: convention 1 2026-06-27 save outside kaito home' learning
  assert_no "$KAITO_HOME/closeout"
  assert_no "$M"
}

test_start_drops_state_older_than_28_days() {
  mk_home; proj app
  for day in 2026-05-30 2026-05-31 2026-06-01; do
    on "$day" where task >/dev/null && on "$day" closeout skipped >/dev/null || exit 1
  done
  assert_eq "$(cat "$state")" '2026-05-30 closed
2026-05-31 closed
2026-06-01 closed' before_pruning
  on 2026-06-28 where task >/dev/null || exit 1
  assert_eq "$(cat "$state")" '2026-05-31 closed
2026-06-01 closed
2026-06-28 open' retained
}

test_stats_preserves_correction_rows_without_closeout_state() {
  mk_home; proj app; a=$s
  on 2026-06-01 learn correction one && on 2026-06-08 learn correction two &&
    on 2026-06-09 learn correction two && on 2026-06-25 learn correction three &&
    on 2026-06-28 learn worked 'a successful check' && on 2026-05-01 learn correction 'too old' || exit 1
  proj other; b=$s
  use_pillars; on 2026-06-27 learn correction 'elsewhere the lesson holds in every project' global || exit 1
  assert_no "$KAITO_HOME/closeout"
  out=$(on 2026-06-28 stats) || exit 1
  assert_eq "$out" "corrections per week, oldest first; the last week ends 2026-06-28
$a: 1 2 0 1
$b: 0 0 0 1
$(stats_line 0 0)" complete_stats
}

test_stats_counts_only_recent_missed_and_closed_starts() {
  mk_home; proj app
  expected="corrections per week, oldest first; the last week ends 2026-06-28
$s: 0 0 0 0"
  on 2026-05-31 where task >/dev/null && on 2026-05-31 closeout skipped >/dev/null || exit 1
  out=$(on 2026-06-28 stats) || exit 1
  assert_eq "$out" "$expected
$(stats_line 0 0)" age_28_excluded
  on 2026-06-01 where task >/dev/null && on 2026-06-01 closeout skipped >/dev/null || exit 1
  out=$(on 2026-06-28 stats) || exit 1
  assert_eq "$out" "$expected
$(stats_line 0 1)" age_27_included
  on 2026-06-27 where task >/dev/null || exit 1
  out=$(on 2026-06-28 stats) || exit 1
  assert_eq "$out" "$expected
$(stats_line 0 1)" still_open
  on 2026-06-28 where task >/dev/null || exit 1
  out=$(on 2026-06-28 stats) || exit 1
  assert_eq "$out" "$expected
$(stats_line 1 2)" next_start_detected_miss
}

test_closeout_rejects_an_extra_argument() {
  mk_home; proj app; start_task
  out=$(mem closeout skipped extra 2>/dev/null) && exit 1
  assert_eq "$out" "" stdout
  assert_eq "$(cat "$state")" '2026-06-27 open' still_open
}

# The ledger: $state.task keeps the start time, the session and the ids where printed.
at() { t=$1; shift; (cd "$P" && KAITO_NOW=$t sh "$MEM" "$@"); }
# jget <field>: from the newest task in $state.task (one task per session since 1.8.0)
jget() { node -e 'const j = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")); const t = j.v === 2 ? Object.values(j.tasks).sort((a, b) => (b.seq || 0) - (a.seq || 0))[0] : j; const v = t[process.argv[2]]; console.log(Array.isArray(v) ? v.join(" ") : v)' "$state.task" "$1"; }
tag() { printf 's%s' "$(printf %s "$1" | { shasum 2>/dev/null || sha1sum; } | cut -c1-8)"; }  # a session's line tag
lesson_id() { mem show | sed -n "s/^\[\(L[0-9a-f]*\)\] .*: $1\$/\1/p"; }

test_ledger_records_loaded_ids_and_session() {
  mk_home; proj app
  on 2026-06-27 learn convention 'use pnpm for every install here' || exit 1
  id=$(lesson_id 'use pnpm for every install here'); [ -n "$id" ] || exit 1
  at 2026-06-27T10:00:00 where task --session s-1 >/dev/null || exit 1
  assert_eq "$(jget sid)" s-1 sid
  assert_eq "$(jget ids)" "$id" ids
  assert_eq "$(mem closeout status)" "open=yes
routed=yes
session=s-1
start=2026-06-27 10:00
loaded=$id
unvoted=$id
inbox=0" status
}

test_second_start_in_the_same_session_reuses_the_task() {
  mk_home; proj app
  at 2026-06-27T10:00:00 where task --session s-1 >/dev/null || exit 1
  out=$(at 2026-06-27T13:00:00 where task --session s-1) || exit 1
  if printf '%s\n' "$out" | grep -q '^closeout_missed:'; then exit 1; fi
  assert_eq "$(cat "$state")" "2026-06-27 $(tag s-1) open" one_task
}

test_second_start_within_the_window_reuses_the_task() {
  mk_home; proj app
  at 2026-06-27T10:00:00 where task --session s-1 >/dev/null || exit 1
  out=$(at 2026-06-27T10:14:00 where task) || exit 1  # a skill or subagent that ran where task again
  if printf '%s\n' "$out" | grep -q '^closeout_missed:'; then exit 1; fi
  assert_eq "$(cat "$state")" "2026-06-27 $(tag s-1) open" one_task
  assert_eq "$(jget sid)" s-1 session_kept
}

test_second_start_outside_the_window_or_session_misses() {
  mk_home; proj app
  at 2026-06-27T10:00:00 where task >/dev/null || exit 1
  out=$(at 2026-06-27T10:16:00 where task) || exit 1
  assert_eq "$(printf '%s\n' "$out" | grep '^closeout_missed:')" "$(miss_line 2026-06-27)" outside_window
  at 2026-06-27T10:17:00 where task --session s-1 >/dev/null || exit 1  # within the window, but this one had no session
  assert_eq "$(cat "$state")" '2026-06-27 missed
2026-06-27 open' reused_sessionless
  out=$(at 2026-06-27T10:18:00 where task --session s-2) || exit 1
  assert_eq "$(printf '%s\n' "$out" | grep -c '^closeout_missed:')" 0 other_session  # another session's task is not missed
  assert_eq "$(cat "$state")" "2026-06-27 missed
2026-06-27 open
2026-06-27 $(tag s-2) open" two_open
}

test_reuse_window_is_configurable() {
  mk_home; proj app
  mkdir -p "$KAITO_HOME" && printf '%s\n' '{"closeout":{"window_minutes":0}}' > "$KAITO_HOME/config.json" || exit 1
  at 2026-06-27T10:00:00 where task >/dev/null || exit 1
  out=$(at 2026-06-27T10:01:00 where task) || exit 1
  printf '%s\n' "$out" | grep -q '^closeout_missed:' || exit 1
}

test_hook_start_opens_a_session_not_a_routed_task() {
  mk_home; proj app
  at 2026-06-27T10:00:00 where task --hook --session s-1 >/dev/null || exit 1
  assert_no "$state"
  assert_eq "$(jget routed)" false not_routed
  out=$(at 2026-06-27T11:00:00 where task --hook --session s-2) || exit 1
  if printf '%s\n' "$out" | grep -q '^closeout_missed:'; then exit 1; fi
  at 2026-06-27T11:05:00 where --skill better-ui >/dev/null || exit 1
  assert_eq "$(cat "$state")" "2026-06-27 $(tag s-2) open" routed_by_skill
  assert_eq "$(jget sid)" s-2 session
  at 2026-06-27T11:06:00 where --path src/a.ts >/dev/null || exit 1
  assert_eq "$(cat "$state")" "2026-06-27 $(tag s-2) open" path_only_marks
}

test_pillars_load_routes_the_task_and_prints_scoped_lessons() {
  mk_home; proj app
  mem pillars init > /dev/null && mem pillars set founder Who 'Ira Das, illustrator in Kolkata' > /dev/null || exit 1
  printf '%s' 'cards in this repo keep one shadow only' | mem capture convention --scope skill:better-ui > /dev/null || exit 1
  mem where task --hook --session s-7 > /dev/null || exit 1
  assert_eq "$(jget routed)" false not_routed
  # any other load is the plain engine: nothing is routed
  mem pillars load --task 'a task about --skill better-ui' --session s-7 > /dev/null || exit 1
  assert_eq "$(jget routed)" false no_skill
  out=$(mem pillars load --skill better-ui --task 'polish the card' --session s-7) || { echo "$out"; exit 1; }
  assert_eq "$(jget routed)" true routed
  assert_eq "$(jget sid)" s-7 session
  # the pillars come first, then the lesson scoped to the skill, and it waits for a vote like any loaded lesson
  printf '%s\n' "$out" | grep -q 'Ira Das' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | tail -n 2 | sed -n 1p | grep -q '^loaded: founder#Who.* bytes=' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | tail -n 1 | grep -q '^learn: cards in this repo keep one shadow only \[L' || { echo "$out"; exit 1; }
  mem closeout status --session s-7 | grep -q '^unvoted=.*L' || { mem closeout status --session s-7; exit 1; }
  # no scoped lesson: the load alone; a refused load keeps its exit code
  assert_eq "$(mem pillars load --skill other-skill --session s-7 | tail -n 1 | cut -d: -f1)" loaded no_lessons
  mem pillars load --skill better-ui --budget none --session s-7 > /dev/null 2>&1; assert_eq "$?" 2 load_status
}

test_learn_and_note_close_the_task() {
  mk_home; proj app
  on 2026-06-27 learn convention 'a lesson with no task open' && on 2026-06-27 note project 'a note with no task open' || exit 1
  assert_no "$KAITO_HOME/closeout"
  start_task
  on 2026-06-27 learn convention 'the staging deploy uses pnpm' || exit 1
  assert_eq "$(cat "$state")" '2026-06-27 closed' learn_closed
  on 2026-06-28 where task >/dev/null || exit 1
  on 2026-06-28 note project 'the docs site builds with astro' || exit 1
  assert_eq "$(cat "$state")" '2026-06-27 closed
2026-06-28 closed' note_closed
}

test_closeout_lists_unvoted_lessons_and_vote_clears_them() {
  mk_home; proj app
  on 2026-06-27 learn convention 'use pnpm for every install here' &&
    on 2026-06-27 learn preference 'keep the route line short and plain' || exit 1
  a=$(lesson_id 'use pnpm for every install here'); b=$(lesson_id 'keep the route line short and plain')
  on 2026-06-27 where task >/dev/null || exit 1
  out=$(on 2026-06-27 closeout saved) || exit 1
  assert_eq "$(printf '%s\n' "$out" | sed -n 1p)" saved receipt
  printf '%s\n' "$out" | grep -q '^vote: ' || { echo "$out"; exit 1; }
  assert_eq "$(printf '%s\n' "$out" | sed -n 2,7p)" "$(dest)" destinations
  printf '%s\n' "$out" | grep -qxF "  [$a] use pnpm for every install here" &&
    printf '%s\n' "$out" | grep -qxF "  [$b] keep the route line short and plain" || { echo "$out"; exit 1; }
  assert_eq "$(mem vote "$a" +)" "voted $a help=1 harm=0" vote
  mem closeout status | grep -qx "unvoted=$b" || exit 1
  out=$(on 2026-06-27 closeout nothing_to_save) || exit 1
  if printf '%s\n' "$out" | grep -qF "[$a]"; then exit 1; fi
  printf '%s\n' "$out" | grep -qF "[$b]" || exit 1
  mem vote "$b" 0 >/dev/null || exit 1
  assert_eq "$(on 2026-06-27 closeout nothing_to_save)" "nothing_to_save
$(dest)" all_voted
}

test_old_date_only_state_still_works() {
  mk_home; proj app
  mkdir -p "$KAITO_HOME/closeout" && printf '%s\n' '2026-06-20 closed' '2026-06-26 open' > "$state" || exit 1
  out=$(at 2026-06-27T10:00:00 where task) || exit 1
  assert_eq "$(printf '%s\n' "$out" | grep '^closeout_missed:')" "$(miss_line 2026-06-26)" old_open_line
  assert_eq "$(cat "$state")" '2026-06-20 closed
2026-06-26 missed
2026-06-27 open' converted
  out=$(on 2026-06-27 closeout skipped) || exit 1
  assert_eq "$(tail -n 1 "$state")" '2026-06-27 closed' closed
  assert_eq "$(on 2026-06-27 stats | tail -n 1)" "$(stats_line 1 3)" stats
}

# S5: a vote is recorded in the ledger only after its memory write; a second vote in a task replaces the first
test_vote_counts_once_per_task_and_after_the_write() {
  mk_home; proj app
  on 2026-06-27 learn convention 'use pnpm for every install here' || exit 1
  id=$(lesson_id 'use pnpm for every install here'); [ -n "$id" ] || exit 1
  on 2026-06-27 where task >/dev/null || exit 1
  mv_shim "$HOME/fail"
  (PATH="$HOME/fail:$PATH"; KAITO_MV_FAIL_TO="*/projects/$s.md"; export PATH KAITO_MV_FAIL_TO; mem vote "$id" + >/dev/null 2>&1); assert_eq "$?" 1 failed_write
  mem closeout status | grep -qx "unvoted=$id" || { mem closeout status; exit 1; }
  assert_eq "$(mem vote "$id" +)" "voted $id help=1 harm=0" first
  assert_eq "$(mem vote "$id" +)" "voted $id help=1 harm=0" repeated
  assert_eq "$(mem vote "$id" -)" "voted $id help=0 harm=1" replaced
  mem closeout status | grep -qx 'unvoted=' || exit 1
  grep -q "use pnpm for every install here <!-- id=$id harm=1 -->" "$f" || { cat "$f"; exit 1; }
}
