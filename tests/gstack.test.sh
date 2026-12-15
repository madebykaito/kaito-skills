#!/bin/sh
. "$(dirname "$0")/lib.sh"
J="$REPO/helpmekaito/scripts/kaito-json.mjs"

# Temp repo with a tiny fake gstack/ (the real one is built by hand, see the task report).
mk_repo() {
  R="$(mktemp -d)/kaito-skills"
  node "$REPO/helpmekaito/scripts/kaito-sync.mjs" mirror -x .git -x .codegraph -x ./gstack -x ./.superpowers -x node_modules "$REPO" "$R"
  mkdir -p "$R/gstack/node_modules"
  echo 'name: gstack' > "$R/gstack/SKILL.md"
  printf 'node_modules/\ndist/\n!lib/diagram-render/dist/\n' > "$R/gstack/.gitignore"
  touch "$R/gstack/node_modules/from-repo"
  mkdir -p "$R/gstack/lib/diagram-render/dist" && touch "$R/gstack/lib/diagram-render/dist/bundle.html"
  # The real config tool, so setup's update-check switch is tested against gstack's own state files.
  mkdir -p "$R/gstack/bin"
  for f in gstack-config gstack-state-root.sh gstack-lock.sh; do cp "$REPO/gstack/bin/$f" "$R/gstack/bin/"; done
  git -C "$R" init -q && git -C "$R" add -A && git -C "$R" -c user.name=t -c user.email=t@t commit -qm init
}
run_setup() {
  "$R/setup" --yes --no-codegraph "$@" > "$HOME/out" 2>&1 || { cat "$HOME/out"; exit 1; }
}
ov() { node "$J" get "$HOME/.claude/settings.json" "skillOverrides.$1"; }
S() { echo "$KAITO_HOME/store"; }

# BUN_STUB_PROBE_FAIL=1: the stub's Chromium probe fails, so setup must install Chromium.
test_gstack_stage_order() {
  mk_home; mk_repo
  BUN_STUB_PROBE_FAIL=1 run_setup
  st=$(S)
  want="bun install
bun run build
bun x playwright install chromium
bun run gen:skill-docs:user --host claude --install-root $st/gstack --out-dir $st/_gstack-claude --link-root $st/_gstack-claude
bun run gen:skill-docs:user --host codex --install-root $st/gstack --out-dir $st/_gstack-codex --link-root $st/_gstack-codex"
  assert_eq "$(grep -v -- --eval "$HOME/stub.log")" "$want" order
  grep -q -- --eval "$HOME/stub.log" || { echo "  no chromium probe"; exit 1; }
  rm "$HOME/stub.log"; run_setup
  grep -q 'playwright install' "$HOME/stub.log" && { echo "  installed chromium though it launches"; exit 1; }
  return 0
}

test_gstack_links() {
  mk_home; mk_repo
  mkdir -p "$HOME/.claude/skills/ship"; echo mine > "$HOME/.claude/skills/ship/SKILL.md"
  mkdir -p "$HOME/.claude/skills/gstack-ship"; echo mine > "$HOME/.claude/skills/gstack-ship/SKILL.md"
  mkdir -p "$KAITO_HOME"; echo '{"hot":["qa"]}' > "$KAITO_HOME/config.json"
  BUN_STUB_SKILLS="qa ship better-ui review design-taste port" run_setup
  assert_eq "$(readlink "$HOME/.claude/skills/gstack")" "$(S)/_gstack-claude" router
  assert_no "$HOME/.claude/skills/bin"
  assert_eq "$(cat "$(S)/_gstack-claude/qa-ref.md")" "run $(S)/gstack/bin/x" home_path_rewritten
  assert_link "$HOME/.claude/skills/review" "$(S)/_gstack-claude/review"
  assert_link "$HOME/.claude/skills/qa" "$(S)/_gstack-claude/qa"
  assert_link "$HOME/.claude/skills/better-ui" "$(S)/better/better-ui"
  # The Codex render and the loader must agree on the layout.
  assert_eq "$(sh "$REPO/helpmekaito/scripts/kaito-path.sh" review --host codex)" "$(S)/_gstack-codex/.agents/skills/gstack-review/SKILL.md" codex_loader
  assert_eq "$(ov gstack)" '"user-invocable-only"' router_override
  assert_eq "$(ov review)" '"user-invocable-only"' sub_override
  assert_eq "$(ov qa)" "" hot_visible
  assert_eq "$(ov gstack-ship)" "" foreign_no_override
  assert_eq "$(cat "$HOME/.claude/skills/gstack-ship/SKILL.md")" mine foreign_kept
  assert_eq "$(cat "$HOME/.claude/skills/ship/SKILL.md")" mine other_name_kept
  grep -q 'skip.*gstack-ship' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  grep -q 'skip.*skills/ship$' "$HOME/out" && { echo "  ship is no longer a gstack name"; exit 1; }
  # Upstream skills newer than this release stay unlinked.
  assert_file "$(S)/_gstack-claude/design-taste/SKILL.md"
  assert_no "$HOME/.claude/skills/design-taste"; assert_no "$HOME/.claude/skills/port"
  grep -q 'warning.*better-ui' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  assert_eq "$(ls "$HOME/.agents/skills")" helpmekaito no_codex_gstack
  before=$(ls -l "$HOME/.claude/skills")
  BUN_STUB_SKILLS="qa ship better-ui review design-taste port" run_setup
  assert_eq "$(ls -l "$HOME/.claude/skills")" "$before" idempotent
}

