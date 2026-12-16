#!/bin/sh
# Fake pmf-skill for tests: generate copies the vendored schemas into pmf-<short_id>/schemas, validate passes.
# Logs each call to $PMF_FAKE_LOG. FAKE_PMF_FAIL=generate|validate makes that subcommand fail.
here="$(cd "$(dirname "$0")" && pwd -P)"
data="$here/../../../pmf/pmf-research/vendor/pmf_skill/data/schemas"
[ -z "${PMF_FAKE_LOG:-}" ] || echo "$*" >> "$PMF_FAKE_LOG"
cmd=$1; shift
[ "${FAKE_PMF_FAIL:-}" != "$cmd" ] || { echo "fake $cmd failed" >&2; exit 7; }
case "$cmd" in
  generate)
    while [ $# -gt 0 ]; do case "$1" in --config) cfg=$2; shift ;; --output) outd=$2; shift ;; esac; shift; done
    id=$(sed -n 's/^ *short_id: *"\{0,1\}\([a-z0-9-]*\)"\{0,1\} *$/\1/p' "$cfg")
    mkdir -p "$outd/pmf-$id/schemas" "$outd/pmf-$id/references" || exit 1
    for f in "$data"/*.schema.json; do case "$f" in */config.schema.json) ;; *) cp "$f" "$outd/pmf-$id/schemas/" ;; esac; done
    echo "created=8 updated=0 unchanged=0 refused=0" ;;
  validate) echo "all checks passed" ;;
  *) echo "fake: unknown $cmd" >&2; exit 2 ;;
esac
