#!/bin/sh
. "$(dirname "$0")/lib.sh"
. "$(dirname "$0")/memory-pillars.sh"
MEM="$REPO/helpmekaito/scripts/kaito-mem.sh"
CG="$REPO/helpmekaito/scripts/kaito-codegraph.sh"

proj() { P="$(mktemp -d)/$1"; mkdir -p "$P"; P=$(cd "$P" && pwd -P); }

test_where_in_git() {
  mk_home; proj app; git -C "$P" init -q; mkdir -p "$P/sub"; mkdir "$P/.codegraph"
  out=$(cd "$P/sub" && sh "$MEM" where)
  s=$(sh "$CG" slug "$P")
  echo "$out" | grep -qx "slug=$s" || { echo "$out"; exit 1; }
  echo "$out" | grep -qx "project_file=$KAITO_HOME/memory/projects/$s.md" || exit 1
  echo "$out" | grep -qx 'indexed=yes' || exit 1
  assert_no "$KAITO_HOME/memory"
}

test_where_outside_git() {
  mk_home; proj plain
  out=$(cd "$P" && sh "$MEM" where)
  echo "$out" | grep -qx "slug=$(sh "$CG" slug "$P")" || exit 1
  echo "$out" | grep -qx 'indexed=n/a' || exit 1
  mkdir -p "$KAITO_HOME/memory"; echo "- projects/other-1a2b3c4d.md github.com/example/other" > "$KAITO_HOME/memory/MEMORY.md"
  echo "- global fact" > "$KAITO_HOME/memory/global.md"
  out=$(cd "$P" && sh "$MEM" where)
  # the index names other projects: it is never printed (it used to fill every project's output)
  ! echo "$out" | grep -q 'other' || { echo "$out"; exit 1; }
  # global memory lives in the pillars now: where only says that global.md waits for its migration
  ! echo "$out" | grep -q 'global fact' || { echo "$out"; exit 1; }
  echo "$out" | grep -qx 'global: 1 entries in global.md belong in the pillars; run kaito-mem.sh global migrate' || { echo "$out"; exit 1; }
}

test_no_index_offer_for_home() {
  mk_home
  (cd "$HOME" && sh "$MEM" where) | grep -qx 'indexed=n/a' || exit 1
  (cd / && sh "$MEM" where) | grep -qx 'indexed=n/a' || exit 1
}

test_note_project_creates_index_line_once() {
  mk_home; proj app; s=$(sh "$CG" slug "$P")
  (cd "$P" && sh "$MEM" note project "uses pnpm for every package") || exit 1
  (cd "$P" && sh "$MEM" note project "the tests run with pnpm test") || exit 1
  f="$KAITO_HOME/memory/projects/$s.md"
  assert_eq "$(grep -c "^- $(date +%Y-%m-%d) " "$f")" 2 notes
  assert_eq "$(grep -c "projects/$s.md" "$KAITO_HOME/memory/MEMORY.md")" 1 index
  use_pillars
  (cd "$P" && sh "$MEM" note global "prefers short answers") || exit 1
  pline preferences 'While working' 'prefers short answers' || exit 1
  assert_no "$KAITO_HOME/memory/global.md"
}

test_note_rejects_secret() {
  mk_home; proj app
  for t in "API_KEY=abc" "my token: x" "Password = hunter2" "api-key:z"; do
    (cd "$P" && sh "$MEM" note project "$t" 2>/dev/null); rc=$?
    assert_eq "$rc" 2 "$t"
  done
  assert_no "$KAITO_HOME/memory"
}

test_codegraph_decision() {
  mk_home; proj app; s=$(sh "$CG" slug "$P")
  (cd "$P" && sh "$MEM" codegraph-decision no && sh "$MEM" codegraph-decision yes)
  assert_eq "$(grep -c '^codegraph:' "$KAITO_HOME/memory/projects/$s.md")" 1 once
  grep -qx 'codegraph: yes' "$KAITO_HOME/memory/projects/$s.md" || exit 1
}

test_note_read_only_fallback() {
  skip_on_win "chmod cannot make a folder read-only" && return 0
  [ "$(id -u)" != 0 ] || { echo "skip: root ignores read-only folders"; return 0; }
  mk_home; proj app
  mkdir -p "$KAITO_HOME/memory"; chmod 555 "$KAITO_HOME/memory"
  out=$(cd "$P" && sh "$MEM" note project "x"); rc=$?
  chmod 755 "$KAITO_HOME/memory"
  assert_eq "$rc" 0 rc
  assert_eq "$out" "memory is read-only here; to allow Codex writes run setup and answer yes to codexwrite" msg
}

