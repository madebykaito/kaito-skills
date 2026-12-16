#!/bin/sh
# Hosts and setup: Cursor links and hooks, the memory pillar steps, prompt capture consent.
# The pillar, backup, global-migrate and Cursor-hook commands come from other modules. Each test probes for them in a
# scratch home and asserts the right outcome either way: the real result when the command is there, a quiet setup
# that changes nothing when it is not.
. "$(dirname "$0")/lib.sh"
J="$REPO/helpmekaito/scripts/kaito-json.mjs"
PILLARS="00-start-here founder preferences state entities voice prompt-log"

mk_repo() {
  R="$(mktemp -d)/kaito-skills"
  node "$REPO/helpmekaito/scripts/kaito-sync.mjs" mirror -x .git -x .codegraph -x ./gstack -x ./.superpowers -x node_modules "$REPO" "$R"
}
run_setup() {
  "$R/setup" --yes --no-gstack --no-codegraph "$@" > "$HOME/out" 2>&1 || { cat "$HOME/out"; exit 1; }
}
cfg() { node "$J" get "$KAITO_HOME/config.json" "$1"; }

# probe <command...>: 0 when kaito-mem.sh in the repo runs it in a scratch home. Never touches $HOME.
probe() {
  ph=$(mktemp -d)
  mkdir -p "$ph/k/memory"
  printf '# Global memory\n\n- rule: keep replies short\n' > "$ph/k/memory/global.md"
  (cd "$ph" && HOME="$ph" KAITO_HOME="$ph/k" sh "$REPO/helpmekaito/scripts/kaito-mem.sh" "$@") > /dev/null 2>&1
}
has_pillars() { probe pillars status; }
has_backup() { probe backup --label probe; }
has_global_migrate() { probe pillars init && (cd "$ph" && HOME="$ph" KAITO_HOME="$ph/k" sh "$REPO/helpmekaito/scripts/kaito-mem.sh" global migrate) > /dev/null 2>&1; }
has_cursor_hook() { t=$(mktemp -d); node "$REPO/helpmekaito/scripts/kaito-hook.mjs" install "$t/hooks.json" cursor "$t/kaito-hook.mjs" > /dev/null 2>&1; }

# Nothing in setup's output may look like a failure when an optional command is missing.
quiet_output() {
  if grep -Ei 'usage:|error|warning|not found|command' "$HOME/out" | grep -v '^warning: gstack' | grep -q .; then
    echo "  setup printed something alarming:"; cat "$HOME/out"; exit 1
  fi
}

# fixture_pillars <dir>: seven fictional pillars at the current layout.
fixture_pillars() {
  mkdir -p "$1"
  for n in $PILLARS; do
    printf '# %s\n\nFixture pillar for a fictional user.\n\n## Notes\n\n- Lumen Tea Co. ships on Fridays.\n\n<!-- kaito-pillar: %s v1 -->\n' "$n" "$n" > "$1/$n.md"
  done
}

test_fresh_install_makes_pillars() {
  mk_home; mk_repo; run_setup
  hd="$KAITO_HOME/memory/handoff"
  if has_pillars; then
    for n in $PILLARS; do
      assert_file "$hd/$n.md"
      tpl="$REPO/helpmekaito/references/pillars/$n.md"
      assert_eq "$(sed -n 1p "$hd/$n.md")" "$(sed -n 1p "$tpl")" "h1 $n"
      assert_eq "$(tail -n 1 "$hd/$n.md")" "<!-- kaito-pillar: $n v1 -->" "marker $n"
    done
    grep -q '^pillars: made 7 memory pillars from blank templates in .*one short interview\.$' "$HOME/out" || { cat "$HOME/out"; exit 1; }
    # A second run finds them in place and says nothing about them.
    run_setup
    grep -q '^pillars:' "$HOME/out" && { cat "$HOME/out"; exit 1; }
  else
    assert_no "$hd"
    grep -q '^pillars:' "$HOME/out" && { cat "$HOME/out"; exit 1; }
    quiet_output
  fi
  return 0
}

