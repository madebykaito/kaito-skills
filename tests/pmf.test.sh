#!/bin/sh
# pmf-research: init, generate, finding check/add and status through a fake pmf-skill. No uv, no network.
. "$(dirname "$0")/lib.sh"
PMF="$REPO/pmf/pmf-research/scripts/pmf.py"
FX="$REPO/tests/fixtures/pmf"
OWNER="$REPO/tests/fixtures/business/owners/lumen-tea"

setup() {
  command -v python3 >/dev/null || { echo "skip: no python3"; exit 0; }
  mk_home
  C="$HOME/campaign"; mkdir -p "$C"
  PMF_SKILL_CMD="$FX/fake-pmf-skill.sh"; PMF_FAKE_LOG="$HOME/fake.log"; export PMF_SKILL_CMD PMF_FAKE_LOG
}
pmf() { python3 "$PMF" "$@"; }
# edit_finding <in> <out> <python statements on f>
edit_finding() {
  python3 - "$1" "$2" "$3" <<'E'
import json, sys
f = json.load(open(sys.argv[1]))
exec(sys.argv[3])
json.dump(f, open(sys.argv[2], "w"))
E
}
generated() {
  pmf init --campaign "$C" --product "Lumen Tea" --from "$OWNER" > /dev/null || exit 1
  pmf generate --campaign "$C" > "$HOME/gen" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
}

test_pmf_init_without_owner_names_gaps_and_generate_refuses() {
  setup
  pmf init --campaign "$C" --product "Lumen Tea" > "$HOME/res" || exit 1
  assert_file "$C/pmf/pmf-skill.yaml"
  assert_no "$C/pmf/product-context.md"
  grep -q '^gap=value_prop' "$HOME/res" && grep -q '^gap=segments' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q 'short_id: "lumen-tea"' "$C/pmf/pmf-skill.yaml" || exit 1
  grep -q '^# gap: value_prop' "$C/pmf/pmf-skill.yaml" || exit 1
  pmf generate --campaign "$C" > "$HOME/res" 2>&1; assert_eq "$?" 3 "gaps left"
  assert_no "$HOME/fake.log"
}

test_pmf_init_from_owner_prefills_and_refuses_overwrite() {
  setup
  pmf init --campaign "$C" --product "Lumen Tea" --from "$OWNER" > "$HOME/res" || exit 1
  ! grep -q '^gap=' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  Y="$C/pmf/pmf-skill.yaml"
  grep -q 'value_prop: "A small Darjeeling tea company' "$Y" || { cat "$Y"; exit 1; }
  grep -q 'id: "the-careful-home-drinker"' "$Y" && grep -q 'id: "the-gift-buyer"' "$Y" || { cat "$Y"; exit 1; }
  assert_eq "$(grep -c 'is_primary: true' "$Y")" 1 "one primary"
  ! grep -qi 'not for us\|wholesale' "$Y" || { echo "  non-fit section became a segment"; exit 1; }
  grep -q 'First Flush Tin, 100 g: 850 INR per tin' "$C/pmf/product-context.md" || exit 1
  cp "$Y" "$HOME/before"
  pmf init --campaign "$C" --product "Other" > /dev/null 2>&1; assert_eq "$?" 3 "config exists"
  cmp -s "$Y" "$HOME/before" || { echo "  config overwritten"; exit 1; }
}

test_pmf_init_owner_missing_files_are_gaps() {
  setup
  mkdir -p "$HOME/owner"; cp "$OWNER/brand.md" "$HOME/owner/"
  pmf init --campaign "$C" --product "Lumen Tea" --from "$HOME/owner" > "$HOME/res" || exit 1
  grep -q '^gap=segments: icp.md missing' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q '^note=offers.json missing' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q 'segments: \[\]' "$C/pmf/pmf-skill.yaml" || exit 1
}

