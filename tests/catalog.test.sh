#!/bin/sh
. "$(dirname "$0")/lib.sh"
BUILD="$REPO/tools/build-catalog.mjs"
MOVE="$REPO/tools/move-skills.mjs"

# A fictional tree under the temp home. Two flat skills move into bundle "alpha", one stays standalone, bundle
# "beta" is already in place. A real skill file has a name and a description.
skill() {  # skill <path> <name>
  mkdir -p "$HOME/t/$1"
  printf -- '---\nname: %s\ndescription: Use when the user wants to do the %s thing. More words.\n---\nbody\n' "$2" "$2" > "$HOME/t/$1/SKILL.md"
}
mk_tree() {
  mk_home; T="$HOME/t"; mkdir -p "$T/tools" "$T/helpmekaito/references/domains" "$T/docs"
  skill one one; skill two two; skill solo solo; skill beta/three three
  printf 'LICENSE text\n' > "$T/one/LICENSE"; printf 'LICENSE text\n' > "$T/two/LICENSE"
  printf '{"name":"beta","source":"local","license":"MIT","skills":["three"]}\n' > "$T/beta/bundle.json"
  printf '{"bundles":{"alpha":["one","two"],"beta":null},"standalone":["solo"]}\n' > "$T/tools/bundle-map.json"
  printf '{"one":{"domain":"writing","use":"tidy one"},"two":{"domain":"frontend","use":"sketch two"},"three":{"domain":"writing","use":"read three"},"solo":{"domain":"business","use":"run solo"}}\n' > "$T/tools/skill-use.json"
  printf '{"alpha":{"source":"[fake/alpha](https://example.test/alpha) v1","license":"Apache-2.0"}}\n' > "$T/tools/bundle-sources.json"
  printf '# Fixture\n\nIntro stays.\n\n<!-- kaito:begin skills -->\nold\n<!-- kaito:end skills -->\n\nOutro stays.\n' > "$T/README.md"
  printf '# Licenses\n\nHand text stays.\n\n<!-- kaito:begin upstream-bundles -->\n<!-- kaito:end upstream-bundles -->\n\nMiddle.\n\n<!-- kaito:begin kaito-bundles -->\n<!-- kaito:end kaito-bundles -->\n' > "$T/THIRD_PARTY_LICENSES.md"
  printf 'See [two](../two/SKILL.md) and [license](../LICENSE). Also `../one/SKILL.md` and `../solo/SKILL.md`.\n' > "$T/two/notes.md"
  printf 'Doc links [solo](../solo/SKILL.md) and [two](../two/SKILL.md).\n' > "$T/docs/guide.md"
  printf 'Root links [two](two/SKILL.md) and [web](https://example.test/two/SKILL.md).\n' > "$T/ROOT.md"
  printf 'x\n' > "$T/LICENSE"
}
moved() { node "$MOVE" --root "$T"; }

test_move_groups_skills_and_writes_manifests() {
  mk_tree; moved > "$HOME/out" || { cat "$HOME/out"; exit 1; }
  assert_file "$T/alpha/one/SKILL.md"; assert_file "$T/alpha/two/SKILL.md"; assert_file "$T/solo/SKILL.md"
  assert_no "$T/one"; assert_no "$T/two"
  assert_eq "$(node -e 'const b=require(process.argv[1]);console.log(b.name,b.source,b.license,b.skills.map(s=>s.name+":"+s.domain+":"+s.use).join("|"))' "$T/alpha/bundle.json")" \
    "alpha [fake/alpha](https://example.test/alpha) v1 Apache-2.0 one:writing:tidy one|two:frontend:sketch two" alpha
  assert_eq "$(node -e 'console.log(JSON.stringify(require(process.argv[1])))' "$T/tools/standalone.json")" '{"skills":[{"name":"solo","domain":"business","use":"run solo"}]}' standalone
  assert_eq "$(node -e 'console.log(require(process.argv[1]).skills[0].use)' "$T/beta/bundle.json")" "read three" beta_refreshed
}

test_move_keeps_one_identical_license_per_bundle() {
  mk_tree; printf 'other license\n' > "$T/solo/LICENSE"; moved > /dev/null || exit 1
  assert_eq "$(cat "$T/alpha/LICENSE")" "LICENSE text" bundle_level
  assert_no "$T/alpha/one/LICENSE"; assert_no "$T/alpha/two/LICENSE"
  assert_eq "$(cat "$T/solo/LICENSE")" "other license" untouched
}

