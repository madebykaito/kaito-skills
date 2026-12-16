#!/bin/sh
# The learning-loop hooks (kaito-hook.mjs), the correction detector and inbox (kaito-ledger.mjs). Temp homes only.
. "$(dirname "$0")/lib.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"
HOOK="$REPO/helpmekaito/scripts/kaito-hook.mjs"
LEDGER="$REPO/helpmekaito/scripts/kaito-ledger.mjs"
CG="$REPO/helpmekaito/scripts/kaito-codegraph.sh"

proj() {
  P="$(mktemp -d)/$1"; mkdir -p "$P" && P=$(cd "$P" && pwd -P) || exit 1
  state="$KAITO_HOME/closeout/$(sh "$CG" slug "$P")"
}
mem() { (cd "$P" && sh "$MEM" "$@"); }
# ev <event> <json>: run one hook event with that input, in the project folder
ev() { (cd "$P" && printf '%s' "$2" | node "$HOOK" "$1"); }
inp() { printf '{"session_id":"%s","cwd":"%s"%s}' "$1" "$P" "${2:-}"; }
detect() { node --input-type=module -e "import { detect } from '$LEDGER'; process.stdout.write(detect(process.argv[1]))" "$1"; }

test_detector_finds_corrections() {
  for p in 'no, use pnpm here' "don't add comments to every line" 'stop adding emoji to the commits' \
    'I said tabs, not spaces' 'you forgot the tests' 'wrong file again' 'not npm, use pnpm' 'use pnpm, not npm' \
    'That is fine. But it is wrong again: the header moved.' "that's wrong, the route was better-ui"; do
    [ -n "$(detect "$p")" ] || { echo "missed: $p"; exit 1; }
  done
}

test_detector_ignores_plain_requests() {
  for p in 'Write a function to calculate the factorial' 'run the tests again' 'stop the dev server' \
    'no worries, take your time' 'Is there no way to make this faster?' 'make the hero look premium' \
    '/helpmekaito better-ui polish the card' '<task-notification>you forgot nothing</task-notification>' ''; do
    [ -z "$(detect "$p")" ] || { echo "false positive: $p"; exit 1; }
  done
}

test_detector_excerpt_is_short_and_secret_free() {
  long="no, $(printf 'use the shared helper %.0s' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15)"
  x=$(detect "$long")
  [ "${#x}" -le 200 ] && [ "${#x}" -gt 100 ] || { echo "length ${#x}"; exit 1; }
  x=$(detect 'no, the token: abc123secretvalue goes in the env, and sk-''abcdefghijklmnop1234 is the key')
  case "$x" in *abc123secretvalue*|*sk-''abcdef*) echo "secret kept: $x"; exit 1 ;; esac
  case "$x" in *'[secret]'*) ;; *) echo "not redacted: $x"; exit 1 ;; esac
  x=$(detect "no, it must be $(printf 'a1%.0s' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20) here")
  case "$x" in *a1a1a1*) echo "long token kept: $x"; exit 1 ;; esac
}

test_inbox_add_list_drop_clear_and_lesson_overlap() {
  mk_home; proj app
  mem learn convention 'use pnpm for every install here, never npm' || exit 1
  id=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\].*/\1/p')
  assert_eq "$(printf '%s' 'Write the factorial function' | mem inbox add)" 'nothing to add' plain
  assert_no "$state.inbox"
  assert_eq "$(printf '%s' 'no, use pnpm for every install here' | KAITO_TODAY=2026-06-27 mem inbox add)" added first
  assert_eq "$(printf '%s' "you forgot to update the changelog" | KAITO_TODAY=2026-06-27 mem inbox add)" added second
  assert_eq "$(printf '%s' 'no, use pnpm for every install here' | mem inbox add)" 'nothing to add' duplicate
  assert_eq "$(mem inbox list)" "  1. 2026-06-27 no, use pnpm for every install here [matches $id: vote it - if the user corrected it]
  2. 2026-06-27 you forgot to update the changelog" list
  mem closeout status | grep -qx 'inbox=2' || exit 1
  assert_eq "$(mem inbox drop 1)" 'dropped 1' drop
  assert_eq "$(mem inbox list)" '  1. 2026-06-27 you forgot to update the changelog' after_drop
  mem inbox drop 5 2>/dev/null; assert_eq "$?" 2 bad_drop
  assert_eq "$(mem inbox clear)" cleared clear
  assert_eq "$(mem inbox list)" 'inbox: empty' empty
  assert_no "$state.inbox"
}