test_pmf_usage_errors() {
  setup
  pmf init --campaign "$HOME/nope" --product "Lumen Tea" > /dev/null 2>&1; assert_eq "$?" 2 "no campaign"
  pmf init --campaign "$C" --product "42" > /dev/null 2>&1; assert_eq "$?" 2 "bad product id"
  pmf generate --campaign "$C" > /dev/null 2>&1; assert_eq "$?" 2 "no config"
  pmf finding add --campaign "$C" --file x.json > /dev/null 2>&1; assert_eq "$?" 2 "no collector"
}

test_pmf_generate_runs_generate_then_validate() {
  setup; generated
  grep -q "^skill=$C/pmf/pmf-lumen-tea$" "$HOME/gen" || { cat "$HOME/gen"; exit 1; }
  grep -q '^validate=ok' "$HOME/gen" || exit 1
  grep -q '^collectors=communities,competitors,market-behavior,search-trends$' "$HOME/gen" || { cat "$HOME/gen"; exit 1; }
  head -1 "$HOME/fake.log" | grep -q "^generate --config $C/pmf/pmf-skill.yaml --output $C/pmf$" || { cat "$HOME/fake.log"; exit 1; }
  sed -n 2p "$HOME/fake.log" | grep -q "^validate --package $C/pmf/pmf-lumen-tea$" || { cat "$HOME/fake.log"; exit 1; }
  FAKE_PMF_FAIL=validate pmf generate --campaign "$C" > /dev/null 2> "$HOME/err"; assert_eq "$?" 1 "validate fails"
  grep -q 'fake validate failed' "$HOME/err" || exit 1
}

test_pmf_tool_not_found() {
  setup
  pmf init --campaign "$C" --product "Lumen Tea" --from "$OWNER" > /dev/null || exit 1
  PMF_SKILL_CMD="$HOME/no-such-tool" pmf generate --campaign "$C" > /dev/null 2>&1; assert_eq "$?" 4 "missing tool"
  # with no override and no uv on PATH: exit 4 that names uv
  mkdir "$HOME/bin"; ln -s "$(python3 -c 'import sys; print(sys.executable)')" "$HOME/bin/python3"
  env -u PMF_SKILL_CMD PATH="$HOME/bin" "$HOME/bin/python3" "$PMF" generate --campaign "$C" > /dev/null 2> "$HOME/err"; assert_eq "$?" 4 "no uv"
  grep -q 'install uv' "$HOME/err" || { cat "$HOME/err"; exit 1; }
}

test_pmf_finding_check_accepts_sourced() {
  setup; generated
  pmf finding check "$FX/communities-ok.json" --campaign "$C" > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^finding=ok' "$HOME/res" && grep -q '^collector=communities' "$HOME/res" && grep -q '^sourced_claims=2' "$HOME/res" || { cat "$HOME/res"; exit 1; }
}

test_pmf_finding_check_refuses() {
  setup; generated
  F="$FX/communities-ok.json"; B="$HOME/bad.json"
  refused() {  # refused <python edit> <expected stderr text>
    edit_finding "$F" "$B" "$1"
    pmf finding check "$B" --campaign "$C" > /dev/null 2> "$HOME/err"; assert_eq "$?" 3 "$2"
    grep -q "$2" "$HOME/err" || { cat "$HOME/err"; exit 1; }
  }
  refused 'f["sources"][0]["url"] = None' 'needs the http(s) URL'
  refused 'del f["sources"][0]["url"]' 'missing url'
  refused 'del f["sources"][0]["observed_date"]' 'missing observed_date'
  refused 'f["sources"][0]["observed_date"] = "yesterday"' 'is not a YYYY-MM-DD date'
  refused 'f["sources"][0]["observed_date"] = "2999-01-01"' 'after the run date'
  refused 'f["communities"][0]["source_ids"] = ["ghost"]' "'ghost' is not in sources"
  refused 'f["communities"][0]["source_ids"] = []' 'no source; mark it unverified'
  refused 'f["communities"][0]["evidence_signals"][0]["source_ids"] = []' 'evidence with no source'
  refused 'f["communities"][0]["message_angle"]["wording_or_angle"] = "Buyers want provenance"' 'word for word'
  refused 'f["run"]["task"] = "pricing"' 'not a collector'
  refused 'f["communities"][0]["extra"] = 1' 'unknown field extra'
  # an unsourced claim is allowed only when marked unverified, and is not counted
  edit_finding "$F" "$B" '
c = dict(f["communities"][0]); c["id"] = "hearsay"; c["source_ids"] = []; c["evidence_signals"] = []
c["quality_gate"] = {"status": "watchlist_candidate", "reason_codes": ["unsourced"], "decision_usefulness": "low", "notes": "unverified"}
f["communities"].append(c)'
  pmf finding check "$B" --campaign "$C" > "$HOME/res" 2> "$HOME/err" || { cat "$HOME/err"; exit 1; }
  grep -q '^unverified_claims=1' "$HOME/res" && grep -q '^sourced_claims=2' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  printf '{' > "$B"; pmf finding check "$B" --campaign "$C" > /dev/null 2>&1; assert_eq "$?" 3 "bad json"
  pmf finding check "$HOME/none.json" --campaign "$C" > /dev/null 2>&1; assert_eq "$?" 2 "no file"
}

