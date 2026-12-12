# Memory

Notes live in the memory folder: `sh ~/.kaito/store/helpmekaito/scripts/kaito-mem.sh dir` prints it (`memory.path` in `~/.kaito/config.json`, default `~/.kaito/memory`). It holds `MEMORY.md` (index), `global.md`, `projects/<slug>.md`, `managers/` (board maps: `trello.json`, `plane.json` and a readable `.md` of each) and `tasks/` (see [tasks.md](tasks.md)) and `learning.log` (one line per captured learning). Read notes with `kaito-mem.sh where`.

Notes are facts you looked up. What the user or the work taught you (corrections, preferences, what worked or failed, unwritten conventions) is a learning: capture it with `kaito-mem.sh capture <kind>`, not `note` ([learning.md](learning.md)).

## Read

`kaito-mem.sh where` prints, within one byte budget (default 6000, `memory.where_bytes` in `~/.kaito/config.json`): the header (`slug=`, `project_file=`, `indexed=`, `closeout_missed:`, `workspace:`, tracker and board lines, `codegraph:`, a `local_skills:` count, `conflicts:`, `curate_due:`), then rules, then up to ten learnings (seven project or owner, three global), then facts newest first, one per topic. Each entry ends with its `[id]`. What does not fit is counted in a last `more:` line; `kaito-mem.sh show [--topic <t>] [--type fact|learn|rule]` lists every entry with its fields. `MEMORY.md`, the archive and the `brief_fp:` hash are never printed.

Entries scoped to a path, skill or tool load only when asked: `where --path <file>`, `where --skill <name>`, `where --tool <name>` print the matching entries, or nothing. A guarded entry (`status=guarded`, see the guard ladder in [learning.md](learning.md)) is never printed by `where`.

`where task` also starts a routed task in the per-machine closeout state, `~/.kaito/closeout/<slug>` (one line per task), `<slug>.task` (start, session, loaded ids, votes) and `<slug>.inbox` (possible corrections). None of it is in the memory folder, so it does not sync ([learning.md](learning.md)).

## Entry lines

A fact is `- <date> <text>`, a learning `learn: <kind> <seen> <last confirmed> <text>`, a rule `rule: <text>`. Any of them may end in metadata, `<!-- id=L7f3a2c topic=test-command scope=path:tools/** help=1 harm=0 supersedes=L1b2c3d -->`; a guarded entry adds `status=guarded enforced-by=<path or note>`. Lines without it still work, and their id comes from their text. Old copies of kaito-skills read the comment as text.

## Project file

Project facts live in `projects/<slug>.md`. `kaito-mem.sh slug` prints the project's memory slug. It comes from the repo's `origin` remote (the first remote when there is no `origin`), not the checkout path. The remote is reduced to host and path: credentials, port, query and fragment are dropped, a trailing `/` and `.git` are removed, and the host is lower-cased. An SSH host alias is resolved to its real host (`ssh -G`). The slug is the repo name followed by 8 hex characters of a hash of that remote. Checkouts and worktrees of one repo share the file. A repo with no network remote (no remote, a local path or `file://`) keeps the old slug: the folder name plus a hash of its path. Outside git, a folder uses the nearest folder above it that already has a project file. A folder whose subfolders are git repos is a workspace: `where` prints `workspace: <n> repos`, and project writes are refused there (global and owner writes still work).

The task folders under `tasks/` and the codegraph index use the checkout slug (`kaito-codegraph.sh slug`), not the project slug.

Old per-checkout project files are merged into the repo's file the first time a command uses it, and the old file moves to `projects/.migrated/`. If the merge cannot run (read-only memory, busy lock), reads still include the old file and the merge happens on a later run. A file the automatic step cannot reach (for example one from another machine's path) is merged by hand:
`sh ~/.kaito/store/helpmekaito/scripts/kaito-mem.sh merge <old-slug>`
where `<old-slug>` is the file name under `projects/` without `.md`. It must be a single name, and it must not be the current project's file.

## Owner memory

Business work for one owner (a brand the user runs, see the `business` skill) adds that owner's memory. Pass `--owner <id>`, the id `kaito-owner.mjs resolve` printed:

