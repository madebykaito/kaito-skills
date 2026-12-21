#!/bin/sh
# Telemetry, prompt capture and the review (kaito-telemetry.mjs) and their hook parts. Temp homes only, no network.
. "$(dirname "$0")/lib.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"
HOOK="$REPO/helpmekaito/scripts/kaito-hook.mjs"

setup() {
  mk_home
  unset CLAUDE_CONFIG_DIR CODEX_HOME XDG_DATA_HOME GEMINI_CLI_HOME KAITO_MEM_SH CLAUDECODE CLAUDE_CODE_ENTRYPOINT CODEX_THREAD_ID
  USERPROFILE=$HOME; export USERPROFILE
  P="$HOME/proj"; mkdir -p "$P" "$KAITO_HOME/telemetry"
  T="$KAITO_HOME/telemetry"
}
mem() { (cd "$P" && sh "$MEM" "$@"); }
at() { t=$1; shift; (cd "$P" && KAITO_NOW=$t sh "$MEM" "$@"); }
ev() { (cd "$P" && printf '%s' "$2" | node "$HOOK" "$1"); }
evat() { (cd "$P" && printf '%s' "$3" | KAITO_NOW=$1 node "$HOOK" "$2"); }
inp() { printf '{"session_id":"%s","cwd":"%s"%s}' "$1" "$P" "${2:-}"; }
# js <expr>: evaluate with r = the routes.jsonl lines parsed
js() { node -e 'const r = require("fs").readFileSync(process.argv[1], "utf8").trim().split("\n").map(JSON.parse); const v = eval(process.argv[2]); console.log(typeof v === "string" ? v : JSON.stringify(v))' "$T/routes.jsonl" "$1"; }
pillars_ev() { printf '{"t":"pillars","ts":"%s","sid":"%s","skill":"%s","sections":%s,"bytes":%s}\n' "$1" "$2" "$3" "$4" "$5" >> "$T/routes.jsonl"; }

test_route_pillars_and_end_join_into_one_row() {
  setup
  at 2026-12-10T10:00:00Z telemetry route --session s-1 --skill better-ui --chain better-motion --tier sonnet --plan 'polish the card' --parallel 2 --host web > /dev/null || exit 1
  pillars_ev 2026-12-10T10:00:05Z s-1 better-ui '["founder#Who","preferences#Writing"]' 4000
  pillars_ev 2026-12-10T10:00:06Z s-2 other '["voice#Never"]' 900
  out=$(at 2026-12-10T10:04:00Z telemetry end --session s-1 --outcome done --models 'sonnet=1200/300') || exit 1
  assert_eq "$out" 'end: session s-1 seq 1 done 240000ms tokens sonnet=1200/300' end
  assert_eq "$(js 'r[0].chain.join() + " " + r[0].parallel + " " + r[0].host + " " + r[0].plan')" 'better-motion 2 web polish the card' route
  assert_eq "$(js 'r[3].tokens.sonnet.in + "/" + r[3].est')" '1200/false' tokens
  out=$(at 2026-12-11T09:00:00Z telemetry show) || exit 1
  assert_eq "$(printf '%s\n' "$out" | grep -c 's-1 ')" 1 one_row
  printf '%s\n' "$out" | grep 's-1 ' | tr -s ' ' | grep -q 'better-ui+better-motion sonnet web done 0 240 sonnet 1200/300 2 sections 4000B$' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q 's-2' && { echo "$out"; exit 1; }
  assert_eq "$(at 2026-12-30T09:00:00Z telemetry show --days 7)" 'telemetry: no routed tasks in the last 7 days' window
}

