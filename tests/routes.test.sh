#!/bin/sh
. "$(dirname "$0")/lib.sh"
KP="$REPO/helpmekaito/scripts/kaito-path.sh"

# skill <dir> [frontmatter line]: writes <dir>/SKILL.md
skill() { mkdir -p "$1"; printf -- '---\nname: %s\n%s\n---\nbody\n' "$(basename "$1")" "${2:-}" > "$1/SKILL.md"; }
# kp <args>: sets out, err, rc
kp() { out=$(sh "$KP" "$@" 2> "$HOME/err"); rc=$?; err=$(cat "$HOME/err"); }

# routes_root: a tree to run the route checks on. The repo when effects, growth and research are bundles in it,
# else a scratch copy where they are (built from tools/bundle-map.json), so the tests pass before and after the move.
routes_root() {
  have=$(node "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$REPO") || { echo "$have" >&2; return 1; }
  n=0; for b in effects growth research; do echo "$have" | grep -q "^$b/" && n=$((n + 1)); done
  if [ "$n" = 3 ]; then echo "$REPO"; return 0; fi
  node "$REPO/tests/fixtures/routes/scratch-tree.mjs" "$REPO" "$HOME/tree" || return 1
  (cd "$HOME/tree" && pwd -P)
}

# bundle_form: object when the catalog takes {name, domain, use} skill entries, else names.
bundle_form() {
  p="$HOME/probe"; rm -rf "$p"; skill "$p/b/x"
  printf '%s\n' '{"name":"b","source":"s","license":"MIT","skills":[{"name":"x","domain":"engineering","use":"do x"}]}' > "$p/b/bundle.json"
  if node "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$p" > /dev/null 2>&1; then echo object; else echo names; fi
}
# mk_bundle <root> <bundle> <skill>[@<domain>]...: the bundle folder, a SKILL.md per member and bundle.json
# (the domain defaults to engineering)
mk_bundle() {
  r=$1; b=$2; shift 2; form=$(bundle_form); list=
  for m in "$@"; do
    d=engineering; case "$m" in *@*) d=${m#*@}; m=${m%@*} ;; esac
    skill "$r/$b/$m"
    if [ "$form" = object ]; then e="{\"name\":\"$m\",\"domain\":\"$d\",\"use\":\"use $m\"}"; else e="\"$m\""; fi
    list="${list:+$list,}$e"
  done
  printf '{"name":"%s","source":"test","license":"MIT","skills":[%s]}\n' "$b" "$list" > "$r/$b/bundle.json"
}
# mk_repo: a small repo with the route scripts and an empty domains folder ($R, $H)
mk_repo() {
  R="$HOME/kaito-skills"; H="$R/helpmekaito"
  mkdir -p "$H/scripts" "$H/references/domains"
  cp "$REPO/helpmekaito/scripts/check-routes.sh" "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$REPO/helpmekaito/scripts/kaito-routes.mjs" "$H/scripts/"
  skill "$H"
}
# rows <n> <prefix>: a table of n skill rows with its header
rows() { printf '| Skill | Use |\n|---|---|\n'; i=1; while [ "$i" -le "$1" ]; do printf '| `%s%02d` | x |\n' "$2" "$i"; i=$((i + 1)); done; }
# check: runs check-routes.sh in $H; sets out and rc
check() { out=$(sh "$H/scripts/check-routes.sh" 2>&1); rc=$?; }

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
  mkdir -p "$H/scripts" "$H/references/domains"; cp "$REPO/helpmekaito/scripts/check-routes.sh" "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$REPO/helpmekaito/scripts/kaito-routes.mjs" "$H/scripts/"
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