test_closeout_shows_the_inbox() {
  mk_home; proj app
  mem where task >/dev/null || exit 1
  printf '%s' 'I said tabs, not spaces' | mem inbox add >/dev/null || exit 1
  out=$(mem closeout nothing_to_save) || exit 1
  assert_eq "$(printf '%s\n' "$out" | sed -n 1p)" nothing_to_save receipt
  printf '%s\n' "$out" | grep -q '^inbox: 1 possible correction' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^  1\. .* I said tabs, not spaces$' || { echo "$out"; exit 1; }
}

test_session_start_prints_where_and_opens_the_session() {
  mk_home; proj app
  mem learn convention 'use pnpm for every install here, never npm' || exit 1
  # a home with no pillars yet: the pillars line comes first, then the memory block
  assert_eq "$(ev SessionStart "$(inp s-0)" | sed -n 1p)" 'pillars: new' no_pillars_yet
  mem pillars init > /dev/null || exit 1
  out=$(ev SessionStart "$(inp s-1 ',"source":"startup"')") || exit 1
  printf '%s\n' "$out" | sed -n 1p | grep -q '^kaito memory (helpmekaito' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^learn: use pnpm for every install here, never npm \[L' || { echo "$out"; exit 1; }
  assert_eq "$(mem closeout status | sed -n 1,3p)" 'open=yes
routed=no
session=s-1' status
  grep -q '"s-1"' "$KAITO_HOME/closeout/sessions.json" || exit 1
}

# rules: fill the core of the preferences pillar
rules() {
  mem pillars init > /dev/null && mem pillars set preferences 'Before acting' 'State the plan first.' > /dev/null \
    && mem pillars set preferences Writing 'Short sentences.' > /dev/null || exit 1
}

test_session_start_prints_the_user_rules_after_the_where_block() {
  mk_home; proj app
  mem pillars init > /dev/null || exit 1
  out=$(ev SessionStart "$(inp s-0)") || exit 1  # blank templates: nothing extra
  printf '%s\n' "$out" | grep -q '^user rules\|^# Preferences\|^## ' && { echo "$out"; exit 1; }
  rules
  for src in startup resume clear compact; do
    out=$(ev SessionStart "$(inp s-1 ",\"source\":\"$src\"")") || exit 1
    w=$(printf '%s\n' "$out" | grep -n '^slug=' | cut -d: -f1); r=$(printf '%s\n' "$out" | grep -n '^user rules (' | cut -d: -f1)
    [ -n "$w" ] && [ -n "$r" ] && [ "$w" -lt "$r" ] || { echo "$src"; echo "$out"; exit 1; }
    assert_eq "$(printf '%s\n' "$out" | sed "1,${r}d")" '# Preferences

## Before acting
- State the plan first.' "$src block"
  done
  assert_no "$KAITO_HOME/telemetry"
  ev sessionStart '{"conversation_id":"cu-1","workspace_roots":["'"$P"'"]}' | grep -q 'user rules (.*State the plan first' || { echo 'cursor'; exit 1; }
  ev PreCompact "$(inp s-1)" | grep -q 'user rules' && { echo 'PreCompact changed'; exit 1; }
  assert_eq "$(ev SessionStart "$(inp s-1 ',"agent_id":"a-1"')")" '' subagent
  printf '%s\n' '{"hooks":false}' > "$KAITO_HOME/config.json"
  assert_eq "$(ev SessionStart "$(inp s-1)")" '' off
}

# measure-route models the rules block: its label constant must match what the hook prints.
test_measure_route_label_matches_the_hook() {
  want=$(sed -n 's/.*HOOK_RULES_LABEL = \([0-9]*\);.*/\1/p' "$REPO/tools/measure-route.mjs")
  got=$(node -e 'const l = /RULES_LABEL = "(.*)";/.exec(require("fs").readFileSync(process.argv[1], "utf8"))[1]; console.log(Buffer.byteLength(l) + 2)' "$HOOK")
  assert_eq "$want" "$got" label
}

test_stop_blocks_once_per_session_for_a_routed_task() {
  mk_home; proj app
  ev SessionStart "$(inp s-1)" >/dev/null || exit 1
  assert_eq "$(ev Stop "$(inp s-1 ',"stop_hook_active":false')")" '' not_routed
  mem where --skill better-ui >/dev/null || exit 1
  assert_eq "$(ev Stop "$(inp s-1 ',"stop_hook_active":true')")" '' already_continued
  assert_eq "$(ev Stop "$(inp s-2 ',"stop_hook_active":false')")" '' other_session
  out=$(ev Stop "$(inp s-1 ',"stop_hook_active":false')") || exit 1
  printf '%s' "$out" | node -e 'const o = JSON.parse(require("fs").readFileSync(0, "utf8")); if (o.decision !== "block" || !/closeout saved/.test(o.reason)) process.exit(1)' || { echo "$out"; exit 1; }
  assert_eq "$(ev Stop "$(inp s-1 ',"stop_hook_active":false')")" '' only_once
}

test_stop_does_nothing_after_closeout_or_without_a_session() {
  mk_home; proj app
  ev SessionStart "$(inp s-1)" >/dev/null || exit 1
  mem where --skill better-ui >/dev/null && mem closeout nothing_to_save >/dev/null || exit 1
  assert_eq "$(ev Stop "$(inp s-1)")" '' closed
  assert_eq "$(ev Stop "$(inp unknown)")" '' unknown_session
  assert_eq "$(ev Stop '{}')" '' no_input
}

test_prompt_hook_fills_the_inbox() {
  mk_home; proj app
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"no, use pnpm"')" || exit 1
  assert_eq "$(mem inbox list | sed 's/^  1\. [0-9-]* //')" 'no, use pnpm' without_session
  mem inbox clear >/dev/null || exit 1
  ev SessionStart "$(inp s-1)" >/dev/null || exit 1
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"stop adding emoji to the commit messages"')" || exit 1
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"looks good, ship it"')" || exit 1
  assert_eq "$(mem inbox list | sed 's/^  1\. [0-9-]* //')" 'stop adding emoji to the commit messages' with_session
}

test_precompact_and_session_end() {
  mk_home; proj app
  mem learn convention 'use pnpm for every install here, never npm' || exit 1
  ev SessionStart "$(inp s-1)" >/dev/null || exit 1
  id=$(mem show | sed -n 's/^\[\(L[0-9a-f]*\)\].*/\1/p')
  out=$(ev PreCompact "$(inp s-1 ',"trigger":"auto"')") || exit 1
  printf '%s\n' "$out" | grep -q "($id)" || { echo "$out"; exit 1; }
  ev SessionEnd "$(inp s-1 ',"reason":"other"')" || exit 1
  grep -q '"ended"' "$state.task" || exit 1
}

test_pretooluse_asks_before_stale_targets() {
  mk_home; proj app
  t='mcp__claude_ai_Google_Sheets__update_values'
  out=$(ev PreToolUse "$(inp s-1 ",\"tool_name\":\"$t\",\"tool_input\":{\"spreadsheetTitle\":\"Copy of Lumen Calendar\"}")") || exit 1
  echo "$out" | grep -q '"permissionDecision":"ask"' || { echo "copy: $out"; exit 1; }
  out=$(ev PreToolUse "$(inp s-1 ",\"tool_name\":\"$t\",\"tool_input\":{\"spreadsheetTitle\":\"Lumen Calendar Main\"}")") || exit 1
  assert_eq "$out" '' fresh
  mem note project 'the calendar sheet is Lumen Calendar Main' --topic calendar || exit 1
  mem note project 'the calendar sheet is Lumen Calendar Q4' --topic calendar || exit 1
  out=$(ev PreToolUse "$(inp s-1 ",\"tool_name\":\"$t\",\"tool_input\":{\"spreadsheetTitle\":\"Lumen Calendar Main\"}")") || exit 1
  echo "$out" | grep -q 'superseded' || { echo "superseded: $out"; exit 1; }
  out=$(ev PreToolUse "$(inp s-1 ",\"tool_name\":\"Bash\",\"tool_input\":{\"title\":\"old notes\"}")") || exit 1
  assert_eq "$out" '' not_mcp
}

test_cursor_session_start_carries_precedence() {
  mk_home; proj app
  out=$(ev sessionStart "$(printf '{"session_id":"c-1","workspace_roots":["%s"]}' "$P")") || exit 1
  echo "$out" | grep -q 'kaito comes first' || { echo "$out"; exit 1; }
}

# Grok Build: camelCase input, "grok" after the event. The Claude and Cursor copies Grok also runs stay silent.
ginp() { printf '{"sessionId":"%s","cwd":"%s","workspaceRoot":"%s","hook_event_name":"%s"%s}' "$1" "$P" "$P" "$2" "${3:-}"; }
gev() { (cd "$P" && printf '%s' "$2" | GROK_SESSION_ID=g-1 GROK_HOOK_EVENT=x node "$HOOK" "$1" grok); }
test_grok_hooks() {
  mk_home; proj app
  out=$(gev SessionStart "$(ginp g-1 SessionStart)") || exit 1
  assert_eq "$out" '' grok_session_start_prints_nothing
  node -e 'const s = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")); process.exit(s["g-1"] && s["g-1"].co ? 0 : 1)' "$KAITO_HOME/closeout/sessions.json" || { echo "session not bound"; exit 1; }
  mem pillars load --skill qa --task 'check the page' --session g-1 --tier haiku > /dev/null 2>&1 || mem telemetry route --session g-1 --skill qa --tier haiku > /dev/null || exit 1
  node --input-type=module -e "import { Ledger, sessionCo } from '$LEDGER'; const K = process.env.KAITO_HOME; new Ledger(sessionCo(K, 'g-1'), { config: K + '/config.json', khome: K }).route('qa', 'g-1');" || exit 1
  # a compat copy (no grok word) under Grok does nothing, and does not use up the gate
  out=$(cd "$P" && printf '%s' "$(ginp g-1 Stop)" | GROK_SESSION_ID=g-1 node "$HOOK" Stop) || exit 1
  assert_eq "$out" '' compat_copy_silent
  out=$(gev Stop "$(ginp g-1 Stop ',"reason":"session_end"')") || exit 1
  assert_eq "$out" '' session_end_stop_skipped
  out=$(gev Stop "$(ginp g-1 Stop ',"stopHookActive":true')") || exit 1
  assert_eq "$out" '' stop_hook_active
  out=$(gev Stop "$(ginp g-1 Stop ',"reason":"end_turn"')") || exit 1
  printf '%s' "$out" | node -e 'const o = JSON.parse(require("fs").readFileSync(0, "utf8")); process.exit(o.decision === "block" && /--session g-1/.test(o.reason) ? 0 : 1)' || { echo "stop: $out"; exit 1; }
  out=$(gev Stop "$(ginp g-1 Stop ',"subagentType":"explore"')") || exit 1
  assert_eq "$out" '' subagent
}

test_grok_install_and_uninstall() {
  mk_home
  f="$HOME/.grok/hooks/kaito.json"
  assert_eq "$(node "$HOOK" install "$f" grok /x/kaito-hook.mjs)" installed install
  assert_eq "$(node "$HOOK" install "$f" grok /x/kaito-hook.mjs)" unchanged again
  node -e 'const h = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).hooks; const ev = Object.keys(h).sort().join(","); const ok = ev === "SessionEnd,SessionStart,Stop,UserPromptSubmit" && Object.values(h).every((g) => g.length === 1 && / grok$/.test(g[0].hooks[0].command) && g[0].hooks[0].timeout > 0); process.exit(ok ? 0 : 1)' "$f" || { cat "$f"; exit 1; }
  assert_eq "$(node "$HOOK" uninstall "$f" grok)" removed uninstall
  grep -q 'kaito-hook' "$f" && { cat "$f"; exit 1; }
  return 0
}

test_hooks_never_fail() {
  mk_home; proj app
  for e in SessionStart UserPromptSubmit Stop PreCompact SessionEnd PreToolUse Bogus; do
    out=$(ev "$e" 'not json {') || { echo "$e failed"; exit 1; }
    case "$e" in PreCompact|SessionStart) ;; *) assert_eq "$out" '' "$e" ;; esac
  done
  printf '%s' 'x' > "$HOME/file"
  (cd "$P" && KAITO_HOME="$HOME/file" node "$HOOK" Stop < /dev/null) || exit 1
  (cd "$P" && printf '%s' "$(inp s-1)" | KAITO_HOME="$HOME/file" node "$HOOK" SessionStart >/dev/null) || exit 1
  mkdir -p "$KAITO_HOME/closeout" && printf 'broken' > "$KAITO_HOME/closeout/sessions.json" || exit 1
  ev Stop "$(inp s-1)" || exit 1
  ev UserPromptSubmit "$(inp s-1 ',"prompt":"no, use pnpm"')" || exit 1
}