test_outcome_retries_and_correction() {
  setup
  at 2026-12-10T10:00:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  at 2026-12-10T10:01:00Z telemetry end --session s-1 --outcome great 2>"$HOME/err"; assert_eq "$?" 2 bad_outcome
  grep -q 'done|partial|failed|abandoned' "$HOME/err" || exit 1
  at 2026-12-10T10:01:00Z telemetry end --session s-1 --outcome done --retries two 2>/dev/null; assert_eq "$?" 2 bad_retries
  at 2026-12-10T10:01:00Z telemetry route --session 'bad id' --skill qa --tier haiku 2>/dev/null; assert_eq "$?" 2 bad_session
  at 2026-12-10T10:02:00Z telemetry end --session s-1 --outcome failed --retries 2 --correction 'no, use pnpm; the token: abc123def456 is wrong' --models 'haiku=1/1' >/dev/null || exit 1
  assert_eq "$(js 'r[1].outcome + " " + r[1].retries')" 'failed 2' recorded
  assert_eq "$(js 'r[1].correction')" 'no, use pnpm; the token: [redacted] is wrong' correction
  n=$(js 'r.length')
  out=$(at 2026-12-10T10:03:00Z telemetry end --session s-1 --outcome done) || { echo "second end failed"; exit 1; }
  assert_eq "$out" 'end: session s-1 has no open route; nothing recorded' already_ended
  assert_eq "$(js 'r.length')" "$n" nothing_recorded
  # a session that never routed: a direct route is recorded and ended
  out=$(at 2026-12-10T10:01:00Z telemetry end --session s-9 --outcome done --models 'haiku=2/1') || { echo "unrouted end failed"; exit 1; }
  echo "$out" | grep -q '^route: session s-9 seq 1 skill helpmekaito tier session (direct)$' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^end: session s-9 seq 1 done' || { echo "$out"; exit 1; }
  assert_eq "$(js 'r.filter((e) => e.sid === "s-9").map((e) => e.t + (e.direct ? "!" : "")).join(",")')" 'route!,end' direct_route
  at 2026-12-10T10:05:00Z telemetry show | grep -q 'helpmekaito' || { at 2026-12-10T10:05:00Z telemetry show; exit 1; }
}

test_tokens_from_a_claude_log() {
  setup
  d="$HOME/.claude/projects/app"; mkdir -p "$d"
  line() { printf '{"type":"assistant","sessionId":"%s","requestId":"%s","timestamp":"%s","message":{"id":"%s","model":"%s","usage":{"input_tokens":%s,"output_tokens":%s,"cache_read_input_tokens":%s,"cache_creation_input_tokens":0}}}\n' "$@"; }
  {
    line sess-a r1 2026-12-10T10:01:00Z m1 claude-sonnet-5-5 100 40 1000
    line sess-a r2 2026-12-10T10:02:00Z m2 claude-haiku-5-5 20 5 0
    line sess-a r3 2026-12-10T09:00:00Z m3 claude-sonnet-5-5 999 999 0   # before the route
    line sess-b r4 2026-12-10T10:02:00Z m4 claude-sonnet-5-5 7777 7777 0 # another session
  } > "$d/log.jsonl"
  at 2026-12-10T10:00:00Z telemetry route --session sess-a --skill qa --tier sonnet --host claude > /dev/null || exit 1
  out=$(at 2026-12-10T10:05:00Z telemetry end --session sess-a --outcome done) || exit 1
  assert_eq "$out" 'end: session sess-a seq 1 done 300000ms tokens claude-sonnet-5-5=1100/40,claude-haiku-5-5=20/5' claude
  assert_eq "$(js 'r[1].est')" false not_estimated
  # A session the log does not name gets no tokens from other sessions in the same window.
  at 2026-12-10T10:00:30Z telemetry route --session sess-z --skill qa --tier sonnet --host claude > /dev/null || exit 1
  out=$(at 2026-12-10T10:05:00Z telemetry end --session sess-z --outcome done) || exit 1
  case "$out" in *7777*|*1100*) echo "  other sessions counted: $out"; exit 1 ;; esac
}