# ship/ renders as gstack-ship; Claude Code drops a user skill named ship.
test_gstack_ship_linked_by_frontmatter_name() {
  mk_home; mk_repo
  run_setup
  assert_link "$HOME/.claude/skills/gstack-ship" "$(S)/_gstack-claude/ship"
  assert_file "$HOME/.claude/skills/gstack-ship/SKILL.md"
  assert_no "$HOME/.claude/skills/ship"
  assert_eq "$(ov gstack-ship)" '"user-invocable-only"' override
  assert_eq "$(sh "$REPO/helpmekaito/scripts/kaito-path.sh" gstack-ship)" "$(S)/_gstack-claude/ship/SKILL.md" loader
  # An older install linked ship: the stale link goes.
  ln -s "$(S)/_gstack-claude/ship" "$HOME/.claude/skills/ship"
  run_setup
  assert_no "$HOME/.claude/skills/ship"
}

# gstack's own update check and auto-upgrade are off after every install and upgrade.
test_gstack_update_check_off() {
  mk_home; mk_repo
  run_setup
  gc="$(S)/gstack/bin/gstack-config"
  assert_eq "$("$gc" get update_check)" false update_check
  assert_eq "$("$gc" get auto_upgrade)" false auto_upgrade
  grep -qx 'update_check: false' "$HOME/.gstack/config.yaml" || { echo "  not in the temp home"; exit 1; }
  "$gc" set update_check true >/dev/null; "$gc" set auto_upgrade true >/dev/null
  run_setup --upgrade
  assert_eq "$("$gc" get update_check)" false upgrade_update_check
  assert_eq "$("$gc" get auto_upgrade)" false upgrade_auto_upgrade
}

# /gstack-upgrade runs the kaito upgrade instead of pulling upstream into the store.
test_gstack_upgrade_points_at_kaito() {
  mk_home; mk_repo
  BUN_STUB_SKILLS="qa gstack-upgrade" run_setup
  assert_link "$HOME/.claude/skills/gstack-upgrade" "$(S)/_gstack-claude/gstack-upgrade"
  f="$HOME/.claude/skills/gstack-upgrade/SKILL.md"
  grep -qx 'name: gstack-upgrade' "$f" || { cat "$f"; exit 1; }
  grep -qF "KAITO_HOME=$KAITO_HOME sh $(S)/helpmekaito/scripts/kaito-self.sh upgrade" "$f" || { cat "$f"; exit 1; }
  assert_file "$(S)/helpmekaito/scripts/kaito-self.sh"
  assert_eq "$(ls -A "$(S)/_gstack-claude/gstack-upgrade")" SKILL.md only_skill
}