test_tracker_write_respects_the_memory_lock() {
  mk_home; proj app
  (cd "$P" && sh "$MEM" note project "keep this note in project memory") || exit 1
  lock="$KAITO_HOME/memory/.lock"
  mkdir "$lock"
  printf '%s\n' "$$" > "$lock/owner"
  tasks="$REPO/helpmekaito/scripts/kaito-tasks.sh"
  out=$(cd "$P" && sh "$tasks" tracker add linear team "Example" 2>&1)
  assert_eq "$?" 1 busy
  assert_eq "$out" "kaito-tasks: memory is busy; try again after the other write finishes" msg
  assert_eq "$(cat "$lock/owner")" "$$" owner
  rm "$lock/owner"; rmdir "$lock"
  (cd "$P" && sh "$tasks" tracker add linear team "Example") || exit 1
  out=$(cd "$P" && sh "$MEM" where)
  printf '%s\n' "$out" | grep -q '^tracker: linear team Example' || exit 1
  printf '%s\n' "$out" | grep -q 'keep this note' || exit 1
}

test_mirror_called() {
  mk_home; proj app
  d=$(mktemp -d); mkdir -p "$d"; cp "$MEM" "$d/"; cp "$CG" "$d/"; cp "$REPO/helpmekaito/scripts/kaito-memory-lock.sh" "$REPO/helpmekaito/scripts/kaito-memory.mjs" "$REPO/helpmekaito/scripts/kaito-ledger.mjs" "$d/"
  printf '#!/bin/sh\necho "$@" >> "$HOME/mirror.log"\nexit 1\n' > "$d/kaito-obsidian.sh"; chmod +x "$d/kaito-obsidian.sh"
  (cd "$P" && sh "$d/kaito-mem.sh" note project "a project fact for the mirror") || exit 1
  grep -qx "push projects/$(sh "$CG" slug "$P").md" "$HOME/mirror.log" || { cat "$HOME/mirror.log"; exit 1; }
  # a global write pushes the pillar it changed; the sidecar is not a note
  use_pillars; cp "$d/kaito-obsidian.sh" "$(dirname "$MEM")/kaito-obsidian.sh"; : > "$HOME/mirror.log"
  (cd "$P" && sh "$MEM" note global "a global fact for the mirror") || exit 1
  grep -qx 'push handoff/preferences.md' "$HOME/mirror.log" || { cat "$HOME/mirror.log"; exit 1; }
  ! grep -q 'meta.json' "$HOME/mirror.log" || { cat "$HOME/mirror.log"; exit 1; }
}

test_note_is_literal() {
  mk_home; proj app; s=$(sh "$CG" slug "$P")
  (cd "$P" && sh "$MEM" note project 'run grep "\d+" a\tb\nc\cd')
  want='run grep "\d+" a\tb\nc\cd'
  grep -qF "$want" "$KAITO_HOME/memory/projects/$s.md" || { cat "$KAITO_HOME/memory/projects/$s.md"; exit 1; }
  assert_eq "$(wc -l < "$KAITO_HOME/memory/projects/$s.md" | tr -d ' ')" 1 lines
  (cd "$P" && sh "$MEM" where) | grep -qF "$want" || exit 1
}