test_tokens_from_a_codex_log() {
  setup
  CODEX_HOME="$HOME/cx"; export CODEX_HOME
  s="$CODEX_HOME/sessions/2026/12/10"; mkdir -p "$s"
  tc() { printf '{"timestamp":"%s","type":"event_msg","payload":{"type":"token_count","info":{"total_token_usage":{"input_tokens":%s,"cached_input_tokens":0,"output_tokens":%s,"total_tokens":%s},"last_token_usage":{"input_tokens":%s,"cached_input_tokens":0,"output_tokens":%s,"total_tokens":%s}}}}\n' "$1" "$2" "$3" $(($2 + $3)) "$2" "$3" $(($2 + $3)); }
  {
    echo '{"timestamp":"2026-12-10T10:00:01Z","type":"session_meta","payload":{"id":"cx-1"}}'
    echo '{"timestamp":"2026-12-10T10:00:01Z","type":"turn_context","payload":{"model":"gpt-6.2-sol"}}'
    tc 2026-12-10T10:01:00Z 500 100
    tc 2026-12-10T10:03:00Z 1500 400
  } > "$s/rollout-1.jsonl"
  { echo '{"timestamp":"2026-12-10T10:00:01Z","type":"session_meta","payload":{"id":"cx-2"}}'
    echo '{"timestamp":"2026-12-10T10:00:01Z","type":"turn_context","payload":{"model":"gpt-6.2-sol"}}'
    tc 2026-12-10T10:02:00Z 9000 9000; } > "$s/rollout-2.jsonl"
  at 2026-12-10T10:00:00Z telemetry route --session cx-1 --skill review --tier sol --host codex > /dev/null || exit 1
  out=$(at 2026-12-10T10:04:00Z telemetry end --session cx-1 --outcome partial) || exit 1
  assert_eq "$out" 'end: session cx-1 seq 1 partial 240000ms tokens gpt-6.2-sol=1500/400' codex
}

test_estimate_when_the_host_log_cannot_be_read() {
  setup
  at 2026-12-10T10:00:00Z telemetry route --session cu-1 --skill better-ui --tier sonnet --host cursor > /dev/null || exit 1
  pillars_ev 2026-12-10T10:00:02Z cu-1 better-ui '["founder#Who"]' 4001
  out=$(at 2026-12-10T10:01:00Z telemetry end --session cu-1 --outcome done) || exit 1
  assert_eq "$out" 'end: session cu-1 seq 1 done 60000ms tokens sonnet=1001/0 (estimate)' estimate
  assert_eq "$(js 'r[2].est')" true est
  at 2026-12-11T09:00:00Z telemetry show | grep -q '~sonnet 1001/0 (est)' || exit 1
}

test_cursor_stop_counts_replace_the_estimate() {
  setup
  at 2026-12-10T10:00:00Z telemetry route --session cu-2 --skill qa --tier sonnet --host cursor > /dev/null || exit 1
  evat 2026-12-10T10:00:30Z stop '{"conversation_id":"cu-2","workspace_roots":["'"$P"'"],"model":"claude-sonnet-5-5","status":"completed","loop_count":0,"input_tokens":300,"output_tokens":20}' > /dev/null || exit 1
  evat 2026-12-10T10:00:40Z stop '{"conversation_id":"other","workspace_roots":["'"$P"'"],"model":"x","loop_count":0,"input_tokens":9,"output_tokens":9}' > /dev/null || exit 1
  out=$(at 2026-12-10T10:01:00Z telemetry end --session cu-2 --outcome done) || exit 1
  assert_eq "$out" 'end: session cu-2 seq 1 done 60000ms tokens claude-sonnet-5-5=300/20' cursor_turns
}

test_stop_and_session_end_mark_a_route_missed() {
  setup
  at 2026-12-10T10:00:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  evat 2026-12-10T10:02:00Z Stop "$(inp s-1 ',"stop_hook_active":false')" > /dev/null || exit 1
  assert_eq "$(js 'r.filter((e) => e.t === "end").map((e) => e.outcome + e.seq).join()')" missed1 stop
  evat 2026-12-10T10:03:00Z Stop "$(inp s-1)" > /dev/null || exit 1
  assert_eq "$(js 'r.filter((e) => e.t === "end").length')" 1 once
  at 2026-12-10T10:04:00Z telemetry end --session s-1 --outcome done --models 'haiku=1/1' > /dev/null || exit 1
  at 2026-12-10T10:05:00Z telemetry show | grep 's-1 ' | grep -q ' done ' || exit 1
  at 2026-12-10T10:06:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  at 2026-12-10T10:07:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  assert_eq "$(js 'r.filter((e) => e.t === "end" && e.seq === 2).map((e) => e.outcome).join()')" missed new_route_closes_old
  evat 2026-12-10T10:08:00Z SessionEnd "$(inp s-1 ',"reason":"other"')" || exit 1
  assert_eq "$(js 'r.filter((e) => e.t === "end" && e.seq === 3).map((e) => e.outcome).join()')" missed session_end
}

