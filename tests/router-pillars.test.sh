#!/bin/sh
. "$(dirname "$0")/lib.sh"
CP="$REPO/tools/check-pillars.mjs"
MR="$REPO/tools/measure-route.mjs"

# fm_skill <dir> <frontmatter lines...>: writes <dir>/SKILL.md with that frontmatter
fm_skill() {
  d=$1; shift; mkdir -p "$d"
  { echo ---; echo "name: $(basename "$d")"; echo "description: d"; for l in "$@"; do echo "$l"; done; echo ---; echo body; } > "$d/SKILL.md"
}

test_check_pillars_passes_on_repo() {
  out=$(node "$CP") || { echo "$out"; exit 1; }
  echo "$out" | grep -q '^pillars ok ([1-9][0-9]* skills keyed, [0-9]* files, [1-9][0-9]* tmpl pairs)$' || { echo "$out"; exit 1; }
}

test_check_pillars_accepts_good_keys() {
  mk_home
  fm_skill "$HOME/r/a" 'pillars: [entities, voice]'
  fm_skill "$HOME/r/b" 'pillars: [prompt-log]'
  fm_skill "$HOME/r/c"
  out=$(node "$CP" "$HOME/r") || { echo "$out"; exit 1; }
  assert_eq "$out" 'pillars ok (2 skills keyed, 3 files, 0 tmpl pairs)' counts
}

test_check_pillars_fails_on_bad_value() {
  mk_home
  fm_skill "$HOME/r/a" 'pillars: [entities, tone]'
  if out=$(node "$CP" "$HOME/r" 2>&1); then echo "accepted a bad value: $out"; exit 1; fi
  echo "$out" | grep -q 'a/SKILL.md: invalid pillar "tone"' || { echo "$out"; exit 1; }
  fm_skill "$HOME/s/a" 'pillars: [voice, voice]'
  if out=$(node "$CP" "$HOME/s" 2>&1); then echo "accepted a repeat: $out"; exit 1; fi
  echo "$out" | grep -q 'listed twice' || { echo "$out"; exit 1; }
  fm_skill "$HOME/t/a" 'pillars:' '  - voice'
  if out=$(node "$CP" "$HOME/t" 2>&1); then echo "accepted a block list: $out"; exit 1; fi
  echo "$out" | grep -q 'must be one line' || { echo "$out"; exit 1; }
}

test_check_pillars_fails_when_key_not_last() {
  mk_home
  fm_skill "$HOME/r/a" 'pillars: [voice]' 'allowed-tools: Bash'
  if out=$(node "$CP" "$HOME/r" 2>&1); then echo "accepted key not last: $out"; exit 1; fi
  echo "$out" | grep -q 'a/SKILL.md: pillars must be the last frontmatter line' || { echo "$out"; exit 1; }
}

test_check_pillars_fails_on_tmpl_mismatch() {
  mk_home
  fm_skill "$HOME/r/g" 'pillars: [prompt-log]'
  cp "$HOME/r/g/SKILL.md" "$HOME/r/g/SKILL.md.tmpl"
  out=$(node "$CP" "$HOME/r") || { echo "$out"; exit 1; }
  assert_eq "$out" 'pillars ok (1 skills keyed, 2 files, 1 tmpl pairs)' pair
  fm_skill "$HOME/r/g" 'pillars: [entities, prompt-log]'
  if out=$(node "$CP" "$HOME/r" 2>&1); then echo "accepted a mismatch: $out"; exit 1; fi
  echo "$out" | grep -q 'g/SKILL.md.tmpl: pillars \[prompt-log\] but the generated SKILL.md has \[entities, prompt-log\]' || { echo "$out"; exit 1; }
}

