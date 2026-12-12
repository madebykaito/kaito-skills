#!/bin/sh
. "$(dirname "$0")/lib.sh"
KP="$REPO/helpmekaito/scripts/kaito-path.sh"

# skill <dir> [frontmatter line]: writes <dir>/SKILL.md
skill() { mkdir -p "$1"; printf -- '---\nname: %s\n%s\n---\nbody\n' "$(basename "$1")" "${2:-}" > "$1/SKILL.md"; }
# kp <args>: sets out, err, rc
kp() { out=$(sh "$KP" "$@" 2> "$HOME/err"); rc=$?; err=$(cat "$HOME/err"); }

test_path_store_skill() {
  mk_home; S="$KAITO_HOME/store"; skill "$S/better-ui"
  kp better-ui; assert_eq "$rc" 0 rc; assert_eq "$out" "$S/better-ui/SKILL.md" path
  kp nope; assert_eq "$rc" 1 missing
  kp ../x; assert_eq "$rc" 1 traversal
}

test_path_gstack_skill() {
  mk_home; S="$KAITO_HOME/store"
  skill "$S/gstack"; skill "$S/_gstack-claude"; skill "$S/_gstack-claude/qa"
  skill "$S/_gstack-codex/.agents/skills/gstack-qa"; skill "$S/_gstack-codex/.agents/skills/gstack"
  kp qa; assert_eq "$out" "$S/_gstack-claude/qa/SKILL.md" claude
  kp gstack-qa; assert_eq "$out" "$S/_gstack-claude/qa/SKILL.md" prefixed
  kp gstack; assert_eq "$out" "$S/_gstack-claude/SKILL.md" router
  kp qa --host codex; assert_eq "$out" "$S/_gstack-codex/.agents/skills/gstack-qa/SKILL.md" codex
  kp gstack --host codex; assert_eq "$out" "$S/_gstack-codex/.agents/skills/gstack/SKILL.md" codex-router
}

# Renders keep only name and description (as gstack's Codex render does), so
# the flags live only in the source copy at $S/gstack/<n>.
test_path_user_only_exit3() {
  mk_home; S="$KAITO_HOME/store"
  skill "$S/gstack/land-and-deploy" 'disable-model-invocation: true'
  skill "$S/_gstack-claude/land-and-deploy"; skill "$S/_gstack-codex/.agents/skills/gstack-land-and-deploy"
  kp land-and-deploy; assert_eq "$rc" 3 rc; assert_eq "$err" user-only err
  assert_eq "$out" "$S/_gstack-claude/land-and-deploy/SKILL.md" path
  kp land-and-deploy --host codex; assert_eq "$rc" 3 codex-rc; assert_eq "$err" user-only codex-err
  assert_eq "$out" "$S/_gstack-codex/.agents/skills/gstack-land-and-deploy/SKILL.md" codex-path
  # kaito skills carry their own flags
  skill "$S/prototype" 'disable-model-invocation: true'
  kp prototype --host codex; assert_eq "$rc" 3 kaito
}

test_path_hooks_codex_exit4() {
  mk_home; S="$KAITO_HOME/store"
  skill "$S/gstack/careful" 'hooks:'
  skill "$S/_gstack-claude/careful"; skill "$S/_gstack-codex/.agents/skills/gstack-careful"
  kp careful; assert_eq "$rc" 0 claude-ok
  kp careful --host codex; assert_eq "$rc" 4 rc; assert_eq "$err" hooks err
  assert_eq "$out" "$S/_gstack-codex/.agents/skills/gstack-careful/SKILL.md" path
  kp gstack-careful --host codex; assert_eq "$rc" 4 prefixed
  # hooks: in the body is not frontmatter
  mkdir -p "$S/body"; printf -- '---\nname: body\n---\nhooks:\n' > "$S/body/SKILL.md"
  kp body --host codex; assert_eq "$rc" 0 body-only
}

test_check_routes_accepts_gstack_names() {
  mk_home; R="$HOME/kaito-skills"; H="$R/helpmekaito"
  mkdir -p "$H/scripts" "$H/references/domains"; cp "$REPO/helpmekaito/scripts/check-routes.sh" "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$H/scripts/"
  skill "$H"; skill "$R/gstack"; skill "$R/gstack/qa"; skill "$R/gstack/ship"
  skill "$R/gstack/careful" 'hooks:'; skill "$R/gstack/land-and-deploy" 'disable-model-invocation: true'
  printf '| `gstack` | r |\n| `qa` | q |\n| `gstack-ship` | s |\n| `careful` | c |\n| `land-and-deploy` | l |\n' > "$H/references/domains/eng.md"
  o=$(sh "$H/scripts/check-routes.sh") || { echo "$o"; exit 1; }
  echo "$o" | grep -qx 'routes ok' || { echo "$o"; exit 1; }
  echo "$o" | grep -qx 'user-only: land-and-deploy' || { echo "$o"; exit 1; }
  echo "$o" | grep -qx 'hooks: careful' || { echo "$o"; exit 1; }
  echo '| `ghost` | g |' >> "$H/references/domains/eng.md"
  o=$(sh "$H/scripts/check-routes.sh") && { echo "should fail: $o"; exit 1; }
  echo "$o" | grep -qx 'mapped but missing: ghost' || { echo "$o"; exit 1; }
}

