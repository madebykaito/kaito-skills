# Task manager onboarding

Read this only when `kaito-tasks.sh status` shows `onboarding: pending`. `S=~/.kaito/store/helpmekaito/scripts`. Day-to-day task work is [tasks.md](tasks.md).

`./setup` runs this when it has a terminal. If `sh $S/kaito-tasks.sh status` shows `onboarding: pending`, finish the first step not yet done, in chat. Ask one question at a time. "skip" at any step sets `tasks.state` to `skipped`; stop asking.

1. **Manager.** "Where do you keep tasks: Trello, Plane, Linear, Obsidian, Asana, Jira, something else, or nowhere?" Then `node $S/kaito-json.mjs set ~/.kaito/config.json tasks.manager '"<trello|plane|linear|obsidian|asana|jira|other|none>"'` and `tasks.steps.manager true`.
2. **Memory folder.** Never ask for a vault path; read the vaults Obsidian knows from its `obsidian.json` (macOS `~/Library/Application Support/obsidian/`, Linux `~/.config/obsidian/`, Windows `%APPDATA%\obsidian\`).
   - Obsidian manager: no vault found means "Install Obsidian and create or open a vault first"; stop here. Otherwise list the vaults by number, let the user pick one, and offer `<vault>/kaito` as the memory folder.
   - Other managers: "Memory lives in `~/.kaito/memory`. Use another folder?"
   - On a path: set `memory.path`. If it is inside a known vault, set `obsidian.vault_root` to that vault. Set `tasks.steps.memory true`.
3. **Credentials.**
   - Trello: if `status` shows `credentials: no`, tell the user to run `sh ~/.kaito/store/helpmekaito/scripts/kaito-tasks.sh login` in their terminal. It explains how to get the key and token and stores them safely. Never ask for a key or token in chat, and never read `~/.kaito/.env`. Suggest the Trello connector too (Claude settings, Connectors, Trello) for reads the script does not cover.
   - Plane: same `login` command; it asks for the workspace slug and a personal API key (and the URL of a self-hosted Plane). The same rule holds: never ask for the key in chat. If the user will not make a key and the Plane MCP tools are in the session, use the MCP path below and set `tasks.steps.credentials true`.
   - Linear: same `login` command; it asks for a personal API key (Linear, Settings, Security & access, Personal API keys). One key covers the whole workspace. A `LINEAR_API_KEY` already in `~/.config/linear/.env` is used too. The same rule holds: never ask for the key in chat. If the user will not make a key and the Linear MCP tools are in the session, use the MCP path below and set `tasks.steps.credentials true`.
   - Asana, Jira, others: check their MCP tools are in the session. If not, tell the user to add the connector and come back.
   - Obsidian, none: nothing to do.
4. **Discovery consent.** For Trello, Plane and Linear, run `kaito-tasks.sh boards` and show the board (Plane: project, Linear: team) names as a numbered list, never the ids. Ask which to use: numbers, "all" or "none". Then ask:
   > Sync these boards' structure into local memory? That is lists, labels, custom fields and their options, members (id and username), every ID, and a short summary of how cards are written. No card contents are stored.

   For Plane the structure is states, modules, labels, members (id and name), every ID and a summary of how work items are written; no work item contents.

   For Linear the structure is states, projects, labels, members (id and name), every ID and a summary of how issues are written; no issue contents.

   Run `kaito-tasks.sh consent yes|no <boardId>...`, then `kaito-tasks.sh discover` on yes. Asana/Jira: same question; on yes, read the structure through the MCP and write `<memory>/managers/<name>.md` in the same shape as `trello.md`.
5. Set `tasks.state` to `done`.
