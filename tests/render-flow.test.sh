#!/bin/sh
. "$(dirname "$0")/lib.sh"
RF="$REPO/studio/render-flow/scripts/render_flow.py"

flow() { python3 "$RF" --project "$P" "$@"; }
expect_flow() {
  want=$1; shift
  got=0
  flow "$@" > "$HOME/stdout" 2> "$HOME/error" || got=$?
  if [ "$got" != "$want" ]; then cat "$HOME/error"; exit 1; fi
  grep -q 'error:' "$HOME/error" || exit 1
  if grep -q 'Traceback' "$HOME/error"; then cat "$HOME/error"; exit 1; fi
}
next_stage() { assert_eq "$(flow status | sed -n 's/^next=//p')" "$1" "next stage"; }

flow_home() {
  mk_home
  P="$HOME/Lumen Tea \$5"
  export RENDER_KITS_ROOT="$HOME/store" FFPROBE_BIN="$HOME/probe" FFMPEG_BIN="$HOME/encode"
  mkdir -p "$P/voice"
  python3 - "$RENDER_KITS_ROOT" <<'PY' || exit 1
from pathlib import Path
import json,sys
root = Path(sys.argv[1])
def add(name, bundle='render-2d', **update):
    folder=root/bundle/name
    folder.mkdir(parents=True)
    doc=dict(version=1,use='make a tea spot',engine='python',needs=['sh'],accounts=[],setup=None,
             story='plan.json (copy example.json)',render='sh make "{story}" "{out}/spot.mp4" full',
             draft='sh make {story} {out}/preview.mp4 draft',proof=dict(cmd='sh make',out='spot.mp4'),
             voice='none',voice_in=None,aspect='9:16',fits=['ad','tea'],look='Ink on paper')
    doc.update(update)
    (folder/'render.json').write_text(json.dumps(doc))
    (folder/'make').write_text('test -f render.json && grep -q Lumen "$1" && echo "$3" > "$2"\n')
    return folder
add('ink')
add('speaker','render-3d',engine='three',voice='builtin',fits=['story'],draft=None)
add('paid',accounts=['fee'])
add('cloud','render-cloud',engine='cloud',accounts=['account'])
add('masquerade','render-cloud')
add('guide',engine='prompt')
add('partial').joinpath('render.json').write_text('{"version":1,"use":"draw"}')
add('bad').joinpath('render.json').write_text('{')
add('broken',proof=None)
add('wrong',needs=3)
add('missing',render='not-a-render-engine {story} {out}')
add('empty',render='true')
add('folder',story='<story>/story.json (copy one)',draft=None,
    render='test -f {story}/story.json && echo made > {story}/temp && cp {story}/temp {out}/spot.mp4')
PY
  cat > "$FFPROBE_BIN" <<'SH'
#!/bin/sh
if [ -n "$INVALID_VIDEO" ]; then echo '{"streams":[]}'; exit; fi
echo '{"streams":[{"codec_type":"audio"},{"codec_type":"video","width":720,"height":1280,"r_frame_rate":"30000/1001"}],"format":{"duration":"3.5"}}'
SH
  cat > "$FFMPEG_BIN" <<'SH'
#!/bin/sh
echo "$*" >> "$HOME/ffmpeg.log"
for arg; do :; done
case "$arg" in
  *.wav) echo audio > "$arg" ;;
  *.mp4) echo picture >> "$arg" ;;
esac
SH
  chmod +x "$FFPROBE_BIN" "$FFMPEG_BIN"
}

flow_board() {
  echo '{"lines":[{"id":"l01"},{"id":"l02"}]}' > "$P/lines.json"
  echo '{"duration":3.5}' > "$P/voice/parts.json"
  cat > "$P/storyboard.json" <<'EOF'
{"scenes":[
  {"id":"a","line_ids":["l01"],"duration_ms":1500,"visual":"Teacup","on_screen_text":"চা"},
  {"id":"b","line_ids":["l02"],"duration_ms":2000,"visual":"Lumen Tea","on_screen_text":""}
]}
EOF
}

flow_ready() {
  flow_home
  flow_board
  flow pick --kit ink > "$HOME/pick" || exit 1
  grep -q '^template=.*example.json' "$HOME/pick" || exit 1
  echo '{"brand":"Lumen Tea"}' > "$P/scene/plan.json"
}

test_flow_list_and_refuse() {
  flow_home
  python3 "$RF" list --fits tea --engine python --json > "$HOME/list" 2> "$HOME/skip" || exit 1
  grep -q 'partial not ready' "$HOME/skip" || exit 1
  python3 - "$HOME/list" <<'PY' || exit 1
import sys,json
rows=json.load(open(sys.argv[1]))
assert sorted(r['name'] for r in rows)==['empty','folder','ink','missing']
assert all(set(r)=={'name','use','engine','fits','look','voice'} for r in rows)
PY
  flow list --engine three 2>/dev/null | grep -q '^name=speaker .*voice=builtin' || exit 1
  for k in bad partial paid cloud masquerade guide broken unknown wrong; do expect_flow 3 pick --kit "$k"; done
  assert_no "$P/render/kit.json"
  expect_flow 2 pick
  expect_flow 3 render
  flow pick --kit ink || exit 1
  echo '{"kit":"cloud"}' > "$P/render/kit.json"
  expect_flow 3 render
}

