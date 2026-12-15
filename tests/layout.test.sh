#!/bin/sh
. "$(dirname "$0")/lib.sh"
LAYOUT="$REPO/tools/check-layout.mjs"

# Fictional fixture trees under the temp home. entry <name> <domain> <use>: one JSON skill entry.
entry() { printf '{"name":"%s","domain":"%s","use":"%s"}' "$1" "$2" "$3"; }
skill() { mkdir -p "$HOME/$1"; touch "$HOME/$1/SKILL.md"; }
bundle() { mkdir -p "$HOME/$1"; printf '{"name":"%s","source":"local","license":"MIT","skills":[%s]}\n' "$1" "$2" > "$HOME/$1/bundle.json"; }
standalone() { mkdir -p "$HOME/tools"; printf '{"skills":[%s]}\n' "$1" > "$HOME/tools/standalone.json"; }
expect_fail() {  # expect_fail <message>: the layout check fails and prints the message
  if out=$(node "$LAYOUT" "$HOME" 2>&1); then echo "accepted: $1"; exit 1; fi
  echo "$out" | grep -qF "$1" || { echo "$out"; exit 1; }
}

test_real_layout() {
  out=$(node "$LAYOUT") || exit 1
  assert_eq "$out" "layout ok" layout
}

test_bundle_and_standalone_pass() {
  mk_home; skill demo/demo-one; skill demo/demo-two; skill solo
  bundle demo "$(entry demo-one writing 'tidy a draft'),$(entry demo-two frontend 'sketch a screen')"
  standalone "$(entry solo business 'run the lone job')"
  out=$(node "$LAYOUT" "$HOME") || { echo "$out"; exit 1; }
  assert_eq "$out" "layout ok" fixture
}

test_unlisted_top_level_skill_fails() {
  mk_home; skill demo/demo-one; skill loose
  bundle demo "$(entry demo-one writing 'tidy a draft')"
  standalone ''
  expect_fail 'skill loose is neither in a bundle nor in tools/standalone.json'
}

test_standalone_needs_a_folder() {
  mk_home; skill demo/demo-one
  bundle demo "$(entry demo-one writing 'tidy a draft')"
  standalone "$(entry ghost business 'haunt the build')"
  expect_fail 'ghost has no folder with a SKILL.md'
}

test_skill_in_bundle_and_standalone_fails() {
  mk_home; skill demo/demo-one
  bundle demo "$(entry demo-one writing 'tidy a draft')"
  standalone "$(entry demo-one writing 'tidy a draft again')"
  expect_fail 'demo-one is in tools/standalone.json and in demo/demo-one'
}

test_bundle_requires_skill_file() {
  mk_home; mkdir -p "$HOME/demo/demo-one/SKILL.md"
  bundle demo "$(entry demo-one writing 'tidy a draft')"
  standalone ''
  expect_fail 'missing skill'
}

test_skill_needs_domain_and_use() {
  mk_home; skill demo/demo-one; skill demo/demo-two
  bundle demo '"demo-one",{"name":"demo-two","domain":"writing"}'
  standalone ''
  if out=$(node "$LAYOUT" "$HOME" 2>&1); then echo "accepted"; exit 1; fi
  echo "$out" | grep -qF 'demo-one needs a domain' || { echo "$out"; exit 1; }
  echo "$out" | grep -qF 'demo-one needs a use line' || { echo "$out"; exit 1; }
  echo "$out" | grep -qF 'demo-two needs a use line' || { echo "$out"; exit 1; }
}

test_unknown_domain_fails() {
  mk_home; skill demo/demo-one
  bundle demo "$(entry demo-one cooking 'stir a pot')"
  standalone ''
  expect_fail 'unknown domain "cooking"'
}

test_use_line_rules() {
  mk_home; skill demo/demo-one; skill demo/demo-two
  bundle demo "$(entry demo-one writing 'tidy a draft'),$(entry demo-two writing 'tidy a draft')"
  standalone ''
  expect_fail 'use line shared by demo-one, demo-two'
  long=$(printf 'x%.0s' $(seq 1 111))
  bundle demo "$(entry demo-one writing "$long"),$(entry demo-two writing 'tidy a draft')"
  expect_fail 'use must be one line of at most 110 characters'
  exact=$(printf 'x%.0s' $(seq 1 110))
  bundle demo "$(entry demo-one writing "$exact"),$(entry demo-two writing 'tidy a draft')"
  out=$(node "$LAYOUT" "$HOME") || { echo "$out"; exit 1; }
  assert_eq "$out" "layout ok" boundary
}

test_router_domain_is_for_helpmekaito() {
  mk_home; skill demo/demo-one; skill helpmekaito
  bundle demo "$(entry demo-one router 'route a task')"
  standalone "$(entry helpmekaito router 'route work to the right skill')"
  expect_fail 'demo-one: the router domain is only for helpmekaito'
}

test_flat_skill_with_a_bundle_manifest_fails() {
  mk_home; skill demo
  bundle demo "$(entry demo-one writing 'tidy a draft')"
  standalone ''
  expect_fail 'no root SKILL.md'
}
