#!/bin/sh
. "$(dirname "$0")/lib.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"
FIX="$REPO/tests/fixtures/pillars"
TPL="$REPO/helpmekaito/references/pillars"
NAMES="00-start-here founder preferences state entities voice prompt-log"

home() { mk_home; H="$KAITO_HOME/memory/handoff"; }
filled() { home; mkdir -p "$H"; cp "$FIX"/filled/*.md "$H/"; }
pl() { sh "$MEM" pillars "$@"; }
has() { printf '%s\n' "$1" | grep -Fq -- "$2" || { echo "  missing: $2"; printf '%s\n' "$1" | sed 's/^/    /'; exit 1; }; }
hasnt() { ! printf '%s\n' "$1" | grep -Fq -- "$2" || { echo "  should not have: $2"; printf '%s\n' "$1" | sed 's/^/    /'; exit 1; }; }
budget() { printf '{"pillars":{"budget":%s}}\n' "$1" > "$KAITO_HOME/config.json"; }

test_status_new_on_empty_home() {
  home
  out=$(pl status --hook); rc=$?
  assert_eq "$rc" 0 rc; assert_eq "$out" 'pillars: new' out
  assert_no "$KAITO_HOME"  # a check never creates the home
}

test_status_silent_when_current_and_unchanged() {
  filled
  out=$(pl status); assert_eq "$?" 0 rc; assert_eq "$out" '' first
  assert_file "$KAITO_HOME/pillars.json"
  out=$(pl status --hook); assert_eq "$out" '' second
}

test_status_missing_and_outdated() {
  filled
  rm "$H/voice.md" "$H/prompt-log.md"
  grep -v 'kaito-pillar' "$H/founder.md" > "$H/f.tmp"; mv "$H/f.tmp" "$H/founder.md"
  sed 's/ v1 -->/ v0 -->/' "$H/state.md" > "$H/s.tmp"; mv "$H/s.tmp" "$H/state.md"
  assert_eq "$(pl status)" 'pillars: missing=voice,prompt-log outdated=founder,state' both
  pl migrate > /dev/null
  assert_eq "$(pl status)" 'pillars: missing=voice,prompt-log' missing
  rm "$H"/*.md; cp "$FIX"/filled/*.md "$H/"; rm "$H/voice.md"
  sed 's/ v1 -->/ v0 -->/' "$H/state.md" > "$H/s.tmp"; rm "$H/state.md"; pl status > /dev/null
  assert_eq "$(pl status)" 'pillars: missing=state,voice' 'state gone'
}

test_status_fingerprint_skips_unchanged_files() {
  filled
  for n in $NAMES; do touch -t 202601011200 "$H/$n.md"; done
  assert_eq "$(pl status)" '' first
  # same size and mtime, marker broken: the fingerprint says current, so the file is not read
  sed 's/kaito-pillar:/kaito-pillar;/' "$H/founder.md" > "$H/f.tmp"; mv "$H/f.tmp" "$H/founder.md"
  touch -t 202601011200 "$H/founder.md"
  assert_eq "$(pl status)" '' skipped
  touch -t 202601011201 "$H/founder.md"
  assert_eq "$(pl status)" 'pillars: outdated=founder' 'read once changed'
  echo 'not json' > "$KAITO_HOME/pillars.json"
  assert_eq "$(pl status)" 'pillars: outdated=founder' 'broken fingerprint'
}

test_init_creates_from_templates_and_never_overwrites() {
  home; mkdir -p "$H" "$KAITO_HOME/memory/projects" "$HOME/.claude" "$HOME/vault"
  printf '# Founder\n\n## Who\n- Ira Das, illustrator.\n\n<!-- kaito-pillar: founder v1 -->\n' > "$H/founder.md"
  cp "$H/founder.md" "$HOME/founder.before"
  echo '- a global fact' > "$KAITO_HOME/memory/global.md"
  echo '- a project fact' > "$KAITO_HOME/memory/projects/app-1a2b3c4d.md"
  echo 'rules' > "$HOME/.claude/CLAUDE.md"
  P=$(cd "$(mktemp -d)" && pwd -P); echo 'agents' > "$P/AGENTS.md"
  printf '{"obsidian":{"enabled":true,"vault_root":"%s"}}\n' "$HOME/vault" > "$KAITO_HOME/config.json"
  out=$(cd "$P" && pl init) || exit 1
  has "$out" 'created: 00-start-here,preferences,state,entities,voice,prompt-log'
  cmp -s "$H/founder.md" "$HOME/founder.before" || { echo "  founder was overwritten"; exit 1; }
  for n in 00-start-here preferences state entities voice prompt-log; do cmp -s "$H/$n.md" "$TPL/$n.md" || { echo "  $n differs from its template"; exit 1; }; done
  for s in "$KAITO_HOME/memory/global.md" "$KAITO_HOME/memory/projects/app-1a2b3c4d.md" "$HOME/.claude/CLAUDE.md" "$P/AGENTS.md" "$HOME/vault"; do has "$out" "- $s"; done
  hasnt "$out" "$P/README.md"
  has "$out" 'gaps:'; has "$out" '- founder#Accounts'; has "$out" '- voice#Core voice'; hasnt "$out" '- founder#Who'
  assert_eq "$(pl status)" '' 'current after init'
  out=$(cd "$P" && pl init); has "$out" 'created: none'
  cmp -s "$H/founder.md" "$HOME/founder.before" || exit 1
}

test_templates_are_blank_with_every_section_and_marker() {
  home
  for n in $NAMES; do
    f="$TPL/$n.md"; assert_file "$f"
    assert_eq "$(tail -n 1 "$f")" "<!-- kaito-pillar: $n v1 -->" "$n marker"
    head -n 1 "$f" | grep -q '^# ' || { echo "  $n has no H1"; exit 1; }
    ! grep -q '—' "$f" || { echo "  $n has an em dash"; exit 1; }
  done
  assert_eq "$(grep '^## ' "$TPL/founder.md" | tr '\n' '|')" '## Who|## Accounts|## People|## Machine and tools|## Where credentials live|## Working hours|## How the user works with agents|## Not yet recorded|' founder
  assert_eq "$(grep '^## ' "$TPL/state.md" | tr '\n' '|')" '## Priorities|## In flight|## Waiting on the user|## Scheduled automations|' state
  assert_eq "$(grep '^## ' "$TPL/entities.md" | tr '\n' '|')" '## Ownership|## Glossary|## Decision log|## Do not mix|## Unconfirmed or contradictory|' entities
  grep -q 'never append' "$TPL/state.md" || exit 1
  # a blank template has only hints under its sections; the index is working text for any user
  mkdir -p "$H"; cp "$TPL"/*.md "$H/"
  out=$(pl gaps); has "$out" 'empty: founder#Who'; hasnt "$out" 'empty: 00-start-here'
}

test_migrate_keeps_every_line_and_is_idempotent() {
  home; mkdir -p "$H"; cp "$FIX"/old/*.md "$H/"
  out=$(pl migrate); assert_eq "$out" 'migrated: founder,preferences,entities' first
  for n in founder entities preferences; do
    grep -v '^[[:space:]]*$' "$FIX/old/$n.md" | grep -v 'kaito-pillar' | while IFS= read -r l; do
      grep -Fxq -- "$l" "$H/$n.md" || { echo "  $n lost: $l"; exit 1; }
    done || exit 1
    assert_eq "$(tail -n 1 "$H/$n.md")" "<!-- kaito-pillar: $n v1 -->" "$n marker"
    assert_eq "$(grep -c 'kaito-pillar' "$H/$n.md")" 1 "$n one marker"
  done
  assert_eq "$(grep '^## ' "$H/founder.md" | tr '\n' '|')" '## Who|## Accounts|## People|## Side projects|## Machine and tools|## Where credentials live|## Working hours|## How the user works with agents|## Not yet recorded|' 'founder order'
  assert_eq "$(grep '^## ' "$H/entities.md" | tr '\n' '|')" '## Ownership|## Lumen Tea Co.|## Glossary|## Decision log|## Do not mix|## Unconfirmed or contradictory|' 'entities order'
  for n in founder entities preferences; do cp "$H/$n.md" "$HOME/$n.once"; done
  assert_eq "$(pl migrate)" 'migrated: none' second
  for n in founder entities preferences; do cmp -s "$H/$n.md" "$HOME/$n.once" || { echo "  $n changed on a rerun"; exit 1; }; done
  # a file with no H1 gets the template's
  printf -- '- just a line\n' > "$H/voice.md"; pl migrate > /dev/null
  head -n 1 "$H/voice.md" | grep -qx '# Voice' || exit 1
  grep -Fxq -- '- just a line' "$H/voice.md" || exit 1
  # a pillar already at the current layout is the user's own: migrate leaves it alone, whatever sections it has
  printf '# Voice\n\n## Notes\n\n- Own sections only.\n\n<!-- kaito-pillar: voice v1 -->\n' > "$H/voice.md"; cp "$H/voice.md" "$HOME/voice.own"
  assert_eq "$(pl migrate)" 'migrated: none' 'current layout'
  cmp -s "$H/voice.md" "$HOME/voice.own" || { echo "  a current pillar was rewritten"; exit 1; }
}

test_set_adds_replaces_and_marks_inferred() {
  home; pl init > /dev/null
  assert_eq "$(pl set founder Who 'Ira Das, illustrator in Kolkata')" 'set: founder#Who' add
  grep -Fxq -- '- Ira Das, illustrator in Kolkata' "$H/founder.md" || exit 1
  ! sed -n '/^## Who/,/^## /p' "$H/founder.md" | grep -q '^_' || { echo "  hint kept in a filled section"; exit 1; }
  pl set founder who 'Runs Ira Das Studio' --inferred > /dev/null
  grep -Fxq -- '- Runs Ira Das Studio (inferred)' "$H/founder.md" || exit 1
  assert_eq "$(pl set founder Who 'Runs Ira Das Studio' --inferred)" 'exists: founder#Who' dup
  assert_eq "$(pl set founder Who 'x' --replace 'illustrator in')" 'replaced: founder#Who' replace
  grep -Fxq -- '- x' "$H/founder.md" || exit 1
  ! grep -q 'illustrator in Kolkata' "$H/founder.md" || exit 1
  pl set founder Nowhere 'a line' 2>/dev/null; assert_eq "$?" 2 'unknown section'
  pl set founder Who 'y' --replace 'no such text' 2>/dev/null; assert_eq "$?" 4 'no match'
  pl set nobody Who 'y' 2>/dev/null; assert_eq "$?" 2 'unknown pillar'
  pl set voice 'By channel' '**Email.** Three to five lines.' > /dev/null
  grep -Fxq -- '**Email.** Three to five lines.' "$H/voice.md" || exit 1
  # a new entity gets its own section before Glossary
  pl set entities 'Lumen Tea Co.' '**What:** Tea company, a client.' > /dev/null
  assert_eq "$(grep '^## ' "$H/entities.md" | tr '\n' '|')" '## Ownership|## Lumen Tea Co.|## Glossary|## Decision log|## Do not mix|## Unconfirmed or contradictory|' entity
  assert_eq "$(tail -n 1 "$H/entities.md")" '<!-- kaito-pillar: entities v1 -->' marker
  # set on a missing pillar makes it from the template first
  rm "$H/prompt-log.md"; pl set prompt-log 'Recurring asks' 'Mango post means the daily sketch' > /dev/null
  grep -q '^## How they phrase things' "$H/prompt-log.md" || exit 1
}

test_rm_and_confirm() {
  filled
  assert_eq "$(pl rm founder 'print orders')" 'removed: founder#People' rm
  ! grep -q 'Mira Sen' "$H/founder.md" || exit 1
  sed -n '/^## People/,/^## /p' "$H/founder.md" | grep -q '^_' || { echo "  emptied section has no hint"; exit 1; }
  pl rm founder 'Ira' 2>/dev/null; assert_eq "$?" 2 ambiguous
  # a match that is one whole line picks that line, even when a longer line contains it
  pl set preferences Writing 'Keep replies short' > /dev/null; pl set preferences Writing 'Keep replies short and plain' > /dev/null
  assert_eq "$(pl set preferences Writing 'Keep every reply short' --replace 'Keep replies short')" 'replaced: preferences#Writing' 'whole line replaced'
  grep -Fxq -- '- Keep replies short and plain' "$H/preferences.md" || exit 1
  pl set preferences Writing 'Keep replies short' > /dev/null
  assert_eq "$(pl rm preferences 'Keep replies short')" 'removed: preferences#Writing' 'whole line removed'
  grep -Fxq -- '- Keep replies short and plain' "$H/preferences.md" || exit 1
  pl rm founder 'no such words' 2>/dev/null; assert_eq "$?" 4 'no match'
  out=$(pl confirm preferences); has "$out" 'inferred: preferences#Writing: - Sign emails with "Ira" only (inferred)'
  assert_eq "$(pl confirm preferences 'Sign emails')" 'confirmed: 1 in preferences.md' one
  grep -Fxq -- '- Sign emails with "Ira" only' "$H/preferences.md" || exit 1
  pl confirm preferences 'Sign emails' 2>/dev/null; assert_eq "$?" 4 'already confirmed'
  pl set state Priorities 'Guess one' --inferred > /dev/null; pl set state Priorities 'Guess two' --inferred > /dev/null
  pl confirm state Guess 2>/dev/null; assert_eq "$?" 2 'two match'
  assert_eq "$(pl confirm state --all)" 'confirmed: 2 in state.md' all
  ! grep -q '(inferred)' "$H/state.md" || exit 1
  assert_eq "$(pl gaps | grep -c '^inferred: ')" 1 'one inferred left'
}

test_secret_gate_and_code_blocks() {
  filled; cp "$H/preferences.md" "$HOME/before"
  for t in 'api_key=abc123' 'my token: hunter' 'Password is swordfish' 'Bearer abcdefghijklmnop' \
    'key gh''p_abcdefghijklmnopqrstuvwxyz0123' 'sk-''abcdefghijklmnop1234' 'aZ3aZ3aZ3aZ3aZ3aZ3aZ3aZ3aZ3aZ3aZ3aZ3' '```js'; do
    pl set preferences Writing "$t" 2>/dev/null; assert_eq "$?" 2 "$t"
  done
  pl set preferences Writing 'a line <!-- id=F123 -->' 2>/dev/null; assert_eq "$?" 2 metadata
  cmp -s "$H/preferences.md" "$HOME/before" || { echo "  a refused line was written"; exit 1; }
  printf '## Priorities\n- one\n```\ncode\n```\n' > "$HOME/s.md"
  pl state --file "$HOME/s.md" 2>/dev/null; assert_eq "$?" 2 'state code'
  printf '## Priorities\n- token: abc\n' > "$HOME/s.md"
  pl state --file "$HOME/s.md" 2>/dev/null; assert_eq "$?" 2 'state secret'
}

test_state_overwrite_and_cap() {
  filled
  printf '# State\n\n## Priorities\n- Ship the label set.\n\n## In flight\n- Nothing.\n\n## Waiting on the user\n- Pick a proof.\n\n## Scheduled automations\n- None.\n' > "$HOME/s.md"
  assert_eq "$(pl state --file "$HOME/s.md")" 'state: replaced' ok
  f="$H/state.md"
  assert_eq "$(head -n 1 "$f")" '# State' h1
  grep -q '^Rules: overwrite this file, never append' "$f" || exit 1
  grep -Fxq -- '- Ship the label set.' "$f" || exit 1
  ! grep -q 'Mango sketch' "$f" || { echo "  old body kept"; exit 1; }
  assert_eq "$(grep -c '^# ' "$f")" 1 'one H1'
  assert_eq "$(tail -n 1 "$f")" '<!-- kaito-pillar: state v1 -->' marker
  cp "$f" "$HOME/before"
  { echo '## Priorities'; i=0; while [ $i -lt 120 ]; do echo "- item $i with enough words to add up fast"; i=$((i + 1)); done; } > "$HOME/big.md"
  pl state --file "$HOME/big.md" 2>/dev/null; assert_eq "$?" 2 cap
  cmp -s "$f" "$HOME/before" || { echo "  state changed on a refused write"; exit 1; }
  pl set state Priorities "$(printf 'x%.0s' $(seq 1 4000))" 2>/dev/null; assert_eq "$?" 2 'set cap'
  [ "$(wc -c < "$f")" -le 4096 ] || exit 1
}

test_load_reads_skill_frontmatter() {
  filled
  mkdir -p "$KAITO_HOME/store/demo-skill" "$KAITO_HOME/store/bundle/other-skill"
  printf -- '---\nname: demo-skill\ndescription: x\npillars: [voice]\n---\nbody\n' > "$KAITO_HOME/store/demo-skill/SKILL.md"
  printf -- '---\nname: other-skill\ndescription: x\npillars: [entities, prompt-log]\n---\n' > "$KAITO_HOME/store/bundle/other-skill/SKILL.md"
  out=$(pl load --skill demo-skill | tail -n 1)
  has "$out" 'voice#Core voice'; hasnt "$out" 'entities#'; has "$out" 'founder#Who'; has "$out" 'state#Priorities'
  out=$(pl load --skill other-skill | tail -n 1)
  has "$out" 'entities#Ownership'; has "$out" 'prompt-log#Recurring asks'; hasnt "$out" 'voice#'
  out=$(pl load | tail -n 1); hasnt "$out" 'voice#'; hasnt "$out" 'entities#'; hasnt "$out" '00-start-here'
  out=$(pl load --skill no-such-skill --pillars voice | tail -n 1); has "$out" 'voice#Never'
  pl load --pillars nonsense > /dev/null 2>&1; assert_eq "$?" 2 'bad pillar'
  # a repo skill with no key gets the base pillars only
  out=$(pl load --skill helpmekaito | tail -n 1); hasnt "$out" 'voice#'; has "$out" 'preferences#'
}

test_load_entity_name_pulls_that_entity_only() {
  filled; budget '{"entities":600}'
  out=$(pl load --pillars entities --task 'send Lumen Tea the proofs')
  has "$out" '## Lumen Tea Co.'; has "$out" 'Proofs go to the brand lead only.'
  hasnt "$out" '## Ira Das Studio'; hasnt "$out" 'two retainers'
  has "$out" '## Do not mix'; has "$out" '## Ownership'
  has "$out" '**Proof:**'; hasnt "$out" '**Label set:**'  # a glossary term by its label
  out=$(pl load --pillars entities --task 'invoice for Ira Das Studio')
  has "$out" '## Ira Das Studio'; hasnt "$out" '## Lumen Tea Co.'; has "$out" '## Do not mix'
  out=$(pl load --pillars entities --task 'tidy the readme')
  hasnt "$out" '## Ira Das Studio'; hasnt "$out" '## Lumen Tea Co.'; has "$out" '## Do not mix'
  # with room for the whole file it loads whole
  budget '{}'; out=$(pl load --pillars entities --task 'tidy the readme')
  has "$out" '## Ira Das Studio'; has "$out" '## Lumen Tea Co.'
}

test_load_channel_name_pulls_that_paragraph() {
  filled; budget '{"voice":300}'
  out=$(pl load --pillars voice --task 'an instagram caption for the mango post')
  has "$out" '**Instagram.** One short caption'; hasnt "$out" '**Email.**'; hasnt "$out" '**LinkedIn.**'
  has "$out" '## Core voice'
  out=$(pl load --pillars voice --task 'reply to the email from Rhea')
  has "$out" '**Email.** Three to five lines'; hasnt "$out" '**Instagram.**'
}

test_load_ceilings() {
  home; mkdir -p "$H"
  { printf '# Founder\n\n## Who\n- Ira Das, illustrator.\n\n## People\n'
    i=0; while [ $i -lt 120 ]; do echo "- Person $i works on print orders and studio errands"; i=$((i + 1)); done
    printf '\n<!-- kaito-pillar: founder v1 -->\n'; } > "$H/founder.md"
  { printf '# Preferences\n\n## Before acting\n'
    i=0; while [ $i -lt 120 ]; do echo "- Rule $i about reading the repo before acting"; i=$((i + 1)); done
    printf '\n<!-- kaito-pillar: preferences v1 -->\n'; } > "$H/preferences.md"
  { printf '# State\n\n## Priorities\n'
    i=0; while [ $i -lt 120 ]; do echo "- Priority $i for the spring label set"; i=$((i + 1)); done
    printf '\n<!-- kaito-pillar: state v1 -->\n'; } > "$H/state.md"
  sz() { pl load --pillars "$1" --task 'people' | awk -v t="# $2" '$0 == t { on = 1 } on && ((/^# / && $0 != t) || /^loaded: /) { on = 0 } on' | wc -c; }
  [ "$(sz founder Founder)" -le 1600 ] && [ "$(sz founder Founder)" -gt 1400 ] || { echo "  founder: $(sz founder Founder)"; exit 1; }
  out=$(pl load --task people); has "$out" '- Person 0 works'; has "$out" '## Who'  # a matched section is cut, not dropped
  [ "$(sz preferences Preferences)" -le 2400 ] || exit 1
  [ "$(sz state State)" -le 2000 ] || exit 1
  b=$(pl load | sed -n 's/.* bytes=//p'); [ "$b" -le 8000 ] && [ "$b" -gt 4000 ] || { echo "  total $b"; exit 1; }
  b=$(pl load --budget 1000 | sed -n 's/.* bytes=//p'); [ "$b" -le 1000 ] || { echo "  --budget: $b"; exit 1; }
  budget 900; b=$(pl load | sed -n 's/.* bytes=//p'); [ "$b" -le 900 ] || { echo "  config total: $b"; exit 1; }
  budget '{"founder":200}'; out=$(pl load); b=$(printf '%s\n' "$out" | awk '/^# Founder/ { on = 1 } /^# Preferences/ { on = 0 } on' | wc -c)
  [ "$b" -le 200 ] || { echo "  founder ceiling: $b"; exit 1; }
  has "$out" 'Ira Das, illustrator.'
  # each optional pillar: 2400
  { printf '# Voice\n\n## Core voice\n'; i=0; while [ $i -lt 120 ]; do echo "- Voice rule $i, plain and short words"; i=$((i + 1)); done
    printf '\n<!-- kaito-pillar: voice v1 -->\n'; } > "$H/voice.md"
  budget '{}'; [ "$(sz voice Voice)" -le 2400 ] || exit 1
}

test_load_drops_inferred_lines_first() {
  home; mkdir -p "$H"
  printf '# Preferences\n\n## Before acting\n- Read first.\n\n## Writing\n- Short sentences, plain words.\n- Sign with the first name only (inferred)\n\n<!-- kaito-pillar: preferences v1 -->\n' > "$H/preferences.md"
  full=$(pl load --task 'write an email' | sed -n 's/.* bytes=//p')
  budget "{\"preferences\":$((full - 1))}"
  out=$(pl load --task 'write an email')
  has "$out" '- Short sentences, plain words.'; hasnt "$out" 'first name only'; has "$out" '## Writing'
}

test_loaded_line_and_telemetry() {
  filled
  out=$(pl load --skill demo --session s-1 --task 'x'); last=$(printf '%s\n' "$out" | tail -n 1)
  case "$last" in "loaded: founder#Who,"*" bytes="*) ;; *) echo "  $last"; exit 1 ;; esac
  body=$(printf '%s\n' "$out" | sed '$d'); assert_eq "${last##*bytes=}" "$(printf %s "$body" | wc -c | tr -d ' ')" bytes
  # A load with a skill records the route, which starts the log. A load with no skill never creates it.
  rm -rf "$KAITO_HOME/telemetry"
  pl load --session s-0 --task 'x' > /dev/null
  assert_no "$KAITO_HOME/telemetry"
  mkdir -p "$KAITO_HOME/telemetry"
  last=$(pl load --skill demo --session s-1 --task 'x' | tail -n 1)
  assert_eq "$(grep -c '"t":"pillars"' "$KAITO_HOME/telemetry/routes.jsonl")" 1 'one pillars line'
  assert_eq "$(grep -c '"t":"route"' "$KAITO_HOME/telemetry/routes.jsonl")" 1 'one route line'
  node -e '
    const [line, last] = [require("fs").readFileSync(process.argv[1], "utf8").trim().split("\n").find((l) => l.includes("\"t\":\"pillars\"")), process.argv[2]];
    const j = JSON.parse(line);
    const want = last.replace(/^loaded: /, "").replace(/ bytes=\d+$/, "").split(",");
    if (j.t !== "pillars" || j.sid !== "s-1" || j.skill !== "demo" || !/^\d{4}-\d\d-\d\dT/.test(j.ts)) process.exit(1);
    if (JSON.stringify(j.sections) !== JSON.stringify(want) || j.bytes !== +last.split("bytes=")[1]) process.exit(1);
  ' "$KAITO_HOME/telemetry/routes.jsonl" "$last" || { cat "$KAITO_HOME/telemetry/routes.jsonl"; exit 1; }
  pl load --session 'bad id!' > /dev/null
  assert_eq "$(tail -n 1 "$KAITO_HOME/telemetry/routes.jsonl" | node -pe 'JSON.parse(require("fs").readFileSync(0)).sid')" '' 'bad sid'
  home; assert_eq "$(pl load)" 'loaded: none bytes=0' empty
}

test_load_core_prints_only_the_core_sections() {
  filled
  out=$(pl load --core preferences); assert_eq "$?" 0 rc
  assert_eq "$(printf '%s\n' "$out" | grep '^#')" '# Preferences
## Before acting
## While working
## Approval and safety' headings
  has "$out" 'Show every client email before sending.'; hasnt "$out" 'loaded:'
  assert_no "$KAITO_HOME/telemetry"; mkdir -p "$KAITO_HOME/telemetry"
  pl load --core preferences > /dev/null; assert_no "$KAITO_HOME/telemetry/routes.jsonl"
  pl load --core nonsense > /dev/null 2>&1; assert_eq "$?" 2 'bad pillar'
  pl load --core 2> /dev/null; assert_eq "$?" 2 'no value'
}

# long_core: a preferences file whose core sections are far over the hook ceiling
long_core() {
  home; mkdir -p "$H"
  { printf '# Preferences\n\n## Before acting\n- A guess about reading (inferred)\n'
    i=0; while [ $i -lt 60 ]; do echo "- Rule $i about reading the repo before acting"; i=$((i + 1)); done
    printf '\n## Writing\n- Short sentences.\n\n## Approval and safety\n- Ask before sending.\n\n<!-- kaito-pillar: preferences v1 -->\n'; } > "$H/preferences.md"
}

test_load_core_ceiling() {
  long_core
  out=$(pl load --core preferences); n=$(printf %s "$out" | wc -c)
  [ "$n" -le 1600 ] && [ "$n" -gt 1400 ] || { echo "  core: $n"; exit 1; }
  hasnt "$out" '(inferred)'; has "$out" '- Rule 0 about'
  n=$(pl load --core preferences --budget 300 | wc -c); [ "$n" -le 301 ] && [ "$n" -gt 200 ] || { echo "  --budget: $n"; exit 1; }
  budget '{"hook":500}'; n=$(pl load --core preferences | wc -c); [ "$n" -le 501 ] && [ "$n" -gt 400 ] || { echo "  config: $n"; exit 1; }
}

test_load_core_silent_without_content() {
  home
  assert_eq "$(pl load --core preferences 2>&1; echo $?)" 0 missing
  assert_no "$KAITO_HOME"
  pl init > /dev/null
  assert_eq "$(pl load --core preferences 2>&1; echo $?)" 0 template
  assert_no "$KAITO_HOME/telemetry"
}

test_load_after_hook_omits_what_the_hook_printed() {
  filled; mkdir -p "$KAITO_HOME/telemetry"
  before=$(pl load --task 'write an email')
  has "$before" 'preferences#Before acting'; has "$before" 'preferences#Approval and safety'
  out=$(pl load --skill demo --session s-1 --after-hook --task 'write an email')
  for s in 'Before acting' 'While working' 'Approval and safety' 'Read the pillars and the repo'; do hasnt "$out" "$s"; done
  has "$out" '## Writing'; has "$out" 'preferences#Writing'; has "$out" 'founder#Who'; has "$out" 'state#Priorities'
  body=$(printf '%s\n' "$out" | sed '/^loaded: /,$d'); b=$(printf '%s\n' "$out" | sed -n 's/^loaded: .* bytes=//p')
  assert_eq "$b" "$(printf %s "$body" | wc -c | tr -d ' ')" bytes
  line=$(grep '"t":"pillars"' "$KAITO_HOME/telemetry/routes.jsonl" | tail -n 1)
  has "$line" 'preferences#Writing'; has "$line" "\"bytes\":$b"; hasnt "$line" 'Before acting'; hasnt "$line" 'While working'; hasnt "$line" 'Approval and safety'
  # tight ceilings: the sections the task names still load
  budget '{"preferences":420}'; out=$(pl load --after-hook --task 'write an email')
  has "$out" '## Writing'; hasnt "$out" '## Tickets'; hasnt "$out" '## Before acting'
}

test_after_hook_keeps_the_task_ceiling() {
  long_core
  { printf '# State\n\n## Priorities\n'; i=0; while [ $i -lt 120 ]; do echo "- Priority $i for the label set"; i=$((i + 1)); done; } > "$H/state.md"
  budget '{"total":3000}'
  h=$(pl load --core preferences | wc -c); b=$(pl load --after-hook --task 'write an email' | sed -n 's/^loaded: .* bytes=//p')
  [ "$b" -gt 1000 ] && [ $((h + b)) -le 3001 ] || { echo "  hook $h + load $b"; exit 1; }
}

test_after_hook_prints_the_core_rules_the_hook_cut() {
  long_core
  hook=$(pl load --core preferences); out=$(pl load --after-hook --task 'tidy the notes')
  has "$hook" '- Rule 0 about'; hasnt "$out" '- Rule 0 about'   # printed by the hook: not repeated
  n=$(grep -c '^- Rule [0-9]* about' "$H/preferences.md")
  cut=$(printf '%s\n' "$out" | grep -c '^- Rule [0-9]* about')
  [ "$cut" -gt 0 ] || { echo "  no cut rule loaded"; exit 1; }
  # every confirmed core rule reaches the session once, through the hook or the routed load
  i=0; while [ $i -lt "$n" ]; do
    grep -q "^- Rule $i about" "$H/preferences.md" || { i=$((i + 1)); continue; }
    line=$(grep "^- Rule $i about" "$H/preferences.md" | head -n 1)
    case "$line" in *'(inferred)') i=$((i + 1)); continue ;; esac
    h=$(printf '%s\n' "$hook" | grep -cF -- "$line"); o=$(printf '%s\n' "$out" | grep -cF -- "$line")
    [ $((h + o)) -eq 1 ] || { echo "  rule $i: hook $h, load $o"; exit 1; }
    i=$((i + 1))
  done
  has "$out" 'preferences#Before acting'
}

test_export_matches_load() {
  filled; budget '{"entities":600,"voice":300}'
  for task in 'send Lumen Tea the proofs by email' 'instagram caption'; do
    pl load --pillars entities,voice --task "$task" | sed '$d' > "$HOME/load.txt"
    pl export --pillars entities,voice --task "$task" > "$HOME/export.md"
    node -e 'const fs = require("fs"); process.exit(fs.readFileSync(process.argv[2], "utf8").includes(fs.readFileSync(process.argv[1], "utf8")) ? 0 : 1)' "$HOME/load.txt" "$HOME/export.md" ||
      { echo "  export differs from load for: $task"; exit 1; }
  done
  out=$(cat "$HOME/export.md"); has "$out" 'How to use this:'; has "$out" '# Where a new fact goes'; has "$out" 'exact line'
  hasnt "$out" 'loaded:'; hasnt "$out" 'kaito-pillar'
  has "$out" '## Before acting'; has "$out" '## While working'; has "$out" '## Approval and safety'  # a web chat has no hook
  mkdir -p "$KAITO_HOME/telemetry"
  out=$(pl export --task 'instagram caption' --out "$HOME/out/bundle.md"); has "$out" "exported: $HOME/out/bundle.md"
  grep -q '^# My working context' "$HOME/out/bundle.md" || exit 1
  assert_no "$KAITO_HOME/telemetry/routes.jsonl"  # export is not a routed task
}

test_writes_wait_for_a_held_lock() {
  filled; cp "$H/founder.md" "$HOME/before"
  lock="$KAITO_HOME/memory/.lock"; mkdir "$lock"
  printf '%s %s %s tok\n' "$$" testhost "$(date +%s)" > "$lock/owner"
  out=$(KAITO_LOCK_HOST=testhost pl set founder Who 'a new line' 2>&1); rc=$?
  assert_eq "$rc" 74 busy; has "$out" 'memory is busy'
  cmp -s "$H/founder.md" "$HOME/before" || { echo "  wrote under a held lock"; exit 1; }
  assert_eq "$(cat "$lock/owner")" "$$ testhost $(sed -n 's/^[0-9]* testhost \([0-9]*\) tok$/\1/p' "$lock/owner") tok" 'lock kept'
  KAITO_LOCK_HOST=testhost pl migrate > /dev/null 2>&1; assert_eq "$?" 74 'migrate busy'
  KAITO_LOCK_HOST=testhost pl init > /dev/null 2>&1; assert_eq "$?" 74 'init busy'
  # reads never wait for the lock
  assert_eq "$(pl status)" '' status; pl load > /dev/null || exit 1
  # a lock left by an exited writer on this host is broken, with a notice
  sh -c 'exit 0' & dead=$!; wait $dead
  printf '%s %s %s tok\n' "$dead" testhost "$(date +%s)" > "$lock/owner"
  out=$(KAITO_LOCK_HOST=testhost pl set founder Who 'a new line' 2>&1) || { echo "$out"; exit 1; }
  has "$out" 'removed a stale memory lock'; grep -Fxq -- '- a new line' "$H/founder.md" || exit 1
  assert_no "$lock"
}

test_read_only_memory() {
  skip_on_win 'chmod' && return 0
  [ "$(id -u)" != 0 ] || { echo 'skip: root ignores modes'; return 0; }
  filled; chmod a-w "$H" "$KAITO_HOME/memory"
  pl set founder Who 'a line' 2>/dev/null; rc=$?
  chmod u+w "$H" "$KAITO_HOME/memory"
  assert_eq "$rc" 73 'read-only'
}

test_usage_and_dispatch() {
  home
  sh "$MEM" pillars 2>/dev/null; assert_eq "$?" 2 'no command'
  sh "$MEM" pillars bogus 2>/dev/null; assert_eq "$?" 2 'unknown'
  pl load --bogus 2>/dev/null; assert_eq "$?" 2 'unknown option'
  sh "$MEM" nothing 2>&1 | grep -q 'pillars status|init' || exit 1
}
