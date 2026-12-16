#!/bin/sh
# campaign, format-pick and post-kit: the launch folder, its stages, checks and gates. No network, no real browser.
. "$(dirname "$0")/lib.sh"
C="$REPO/campaign/campaign/scripts/campaign.py"
PICK="$REPO/campaign/format-pick/scripts/pick.py"
PK="$REPO/campaign/post-kit/scripts/postkit.py"
have_py3() { command -v python3 > /dev/null 2>&1; }
camp() { python3 "$C" "$@" --campaign "$D"; }
# stage: the stage status prints
stage() { camp status | sed -n 's/^stage=//p'; }
start() {
  mk_home; D="$HOME/launch"; CAMPAIGN_TODAY=2026-01-06; export CAMPAIGN_TODAY
  camp init --product "Lumen first flush" --owner lumen-tea --goal "launch list sign-ups" > /dev/null || exit 1
}
findings() { for c in communities competitors market-behavior search-trends; do echo '{"sources":[{"id":"s1"}]}' > "$D/pmf/findings/$c-2026-01-05.json"; done; }
audience() {
  cat > "$D/audience.md" <<'E'
# Audience card

## Who
Office workers in Kolkata who drink tea at their desk.

## Jobs
When the afternoon drags, I want a proper cup, so I can reset.

## Pains in their words
- "the canteen tea tastes like boiled milk" https://example.com/t/1
- "I never know how long to steep it" https://example.com/t/2
- "loose leaf feels like too much work at a desk" https://example.com/t/3

## Objections
Too fussy for the office. No proof yet.

## Triggers
A bad cup at 4 pm.

## Awareness
Problem aware: they complain about office tea and do not name a fix.

## Hook angles
- Effort contrast: three minutes against the canteen queue.
E
}
brief() {
  cat > "$D/brief.md" <<'E'
# Brief

## Product
Lumen first flush, 100 g. Join the launch list.

## Buyer
Office workers in Kolkata who drink tea at their desk.

## Problem
"I never know how long to steep it"

## Message
Good tea needs three minutes, not thirty seconds.

## Proof
- First flush is picked in spring (owner record)
- Steeping time changes bitterness https://example.com/steep

## Action
Join the launch list. Target: 200 sign-ups.

## Never say
No health claims.
E
}
trends() {  # trends <file> <evidence> <sources json>
  printf '{"scanned":"2026-01-05","rows":[{"id":"pov-desk-ritual","kind":"format","platform":"instagram","what":"POV desk ritual","why_it_works":"The viewer finishes the routine in their head.","metric":{"value":2400000,"what":"views on the top example"},"sources":%s,"evidence":"%s","use":"reference"}]}\n' "$3" "$2" > "$1"
}
TWO='[{"url":"https://example.com/a","seen":"2026-01-05"},{"url":"https://example.com/b","seen":"2026-01-05"}]'
ONE='[{"url":"https://example.com/a","seen":"2026-01-05"}]'
to_gate_plan() {  # everything up to the plan gate, with one scripted carousel post
  start; findings; audience; brief; camp gate positioning --verdict yes > /dev/null || exit 1
  trends "$HOME/t.json" verified "$TWO"; camp trends add --file "$HOME/t.json" > /dev/null || exit 1
  echo '# Plan' > "$D/plan.md"; printf 'date,channel,kind,slug,goal\n2026-01-12,instagram,carousel,steep,sign-ups\n' > "$D/calendar.csv"
  camp post add --channel instagram --slug steep --kind carousel --date 2026-01-12 > /dev/null || exit 1
  P="$D/posts/01-instagram-steep"
  python3 - "$P/post.json" <<'E' || exit 1
import json, sys
p = json.load(open(sys.argv[1]))
p.update(status="scripted", trend="pov-desk-ritual", hook="Your tea is not weak. You are rushing it.",
         caption="Three minutes. That is all a first flush asks for.", cta="Join the launch list", hashtags=["darjeeling", "looseleaf"],
         format={"template": "carousel", "why": "A saveable three step routine fits the desk drinker who steeps by guesswork."})
json.dump(p, open(sys.argv[1], "w"))
E
  echo 'Slide notes.' > "$P/script.md"
}
slides() {
  cat > "$P/work/slides.json" <<'E'
{"template": "carousel", "slides": [
  {"kicker": "First flush", "title": "Your tea is not weak. You are rushing it."},
  {"kicker": "Step 1", "title": "Water just off the boil", "body": "Wait a minute after the kettle clicks."},
  {"title": "Three minutes. Then pour.", "note": "Join the launch list"}]}
E
}
fake_browser() {  # a browser that writes the file named by --screenshot and logs its arguments
  CHROME_BIN="$HOME/fake-chrome"; export CHROME_BIN
  cat > "$CHROME_BIN" <<E
#!/bin/sh
for a in "\$@"; do case "\$a" in --screenshot=*) printf PNG > "\${a#--screenshot=}" ;; esac; done
echo "\$@" >> "$HOME/chrome.log"
E
  chmod +x "$CHROME_BIN"
}

