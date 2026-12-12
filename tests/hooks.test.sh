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
  out=$(ev SessionStart "$(inp s-1 ',"source":"startup"')") || exit 1
  printf '%s\n' "$out" | sed -n 1p | grep -q '^kaito memory (helpmekaito' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^learn: use pnpm for every install here, never npm \[L' || { echo "$out"; exit 1; }
  assert_eq "$(mem closeout status | sed -n 1,3p)" 'open=yes
routed=no
session=s-1' status
  grep -q '"s-1"' "$KAITO_HOME/closeout/sessions.json" || exit 1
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

test_hooks_never_fail() {
  mk_home; proj app
  for e in SessionStart UserPromptSubmit Stop PreCompact SessionEnd Bogus; do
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
