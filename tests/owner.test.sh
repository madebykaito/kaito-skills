#!/bin/sh
. "$(dirname "$0")/lib.sh"
OW="$REPO/ops/business/scripts/kaito-owner.mjs"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"

# ko <args>: sets out, err, rc
ko() { out=$(node "$OW" "$@" 2> "$HOME/err"); rc=$?; err=$(cat "$HOME/err"); }
dir() { d="$(mktemp -d)/$1"; mkdir -p "$d"; d=$(cd "$d" && pwd -P); }
lumen() { node "$OW" add lumen-tea --name "Lumen Tea Co." --kind company --gstin 19ABCDE1234F1Z5 > /dev/null || exit 1; }
ira() { node "$OW" add ira-das --name "Ira Das" --kind person > /dev/null || exit 1; }
# where ends each entry with its [id]; has compares without it
has() { printf '%s\n' "$1" | sed 's/ \[[FLR][0-9a-f]\{6,\}\]$//' | grep -qx -- "$2" || { echo "  missing line: $2"; printf '%s\n' "$1" | sed 's/^/    /'; exit 1; }; }

test_no_owner_exits_4() {
  mk_home
  ko resolve; assert_eq "$rc" 4 rc; assert_eq "$out" none out
  ko list; assert_eq "$out" none list
}

test_one_owner_auto_resolves() {
  mk_home; lumen; dir anywhere
  ko resolve --cwd "$d"; assert_eq "$rc" 0 rc
  has "$out" "owner=lumen-tea"; has "$out" "root=$KAITO_HOME/owners/lumen-tea"
  has "$out" "memory=$KAITO_HOME/owners/lumen-tea/memory"; has "$out" "via=only"
  f="$KAITO_HOME/owners/lumen-tea/owner.json"
  [ "$(node -e 'const o=require(process.argv[1]);console.log(o.kind,o.currency,o.timezone,o.locale,o.gstin,o.cloud_ok)' "$f")" = "company INR Asia/Kolkata en-IN 19ABCDE1234F1Z5 false" ] || { cat "$f"; exit 1; }
  assert_file "$KAITO_HOME/owners/lumen-tea/memory"
}

test_two_owners_stop_without_a_name() {
  mk_home; lumen; ira; dir elsewhere
  ko resolve --cwd "$d"; assert_eq "$rc" 3 rc
  assert_eq "$(printf '%s\n' "$out" | head -n 1)" "ambiguous: ira-das lumen-tea" both
  ko resolve --owner ira-das --cwd "$d"; assert_eq "$rc" 0 named; has "$out" "owner=ira-das"; has "$out" "via=named"
  ko resolve --owner nobody; assert_eq "$rc" 4 unknown
  ko show --cwd "$d"; assert_eq "$rc" 3 show
}

test_binding_picks_one() {
  mk_home; lumen; ira; dir shop; mkdir -p "$d/reels/june"
  ko bind lumen-tea "$d"; assert_eq "$rc" 0 bind
  ko resolve --cwd "$d/reels/june"; assert_eq "$rc" 0 rc; has "$out" "owner=lumen-tea"; has "$out" "via=binding $d"
  ko bind lumen-tea "$d"; assert_eq "$out" "already bound: lumen-tea $d" again
  ko bind ira-das "$d"; assert_eq "$rc" 1 taken
  ko unbind "$d"; assert_eq "$rc" 0 unbind
  ko resolve --cwd "$d"; assert_eq "$rc" 3 after-unbind
  ko unbind "$d"; assert_eq "$rc" 4 unbind-again
  ko bind lumen-tea "$d/missing"; assert_eq "$rc" 4 missing-dir
}