test_init_makes_the_folder_and_refuses_a_second_time() {
  have_py3 || return 0
  start
  for f in campaign.json brief.md audience.md ledger.md pmf/findings trends posts assets; do [ -e "$D/$f" ] || { echo "missing $f"; exit 1; }; done
  assert_eq "$(stage)" pmf stage
  camp init --product x > /dev/null 2>&1; assert_eq "$?" 3 'second init'
  python3 "$C" status --campaign "$HOME/nowhere" > /dev/null 2>&1; assert_eq "$?" 1 'not a campaign'
}

test_stages_advance_in_order() {
  have_py3 || return 0
  start
  echo '{}' > "$D/pmf/findings/communities-2026-01-05.json"
  camp status | grep -q 'why=no finding yet for: communities, competitors' || { echo 'an empty file counted as a finding'; exit 1; }
  echo '{"sources":[{"id":"s1"}]}' > "$D/pmf/findings/communities-2026-01-05.json"
  camp status | grep -q 'why=no finding yet for: competitors, market-behavior, search-trends' || { camp status; exit 1; }
  findings; assert_eq "$(stage)" audience 'after findings'
  audience; assert_eq "$(stage)" brief 'after audience'
  brief; assert_eq "$(stage)" gate:positioning 'after brief'
  camp gate plan --verdict yes > /dev/null 2>&1; assert_eq "$?" 3 'a later gate is refused'
  camp gate positioning --verdict yes > /dev/null || exit 1
  assert_eq "$(stage)" trends 'after gate 1'
  camp gate positioning --verdict yes > /dev/null 2>&1; assert_eq "$?" 3 'a passed gate is not passed twice'
  echo 'changed' >> "$D/brief.md"; assert_eq "$(stage)" gate:positioning 'an edited brief reopens the gate'
  brief; assert_eq "$(stage)" trends 'the approved brief holds the gate'
}

test_audience_needs_quotes_with_sources() {
  have_py3 || return 0
  start; audience
  camp audience check > /dev/null || exit 1
  sed 's| https://example.com/t/2||' "$D/audience.md" > "$HOME/a" && cp "$HOME/a" "$D/audience.md"
  out=$(camp audience check 2>&1); assert_eq "$?" 5 'quote with no source'
  echo "$out" | grep -q 'a quote needs its source link' || { echo "$out"; exit 1; }
  audience; sed 's|"the canteen tea tastes like boiled milk"|canteen tea is poor|' "$D/audience.md" > "$HOME/a" && cp "$HOME/a" "$D/audience.md"
  out=$(camp audience check 2>&1); echo "$out" | grep -q 'quoted word for word' || { echo "$out"; exit 1; }
}

test_brief_is_capped_and_sourced() {
  have_py3 || return 0
  start; brief
  camp brief check > /dev/null || exit 1
  sed 's| (owner record)||' "$D/brief.md" > "$HOME/b" && cp "$HOME/b" "$D/brief.md"
  out=$(camp brief check 2>&1); assert_eq "$?" 5 'unsourced proof'
  echo "$out" | grep -q 'proof line needs a source link' || { echo "$out"; exit 1; }
  brief; i=0; while [ $i -lt 60 ]; do echo 'More and more detail that belongs in another file.' >> "$D/brief.md"; i=$((i + 1)); done
  out=$(camp brief check 2>&1); echo "$out" | grep -q 'over the 2000' || { echo "$out"; exit 1; }
}