test_hooks_off_in_config_and_in_subagents() {
  mk_home; proj app
  ev SessionStart "$(inp s-1 ',"agent_id":"agent-1","agent_type":"Explore"')" > "$P/out" || exit 1
  cmp /dev/null "$P/out" && assert_no "$KAITO_HOME/closeout" || exit 1
  mkdir -p "$KAITO_HOME" && printf '%s\n' '{"hooks":false}' > "$KAITO_HOME/config.json" || exit 1
  for e in SessionStart UserPromptSubmit Stop PreCompact SessionEnd; do
    out=$(ev "$e" "$(inp s-1 ',"prompt":"no, use pnpm","stop_hook_active":false')") || exit 1
    assert_eq "$out" '' "$e"
  done
  assert_no "$KAITO_HOME/closeout"
}

test_install_and_uninstall_keep_other_hooks() {
  mk_home
  f="$HOME/settings.json"
  printf '%s\n' '{"model":"m","hooks":{"Stop":[{"hooks":[{"type":"command","command":"echo mine"}]}],"PostToolUse":[]}}' > "$f"
  assert_eq "$(node "$HOOK" install "$f" claude)" installed first
  cp "$f" "$HOME/once"
  assert_eq "$(node "$HOOK" install "$f" claude)" unchanged second
  cmp "$f" "$HOME/once" || exit 1
  node -e '
    const d = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
    const ok = d.model === "m" && d.hooks.Stop.length === 2 && d.hooks.Stop[0].hooks[0].command === "echo mine"
      && Array.isArray(d.hooks.PostToolUse) && d.hooks.SessionStart[0].matcher === "startup|resume|clear|compact"
      && ["SessionStart", "UserPromptSubmit", "Stop", "PreCompact", "SessionEnd"].every((e) => d.hooks[e].some((g) => g.hooks[0].command.endsWith("kaito-hook.mjs\" " + e)));
    process.exit(ok ? 0 : 1)' "$f" || { cat "$f"; exit 1; }
  assert_eq "$(node "$HOOK" uninstall "$f" claude)" removed uninstall
  assert_eq "$(node -e 'console.log(JSON.stringify(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"))))' "$f")" \
    '{"model":"m","hooks":{"Stop":[{"hooks":[{"type":"command","command":"echo mine"}]}],"PostToolUse":[]}}' restored
  printf '%s\n' '{}' > "$HOME/empty.json"
  node "$HOOK" install "$HOME/empty.json" codex >/dev/null && node "$HOOK" uninstall "$HOME/empty.json" codex >/dev/null || exit 1
  assert_eq "$(cat "$HOME/empty.json")" '{}' empty_restored
  printf 'not json' > "$HOME/bad.json"
  node "$HOOK" install "$HOME/bad.json" claude 2>/dev/null; assert_eq "$?" 1 invalid
  assert_eq "$(cat "$HOME/bad.json")" 'not json' untouched
}

