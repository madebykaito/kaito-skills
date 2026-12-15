#!/bin/sh
. "$(dirname "$0")/lib.sh"
VS="$REPO/studio/video-script/scripts/video_script.py"
FIX="$REPO/tests/fixtures/reel"

need_py() { command -v python3 >/dev/null 2>&1 || { echo "skip: python3 missing"; return 1; }; }
vs() { python3 "$VS" "$@"; }
# mk_project: copies the fixture into $P.
mk_project() { P="$(mktemp -d)/reel"; mkdir -p "$P"; cp "$FIX"/*.json "$P/"; }
# edit <file> <python statements on d>: changes one JSON file in place, keeping UTF-8.
edit() { python3 -c "import json,sys
f=sys.argv[1]; d=json.load(open(f,encoding='utf-8'))
exec(sys.argv[2])
open(f,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')" "$@"; }
# restart: makes shot start_ms continuous and duration_ms the sum, after a duration edit.
restart() { edit "$P/shots.json" "
t=0
for s in d['shots']: s['start_ms']=t; t+=s['duration_ms']
d['duration_ms']=t"; }
json() { python3 -c "import json,sys;v=json.load(open(sys.argv[1],encoding='utf-8'))
for k in sys.argv[2].split('.'): v=v[int(k)] if k.isdigit() else v[k]
print(json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v)" "$@"; }
# expect_fail <SCR-n> <exit>: lint fails that check and exits with the code given.
expect_fail() {
  vs lint --project "$P" > "$P/out" 2>&1; rc=$?
  assert_eq "$rc" "$2" "lint exit for $1"
  grep -q "^fail=$1 " "$P/out" || { echo "  $1 not reported"; cat "$P/out"; exit 1; }
  python3 -c "import json,sys;c=[x for x in json.load(open(sys.argv[1]))['checks'] if x['id']==sys.argv[2]][0];sys.exit(0 if not c['pass'] else 1)" \
    "$P/judge/script.json" "$1" || { echo "  $1 passes in judge file"; exit 1; }
}

test_fixture_validates_and_lints_clean() {
  mk_home; need_py || return 0; mk_project
  vs validate --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  for f in brief research script shots; do grep -q "^$f=ok" "$P/out" || { cat "$P/out"; exit 1; }; done
  vs lint --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  grep -q "^fail=" "$P/out" && { cat "$P/out"; exit 1; }
  assert_eq "$(json "$P/judge/script.json" verdict)" ship verdict
  assert_eq "$(json "$P/judge/script.json" score)" 100 score
  assert_eq "$(json "$P/judge/script.json" kind)" script kind
  assert_eq "$(python3 -c "import json;print(len(json.load(open('$P/judge/script.json'))['checks']))")" 19 "check count"
  assert_eq "$(json "$P/judge/script.json" checks.18.id)" SCR-19 "stable ids"
}

test_init_makes_layout() {
  mk_home; need_py || return 0
  P="$(mktemp -d)/new"
  vs init --project "$P" > "$HOME/out" || exit 1
  for d in sheets voice takes judge audio captions out; do assert_file "$P/$d"; done
  grep -q "^brief=missing" "$HOME/out" || exit 1
  vs validate --project "$P" >/dev/null 2>&1; assert_eq "$?" 1 "no brief"
  vs lint --project "$HOME/nowhere" >/dev/null 2>&1; assert_eq "$?" 1 "no project"
  vs lint >/dev/null 2>&1; assert_eq "$?" 2 "usage"
}

test_validate_reports_each_broken_field() {
  mk_home; need_py || return 0
  for case in \
    "brief.json|d['real_anchors']=[]|brief.real_anchors" \
    "brief.json|d['goal']='views'|brief.goal" \
    "brief.json|d['one_idea']='Tea is slow. Wait for it.'|one sentence" \
    "research.json|d['facts'][0]['source']=''|research.facts[0].source" \
    "research.json|d['phrases'][0]['kind']='mood'|research.phrases[0].kind" \
    "script.json|d['lines'][1]['link']='and'|script.lines[1].link" \
    "script.json|d['lines'][1]['source_ref']='f9'|not a fact id" \
    "script.json|d['chosen_hook']='h09'|script.chosen_hook" \
    "script.json|d['hooks'][0]['type']='shock'|script.hooks[0].type" \
    "shots.json|d['shots'][1]['id']='s05'|shots[1].id" \
    "shots.json|d['shots'][1]['start_ms']=2000|shots[1].start_ms" \
    "shots.json|d['shots'][0]['visual']['camera']='zoom'|shots[0].visual.camera" \
    "shots.json|d['shots'][0]['line_id']='l09'|not a line" \
    "shots.json|d['duration_ms']=9100|shots.duration_ms" \
    "shots.json|d['shots'][0]['visual']['job']='poster'|shots[0].visual.job" \
    "shots.json|d['shots'][0]['visual']['stylised']='yes'|shots[0].visual.stylised" \
    "shots.json|d['shots'][0]['visual']['speaks']=1|shots[0].visual.speaks" \
    "shots.json|d['shots'][0]['status']['last_still']=5|shots[0].status.last_still" \
    "shots.json|d['shots'][0]['audio']['sfx']=[{'at_ms':100}]|shots[0].audio.sfx[0]" \
    "script.json|d['top_hooks']=['h07']|script.top_hooks"; do
    file=${case%%|*}; rest=${case#*|}; code=${rest%%|*}; want=${rest#*|}
    mk_project
    edit "$P/$file" "$code"
    vs validate --project "$P" > "$P/out" 2>&1; rc=$?
    assert_eq "$rc" 1 "validate exit for $code"
    grep -F "error: " "$P/out" | grep -qF "$want" || { echo "  no '$want' for $code"; cat "$P/out"; exit 1; }
  done
  mk_project
  # the optional keys of the contract validate when well formed
  edit "$P/shots.json" "v=d['shots'][0]['visual']; v['job']='people'; v['stylised']=False; v['speaks']=True
d['shots'][0]['status']['last_still']=None
d['shots'][2]['audio']['sfx']=['audio/sfx/click.wav', {'file':'audio/sfx/pour.wav','at_ms':300,'gain_db':-6}]"
  edit "$P/script.json" "d['top_hooks']=['h02','h01']; d['lines'][1]['provider_text']='ভালো পাতার লাগে তিন মিনিট।'"
  vs validate --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  vs validate --project "$P" --file research > "$P/out" 2>&1 || exit 1
  grep -q "^script=" "$P/out" && exit 1
  rm "$P/shots.json"
  vs validate --project "$P" > "$P/out" 2>&1 || exit 1
  grep -q "^skipped=shots" "$P/out" || exit 1
  vs validate --project "$P" --file shots >/dev/null 2>&1; assert_eq "$?" 1 "missing named file"
}

test_lint_word_budget_and_first_line() {
  mk_home; need_py || return 0
  mk_project; edit "$P/brief.json" "d['duration_s']=4"; expect_fail SCR-1 5
  mk_project; edit "$P/brief.json" "d['duration_s']=30"; expect_fail SCR-1 5
  grep -q "too thin" "$P/out" || exit 1
  mk_project; edit "$P/script.json" "d['chosen_hook']='h02'"; expect_fail SCR-2 5
  mk_project; edit "$P/script.json" "d['lines'][0]['text']='তিরিশ সেকেন্ডে চা হয় না। আমরা সবাই জানি অফিসে সময় কম, তবু একটু থামুন।'"; expect_fail SCR-2 5
}

test_lint_measured_audio() {
  mk_home; need_py || return 0
  mk_project; edit "$P/shots.json" "
for s,m in zip(d['shots'],(2500,3600,2900)): s['vo']['measured_ms']=m"
  vs lint --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  grep -q "measured audio 9.00 s" "$P/judge/script.json" || { cat "$P/judge/script.json"; exit 1; }
  edit "$P/shots.json" "d['shots'][1]['vo']['measured_ms']=5000"
  expect_fail SCR-1 5
}

test_lint_text_checks() {
  mk_home; need_py || return 0
  mk_project; edit "$P/script.json" "d['hooks'][1]['text']='এক দুই তিন চার পাঁচ ছয়'"; expect_fail SCR-3 5
  mk_project; edit "$P/script.json" "d['hooks'][1]['visual']=''"; expect_fail SCR-3 5
  mk_project; edit "$P/script.json" "d['lines'][1]['text']='ভালো পাতার লাগে তিন মিনিট কারণ পাতা ধীরে খোলে আর গরম জলে রং আর গন্ধ আস্তে আস্তে বেরিয়ে আসে সবসময়।'"
  edit "$P/brief.json" "d['duration_s']=15"; expect_fail SCR-4 0
  mk_project; edit "$P/script.json" "d['lines'][1]['text']='এই ভিডিওতে ভালো পাতার লাগে তিন মিনিট।'"; expect_fail SCR-5 0
  mk_project; edit "$P/look.json" "d['banned'].append('পাতার')"; expect_fail SCR-5 0
  mk_project; edit "$P/script.json" "d['lines'][1]['text']='ভালো পাতা, a delve.'"; expect_fail SCR-5 0
  mk_project; edit "$P/script.json" "
d['lines'][1]['text']='এটা তাড়া নয়, বরং ধৈর্য। ভালো পাতার লাগে তিন মিনিট।'
d['lines'][2]['text']='এটা চা নয়, বরং সময়। বায়োর লিংক থেকে অর্ডার করুন।'"
  edit "$P/brief.json" "d['duration_s']=13"; expect_fail SCR-6 0
  mk_project; edit "$P/script.json" "d['lines'][2]['text']='বিশেষজ্ঞরা বলেন, বায়োর লিংক থেকে অর্ডার করুন।'"; expect_fail SCR-9 5
  mk_project; edit "$P/script.json" "d['lines'][1]['text']='ভালো পাতার লাগে — তিন মিনিট।'"; expect_fail SCR-10 0
  mk_project; edit "$P/shots.json" "d['shots'][0]['on_screen_text']['text']='৩০ সেকেন্ড — না'"; expect_fail SCR-10 0
  mk_project; edit "$P/script.json" "d['lines'][1]['text']='আর তারপর ভালো পাতার লাগে তিন মিনিট।'"; expect_fail SCR-12 0
}

test_lint_claims_and_cta() {
  mk_home; need_py || return 0
  mk_project; edit "$P/script.json" "d['lines'][1]['source_ref']='f9'"; expect_fail SCR-7 5
  mk_project; edit "$P/script.json" "d['lines'][1]['claim']=None; d['lines'][1]['source_ref']=None; d['lines'][1]['text']='ভালো পাতার লাগে ৩ মিনিট।'"
  expect_fail SCR-7 5
  mk_project; rm "$P/research.json"; expect_fail SCR-7 5
  mk_project; edit "$P/shots.json" "d['shots'][1]['claim']['source_ref']='f7'"; expect_fail SCR-7 5
  mk_project; edit "$P/script.json" "d['lines'][2]['role']='payoff'"; expect_fail SCR-8 5
  mk_project; edit "$P/script.json" "d['lines'][1]['role']='cta'"; expect_fail SCR-8 5
}

test_lint_indic_integrity() {
  mk_home; need_py || return 0
  mk_project; edit "$P/script.json" "d['lines'][1]['text']='bhalo patar lage tin minute.'"; expect_fail SCR-11 5
  mk_project; edit "$P/script.json" "d['lines'][1]['text']='ভালো পাতার লাগে तीन মিনিট।'"; expect_fail SCR-11 5
  # য় typed as one code point (U+09DF) is not NFC
  mk_project; edit "$P/script.json" "d['lines'][2]['text']='বায়োর লিংক থেকে অর্ডার করুন।'"; expect_fail SCR-11 5
  grep -q "NFC" "$P/judge/script.json" || exit 1
}

test_lint_shot_checks() {
  mk_home; need_py || return 0
  mk_project; edit "$P/shots.json" "d['shots'][1]['share']=0.5"; expect_fail SCR-13 5
  mk_project; edit "$P/shots.json" "d['shots'][1]['duration_ms']=4500"; restart; expect_fail SCR-14 0
  mk_project; edit "$P/shots.json" "d['shots'][1]['duration_ms']=4500; d['shots'][1]['visual']['type']='footage'"; restart
  vs lint --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  mk_project; edit "$P/shots.json" "
for s in d['shots']: s['duration_ms']=3000
d['shots'][0]['on_screen_text']['out_ms']=3000"; restart; expect_fail SCR-15 0
  mk_project; edit "$P/shots.json" "d['shots'][0]['on_screen_text']['out_ms']=500"; expect_fail SCR-16 0
  mk_project; edit "$P/shots.json" "d['shots'][1]['visual']['type']='generated_video'"; expect_fail SCR-17 0
  mk_project; edit "$P/shots.json" "d['ai_label']=False"; expect_fail SCR-18 5
  # a clearly stylised (non-photoreal) shot does not need the label
  mk_project; edit "$P/shots.json" "d['ai_label']=False; d['shots'][0]['visual']['stylised']=True"
  vs lint --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  mk_project; edit "$P/shots.json" "d['shots'][0]['visual']['motion']='camera pans left as she lifts the bag'"; expect_fail SCR-19 0
  mk_project; rm "$P/shots.json"
  vs lint --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  grep -q "no shots.json yet" "$P/judge/script.json" || exit 1
}

test_hooks_table_and_record() {
  mk_home; need_py || return 0; mk_project
  edit "$P/script.json" "
d['hooks'].append({'id':'h03','type':'question','visual':'A clock over a desk','spoken':'কত মিনিট লাগে?','text':'কত মিনিট?','score':None})"
  vs hooks --project "$P" > "$P/out" 2>/dev/null || exit 1
  assert_eq "$(grep -c '^match=' "$P/out")" 6 "both orders of 3 pairs"
  grep -q "^match=1 a=h01 b=h02$" "$P/out" && grep -q "^match=2 a=h02 b=h01$" "$P/out" || { cat "$P/out"; exit 1; }
  grep -q "^3 | h03 | question | কত মিনিট?" "$P/out" || { cat "$P/out"; exit 1; }
  printf '["h02","h02","h03","h01","h02","h02"]\n' > "$P/w.json"
  vs hooks --project "$P" --record "$P/w.json" > "$P/out" || exit 1
  assert_eq "$(json "$P/script.json" hooks.1.score)" 1.0 "h02 won all"
  assert_eq "$(json "$P/script.json" hooks.0.score)" 0.25 "h01"
  assert_eq "$(json "$P/script.json" top_hooks)" '["h02", "h01", "h03"]' top
  grep -q "^top=h02,h01,h03" "$P/out" || exit 1
  assert_eq "$(json "$P/script.json" chosen_hook)" h01 "chosen hook untouched"
  printf '[{"a":"h01","b":"h03","winner":"h02"}]' > "$P/bad.json"
  vs hooks --project "$P" --record "$P/bad.json" >/dev/null 2>&1; assert_eq "$?" 1 "winner not in pair"
  vs validate --project "$P" --file script >/dev/null || exit 1
}

test_bengali_round_trip() {
  mk_home; need_py || return 0; mk_project
  before=$(python3 -c "import json;print(json.dumps([l['text'] for l in json.load(open('$P/script.json',encoding='utf-8'))['lines']],ensure_ascii=False))")
  printf '[{"a":"h01","b":"h02","winner":"h01"},{"a":"h02","b":"h01","winner":"h01"}]' > "$P/w.json"
  vs hooks --project "$P" --record "$P/w.json" >/dev/null || exit 1
  after=$(python3 -c "import json;print(json.dumps([l['text'] for l in json.load(open('$P/script.json',encoding='utf-8'))['lines']],ensure_ascii=False))")
  assert_eq "$after" "$before" "lines unchanged"
  grep -q 'তিরিশ সেকেন্ডে চা হয় না।' "$P/script.json" || { echo "  Bengali escaped or changed"; exit 1; }
  grep -q '\\u09' "$P/script.json" && { echo "  escaped"; exit 1; }
  vs lines --project "$P" >/dev/null || exit 1
  grep -q 'বায়োর লিংক থেকে অর্ডার করুন।' "$P/lines.json" || exit 1
  tail -c 1 "$P/lines.json" | od -c | grep -q '\\n' || { echo "  no final newline"; exit 1; }
}

test_lines_file_for_voiceover() {
  mk_home; need_py || return 0; mk_project
  edit "$P/shots.json" "d['shots'][1]['vo']['provider_text']='ভালো পাতার লাগে তিন মিনিট, পুরো তিন।'"
  vs lines --project "$P" > "$P/out" || exit 1
  grep -q "^count=3" "$P/out" || exit 1
  assert_eq "$(json "$P/lines.json" language)" bn-IN language
  assert_eq "$(json "$P/lines.json" voice)" "Bengali (Female)" voice
  assert_eq "$(json "$P/lines.json" lines.1.id)" l02 id
  # text is the shown line (captions use it); provider_text is what the engine reads
  assert_eq "$(json "$P/lines.json" lines.1.text)" "ভালো পাতার লাগে তিন মিনিট।" "shown text"
  assert_eq "$(json "$P/lines.json" lines.1.provider_text)" "ভালো পাতার লাগে তিন মিনিট, পুরো তিন।" "provider text"
  python3 -c "import json,sys;sys.exit('provider_text' in json.load(open(sys.argv[1]))['lines'][0])" "$P/lines.json" || { echo "  provider_text written when it equals text"; exit 1; }
  assert_eq "$(json "$P/lines.json" lines.0.tone)" calm tone
  assert_eq "$(json "$P/lines.json" lines.2.pause_after)" 0.0 pause
}

test_retime_from_parts() {
  mk_home; need_py || return 0; mk_project
  # split l02 over two shots (0.4 and 0.6) and add a silent shot before the CTA
  edit "$P/shots.json" "
import copy
a=d['shots'][1]; b=copy.deepcopy(a); a['share']=0.4; b['share']=0.6; a['duration_ms']=1400; b['duration_ms']=2200
q=copy.deepcopy(d['shots'][2]); q['line_id']=None; q['vo']=None; q['duration_ms']=800; q['on_screen_text']=None; q['role']='payoff'
d['shots']=[d['shots'][0],a,b,q,d['shots'][2]]
for i,s in enumerate(d['shots']): s['id']='s%02d'%(i+1)
d['shots'][4]['extra_key']='kept'"
  restart
  edit "$P/shots.json" "d['shots'][4]['on_screen_text']['in_ms']=6800; d['shots'][4]['on_screen_text']['out_ms']=9800"
  mkdir -p "$P/voice"
  cat > "$P/voice/parts.json" <<'EOF'
{"version":1,"duration":8.0,"lines":[
 {"index":0,"id":"l01","text":"x","start":0.12,"end":2.4,"clip_start":0.0,"clip_end":2.7},
 {"index":1,"id":"l02","text":"x","start":2.82,"end":5.6,"clip_start":2.7,"clip_end":5.7},
 {"index":2,"id":"l03","text":"x","start":5.82,"end":7.8,"clip_start":5.7,"clip_end":8.0}]}
EOF
  vs retime --project "$P" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  got=$(python3 -c "import json;print(' '.join('%d:%d'%(s['start_ms'],s['duration_ms']) for s in json.load(open('$P/shots.json'))['shots']))")
  assert_eq "$got" "0:2700 2700:1200 3900:1800 5700:800 6500:2300" timing
  assert_eq "$(json "$P/shots.json" duration_ms)" 8800 total
  assert_eq "$(json "$P/shots.json" shots.4.on_screen_text.in_ms)" 6500 "text in"
  assert_eq "$(json "$P/shots.json" shots.4.on_screen_text.out_ms)" 8800 "text out"
  assert_eq "$(json "$P/shots.json" shots.0.on_screen_text.out_ms)" 2700 "hook text runs to shot end"
  assert_eq "$(json "$P/shots.json" shots.4.extra_key)" kept "unknown keys kept"
  assert_eq "$(json "$P/shots.json" shots.0.vo.measured_ms)" None "measured_ms left to voiceover"
  vs validate --project "$P" --file shots >/dev/null || exit 1
}

test_retime_by_index_and_errors() {
  mk_home; need_py || return 0; mk_project
  printf '{"lines":[{"start":0,"end":1,"clip_start":0,"clip_end":2.5},{"clip_start":2.5,"clip_end":5.5},{"duration":3.25}]}' > "$P/p.json"
  vs retime --project "$P" --parts "$P/p.json" >/dev/null || exit 1
  got=$(python3 -c "import json;print(' '.join('%d:%d'%(s['start_ms'],s['duration_ms']) for s in json.load(open('$P/shots.json'))['shots']))")
  assert_eq "$got" "0:2500 2500:3000 5500:3250" "index order"
  printf '{"lines":[{"clip_start":0,"clip_end":2}]}' > "$P/short.json"
  vs retime --project "$P" --parts "$P/short.json" > "$P/out" 2>&1; assert_eq "$?" 1 "count mismatch"
  grep -q "must match" "$P/out" || exit 1
  vs retime --project "$P" > "$P/out" 2>&1; assert_eq "$?" 1 "no parts"
}

test_similar() {
  mk_home; need_py || return 0; mk_project
  Q="$(mktemp -d)"; cp "$P/script.json" "$Q/script.json"
  vs similar --project "$P" --against "$Q" > "$P/out" 2>&1; assert_eq "$?" 5 "same script"
  grep -q "score=1.000" "$P/out" || exit 1
  edit "$Q/script.json" "
d['lines'][0]['text']='সকালের চা আমি নিজেই বানাই।'
d['lines'][1]['text']='দুধ চিনি ছাড়া খেতে শিখেছি।'"
  vs similar --project "$P" --against "$Q/script.json" > "$P/out" 2>&1 || { cat "$P/out"; exit 1; }
  grep -q "^max=" "$P/out" || exit 1
}