test_trends_need_sources_dates_and_expire() {
  have_py3 || return 0
  start; findings; audience; brief; camp gate positioning --verdict yes > /dev/null
  trends "$HOME/t.json" verified "$ONE"
  out=$(camp trends add --file "$HOME/t.json" 2>&1); assert_eq "$?" 5 'verified with one source'
  echo "$out" | grep -q 'verified needs two sources' || { echo "$out"; exit 1; }
  trends "$HOME/t.json" unverified "$ONE"; camp trends add --file "$HOME/t.json" > /dev/null || exit 1
  trends "$HOME/t.json" verified "$TWO"; out=$(camp trends add --file "$HOME/t.json") || exit 1
  echo "$out" | grep -q 'trends=trends/2026-01-05-2.json' || { echo "$out"; exit 1; }   # never overwrites a scan
  sed 's/"use":"reference"/"use":"repost"/' "$HOME/t.json" > "$HOME/t2.json"
  out=$(camp trends check --file "$HOME/t2.json" 2>&1); echo "$out" | grep -q 'never reused' || { echo "$out"; exit 1; }
  assert_eq "$(stage)" plan fresh
  CAMPAIGN_TODAY=2026-01-20; assert_eq "$(stage)" trends stale
  camp status | grep -q 'stale' || exit 1
}

test_posts_gates_and_a_no_reopens_later_gates() {
  have_py3 || return 0
  to_gate_plan
  camp calendar check > /dev/null || exit 1
  camp post check > /dev/null || { camp post check; exit 1; }
  assert_eq "$(stage)" gate:plan 'scripted'
  camp gate plan --verdict yes > /dev/null || exit 1
  camp status | grep -q 'skill=post-kit' || { camp status; exit 1; }
  camp gate positioning --verdict no --note 'wrong buyer' > /dev/null || exit 1
  camp status | grep -q 'gate.plan=open' || { camp status; exit 1; }
  assert_eq "$(stage)" gate:positioning 'a no sends it back'
}

test_post_check_names_what_is_missing() {
  have_py3 || return 0
  to_gate_plan
  rm "$P/script.md"; out=$(camp post check 01-instagram-steep 2>&1); assert_eq "$?" 5 'no script'
  echo "$out" | grep -q 'script.md is missing' || { echo "$out"; exit 1; }
  echo x > "$P/script.md"
  sed 's/pov-desk-ritual/not-a-row/' "$P/post.json" > "$HOME/p" && cp "$HOME/p" "$P/post.json"
  out=$(camp post check 2>&1); echo "$out" | grep -q 'is not a row in the newest trends file' || { echo "$out"; exit 1; }
  camp post check nope > /dev/null 2>&1; assert_eq "$?" 1 'unknown post'
  camp post add --channel instagram --slug 'Bad Slug' > /dev/null 2>&1; assert_eq "$?" 2 'bad slug'
}

test_post_kit_renders_slides_and_marks_the_post_made() {
  have_py3 || return 0
  to_gate_plan; camp gate plan --verdict yes > /dev/null; fake_browser; slides
  python3 "$PK" check --post "$P" > /dev/null || exit 1
  out=$(python3 "$PK" render --post "$P") || { echo "$out"; exit 1; }
  for f in out/slide-01.png out/slide-02.png out/slide-03.png out/caption.txt work/slides/slide-01.html; do [ -s "$P/$f" ] || { echo "missing $f"; exit 1; }; done
  grep -q -- '--window-size=1080,1350' "$HOME/chrome.log" || { cat "$HOME/chrome.log"; exit 1; }
  grep -q '#darjeeling #looseleaf' "$P/out/caption.txt" || exit 1
  grep -q 'Your tea is not weak' "$P/work/slides/slide-01.html" || exit 1
  camp post check > /dev/null || { camp post check; exit 1; }
  assert_eq "$(stage)" gate:assets 'made'
  python3 "$PK" render --post "$P" > /dev/null 2>&1; assert_eq "$?" 3 'second render refused'
  python3 "$PK" render --post "$P" --redo > /dev/null || exit 1
  [ -s "$P/out.prev-1/slide-01.png" ] || { echo 'old out not kept'; exit 1; }
}

