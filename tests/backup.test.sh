#!/bin/sh
. "$(dirname "$0")/lib.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"

# seed: a small memory folder with nested files, an archive and a pillar sidecar
seed() {
  M="$KAITO_HOME/memory"; mkdir -p "$M/projects/.archive" "$M/handoff" "$M/tasks/app"
  printf '%s\n' '- projects/app.md example.com/app' > "$M/MEMORY.md"
  printf '%s\n' '- 2026-06-01 the app uses pnpm' 'rule: run the tests before a commit' > "$M/projects/app.md"
  printf '%s\n' '- old fact <!-- id=F1234abcd archived=2026-05-01 why=retired -->' > "$M/projects/.archive/app.md"
  printf '# preferences\n\n## While working\n\n- Keep answers short\n' > "$M/handoff/preferences.md"
  printf '{"R1234abcd":{"seen":2,"help":1,"harm":0,"confirmed":"2026-06-01","src":"preference"}}\n' > "$M/handoff/.meta.json"
  printf 'first task\n' > "$M/tasks/app/index.md"
  P="$HOME/app"; mkdir -p "$P"
  K=$(cd "$KAITO_HOME" && pwd -P); M=$K/memory  # backups print real paths
}
mem() { (cd "$P" && KAITO_TODAY=2026-06-10 sh "$MEM" "$@"); }
B="memory-backup-2026-06-10"

test_backup_writes_a_verified_manifest() {
  mk_home; seed
  out=$(mem backup) || { echo "$out"; exit 1; }
  b="$K/$B"
  assert_eq "$(echo "$out" | sed -n 1p)" "backup: $b" path
  assert_eq "$(echo "$out" | sed -n 2p)" "files=6 bytes=$(cat "$M/MEMORY.md" "$M/projects/app.md" "$M/projects/.archive/app.md" "$M/handoff/preferences.md" "$M/handoff/.meta.json" "$M/tasks/app/index.md" | wc -c | tr -d ' ') verified" counts
  echo "$out" | sed -n 3p | grep -qF "restore: sh '$(cd "$REPO/helpmekaito/scripts" && pwd -P)/kaito-mem.sh' restore '$b' --yes" || { echo "$out"; exit 1; }
  for f in MEMORY.md projects/app.md projects/.archive/app.md handoff/preferences.md handoff/.meta.json tasks/app/index.md; do
    cmp -s "$M/$f" "$b/$f" || { echo "  differs: $f"; exit 1; }
  done
  node -e '
    const fs = require("fs"), c = require("crypto"), [b] = process.argv.slice(1);
    const m = JSON.parse(fs.readFileSync(b + "/kaito-backup.json", "utf8"));
    if (m.version !== 1 || m.files !== 6 || m.entries.length !== 6) throw new Error("bad counts");
    let n = 0;
    for (const e of m.entries) { const d = fs.readFileSync(b + "/" + e.path); n += d.length;
      if (c.createHash("sha256").update(d).digest("hex") !== e.sha256 || d.length !== e.size) throw new Error("bad hash " + e.path); }
    if (n !== m.bytes) throw new Error("bad bytes");' "$b" || exit 1
  assert_no "$b.partial"
  assert_no "$M/.lock"
  # a second backup the same day gets its own folder, a label goes in the name
  mem backup > /dev/null && mem backup --label pre-pillars > /dev/null || exit 1
  assert_file "$KAITO_HOME/$B-2/kaito-backup.json"
  assert_file "$KAITO_HOME/$B-pre-pillars/kaito-backup.json"
  (mem backup --label 'bad label' 2>/dev/null); assert_eq "$?" 2 bad_label
}

test_backup_stops_on_files_not_downloaded_from_icloud() {
  mk_home; seed
  : > "$M/projects/.other.md.icloud"  # how iCloud marks a file it has not downloaded
  out=$(mem backup 2>&1); assert_eq "$?" 1 refused
  echo "$out" | grep -q 'not downloaded' || { echo "$out"; exit 1; }
  echo "$out" | grep -qx '  projects/other.md' || { echo "$out"; exit 1; }
  assert_eq "$(ls "$KAITO_HOME" | grep -c memory-backup)" 0 no_backup
}