test_note_newline_and_secret_shapes() {
  mk_home; P="$(mktemp -d)/app"; mkdir -p "$P"; git -C "$P" init -q
  (cd "$P" && sh "$REPO/helpmekaito/scripts/kaito-mem.sh" note project "a fact that spans lines
codegraph: yes") || exit 1
  ! grep -rq '^codegraph:' "$KAITO_HOME/memory/projects" || exit 1
  (cd "$P" && sh "$REPO/helpmekaito/scripts/kaito-mem.sh" note global "password is hunter2" 2>/dev/null) && exit 1
  assert_no "$KAITO_HOME/memory/.lock"
}

test_dir_default_and_custom() {
  mk_home
  assert_eq "$(sh "$MEM" dir)" "$KAITO_HOME/memory" default
  mkdir -p "$KAITO_HOME"; printf '{"memory":{"path":"~/vault/kaito"}}' > "$KAITO_HOME/config.json"
  assert_eq "$(sh "$MEM" dir)" "$HOME/vault/kaito" custom
  proj app; use_pillars; (cd "$P" && sh "$MEM" note global "the memory folder moved fine") || exit 1
  assert_eq "$PM" "$HOME/vault/kaito" pillars_dir
  pline preferences 'Memory' 'the memory folder moved fine' || exit 1
}

test_custom_path_note_where_decision() {
  mk_home; proj app; s=$(sh "$CG" slug "$P")
  mkdir -p "$KAITO_HOME"; printf '{"memory":{"path":"~/mem"}}' > "$KAITO_HOME/config.json"
  (cd "$P" && sh "$MEM" note project "uses pnpm for every package" && sh "$MEM" codegraph-decision yes) || exit 1
  grep -q 'uses pnpm' "$HOME/mem/projects/$s.md" || exit 1
  grep -qx 'codegraph: yes' "$HOME/mem/projects/$s.md" || exit 1
  grep -q "projects/$s.md" "$HOME/mem/MEMORY.md" || exit 1
  out=$(cd "$P" && sh "$MEM" where)
  echo "$out" | grep -qx "project_file=$HOME/mem/projects/$s.md" || { echo "$out"; exit 1; }
  echo "$out" | grep -q 'uses pnpm' || exit 1
  assert_no "$KAITO_HOME/memory"
}

test_where_board_and_skills_first() {
  mk_home; proj app
  (cd "$P" && sh "$MEM" set board "trello b1 Main" && sh "$MEM" set brief_fp abc123 && sh "$MEM" codegraph-decision yes &&
    printf 'one\t.claude/skills/one/SKILL.md\tdoes one\n' | sh "$MEM" local-skills) || exit 1
  for i in $(seq 1 60); do (cd "$P" && sh "$MEM" note project "a plain project fact number $i") || exit 1; done
  out=$(cd "$P" && sh "$MEM" where)
  assert_eq "$(echo "$out" | sed -n 4p)" "board: trello b1 Main" board
  assert_eq "$(echo "$out" | sed -n 5p)" "codegraph: yes" codegraph
  # the host already has the repo's skills: where prints a count, where --skills the lines
  assert_eq "$(echo "$out" | sed -n 6p)" "local_skills: 1; kaito-mem.sh where --skills lists them" skills
  assert_eq "$(echo "$out" | grep -c '^local_skill:')" 0 "no skill lines"
  ! echo "$out" | grep -q 'abc123' || { echo "brief_fp printed"; exit 1; }
  assert_eq "$(cd "$P" && sh "$MEM" where --skills)" "local_skill: one .claude/skills/one/SKILL.md does one" "where --skills"
  [ "$(printf '%s\n' "$out" | wc -c)" -le 6000 ] || { echo "over budget"; exit 1; }
  echo "$out" | grep -q '^- a plain project fact number 60 \[' || { echo "newest fact missing"; exit 1; }
}

test_set_and_local_skills_replace() {
  mk_home; proj app; s=$(sh "$CG" slug "$P"); f="$KAITO_HOME/memory/projects/$s.md"
  (cd "$P" && sh "$MEM" set board "trello b1 A" && sh "$MEM" set board "trello b2 B" && sh "$MEM" set brief_fp x1 && sh "$MEM" set brief_fp x2 &&
    printf 'a\tpa\tda\nb\tpb\tdb\n' | sh "$MEM" local-skills && printf 'c\tpc\tdc\n' | sh "$MEM" local-skills) || exit 1
  assert_eq "$(grep -c '^board:' "$f")" 1 board
  grep -qx 'board: trello b2 B' "$f" || exit 1
  grep -qx 'brief_fp: x2' "$f" || exit 1
  assert_eq "$(grep -c '^local_skill:' "$f")" 1 skills
  grep -qx 'local_skill: c pc dc' "$f" || exit 1
  assert_eq "$(grep -c "projects/$s.md" "$KAITO_HOME/memory/MEMORY.md")" 1 index
  (cd "$P" && sh "$MEM" set board "token: abc" 2>/dev/null); assert_eq "$?" 2 secret
  (cd "$P" && sh "$MEM" set other x 2>/dev/null); assert_eq "$?" 2 key
  (cd "$P" && printf 'a\tp\tpassword is x\n' | sh "$MEM" local-skills 2>/dev/null); assert_eq "$?" 2 secret2
  grep -qx 'board: trello b2 B' "$f" || exit 1
}

test_non_git_subfolder_uses_the_nearest_project_above() {
  mk_home; proj notes; mkdir -p "$P/sub/deep"
  (cd "$P" && sh "$MEM" note project "the notes folder keeps meeting notes") || exit 1
  assert_eq "$(cd "$P/sub/deep" && sh "$MEM" slug)" "$(sh "$CG" slug "$P")" slug
  (cd "$P/sub/deep" && sh "$MEM" where) | grep -q 'keeps meeting notes' || exit 1
  (cd "$P/sub/deep" && sh "$MEM" note project "a second fact from a subfolder") || exit 1
  assert_eq "$(ls "$KAITO_HOME/memory/projects" | grep -c '\.md$')" 1 "one project file"
  # with no project above, a plain folder keeps its own slug
  proj other; mkdir -p "$P/sub"
  assert_eq "$(cd "$P/sub" && sh "$MEM" slug)" "$(sh "$CG" slug "$P/sub")" own
}

test_workspace_folder_refuses_project_writes() {
  mk_home; proj ws; git -C "$P" init -q a >/dev/null; mkdir "$P/b"; git -C "$P/b" init -q
  out=$(cd "$P" && sh "$MEM" where) || exit 1
  echo "$out" | grep -qx 'workspace: 2 repos; project memory below for 0 of them; project writes need cd into one repo' || { echo "$out"; exit 1; }
  ! echo "$out" | grep -q 'is off' || exit 1
  err=$(cd "$P" && sh "$MEM" note project "a fact for the whole folder" 2>&1); assert_eq "$?" 2 note
  case "$err" in *"holds 2 git repos"*) ;; *) echo "$err"; exit 1 ;; esac
  (cd "$P" && printf '%s\n' 'a lesson for the whole folder' | sh "$MEM" capture convention >/dev/null 2>&1); assert_eq "$?" 2 capture
  (cd "$P" && sh "$MEM" set board "trello b1 Main" >/dev/null 2>&1); assert_eq "$?" 2 set
  assert_no "$KAITO_HOME/memory/projects"
  use_pillars
  (cd "$P" && sh "$MEM" note global "global facts still save from here") || exit 1
  pline preferences 'While working' 'global facts still save from here' || exit 1
  # inside one of the repos, project memory works
  (cd "$P/a" && sh "$MEM" note project "repo a has its own memory") || exit 1
}

