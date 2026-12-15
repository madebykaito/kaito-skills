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

`record` writes one `local_skill: <name> <path> <description>` line per skill in `.claude/skills/` and `.agents/skills/`.

- In routing, a local skill that fits the request beats a store skill, and beats a store skill of the same name.
- A skill the user names still wins.
- `where` prints only `local_skills: <n>`. `kaito-mem.sh where --skills` prints the `local_skill:` lines.
- Claude: the repo's `.claude/skills` are already in the session; invoke by name through the Skill tool.
- Codex and other hosts: run `kaito-mem.sh where --skills`. The `local_skill:` path is relative to the repo root. Read that file and follow it, resolving its own relative paths against its folder.
- A path that no longer exists is dropped on the next `record`.
