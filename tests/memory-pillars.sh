#!/bin/sh
# Pillar helpers for the memory tests. Source after lib.sh and mk_home.
# use_pillars: point MEM at a copy of the scripts and references folders, so a test may swap helpers. The copy runs the
# real pillar engine (kaito-pillars.mjs) and starts with the seven pillars made from their templates.
# PM is the memory folder. pline <pillar> <section> <text>: the line is in that section of handoff/<pillar>.md (with or without a bullet).

use_pillars() {
  _pd="$HOME/kaito-copy/helpmekaito"; rm -rf "$_pd"; mkdir -p "$_pd" || exit 1
  cp -R "$REPO/helpmekaito/scripts" "$REPO/helpmekaito/references" "$_pd/" || exit 1
  MEM="$_pd/scripts/kaito-mem.sh"; PM=$(sh "$MEM" dir)
  (cd "${P:-$HOME}" && sh "$MEM" pillars init > /dev/null) || exit 1
}

pline() {
  [ -f "$PM/handoff/$1.md" ] || return 1
  awk -v sec="## $2" -v t="$3" '
    /^## / { in_sec = ($0 == sec); next }
    in_sec { l = $0; sub(/^[-*] /, "", l); if (l == t) found = 1 }
    END { exit !found }' "$PM/handoff/$1.md"
}
# side <id>: the sidecar record of one id, as compact JSON ("null" when there is none)
side() { node -e 'const fs=require("fs");let d={};try{d=JSON.parse(fs.readFileSync(process.argv[1],"utf8"))}catch{};console.log(JSON.stringify(d[process.argv[2]]??null))' "$PM/handoff/.meta.json" "$1"; }