test_post_kit_checks_hook_cta_length_and_browser() {
  have_py3 || return 0
  to_gate_plan; slides
  sed 's/Your tea is not weak. You are rushing it./Tea tips/' "$P/work/slides.json" > "$HOME/s" && cp "$HOME/s" "$P/work/slides.json"
  out=$(python3 "$PK" check --post "$P" 2>&1); assert_eq "$?" 5 'hook'
  echo "$out" | grep -q "slide 1 must carry the post's hook" || { echo "$out"; exit 1; }
  slides; sed 's/Join the launch list/Bye/' "$P/work/slides.json" > "$HOME/s" && cp "$HOME/s" "$P/work/slides.json"
  out=$(python3 "$PK" check --post "$P" 2>&1); echo "$out" | grep -q 'call to action' || { echo "$out"; exit 1; }
  slides; CHROME_BIN="$HOME/no-such-browser"; export CHROME_BIN
  python3 "$PK" render --post "$P" > /dev/null 2>&1; assert_eq "$?" 4 'no browser'
  mkdir -p "$D/assets/brand"; echo '{"bg": "red; } body { display:none"}' > "$D/assets/brand/look.json"; fake_browser
  python3 "$PK" render --post "$P" > /dev/null 2>&1; assert_eq "$?" 1 'bad colour refused'
}

test_post_kit_thread_respects_the_channel_limit() {
  have_py3 || return 0
  to_gate_plan
  python3 - "$P/post.json" <<'E'
import json, sys
p = json.load(open(sys.argv[1])); p.update(kind="thread", channel="x", hashtags=[]); json.dump(p, open(sys.argv[1], "w"))
E
  printf 'Your tea is not weak. You are rushing it.\n\n---\n\nThree minutes. Then pour.\n' > "$P/script.md"
  python3 "$PK" text --post "$P" > /dev/null || exit 1
  grep -q 'Then pour' "$P/out/thread.txt" || exit 1
  long=$(python3 -c 'print("word " * 80)'); printf 'Your tea is not weak. You are rushing it.\n\n---\n\n%s\n' "$long" > "$P/script.md"
  out=$(python3 "$PK" text --post "$P" --redo 2>&1); assert_eq "$?" 5 'too long'
  echo "$out" | grep -q 'x takes 280' || { echo "$out"; exit 1; }
}

test_format_pick_lists_kits_and_records_a_choice() {
  have_py3 || return 0
  to_gate_plan
  K="$HOME/kits"; RENDER_KITS_ROOT="$K"; export RENDER_KITS_ROOT
  mkdir -p "$K/render-2d/loop-kit" "$K/render-2d/half-kit" "$K/render-cloud/film-kit"
  full() { printf '{"version":1,"use":"%s","engine":"%s","needs":["node"],"accounts":%s,"setup":null,"story":"scenes.js","render":"node r.js","draft":null,"proof":%s,"voice":"none","voice_in":null,"aspect":"9:16","fits":["loop","ad"],"look":"flat shapes"}\n' "$1" "$2" "$3" "${4:-null}"; }
  full 'make a loop' canvas '[]' '{"cmd":"node r.js","out":"loop.mp4"}' > "$K/render-2d/loop-kit/render.json"
  mkdir -p "$K/render-2d/unproven-kit"; full 'make a wave' canvas '[]' > "$K/render-2d/unproven-kit/render.json"
  echo '{"version":1,"use":"not described yet"}' > "$K/render-2d/half-kit/render.json"
  full 'make a film' cloud '["FILM_API_KEY"]' > "$K/render-cloud/film-kit/render.json"
  out=$(python3 "$PICK" kits --fits loop)
  echo "$out" | grep -q '^loop-kit | canvas' || { echo "$out"; exit 1; }
  echo "$out" | grep -q 'kits=1' || { echo "$out"; exit 1; }           # not the half-described kit, not the cloud kit
  python3 "$PICK" kits --cloud | grep -q 'film-kit.*accounts: FILM_API_KEY' || exit 1
  python3 "$PICK" seeds --q 'breathing loops' --limit 3 | grep -q '^Headspace | 2D breathing loops' || exit 1
  W='A calm loop matches the quiet ritual message for desk drinkers.'
  python3 "$PICK" record --post "$P" --kit loop-kit --why "$W" > /dev/null 2>&1; assert_eq "$?" 3 'a kit on a carousel post'
  python3 "$PICK" record --post "$P" --template carousel --why 'trending' > /dev/null 2>&1; assert_eq "$?" 2 'a lazy reason'
  python3 "$PICK" record --post "$P" --template carousel --why "$W" --trend pov-desk-ritual > /dev/null || exit 1
  camp post add --channel instagram --slug loop --kind video > /dev/null; V="$D/posts/02-instagram-loop"
  python3 "$PICK" record --post "$V" --kit film-kit --why "$W" > /dev/null 2>&1; assert_eq "$?" 3 'cloud kit without consent'
  python3 "$PICK" record --post "$V" --kit half-kit --why "$W" > /dev/null 2>&1; assert_eq "$?" 3 'kit not ready'
  python3 "$PICK" record --post "$V" --kit unproven-kit --why "$W" > /dev/null 2>&1; assert_eq "$?" 3 'engine kit with no proof'
  python3 "$PICK" record --post "$V" --kit loop-kit --why "$W" --seed Headspace > /dev/null || exit 1
  grep -q '"kit": "loop-kit"' "$V/post.json" && grep -q '"engine": "canvas"' "$V/post.json" || { cat "$V/post.json"; exit 1; }
}

