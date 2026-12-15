#!/bin/sh
# Local skills: routing domain, record from the telemetry log, promote and demote, backup. Temp homes only, no network.
. "$(dirname "$0")/lib.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"
PR="$REPO/helpmekaito/scripts/kaito-project.sh"

setup() {
  mk_home
  HOME=$(cd "$HOME" && pwd -P); KAITO_HOME="$HOME/.kaito"; export HOME KAITO_HOME
  unset KAITO_MEM_SH KAITO_NOW KAITO_TODAY
  T="$KAITO_HOME/telemetry"; L="$KAITO_HOME/local-skills"; mkdir -p "$T"
  repo app
}
repo() { P="$HOME/$1"; mkdir -p "$P"; git -C "$P" init -q; S=$(mem slug); F="$KAITO_HOME/memory/projects/$S.md"; }
mem() { (cd "$P" && sh "$MEM" "$@"); }
skill() {  # skill <name> <description> [<extra frontmatter line>...]
  d="$P/.claude/skills/$1"; mkdir -p "$d"; sn=$1 sd=$2; shift 2
  { printf -- '---\nname: %s\ndescription: %s\n' "$sn" "$sd"; [ $# = 0 ] || printf '%s\n' "$@"; printf -- '---\nbody\n'; } > "$d/SKILL.md"
}
record() { sh "$PR" record "$P"; }
n=0
# ran <skill> <outcome or open> [<slug>] [<kind>]: one task in the log, routed as a local skill unless kind says else
ran() {
  n=$((n + 1)); k=${4:-local}; ks=""; [ "$k" = store ] || ks=",\"kinds\":{\"$1\":\"$k\"}"
  printf '{"t":"route","ts":"2026-12-%02dT10:00:00Z","sid":"s","seq":%s,"skill":"%s","slug":"%s"%s}\n' "$((n % 28 + 1))" "$n" "$1" "${3:-$S}" "$ks" >> "$T/routes.jsonl"
  [ "$2" = open ] || printf '{"t":"end","ts":"2026-12-28T10:00:00Z","sid":"s","seq":%s,"outcome":"%s","retries":0,"correction":""}\n' "$n" "$2" >> "$T/routes.jsonl"
}
names() { mem where --skills "$@" | sed -n 's/^[a-z]*_skill: \([^ ]*\) .*/\1/p' | tr '\n' ' '; }
promoted() { mem skills promote "$1" > /dev/null && mem skills promote "$1" --apply > /dev/null; }

test_domain_from_the_frontmatter() {
  setup
  skill top "Top level" 'domain: writing'
  skill nested "In metadata" 'metadata:' '  author: acme' '  domain: "seo-marketing"  # why'
  skill inline "Inline metadata" 'metadata: {author: acme, domain: video}'
  skill bad "Unknown domain" 'domain: cooking'
  skill none "No domain"
  out=$(record) || exit 1
  assert_eq "$(printf '%s\n' "$out" | sed -n '1,2p')" 'needs_domain: bad: Unknown domain
needs_domain: none: No domain' needs
  grep -qx "local_skill: top .claude/skills/top/SKILL.md Top level$(printf '\t')domain=writing" "$F" || { cat "$F"; exit 1; }
  out=$(mem where --skills) || exit 1
  for l in 'top .claude/skills/top/SKILL.md writing Top level' 'nested .claude/skills/nested/SKILL.md seo-marketing In metadata' \
    'inline .claude/skills/inline/SKILL.md video Inline metadata' 'bad .claude/skills/bad/SKILL.md Unknown domain'; do
    printf '%s\n' "$out" | grep -qx "local_skill: $l" || { echo "missing: $l"; echo "$out"; exit 1; }
  done
}

test_domain_by_command_survives_a_new_record() {
  setup; skill notes "Writes notes"; skill other "Other"; record > /dev/null || exit 1
  assert_eq "$(mem skills domain notes writing)" 'domain: notes writing' set
  mem skills domain notes cooking 2>/dev/null; assert_eq "$?" 2 bad_domain
  mem skills domain ghost writing 2>/dev/null; assert_eq "$?" 4 no_skill
  skill notes "Writes better notes"
  assert_eq "$(record | grep -c '^needs_domain: ')" 1 only_other
  grep -qx "local_skill: notes .claude/skills/notes/SKILL.md Writes better notes$(printf '\t')domain=writing" "$F" || { cat "$F"; exit 1; }
  skill notes "Writes better notes" 'domain: research'; record > /dev/null
  grep -q "^local_skill: notes .*$(printf '\t')domain=research\$" "$F" || { echo 'the frontmatter must win'; cat "$F"; exit 1; }
  assert_eq "$(grep -c '^brief_fp: ' "$F")" 1 fingerprint
  assert_eq "$(sh "$PR" changed "$P")" same same
}

test_old_lines_and_the_domain_filter() {
  setup; mkdir -p "$KAITO_HOME/memory/projects"
  printf '%s\n' 'local_skill: old .claude/skills/old/SKILL.md writing is what it does' 'local_skill: my skill .agents/skills/b/SKILL.md' > "$F"
  assert_eq "$(mem where --skills)" 'local_skill: old .claude/skills/old/SKILL.md writing is what it does
local_skill: my skill .agents/skills/b/SKILL.md' as_before
  mem skills domain 'my skill' motion > /dev/null || exit 1
  assert_eq "$(mem where --skills --domain motion | wc -l | tr -d ' ')" 2 match_and_unset
  assert_eq "$(mem where --skills --domain video)" 'local_skill: old .claude/skills/old/SKILL.md writing is what it does' unset_only
  mem where --skills --domain cooking 2>/dev/null; assert_eq "$?" 2 bad
  mem where --domain video 2>/dev/null; assert_eq "$?" 2 without_skills
  # finding 9: an old description that starts like a domain stays a description, and the line fits every domain
  printf '%s\n' 'local_skill: legacy .claude/skills/legacy/SKILL.md domain=writing tools for docs' > "$F"
  assert_eq "$(mem where --skills --domain video)" 'local_skill: legacy .claude/skills/legacy/SKILL.md domain=writing tools for docs' legacy_desc
  mem skills domain legacy research > /dev/null || exit 1
  assert_eq "$(mem where --skills --domain research)" 'local_skill: legacy .claude/skills/legacy/SKILL.md research domain=writing tools for docs' legacy_set
  assert_eq "$(mem where --skills --domain writing)" '' legacy_not_writing
}

test_stats_tolerate_bad_rows() {
  setup; skill notes "Notes"; record > /dev/null
  cat > "$T/routes.jsonl" <<EOT
{"t":"route","ts":"2026-12-01T10:00:00Z","sid":"a","seq":1,"skill":"notes","chain":["qa","notes"],"slug":"$S","kinds":{"notes":"local"}}
{"t":"end","ts":"2026-12-01T10:05:00Z","sid":"a","seq":1,"outcome":"missed"}
{"t":"end","ts":"2026-12-01T10:06:00Z","sid":"a","seq":1,"outcome":"done","retries":2,"correction":"use pnpm"}
{"t":"end","ts":"2026-12-01T10:07:00Z","sid":"a","seq":1,"outcome":"missed"}
{"t":"route","ts":"2026-12-03T10:00:00Z","sid":"a","seq":2,"skill":"notes","slug":"$S","kinds":{"notes":"local"}}
{"t":"end","ts":"2026-12-03T10:05:00Z","sid":"a","seq":2,"outcome":"failed","retries":"lots","correction":7}
{"t":"route","ts":"2026-12-02T10:00:00Z","sid":"a","seq":3,"skill":"notes","slug":"$S","kinds":{"notes":"local"}}
{"t":"end","ts":"2026-12-02T10:05:00Z","sid":"a","seq":3,"outcome":"missed"}
{"t":"route","ts":"never","sid":"a","seq":4,"skill":"notes","chain":"qa","slug":"$S","kinds":{"notes":"local"}}
{"t":"end","sid":"a","seq":4,"outcome":"great"}
{"t":"route","ts":"2026-12-04T10:00:00Z","sid":"b","seq":1,"skill":"notes","slug":"elsewhere"}
{"t":"route","ts":"2026-12-04T10:00:00Z","sid":"c","seq":1,"skill":"notes"}
{"t":"route","skill":"notes"}
{"t":"route","sid":"d","seq":1,"skill":{"x":1},"slug":"$S"}
{"t":"pillars","sid":"a"}
not json
[1,2]
null
{"t":"route","ts":"2026-12-0
EOT
  out=$(mem skills stats) || exit 1
  assert_eq "$(printf '%s\n' "$out" | tr -s ' ')" 'skill kind routed done partial failed abandoned open retries corrections last
notes local 4 1 0 1 0 2 2 1 2026-12-03
qa store 1 1 0 0 0 0 2 1 2026-12-01' table
  assert_eq "$(mem skills stats --repo --skill qa | wc -l | tr -d ' ')" 2 one_skill
  assert_eq "$(mem skills stats --all --json | node -e 'const r = JSON.parse(require("fs").readFileSync(0, "utf8")); console.log(r.map((x) => [x.skill, x.kind, x.routed, x.open].join(":")).join(" "))')" \
    'notes:local:4:2 notes:store:2:2 qa:store:1:0' all
  mem skills stats --all --repo 2>/dev/null; assert_eq "$?" 2 both
  rm "$T/routes.jsonl"
  assert_eq "$(mem skills stats)" 'skills stats: no routed tasks in this repo' empty
  assert_eq "$(mem skills stats --json)" '[]' empty_json
}

test_route_and_end_commands_feed_the_record() {
  setup; skill notes "Notes"; record > /dev/null
  for i in 1 2 3; do
    mem telemetry route --session "s-$i" --skill notes --kinds notes=local --tier haiku > /dev/null && mem telemetry end --session "s-$i" --outcome done --models 'haiku=1/1' > /dev/null || exit 1
  done
  assert_eq "$(mem where --skills)" 'local_skill: notes .claude/skills/notes/SKILL.md [ok 3/3] Notes' tagged
}

test_weak_rule_boundaries_and_order() {
  setup
  for s in fresh half none two weak strong; do skill "$s" "Does $s"; done; record > /dev/null
  for o in failed abandoned open open; do ran two "$o"; done       # two finished: too few to call weak
  for o in done failed partial; do ran weak "$o"; done             # 1/3
  for o in done done failed partial; do ran half "$o"; done        # exactly half
  for o in done done done done done failed; do ran strong "$o"; done
  ran fresh done
  for o in done done done; do ran weak "$o" another-repo; done     # another repo's tasks do not count here
  assert_eq "$(mem where --skills | sed 's/.*SKILL.md //')" '[ok 5/6] Does strong
[ok 2/4] Does half
[new 1/1] Does fresh
Does none
[new 0/2] Does two
[weak 1/3] Does weak' order
  ran weak done
  mem where --skills | grep -q '\[ok 2/4\] Does weak' || { mem where --skills; exit 1; }
  ran weak failed
  mem where --skills | grep -q '\[weak 2/5\] Does weak' || { mem where --skills; exit 1; }
}

test_promote_proposes_then_applies() {
  setup; skill notes "Writes notes" 'domain: writing'; record > /dev/null
  mkdir -p "$P/.claude/skills/notes/scripts"; printf '#!/bin/sh\necho hi\n' > "$P/.claude/skills/notes/scripts/run.sh"; chmod +x "$P/.claude/skills/notes/scripts/run.sh"
  mem skills promote notes --apply 2>/dev/null; assert_eq "$?" 1 no_proposal
  out=$(mem skills promote notes) || exit 1
  printf '%s\n' "$out" | grep -qx '  scripts/run.sh 18 bytes' || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -qx "to: $L/notes" || { echo "$out"; exit 1; }
  assert_no "$L"
  mem review list | grep -q "open promote notes: \"$L/notes\"" || { mem review list; exit 1; }
  echo more >> "$P/.claude/skills/notes/SKILL.md"
  mem skills promote notes --apply 2>/dev/null; assert_eq "$?" 1 changed_since
  assert_no "$L"
  mem skills promote notes > /dev/null || exit 1
  assert_eq "$(mem review list | grep -c promote)" 1 old_one_superseded
  mem skills promote notes --apply | grep -q '^promoted notes: 2 files' || exit 1
  cmp "$P/.claude/skills/notes/SKILL.md" "$L/notes/SKILL.md" || exit 1
  [ "$IS_WIN" = 1 ] || [ -x "$L/notes/scripts/run.sh" ] || exit 1
  assert_eq "$(ls -A "$L" | tr '\n' ' ')" '.index.json notes ' nothing_left
  mem skills promote notes --apply 2>/dev/null; assert_eq "$?" 1 used_up
  repo other
  assert_eq "$(mem where --skills --domain writing | sed -n 1p)" "user_skill: notes $L/notes/SKILL.md writing Writes notes" every_repo
  assert_eq "$(mem where --skills --domain video)" '' filtered
  mem skills domain notes video > /dev/null || exit 1
  assert_eq "$(names --domain video)" 'notes ' user_domain
}

test_review_apply_and_reject_a_promotion() {
  setup; skill notes "Notes"; skill plans "Plans"; record > /dev/null
  id=$(mem skills promote notes | sed -n 's/^proposal \(P[0-9a-f]*\): .*/\1/p')
  app=$P; repo other
  mem review apply "$id" | grep -qx "applied $id" || exit 1
  assert_file "$L/notes/SKILL.md"
  mem review show "$id" | grep -q '"status": "applied"' || exit 1
  P=$app; id=$(mem skills promote plans | sed -n 's/^proposal \(P[0-9a-f]*\): .*/\1/p')
  mem review reject "$id" > /dev/null || exit 1
  mem skills promote plans --apply 2>/dev/null; assert_eq "$?" 1 rejected
  assert_no "$L/plans"
}

test_promote_refuses_secrets_links_and_the_store() {
  setup; skill notes "Notes"; record > /dev/null; d="$P/.claude/skills/notes"
  key="sk-""abcdefghijklmnop1234567"
  printf 'one\ntwo %s\n' "$key" > "$d/setup.md"
  err=$(mem skills promote notes 2>&1); assert_eq "$?" 1 secret
  printf '%s\n' "$err" | grep -qx '  setup.md:2' || { echo "$err"; exit 1; }
  case "$err" in *"$key"*) echo 'the secret was printed'; exit 1 ;; esac
  assert_eq "$(mem review list)" 'review: no open proposals' none
  rm "$d/setup.md"; mem skills promote notes > /dev/null || exit 1
  echo "$key" > "$d/late.md"; mem skills promote notes --apply 2>/dev/null; assert_eq "$?" 1 late_secret
  rm "$d/late.md"
  ln -s "$HOME" "$d/out"; mem skills promote notes 2>/dev/null; assert_eq "$?" 1 link
  rm "$d/out"
  mkdir -p "$KAITO_HOME/store/helpmekaito"; : > "$KAITO_HOME/store/helpmekaito/SKILL.md"
  ln -s "$KAITO_HOME/store" "$L"
  mem skills promote notes --apply 2>/dev/null; assert_eq "$?" 1 store_link
  assert_no "$KAITO_HOME/store/notes"
  rm "$L"; mkdir "$HOME/away"; printf -- '---\nname: far\n---\n' > "$HOME/away/SKILL.md"; ln -s "$HOME/away" "$P/.claude/skills/far"; record > /dev/null
  mem skills promote far 2>/dev/null; assert_eq "$?" 1 outside
  mem skills promote ../notes 2>/dev/null; assert_eq "$?" 2 name
  mem skills promote ghost 2>/dev/null; assert_eq "$?" 4 unknown
}

test_demote_deletes_only_the_copy() {
  setup; skill notes "Notes"; record > /dev/null; promoted notes || exit 1
  mem skills demote notes | grep -qx '  SKILL.md [0-9]* bytes' || exit 1
  assert_file "$L/notes/SKILL.md"
  for b in .. . ../memory a/b .index.json; do mem skills demote "$b" --apply 2>/dev/null; assert_eq "$?" 2 "$b"; done
  mkdir "$HOME/keep"; : > "$HOME/keep/f"; ln -s "$HOME/keep" "$L/linked"; ln -s "$HOME/keep" "$L/notes/inner"
  mem skills demote linked --apply 2>/dev/null; assert_eq "$?" 4 linked_no_entry
  node -e 'const fs = require("fs"), f = process.argv[1], x = JSON.parse(fs.readFileSync(f, "utf8")); x.linked = {}; fs.writeFileSync(f, JSON.stringify(x))' "$L/.index.json"
  mem skills demote linked --apply 2>/dev/null; assert_eq "$?" 1 linked
  node -e 'const fs = require("fs"), f = process.argv[1], x = JSON.parse(fs.readFileSync(f, "utf8")); delete x.linked; fs.writeFileSync(f, JSON.stringify(x))' "$L/.index.json"
  mem skills demote notes --apply | grep -qx 'demoted notes: deleted' || exit 1
  assert_no "$L/notes"; assert_file "$HOME/keep/f"; assert_file "$P/.claude/skills/notes/SKILL.md"
  assert_eq "$(cat "$L/.index.json")" '{}' index
  mem skills demote notes --apply 2>/dev/null; assert_eq "$?" 4 gone
}

test_same_name_local_wins_and_records_stay_apart() {
  setup; skill notes "From app"; record > /dev/null; promoted notes || exit 1
  assert_eq "$(mem where --skills)" 'local_skill: notes .claude/skills/notes/SKILL.md From app' local_hides_user
  for o in failed failed failed; do ran notes "$o"; done
  repo other; ran notes done "$S" user
  assert_eq "$(mem where --skills | sed -n 1p)" "user_skill: notes $L/notes/SKILL.md - [new 1/1] From app" own_record
  mem skills stats | grep -q '^notes *user *1 ' || { mem skills stats; exit 1; }
  skill notes "From other"; record > /dev/null
  assert_eq "$(mem where --skills)" 'local_skill: notes .claude/skills/notes/SKILL.md From other' other_local_starts_clean
}

test_promote_again_replaces_the_copy() {
  setup; skill notes "One"; echo x > "$P/.claude/skills/notes/gone.md"; record > /dev/null; promoted notes || exit 1
  rm "$P/.claude/skills/notes/gone.md"; skill notes "Two"; record > /dev/null
  mem skills promote notes | grep -q '^replaces: the copy already there (2 files' || exit 1
  mem skills promote notes --apply > /dev/null || exit 1
  assert_no "$L/notes/gone.md"; grep -q 'description: Two' "$L/notes/SKILL.md" || exit 1
  mem skills demote notes --apply > /dev/null && promoted notes || { echo 'promote after demote'; exit 1; }
}

test_backup_and_restore_hold_the_promoted_skills() {
  setup; skill notes "Notes" 'domain: writing'; record > /dev/null; mem note project 'the app uses pnpm for installs' || exit 1
  mem backup --label bare > /dev/null || exit 1
  promoted notes || exit 1
  out=$(mem backup --label full) || { echo "$out"; exit 1; }
  printf '%s\n' "$out" | grep -q '^local skills: files=2 ' || { echo "$out"; exit 1; }
  b=$(printf '%s\n' "$out" | sed -n 's/^backup: //p')
  mem skills demote notes --apply > /dev/null; mkdir "$L/later"; : > "$L/later/SKILL.md"
  mem restore "$b" | grep -q '^would restore: 2 local skill files' || exit 1
  assert_no "$L/notes"
  mem restore "$b" --yes > "$HOME/out" || { cat "$HOME/out"; exit 1; }
  cmp "$P/.claude/skills/notes/SKILL.md" "$L/notes/SKILL.md" || exit 1
  assert_no "$L/later"; assert_no "$KAITO_HOME/memory/.local-skills"
  assert_file "$(sed -n 's/^previous local skills: //p' "$HOME/out")/later/SKILL.md"
  repo other; assert_eq "$(names)" 'notes ' listed
  # a backup without promoted skills leaves them alone; a damaged copy is refused
  mem restore "$KAITO_HOME/$(ls "$KAITO_HOME" | grep -- '-bare$')" --yes > /dev/null || exit 1
  assert_file "$L/notes/SKILL.md"
  echo x >> "$b/.local-skills/notes/SKILL.md"
  mem restore "$b" --yes 2>&1 | grep -q 'local skills: notes/SKILL.md' || exit 1
}

# finding 1: a linked local-skills folder is never written or deleted through
test_a_linked_local_skills_folder_is_refused() {
  setup; skill notes "Notes"; record > /dev/null; promoted notes || exit 1
  b=$(mem backup --label keep | sed -n 's/^backup: //p'); [ -n "$b" ] || exit 1
  mv "$L" "$HOME/real"; ln -s "$HOME/real" "$L"; before=$(cat "$HOME/real/.index.json")
  repo other
  mem skills domain notes video 2>/dev/null; assert_eq "$?" 1 domain
  assert_eq "$(cat "$HOME/real/.index.json")" "$before" index_kept
  mem restore "$b" --yes > /dev/null 2>&1; assert_eq "$?" 1 restore
  assert_link "$L" "$HOME/real"; assert_eq "$(ls "$HOME" | grep -c pre-restore)" 0 nothing_moved
  mem skills demote notes --apply 2>/dev/null; assert_eq "$?" 1 demote
  assert_file "$HOME/real/notes/SKILL.md"
}

# finding 2: a .local-skills link in the memory folder never takes the copy
test_backup_never_writes_through_a_staging_link() {
  setup; skill notes "Notes"; record > /dev/null; promoted notes || exit 1
  mkdir "$HOME/victim"; ln -s "$HOME/victim" "$KAITO_HOME/memory/.local-skills"
  mem backup --label bad > /dev/null 2>&1; assert_eq "$?" 1 refused
  assert_eq "$(ls -A "$HOME/victim")" '' victim_empty
  rm "$KAITO_HOME/memory/.local-skills"
  b=$(mem backup --label good | sed -n 's/^backup: //p'); [ -n "$b" ] || exit 1
  node -e 'const fs = require("fs"), f = process.argv[1] + "/kaito-backup.json", m = JSON.parse(fs.readFileSync(f, "utf8"));
    m.dirs.push(".local-skills"); fs.writeFileSync(f, JSON.stringify(m))' "$b" || exit 1
  mem restore "$b" --yes > /dev/null 2>&1; assert_eq "$?" 1 manifest_refused
}

# finding 3: demote needs the exact name of a promoted skill
test_demote_needs_the_exact_promoted_name() {
  setup; skill notes "Notes"; record > /dev/null; promoted notes || exit 1
  mem skills demote NOTES --apply 2>/dev/null; assert_eq "$?" 4 other_case
  assert_file "$L/notes/SKILL.md"; grep -q '"notes"' "$L/.index.json" || exit 1
  mkdir "$L/stray"; : > "$L/stray/SKILL.md"
  mem skills demote stray --apply 2>/dev/null; assert_eq "$?" 4 no_entry
  assert_file "$L/stray/SKILL.md"
}

# finding 4: review apply applies the proposal it names, under a lock a reject shares
test_review_apply_checks_the_proposal_itself() {
  setup; skill notes "One"; record > /dev/null
  old=$(mem skills promote notes | sed -n 's/^proposal \(P[0-9a-f]*\): .*/\1/p')
  skill notes "Two"; new=$(mem skills promote notes | sed -n 's/^proposal \(P[0-9a-f]*\): .*/\1/p')
  [ -n "$old" ] && [ "$old" != "$new" ] || exit 1
  f="$T/proposals/$old.json"; sed 's/"superseded"/"open"/' "$f" > "$f.x" && mv "$f.x" "$f"  # telemetry read it as open
  mem review apply "$old" > /dev/null 2>&1; assert_eq "$?" 1 old_id
  assert_no "$L/notes"; mem review show "$new" | grep -q '"status": "open"' || exit 1
  mkdir "$T/proposals/$new.lock"
  mem review reject "$new" > /dev/null 2>&1; [ "$?" != 0 ] || { echo 'reject ignored the lock'; exit 1; }
  mem skills promote notes --apply > /dev/null 2>&1; [ "$?" != 0 ] || { echo 'apply ignored the lock'; exit 1; }
  assert_no "$L/notes"; mem review show "$new" | grep -q '"status": "open"' || exit 1
  rmdir "$T/proposals/$new.lock"
  mem review reject "$new" > /dev/null || exit 1
  mem skills promote notes --apply 2>/dev/null; assert_eq "$?" 1 rejected_wins
  assert_no "$L/notes"
}

# finding 5: UTF-16 files are decoded and scanned; quoted credential keys with quoted values are secrets
test_promote_scans_utf16_and_quoted_keys() {
  setup; skill notes "Notes"; record > /dev/null; d="$P/.claude/skills/notes"
  w16() { node -e 'const [f, s, bom] = process.argv.slice(1); require("fs").writeFileSync(f, Buffer.concat([Buffer.from(bom === "1" ? [0xff, 0xfe] : []), Buffer.from(s, "utf16le")]))' "$@"; }
  printf '%s\n' '{"name": "notes", "max_tokens": 4}' > "$d/ok.json"
  mem skills promote notes > /dev/null || { echo 'plain json refused'; exit 1; }
  for c in 'bom' 'nobom'; do
    w16 "$d/u.txt" "line one
password: hunter2" "$([ $c = bom ] && echo 1)"
    err=$(mem skills promote notes 2>&1); assert_eq "$?" 1 "utf16_$c"
    printf '%s\n' "$err" | grep -qx '  u.txt:2' || { echo "$err"; exit 1; }
    rm "$d/u.txt"
  done
  for j in '{"password": "short"}' "{'client_secret': 'abc'}" '{"db_password":"x1"}' '{"Access_Token" : "abc"}'; do
    printf '%s\n' "$j" > "$d/c.json"
    mem skills promote notes > /dev/null 2>&1; assert_eq "$?" 1 "json: $j"
  done
}

# finding 6: the proposal covers the whole mode, and the copy keeps it
test_promote_keeps_the_proposed_mode() {
  skip_on_win "no unix modes" && return 0
  setup; skill notes "Notes"; record > /dev/null; f="$P/.claude/skills/notes/SKILL.md"
  chmod 644 "$f"; a=$(mem skills promote notes | sed -n 's/^proposal \(P[0-9a-f]*\): .*/\1/p')
  chmod 640 "$f"; b=$(mem skills promote notes | sed -n 's/^proposal \(P[0-9a-f]*\): .*/\1/p')
  [ "$a" != "$b" ] || { echo 'mode change kept the id'; exit 1; }
  mem skills promote notes --apply > /dev/null || exit 1
  assert_eq "$(node -e 'console.log((require("fs").statSync(process.argv[1]).mode & 0o777).toString(8))' "$L/notes/SKILL.md")" 640 mode
}

# finding 7: an end closes one route; rows with no seq pair one to one in order
test_an_end_closes_one_route() {
  setup; skill notes "Notes"; record > /dev/null
  for i in 1 2 3; do printf '{"t":"route","ts":"2026-12-0%sT10:00:00Z","sid":"a","skill":"notes","slug":"%s","kinds":{"notes":"local"}}\n' "$i" "$S"; done > "$T/routes.jsonl"
  printf '{"t":"end","ts":"2026-12-04T10:00:00Z","sid":"a","outcome":"done"}\n' >> "$T/routes.jsonl"
  assert_eq "$(mem where --skills)" 'local_skill: notes .claude/skills/notes/SKILL.md [new 1/1] Notes' no_seq
  mem skills stats | grep -q '^notes *local *3 *1 *0 *0 *0 *2 ' || { mem skills stats; exit 1; }
  # a seq used again after its first route fell out of the lookback: the end closes the later route only
  printf '%s\n' "{\"t\":\"route\",\"ts\":\"2026-12-05T10:00:00Z\",\"sid\":\"b\",\"seq\":5,\"skill\":\"notes\",\"slug\":\"$S\",\"kinds\":{\"notes\":\"local\"}}" \
    "{\"t\":\"route\",\"ts\":\"2026-12-06T10:00:00Z\",\"sid\":\"b\",\"seq\":5,\"skill\":\"notes\",\"slug\":\"$S\",\"kinds\":{\"notes\":\"local\"}}" \
    '{"t":"end","ts":"2026-12-06T11:00:00Z","sid":"b","seq":5,"outcome":"failed"}' > "$T/routes.jsonl"
  mem skills stats | grep -q '^notes *local *2 *0 *0 *1 *0 *1 ' || { mem skills stats; exit 1; }
}

# finding 8: a record counts only tasks routed to that kind of skill; pillars load records the kind
test_records_count_only_their_own_kind() {
  setup; skill notes "Notes"; record > /dev/null
  for o in failed failed failed; do ran notes "$o" "$S" store; done
  assert_eq "$(mem where --skills)" 'local_skill: notes .claude/skills/notes/SKILL.md Notes' store_rows_ignored
  mem skills stats | grep -q '^notes *store *3 ' || { mem skills stats; exit 1; }
  mem pillars load --skill notes --task 'write the notes' --session s-1 --tier haiku > /dev/null 2>&1
  grep '"t":"route"' "$T/routes.jsonl" | tail -n 1 | grep -q '"kinds":{"notes":"local"}' || { cat "$T/routes.jsonl"; exit 1; }
  promoted notes || exit 1; repo other
  mem pillars load --skill qa --chain notes --task 'check' --session s-2 --tier haiku > /dev/null 2>&1
  grep '"t":"route"' "$T/routes.jsonl" | tail -n 1 | grep -q '"kinds":{"notes":"user"}' || { cat "$T/routes.jsonl"; exit 1; }
}

# finding 10: the promoted skills keep files the memory backup leaves out
test_backup_keeps_every_promoted_file() {
  setup; skill notes "Notes"; record > /dev/null; promoted notes || exit 1
  : > "$L/notes/sample.42.tmp"; mkdir "$L/notes/.lock"; : > "$L/notes/.lock/x"; : > "$L/notes/.a.icloud"
  b=$(mem backup | sed -n 's/^backup: //p'); [ -n "$b" ] || exit 1
  for f in notes/sample.42.tmp notes/.lock/x notes/.a.icloud; do assert_file "$b/.local-skills/$f"; done
}

# A: the copy runs outside the proposal lock, with the proposal marked applying; a failed copy puts it back
test_apply_marks_the_proposal_applying() {
  setup; skill notes "Notes"; record > /dev/null
  id=$(mem skills promote notes | sed -n 's/^proposal \(P[0-9a-f]*\): .*/\1/p')
  mkdir "$KAITO_HOME/.local-skills.lock"  # the copy waits on the promoted skills lock, then gives up
  (mem skills promote notes --apply > "$HOME/out" 2>&1; echo $? > "$HOME/rc") &
  sleep 1
  mem review show "$id" | grep -q '"status": "applying"' || { mem review show "$id"; wait; exit 1; }
  mem review reject "$id" > /dev/null 2>&1; [ "$?" != 0 ] || { echo 'rejected while applying'; wait; exit 1; }
  wait
  assert_eq "$(cat "$HOME/rc")" 1 copy_failed
  mem review show "$id" | grep -q '"status": "open"' || { mem review show "$id"; exit 1; }
  assert_no "$L/notes"; rmdir "$KAITO_HOME/.local-skills.lock"
  # a stale applying (a crash) is set back to open by proposing again
  f="$T/proposals/$id.json"
  node -e 'const fs = require("fs"), f = process.argv[1], p = JSON.parse(fs.readFileSync(f, "utf8"));
    fs.writeFileSync(f, JSON.stringify({ ...p, status: "applying", applying_since: "2020-01-01T00:00:00Z" }))' "$f" || exit 1
  mem skills promote notes --apply 2>/dev/null; assert_eq "$?" 1 applying_refused
  mem skills promote notes > /dev/null || exit 1
  mem skills promote notes --apply > /dev/null || exit 1
  mem review show "$id" | grep -q '"status": "applied"' || exit 1
}

# B: a quoted value ends at its real closing quote, escapes included
test_quoted_values_end_at_their_closing_quote() {
  setup; skill notes "Notes"; record > /dev/null; d="$P/.claude/skills/notes"
  for j in '{"password":"a'"'"'b"}' '{"password":"a\"b"}' "{'token': 'x\\'y'}"; do
    printf '%s\n' "$j" > "$d/c.json"
    mem skills promote notes > /dev/null 2>&1; assert_eq "$?" 1 "json: $j"
  done
  out=$(node -e 'import(process.argv[1]).then((m) => console.log(m.redact(process.argv[2])))' "$REPO/helpmekaito/scripts/kaito-ledger.mjs" '{"password": "ab\"cd efgh", "n": 1}')
  case "$out" in *efgh*|*cd*) echo "left behind: $out"; exit 1 ;; esac
  case "$out" in *'"n": 1'*) ;; *) echo "cut too much: $out"; exit 1 ;; esac
}