test_workspace_loads_child_repo_memory() {
  mk_home; proj ws
  for r in shop blog notes; do git -C "$P" init -q "$r" >/dev/null; done
  (cd "$P/shop" && sh "$MEM" note project "shop exports orders as weekly CSV files") || exit 1
  (cd "$P/blog" && sh "$MEM" note project "blog posts go out on Thursday mornings") || exit 1
  out=$(cd "$P" && sh "$MEM" where) || exit 1
  echo "$out" | grep -q '^workspace: 3 repos; project memory below for 2 of them' || { echo "$out"; exit 1; }
  for x in 'repo: shop' 'repo: blog' 'weekly CSV' 'Thursday mornings'; do echo "$out" | grep -q "$x" || { echo "missing $x"; echo "$out"; exit 1; }; done
  out=$(cd "$P" && sh "$MEM" where --task "fix the export in shop") || exit 1
  echo "$out" | grep -q 'weekly CSV' || { echo "$out"; exit 1; }
  ! echo "$out" | grep -q 'Thursday mornings' || { echo "$out"; exit 1; }
}

test_stale_lock_is_broken_and_a_live_one_is_not() {
  mk_home; proj app; lock="$KAITO_HOME/memory/.lock"; host=$(uname -n | tr ' ' '-')
  mkdir -p "$lock"
  sh -c 'exit 0' & dead=$!; wait "$dead"
  printf '%s %s %s\n' "$dead" "$host" "$(date +%s)" > "$lock/owner"
  err=$(cd "$P" && sh "$MEM" note project "saved after a crashed writer" 2>&1) || { echo "$err"; exit 1; }
  case "$err" in *"removed a stale memory lock (pid $dead on $host has exited)"*) ;; *) echo "notice: $err"; exit 1 ;; esac
  assert_no "$lock"
  mkdir -p "$lock"; printf '%s %s %s\n' "$$" other-host 1000000000 > "$lock/owner"
  (cd "$P" && sh "$MEM" note project "saved after an old lock elsewhere" 2>/dev/null) || exit 1
  mkdir -p "$lock"; printf '%s\n' "$$" > "$lock/owner"; touch -t 202001010000 "$lock/owner" "$lock"
  (cd "$P" && sh "$MEM" note project "saved after an old-format lock" 2>/dev/null) || exit 1
  assert_eq "$(grep -c '^- ' "$KAITO_HOME/memory/projects/$(sh "$CG" slug "$P").md")" 3 saved
  # a live writer on this host is never broken
  mkdir -p "$lock"; printf '%s %s %s\n' "$$" "$host" "$(date +%s)" > "$lock/owner"
  (cd "$P" && sh "$MEM" note project "must wait for the live writer" >/dev/null 2>&1); assert_eq "$?" 74 busy
  assert_eq "$(cut -d' ' -f1 "$lock/owner")" "$$" kept
  rm -r "$lock"
}