# Every gstack template and its generated SKILL.md carry the same pillars line, or neither has one.
test_tmpl_and_generated_agree() {
  n=0
  for t in "$REPO"/gstack/*/SKILL.md.tmpl; do
    g="${t%.tmpl}"; [ -f "$g" ] || continue
    a=$(awk 'NR==1{next} /^---/{exit} /^pillars:/' "$t"); b=$(awk 'NR==1{next} /^---/{exit} /^pillars:/' "$g")
    [ "$a" = "$b" ] || { echo "  $t: '$a' vs '$b'"; exit 1; }
    [ -z "$a" ] || n=$((n + 1))
  done
  [ "$n" -ge 4 ] || { echo "  only $n keyed gstack pairs"; exit 1; }
}

test_measure_route_output_shape() {
  out=$(node "$MR" cold-email) || { echo "$out"; exit 1; }
  echo "$out" | sed -n 1p | grep -qx '== current (working tree)' || { echo "$out"; exit 1; }
  for p in hook router domain bundle pillars overhead skill total; do
    echo "$out" | grep -Eq "^  $p +[0-9]+ bytes +[0-9]+ tokens  " || { echo "  no $p line"; echo "$out"; exit 1; }
  done
  json=$(node "$MR" --json cold-email frontend-design) || exit 1
  printf '%s' "$json" | node -e '
    const r = JSON.parse(require("fs").readFileSync(0, "utf8"));
    const want = "hook,router,domain,bundle,pillars,overhead,skill,total";
    if (r.length !== 1 || r[0].routes.length !== 2) throw new Error("routes");
    for (const route of r[0].routes) {
      if (route.parts.map((p) => p.part).join() !== want) throw new Error("parts " + route.skill);
      for (const p of route.parts) if (p.tokens !== Math.round(p.bytes / 4)) throw new Error("tokens " + p.part);
      const sum = route.parts.slice(0, 5).reduce((n, p) => n + p.bytes, 0);
      if (route.parts[5].bytes !== sum) throw new Error("overhead sum");
      if (route.reads !== 2) throw new Error("reads " + route.skill + " " + route.reads);
    }' || { echo "$json"; exit 1; }
  if node "$MR" no-such-skill-here > /dev/null 2>&1; then echo "accepted an unknown skill"; exit 1; fi
}

# The baseline needs the v1.8.1 tag; a shallow CI clone has no tags, so this checks it only when present.
test_measure_route_baseline() {
  git -C "$REPO" rev-parse --verify --quiet 'v1.8.1^{commit}' > /dev/null || { echo "skip: no v1.8.1 tag in this clone"; return 0; }
  json=$(node "$MR" --baseline --json cold-email) || { echo "$json"; exit 1; }
  printf '%s' "$json" | node -e '
    const r = JSON.parse(require("fs").readFileSync(0, "utf8"));
    if (r.length !== 2 || r[0].source !== "baseline (v1.8.1)" || !r[1].source.startsWith("current")) throw new Error("sources");
    const [old, now] = r.map((s) => s.routes[0]);
    if (old.layout !== "old" || now.layout !== "pillars") throw new Error("layouts");
    const ov = (r) => r.parts.find((p) => p.part === "overhead").bytes;
    if (!(ov(now) < ov(old))) throw new Error("overhead did not drop");' || { echo "$json"; exit 1; }
}

test_route_overhead_under_ceiling() {
  json=$(node "$MR" --json cold-email frontend-design systematic-debugging) || { node "$MR" cold-email frontend-design systematic-debugging; exit 1; }
  printf '%s' "$json" | node -e '
    const r = JSON.parse(require("fs").readFileSync(0, "utf8"))[0].routes;
    for (const route of r) {
      const o = route.parts.find((p) => p.part === "overhead");
      if (o.tokens > 5000) throw new Error(`${route.skill}: ${o.tokens} tokens of overhead`);
      if (route.layout !== "pillars") throw new Error(`${route.skill}: router does not load pillars`);
    }' || exit 1
}

test_router_size_cap() {
  n=$(wc -c < "$REPO/helpmekaito/SKILL.md" | tr -d ' ')
  [ "$n" -le 6500 ] || { echo "  helpmekaito/SKILL.md is $n bytes, cap 6500"; exit 1; }
  f="$REPO/helpmekaito/SKILL.md"
  for s in 'pillars load --skill' '--after-hook' 'if no hook printed' 'It records the route' 'telemetry end --session' 'pillars-setup.md' 'stop after two failed attempts'; do
    grep -qF -- "$s" "$f" || { echo "  router lacks: $s"; exit 1; }
  done
  # every reference the router links exists
  for l in $(grep -o '](references/[a-z/-]*\.md' "$f" | sed 's/^](//'); do assert_file "$REPO/helpmekaito/$l"; done
}

test_setup_reference_covers_new_user() {
  f="$REPO/helpmekaito/references/pillars-setup.md"
  for s in 'pillars init' 'pillars set' '--inferred' 'pillars gaps' 'pillars confirm' 'pillars migrate' 'backup --label pre-pillars'; do
    grep -qF -- "$s" "$f" || { echo "  pillars-setup.md lacks: $s"; exit 1; }
  done
}