test_flow_check_and_status() {
  flow_home
  next_stage script
  echo '{"lines":[]}' > "$P/lines.json"
  next_stage voice
  flow_board
  next_stage storyboard
  flow pick --kit ink || exit 1
  next_stage scene-build
  expect_flow 3 render
  flow storyboard check || exit 1
  cp "$P/storyboard.json" "$HOME/board"
  for sub in 's/l02/l01/' 's/l01/l03/' 's/"l02"//' 's/1500/0/' 's/1500/1650/' 's/"b"/"a"/' 's/Teacup//' 's/on_screen_text/title/'; do
    sed "$sub" "$HOME/board" > "$P/storyboard.json"
    expect_flow 1 storyboard check
  done
  next_stage storyboard
  cp "$HOME/board" "$P/storyboard.json"
  echo '{"lines":[{"clip_end":1.5},{"clip_end":3.51}]}' > "$P/voice/parts.json"
  flow storyboard check || exit 1
  echo '{"duration":0}' > "$P/voice/parts.json"
  expect_flow 1 storyboard check
  mv "$P/voice/parts.json" "$HOME/old"
  flow storyboard check || exit 1
  flow pick --kit folder || exit 1
  echo '{}' > "$P/scene/story.json"
  flow render --draft || exit 1
  assert_no "$P/scene/temp"
  assert_eq "$(cat "$P/render/take-1.mp4")" made "folder kit"
}

test_flow_render_failures() {
  flow_ready
  expect_flow 3 finish
  FFPROBE_BIN="$HOME/absent" expect_flow 4 render
  INVALID_VIDEO=1; export INVALID_VIDEO
  expect_flow 1 render
  assert_no "$P/render/take-1.mp4"
  flow pick --kit missing || exit 1
  expect_flow 4 render
  flow pick --kit empty || exit 1
  expect_flow 1 render
  assert_no "$P/render/take-1.json"
}

test_flow_draft_judge_finish() {
  flow_ready
  echo '{"fps":30,"size":[720,1280],"shots":[{"id":"s01"},{"id":"s02"}]}' > "$P/shots.json"
  cp "$P/shots.json" "$HOME/planned"
  next_stage render
  flow render --draft || exit 1
  next_stage judge
  assert_file "$P/render/takes/s01/clip-1.mp4"
  expect_flow 3 finish
  mkdir -p "$P/render/judge/s01" "$P/audio" "$P/captions"
  echo '{"verdict":"hold"}' > "$P/render/judge/s01/clip-1.json"
  next_stage render
  flow render || exit 1
  assert_eq "$(cat "$P/render/take-1.mp4")" draft "earlier take"
  assert_eq "$(cat "$P/render/take-2.mp4")" full "full take"
  echo '{"verdict":"block"}' > "$P/render/judge/s01/clip-2.json"
  next_stage scene-build
  expect_flow 5 finish
  echo '{"verdict":"ship"}' > "$P/render/judge/s01/clip-2.json"
  next_stage finish
  echo voice > "$P/voice/voice.wav"
  echo bed > "$P/audio/bed.wav"
  echo '{"y":900,"captions":[{"start":0,"end":1,"file":"cap00.png"}]}' > "$P/captions/captions.json"
  echo caption > "$P/captions/cap00.png"
  FFMPEG_BIN="$HOME/absent" expect_flow 4 finish
  flow finish > "$HOME/result" || exit 1
  final=$(sed -n 's/^final=//p' "$HOME/result")
  assert_file "$final"
  echo keep > "$P/out/final-1.mp4"
  flow finish || exit 1
  assert_eq "$(cat "$P/out/final-1.mp4")" keep "old final"
  cmp "$P/out/final-2.mp4" "$P/out/final.mp4" || exit 1
  cmp "$P/shots.json" "$HOME/planned" || exit 1
  grep -q sidechaincompress "$HOME/ffmpeg.log" || exit 1
  grep -q cap00.png "$HOME/ffmpeg.log" || exit 1
  next_stage judge
  mkdir -p "$P/judge"; echo '{"verdict":"hold"}' > "$P/judge/final.json"
  next_stage review
  echo '{"verdict":"block"}' > "$P/judge/final.json"
  next_stage finish
  echo '{"verdict":"hold"}' > "$P/judge/final.json"
  touch -t 203101010001 "$P/audio/bed.wav"
  next_stage finish
  touch -t 203101010002 "$P/scene/plan.json"
  next_stage render
  python3 - "$P" <<'PY' || exit 1
import json,sys,pathlib
p=pathlib.Path(sys.argv[1])
take=json.loads((p/'render/take-2.json').read_text())
assert take['kit']=='ink' and take['cmd'].endswith('full') and take['seconds'] >= 0 and not take['draft']
assert take['resolution']==[720,1280] and take['duration']==3.5 and 29.9 < take['fps'] < 30
edl=json.loads((p/'out/edl.json').read_text())
assert edl['shots'][0]['source']=='render/take-2.mp4'
assert edl['audio']==dict(voice='voice/voice.wav',bed='audio/bed.wav',pieces=[])
assert edl['overlays']['captions']==1
PY
}

test_flow_builtin_voice() {
  flow_ready
  flow pick --kit speaker || exit 1
  echo other > "$P/voice/voice.wav"
  mkdir -p "$P/audio"; echo bed > "$P/audio/bed.wav"
  flow render || exit 1
  flow finish || exit 1
  assert_eq "$(cat "$P/voice/voice.wav")" other "original voice"
  grep -q 'take-1.mp4 -map 0:a:0 .*voice.wav' "$HOME/ffmpeg.log" || exit 1
  grep -q sidechaincompress "$HOME/ffmpeg.log" || exit 1
}

# Also run directly with sh tests/render-flow.test.sh.
if [ "$#" -eq 0 ]; then
  for t in test_flow_list_and_refuse test_flow_check_and_status test_flow_render_failures test_flow_draft_judge_finish test_flow_builtin_voice; do
    ( "$t" ) || exit 1
    echo "PASS $t"
  done
fi
