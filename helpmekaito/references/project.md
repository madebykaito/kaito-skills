# Project context

helpmekaito learns each repo once and refreshes when it changes. `S=~/.kaito/store/helpmekaito/scripts`.

## When

On a routed task in a git repo, run `sh $S/kaito-project.sh changed`.

- `new` or `changed`: run `sh $S/kaito-project.sh scan`, write the brief, then `sh $S/kaito-project.sh record`.
- `same`: use the project file as it is.

## Codegraph

`where` prints `indexed=no` and the project file has no `codegraph:` line: follow `codegraph.auto_index` in `~/.kaito/config.json`. `ask`: ask once, then `sh $S/kaito-mem.sh codegraph-decision yes|no`; on yes run `sh $S/kaito-codegraph.sh init`. `true`: init without asking. `false`: skip. `indexed=no` with a `codegraph: yes` line (another checkout said yes): init without asking.

## The brief

Up to ten `kaito-mem.sh note project "<text>" --topic <t>` lines, only what the scan and a quick read of the instruction files show. Give each line a topic (`stack`, `test-command`, `layout`, `rules`):

- Stack and package manager.
- The exact build, test and lint commands.
- Where the code lives (top folders and what they hold). With `indexed=yes`, take this from `codegraph_explore`.
- Rules from `AGENTS.md`, `CLAUDE.md` or similar that change how to work here.

A note with an existing topic replaces that fact, so a refresh rewrites the brief without stacking lines. Architecture beyond that is read per task, not stored.

The brief and the `local_skill:` lines belong to the repo, not the checkout. Checkouts and worktrees of one repo share them: `record` in one checkout replaces the brief fingerprint and the `local_skill:` list for all checkouts of that repo. Checkouts whose brief inputs match share one brief; a checkout whose inputs differ re-records the brief when you switch to it.

## Local skills

`record` saves one `local_skill:` line per skill in `.claude/skills/` and `.agents/skills/`. `M=$S/kaito-mem.sh`.

- `sh $M where --skills [--domain <d>]` prints them, best record first: `local_skill: <name> <path> [<domain>] [<record>] <description>`. `--domain` keeps that domain's skills and the ones with no domain. `where` alone prints only `local_skills: <n>`.
- In routing, a local skill that fits the request beats a store skill, and beats a store skill of the same name, unless its record says `weak`. A `weak` skill stays listed and usable.
- A skill the user names still wins.
- Claude: the repo's `.claude/skills` are already in the session; invoke by name through the Skill tool.
- Codex and other hosts: the `local_skill:` path is relative to the repo root. Read that file and follow it, resolving its own relative paths against its folder.
- A path that no longer exists is dropped on the next `record`.

### Domain

The domain is one of the thirteen in `SKILL.md` step 2. `record` takes it from `domain:` or `metadata.domain` in the skill's frontmatter, else keeps the one set before, else prints `needs_domain: <name>: <description>`. Choose it from the description and run `sh $M skills domain <name> <domain>`. A domain in the frontmatter wins again on the next `record`. The project file keeps it after a tab, `<TAB>domain=<d>`; a line without one fits every domain.

### Record

`sh $M skills stats [--repo|--all] [--skill <name>] [--json]` counts each skill's tasks in the telemetry log, chained skills included: routed, done, partial, failed, abandoned, open, retries, corrections, last used. `--repo` is the default. `kind` is `local`, `user` (promoted) or `store`. A task with no outcome, or a missed closeout, is `open`.

`where --skills` tags a skill `[<word> <done>/<finished>]`. Finished is done + partial + failed + abandoned; open tasks do not count.

- `weak`: at least 3 finished and done is under half of them.
- `ok`: at least 3 finished and done is half or more.
- `new`: 1 or 2 finished. No tag: none finished.

Order: `ok`, then `new` and untagged, then `weak`; inside a group the higher share of done first (untagged counts as half), then more finished tasks. A record counts only the tasks that ran that copy: `pillars load` records in the route whether each skill came from this repo (`local`), the user store (`user`) or the store, and a route without that counts as store. Pass the copy you chose with `pillars load ... --kind local|user|store` (or `<name>=<kind>,...` for a chain); without it a `weak` copy is recorded as store. A local skill is judged on this repo's tasks, a user skill on its tasks in every repo. An end closes one route only.

### Promote and demote

A local skill that has proved itself can work in every repo, on this machine only.

1. `sh $M skills promote <name>` checks the files for secrets, lists them with sizes and saves a proposal (`review list` shows it). It copies nothing. Show the list to the user. A line that looks like a secret stops it with the file and line.
2. After the user says yes: `sh $M skills promote <name> --apply` copies the folder to `~/.kaito/local-skills/<name>/`. If the files changed since the proposal, it refuses: propose again.

`where --skills` then prints `user_skill: <name> <absolute path> <domain or -> [<record>] <description>` in every repo, then one line that says how to use it: on any host, read that file and follow it. The repo's own local skill of the same name wins over it and hides it; both win over a store skill. The copy does not follow later edits: promote again to replace it.

`sh $M skills demote <name>` lists what it would delete; after the user says yes, `--apply` deletes that copy. It takes only the exact name of a promoted skill. The repo's own skill stays.

Promote, demote, `skills domain` and `restore` refuse when `~/.kaito/local-skills` is a link or a file. `review apply <id>` applies that proposal only if the files still match it; a reject and an apply never both win. A crash during the copy leaves the proposal `applying`: after ten minutes, run `skills promote <name>` again, which removes the partial copy and reopens it.
