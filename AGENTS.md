# Kaito Skills repository rules

- Put each skill family in one top-level bundle. List its skills in `bundle.json`, each with a `domain` and a one-line `use`, and give each skill its own `SKILL.md`. Skills with no family stay at the top level and are listed in `tools/standalone.json`. To add a skill: add the folder, add its entry to `bundle.json`, run `node tools/build-catalog.mjs`. `tools/check-layout.mjs` checks the layout.
- Vendor runtime files only. Keep upstream `LICENSE` and `NOTICE` files. Leave out upstream tests, CI files, build output and dependencies.
- Add a row for every skill in the matching file under `helpmekaito/references/domains/`. `helpmekaito/scripts/check-routes.sh` must print `routes ok`. Never edit the generated blocks in `README.md` and `THIRD_PARTY_LICENSES.md` or the files under `helpmekaito/references/bundles/` by hand; `node tools/build-catalog.mjs --check` fails when they are stale. `tools/validate-skills.mjs` checks the skill name and description.
- Keep private data out of the repo. Use the fictional owner fixtures for examples and tests. Privacy tests read denylisted names from a local denylist file. Keep those names out of code. Run `tools/privacy-scan.mjs` before committing.
- Commit as the repo's configured Git user. Check `git config user.name` and `git config user.email`. Leave AI co-author and generated-with trailers out of commit messages.
- For a large task, give each whole module to one agent (about five in parallel), merge all branches into one, run the full suite once, hand failures to one fix agent, and ship one PR. See `helpmekaito/references/models.md`.
- Tests use local fixtures and never reach real services. Build agents run only their own test files. The lead runs the full `tests/run.sh` suite once on the combined branch. CI runs it in every test job.
- Ship working behavior with no runtime stubs.
- Write short, plain docs. Use direct sentences and skip em dashes and marketing filler.

## Routing

- The router reads at most three files for a task part: `helpmekaito/SKILL.md`, one domain table, and one bundle index when a domain row links it (`../bundles/<bundle>.md`). It never reads a second index.
- A domain table has at most 15 skill rows. Over the cap, or when one bundle's family fills most of a table, keep the common first pick and any skill an overlap rule needs as rows, and collapse the long tail into one row that links the bundle index and says what the family covers.
- A skill is routed when a row names it or it is a member of a bundle that a row links. `check-routes.sh` also fails on a table over the cap, a link to a missing bundle, and a skill named in rows of two tables with no overlap rule.
- Keep each bundle `use` line near 50 characters. A skill that keys the entities and voice pillars sits within a few hundred bytes of the 5000 token ceiling on a three-read route. Check with `node tools/measure-route.mjs <skill>@<domain>`.
- Before a release, run `node tools/route-eval.mjs --cmd "<command that reads a prompt on stdin and prints the answer>"` to see how well a model picks. It is manual and not part of CI.
