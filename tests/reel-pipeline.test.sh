#!/bin/sh
# The local Reel chain end to end on one project folder, on the module tests' own fakes (no model, no network).
# Each stage runs in a subshell that sources that module's test file and sets up its fakes, then works on $R.
. "$(dirname "$0")/lib.sh"
VS_PY="$REPO/studio/video-script/scripts/video_script.py"
AD_PY="$REPO/studio/art-direction/scripts/art_direction.py"

# in_module <module test file> <shell code>: run the code with that module's helpers and fakes loaded.
in_module() { ( . "$TESTS_DIR/$1.test.sh"; eval "$2" ); }
vs() { python3 "$VS_PY" "$@"; }
# valid <after>: shots.json still passes the contract after a writer
valid() { vs validate --project "$R" --file shots > "$HOME/valid.out" 2>&1 || { echo "  shots.json invalid after $1"; cat "$HOME/valid.out"; exit 1; }; }
# run_stage <name> <module> <code>: one stage, its output kept in $HOME/<name>.out, then the shots.json check
run_stage() {
  in_module "$2" "$3" > "$HOME/$1.out" 2>&1 || { echo "  stage $1 failed"; cat "$HOME/$1.out"; exit 1; }
  valid "$1"
}
jq_() { python3 -c "import json,sys;v=json.load(open(sys.argv[1],encoding='utf-8'))
for k in sys.argv[2].split('.'): v=v[int(k)] if k.isdigit() else v[k]
print(json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v)" "$@"; }
# texts: every Bengali text a person reads, as one JSON line
texts() { python3 - "$R" <<'PY'
import json, sys
p = sys.argv[1]
sc = json.load(open(p + "/script.json", encoding="utf-8"))
sh = json.load(open(p + "/shots.json", encoding="utf-8"))
out = [l["text"] for l in sc["lines"]] + [h[k] for h in sc["hooks"] for k in ("spoken", "text")]
for s in sh["shots"]:
    out += [s["vo"]["text"], s["vo"]["provider_text"], (s.get("on_screen_text") or {}).get("text")]
print(json.dumps(out, ensure_ascii=False))
PY
}
# snapshot: a hash of every file in the project, one line each
snapshot() { (cd "$R" && find . -type f | LC_ALL=C sort | while IFS= read -r f; do printf '%s %s\n' "$(cksum < "$f")" "$f"; done); }

test_reel_pipeline_end_to_end() {
  mk_home
  command -v python3 >/dev/null 2>&1 || { echo "skip: python3 missing"; return 0; }
  command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || { echo "skip: ffmpeg missing"; return 0; }
  R="$HOME/reel"; mkdir -p "$R"; cp "$REPO"/tests/fixtures/reel/*.json "$R/"
  export R
  before=$(texts)

  # script: validate, lint, lines for the voice
  vs validate --project "$R" > "$HOME/v.out" 2>&1 || { cat "$HOME/v.out"; exit 1; }
  vs lint --project "$R" > "$HOME/lint.out" 2>&1 || { cat "$HOME/lint.out"; exit 1; }
  assert_eq "$(jq_ "$R/judge/script.json" verdict)" ship "script lint"
  vs lines --project "$R" > "$HOME/lines.out" || exit 1
  assert_eq "$(jq_ "$R/lines.json" lines.2.text)" "$(jq_ "$R/script.json" lines.2.text)" "lines.json carries the shown text"

  # voice on the fake svara, then retime from the real line clips
  run_stage voiceover voiceover 'need_tools || exit 1; svara_env; python3 "$VO" --project "$R"'
  grep -q '^shots_measured=3$' "$HOME/voiceover.out" || { cat "$HOME/voiceover.out"; exit 1; }
  vs retime --project "$R" > "$HOME/retime.out" 2>&1 || { cat "$HOME/retime.out"; exit 1; }
  valid retime
  python3 - "$R" <<'PY' || exit 1
import json, sys
p = sys.argv[1]
parts = {l["id"]: l for l in json.load(open(p + "/voice/parts.json"))["lines"]}
for s in json.load(open(p + "/shots.json"))["shots"]:
    l = parts[s["line_id"]]
    assert s["duration_ms"] == round((l["clip_end"] - l["clip_start"]) * 1000), (s["id"], s["duration_ms"], l)
    assert s["vo"]["measured_ms"] == s["duration_ms"], s
PY

  # look and sheets
  vs init --project "$R" > /dev/null || exit 1
  python3 "$AD_PY" validate --project "$R" > "$HOME/ad.out" 2>&1 || { cat "$HOME/ad.out"; exit 1; }
  ffmpeg -v error -f lavfi -i color=c=0xC8A080:s=96x96 -frames:v 1 "$HOME/face.png" || exit 1
  ffmpeg -v error -f lavfi -i color=c=0x2F4A3A:s=96x96 -frames:v 1 "$HOME/pack.png" || exit 1
  python3 "$AD_PY" sheet --project "$R" --id c1 --images "$HOME/face.png" --traits "woman, short black hair, green kurta" > /dev/null || exit 1
  python3 "$AD_PY" sheet --project "$R" --id packshot --kind product --images "$HOME/pack.png" --traits "green 100 g pack" > /dev/null || exit 1
  assert_file "$R/sheets/c1.json"; assert_file "$R/sheets/packshot.png"

  # stills: takes, judge, finish
  run_stage keyframes keyframes 'mk_fakes || exit 1; python3 "$KF" takes --project "$R" --n 2 --seed 11'
  for s in s01 s02 s03; do assert_file "$R/takes/$s/still-2.png"; assert_file "$R/takes/$s/contact-2.png"; done
  grep -q "same-face" "$R/takes/s01/still-1.json" || { echo "  s01 not routed to same-face"; exit 1; }
  for s in s01 s02 s03; do
    run_stage "still-$s" shot-judge "mk_fakes || exit 1; python3 \"\$SJ\" still --project \"\$R\" --shot $s --all"
  done
  assert_eq "$(jq_ "$R/shots.json" shots.0.status.verdict)" ship "still verdict"
  score=$(jq_ "$R/shots.json" shots.0.status.score)
  run_stage finish keyframes 'mk_fakes || exit 1; python3 "$KF" finish --project "$R" --all'
  for i in 0 1 2; do
    case "$(jq_ "$R/shots.json" shots.$i.status.still)" in takes/s0?/final-1.png) ;; *) echo "  shot $i not finished"; exit 1;; esac
  done
  assert_eq "$(jq_ "$R/shots.json" shots.0.status.verdict)" ship "verdict survives finish"
  assert_eq "$(jq_ "$R/shots.json" shots.0.status.score)" "$score" "score survives finish"

  # clips: takes from the finished stills, judge, trim
  run_stage clips localvideo 'lv_env; LTX_MLX_BIN="$ENGINE"; DEPTHFLOW_PYTHON="$ENGINE"; FAKE_ENGINE_FFMPEG=1
    export LTX_MLX_BIN DEPTHFLOW_PYTHON FAKE_ENGINE_FFMPEG
    python3 "$LV" takes --project "$R" --shot s01 --backend ltx-mlx --n 1 --seed 5 &&
    python3 "$LV" takes --project "$R" --shot s02 --backend parallax --seed 6'
  assert_file "$R/takes/s01/clip-1.mp4"; assert_file "$R/takes/s02/clip-1.mp4"
  assert_eq "$(jq_ "$R/takes/s01/clip-1.json" first_frame)" takes/s01/final-1.png "clip starts from the finished still"
  for s in s01 s02; do
    run_stage "clip-$s" shot-judge "mk_fakes || exit 1; python3 \"\$SJ\" clip --project \"\$R\" --shot $s --all"
    run_stage "trim-$s" localvideo "lv_env; python3 \"\$LV\" trim --project \"\$R\" --shot $s --auto"
  done
  assert_eq "$(jq_ "$R/shots.json" shots.0.status.clip)" takes/s01/kept-1.mp4 "trimmed clip chosen"
  assert_eq "$(jq_ "$R/shots.json" shots.0.status.verdict)" ship "clip verdict kept"
  # judging again keeps the trimmed clip, because it came from the best take
  run_stage clip-again shot-judge 'mk_fakes || exit 1; python3 "$SJ" clip --project "$R" --shot s01 --all'
  assert_eq "$(jq_ "$R/shots.json" shots.0.status.clip)" takes/s01/kept-1.mp4 "rejudge keeps the trim"

  # assembly is refused until the person approves each shot
  run_stage refuse reel-assemble 'python3 "$RA" --project "$R" --preset veryfast; [ $? = 3 ]'
  for s in s01 s02 s03; do
    run_stage "approve-$s" shot-judge "mk_fakes || exit 1; python3 \"\$SJ\" gate --project \"\$R\" --shot $s --verdict ship --note fine"
  done
  assert_eq "$(jq_ "$R/shots.json" shots.2.status.stage)" approved approved

  # captions, music, the edit
  run_stage captions captions 'fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
    python3 "$CAP" render --project "$R"'
  run_stage music music 'start_fake --have-from "$TPL"; python3 "$MU" --project "$R" --takes 1 --settle 0'
  run_stage assemble reel-assemble 'fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
    python3 "$RA" --project "$R" --preset veryfast'
  for f in out/final-1.mp4 out/final.mp4 out/edl.json audio/bed.wav captions/captions.json voice/words.json voice/stats.json lines.json judge/script.json; do
    assert_file "$R/$f"
  done

  # final judge (the judge's canned ffmpeg, timed to the plan) and the person's gate
  run_stage final shot-judge 'mk_fakes || exit 1
    FAKE_DUR=$(python3 -c "import json;print(json.load(open(\"$R/shots.json\"))[\"duration_ms\"]/1000)")
    FAKE_CUTS=$(python3 -c "import json;print(\",\".join(str(s[\"start_ms\"]/1000) for s in json.load(open(\"$R/shots.json\"))[\"shots\"][1:]))")
    export FAKE_DUR FAKE_CUTS
    python3 "$SJ" final --project "$R" && python3 "$SJ" gate --project "$R" --verdict ship --note "ready"'
  assert_eq "$(jq_ "$R/judge/final.json" verdict)" ship "final verdict"
  python3 - "$R" <<'PY' || exit 1
import json, sys
p = sys.argv[1]
r = json.load(open(p + "/receipt.json", encoding="utf-8"))
assert [s["id"] for s in r["shots"]] == ["s01", "s02", "s03"], r["shots"]
kept = {s["id"]: s["take_kept"] for s in r["shots"]}
assert kept == {"s01": "takes/s01/kept-1.mp4", "s02": "takes/s02/kept-1.mp4", "s03": "takes/s03/final-1.png"}, kept
assert r["ai_label"] is True and r["final"]["verdict"] == "ship" and r["human"]["verdict"] == "ship", r
assert [g["target"] for g in r["gates"]][:3] == ["takes/s01/kept-1.mp4", "takes/s02/kept-1.mp4", "takes/s03/final-1.png"], r["gates"]
w = json.load(open(p + "/voice/words.json", encoding="utf-8"))
sc = json.load(open(p + "/script.json", encoding="utf-8"))
for l in sc["lines"]:
    assert " ".join(x["text"] for x in w["words"] if x["line_id"] == l["id"]) == l["text"], l["id"]
PY
  assert_eq "$(texts)" "$before" "Bengali text unchanged"
  grep -q '\\u09' "$R/shots.json" "$R/receipt.json" "$R/voice/words.json" && { echo "  Bengali escaped"; exit 1; }

  # one middle stage run again alone changes nothing else
  snapshot > "$HOME/snap1"
  vs retime --project "$R" > /dev/null 2>&1 || exit 1
  in_module shot-judge 'mk_fakes || exit 1; python3 "$SJ" still --project "$R" --shot s02 --all' > /dev/null 2>&1 || exit 1
  snapshot > "$HOME/snap2"
  cmp -s "$HOME/snap1" "$HOME/snap2" || { echo "  a rerun changed files:"; diff "$HOME/snap1" "$HOME/snap2"; exit 1; }
  # and a stage with a fixed-name output refuses to run again without --redo
  in_module voiceover 'need_tools || exit 1; svara_env; python3 "$VO" --project "$R"' > /dev/null 2>&1; assert_eq "$?" 3 "voice exists"
  snapshot > "$HOME/snap3"
  cmp -s "$HOME/snap1" "$HOME/snap3" || { echo "  a refused stage changed files"; diff "$HOME/snap1" "$HOME/snap3"; exit 1; }
}