# ---- review fixes (1.8.0) ----
blocks() { printf '%s' "$1" | node -e 'const o = JSON.parse(require("fs").readFileSync(0, "utf8")); process.exit(o.decision === "block" ? 0 : 1)'; }

# B2: two sessions in one project each keep their own task, Stop marker and closeout
test_two_sessions_keep_their_own_tasks() {
  mk_home; proj app
  ev SessionStart "$(inp alpha)" >/dev/null && mem where task --session alpha >/dev/null || exit 1
  ev SessionStart "$(inp bravo)" >/dev/null || exit 1
  out=$(mem where task --session bravo) || exit 1
  if printf '%s\n' "$out" | grep -q '^closeout_missed:'; then echo "bravo marked alpha missed"; exit 1; fi
  if grep -q missed "$state"; then cat "$state"; exit 1; fi
  blocks "$(ev Stop "$(inp alpha ',"stop_hook_active":false')")" || { echo "alpha's Stop was silent"; exit 1; }
  assert_eq "$(mem closeout nothing_to_save --session alpha | sed -n 1p)" nothing_to_save closeout
  mem closeout status --session alpha | grep -qx 'open=no' || exit 1
  mem closeout status --session bravo | grep -qx 'open=yes' || { mem closeout status --session bravo; exit 1; }
  blocks "$(ev Stop "$(inp bravo ',"stop_hook_active":false')")" || { echo "bravo's task was closed"; exit 1; }
  assert_eq "$(grep -c ' closed$' "$state")" 1 one_closed
  assert_eq "$(grep -c ' open$' "$state")" 1 one_open
}