test_nested_bindings_deepest_wins() {
  mk_home; lumen; ira; dir studio; mkdir -p "$d/clients/ira/art" "$d/tea"
  node "$OW" bind lumen-tea "$d" > /dev/null && node "$OW" bind ira-das "$d/clients/ira" > /dev/null || exit 1
  ko resolve --cwd "$d/clients/ira/art"; has "$out" "owner=ira-das"
  ko resolve --cwd "$d/tea"; has "$out" "owner=lumen-tea"
  ko resolve --cwd "$d/clients"; has "$out" "owner=lumen-tea"
  # two owners bound at the same depth around one folder: ambiguous, only those two named
  node "$OW" add third-co --name "Third Co" --kind company > /dev/null || exit 1
  f="$KAITO_HOME/owners/third-co/owner.json"
  node -e 'const fs=require("fs");const o=JSON.parse(fs.readFileSync(process.argv[1]));o.bindings=[process.argv[2]];fs.writeFileSync(process.argv[1],JSON.stringify(o))' "$f" "$d/clients/ira"
  ko resolve --cwd "$d/clients/ira/art"; assert_eq "$rc" 3 tie
  assert_eq "$(printf '%s\n' "$out" | head -n 1)" "ambiguous: ira-das third-co" tie-names
}

test_path_traversal_refused() {
  mk_home; lumen
  for id in ../lumen-tea ../../etc lumen-tea/.. Lumen-Tea lumen_tea -lumen lumen--tea ""; do
    ko resolve --owner "$id"; [ "$rc" = 2 ] || [ "$id" = "" ] || { echo "  $id: rc $rc"; exit 1; }
    ko add "$id" --name x --kind company; [ "$rc" = 2 ] || { echo "  add $id: rc $rc"; exit 1; }
  done
  ko show ../lumen-tea; assert_eq "$rc" 2 show
  (cd "$HOME" && sh "$MEM" where --owner ../lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 mem
  assert_no "$KAITO_HOME/etc"
  # an owner folder whose record names another id is refused
  mkdir -p "$KAITO_HOME/owners/evil"; printf '{"id":"lumen-tea","name":"x","kind":"company"}' > "$KAITO_HOME/owners/evil/owner.json"
  ko list; assert_eq "$rc" 1 mismatch
  case "$err" in *'does not match its folder'*) ;; *) echo "$err"; exit 1 ;; esac
}

test_owner_json_validation() {
  mk_home
  ko add lumen-tea --name "Lumen" --kind shop; assert_eq "$rc" 1 kind
  case "$err" in *'kind must be company or person'*) ;; *) echo "$err"; exit 1 ;; esac
  ko add lumen-tea --name "Lumen" --kind company --currency rupees; assert_eq "$rc" 1 currency
  ko add lumen-tea --name "Lumen" --kind company --timezone Mars/Base; assert_eq "$rc" 1 tz
  ko add lumen-tea --name "Lumen" --kind company --gstin 123; assert_eq "$rc" 1 gstin
  ko add lumen-tea --kind company; assert_eq "$rc" 2 no-name
  assert_no "$KAITO_HOME/owners/lumen-tea"
  lumen; ko add lumen-tea --name x --kind company; assert_eq "$rc" 1 exists
  f="$KAITO_HOME/owners/lumen-tea/owner.json"
  edit() { node -e 'const fs=require("fs");const o=JSON.parse(fs.readFileSync(process.argv[1]));Object.assign(o,JSON.parse(process.argv[2]));fs.writeFileSync(process.argv[1],JSON.stringify(o))' "$f" "$1"; }
  cp "$f" "$HOME/good.json"
  edit '{"keys":{"instagram":"EAAG-not-a-path"}}'; ko resolve; assert_eq "$rc" 1 key-value
  case "$err" in *'keys.instagram must be the path of a key file'*) ;; *) echo "$err"; exit 1 ;; esac
  cp "$HOME/good.json" "$f"; edit '{"cloud_ok":"yes"}'; ko resolve; assert_eq "$rc" 1 cloud
  cp "$HOME/good.json" "$f"; edit '{"bindings":["relative/dir"]}'; ko resolve; assert_eq "$rc" 1 binding
  cp "$HOME/good.json" "$f"; edit '{"surprise":1}'; ko resolve; assert_eq "$rc" 1 unknown
  cp "$HOME/good.json" "$f"; printf '{not json' > "$f"; ko resolve; assert_eq "$rc" 1 json
  cp "$HOME/good.json" "$f"; edit '{"channels":{"instagram":"@lumentea.example"},"keys":{"instagram":"~/.config/meta/lumen-tea.env"}}'
  ko resolve; assert_eq "$rc" 0 good
}