test_capture_is_off_by_default() {
  setup
  assert_eq "$(mem capture status | sed 's/ kept in .*//')" 'capture: off, 0 prompts' status
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"make the hero premium"')" || exit 1
  assert_no "$T/prompts.jsonl"
  printf '%s' 'use pnpm for every install in this repo' | mem capture convention > /dev/null || exit 1  # the lesson command is untouched
  mem show | grep -q 'use pnpm for every install in this repo' || exit 1
}

test_capture_on_redacts_secrets() {
  setup
  mem capture on | grep -q '^capture: on' || exit 1
  grep -q '"prompts": true' "$KAITO_HOME/config.json" || exit 1
  key="sk-""abcdefghijklmnop1234567"
  for p in "deploy with $key now" 'call it with Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123' \
    'here is the key -----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXk\n-----END OPENSSH PRIVATE KEY----- thanks' \
    'set password=hunter2secret in the env'; do
    ev UserPromptSubmit "$(inp s-1 ",\"prompt\":\"$p\"")" || exit 1
  done
  assert_eq "$(wc -l < "$T/prompts.jsonl" | tr -d ' ')" 4 lines
  for s in abcdefghijklmnop1234567 abcdefghijklmnopqrstuvwxyz0123 b3BlbnNzaC1rZXk hunter2secret; do
    ! grep -q "$s" "$T/prompts.jsonl" || { echo "kept: $s"; cat "$T/prompts.jsonl"; exit 1; }
  done
  assert_eq "$(grep -c '\[redacted\]' "$T/prompts.jsonl")" 4 redacted
  grep -q 'thanks' "$T/prompts.jsonl" || { echo "text after the key block was lost"; exit 1; }
  node -e 'for (const l of require("fs").readFileSync(process.argv[1], "utf8").trim().split("\n")) { const o = JSON.parse(l); if (o.sid !== "s-1" || o.host !== "claude" || !o.ts) process.exit(1); }' "$T/prompts.jsonl" || exit 1
  mem capture off > /dev/null && ev UserPromptSubmit "$(inp s-1 ',"prompt":"one more"')" || exit 1
  assert_eq "$(wc -l < "$T/prompts.jsonl" | tr -d ' ')" 4 off_again
}