test_move_keeps_differing_licenses_beside_their_skills() {
  mk_tree; printf 'a different text\n' > "$T/two/LICENSE"; moved > /dev/null || exit 1
  assert_no "$T/alpha/LICENSE"
  assert_eq "$(cat "$T/alpha/one/LICENSE")" "LICENSE text" one
  assert_eq "$(cat "$T/alpha/two/LICENSE")" "a different text" two
}

test_move_fixes_relative_links() {
  mk_tree; moved > /dev/null || exit 1
  assert_eq "$(cat "$T/alpha/two/notes.md")" 'See [two](../two/SKILL.md) and [license](../../LICENSE). Also `../one/SKILL.md` and `../../solo/SKILL.md`.' siblings_and_root
  assert_eq "$(cat "$T/docs/guide.md")" 'Doc links [solo](../solo/SKILL.md) and [two](../alpha/two/SKILL.md).' doc
  assert_eq "$(cat "$T/ROOT.md")" 'Root links [two](alpha/two/SKILL.md) and [web](https://example.test/two/SKILL.md).' root_doc
}

test_move_is_safe_to_rerun() {
  mk_tree; moved > /dev/null || exit 1
  cp -R "$T" "$HOME/before"
  node "$MOVE" --root "$T" > "$HOME/out" || { cat "$HOME/out"; exit 1; }
  diff -r "$HOME/before" "$T" > /dev/null || { diff -r "$HOME/before" "$T"; exit 1; }
  # a changed use line is picked up, source and license stay
  printf '{"one":{"domain":"motion","use":"tidy one again"},"two":{"domain":"frontend","use":"sketch two"},"three":{"domain":"writing","use":"read three"},"solo":{"domain":"business","use":"run solo"}}\n' > "$T/tools/skill-use.json"
  node "$MOVE" --root "$T" > /dev/null || exit 1
  assert_eq "$(node -e 'const b=require(process.argv[1]);console.log(b.license, b.skills[0].domain, b.skills[0].use)' "$T/alpha/bundle.json")" "Apache-2.0 motion tidy one again" refreshed
}

test_move_refuses_an_unmapped_skill_and_a_missing_use_line() {
  mk_tree; skill stray stray
  if node "$MOVE" --root "$T" > "$HOME/out" 2>&1; then echo "accepted stray"; exit 1; fi
  grep -q 'not in tools/bundle-map.json: stray' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  assert_file "$T/one/SKILL.md"
  rm -rf "$T/stray"
  printf '{"one":{"domain":"writing","use":"tidy one"}}\n' > "$T/tools/skill-use.json"
  if node "$MOVE" --root "$T" > "$HOME/out" 2>&1; then echo "accepted missing use"; exit 1; fi
  grep -q 'no entry in tools/skill-use.json for: two' "$HOME/out" || { cat "$HOME/out"; exit 1; }
}

test_build_writes_indexes_and_keeps_hand_text() {
  mk_tree; moved > /dev/null || exit 1
  node "$BUILD" "$T" > "$HOME/out" || { cat "$HOME/out"; exit 1; }
  idx="$T/helpmekaito/references/bundles"
  assert_file "$idx/alpha.md"; assert_file "$idx/beta.md"
  assert_eq "$(sed -n 1,2p "$idx/alpha.md")" "# alpha
Source: fake/alpha v1" head
  grep -qx '## writing' "$idx/alpha.md" && grep -qx '## frontend' "$idx/alpha.md" || { cat "$idx/alpha.md"; exit 1; }
  assert_eq "$(grep -c '^|' "$idx/alpha.md")" 6 rows_only_use_and_name
  assert_eq "$(wc -l < "$idx/beta.md" | tr -d ' ')" 6 compact
  grep -qF '| tidy one | `one` |' "$idx/alpha.md" || { cat "$idx/alpha.md"; exit 1; }
  assert_eq "$(cat "$idx/beta.md" | grep -c '^## ')" 0 one_domain_no_headings
  grep -qF '| Use when the user wants to | Skill |' "$idx/beta.md" || exit 1
  grep -q '^Intro stays\.$' "$T/README.md" && grep -q '^Outro stays\.$' "$T/README.md" || { cat "$T/README.md"; exit 1; }
  grep -qF '| [`one`](alpha/one/) | tidy one |' "$T/README.md" || { cat "$T/README.md"; exit 1; }
  grep -qF '| [`solo`](solo/) | run solo |' "$T/README.md" || { cat "$T/README.md"; exit 1; }
  ! grep -qx old "$T/README.md" || { echo "old block kept"; exit 1; }
  grep -q '^Hand text stays\.$' "$T/THIRD_PARTY_LICENSES.md" || exit 1
  grep -qF '| `alpha/one`, `alpha/two` | [fake/alpha](https://example.test/alpha) v1 | Apache-2.0, also in [alpha/LICENSE](alpha/LICENSE) |' "$T/THIRD_PARTY_LICENSES.md" || { cat "$T/THIRD_PARTY_LICENSES.md"; exit 1; }
}