test_upgrade_keeps_existing_pillars() {
  mk_home; mk_repo; run_setup
  hd="$KAITO_HOME/memory/handoff"
  rm -rf "$hd"; fixture_pillars "$hd"
  # one older-layout pillar: no marker
  printf '# voice\n\n## Core voice\n\n- Short sentences, no filler.\n' > "$hd/voice.md"
  cp -R "$hd" "$HOME/before"
  run_setup --upgrade
  for n in $PILLARS; do
    [ "$n" = voice ] && continue
    cmp -s "$hd/$n.md" "$HOME/before/$n.md" || { echo "  $n.md changed"; diff "$HOME/before/$n.md" "$hd/$n.md"; exit 1; }
  done
  grep -qxF -- '- Short sentences, no filler.' "$hd/voice.md" || { cat "$hd/voice.md"; exit 1; }
  if has_pillars && has_backup; then
    assert_eq "$(tail -n 1 "$hd/voice.md")" "<!-- kaito-pillar: voice v1 -->" migrated
    ls -d "$KAITO_HOME"/memory-backup-*-pre-pillars* > /dev/null 2>&1 || { echo "  no pre-pillars backup"; ls "$KAITO_HOME"; exit 1; }
    grep -q '^pillars: moved voice to the new layout' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  else
    cmp -s "$hd/voice.md" "$HOME/before/voice.md" || { echo "  voice.md changed with no migrate"; exit 1; }
    quiet_output
  fi
  return 0
}

test_global_migrate_runs_once() {
  mk_home; mk_repo; run_setup
  m="$KAITO_HOME/memory"; mkdir -p "$m"
  printf '# Global memory\n\n- rule: answer in plain words\n' > "$m/global.md"
  node "$J" del "$KAITO_HOME/state.json" pillars_global_migrated
  run_setup --upgrade
  n1=$(ls -d "$KAITO_HOME"/memory-backup-*-pre-pillars* 2>/dev/null | wc -l | tr -d ' ')
  if has_pillars && has_backup && has_global_migrate; then
    assert_eq "$n1" 1 one_backup
    assert_eq "$(node "$J" get "$KAITO_HOME/state.json" pillars_global_migrated)" true flag
    assert_no "$m/global.md"
    grep -rq 'answer in plain words' "$m/handoff" || { echo "  the global rule was dropped"; exit 1; }
    # A global.md that comes back (another machine on an old release) is not migrated or backed up again.
    printf '# Global memory\n\n- rule: second copy\n' > "$m/global.md"
    run_setup --upgrade
    assert_eq "$(ls -d "$KAITO_HOME"/memory-backup-*-pre-pillars* | wc -l | tr -d ' ')" 1 still_one_backup
    assert_file "$m/global.md"
    grep -q '^pillars: moved global' "$HOME/out" && { cat "$HOME/out"; exit 1; }
  else
    assert_eq "$n1" 0 no_backup
    assert_eq "$(node "$J" get "$KAITO_HOME/state.json" pillars_global_migrated)" "" no_flag
    assert_file "$m/global.md"
    quiet_output
  fi
  return 0
}

test_fresh_home_without_global_sets_flag_only_with_pillars() {
  mk_home; mk_repo; run_setup
  if has_pillars; then
    assert_eq "$(node "$J" get "$KAITO_HOME/state.json" pillars_global_migrated)" true nothing_to_move
    ls -d "$KAITO_HOME"/memory-backup-* > /dev/null 2>&1 && { echo "  backup made with nothing to migrate"; exit 1; }
  else
    assert_eq "$(node "$J" get "$KAITO_HOME/state.json" pillars_global_migrated)" "" no_flag
  fi
  return 0
}

test_cursor_links_only_with_cursor() {
  mk_home; mk_repo
  mkdir -p "$KAITO_HOME"; echo '{"hot":["impeccable"]}' > "$KAITO_HOME/config.json"
  run_setup
  assert_no "$HOME/.cursor"
  mkdir -p "$HOME/.cursor"
  run_setup
  assert_link "$HOME/.cursor/skills/helpmekaito" "$KAITO_HOME/store/"
  assert_link "$HOME/.cursor/skills/impeccable" "$KAITO_HOME/store/"
  assert_eq "$(ls "$HOME/.cursor/skills" | tr '\n' ' ')" "helpmekaito impeccable " only_router_and_hot
  if has_cursor_hook; then
    grep -q 'kaito-hook\.mjs' "$HOME/.cursor/hooks.json" || { cat "$HOME/.cursor/hooks.json"; exit 1; }
    grep -q '^hooks: .*Cursor' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  else
    assert_no "$HOME/.cursor/hooks.json"
    quiet_output
  fi
  # The user's own Cursor skill and hooks stay.
  mkdir -p "$HOME/.cursor/skills/mine"
  run_setup --uninstall
  assert_no "$HOME/.cursor/skills/helpmekaito"
  assert_no "$HOME/.cursor/skills/impeccable"
  assert_file "$HOME/.cursor/skills/mine"
  if [ -f "$HOME/.cursor/hooks.json" ]; then
    grep -q 'kaito-hook\.mjs' "$HOME/.cursor/hooks.json" && { echo "  kaito hooks left in Cursor"; cat "$HOME/.cursor/hooks.json"; exit 1; }
  fi
  return 0
}

