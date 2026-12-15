# Pillar setup

Read this only when the session hook or `kaito-mem.sh pillars status` prints a `pillars:` line. `M=~/.kaito/store/helpmekaito/scripts/kaito-mem.sh`. The seven pillars live in `<memory root>/handoff/`: `00-start-here` (the index), `founder`, `preferences`, `state`, `entities`, `voice`, `prompt-log`. They are plain prose that must read well pasted into a web chat. Do the setup, then go on with the user's task in the same turn.

## `pillars: new` (a new user)

1. `sh $M pillars init`. It creates the seven files from blank templates and prints `sources:` (files on this machine worth reading) and `gaps:` (empty sections).
2. Read the listed sources, newest and most personal first. Never read a file it did not list, and never copy secrets, ids or one-off status.
3. For each fact the sources show, write one line: `sh $M pillars set <pillar> "<section>" "<line>" --inferred`. One fact per line, in plain words, in the section it belongs to (the template's hint line says what goes there). Inferred lines are guesses, not facts.
4. `sh $M pillars gaps`. Build one short batch of questions from it, at most six, the ones whose answers change how you work (who the user is, the businesses they run, how they write, where tasks live), and ask them once. Offer the inferred lines as "I read that ...; right?" so one answer confirms several.
5. Record the answers: `pillars set ... --replace "<inferred text>"` for a corrected line, `sh $M pillars confirm <pillar> "<match>"` for each confirmed one (`--all` when the user confirms a whole pillar). Leave what the user skipped empty; never fill a gap with a guess.

## `pillars: missing=<list>`

Run `sh $M pillars init`; it creates only the missing files. Fill those as in steps 2 to 5, asking only about the new files' gaps.

## `pillars: outdated=<list>`

The files use an older layout. Run `sh $M backup --label pre-pillars`, then `sh $M pillars migrate`. It adds missing sections and the marker and keeps every line. Tell the user in one line, with the backup path it printed.

## Web chat with no file access

`sh $M pillars export --task "<task>" --out <file>` writes one Markdown bundle with the same sections `load` would pick. The user pastes it into the chat; the chat hands back exact lines and target files, which you write with `pillars set`.
