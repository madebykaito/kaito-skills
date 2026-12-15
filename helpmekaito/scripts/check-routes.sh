#!/bin/sh
# Drift check for the three-level lookup (router, one domain table, at most one bundle index).
# Fails when: a skill has no route (no domain row names it and no domain row links its bundle); a row or recipe
# names a skill with no folder; a skill is named in rows of two domain tables with no overlap rule for it (or a
# reviewed entry in kaito-routes.mjs); a domain table has more than 15 skill rows; a row links a bundle that
# does not exist. Bundle members come from the catalog (bundle.json), not from generated index files.
# Lists routed skills that are user-only (disable-model-invocation) or carry hooks. Run from anywhere in the
# repo or the installed store. Exits 1 on drift.
here="$(cd "$(dirname "$0")/.." && pwd -P)"
exec node "$here/scripts/kaito-routes.mjs" check "$here"