# B4: a correction stays with the session and owner that saw it
test_inbox_stays_with_its_session_and_owner() {
  mk_home; proj app
  OW="$REPO/ops/business/scripts/kaito-owner.mjs"
  node "$OW" add lumen-tea --name "Lumen Tea Co." --kind company >/dev/null && node "$OW" add ira-das --name "Ira Das" --kind person >/dev/null || exit 1
  ev SessionStart "$(inp alpha)" >/dev/null && mem where task --session alpha --owner lumen-tea >/dev/null || exit 1
  ev UserPromptSubmit "$(inp alpha ',"prompt":"no, use the tea invoice template"')" || exit 1
  ev SessionStart "$(inp bravo)" >/dev/null && mem where task --session bravo --owner ira-das >/dev/null || exit 1
  for a in '--owner ira-das' '--session bravo --owner ira-das' '--session bravo'; do
    # shellcheck disable=SC2086
    out=$(mem closeout nothing_to_save $a) || exit 1
    if printf '%s\n' "$out" | grep -q 'tea invoice'; then echo "leaked with $a: $out"; exit 1; fi
  done
  assert_eq "$(mem inbox clear --owner ira-das)" cleared clear_other
  mem inbox list --owner lumen-tea | grep -q 'no, use the tea invoice template' || { echo "another owner's clear removed it"; exit 1; }
  mem inbox list --session alpha --owner lumen-tea | grep -q 'tea invoice' || exit 1
  mem inbox list --all | grep -qxF '  1. '"$(date +%Y-%m-%d)"' [session alpha, owner lumen-tea] no, use the tea invoice template' || { mem inbox list --all; exit 1; }
  assert_eq "$(mem inbox clear --session alpha --owner lumen-tea)" cleared clear_own
  assert_eq "$(mem inbox list --all)" 'inbox: empty' empty
}