test_review_findings_stay_fixed() {
  have_py3 || return 0
  to_gate_plan
  printf 'not,a,calendar\n' > "$D/calendar.csv"; assert_eq "$(stage)" plan 'a broken calendar is not a plan'
  printf 'date,channel,kind,slug,goal\n2026-01-12,instagram,carousel,steep,sign-ups\n2026-01-13,x,thread,why,sign-ups\n' > "$D/calendar.csv"
  assert_eq "$(stage)" posts 'a calendar row with no post'
  printf 'date,channel,kind,slug,goal\n2026-01-12,instagram,carousel,steep,sign-ups\n' > "$D/calendar.csv"
  sed 's/"status": *"scripted"/"status": "draft"/' "$P/post.json" > "$HOME/p" && cp "$HOME/p" "$P/post.json"
  camp status > "$HOME/s" 2>&1; assert_eq "$?" 0 'an unknown status is a check error, not a crash'
  grep -q 'why=.*status must be one of' "$HOME/s" || { cat "$HOME/s"; exit 1; }
  python3 - "$P/post.json" <<'E'
import json, sys
p = json.load(open(sys.argv[1])); p.update(status="made", out=["../../brief.md", "/etc/hosts"]); json.dump(p, open(sys.argv[1], "w"))
E
  out=$(camp post check 2>&1); assert_eq "$?" 5 'out outside the post folder'
  echo "$out" | grep -q 'outside the post folder' || { echo "$out"; exit 1; }
  sed 's/"scanned":"2026-01-05"/"scanned":"2099-01-01"/' "$HOME/t.json" > "$HOME/t9.json"
  camp trends add --file "$HOME/t9.json" > /dev/null 2>&1; assert_eq "$?" 5 'a scan dated after today'
  trends "$HOME/t.json" verified "$TWO"; camp trends add --file "$HOME/t.json" > /dev/null || exit 1
  camp status | grep -q 'trends=2026-01-05-2.json' || { camp status; exit 1; }   # the rescan is the newest
  printf '\n## Proof\nSales grew 400 percent.\n' >> "$D/brief.md"
  camp brief check 2>&1 | grep -q 'proof is one bullet per fact' || exit 1
  camp post add --channel instagram --slug film --kind video > /dev/null
  python3 "$PK" render --post "$D/posts/02-instagram-film" > /dev/null 2>&1; assert_eq "$?" 3 'post-kit does not make a video post'
}

test_ledger_needs_a_source() {
  have_py3 || return 0
  start
  camp ledger add --post 01 --channel instagram --what '212 sign-ups' --source 'trust me' > /dev/null 2>&1; assert_eq "$?" 2 'no link'
  camp ledger add --post 01 --channel instagram --what '212 sign-ups' --source https://example.com/stats > /dev/null || exit 1
  grep -q '| 2026-01-06 | 01 | instagram | 212 sign-ups | https://example.com/stats |' "$D/ledger.md" || { cat "$D/ledger.md"; exit 1; }
}