test_restore_round_trip_brings_back_deleted_and_changed_files() {
  mk_home; seed
  mem backup > /dev/null || exit 1
  rm "$M/tasks/app/index.md"
  printf '%s\n' '- 2026-06-11 a later change' >> "$M/projects/app.md"
  printf 'new\n' > "$M/handoff/state.md"
  out=$(mem restore 2026-06-10 --yes) || { echo "$out"; exit 1; }
  echo "$out" | grep -q "^restored: $K/$B -> $M, files=6" || { echo "$out"; exit 1; }
  assert_eq "$(cat "$M/tasks/app/index.md")" "first task" deleted_back
  assert_eq "$(cat "$M/projects/app.md")" "- 2026-06-01 the app uses pnpm
rule: run the tests before a commit" changed_back
  assert_no "$M/handoff/state.md"
  assert_no "$M/kaito-backup.json"
  pre=$(echo "$out" | sed -n 's/^previous memory: //p')
  case "$pre" in "$K"/memory-pre-restore-*) ;; *) echo "pre: $pre"; exit 1 ;; esac
  assert_eq "$(cat "$pre/handoff/state.md")" new "the replaced memory is kept"
  assert_no "$pre/.lock"
  assert_no "$M/.lock"
  assert_file "$KAITO_HOME/$B/kaito-backup.json"  # the backup itself stays
  # the memory commands work on the restored folder
  mem note project 'a note after the restore works' || exit 1
}

test_restore_refuses_a_corrupted_backup() {
  mk_home; seed
  mem backup > /dev/null || exit 1
  printf 'tampered\n' >> "$KAITO_HOME/$B/projects/app.md"
  before=$(cd "$M" && find . -type f | sort | xargs cat)
  out=$(mem restore "$KAITO_HOME/$B" --yes 2>&1); assert_eq "$?" 1 refused
  echo "$out" | grep -q 'restore refused: the backup does not match its manifest' || { echo "$out"; exit 1; }
  echo "$out" | grep -q 'projects/app.md' || { echo "$out"; exit 1; }
  assert_eq "$(cd "$M" && find . -type f | sort | xargs cat)" "$before" unchanged
  assert_eq "$(ls "$KAITO_HOME" | grep -c pre-restore)" 0 no_move
  # a missing file and a broken manifest are refused too
  mem backup --label two > /dev/null || exit 1
  rm "$KAITO_HOME/$B-two/tasks/app/index.md"
  (mem restore "$KAITO_HOME/$B-two" --yes > /dev/null 2>&1); assert_eq "$?" 1 missing_file
  mem backup --label three > /dev/null || exit 1
  printf '{"version":1,"entries":[{"path":"../x","size":1,"sha256":"%064d"}]}' 0 > "$KAITO_HOME/$B-three/kaito-backup.json"
  (mem restore "$KAITO_HOME/$B-three" --yes > /dev/null 2>&1); assert_eq "$?" 1 bad_manifest
  (mem restore 2026-01-01 > /dev/null 2>&1); assert_eq "$?" 4 no_backup_that_day
  (mem restore 2026-06-10 > /dev/null 2>&1); assert_eq "$?" 2 several_that_day
  (mem restore > /dev/null 2>&1); assert_eq "$?" 2 usage
}

test_restore_without_yes_changes_nothing() {
  mk_home; seed
  mem backup > /dev/null || exit 1
  printf 'later\n' >> "$M/projects/app.md"
  before=$(cd "$M" && find . -type f | sort | xargs cat)
  out=$(mem restore 2026-06-10) || { echo "$out"; exit 1; }
  echo "$out" | grep -qx "backup: $K/$B verified, files=6 bytes=[0-9]*" || { echo "$out"; exit 1; }
  echo "$out" | grep -q "^would move: $M -> $K/memory-pre-restore-" || { echo "$out"; exit 1; }
  echo "$out" | grep -qx 'nothing was changed; add --yes to restore' || { echo "$out"; exit 1; }
  assert_eq "$(cd "$M" && find . -type f | sort | xargs cat)" "$before" unchanged
  assert_eq "$(ls "$KAITO_HOME" | grep -c -e pre-restore -e restore-)" 0 nothing_moved
}

test_restore_waits_for_a_busy_lock() {
  mk_home; seed
  mem backup > /dev/null || exit 1
  mkdir "$M/.lock"; printf '%s\n' "$$ $(uname -n | tr ' ' '-') $(date +%s) tok" > "$M/.lock/owner"
  (mem restore 2026-06-10 --yes > /dev/null 2>&1); assert_eq "$?" 74 busy
  assert_eq "$(ls "$KAITO_HOME" | grep -c pre-restore)" 0 no_move
  rm -r "$M/.lock"
}