test_grok_hooks_only_with_grok() {
  mk_home; mk_repo
  run_setup
  assert_no "$HOME/.grok"
  mkdir -p "$HOME/.grok"
  run_setup
  grep -q 'kaito-hook\.mjs\\" Stop grok' "$HOME/.grok/hooks/kaito.json" || { cat "$HOME/.grok/hooks/kaito.json"; exit 1; }
  grep -q '^hooks: .*Grok Build' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  grep -q 'kaito-mem.sh where task' "$HOME/.grok/AGENTS.md" || { cat "$HOME/.grok/AGENTS.md"; exit 1; }
  grep -q 'kaito-mem.sh where task' "$HOME/.claude/CLAUDE.md" && { echo "  the Grok line leaked into CLAUDE.md"; exit 1; }
  run_setup --no-hooks
  assert_no "$HOME/.grok/hooks/kaito.json"
  node "$J" set "$KAITO_HOME/config.json" hooks true
  run_setup
  assert_file "$HOME/.grok/hooks/kaito.json"
  run_setup --uninstall
  assert_no "$HOME/.grok/hooks/kaito.json"
  assert_no "$HOME/.grok/AGENTS.md"
}

test_cursor_links_go_when_cursor_goes() {
  mk_home; mk_repo
  mkdir -p "$HOME/.cursor"
  run_setup
  assert_link "$HOME/.cursor/skills/helpmekaito" "$KAITO_HOME/store/"
  # Cursor is gone: setup no longer links there or records Cursor links.
  mv "$HOME/.cursor" "$HOME/cursor-old"
  run_setup
  assert_no "$HOME/.cursor/skills/helpmekaito"
  node "$J" get "$KAITO_HOME/state.json" links | grep -q '\.cursor' && { echo "  state still lists Cursor links"; exit 1; }
  return 0
}

test_cursor_user_hooks_kept() {
  mk_home; mk_repo
  mkdir -p "$HOME/.cursor"
  echo '{"version":1,"hooks":{"stop":[{"command":"echo mine"}]}}' > "$HOME/.cursor/hooks.json"
  run_setup
  grep -q 'echo mine' "$HOME/.cursor/hooks.json" || { cat "$HOME/.cursor/hooks.json"; exit 1; }
  run_setup --uninstall
  grep -q 'echo mine' "$HOME/.cursor/hooks.json" || { cat "$HOME/.cursor/hooks.json"; exit 1; }
}

test_no_hooks_leaves_cursor_alone() {
  mk_home; mk_repo
  mkdir -p "$HOME/.cursor"
  run_setup --no-hooks
  if [ -f "$HOME/.cursor/hooks.json" ]; then
    grep -q 'kaito-hook\.mjs' "$HOME/.cursor/hooks.json" && { cat "$HOME/.cursor/hooks.json"; exit 1; }
  fi
  assert_link "$HOME/.cursor/skills/helpmekaito" "$KAITO_HOME/store/"
}

test_capture_flag_sets_config() {
  mk_home; mk_repo
  run_setup --capture on
  assert_eq "$(cfg telemetry.prompts)" true on
  grep -q '^capture: on\. .*telemetry/prompts\.jsonl.*kaito-mem\.sh capture off$' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  run_setup --capture=off
  assert_eq "$(cfg telemetry.prompts)" false off
  # an upgrade keeps the answer
  run_setup --upgrade
  assert_eq "$(cfg telemetry.prompts)" false kept
  rc=0; "$R/setup" --yes --capture maybe > /dev/null 2>&1 || rc=$?
  assert_eq "$rc" 2 bad_value
}

test_noninteractive_leaves_capture_off() {
  mk_home; mk_repo
  run_setup
  assert_eq "$(cfg telemetry.prompts)" "" not_asked
  grep -qi 'capture' "$HOME/out" && { cat "$HOME/out"; exit 1; }
  run_setup --upgrade
  assert_eq "$(cfg telemetry.prompts)" "" still_off
}

test_capture_asked_once() {
  mk_home; mk_repo
  KAITO_ANSWERS=capture=y; export KAITO_ANSWERS
  run_setup
  assert_eq "$(cfg telemetry.prompts)" true yes
  grep -q '^Prompt capture: .*90 days.*kaito-mem\.sh capture off$' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  # Answered: a later run does not ask again, even with another answer queued.
  KAITO_ANSWERS=capture=n
  run_setup
  assert_eq "$(cfg telemetry.prompts)" true kept
  grep -q '^Prompt capture:' "$HOME/out" && { cat "$HOME/out"; exit 1; }
  return 0
}