- `kaito-mem.sh where task --owner <id>` prints the usual lines plus `owner=`, `owner_file=` and that owner's `owner.md`: `rule:` lines, learnings and facts. Owner facts come first in the facts section. No other owner's file is read.
- `kaito-mem.sh capture <kind> --owner <id>`, `learn <kind> "<text>" --owner <id>` and `note owner "<text>" --owner <id>` write to the owner's file only. `global` with `--owner` is refused.
- `forget|promote "<text>" owner --owner <id>` changes the owner's file only.
- `note global|project` with `--owner` is refused: those files are read in every other owner's tasks.

Owner captures are logged in the owner's own `learning.log`, not the shared one. A linked `owner.md` or memory folder is refused.

The owner's file is `owner.md` in its `memory_root`, or in `~/.kaito/owners/<id>/memory/`. It is not indexed in `MEMORY.md` and not mirrored to Obsidian; point `memory_root` into the vault instead. Without `--owner` no owner memory is read or written, and repo memory works as before.

## Store

- Stack facts (framework, package manager, test runner).
- Verify commands (the exact build, test and lint commands).
- The codegraph decision (`kaito-mem.sh codegraph-decision yes|no`).
- The project brief and local skills ([project.md](project.md)).

## Never store

- Secrets: keys, tokens, passwords. The script rejects the obvious shapes only, so do not rely on it.
- Code or diffs.
- One-off task state or progress in notes. Tasks live in `tasks/` through `kaito-tasks.sh`, never in notes.

## Write

`~/.kaito/store/helpmekaito/scripts/kaito-mem.sh note global "<text>"` for facts true everywhere.
`~/.kaito/store/helpmekaito/scripts/kaito-mem.sh note project "<text>" [--topic <t>]` for facts about the current project. A note with the topic of an existing fact replaces it, and the old one moves to the archive. A note that repeats one (80% of its words) confirms it instead of adding a line.
`kaito-mem.sh capture|learn|forget|promote|vote|guard` for `learn:` and `rule:` lines ([learning.md](learning.md)).
`kaito-mem.sh forget "<id or text>"` retires a fact, learning or rule to the archive. `kaito-mem.sh archive list` shows the archive, `archive restore <id>` brings one back.
`kaito-mem.sh set board|brief_fp "<value>"` for keyed project lines. A project's `tracker:` and `tracking:` lines are written only by `kaito-tasks.sh tracker` and `tracking` ([tasks.md](tasks.md)).

One line per note; line breaks are flattened. `note` and `capture` refuse, with `rejected: <reason>` and exit 65, text under 20 or over 300 characters, ticket ids, commit hashes, status words (done, merged, WIP, PR #n, currently, today, this session) and home paths. Rewrite it as what stays true; `--force` skips this check, never the secret check. If it prints that memory is read-only, carry on, do not retry.

The archive is `projects/.archive/<slug>.md` and `.archive/global.md` (an owner's is `.archive/owner.md` beside `owner.md`). It is never loaded.

## Upkeep

`kaito-mem.sh compact` lists what a clean-up would change and changes nothing: near duplicates merged (counts added up), one fact per topic, single-seen learnings and untopiced facts not confirmed for 60 days (`--days <n>`) archived, `MEMORY.md` lines of missing files dropped, `learning.log` lines older than 90 days dropped. It also lists project files whose folder is gone and sync conflict copies. `compact --apply` makes the changes and keeps a `.bak` of each changed file; add `--orphans` to archive the files of missing folders. Merge conflict copies (`name 2.md`, `conflicted copy`) by hand.

Writes go to a temp file renamed into place under `.lock`, which records pid, host, time and a token. A lock whose writer has exited on this machine, or one from another machine older than five minutes, is removed with a notice. A writer checks its token before each rename and stops with exit 74 when its lock was taken.

## Obsidian

The scripts mirror notes to Obsidian through its REST API when `obsidian.enabled` is true. Do not also write them through an Obsidian MCP. When the memory folder is inside the vault (`obsidian.vault_root`), there is nothing to mirror.
