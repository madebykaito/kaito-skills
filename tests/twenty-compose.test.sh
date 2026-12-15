#!/bin/sh
. "$(dirname "$0")/lib.sh"

test_template_exists() {
  mk_home
  assert_file "$REPO/ops/business/engines/twenty/compose.yml"
  grep -q 'twentycrm/twenty:' "$REPO/ops/business/engines/twenty/compose.yml"
  grep -q '127\.0\.0\.1:' "$REPO/ops/business/engines/twenty/compose.yml"
}