# B7: install and uninstall change only kaito's handlers, even in a group they share with the user's own
test_install_and_uninstall_keep_handlers_in_a_shared_group() {
  mk_home
  for host in claude codex; do
    f="$HOME/$host.json"
    printf '%s\n' '{"hooks":{"Stop":[{"hooks":[{"type":"command","command":"node \"/old/store/helpmekaito/scripts/kaito-hook.mjs\" Stop","timeout":10},{"type":"command","command":"echo keep-me"}]}]}}' > "$f"
    assert_eq "$(node "$HOOK" install "$f" "$host")" installed "$host install"
    node -e '
      const d = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
      const s = d.hooks.Stop;
      const ok = s.length === 2 && JSON.stringify(s[0]) === JSON.stringify({ hooks: [{ type: "command", command: "echo keep-me" }] })
        && s[1].hooks.length === 1 && /kaito-hook\.mjs" Stop$/.test(s[1].hooks[0].command) && !/old\/store/.test(s[1].hooks[0].command);
      process.exit(ok ? 0 : 1)' "$f" || { cat "$f"; exit 1; }
    assert_eq "$(node "$HOOK" uninstall "$f" "$host")" removed "$host uninstall"
    assert_eq "$(node -e 'console.log(JSON.stringify(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"))))' "$f")" \
      '{"hooks":{"Stop":[{"hooks":[{"type":"command","command":"echo keep-me"}]}]}}' "$host kept"
  done
  printf '%s' '{"hooks":{"Stop":[{"hooks":[{"type":"command","command":"echo keep-me"}]}]' > "$HOME/broken.json"
  cp "$HOME/broken.json" "$HOME/broken.before"
  node "$HOOK" uninstall "$HOME/broken.json" claude 2>/dev/null; assert_eq "$?" 1 parse_error
  cmp "$HOME/broken.json" "$HOME/broken.before" || exit 1
}