test_shared_memory_root_refused() {
  mk_home; lumen; ira
  f="$KAITO_HOME/owners/ira-das/owner.json"
  node -e 'const fs=require("fs");const o=JSON.parse(fs.readFileSync(process.argv[1]));o.memory_root=process.argv[2];fs.writeFileSync(process.argv[1],JSON.stringify(o))' "$f" "$KAITO_HOME/owners/lumen-tea"
  ko resolve --owner ira-das; assert_eq "$rc" 1 rc
  case "$err" in *'share a memory folder'*) ;; *) echo "$err"; exit 1 ;; esac
}

test_wrong_owner_facts_never_load() {
  mk_home; lumen; ira; dir app; git -C "$d" init -q
  printf '%s\n' "- Lumen Tea ships first-flush Darjeeling" "rule: Lumen Tea posts in Bengali and English" > "$KAITO_HOME/owners/lumen-tea/memory/owner.md"
  printf '%s\n' "- Ira Das takes illustration commissions" "rule: Ira Das signs every post" > "$KAITO_HOME/owners/ira-das/memory/owner.md"
  (cd "$d" && sh "$MEM" note project "repo fact: the app builds with make") || exit 1
  out=$(cd "$d" && sh "$MEM" where task --owner ira-das) || exit 1
  has "$out" "owner=ira-das"; has "$out" "owner_file=$KAITO_HOME/owners/ira-das/memory/owner.md"
  has "$out" "rule: Ira Das signs every post"; has "$out" "- Ira Das takes illustration commissions"
  printf '%s\n' "$out" | grep -q 'repo fact' || { echo "  project memory missing"; exit 1; }
  printf '%s\n' "$out" | grep -qi 'lumen' && { echo "  lumen-tea leaked:"; printf '%s\n' "$out"; exit 1; }
  # without --owner no owner memory loads at all
  out=$(cd "$d" && sh "$MEM" where) || exit 1
  printf '%s\n' "$out" | grep -qiE 'lumen|ira das|^owner' && { echo "  owner memory without --owner:"; printf '%s\n' "$out"; exit 1; }
  # memory_root moves one owner's memory elsewhere, and only that folder is read
  mkdir -p "$HOME/vault/ira"; echo "- Ira vault fact" > "$HOME/vault/ira/owner.md"
  f="$KAITO_HOME/owners/ira-das/owner.json"
  node -e 'const fs=require("fs");const o=JSON.parse(fs.readFileSync(process.argv[1]));o.memory_root="~/vault/ira";fs.writeFileSync(process.argv[1],JSON.stringify(o))' "$f"
  out=$(cd "$d" && sh "$MEM" where --owner ira-das) || exit 1
  has "$out" "- Ira vault fact"; has "$out" "owner_file=$HOME/vault/ira/owner.md"
  printf '%s\n' "$out" | grep -q 'illustration commissions' && { echo "  old folder read"; exit 1; }
  (cd "$d" && sh "$MEM" where --owner nobody > /dev/null 2>&1); assert_eq "$?" 4 unknown
  return 0
}