test_pmf_finding_check_needs_generated_skill() {
  setup
  pmf init --campaign "$C" --product "Lumen Tea" --from "$OWNER" > /dev/null || exit 1
  pmf finding check "$FX/communities-ok.json" --campaign "$C" > /dev/null 2> "$HOME/err"; assert_eq "$?" 1 "no skill"
  grep -q 'run generate first' "$HOME/err" || exit 1
}

test_pmf_finding_add_numbers_and_status() {
  setup; generated
  pmf status --campaign "$C" > "$HOME/res" || exit 1
  grep -q '^missing=communities,competitors,market-behavior,search-trends$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  for n in 1 2 3; do
    pmf finding add --collector communities --file "$FX/communities-ok.json" --campaign "$C" > "$HOME/add$n" || exit 1
  done
  D="$C/pmf/findings"
  grep -q "^finding=$D/communities-2026-12-01.json$" "$HOME/add1" || { cat "$HOME/add1"; exit 1; }
  grep -q "^finding=$D/communities-2026-12-01-2.json$" "$HOME/add2" || { cat "$HOME/add2"; exit 1; }
  assert_file "$D/communities-2026-12-01-3.json"
  python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$D/communities-2026-12-01.json" || exit 1
  pmf finding add --collector competitors --file "$FX/communities-ok.json" --campaign "$C" > /dev/null 2>&1; assert_eq "$?" 3 "wrong collector"
  edit_finding "$FX/communities-ok.json" "$HOME/bad.json" 'f["sources"][0]["url"] = ""'
  pmf finding add --collector communities --file "$HOME/bad.json" --campaign "$C" > /dev/null 2>&1; assert_eq "$?" 3 "bad finding"
  assert_eq "$(ls "$D" | wc -l | tr -d ' ')" 3 "only checked findings stored"
  edit_finding "$FX/communities-ok.json" "$HOME/new.json" 'f["run"]["run_date"] = "2026-12-05"; f["sources"][0]["observed_date"] = "2026-12-04"'
  pmf finding add --collector communities --file "$HOME/new.json" --campaign "$C" > /dev/null || exit 1
  pmf status --campaign "$C" > "$HOME/res" || exit 1
  grep -q '^collector=communities findings=4 latest=2026-12-05 age_days=[0-9][0-9]*$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q '^missing=competitors,market-behavior,search-trends$' "$HOME/res" || { cat "$HOME/res"; exit 1; }
  grep -q "^skill=$C/pmf/pmf-lumen-tea$" "$HOME/res" || { cat "$HOME/res"; exit 1; }
}

test_pmf_finding_size_cap() {
  setup; generated
  edit_finding "$FX/communities-ok.json" "$HOME/big.json" 'f["sources"][0]["notes"] = "x" * 70000'
  pmf finding check "$HOME/big.json" --campaign "$C" > /dev/null 2> "$HOME/err"; assert_eq "$?" 3 "too big"
  grep -q 'keep a finding under' "$HOME/err" || exit 1
}