test_captured_prompts_older_than_90_days_are_dropped() {
  setup
  mem capture on > /dev/null || exit 1
  printf '%s\n' '{"ts":"2026-08-01T10:00:00Z","sid":"a","host":"claude","slug":"","text":"old ask"}' \
    '{"ts":"2026-11-01T10:00:00Z","sid":"a","host":"claude","slug":"","text":"recent ask"}' > "$T/prompts.jsonl"
  evat 2026-12-10T10:00:00Z UserPromptSubmit "$(inp s-1 ',"prompt":"new ask"')" || exit 1
  assert_eq "$(sed 's/.*"text":"\([^"]*\)".*/\1/' "$T/prompts.jsonl" | tr '\n' ,)" 'recent ask,new ask,' pruned
}

test_review_due_after_seven_days() {
  setup
  assert_eq "$(at 2026-12-30T10:00:00Z review due)" '' no_log
  at 2026-12-10T10:00:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  assert_eq "$(at 2026-12-16T10:00:00Z review due)" '' six_days
  assert_eq "$(at 2026-12-17T10:00:00Z review due)" 'review: due' seven_days
  at 2026-12-17T10:00:00Z review run > /dev/null || exit 1
  assert_eq "$(at 2026-12-20T10:00:00Z review due)" '' after_review
  printf '{"telemetry":{"review_days":2}}\n' > "$KAITO_HOME/config.json"
  assert_eq "$(at 2026-12-20T10:00:00Z review due)" 'review: due' configured
}

test_review_run_findings() {
  setup
  h="$KAITO_HOME/memory/handoff"; mkdir -p "$h"
  printf '# The user\n\n## Who\n\nA maker.\n\n## Accounts\n\n## People\n' > "$h/founder.md"
  for i in 1 2; do
    at "2026-12-0${i}T10:00:00Z" telemetry route --session "s-$i" --skill better-ui --tier sonnet > /dev/null || exit 1
    pillars_ev "2026-12-0${i}T10:00:01Z" "s-$i" better-ui '["founder#Who","founder#People"]' 1200
    at "2026-12-0${i}T10:05:00Z" telemetry end --session "s-$i" --outcome done --retries "$((i - 1))" --correction 'No, use pnpm not npm.' --models 'sonnet=10/10' > /dev/null || exit 1
  done
  mem capture on > /dev/null || exit 1
  for p in 'please make the landing hero premium today' 'can you make the landing hero premium again' 'ship it' 'ship it'; do
    evat 2026-12-05T10:00:00Z UserPromptSubmit "$(inp s-3 ",\"prompt\":\"$p\"")" || exit 1
  done
  out=$(at 2026-12-08T10:00:00Z review run) || exit 1
  printf '%s\n' "$out" | sed -n 2p | grep -q '^Weighting: each event counts 0.5^(age in days / 14)' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -qx -- '- founder#Accounts' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -qx -- '- founder#People' && { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -A1 '^## Skills never chosen' | grep -q 'ab-testing' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -A1 '^## Skills never chosen' | grep -q 'better-ui' && { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^- "No, use pnpm not npm." seen 2 times' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q 'better-ui (sonnet): done, 1 retry' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^- "make the landing hero" in 2 prompts' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^- "ship it" 2 times' || { echo "$out"; exit 1; }
  # sections the session hook prints do not count as never loaded once a load ran --after-hook
  printf '# Preferences\n\n## Before acting\n\n## Tickets\n' > "$h/preferences.md"
  at 2026-12-08T10:00:00Z review run | grep -qx -- '- preferences#Before acting' || { echo 'not listed before'; exit 1; }
  printf '{"t":"pillars","ts":"2026-12-02T10:00:01Z","sid":"s-2","skill":"better-ui","sections":[],"bytes":0,"after_hook":true}\n' >> "$T/routes.jsonl"
  out=$(at 2026-12-08T10:00:00Z review run) || exit 1
  printf '%s\n' "$out" | grep -qx -- '- preferences#Before acting' && { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -qx -- '- preferences#Tickets' || { echo "$out"; exit 1; }
  # deterministic: the same inputs give the same brief
  rm -f "$T/review.json"
  assert_eq "$(at 2026-12-08T10:00:00Z review run)" "$out" deterministic
}

# fake_mem <exit code of pillars status>: a kaito-mem.sh stand-in that logs its arguments
fake_mem() {
  printf '#!/bin/sh\nprintf "%%s|" "$@" >> "%s/mem.log"; echo >> "%s/mem.log"\n[ "$1 $2" = "pillars status" ] && exit %s\nexit 0\n' "$HOME" "$HOME" "$1" > "$HOME/fakemem.sh"
  KAITO_MEM_SH="$HOME/fakemem.sh"; export KAITO_MEM_SH
}

test_review_propose_list_show_apply_reject() {
  setup
  repo_state() { (cd "$REPO" && git status --porcelain && git diff | cksum); }
  repo0=$(repo_state)  # the checkout may hold uncommitted work: compare, do not require a clean tree
  cat > "$HOME/p.json" <<'EOF'
[{"kind":"pillar","target":"preferences","section":"Writing","new":"Keep replies to three lines.","evidence":"corrected 3 times"},
 {"kind":"routing","target":"landing page","new":"landing-page","evidence":"chosen by hand twice"},
 {"kind":"skill","target":"better-ui","section":"tier","new":"haiku","evidence":"done on haiku 5 times"},
 {"kind":"pillar","target":"voice","old":"Uses exclamation marks.","evidence":"never seen"},
 {"kind":"bogus","target":"x","new":"y"},
 {"kind":"rule","new":"the api_key: abc123 goes here"}]
EOF
  out=$(at 2026-12-10T10:00:00Z review propose --file "$HOME/p.json" 2>"$HOME/err"); assert_eq "$?" 1 bad_rows
  assert_eq "$(grep -c skipped "$HOME/err")" 2 two_skipped
  assert_eq "$(printf '%s\n' "$out" | wc -l | tr -d ' ')" 4 four_stored
  assert_eq "$(at 2026-12-10T10:00:00Z review propose --file "$HOME/p.json" 2>/dev/null | grep -c ' exists$')" 4 idempotent
  assert_eq "$(mem review list | wc -l | tr -d ' ')" 4 list
  pp=$(mem review list | grep ' pillar preferences' | cut -d' ' -f1)
  pr=$(mem review list | grep ' routing ' | cut -d' ' -f1)
  ps=$(mem review list | grep ' skill ' | cut -d' ' -f1)
  pv=$(mem review list | grep ' pillar voice' | cut -d' ' -f1)
  mem review show "$pp" | grep -q '"status": "open"' || exit 1
  # unknown ids change nothing
  cp -R "$T/proposals" "$HOME/before"
  mem review apply P00000000 2>/dev/null; assert_eq "$?" 1 unknown_apply
  mem review reject nonsense 2>/dev/null; assert_eq "$?" 1 unknown_reject
  diff -r "$HOME/before" "$T/proposals" || exit 1
  assert_no "$KAITO_HOME/config.json"
  # a pillar proposal with no pillars command: a clear message, nothing applied
  fake_mem 2
  mem review apply "$pp" 2>"$HOME/err"; assert_eq "$?" 3 no_pillars
  grep -q 'pillars is not available' "$HOME/err" || exit 1
  mem review show "$pp" | grep -q '"status": "open"' || exit 1
  # with it: pillars set and pillars rm, as the contract writes them
  rm -f "$HOME/mem.log"; fake_mem 0
  mem review apply "$pp" > /dev/null && mem review apply "$pv" > /dev/null || exit 1
  assert_eq "$(sed -n 2p "$HOME/mem.log")" 'pillars|set|preferences|Writing|Keep replies to three lines.|' set
  assert_eq "$(sed -n 4p "$HOME/mem.log")" 'pillars|rm|voice|Uses exclamation marks.|' rm
  mem review apply "$pp" 2>/dev/null; assert_eq "$?" 1 twice
  # routing and skill proposals go to the user's config only
  printf '{"model":"keep"}\n' > "$KAITO_HOME/config.json"
  mem review apply "$pr" > /dev/null || exit 1
  node -e 'const c = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")); process.exit(c.model === "keep" && c.routing["landing page"] === "landing-page" ? 0 : 1)' "$KAITO_HOME/config.json" || { cat "$KAITO_HOME/config.json"; exit 1; }
  cp "$KAITO_HOME/config.json" "$HOME/config.before"
  assert_eq "$(mem review reject "$ps")" "rejected $ps" reject
  cmp "$KAITO_HOME/config.json" "$HOME/config.before" || exit 1
  assert_eq "$(mem review list)" 'review: no open proposals' none_open
  assert_eq "$(mem review list --all | cut -d' ' -f2 | sort | tr '\n' ,)" 'applied,applied,applied,rejected,' all
  assert_eq "$(repo_state)" "$repo0" 'the repo is untouched'
}

test_hook_session_start_order_and_quiet_when_current() {
  setup
  rmdir "$T"
  if mem pillars status > /dev/null 2>&1; then mem pillars init > /dev/null 2>&1 || exit 1; fi  # once module A is in
  out=$(evat 2026-12-10T10:00:00Z SessionStart "$(inp s-1)") || exit 1
  printf '%s\n' "$out" | sed -n 1p | grep -q '^kaito memory (helpmekaito hook; where task is done; add --session s-1 to kaito-mem.sh calls):$' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^pillars:\|^review:' && { echo "$out"; exit 1; }
  # a shell that answers pillars status: its line comes first, the review line last
  mkdir -p "$T" && at 2026-12-01T10:00:00Z telemetry route --session s-0 --skill qa --tier haiku > /dev/null || exit 1
  printf '#!/bin/sh\ncase "$2 $3" in "pillars status") echo "pillars: missing=voice"; exit 0 ;; esac\nexec /bin/sh "$@"\n' > "$HOME/sh2"; chmod +x "$HOME/sh2"
  printf '{"shell":"%s"}\n' "$HOME/sh2" > "$KAITO_HOME/config.json"
  out=$(evat 2026-12-10T10:00:00Z SessionStart "$(inp s-2)") || exit 1
  assert_eq "$(printf '%s\n' "$out" | sed -n 1p)" 'pillars: missing=voice' first
  printf '%s\n' "$out" | sed -n 2p | grep -q '^kaito memory' || { echo "$out"; exit 1; }
  assert_eq "$(printf '%s\n' "$out" | tail -n 1)" 'review: due' last
}

test_hook_quiet_in_a_subagent_and_when_off() {
  setup
  mem capture on > /dev/null || exit 1
  at 2026-12-01T10:00:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  for e in SessionStart UserPromptSubmit Stop SessionEnd; do
    out=$(evat 2026-12-10T10:00:00Z "$e" "$(inp s-1 ',"agent_id":"a-1","prompt":"no, use pnpm"')") || exit 1
    assert_eq "$out" '' "subagent $e"
  done
  assert_no "$T/prompts.jsonl"
  node -e 'const f = process.argv[1], c = JSON.parse(require("fs").readFileSync(f, "utf8")); c.hooks = false; require("fs").writeFileSync(f, JSON.stringify(c))' "$KAITO_HOME/config.json" || exit 1
  for e in SessionStart UserPromptSubmit Stop SessionEnd sessionStart beforeSubmitPrompt stop; do
    out=$(evat 2026-12-10T10:00:00Z "$e" "$(inp s-1 ',"prompt":"no, use pnpm"')") || exit 1
    assert_eq "$out" '' "off $e"
  done
  assert_no "$T/prompts.jsonl"
  assert_eq "$(js 'r.length')" 1 no_missed_event
}

test_cursor_install_and_uninstall_touch_only_kaito() {
  setup
  f="$HOME/.cursor/hooks.json"; mkdir -p "$HOME/.cursor"
  cat > "$f" <<'EOF'
{"version":1,"hooks":{"stop":[{"command":"/bin/sh -c 'echo {}'","timeout":10}],"preToolUse":[{"command":"echo pre","timeout":10}]}}
EOF
  cp "$f" "$HOME/orig.json"
  assert_eq "$(node "$HOOK" install "$f" cursor /opt/k/kaito-hook.mjs)" installed install
  assert_eq "$(node "$HOOK" install "$f" cursor /opt/k/kaito-hook.mjs)" unchanged again
  node -e '
    const d = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
    const ok = d.version === 1 && d.hooks.stop.length === 2 && d.hooks.stop[0].command === "/bin/sh -c '"'"'echo {}'"'"'"
      && d.hooks.preToolUse.length === 1
      && ["sessionStart", "beforeSubmitPrompt", "stop", "sessionEnd"].every((e) => d.hooks[e].filter((h) => h.command === "node \"/opt/k/kaito-hook.mjs\" " + e).length === 1);
    process.exit(ok ? 0 : 1)' "$f" || { cat "$f"; exit 1; }
  assert_eq "$(node "$HOOK" uninstall "$f" cursor)" removed uninstall
  assert_eq "$(node -e 'console.log(JSON.stringify(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"))))' "$f")" \
    "$(node -e 'console.log(JSON.stringify(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"))))' "$HOME/orig.json")" restored
  assert_eq "$(node "$HOOK" install "$HOME/new.json" cursor /opt/k/kaito-hook.mjs)" installed new_file
  node "$HOOK" install "$f" claude2 2>/dev/null; assert_eq "$?" 1 bad_host
}

test_cursor_events_use_cursor_shapes() {
  setup
  mem pillars init > /dev/null || exit 1  # current pillars: the context starts with the memory block
  printf '%s' 'use pnpm for every install here' | mem capture convention > /dev/null || exit 1
  out=$(ev sessionStart '{"conversation_id":"cu-1","workspace_roots":["'"$P"'"],"hook_event_name":"sessionStart"}') || exit 1
  printf '%s' "$out" | node -e 'const o = JSON.parse(require("fs").readFileSync(0, "utf8")); process.exit(/^kaito comes first/.test(o.additional_context) && /\nkaito memory/.test(o.additional_context) && /use pnpm/.test(o.additional_context) ? 0 : 1)' || { echo "$out"; exit 1; }
  ev beforeSubmitPrompt '{"conversation_id":"cu-1","workspace_roots":["'"$P"'"],"prompt":"no, use yarn"}' || exit 1
  mem inbox list | grep -q 'no, use yarn' || exit 1
  mem where task --session cu-1 > /dev/null || exit 1
  out=$(ev stop '{"conversation_id":"cu-1","workspace_roots":["'"$P"'"],"status":"completed","loop_count":0}') || exit 1
  printf '%s' "$out" | node -e 'const o = JSON.parse(require("fs").readFileSync(0, "utf8")); process.exit(/closeout saved/.test(o.followup_message) && /telemetry end/.test(o.followup_message) ? 0 : 1)' || { echo "$out"; exit 1; }
  assert_eq "$(ev stop '{"conversation_id":"cu-1","workspace_roots":["'"$P"'"],"status":"completed","loop_count":1}')" '' loop
}

# pillars load --skill records the route too, and strips the route options before the pillar engine sees them.
test_pillars_load_records_the_route() {
  setup
  mem pillars init > /dev/null || exit 1
  out=$(mem pillars load --skill cold-email --task "cold email" --session s-9 --tier sonnet --plan "one part") || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^loaded:' || { echo "$out"; exit 1; }
  assert_eq "$(js 'r.filter((e) => e.t === "route").map((e) => e.skill + " " + e.tier + " " + e.plan).join()')" 'cold-email sonnet one part' route
  assert_eq "$(js 'r.filter((e) => e.t === "pillars").length')" 1 pillars
}

# Harness notices are not prompts the user typed and are never captured.
test_capture_skips_harness_notices() {
  setup
  mem capture on > /dev/null || exit 1
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"<task-notification> <task-id>x</task-id>"')" || exit 1
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"[SYSTEM NOTIFICATION - NOT USER INPUT] done"')" || exit 1
  assert_no "$T/prompts.jsonl"
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"make the hero premium"')" || exit 1
  assert_eq "$(wc -l < "$T/prompts.jsonl" | tr -d ' ')" 1 typed
}

# A run started from inside a Claude Code shell still reports its own host.
test_host_prefers_cursor_and_codex_over_inherited_claude() {
  setup
  (cd "$P" && CLAUDECODE=1 CURSOR_AGENT=1 sh "$MEM" telemetry route --session s-c --skill demo --tier auto > /dev/null) || exit 1
  (cd "$P" && CLAUDECODE=1 CODEX_THREAD_ID=t sh "$MEM" telemetry route --session s-x --skill demo --tier auto > /dev/null) || exit 1
  assert_eq "$(js 'r.filter((e) => e.t === "route").map((e) => e.host).join()')" 'cursor,codex' hosts
}

# a seq stays unique when the session's last route is older than the lookback
test_route_seq_looks_past_the_tail() {
  setup
  at 2026-12-10T10:00:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  node -e 'const l = JSON.stringify({t: "pillars", ts: "2026-12-10T10:00:01Z", sid: "s-2", pad: "x".repeat(1000)}) + "\n";
    require("fs").appendFileSync(process.argv[1], l.repeat(400))' "$T/routes.jsonl" || exit 1
  at 2026-12-10T11:00:00Z telemetry route --session s-1 --skill qa --tier haiku > /dev/null || exit 1
  assert_eq "$(js 'r.filter((e) => e.t === "route").map((e) => e.seq).join()')" '1,2' seq
}

# a quoted credential key with a quoted value is redacted in captured prompts too
test_capture_redacts_quoted_json_credentials() {
  setup
  mem capture on > /dev/null || exit 1
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"config is {\"password\": \"hunter2xyz\"} ok"')" || exit 1
  ! grep -q hunter2xyz "$T/prompts.jsonl" || { cat "$T/prompts.jsonl"; exit 1; }
  grep -q 'ok' "$T/prompts.jsonl" || exit 1
}