test_writes_leave_no_temp_files_and_record_the_lock_owner() {
  mk_home; proj app; use_pillars
  (cd "$P" && sh "$MEM" note project "one fact written atomically" && sh "$MEM" note global "a global fact written atomically" &&
    printf '%s\n' 'a lesson written atomically' | sh "$MEM" capture convention >/dev/null) || exit 1
  assert_eq "$(find "$KAITO_HOME/memory" -name '*.tmp' | wc -l | tr -d ' ')" 0 temp
  assert_no "$KAITO_HOME/memory/.lock"
  . "$REPO/helpmekaito/scripts/kaito-memory-lock.sh"
  ( memory_lock "$KAITO_HOME/memory" && cat "$KAITO_HOME/memory/.lock/owner" ) > "$HOME/owner" || exit 1
  grep -qx "[0-9]* $(uname -n | tr ' ' '-') [0-9]* [0-9]*-[0-9]*-[0-9a-f]*" "$HOME/owner" || { cat "$HOME/owner"; exit 1; }
  assert_no "$KAITO_HOME/memory/.lock"
}

test_where_reports_sync_conflict_copies_once() {
  mk_home; proj app
  (cd "$P" && sh "$MEM" note project "a project fact before the conflict") || exit 1
  : > "$KAITO_HOME/memory/global 2.md"; mkdir -p "$KAITO_HOME/memory/projects" "$KAITO_HOME/memory/handoff"
  : > "$KAITO_HOME/memory/projects/app (conflicted copy 2026-06-01).md"
  : > "$KAITO_HOME/memory/handoff/preferences 2.md"
  out=$(cd "$P" && sh "$MEM" where)
  assert_eq "$(echo "$out" | grep -c '^conflicts:')" 1 once
  echo "$out" | grep -qx 'conflicts: 3 sync conflict copies (global 2.md, projects/app (conflicted copy 2026-06-01).md, handoff/preferences 2.md); merge them by hand, then delete them' || { echo "$out"; exit 1; }
  (cd "$P" && sh "$MEM" compact) | grep -qx 'conflict: handoff/preferences 2.md is a sync conflict copy; merge it by hand, then delete it' || exit 1
}

# B6: a writer whose lock was broken stops with 74 instead of overwriting the later write; a running writer on this
# host keeps its lock however old it is
test_a_writer_that_lost_its_lock_does_not_commit() {
  mk_home; proj app; pf="$KAITO_HOME/memory/projects/$(sh "$CG" slug "$P").md"
  (cd "$P" && sh "$MEM" note project "the first fact before the race") || exit 1
  mkdir "$HOME/slow"  # writer A pauses in the engine, after it took the lock and before its rename
  printf '#!/bin/sh\ncase "$*" in *"kaito-memory.mjs put"*) sleep 5 ;; esac\nexec "%s" "$@"\n' "$(command -v node)" > "$HOME/slow/node"
  chmod +x "$HOME/slow/node"
  ( cd "$P" && PATH="$HOME/slow:$PATH" KAITO_LOCK_HOST=host-a sh "$MEM" note project "writer a paused before its rename" 2> "$HOME/a.err"; echo $? > "$HOME/a.rc" ) &
  a=$!
  sleep 3  # A's lock is now older than B's stale limit; B acts as another machine
  (cd "$P" && KAITO_LOCK_HOST=host-b KAITO_LOCK_STALE=1 sh "$MEM" note project "writer b saved after breaking the lock" 2>/dev/null) || exit 1
  wait "$a"
  assert_eq "$(cat "$HOME/a.rc")" 74 a_stopped
  grep -q 'memory is busy' "$HOME/a.err" || { cat "$HOME/a.err"; exit 1; }
  grep -q 'writer b saved' "$pf" || { cat "$pf"; exit 1; }
  if grep -q 'writer a paused' "$pf"; then echo "A overwrote B"; cat "$pf"; exit 1; fi
  grep -q 'the first fact' "$pf" || exit 1
  # this host, a live pid, an old start time: still live
  lock="$KAITO_HOME/memory/.lock"; mkdir -p "$lock"
  printf '%s %s %s %s\n' "$$" "$(uname -n | tr ' ' '-')" 1000000000 old-token > "$lock/owner"
  (cd "$P" && KAITO_LOCK_STALE=1 sh "$MEM" note project "must wait for the old live writer" >/dev/null 2>&1); assert_eq "$?" 74 old_but_live
  rm -r "$lock"
}