# The repo itself once effects, growth and research are bundles; before that, a scratch copy where they are.
test_real_catalog_routes_ok() {
  mk_home; root=$(routes_root)
  out=$(sh "$root/helpmekaito/scripts/check-routes.sh") || { echo "$out"; exit 1; }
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

# A SKILL.md inside a skill's folder is a guide read by path: it keeps its own name but still needs one
test_nested_skill_guides_keep_their_names() {
  mk_home; R="$(mktemp -d)/repo"; mkdir -p "$R"
  cp -R "$REPO/tools" "$R/"; mkdir -p "$R/helpmekaito/scripts"; cp "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$R/helpmekaito/scripts/"
  mkdir -p "$R/solo/subskills/space"
  printf -- '---\nname: solo\ndescription: d\n---\n' > "$R/solo/SKILL.md"
  printf -- '---\nname: solo-style-space\ndescription: d\n---\n' > "$R/solo/subskills/space/SKILL.md"
  (cd "$R" && node tools/validate-skills.mjs . >/dev/null 2>"$HOME/err"); assert_eq "$?" 0 guide_ok
  printf -- '---\ndescription: d\n---\n' > "$R/solo/subskills/space/SKILL.md"
  (cd "$R" && node tools/validate-skills.mjs . >/dev/null 2>"$HOME/err"); assert_eq "$?" 1 guide_needs_name
  grep -q 'solo/subskills/space/SKILL.md' "$HOME/err" || { cat "$HOME/err"; exit 1; }
}

test_check_routes_counts_bundle_members_as_routed() {
  mk_home; mk_repo; mk_bundle "$R" grp a b c; skill "$R/solo"
  printf '| Skill | Use |\n|---|---|\n| `solo` | s |\n| [grp](../bundles/grp.md) | the family |\n' > "$H/references/domains/engineering.md"
  check; assert_eq "$rc" 0 rc; echo "$out" | grep -qx 'routes ok' || { echo "$out"; exit 1; }
  # no index file on disk: the members come from bundle.json
  assert_no "$H/references/bundles"
}

test_check_routes_fails_on_a_skill_with_no_route() {
  mk_home; mk_repo; mk_bundle "$R" grp a b; skill "$R/solo"; skill "$R/loose"
  printf '| Skill | Use |\n|---|---|\n| `solo` | s |\n' > "$H/references/domains/engineering.md"
  check; assert_eq "$rc" 1 rc
  for n in a b; do echo "$out" | grep -qx "unmapped skill: $n (domain engineering)" || { echo "$out"; exit 1; }; done
  echo "$out" | grep -q "^unmapped skill: loose (no domain row names it" || { echo "$out"; exit 1; }
  # linking the bundle routes its members, not the loose skill
  printf '| [grp](../bundles/grp.md) | the family |\n' >> "$H/references/domains/engineering.md"
  check; assert_eq "$rc" 1 rc2
  echo "$out" | grep -q '^unmapped skill: loose' || { echo "$out"; exit 1; }
  if echo "$out" | grep -q '^unmapped skill: [ab] '; then echo "$out"; exit 1; fi
}

# Members come from bundle.json, not from a generated index that may be stale or absent.
test_check_routes_ignores_generated_index_markdown() {
  mk_home; mk_repo; mk_bundle "$R" grp a; skill "$R/zz"
  mkdir -p "$H/references/bundles"
  printf '# grp\n\nFrom test.\n\n| Use when the user wants to | Skill |\n|---|---|\n| a | `a` |\n| zz | `zz` |\n' > "$H/references/bundles/grp.md"
  printf '| Skill | Use |\n|---|---|\n| [grp](../bundles/grp.md) | the family |\n' > "$H/references/domains/engineering.md"
  check; assert_eq "$rc" 1 rc
  echo "$out" | grep -q '^unmapped skill: zz ' || { echo "$out"; exit 1; }
}

# A bundle member is routed only from a table of its own declared domain.
test_check_routes_member_needs_its_own_domain_table() {
  mk_home; mk_repo; mk_bundle "$R" grp a@engineering b@engineering c@motion
  printf '| Skill | Use |\n|---|---|\n| [grp](../bundles/grp.md) | the family |\n' > "$H/references/domains/engineering.md"
  printf '| Skill | Use |\n|---|---|\n| `other` | x |\n' > "$H/references/domains/motion.md"
  skill "$R/other"
  check; assert_eq "$rc" 1 wrong_domain
  echo "$out" | grep -qx 'unmapped skill: c (domain motion)' || { echo "$out"; exit 1; }
  if echo "$out" | grep -q 'unmapped skill: [ab] '; then echo "$out"; exit 1; fi
  # a link from the member's own domain fixes it
  printf '| [grp](../bundles/grp.md) | the family |\n' >> "$H/references/domains/motion.md"
  check; assert_eq "$rc" 0 linked; echo "$out" | grep -qx 'routes ok' || { echo "$out"; exit 1; }
}

test_check_routes_row_in_the_wrong_domain_does_not_route_a_member() {
  mk_home; mk_repo; mk_bundle "$R" grp a@engineering
  printf '| Skill | Use |\n|---|---|\n| `a` | x |\n' > "$H/references/domains/motion.md"
  printf '| Skill | Use |\n|---|---|\n| `filler` | x |\n' > "$H/references/domains/engineering.md"; skill "$R/filler"
  check; assert_eq "$rc" 1 rc
  echo "$out" | grep -qx 'unmapped skill: a (domain engineering)' || { echo "$out"; exit 1; }
  # a row in its own domain routes it, with no bundle link
  printf '| `a` | x |\n' >> "$H/references/domains/engineering.md"
  check; assert_eq "$rc" 1 double  # now a double route with u.md and no overlap rule
  echo "$out" | grep -q '^double route: a is in rows of engineering.md and motion.md' || { echo "$out"; exit 1; }
}

# Removing the effects link from pages.md leaves its page types reachable only from visual-styles.
test_check_routes_real_tree_needs_the_effects_link_in_pages() {
  mk_home; root=$(routes_root) || exit 1
  node "$REPO/tests/fixtures/routes/scratch-tree.mjs" "$root" "$HOME/rt" || exit 1
  grep -q '../bundles/effects.md' "$HOME/rt/helpmekaito/references/domains/pages.md" || { echo "  pages.md has no effects link"; exit 1; }
  grep -v '../bundles/effects.md' "$HOME/rt/helpmekaito/references/domains/pages.md" > "$HOME/pages.md" && mv "$HOME/pages.md" "$HOME/rt/helpmekaito/references/domains/pages.md"
  out=$(sh "$HOME/rt/helpmekaito/scripts/check-routes.sh" 2>&1); assert_eq "$?" 1 rc
  echo "$out" | grep -q '^unmapped skill: product-proof-saas (domain pages)$' || { echo "$out"; exit 1; }
  if echo "$out" | grep -q '^unmapped skill: glass-dark-ui'; then echo "$out"; exit 1; fi
}

test_check_routes_fails_on_a_row_linking_a_missing_bundle() {
  mk_home; mk_repo; skill "$R/solo"
  printf '| Skill | Use |\n|---|---|\n| `solo` | s |\n| [ghost](../bundles/ghost.md) | nothing |\n' > "$H/references/domains/t.md"
  check; assert_eq "$rc" 1 rc
  echo "$out" | grep -qx 'missing bundle: t.md links bundle ghost, which does not exist' || { echo "$out"; exit 1; }
}

test_check_routes_caps_a_domain_table_at_15_rows() {
  mk_home; mk_repo
  i=1; while [ "$i" -le 16 ]; do skill "$R/s$(printf %02d $i)"; i=$((i + 1)); done
  rows 15 s > "$H/references/domains/t.md"
  # the 16th skill sits in a second file so only t.md is measured
  printf '| `s16` | x |\n' > "$H/references/domains/u.md"
  check; assert_eq "$rc" 0 fifteen; echo "$out" | grep -qx 'routes ok' || { echo "$out"; exit 1; }
  rows 16 s > "$H/references/domains/t.md"; rm "$H/references/domains/u.md"
  check; assert_eq "$rc" 1 sixteen
  echo "$out" | grep -q '^domain over cap: t.md has 16 skill rows, the most is 15' || { echo "$out"; exit 1; }
}

test_check_routes_fails_on_a_double_route_without_a_rule() {
  mk_home; mk_repo; skill "$R/dup"
  printf '| Skill | Use |\n|---|---|\n| `dup` | one |\n' > "$H/references/domains/t.md"
  printf '| Skill | Use |\n|---|---|\n| `dup` | two |\n' > "$H/references/domains/u.md"
  check; assert_eq "$rc" 1 rc
  echo "$out" | grep -q '^double route: dup is in rows of t.md and u.md and no overlap rule mentions it' || { echo "$out"; exit 1; }
  # an overlap rule in either file settles it
  printf -- '\n- `dup` here is the quick one; the other table has the long one.\n' >> "$H/references/domains/u.md"
  check; assert_eq "$rc" 0 rule; echo "$out" | grep -qx 'routes ok' || { echo "$out"; exit 1; }
  # prose that is not an overlap rule does not
  printf '| Skill | Use |\n|---|---|\n| `dup` | two |\n\nMentions `dup` in a paragraph.\n' > "$H/references/domains/u.md"
  check; assert_eq "$rc" 1 prose
}

test_check_routes_double_route_reviewed_list() {
  mk_home; mk_repo; skill "$R/shot-judge"
  printf '| Skill | Use |\n|---|---|\n| `shot-judge` | a |\n' > "$H/references/domains/t.md"
  printf '| Skill | Use |\n|---|---|\n| `shot-judge` | b |\n' > "$H/references/domains/u.md"
  check; assert_eq "$rc" 0 rc; echo "$out" | grep -qx 'routes ok' || { echo "$out"; exit 1; }
  grep -q "'shot-judge': '[^']\{12,\}'" "$REPO/helpmekaito/scripts/kaito-routes.mjs" || { echo "  reviewed entry needs a reason"; exit 1; }
}

test_domain_tables_stay_within_the_cap() {
  for f in "$REPO"/helpmekaito/references/domains/*.md; do
    n=$(awk '/^\|/ { if (!t) { t = 1; next } if ($0 ~ /^\|[-: |]+\|?$/) next; c++; next } { t = 0 } END { print c + 0 }' "$f")
    [ "$n" -le 15 ] || { echo "  $(basename "$f") has $n rows"; exit 1; }
  done
}

test_router_describes_the_bundle_index_step() {
  f="$REPO/helpmekaito/SKILL.md"
  grep -qF '../bundles/<b>.md' "$f" || { echo "  router does not describe bundle links"; exit 1; }
  grep -qF 'never a second per part' "$f" || { echo "  router lacks the one-index rule"; exit 1; }
  [ "$(wc -c < "$f" | tr -d ' ')" -le 6500 ] || { echo "  router grew past 6500 bytes"; exit 1; }
}

# ---- fixtures: prompt, domain, skill

test_route_fixtures_cover_the_domains() {
  mk_home; root=$(routes_root) || exit 1
  node -e '
    const fs = require("fs"), root = process.argv[1];
    const fx = JSON.parse(fs.readFileSync(root + "/tests/fixtures/routes/prompts.json", "utf8"));
    const domains = ["writing", "frontend", "motion", "interface-rules", "visual-styles", "pages", "seo-marketing", "go-to-market", "video", "media", "engineering", "research", "business"];
    if (!Array.isArray(fx) || fx.length < 60) throw new Error("need at least 60 fixtures, have " + fx.length);
    const skills = new Set(require("child_process").execFileSync("node", [process.argv[2], root], { encoding: "utf8" }).split("\n").filter(Boolean).map((p) => p.split("/").pop()));
    skills.add("gstack");
    const gs = fs.readdirSync(root + "/gstack", { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name);
    const seen = new Set();
    for (const f of fx) {
      if (Object.keys(f).sort().join() !== "domain,prompt,skill") throw new Error("keys: " + JSON.stringify(f));
      if (!domains.includes(f.domain)) throw new Error("domain: " + f.domain);
      if (!skills.has(f.skill) && !gs.includes(f.skill)) throw new Error("no such skill: " + f.skill);
      if (seen.has(f.prompt)) throw new Error("duplicate prompt: " + f.prompt);
      seen.add(f.prompt);
    }
    for (const d of domains) if (fx.filter((f) => f.domain === d).length < 4) throw new Error("too few fixtures for " + d);
  ' "$root" "$REPO/helpmekaito/scripts/kaito-catalog.mjs" || exit 1
}

# Without any model: the expected skill is reachable from its domain in at most three reads (router, domain table,
# one bundle index), the three families are reached through their index, and the overhead stays under the ceiling.
test_route_fixtures_reach_the_skill_in_three_reads() {
  mk_home; root=$(routes_root) || exit 1
  args=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1] + "/tests/fixtures/routes/prompts.json", "utf8")).map((f) => f.skill + "@" + f.domain).join(" "))' "$root")
  # shellcheck disable=SC2086
  json=$(node "$root/tools/measure-route.mjs" --json $args) ; rc=$?
  [ "$rc" = 0 ] || [ "$rc" = 1 ] || { echo "$json"; exit 1; }  # 1 is the ceiling; the check below names the routes
  printf '%s' "$json" | KNOWN="$REPO/tests/fixtures/routes/over-ceiling.txt" FIX="$root/tests/fixtures/routes/prompts.json" node -e '
    const fs = require("fs");
    const routes = JSON.parse(fs.readFileSync(0, "utf8"))[0].routes;
    const fx = JSON.parse(fs.readFileSync(process.env.FIX, "utf8"));
    const known = new Set(fs.readFileSync(process.env.KNOWN, "utf8").split("\n").filter((l) => l && !l.startsWith("#")));
    const ids = new Set(fx.map((f) => f.skill + "@" + f.domain));
    for (const k of known) if (!ids.has(k)) throw new Error("over-ceiling.txt names a route that is not a fixture: " + k);
    if (routes.length !== fx.length) throw new Error("routes " + routes.length + " fixtures " + fx.length);
    const bundled = {};
    routes.forEach((r, i) => {
      const f = fx[i], id = f.skill + "@" + f.domain;
      if (r.skill !== f.skill || r.domain !== f.domain) throw new Error("route " + id + " resolved to " + r.skill + "@" + r.domain);
      if (r.reads < 2 || r.reads > 3) throw new Error(id + ": " + r.reads + " reads");
      const bundle = r.parts.find((p) => p.part === "bundle");
      if ((r.reads === 3) !== (bundle.bytes > 0)) throw new Error(id + ": reads and bundle part disagree");
      if (r.reads === 3) { const b = bundle.detail.split(" ")[0]; bundled[b] = (bundled[b] || 0) + 1; }
      const o = r.parts.find((p) => p.part === "overhead").tokens;
      if (o > 5000 && !known.has(id)) throw new Error(id + ": " + o + " tokens of overhead, ceiling 5000");
    });
    for (const b of ["effects", "growth", "research"]) if (!(bundled[b] >= 5)) throw new Error("fewer than 5 fixtures reach " + b + " through its index: " + JSON.stringify(bundled));
  ' || exit 1
}

# ---- measure-route: the bundle index is a third read

# mt_tree: $T with the router, the route scripts, the real measure-route, a bundle of three and one loose skill
mt_tree() {
  T="$HOME/mt"; mkdir -p "$T/tools" "$T/helpmekaito/scripts" "$T/helpmekaito/references/domains"
  cp "$REPO/tools/measure-route.mjs" "$T/tools/"
  cp "$REPO/helpmekaito/scripts/kaito-routes.mjs" "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$T/helpmekaito/scripts/"
  cp "$REPO/helpmekaito/SKILL.md" "$T/helpmekaito/"
  skill "$T/solo"
  mkdir -p "$T/grp"; for m in m1 m2 m3; do skill "$T/grp/$m"; done
  printf '%s\n' '{"name":"grp","source":"https://example.test/grp","license":"MIT","skills":[{"name":"m1","domain":"engineering","use":"use the first one"},{"name":"m2","domain":"engineering","use":"use the second one"},{"name":"m3","domain":"engineering","use":"use the third one"}]}' > "$T/grp/bundle.json"
  printf '| Skill | Use |\n|---|---|\n| `solo` | s |\n| [grp](../bundles/grp.md) | the family |\n' > "$T/helpmekaito/references/domains/engineering.md"
}
mt() { node "$T/tools/measure-route.mjs" --json "$@"; }
part() { node -e 'const r = JSON.parse(require("fs").readFileSync(0, "utf8"))[0].routes[0]; const p = r.parts.find((x) => x.part === process.argv[1]); console.log(process.argv[2] === "reads" ? r.reads : process.argv[2] === "detail" ? p.detail : p.bytes)' "$1" "$2"; }

test_measure_route_counts_a_bundle_member_as_three_reads() {
  mk_home; mt_tree
  assert_eq "$(mt m2 | part bundle reads)" 3 reads
  assert_eq "$(mt solo | part bundle reads)" 2 solo_reads
  assert_eq "$(mt solo | part bundle bytes)" 0 solo_bytes
  # no generated index: estimated from the three use lines
  d=$(mt m2 | part bundle detail); case "$d" in "grp index (estimated from 3 use lines)") ;; *) echo "  $d"; exit 1 ;; esac
  est=$(mt m2 | part bundle bytes); [ "$est" -gt 100 ] || { echo "  estimate $est"; exit 1; }
  # the overhead counts it
  a=$(mt m2 | part overhead bytes); b=$(mt solo | part overhead bytes)
  [ "$a" -gt "$b" ] || { echo "  overhead $a vs $b"; exit 1; }
  # text output prints the reads
  node "$T/tools/measure-route.mjs" m2 | grep -qx '  reads: 3 (router, engineering table, bundle index)' || exit 1
}

test_measure_route_uses_the_generated_index_when_present() {
  mk_home; mt_tree
  mkdir -p "$T/helpmekaito/references/bundles"
  head -c 900 /dev/zero | tr '\0' 'x' > "$T/helpmekaito/references/bundles/grp.md"
  assert_eq "$(mt m1 | part bundle bytes)" 900 bytes
  d=$(mt m1 | part bundle detail); assert_eq "$d" "grp index (generated file)" detail
}

test_measure_route_domain_suffix_and_unreachable() {
  mk_home; mt_tree
  assert_eq "$(mt m3@engineering | part domain bytes)" "$(wc -c < "$T/helpmekaito/references/domains/engineering.md" | tr -d ' ')" suffix
  node "$T/tools/measure-route.mjs" m3@writing > /dev/null 2>&1; assert_eq "$?" 2 unreachable
  node "$T/tools/measure-route.mjs" m3@nowhere > /dev/null 2>&1; assert_eq "$?" 2 no_domain
}

test_measure_route_exits_1_over_the_ceiling() {
  mk_home; mt_tree
  mt solo > /dev/null; assert_eq "$?" 0 under
  { echo; printf -- '- '; head -c 30000 /dev/zero | tr '\0' 'y'; echo; } >> "$T/helpmekaito/references/domains/engineering.md"
  out=$(mt solo); assert_eq "$?" 1 over
  printf '%s' "$out" | grep -q '"overhead_ok": false' || { echo "$out"; exit 1; }
}

# ---- route-eval: parsing and scoring, with a fake model

# fake model: reads the step text on stdin, answers from an oracle {task: [step1, step2, step3]}, logs each step
mk_fake_model() {
  cat > "$HOME/fake.mjs" <<'JS'
import { appendFileSync, readFileSync } from 'node:fs';
const [, , oracleFile, logFile] = process.argv;
const oracle = JSON.parse(readFileSync(oracleFile, 'utf8'));
const input = readFileSync(0, 'utf8');
const step = Number(/^STEP (\d) of 3/.exec(input)[1]);
const task = /\nTask: (.*)\n$/.exec(input)[1];
appendFileSync(logFile, `${step}\t${task}\n`);
appendFileSync(`${logFile}.${step}`, `${input}\n=====\n`);
const answer = oracle[task];
if (!answer) process.exit(3);
process.stdout.write(`${answer[step - 1] ?? ''}\n`);
JS
  cat > "$HOME/oracle.json" <<'JSON'
{
  "p landing": ["pages", "landing-page"],
  "p schema": ["seo-marketing", "growth", "schema"],
  "p cro": ["seo-marketing", "I would pick `cro` here."],
  "p lint": ["engineering", "review"],
  "p member": ["visual-styles", "effects", "container-lines"],
  "p cross": ["pages", "landing-page"]
}
JSON
  cat > "$HOME/fixtures.json" <<'JSON'
[
  {"prompt": "p landing", "domain": "pages", "skill": "landing-page"},
  {"prompt": "p schema", "domain": "seo-marketing", "skill": "schema"},
  {"prompt": "p cro", "domain": "seo-marketing", "skill": "cro"},
  {"prompt": "p lint", "domain": "research", "skill": "wiki-lint"},
  {"prompt": "p member", "domain": "visual-styles", "skill": "corner-diagonals"},
  {"prompt": "p broken", "domain": "media", "skill": "music"},
  {"prompt": "p cross", "domain": "research", "skill": "landing-page"}
]
JSON
  FAKE="node $HOME/fake.mjs $HOME/oracle.json $HOME/calls.log"
}

test_route_eval_needs_a_command() {
  mk_home
  out=$(node "$REPO/tools/route-eval.mjs" 2>&1); assert_eq "$?" 2 rc
  echo "$out" | grep -q '^usage: route-eval.mjs --cmd' || { echo "$out"; exit 1; }
  node "$REPO/tools/route-eval.mjs" --cmd '' > /dev/null 2>&1; assert_eq "$?" 2 empty
  node "$REPO/tools/route-eval.mjs" --cmd true --bogus > /dev/null 2>&1; assert_eq "$?" 2 unknown_option
  for f in "$REPO/tools/route-eval.mjs"; do
    if grep -Eqi 'anthropic|openai|api[_-]?key|@[a-z-]+/sdk' "$f"; then echo "  route-eval holds a vendor or key reference"; exit 1; fi
  done
}

test_route_eval_scores_a_fake_model() {
  mk_home; root=$(routes_root) || exit 1; mk_fake_model
  out=$(node "$root/tools/route-eval.mjs" --cmd "$FAKE" --fixtures "$HOME/fixtures.json" --root "$root" 2> /dev/null); assert_eq "$?" 0 rc
  echo "$out" | grep -qx 'accuracy: 3/7 (42.9%)' || { echo "$out"; exit 1; }
  echo "$out" | grep -qx 'domain accuracy: 4/7 (57.1%)' || { echo "$out"; exit 1; }
  echo "$out" | grep -qx 'skill accuracy: 4/7 (57.1%)' || { echo "$out"; exit 1; }
  echo "$out" | grep -qx 'command errors: 1' || { echo "$out"; exit 1; }
  echo "$out" | grep -Eq '^  pages +1/1 +100.0%$' || { echo "$out"; exit 1; }
  echo "$out" | grep -Eq '^  seo-marketing +2/2 +100.0%$' || { echo "$out"; exit 1; }
  echo "$out" | grep -Eq '^  research +0/2 +0.0%$' || { echo "$out"; exit 1; }
  echo "$out" | grep -Eq '^  visual-styles +0/1 +0.0%$' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^  expected wiki-lint, chosen review (research; domain engineering): p lint$' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^  expected corner-diagonals, chosen container-lines (visual-styles; wrong skill): p member$' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^  expected landing-page, chosen landing-page (research; domain pages): p cross$' || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^  expected music, chosen (error) (media; step 1 failed: exit 3): p broken$' || { echo "$out"; exit 1; }
}

test_route_eval_builds_what_the_router_reads() {
  mk_home; root=$(routes_root) || exit 1; mk_fake_model
  node "$root/tools/route-eval.mjs" --cmd "$FAKE" --fixtures "$HOME/fixtures.json" --root "$root" > /dev/null 2>&1
  # calls: landing 2, schema 3, cro 2, lint 2, member 3, broken 1, cross 2
  assert_eq "$(wc -l < "$HOME/calls.log" | tr -d ' ')" 15 calls
  tab=$(printf '\t')
  assert_eq "$(grep -c "^3$tab" "$HOME/calls.log")" 2 index_steps
  grep -q "^3${tab}p schema$" "$HOME/calls.log" || exit 1
  if grep -q "^3${tab}p cro$" "$HOME/calls.log"; then echo "  a row answer read an index"; exit 1; fi
  # step 1 is the router's domain list; the table and the index never show up before their step
  grep -q '`interface-rules`: exact type' "$HOME/calls.log.1" || { echo "  no domain list in step 1"; exit 1; }
  if grep -q '^# Page types' "$HOME/calls.log.1"; then echo "  table in step 1"; exit 1; fi
  grep -q '^# Page types' "$HOME/calls.log.2" || { echo "  no pages table in step 2"; exit 1; }
  grep -q '^# SEO and marketing' "$HOME/calls.log.2" || { echo "  no seo table in step 2"; exit 1; }
  if grep -q '^| Use when the user wants to | Skill |' "$HOME/calls.log.2"; then echo "  index in step 2"; exit 1; fi
  grep -q '^# growth' "$HOME/calls.log.3" || { echo "  no growth index in step 3"; exit 1; }
  grep -q '^# effects' "$HOME/calls.log.3" || { echo "  no effects index in step 3"; exit 1; }
  if grep -q '^# research' "$HOME/calls.log.3"; then echo "  a second index"; exit 1; fi
}

test_route_eval_json_min_and_limits() {
  mk_home; root=$(routes_root) || exit 1; mk_fake_model
  json=$(node "$root/tools/route-eval.mjs" --cmd "$FAKE" --fixtures "$HOME/fixtures.json" --root "$root" --json 2> /dev/null) || exit 1
  printf '%s' "$json" | node -e '
    const r = JSON.parse(require("fs").readFileSync(0, "utf8"));
    if (r.total !== 7 || r.correct !== 3 || r.accuracy !== 42.9 || r.errors !== 1) throw new Error("totals");
    if (r.domain_accuracy !== 57.1 || r.skill_accuracy !== 57.1) throw new Error("split accuracy");
    if (r.misses.length !== 4 || r.misses[0].expected !== "wiki-lint" || r.misses[0].chosen !== "review") throw new Error("misses");
    if (r.per_domain.find((d) => d.domain === "pages").correct !== 1) throw new Error("per domain");' || { echo "$json"; exit 1; }
  node "$root/tools/route-eval.mjs" --cmd "$FAKE" --fixtures "$HOME/fixtures.json" --root "$root" --min 43 > /dev/null 2>&1; assert_eq "$?" 1 under_min
  node "$root/tools/route-eval.mjs" --cmd "$FAKE" --fixtures "$HOME/fixtures.json" --root "$root" --min 42.9 > /dev/null 2>&1; assert_eq "$?" 0 at_min
  out=$(node "$root/tools/route-eval.mjs" --cmd "$FAKE" --fixtures "$HOME/fixtures.json" --root "$root" --domain pages 2> /dev/null)
  echo "$out" | grep -qx 'accuracy: 1/1 (100.0%)' || { echo "$out"; exit 1; }
  out=$(node "$root/tools/route-eval.mjs" --cmd "$FAKE" --fixtures "$HOME/fixtures.json" --root "$root" --limit 2 2> /dev/null)
  echo "$out" | grep -qx 'accuracy: 2/2 (100.0%)' || { echo "$out"; exit 1; }
}

test_route_eval_command_that_ignores_stdin() {
  # A prompt larger than the pipe buffer makes the EPIPE certain when the command exits without reading.
  mk_home; root=$(routes_root) || exit 1
  node -e 'process.stdout.write(JSON.stringify([{ prompt: "p".repeat(1 << 20), domain: "pages", skill: "landing-page" }]))' > "$HOME/f.json"
  out=$(node "$root/tools/route-eval.mjs" --cmd 'echo no idea' --fixtures "$HOME/f.json" --root "$root" --json 2> /dev/null); assert_eq "$?" 0 rc
  echo "$out" | grep -q '"errors": 0' || { echo "$out" | cut -c1-300; exit 1; }
  out=$(node "$root/tools/route-eval.mjs" --cmd 'exit 3' --fixtures "$HOME/f.json" --root "$root" --json 2> /dev/null)
  echo "$out" | grep -q '"errors": 1' || { echo "$out" | cut -c1-300; exit 1; }
}
test_route_eval_misses_that_name_nothing_valid() {
  mk_home; root=$(routes_root) || exit 1
  printf '[{"prompt": "p", "domain": "pages", "skill": "landing-page"}]\n' > "$HOME/f.json"
  out=$(node "$root/tools/route-eval.mjs" --cmd 'echo no idea' --fixtures "$HOME/f.json" --root "$root" 2> /dev/null); assert_eq "$?" 0 rc
  echo "$out" | grep -q '^accuracy: 0/1 (0.0%)$' || { echo "$out"; exit 1; }
  echo "$out" | grep -q 'expected landing-page, chosen (no domain) (pages; step 1: no listed name in the answer): p' || { echo "$out"; exit 1; }
  printf '[{"prompt": "p", "domain": "pages", "skill": "x"}, {"prompt": "q", "domain": "nowhere", "skill": "y"}]\n' > "$HOME/bad.json"
  node "$root/tools/route-eval.mjs" --cmd true --fixtures "$HOME/bad.json" --root "$root" > /dev/null 2>&1; assert_eq "$?" 2 bad_fixture
}
