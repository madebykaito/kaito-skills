# Start here

How the memory pillars in this folder work. With kaito-skills and a shell, do not read these files one by one: run `kaito-mem.sh pillars load --skill <skill> --task "<prompt>"`, which prints only the sections the task needs. Without a shell, read this file first; it says which of the other files to load.

## What to load
_Which pillar to read for which kind of task._

| File | Load it when |
|---|---|
| founder.md | Every task. Who the user is, accounts, people, tools. |
| preferences.md | Every task. How the user wants work done. |
| state.md | Every task. What is open right now. |
| entities.md | A business, client or product is named. |
| voice.md | Drafting anything in the user's name. |
| prompt-log.md | The prompt is terse or unclear. |

With kaito-skills, `kaito-mem.sh pillars load` reads these and picks the sections a task needs. In a web chat with no file access, paste the bundle from `kaito-mem.sh pillars export`.

## Which source wins
_The order to trust when two sources disagree._

- The user's words in the current conversation win over every file.
- state.md wins over older notes for what is open now.
- A pillar wins over a project memory file for facts about the user. A project file wins for facts about one repo.
- A business owner folder wins for that business's brand voice, ICP and offers. entities.md only points to it.
- A line that ends in "(inferred)" is a guess, not a fact. Confirm it before acting on it.
- When two files still disagree, say so, note it under "Unconfirmed or contradictory" in entities.md, and ask the user.

## Where a new fact goes
_One home per kind of fact, so nothing is stored twice._

- A rule or correction about how to work: preferences.md.
- The user, their accounts, people or tools: founder.md.
- A change in what is open, waiting or scheduled: state.md, rewritten whole with `kaito-mem.sh pillars state`.
- A business, client or product, or a decision about one: entities.md.
- A wording habit or a channel's style: voice.md.
- A recurring ask or a way the user phrases things: prompt-log.md.
- A fact about one repo: that repo's project memory file, not a pillar.

Add one line with `kaito-mem.sh pillars set`. Pass `--inferred` when the line is a guess.

## Boundaries
_What never goes in these files._

- No password, key or token. Write where a credential lives, never its value.
- No code blocks. Code stays in the repo.
- Plain prose that reads well pasted into a web chat: no ids or metadata on lines.
- Keep state.md under 4 KB and drop items finished more than 14 days ago.
- Keep each business's facts apart from every other business.

<!-- kaito-pillar: 00-start-here v1 -->