test_real_catalog_routes_ok() {
  out=$(sh "$REPO/helpmekaito/scripts/check-routes.sh") || { echo "$out"; exit 1; }
  case "$out" in *"routes ok"*) ;; *) echo "$out"; exit 1 ;; esac
  echo "$out" | grep -q '^user-only:.*review-animations' || { echo "$out"; exit 1; }
}

# The evals run in an outside harness; this only checks each case is well formed.
test_evals_well_formed() {
  for d in "$REPO"/helpmekaito/evals/*/; do
    n=$(basename "$d")
    grep -qx "name: $n" "$d/case.yaml" || { echo "  $n: case.yaml name"; exit 1; }
    grep -q '^expected_outcome:' "$d/case.yaml" || { echo "  $n: no expected_outcome"; exit 1; }
    [ "$(sed -n 1p "$d/prompt.md")" = --- ] && [ -n "$(awk 'f >= 2 && NF { print; exit } /^---$/ { f++ }' "$d/prompt.md")" ] ||
      { echo "  $n: prompt.md needs frontmatter and a prompt"; exit 1; }
    ls "$d"graders/*.md > /dev/null 2>&1 || { echo "  $n: no graders"; exit 1; }
  done
}

# Business collisions: the domain file keeps the rules the business evals grade.
test_business_overlap_rules() {
  f="$REPO/helpmekaito/references/domains/business.md"
  grep -q '^| `business` |' "$f" || exit 1
  grep -q 'route `business` first, then the craft skill' "$f" || { echo "  craft plus owner rule"; exit 1; }
  grep -q '"post this reel"' "$f" || { echo "  outbound rule"; exit 1; }
  grep -q '"Draft an invoice" goes to `business`, never to `legal:review-contract`' "$f" || { echo "  money rule"; exit 1; }
  for e in business-cold-email-owner business-post-resolves-owner business-invoice-not-legal; do
    assert_file "$REPO/helpmekaito/evals/$e/prompt.md"
  done
  grep -q 'kaito-owner.mjs resolve --cwd "$PWD"' "$REPO/helpmekaito/SKILL.md" || { echo "  step 0 owner resolve"; exit 1; }
}

test_path_and_detect_bundle_skill() {
  mk_home; S="$KAITO_HOME/store"
  skill "$S/demo/demo-extra" 'hooks:'
  printf '%s\n' '{"name":"demo","source":"local","license":"MIT","skills":["demo-extra"]}' > "$S/demo/bundle.json"
  kp demo-extra --host codex
  assert_eq "$rc" 4 hooks
  assert_eq "$out" "$S/demo/demo-extra/SKILL.md" path
  detected=$(node "$REPO/helpmekaito/scripts/kaito-detect.mjs" "$S" --skill demo-extra) || exit 1
  [ "$IS_WIN" = 0 ] || detected=$(cygpath -u "$detected")
  assert_eq "$detected" "$out" detected
}

# S10: the loader skips the gstack skills setup leaves out; the list is kept once, in kaito-path.sh
test_path_honours_the_gstack_skip_list() {
  mk_home; S="$KAITO_HOME/store"
  skill "$S/_gstack-claude/port"; skill "$S/_gstack-claude/qa"; skill "$S/_gstack-codex/.agents/skills/gstack-port"
  kp port; assert_eq "$rc" 1 skipped
  kp gstack-port; assert_eq "$rc" 1 skipped_prefixed
  kp port --host codex; assert_eq "$rc" 1 skipped_codex
  kp qa; assert_eq "$rc" 0 others_load
  case " $(sh "$KP" --gstack-skip) " in *" port "*) ;; *) echo "port not in the list"; exit 1 ;; esac
  if grep -q '^GSTACK_SKIP="' "$REPO/setup"; then echo "setup keeps a second copy of the list"; exit 1; fi
}

# N1: only ship/ may be named gstack-<folder>
test_only_ship_may_use_the_gstack_prefix() {
  mk_home; R="$(mktemp -d)/repo"; mkdir -p "$R"
  cp -R "$REPO/tools" "$R/"; mkdir -p "$R/helpmekaito/scripts"; cp "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$R/helpmekaito/scripts/"
  mkdir -p "$R/gstack/ship" "$R/gstack/qa"
  printf -- '---\nname: gstack-ship\ndescription: d\n---\n' > "$R/gstack/ship/SKILL.md"
  printf -- '---\nname: gstack-qa\ndescription: d\n---\n' > "$R/gstack/qa/SKILL.md"
  (cd "$R" && node tools/validate-skills.mjs . >/dev/null 2>"$HOME/err"); assert_eq "$?" 1 qa_refused
  grep -q 'gstack/qa/SKILL.md' "$HOME/err" || { cat "$HOME/err"; exit 1; }
  if grep -q 'gstack/ship/SKILL.md' "$HOME/err"; then cat "$HOME/err"; exit 1; fi
}