# S9: the hook runs kaito-mem.sh with a known shell, never a broken sh on PATH, and kills a child past its budget
test_session_start_uses_a_known_shell() {
  mk_home; proj app
  mkdir "$HOME/bin"
  printf '#!/bin/sh\ncase "$1" in *kaito-mem.sh) exit 1 ;; esac\nexec /bin/sh "$@"\n' > "$HOME/bin/sh"; chmod +x "$HOME/bin/sh"
  (cd "$P" && printf '%s' "$(inp s-1)" | PATH="$HOME/bin:$PATH" node "$HOOK" SessionStart >/dev/null) || exit 1
  mem closeout status --session s-1 | grep -qx 'open=yes' || { echo "no ledger with a broken sh on PATH"; exit 1; }
  printf '#!/bin/sh\necho used >> "%s/shell.log"\nexec /bin/sh "$@"\n' "$HOME" > "$HOME/myshell"; chmod +x "$HOME/myshell"
  mkdir -p "$KAITO_HOME" && printf '{"shell":"%s"}\n' "$HOME/myshell" > "$KAITO_HOME/config.json"
  ev SessionStart "$(inp s-2)" >/dev/null || exit 1
  assert_file "$HOME/shell.log"
}

test_session_start_kills_a_child_that_ignores_term() {
  mk_home; proj app
  printf '#!/bin/sh\ntrap "" TERM\nwhile :; do sleep 1; done\n' > "$HOME/stuck"; chmod +x "$HOME/stuck"
  mkdir -p "$KAITO_HOME" && printf '{"shell":"%s"}\n' "$HOME/stuck" > "$KAITO_HOME/config.json"
  t0=$(date +%s)
  out=$(ev SessionStart "$(inp s-1)") || { echo "the hook failed"; exit 1; }
  t=$(( $(date +%s) - t0 ))
  [ "$t" -le 13 ] || { echo "took ${t}s"; exit 1; }
  assert_eq "$out" '' no_output
}

# The SessionStart prefix stays small: the router needs only the session id and that where task already ran.
test_session_start_prefix_is_short() {
  mk_home; proj app
  mem pillars init > /dev/null && mem learn convention 'use pnpm for every install here, never npm' || exit 1
  head=$(ev SessionStart "$(inp s-1)" | sed -n 1p)
  assert_eq "$head" 'kaito memory (helpmekaito hook; where task is done; add --session s-1 to kaito-mem.sh calls):' prefix
  [ "${#head}" -le 100 ] || { echo "prefix is ${#head} bytes"; exit 1; }
  assert_eq "$(ev SessionStart '{}' | sed -n 1p)" 'kaito memory (helpmekaito hook; where task is done):' no_session
}