# C: the route records the kind chosen; a weak local copy the router passed over counts as store
test_route_records_the_chosen_kind() {
  setup; skill notes "Notes"; record > /dev/null
  for o in failed failed failed; do ran notes "$o"; done
  last() { grep '"t":"route"' "$T/routes.jsonl" | tail -n 1; }
  mem pillars load --skill notes --task 'notes' --session s-1 --tier haiku > /dev/null 2>&1
  last | grep -q '"kinds"' && { echo 'weak local recorded as local'; last; exit 1; }
  mem pillars load --skill notes --kind local --task 'notes' --session s-2 --tier haiku > /dev/null 2>&1
  last | grep -q '"kinds":{"notes":"local"}' || { last; exit 1; }
  skill plans "Plans"; record > /dev/null
  mem pillars load --skill plans --kind store --task 'plans' --session s-3 --tier haiku > /dev/null 2>&1
  last | grep -q '"kinds"' && { echo 'store chosen, local recorded'; last; exit 1; }
  mem pillars load --skill plans --chain notes --kind 'notes=local' --task 'x' --session s-4 --tier haiku > /dev/null 2>&1
  last | grep -q '"kinds":{"plans":"local","notes":"local"}' || { last; exit 1; }
}

# D: the promotion shows the same record as where --skills
test_promote_preview_shows_the_record() {
  setup; skill notes "Notes"; record > /dev/null
  for o in done done done; do ran notes "$o"; done
  mem skills promote notes | grep -qx 'record in this repo: ok 3/3' || { mem skills promote notes; exit 1; }
}