test_no_gstack_flag() {
  mk_home; mk_repo
  mkdir -p "$KAITO_HOME"
  bundled=$(node -e '
    const fs = require("node:fs");
    const [config, ...manifests] = process.argv.slice(1);
    const paths = manifests.flatMap(path => {
      const bundle = JSON.parse(fs.readFileSync(path, "utf8"));
      return bundle.skills.map(skill => bundle.name + "/" + (skill.name || skill));
    });
    fs.writeFileSync(config, JSON.stringify({ hot: paths.map(path => path.split("/")[1]) }));
    console.log(paths.join("\n"));
  ' "$KAITO_HOME/config.json" "$R"/*/bundle.json) || exit 1
  run_setup --no-gstack
  for rel in $bundled; do
    for host in "$HOME/.claude/skills" "$HOME/.agents/skills"; do
      link="$host/${rel##*/}"
      assert_link "$link" "$(S)/$rel"
      assert_file "$link/SKILL.md"
      assert_eq "$(cd "$link" && pwd -P)" "$(cd "$(S)/$rel" && pwd -P)" "$link target"
    done
  done
  assert_no "$(S)/gstack"; assert_no "$(S)/_gstack-claude"; assert_no "$(S)/_gstack-codex"
  assert_no "$HOME/.claude/skills/gstack"
  assert_no "$HOME/stub.log"
}

test_gstack_off_cleans_up() {
  mk_home; mk_repo
  run_setup
  assert_link "$HOME/.claude/skills/qa" "$(S)/_gstack-claude/qa"
  node "$J" set "$KAITO_HOME/config.json" gstack false
  rm "$HOME/stub.log"
  run_setup  # the stub.log check below proves bun is never called
  assert_no "$HOME/.claude/skills/gstack"; assert_no "$HOME/.claude/skills/qa"
  assert_eq "$(ov gstack)" "" override_dropped
  assert_link "$HOME/.claude/skills/better-ui" "$(S)/better/better-ui"
  assert_no "$HOME/stub.log"
}

test_foreign_gstack_untouched() {
  mk_home; mk_repo
  mkdir -p "$HOME/.claude/skills/gstack"; echo theirs > "$HOME/.claude/skills/gstack/SKILL.md"
  run_setup
  assert_eq "$(cat "$HOME/.claude/skills/gstack/SKILL.md")" theirs kept
  assert_no "$HOME/.claude/skills/qa"; assert_no "$HOME/.claude/skills/ship"
  assert_eq "$(ov qa)" "" no_override
  grep -q 'warning.*\.claude/skills/gstack is another gstack install' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  assert_no "$KAITO_HOME/backup"
}

# With a yes, the other gstack and its skill entries move to the backup; uninstall puts them back.
test_foreign_gstack_takeover() {
  mk_home; mk_repo
  mkdir -p "$HOME/.gstack/repos/gstack/qa"; echo 'name: qa' > "$HOME/.gstack/repos/gstack/qa/SKILL.md"
  mkdir -p "$HOME/.claude/skills/qa"; ln -s "$HOME/.gstack/repos/gstack" "$HOME/.claude/skills/gstack"; touch "$HOME/.claude/skills/qa/.gstack-owned"
  ln -s "$HOME/.claude/skills/gstack/qa/SKILL.md" "$HOME/.claude/skills/qa/SKILL.md"
  mkdir -p "$HOME/.claude/skills/mine"; echo mine > "$HOME/.claude/skills/mine/SKILL.md"
  KAITO_ANSWERS=takeover_skills=y run_setup
  grep -q 'note:.*\.gstack/repos/gstack' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  assert_link "$HOME/.claude/skills/gstack" "$(S)/_gstack-claude"
  assert_link "$HOME/.claude/skills/qa" "$(S)/_gstack-claude/qa"
  assert_eq "$(readlink "$KAITO_HOME/backup/.claude/skills/gstack")" "$HOME/.gstack/repos/gstack" gstack_backed_up
  assert_file "$KAITO_HOME/backup/.claude/skills/qa/.gstack-owned"
  assert_eq "$(cat "$HOME/.gstack/repos/gstack/qa/SKILL.md")" 'name: qa' checkout_untouched
  assert_eq "$(cat "$HOME/.claude/skills/mine/SKILL.md")" mine unrelated_kept
  run_setup --uninstall
  assert_eq "$(readlink "$HOME/.claude/skills/gstack")" "$HOME/.gstack/repos/gstack" gstack_restored
  assert_file "$HOME/.claude/skills/qa/.gstack-owned"
  assert_no "$KAITO_HOME/backup"
}

test_gstack_copy_excludes_build() {
  mk_home; mk_repo
  run_setup
  assert_no "$(S)/gstack/node_modules/from-repo"
  assert_file "$(S)/gstack/node_modules/.stub"
  assert_file "$(S)/gstack/browse/dist/browse"
  assert_file "$(S)/gstack/lib/diagram-render/dist/bundle.html"
  assert_no "$R/gstack/.agents"; assert_no "$R/gstack/browse"
  assert_eq "$(git -C "$R" status --porcelain)" "" repo_clean
  rm "$(S)/gstack/node_modules/.stub"; touch "$(S)/gstack/browse/dist/kept"
  BUN_STUB_SKILLS="ship" run_setup
  assert_file "$(S)/gstack/browse/dist/kept"
  assert_no "$(S)/_gstack-claude/qa"   # render is fresh each run
  assert_no "$HOME/.claude/skills/qa"
}

# S10: with another gstack install kept (takeover declined), its shared update settings stay as they are
test_declined_takeover_keeps_gstack_update_settings() {
  mk_home; mk_repo
  mkdir -p "$HOME/.claude/skills/gstack"; echo theirs > "$HOME/.claude/skills/gstack/SKILL.md"
  mkdir -p "$HOME/.gstack"; printf '%s\n' 'update_check: true' 'auto_upgrade: true' > "$HOME/.gstack/config.yaml"
  KAITO_ANSWERS=takeover_skills=n run_setup
  grep -qx 'update_check: true' "$HOME/.gstack/config.yaml" && grep -qx 'auto_upgrade: true' "$HOME/.gstack/config.yaml" || { cat "$HOME/.gstack/config.yaml"; exit 1; }
  grep -q '^gstack: your own gstack install is linked; its update settings were left as they are' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  # once kaito's gstack is the one linked, setup pins it and says so
  KAITO_ANSWERS=takeover_skills=y run_setup --duplicates
  grep -q '^gstack: set update_check auto_upgrade to false' "$HOME/out" || { cat "$HOME/out"; exit 1; }
}
