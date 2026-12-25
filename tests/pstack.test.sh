#!/bin/sh
. "$(dirname "$0")/lib.sh"
# The two bundles adapted from pstack: the router can load every skill, and nothing still assumes Cursor.

skills_in() { for f in "$REPO/pstack"/*/SKILL.md "$REPO/pstack-verify"/*/SKILL.md; do echo "$f"; done; }

test_pstack_skills_are_loadable_by_the_router() {
  mk_home; mkdir -p "$KAITO_HOME/store"; n=0
  cp -R "$REPO/pstack" "$REPO/pstack-verify" "$KAITO_HOME/store/"
  for f in $(skills_in); do
    s=$(basename "$(dirname "$f")"); n=$((n + 1))
    sh "$REPO/helpmekaito/scripts/kaito-path.sh" "$s" > /dev/null 2>&1; assert_eq "$?" 0 "$s"
    sh "$REPO/helpmekaito/scripts/kaito-path.sh" "$s" --host codex > /dev/null 2>&1; assert_eq "$?" 0 "$s codex"
  done
  assert_eq "$n" 29 count
}

test_pstack_text_names_no_cursor_only_thing() {
  hits=$(grep -rnE 'subagent_type|generalPurpose|AskQuestion|poteto|pstack-models|cursor-team-kit|agent-transcripts|~/\.cursor|\*\*unslop\*\*|principle skill|claude-(opus|fable)-[0-9]|gemini-[0-9]' "$REPO/pstack" "$REPO/pstack-verify" --include='*.md')
  [ -z "$hits" ] || { echo "$hits"; exit 1; }
}

test_pstack_links_resolve() {
  node -e '
    const fs = require("fs"), path = require("path"); let bad = 0;
    const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).forEach((e) => { const p = path.join(d, e.name);
      if (e.isDirectory()) return walk(p);
      if (!p.endsWith(".md") || p.includes("feature-map-example")) return;
      for (const m of fs.readFileSync(p, "utf8").matchAll(/\]\((?!https?:|#)([^)#]+)[^)]*\)/g))
        if (!fs.existsSync(path.join(d, m[1]))) { console.log(p + ": " + m[1]); bad = 1; } });
    process.argv.slice(1).forEach(walk); process.exit(bad);' "$REPO/pstack" "$REPO/pstack-verify" || exit 1
}

test_pstack_costly_skills_ask_first() {
  for s in arena swarm; do
    grep -q 'wait for a yes' "$REPO/pstack/$s/SKILL.md" || { echo "  $s does not ask"; exit 1; }
    grep -q '^description: .*asks first unless the user named it' "$REPO/pstack/$s/SKILL.md" || { echo "  $s description"; exit 1; }
  done
  for s in prompt-eval no-prose; do grep -q 'wait for a yes' "$REPO/pstack-verify/$s/SKILL.md" || { echo "  $s does not ask"; exit 1; }; done
}

test_pstack_principles_table_matches_the_text() {
  P="$REPO/pstack/principles"
  rows=$(grep -c '^| [A-Z]' "$P/SKILL.md"); heads=$(cat "$P"/references/*.md | grep -c '^## ')
  assert_eq "$((rows - 4))" 23 rows  # four table headers
  assert_eq "$heads" 23 entries
  cat "$P"/references/*.md | sed -n 's/^## //p' | while IFS= read -r t; do
    grep -qF "| $t |" "$P/SKILL.md" || { echo "  not in the table: $t"; exit 1; }
  done || exit 1
}

test_decision_log_escapes_cells() {
  mk_home; L="$REPO/pstack/show-me-your-work/scripts/log.sh"
  bash "$L" "$HOME/d/log.tsv" frame '=1+1' "two	tabs" 'abc123' green || exit 1
  bash "$L" "$HOME/d/log.tsv" frame second why ev ok || exit 1
  assert_eq "$(wc -l < "$HOME/d/log.tsv" | tr -d ' ')" 3 lines
  assert_eq "$(sed -n 2p "$HOME/d/log.tsv" | cut -f3-4)" "'=1+1	two tabs" cells
  bash "$L" "$HOME/d/log.tsv" too few 2>/dev/null; assert_eq "$?" 1 usage
}

test_statechart_starts_without_its_upstream_tests() {
  mk_home; C="$REPO/pstack-verify/statechart/scripts"
  [ -x "$C/statechart" ] || { echo "  not executable"; exit 1; }
  [ ! -e "$C/test" ] || { echo "  upstream tests are vendored"; exit 1; }
  # a missing file is a usage error, found before anything is downloaded
  "$C/statechart" "$HOME/none.tla" > "$HOME/out" 2>&1; rc=$?
  assert_eq "$rc" 2 rc
  if grep -qi 'cannot find module' "$HOME/out"; then cat "$HOME/out"; exit 1; fi
}