test_build_check_names_stale_files() {
  mk_tree; moved > /dev/null || exit 1
  node "$BUILD" "$T" > /dev/null || exit 1
  out=$(node "$BUILD" --check "$T") || { echo "$out"; exit 1; }
  assert_eq "$out" "catalog ok" fresh
  printf 'hand edit\n' >> "$T/helpmekaito/references/bundles/alpha.md"
  if node "$BUILD" --check "$T" > "$HOME/out" 2>&1; then echo "accepted a stale index"; exit 1; fi
  grep -q 'out of date: helpmekaito/references/bundles/alpha.md' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  node "$BUILD" "$T" > /dev/null || exit 1
  sed 's/tidy one/tidy one differently/' "$T/alpha/bundle.json" > "$T/alpha/b.json" && mv "$T/alpha/b.json" "$T/alpha/bundle.json"
  if node "$BUILD" --check "$T" > "$HOME/out" 2>&1; then echo "accepted a stale README"; exit 1; fi
  grep -q 'out of date: README.md' "$HOME/out" && grep -q 'out of date: helpmekaito/references/bundles/alpha.md' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  # --check writes nothing
  grep -qF 'tidy one differently' "$T/README.md" && { echo "check wrote the README"; exit 1; }
  node "$BUILD" "$T" > /dev/null && node "$BUILD" --check "$T" > /dev/null || exit 1
}

test_build_removes_the_index_of_a_dropped_bundle() {
  mk_tree; moved > /dev/null || exit 1
  node "$BUILD" "$T" > /dev/null || exit 1
  printf '# gone\n' > "$T/helpmekaito/references/bundles/gone.md"
  if node "$BUILD" --check "$T" > "$HOME/out" 2>&1; then echo "accepted a leftover index"; exit 1; fi
  grep -q 'out of date: helpmekaito/references/bundles/gone.md' "$HOME/out" || { cat "$HOME/out"; exit 1; }
  node "$BUILD" "$T" > /dev/null || exit 1
  assert_no "$T/helpmekaito/references/bundles/gone.md"
}

test_build_needs_its_markers() {
  mk_tree; moved > /dev/null || exit 1
  printf '# Fixture\n' > "$T/README.md"
  if node "$BUILD" "$T" > "$HOME/out" 2>&1; then echo "accepted a README without markers"; exit 1; fi
  grep -q 'README.md: missing' "$HOME/out" || { cat "$HOME/out"; exit 1; }
}

test_build_escapes_a_pipe_in_a_use_line() {
  mk_tree; printf '{"one":{"domain":"writing","use":"tidy a|b"},"two":{"domain":"frontend","use":"sketch two"},"three":{"domain":"writing","use":"read three"},"solo":{"domain":"business","use":"run solo"}}\n' > "$T/tools/skill-use.json"
  moved > /dev/null || exit 1; node "$BUILD" "$T" > /dev/null || exit 1
  grep -qF '| tidy a\|b | `one` |' "$T/helpmekaito/references/bundles/alpha.md" || { cat "$T/helpmekaito/references/bundles/alpha.md"; exit 1; }
}

test_catalog_accepts_objects_and_strings_and_skips_store_links() {
  mk_home; T="$HOME/t"; skill alpha/one one; skill alpha/two two; skill flat flat
  printf '{"name":"alpha","source":"s","license":"MIT","skills":["one",{"name":"two","domain":"writing","use":"tidy two"}]}\n' > "$T/alpha/bundle.json"
  ln -s alpha/one "$T/one"; ln -s alpha/two "$T/two"
  out=$(node "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$T" | sort | tr '\n' ' ')
  assert_eq "$out" "alpha/one alpha/two flat " paths
  assert_eq "$(node "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$T" two)" "alpha/two" lookup
  printf '{"name":"alpha","source":"s","license":"MIT","skills":[{"name":"one","domain":"nope"}]}\n' > "$T/alpha/bundle.json"
  if node "$REPO/helpmekaito/scripts/kaito-catalog.mjs" "$T" > "$HOME/out" 2>&1; then echo "accepted a bad domain"; exit 1; fi
  grep -q 'unknown domain "nope"' "$HOME/out" || { cat "$HOME/out"; exit 1; }
}