test_owner_capture_lands_in_owner_memory() {
  mk_home; lumen; ira; dir app; git -C "$d" init -q
  lf="$KAITO_HOME/owners/lumen-tea/memory/owner.md"; jf="$KAITO_HOME/owners/ira-das/memory/owner.md"
  r=$(cd "$d" && echo "Lumen Tea captions lead with the estate name" | KAITO_TODAY=2026-11-26 sh "$MEM" capture convention --owner lumen-tea) || exit 1
  assert_eq "$r" saved saved
  grep -qx 'learn: convention 1 2026-11-26 Lumen Tea captions lead with the estate name' "$lf" || { cat "$lf"; exit 1; }
  r=$(cd "$d" && echo "Lumen Tea captions lead with the estate name" | KAITO_TODAY=2026-11-26 sh "$MEM" capture convention --owner lumen-tea) || exit 1
  assert_eq "$r" already_present again
  assert_no "$jf"
  ! grep -rq 'estate name' "$KAITO_HOME/memory/projects" 2>/dev/null || { echo "  landed in project memory"; exit 1; }
  ! grep -q 'estate name' "$KAITO_HOME/memory/global.md" 2>/dev/null || { echo "  landed in global"; exit 1; }
  grep -q ' owner:lumen-tea convention$' "$KAITO_HOME/owners/lumen-tea/memory/learning.log" || exit 1
  ! grep -q 'owner:' "$KAITO_HOME/memory/learning.log" 2>/dev/null || { echo "  owner capture in the shared log"; exit 1; }
  # global or project notes with --owner are refused, and an empty --owner never falls back to project memory
  (cd "$d" && sh "$MEM" note global "Lumen fact" --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 note-global
  (cd "$d" && sh "$MEM" note project "Lumen fact" --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 note-project
  (cd "$d" && echo "Empty owner lesson" | sh "$MEM" capture convention --owner "" > /dev/null 2>&1); assert_eq "$?" 2 empty-owner
  ! grep -rqE 'Lumen fact|Empty owner lesson' "$KAITO_HOME/memory" 2>/dev/null || { echo "  leaked into shared memory"; exit 1; }
  # global is refused with --owner; note owner and learn go to the owner file too
  (cd "$d" && echo "x y z" | sh "$MEM" capture preference global --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 global
  (cd "$d" && sh "$MEM" note owner "Ira Das invoices in INR" --owner ira-das) || exit 1
  (cd "$d" && sh "$MEM" learn preference "Ira Das prefers square crops" --owner ira-das) || exit 1
  grep -q 'Ira Das invoices in INR' "$jf" && grep -q '^learn: preference 1 .* Ira Das prefers square crops' "$jf" || { cat "$jf"; exit 1; }
  (cd "$d" && sh "$MEM" note owner "no owner named" > /dev/null 2>&1); assert_eq "$?" 2 note-no-owner
  # a learning recalls only for its owner, and forget with --owner removes it from that owner's file
  out=$(cd "$d" && sh "$MEM" where --owner lumen-tea); has "$out" "learn: Lumen Tea captions lead with the estate name"
  printf '%s\n' "$out" | grep -q 'square crops' && exit 1
  (cd "$d" && sh "$MEM" forget "Ira Das prefers square crops" owner --owner ira-das) || exit 1
  ! grep -q 'square crops' "$jf" || exit 1
  (cd "$d" && printf 'key %s%s\n' 'sk-' 'abcdefghijklmnopqrstuv' | sh "$MEM" capture worked --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 secret
  return 0
}

test_repo_memory_unchanged_without_business() {
  mk_home; dir app; git -C "$d" init -q
  # a copy of helpmekaito/scripts with no business skill beside it
  s="$(mktemp -d)/helpmekaito/scripts"; mkdir -p "$s"; cp "$REPO"/helpmekaito/scripts/*.sh "$REPO"/helpmekaito/scripts/*.mjs "$s/"
  r=$(cd "$d" && echo "Repo lesson stays in the repo" | sh "$s/kaito-mem.sh" capture convention) || exit 1
  assert_eq "$r" saved saved
  (cd "$d" && sh "$s/kaito-mem.sh" where) | grep -q 'Repo lesson stays in the repo' || exit 1
  (cd "$d" && sh "$s/kaito-mem.sh" where --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 no-business
}

test_links_and_gaps_refused() {
  skip_on_win "links are not real symlinks everywhere" && return 0
  mk_home; lumen; ira; dir app
  # an owner.md that links to another owner's file is never read or written
  echo "- Lumen secret recipe" > "$KAITO_HOME/owners/lumen-tea/memory/owner.md"
  ln -s "$KAITO_HOME/owners/lumen-tea/memory/owner.md" "$KAITO_HOME/owners/ira-das/memory/owner.md"
  out=$(cd "$d" && sh "$MEM" where --owner ira-das 2>&1); assert_eq "$?" 1 link-read
  printf '%s\n' "$out" | grep -q 'secret recipe' && exit 1
  (cd "$d" && sh "$MEM" note owner "x" --owner ira-das > /dev/null 2>&1); assert_eq "$?" 1 link-write
  assert_eq "$(cat "$KAITO_HOME/owners/lumen-tea/memory/owner.md")" "- Lumen secret recipe" untouched
  rm "$KAITO_HOME/owners/ira-das/memory/owner.md"
  ln "$KAITO_HOME/owners/lumen-tea/memory/owner.md" "$KAITO_HOME/owners/ira-das/memory/owner.md"
  (cd "$d" && sh "$MEM" where --owner ira-das > /dev/null 2>&1); assert_eq "$?" 1 hard-link
  rm "$KAITO_HOME/owners/ira-das/memory/owner.md"
  ln -s "$HOME/shared.log" "$KAITO_HOME/owners/ira-das/memory/learning.log"
  (cd "$d" && echo "Ira lesson" | sh "$MEM" capture worked --owner ira-das > /dev/null 2>&1); assert_eq "$?" 1 linked-log
  assert_no "$HOME/shared.log"; rm "$KAITO_HOME/owners/ira-das/memory/learning.log"
  # a folder without a record, or a linked owner folder, stops resolve instead of leaving one owner as the only one
  mkdir "$KAITO_HOME/owners/half-done"; ko resolve; assert_eq "$rc" 1 no-record
  rmdir "$KAITO_HOME/owners/half-done"
  ln -s "$HOME" "$KAITO_HOME/owners/linked"; ko resolve; assert_eq "$rc" 1 linked-dir
  rm "$KAITO_HOME/owners/linked"; mkdir "$HOME/away"; ln -s "$HOME/away" "$KAITO_HOME/owners/linked"
  ko add linked --name x --kind company; assert_eq "$rc" 1 add-over-link
  assert_no "$HOME/away/owner.json"; rm "$KAITO_HOME/owners/linked"
  # a line break in a path is refused
  f="$KAITO_HOME/owners/ira-das/owner.json"
  node -e 'const fs=require("fs");const o=JSON.parse(fs.readFileSync(process.argv[1]));o.memory_root=process.argv[2]+"\n/x";fs.writeFileSync(process.argv[1],JSON.stringify(o))' "$f" "$KAITO_HOME/owners/lumen-tea/memory"
  ko resolve --owner ira-das; assert_eq "$rc" 1 newline
}

test_add_refuses_memory_overlap() {
  mk_home; lumen
  f="$KAITO_HOME/owners/lumen-tea/owner.json"
  node -e 'const fs=require("fs");const o=JSON.parse(fs.readFileSync(process.argv[1]));o.memory_root=process.argv[2];fs.writeFileSync(process.argv[1],JSON.stringify(o))' "$f" "$KAITO_HOME/owners/ira-das/memory"
  ko add ira-das --name "Ira Das" --kind person; assert_eq "$rc" 1 overlap
  assert_no "$KAITO_HOME/owners/ira-das/owner.json"
  ko resolve; assert_eq "$rc" 0 still-resolves
}

test_invalid_json_does_not_print_contents() {
  mk_home; lumen
  printf '%s\n' '{"keys": "sensitive-fixture-value"' > "$KAITO_HOME/owners/lumen-tea/owner.json"
  ko resolve; assert_eq "$rc" 1 invalid-json
  case "$err" in *sensitive-fixture-value*) echo '  invalid JSON leaked its contents'; exit 1 ;; esac
}

test_owner_forget_does_not_change_shared_memory() {
  mk_home; lumen; dir app; git -C "$d" init -q
  (cd "$d" && sh "$MEM" learn worked 'shared lesson') || exit 1
  (cd "$d" && sh "$MEM" forget 'shared lesson' --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 1 no-owner-lesson
  (cd "$d" && sh "$MEM" promote 'shared lesson' project --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 shared-scope
  (cd "$d" && sh "$MEM" where) | grep -q '^learn: shared lesson \[L' || exit 1
  (cd "$d" && sh "$MEM" note owner 'sk-''abcdefghijklmnopqrstuv' --owner lumen-tea > /dev/null 2>&1); assert_eq "$?" 2 key-note
}

# A fictional sent-mail export with two plain-text messages.
sent_mbox() {
  cat > "$1" <<'MAIL'
From fixture@example.com Mon Jan  1 00:00:00 2026
From: Fixture <fixture@example.com>
To: buyer@example.com
Subject: Tea samples
Content-Type: text/plain; charset=utf-8

Hi there. The samples ship on Friday. Tell me which blend you liked.

From fixture@example.com Tue Jan  2 00:00:00 2026
From: Fixture <fixture@example.com>
To: buyer@example.com
Subject: Invoice
Content-Type: text/plain; charset=utf-8

Thanks. The invoice is attached. A private detail stays out.

MAIL
}

test_voice_for_owner_writes_owner_file() {
  mk_home; sent_mbox "$HOME/sent.mbox"
  lumen
  python3 "$REPO/ops/business/scripts/kaito-voice.py" "$HOME/sent.mbox" --owner lumen-tea > "$HOME/o" || exit 1
  grep -q '^voice=.*/owners/lumen-tea/voice.md$' "$HOME/o" || { cat "$HOME/o"; exit 1; }
  grep -q '2 sent messages' "$KAITO_HOME/owners/lumen-tea/voice.md" || exit 1
  grep -rq 'private detail' "$KAITO_HOME" && exit 1
  # the user's voice pillar is not touched by an owner run
  assert_no "$KAITO_HOME/memory/handoff/voice.md"
}

test_voice_without_owner_goes_to_the_pillar() {
  mk_home; sent_mbox "$HOME/sent.mbox"
  ph=$(mktemp -d)
  if (cd "$ph" && HOME="$ph" KAITO_HOME="$ph/k" sh "$REPO/helpmekaito/scripts/kaito-mem.sh" pillars status) > /dev/null 2>&1; then
    python3 "$REPO/ops/business/scripts/kaito-voice.py" "$HOME/sent.mbox" > "$HOME/o" 2>&1 || { cat "$HOME/o"; exit 1; }
    v="$KAITO_HOME/memory/handoff/voice.md"
    grep -q "^voice=$v$" "$HOME/o" || { cat "$HOME/o"; exit 1; }
    grep -q '^\*\*Email\.\*\* From 2 sent messages: .*(inferred)$' "$v" || { cat "$v"; exit 1; }
    # a second run replaces the line, never adds a second one
    python3 "$REPO/ops/business/scripts/kaito-voice.py" "$HOME/sent.mbox" > /dev/null 2>&1 || exit 1
    assert_eq "$(grep -c '^\*\*Email\.\*\*' "$v")" 1 one_line
  else
    rc=0; python3 "$REPO/ops/business/scripts/kaito-voice.py" "$HOME/sent.mbox" > "$HOME/o" 2>&1 || rc=$?
    assert_eq "$rc" 1 refused_without_pillars
    grep -q '^kaito-voice: could not write the voice pillar' "$HOME/o" || { cat "$HOME/o"; exit 1; }
  fi
  grep -rq 'private detail' "$KAITO_HOME" && exit 1
  assert_no "$KAITO_HOME/owners"
}
