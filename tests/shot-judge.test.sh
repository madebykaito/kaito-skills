#!/bin/sh
. "$(dirname "$0")/lib.sh"
SJ="$REPO/studio/shot-judge/scripts/shot_judge.py"

# Fakes: ffmpeg and ffprobe print canned filter output set by FAKE_* env vars; fakepy stands in for the
# judge python (mlx_vlm) and the identity python (insightface); ocr prints $FAKE_OCR.
# Returns 1 (test skipped) when python3 is missing.
mk_fakes() {
  command -v python3 >/dev/null 2>&1 || { echo "skip: python3 missing"; return 1; }
  E="$(mktemp -d)"
  cat > "$E/ffprobe" <<'PY'
#!/usr/bin/env python3
import json, os, sys
path = sys.argv[-1]
w, h = (os.environ.get("FAKE_SIZE") or "1080x1920").split("x")
if path.endswith(".png"):
    d = {"streams": [{"codec_type": "video", "width": int(w), "height": int(h), "r_frame_rate": "25/1"}], "format": {"duration": "0.040000"}}
else:
    s = [{"codec_type": "video", "width": int(w), "height": int(h), "r_frame_rate": os.environ.get("FAKE_FPS") or "24/1"}]
    if (os.environ.get("FAKE_AUDIO") or "1") == "1":
        s.append({"codec_type": "audio", "r_frame_rate": "0/0"})
    d = {"streams": s, "format": {"duration": os.environ.get("FAKE_DUR") or "4.000000"}}
print(json.dumps(d))
PY
  cat > "$E/ffmpeg" <<'PY'
#!/usr/bin/env python3
import os, re, shutil, sys
args = sys.argv[1:]
E = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(E, "ff.log"), "a") as f:
    f.write("ffmpeg " + " ".join(args) + "\n")
env = os.environ.get
inp = args[args.index("-i") + 1] if "-i" in args else ""
vf = args[args.index("-vf") + 1] if "-vf" in args else ""
af = args[args.index("-af") + 1] if "-af" in args else ""
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c63f8cfc0f01f0005000201a5b1a3e40000000049454e44ae426082")
def frames(n, fn):
    for i in range(n):
        print(f"frame:{i}    pts:{i * 512}     pts_time:{i / 24:.6f}")
        for k, v in fn(i).items():
            print(f"lavfi.signalstats.{k}={v}")
nframes = int(env("FAKE_FRAMES") or 48)
if "rawvideo" in args:
    spec = env("FAKE_PIXELS") or "243,237,226:3110;200,85,61:260;47,74,58:1814"
    out = bytearray()
    for part in spec.split(";"):
        rgb, count = part.split(":")
        out += bytes(int(x) for x in rgb.split(",")) * int(count)
    sys.stdout.buffer.write(bytes(out))
elif "tblend" in vf:
    m = float(env("FAKE_MOTION") or 3.0)
    frames(nframes - 1, lambda i: {"YAVG": m + (5 if i == 10 else 0)})
elif "signalstats" in vf:
    if inp.endswith(".png"):
        frames(1, lambda i: {"YMIN": env("FAKE_YMIN") or 16, "YAVG": env("FAKE_YAVG") or 120, "YMAX": env("FAKE_YMAX") or 235, "SATAVG": 30})
    else:
        ys = [float(x) for x in (env("FAKE_YSERIES") or "120").split(",")]
        last = env("FAKE_YLAST")
        def st(i):
            y = ys[i % len(ys)]
            if last and i == nframes - 1:
                y = float(last)
            return {"YAVG": y, "SATAVG": 40, "HUEAVG": 150}
        frames(nframes, st)
elif "cropdetect" in vf:
    sys.stderr.write("[Parsed_cropdetect_0 @ 0x1] x1:0 x2:1079 y1:0 y2:1919 crop=%s\n" % (env("FAKE_CROP") or "1080:1920:0:0"))
elif "blackdetect" in vf:
    for b in filter(None, (env("FAKE_BLACK") or "").split(";")):
        s, e = b.split("-")
        sys.stderr.write(f"[blackdetect @ 0x1] black_start:{s} black_end:{e} black_duration:{float(e) - float(s)}\n")
    for z in filter(None, (env("FAKE_FREEZE") or "").split(";")):
        s, e = z.split("-")
        sys.stderr.write(f"[freezedetect @ 0x1] lavfi.freezedetect.freeze_start: {s}\n")
        sys.stderr.write(f"[freezedetect @ 0x1] lavfi.freezedetect.freeze_duration: {float(e) - float(s)}\n")
        sys.stderr.write(f"[freezedetect @ 0x1] lavfi.freezedetect.freeze_end: {e}\n")
elif "ebur128" in af:
    sys.stderr.write("[Parsed_ebur128_0 @ 0x1] Summary:\n\n  Integrated loudness:\n    I:         %s LUFS\n    Threshold: -24.0 LUFS\n\n"
                     "  True peak:\n    Peak:      %s dBFS\n" % (env("FAKE_LUFS") or "-14.2", env("FAKE_TP") or "-1.6"))
elif "gt(scene" in vf:
    for i, t in enumerate(filter(None, (env("FAKE_CUTS") or "").split(","))):
        print(f"frame:{i}    pts:0     pts_time:{t}")
        print("lavfi.scene_score=0.5")
elif "eq(n" in vf:
    n = vf.count("eq(n")
    pattern = args[-1]
    for k in range(1, n + 1):
        open(pattern.replace("%03d", f"{k:03d}"), "wb").write(PNG)
else:
    open(args[-1], "wb").write(PNG)
PY
  cat > "$E/fakepy" <<'PY'
#!/usr/bin/env python3
import json, os, re, sys
args = sys.argv[1:]
E = os.path.dirname(os.path.abspath(__file__))
env = os.environ.get
if "-c" in args:
    code = args[args.index("-c") + 1]
    if "mlx_vlm" in code and env("FAKE_NO_VLM") != "1":
        print("shot-judge-vlm-ok")
    elif "insightface" in code and env("FAKE_NO_ID") != "1":
        print("shot-judge-identity-ok")
    else:
        sys.exit(1)
    sys.exit(0)
if any(a.endswith("identity.py") for a in args):
    with open(os.path.join(E, "id.log"), "a") as f:
        f.write(" ".join(args) + "\n")
    print(json.dumps({"distance": float(env("FAKE_ID_DIST") or 0.3), "similarity": 0.7, "faces": 1}))
    sys.exit(0)
if "mlx_vlm.generate" in args:
    cnt = os.path.join(E, "judge.count")
    n = int(open(cnt).read()) + 1 if os.path.exists(cnt) else 1
    open(cnt, "w").write(str(n))
    with open(os.path.join(E, "judge.log"), "a") as f:
        f.write(json.dumps(args) + "\n")
    prompt = args[args.index("--prompt") + 1]
    ids = re.findall(r"^((?:IMG|VID)-\d+): ", prompt, re.M)
    no = (env("FAKE_NO") or "").split(",")
    na = (env("FAKE_NA") or "").split(",")
    ans = {"answers": [{"id": i, "answer": "no" if i in no else "na" if i in na else "yes", "note": "fake"} for i in ids]}
    mode = env("FAKE_JUDGE_MODE") or "plain"
    print("==========\nFiles: x\nPrompt: ...")
    if mode == "broken" or (mode == "broken-once" and n == 1):
        print("I think the image looks fine overall {not json")
    elif mode == "fenced":
        print("Here is my assessment:\n```json\n" + json.dumps(ans, indent=1) + "\n```\nHope this helps.")
    else:
        print(json.dumps(ans))
    print("==========\nPrompt: 100 tokens, 50 tokens-per-sec")
    sys.exit(0)
sys.exit(3)
PY
  cat > "$E/ocr" <<'SH'
#!/bin/sh
case "$1" in */sheets/*) printf '%s' "${FAKE_SHEET_OCR:-}"; exit 0;; esac
printf '%s' "${FAKE_OCR:-}"
SH
  chmod +x "$E/ffmpeg" "$E/ffprobe" "$E/fakepy" "$E/ocr"
  FFMPEG_BIN="$E/ffmpeg"; FFPROBE_BIN="$E/ffprobe"; JUDGE_PYTHON="$E/fakepy"; IDENTITY_PYTHON="$E/fakepy"
  OCR_BIN="$E/ocr"; KAITO_HEAVY_LOCK="$E/heavy.lock"; JUDGE_LOCK_TIMEOUT=30
  export FFMPEG_BIN FFPROBE_BIN JUDGE_PYTHON IDENTITY_PYTHON OCR_BIN KAITO_HEAVY_LOCK JUDGE_LOCK_TIMEOUT
  unset LIKENESS_PYTHON JUDGE_THRESHOLDS JUDGE_MODEL
  P="$E/proj"; cp -R "$REPO/tests/fixtures/reel" "$P"
  mkdir -p "$P/takes/s01" "$P/takes/s02" "$P/takes/s03" "$P/sheets" "$P/out"
}
sj() { python3 "$SJ" "$@"; }
# still_take <shot> <n> [seed]: a still take with its sidecar
still_take() { printf png > "$P/takes/$1/still-$2.png"
  printf '{"shot_id":"%s","kind":"still","model":"z-image-turbo","prompt":"p","seed":%s,"size":[1080,1920],"seconds":30,"peak_gb":14.2,"ai_generated":true}\n' "$1" "${3:-7}" > "$P/takes/$1/still-$2.json"; }
clip_take() { printf mp4 > "$P/takes/$1/clip-$2.mp4"
  printf '{"shot_id":"%s","kind":"clip","model":"wan-comfyui","prompt":"p","seed":%s,"size":[1080,1920],"seconds":200,"fps":24,"frames":97,"trim":{"start":0,"end":4.0},"ai_generated":true}\n' "$1" "${3:-9}" > "$P/takes/$1/clip-$2.json"; }
json() { python3 -c "import json,sys;v=json.load(open(sys.argv[1]))
for k in sys.argv[2].split('.'): v=v[int(k)] if k.isdigit() else v[k]
print(json.dumps(v, ensure_ascii=False) if isinstance(v,(list,dict)) else v)" "$@"; }
# chk <judge file> <rule id> [field]: prints the check's pass (or field)
chk() { python3 -c "import json,sys;d=json.load(open(sys.argv[1]))
c=[c for c in d['checks'] if c['id']==sys.argv[2]]
print(c[0][sys.argv[3]] if c else 'absent')" "$1" "$2" "${3:-pass}"; }
# edit <file> <python statement on d>
edit() { python3 -c "import json,sys;p=sys.argv[1];d=json.load(open(p))
exec(sys.argv[2]);open(p,'w').write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')" "$1" "$2"; }

test_still_good_ships_and_writes_status() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/c1.png"
  edit "$P/shots.json" "d['shots'][0]['x_custom']={'keep':'আমি'}"
  cp "$P/shots.json" "$E/before.json"
  still_take s01 1
  sj still --project "$P" --shot s01 --all > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  J="$P/judge/s01/still-1.json"
  assert_eq "$(json "$J" verdict)" ship verdict
  assert_eq "$(json "$J" score)" 100 score
  assert_eq "$(json "$J" kind)" still kind
  assert_eq "$(json "$J" rubric)" 1 rubric
  for r in IMG-1 IMG-2 IMG-3 IMG-4 IMG-5 IMG-6 IMG-7 IMG-8 IMG-9 IMG-11 IMG-16 IMG-21 IMG-22; do
    assert_eq "$(chk "$J" $r)" True "$r"
  done
  assert_eq "$(chk "$J" IMG-20)" absent "no product in s01"
  assert_eq "$(json "$P/shots.json" shots.0.status.still)" takes/s01/still-1.png still
  assert_eq "$(json "$P/shots.json" shots.0.status.verdict)" ship status.verdict
  assert_eq "$(json "$P/shots.json" shots.0.status.score)" 100 status.score
  assert_eq "$(json "$P/shots.json" shots.0.status.stage)" judged stage
  python3 - "$E/before.json" "$P/shots.json" <<'PY' || exit 1
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
for s in (a, b):
    st = s["shots"][0]["status"]
    for k in ("still", "score", "verdict", "stage"):
        st.pop(k)
assert a == b, "other keys changed"
assert b["shots"][0]["x_custom"]["keep"] == "আমি"
PY
  grep -q "তিরিশ সেকেন্ডে" "$P/shots.json" || { echo "Bengali not kept as text"; exit 1; }
  grep -q '"--model", "mlx-community/Qwen3-VL-8B-Instruct-4bit"' "$E/judge.log" || { cat "$E/judge.log"; exit 1; }
  grep -q '"--temperature", "0.0"' "$E/judge.log" || exit 1
  grep -q "IMG-11: " "$E/judge.log" || { echo "hands question missing for a shot with a person"; exit 1; }
  grep -q "sheets/c1.png" "$E/id.log" || exit 1
  assert_no "$E/heavy.lock"
}

test_still_mechanical_checks_fail() {
  mk_home; mk_fakes || return 0
  for n in 1 2 3 4 5 6 7 8; do still_take s02 $n; done
  FAKE_SIZE=1024x1024 sj still --project "$P" --shot s02 --take 1 >/dev/null 2>&1
  FAKE_OCR="0.95	SALE 50% OFF" sj still --project "$P" --shot s02 --take 2 >/dev/null 2>&1
  FAKE_YAVG=5 FAKE_YMIN=0 FAKE_YMAX=20 sj still --project "$P" --shot s02 --take 3 >/dev/null 2>&1
  FAKE_YAVG=128 FAKE_YMIN=125 FAKE_YMAX=130 sj still --project "$P" --shot s02 --take 4 >/dev/null 2>&1
  FAKE_CROP=1080:1500:0:210 sj still --project "$P" --shot s02 --take 5 >/dev/null 2>&1
  FAKE_PIXELS="255,0,0:2000;0,0,255:3184" sj still --project "$P" --shot s02 --take 6 >/dev/null 2>&1
  FAKE_PIXELS="200,190,175:4000;47,74,58:1184" sj still --project "$P" --shot s02 --take 7 >/dev/null 2>&1
  FAKE_PIXELS="40,90,60:5184" sj still --project "$P" --shot s02 --take 8 >/dev/null 2>&1
  D="$P/judge/s02"
  assert_eq "$(chk $D/still-1.json IMG-6)" False size
  assert_eq "$(chk $D/still-1.json IMG-6 value)" 1024x1024 size-value
  assert_eq "$(chk $D/still-2.json IMG-1)" False ocr
  case "$(chk $D/still-2.json IMG-1 note)" in *"SALE 50% OFF"*) ;; *) echo "ocr text not in note"; exit 1;; esac
  assert_eq "$(chk $D/still-3.json IMG-5)" False black
  assert_eq "$(chk $D/still-4.json IMG-5)" False blank
  assert_eq "$(chk $D/still-5.json IMG-7)" False bars
  assert_eq "$(chk $D/still-6.json IMG-3)" False saturation
  assert_eq "$(chk $D/still-7.json IMG-2)" False cast
  case "$(chk $D/still-7.json IMG-2 note)" in *warm*) ;; *) echo "cast direction missing"; exit 1;; esac
  assert_eq "$(chk $D/still-8.json IMG-4)" False palette
  for n in 1 2 3 4 5 6 7 8; do assert_eq "$(chk $D/still-1.json IMG-22)" True "testimonial $n"; done
  # critical failures block whatever the score
  assert_eq "$(json $D/still-1.json verdict)" block size-verdict
  # a draft at the model's generation size passes when its aspect matches; a finished still must be exact
  still_take s02 10
  FAKE_SIZE=864x1536 sj still --project "$P" --shot s02 --take 10 >/dev/null 2>&1 || exit 1
  assert_eq "$(chk $D/still-10.json IMG-6)" True draft-size
  case "$(chk $D/still-10.json IMG-6 note)" in *"draft at 864x1536"*) ;; *) echo "draft note missing"; exit 1;; esac
  assert_eq "$(json $D/still-2.json verdict)" block ocr-verdict
  # a minor or major failure alone does not block
  assert_eq "$(json $D/still-5.json verdict)" ship bars-verdict
  assert_eq "$(json $D/still-6.json verdict)" ship saturation-verdict
  # short OCR noise and low confidence lines are not text
  still_take s02 9
  FAKE_OCR="0.30	SALE 50% OFF
0.99	a" sj still --project "$P" --shot s02 --take 9 >/dev/null 2>&1 || exit 1
  assert_eq "$(chk $D/still-9.json IMG-1)" True ocr-noise
}

test_warm_look_allows_warm_cast() {
  mk_home; mk_fakes || return 0
  still_take s02 1; still_take s02 2
  FAKE_PIXELS="200,190,175:4000;47,74,58:1184" sj still --project "$P" --shot s02 --take 1 >/dev/null 2>&1
  assert_eq "$(chk "$P/judge/s02/still-1.json" IMG-2)" False neutral-look
  edit "$P/look.json" "d['light']['quality']='warm tungsten desk lamp'"
  FAKE_PIXELS="200,190,175:4000;47,74,58:1184" sj still --project "$P" --shot s02 --take 2 >/dev/null 2>&1
  assert_eq "$(chk "$P/judge/s02/still-2.json" IMG-2)" True warm-look
}

test_missing_ocr_is_skipped_not_passed() {
  mk_home; mk_fakes || return 0
  still_take s02 1
  OCR_BIN="$E/no-such-ocr" sj still --project "$P" --shot s02 --take 1 > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  J="$P/judge/s02/still-1.json"
  assert_eq "$(chk "$J" IMG-1)" None ocr-pass
  case "$(chk "$J" IMG-1 note)" in skipped:*OCR_BIN*) ;; *) echo "bad note: $(chk "$J" IMG-1 note)"; exit 1;; esac
  assert_eq "$(json "$J" score)" 100 score
  assert_eq "$(json "$J" verdict)" hold "capped to hold"
  grep -q "capped" "$J" || exit 1
  grep -q "^skipped=IMG-1" "$E/log" || { cat "$E/log"; exit 1; }
}

test_missing_vision_judge_skips_and_holds() {
  mk_home; mk_fakes || return 0
  still_take s01 1
  FAKE_NO_VLM=1 sj still --project "$P" --shot s01 --take 1 >/dev/null 2>&1 || exit 1
  J="$P/judge/s01/still-1.json"
  assert_eq "$(chk "$J" IMG-11)" None vision-skipped
  case "$(chk "$J" IMG-11 note)" in skipped:*mlx_vlm*) ;; *) echo "bad note"; exit 1;; esac
  assert_eq "$(json "$J" verdict)" hold verdict
  assert_no "$E/judge.log"
}

test_vision_fenced_answer_and_retry() {
  mk_home; mk_fakes || return 0
  still_take s01 1; still_take s01 2; still_take s01 3
  FAKE_JUDGE_MODE=fenced sj still --project "$P" --shot s01 --take 1 >/dev/null 2>&1 || exit 1
  assert_eq "$(chk "$P/judge/s01/still-1.json" IMG-13)" True fenced
  assert_eq "$(cat "$E/judge.count")" 1 calls-fenced
  rm "$E/judge.count"
  FAKE_JUDGE_MODE=broken-once sj still --project "$P" --shot s01 --take 2 >/dev/null 2>&1 || exit 1
  assert_eq "$(cat "$E/judge.count")" 2 "one retry"
  assert_eq "$(chk "$P/judge/s01/still-2.json" IMG-13)" True retried
  rm "$E/judge.count"
  FAKE_JUDGE_MODE=broken sj still --project "$P" --shot s01 --take 3 >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 5 "broken answer never passes"
  assert_eq "$(cat "$E/judge.count")" 2 "retried once only"
  J="$P/judge/s01/still-3.json"
  assert_eq "$(chk "$J" IMG-13)" False unreadable
  assert_eq "$(json "$J" judge_error)" True judge_error
  assert_eq "$(json "$J" verdict)" block verdict
  sj retry-plan --project "$P" --shot s01 > "$E/plan" || exit 1
  grep -q "^action=rejudge" "$E/plan" || { cat "$E/plan"; exit 1; }
  assert_no "$P/judge/s01/retry.json"
}

test_vision_answers_score_and_na() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/c1.png"
  still_take s01 1; still_take s01 2; still_take s01 3
  FAKE_NO=IMG-11 sj still --project "$P" --shot s01 --take 1 >/dev/null 2>&1
  J="$P/judge/s01/still-1.json"
  assert_eq "$(chk "$J" IMG-11)" False hands
  assert_eq "$(json "$J" verdict)" block "critical vision fail blocks"
  FAKE_NO=IMG-17,IMG-18 sj still --project "$P" --shot s01 --take 2 >/dev/null 2>&1 || exit 1
  assert_eq "$(json "$P/judge/s01/still-2.json" verdict)" ship "minor fails ship"
  FAKE_NA=IMG-11,IMG-12 sj still --project "$P" --shot s01 --take 3 >/dev/null 2>&1 || exit 1
  J="$P/judge/s01/still-3.json"
  assert_eq "$(chk "$J" IMG-11)" None na
  assert_eq "$(chk "$J" IMG-11 value)" na na-value
  assert_eq "$(json "$J" verdict)" ship "na does not cap"
}

test_score_and_verdict_maths() {
  mk_home; command -v python3 >/dev/null 2>&1 || return 0
  python3 - "$SJ" <<'PY' || exit 1
import importlib.util, sys
spec = importlib.util.spec_from_file_location("sj", sys.argv[1]); sj = importlib.util.module_from_spec(spec); spec.loader.exec_module(sj)
rules = {"A": {"type": "mechanical", "severity": "minor", "weight": 25}, "B": {"type": "mechanical", "severity": "minor", "weight": 75},
         "C": {"type": "vision", "severity": "critical", "weight": 1}, "D": {"type": "mechanical", "severity": "major", "weight": 50}}
thr = {"ship": 75, "hold": 50}
def c(i, p, v=None): return {"id": i, "pass": p, "severity": rules[i]["severity"], "value": v}
assert sj.score_checks([c("A", False), c("B", True)], rules, thr) == (75, "ship", False)
assert sj.score_checks([c("A", True), c("B", True), c("D", False)], rules, thr) == (67, "hold", False)
assert sj.score_checks([c("A", True), c("D", True), c("B", False)], rules, thr) == (50, "hold", False)
assert sj.score_checks([c("A", False), c("D", True), c("B", False)], rules, thr) == (33, "block", False)
assert sj.score_checks([c("A", True), c("B", True), c("C", False)], rules, thr)[1] == "block"
assert sj.score_checks([c("A", True), c("B", True), c("C", None)], rules, thr) == (100, "hold", True)
assert sj.score_checks([c("A", True), c("B", True), c("C", None, "na")], rules, thr) == (100, "ship", False)
assert sj.score_checks([], rules, thr) == (0, "block", False)
assert sj.parse_answers('```json\n{"answers":[{"id":"IMG-1","answer":"Yes"}]}\n```')["IMG-1"][0] == "yes"
assert sj.parse_answers('Sure! [{"id":"VID-2","pass":false,"note":"x"}] done')["VID-2"][0] == "no"
assert sj.parse_answers("no json here {") is None
assert sj.parse_answers('{"answers": [{"id": "IMG-1", "answer": "maybe"}]}') is None
PY
}

test_identity_check() {
  mk_home; mk_fakes || return 0
  still_take s01 1; still_take s01 2; still_take s01 3; still_take s01 4
  sj still --project "$P" --shot s01 --take 1 >/dev/null 2>&1
  case "$(chk "$P/judge/s01/still-1.json" IMG-21 note)" in skipped:*sheet*) ;; *) echo "no sheet should skip"; exit 1;; esac
  printf png > "$P/sheets/c1.png"
  FAKE_ID_DIST=0.82 sj still --project "$P" --shot s01 --take 2 >/dev/null 2>&1; assert_eq "$?" 5 "wrong face blocks"
  assert_eq "$(chk "$P/judge/s01/still-2.json" IMG-21)" False identity
  assert_eq "$(chk "$P/judge/s01/still-2.json" IMG-21 value)" 0.82 distance
  FAKE_NO_ID=1 sj still --project "$P" --shot s01 --take 3 >/dev/null 2>&1
  case "$(chk "$P/judge/s01/still-3.json" IMG-21 note)" in skipped:*IDENTITY_PYTHON*) ;; *) echo "missing engine should skip"; exit 1;; esac
  echo '{"thresholds":{"identity_insightface_max":0.9}}' > "$E/thr.json"
  FAKE_ID_DIST=0.82 sj still --project "$P" --shot s01 --take 4 --thresholds "$E/thr.json" >/dev/null 2>&1 || exit 1
  assert_eq "$(chk "$P/judge/s01/still-4.json" IMG-21)" True "threshold override"
}

test_best_take_selection_and_cache() {
  mk_home; mk_fakes || return 0
  for n in 1 2 3; do still_take s02 $n; done
  FAKE_SIZE=1024x1024 sj still --project "$P" --shot s02 --take 1 >/dev/null 2>&1
  FAKE_NO=IMG-16,IMG-19,IMG-14,IMG-10,IMG-17 sj still --project "$P" --shot s02 --take 2 >/dev/null 2>&1
  sj still --project "$P" --shot s02 --take 3 >/dev/null 2>&1
  assert_eq "$(json "$P/judge/s02/still-2.json" verdict)" hold take2
  rm -f "$E/judge.count"
  sj still --project "$P" --shot s02 --all > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  assert_no "$E/judge.count"
  grep -q "cached" "$E/log" || exit 1
  assert_eq "$(json "$P/shots.json" shots.1.status.still)" takes/s02/still-3.png best
  assert_eq "$(json "$P/shots.json" shots.1.status.verdict)" ship verdict
  assert_eq "$(json "$P/shots.json" shots.1.status.clip)" None "clip untouched"
  assert_eq "$(json "$P/shots.json" shots.0.status.stage)" planned "other shot untouched"
  sj still --project "$P" --shot s02 --take 3 --rejudge >/dev/null 2>&1 || exit 1
  assert_file "$P/judge/s02/history/still-3.1.json"
}

test_no_passing_take_exits_5() {
  mk_home; mk_fakes || return 0
  still_take s02 1; still_take s02 2
  FAKE_YAVG=3 FAKE_YMIN=0 FAKE_YMAX=8 sj still --project "$P" --shot s02 --all > "$E/log" 2>&1; rc=$?
  assert_eq "$rc" 5 exit
  grep -q "^error: no still take of s02 passes" "$E/log" || { cat "$E/log"; exit 1; }
  assert_eq "$(json "$P/shots.json" shots.1.status.verdict)" block verdict
  assert_eq "$(json "$P/shots.json" shots.1.status.stage)" failed stage
  assert_eq "$(json "$P/shots.json" shots.1.status.still)" None "no still chosen"
  sj still --project "$P" --shot s09 --all >/dev/null 2>&1; assert_eq "$?" 1 "unknown shot"
  sj still --project "$P" --shot s03 --all >/dev/null 2>&1; assert_eq "$?" 1 "no takes"
  sj still --project "$P" --shot s02 >/dev/null 2>&1; assert_eq "$?" 2 "usage"
  FFMPEG_BIN="$E/none" sj still --project "$P" --shot s02 --take 1 --rejudge >/dev/null 2>&1; assert_eq "$?" 4 "no ffmpeg"
}

test_product_packshot_question() {
  mk_home; mk_fakes || return 0
  still_take s03 1
  sj still --project "$P" --shot s03 --take 1 >/dev/null 2>&1 || exit 1
  assert_eq "$(chk "$P/judge/s03/still-1.json" IMG-20)" absent "no packshot sheet"
  printf png > "$P/sheets/packshot.png"; still_take s03 2
  FAKE_NO=IMG-20 sj still --project "$P" --shot s03 --take 2 >/dev/null 2>&1; assert_eq "$?" 5 "wrong product blocks"
  tail -1 "$E/judge.log" | grep -q "sheets/packshot.png" || exit 1
}

test_product_label_is_not_generated_text() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/packshot.png"; still_take s03 1; still_take s03 2
  FAKE_SHEET_OCR="0.95	LUMEN
0.9	First Flush" FAKE_OCR="0.95	LUMEN
0.9	FIRST FLUSH" sj still --project "$P" --shot s03 --take 1 >/dev/null 2>&1 || exit 1
  J="$P/judge/s03/still-1.json"
  assert_eq "$(chk "$J" IMG-1)" True label-allowed
  case "$(chk "$J" IMG-1 note)" in *"product's own label: LUMEN"*) ;; *) echo "bad note: $(chk "$J" IMG-1 note)"; exit 1;; esac
  FAKE_SHEET_OCR="0.95	LUMEN" FAKE_OCR="0.95	LUMEN
0.95	SALE TODAY" sj still --project "$P" --shot s03 --take 2 >/dev/null 2>&1
  J="$P/judge/s03/still-2.json"
  assert_eq "$(chk "$J" IMG-1)" False other-text
  case "$(chk "$J" IMG-1 note)" in *"found text: SALE TODAY"*) ;; *) echo "bad note: $(chk "$J" IMG-1 note)"; exit 1;; esac
  # a shot with no product gets no allowance
  still_take s02 1
  FAKE_SHEET_OCR="0.95	LUMEN" FAKE_OCR="0.95	LUMEN" sj still --project "$P" --shot s02 --take 1 >/dev/null 2>&1
  assert_eq "$(chk "$P/judge/s02/still-1.json" IMG-1)" False no-product
}

test_testimonial_person_blocked() {
  mk_home; mk_fakes || return 0
  edit "$P/shots.json" "d['shots'][0]['visual']['description']='A happy customer gives a review of the tea'"
  still_take s01 1
  sj still --project "$P" --shot s01 --take 1 >/dev/null 2>&1; assert_eq "$?" 5 exit
  assert_eq "$(chk "$P/judge/s01/still-1.json" IMG-22)" False testimonial
}

test_clip_good() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/c1.png"
  clip_take s01 1
  sj clip --project "$P" --shot s01 --all > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  J="$P/judge/s01/clip-1.json"
  assert_eq "$(json "$J" verdict)" ship verdict
  assert_eq "$(json "$J" kind)" clip kind
  for r in VID-1 VID-2 VID-3 VID-4 VID-5 VID-6 VID-7 VID-8 VID-9 VID-10 VID-11 VID-13 VID-14 VID-15; do
    assert_eq "$(chk "$J" $r)" True "$r"
  done
  assert_eq "$(chk "$J" VID-12)" absent "no speech on camera"
  assert_file "$P/judge/s01/clip-1.contact.png"
  assert_eq "$(json "$J" contact)" judge/s01/clip-1.contact.png contact
  n=$(json "$J" frames_sampled); [ "$n" -ge 4 ] && [ "$n" -le 16 ] || { echo "frames $n"; exit 1; }
  assert_eq "$(cat "$E/judge.count")" 2 "contact sheet call and first-last call"
  grep -q "clip-1.contact.png" "$E/judge.log" || exit 1
  grep -q "f001.png" "$E/judge.log" || exit 1
  grep -q "tile=4x" "$E/ff.log" || exit 1
  assert_eq "$(json "$P/shots.json" shots.0.status.clip)" takes/s01/clip-1.mp4 status.clip
  assert_eq "$(json "$P/shots.json" shots.0.status.still)" None "still untouched"
  assert_no "$E/heavy.lock"
}

test_clip_mechanical_failures() {
  mk_home; mk_fakes || return 0
  for n in 1 2 3 4 5 6 7 8; do clip_take s01 $n; done
  FAKE_MOTION=0.6 sj clip --project "$P" --shot s01 --take 1 >/dev/null 2>&1; assert_eq "$?" 5 static-exit
  FAKE_YSERIES=100,100,130,100,100,100 sj clip --project "$P" --shot s01 --take 2 >/dev/null 2>&1
  FAKE_YLAST=190 sj clip --project "$P" --shot s01 --take 3 >/dev/null 2>&1
  FAKE_BLACK="1.0-1.2" sj clip --project "$P" --shot s01 --take 4 >/dev/null 2>&1
  FAKE_FREEZE="2.0-3.5" sj clip --project "$P" --shot s01 --take 5 >/dev/null 2>&1
  edit "$P/takes/s01/clip-6.json" "d['trim']={'start':0,'end':1.0}"
  sj clip --project "$P" --shot s01 --take 6 >/dev/null 2>&1
  FAKE_FPS=30/1 sj clip --project "$P" --shot s01 --take 7 >/dev/null 2>&1
  edit "$P/shots.json" "d['shots'][0]['audio']['keep_clip_audio']=True"
  FAKE_AUDIO=0 sj clip --project "$P" --shot s01 --take 8 >/dev/null 2>&1
  D="$P/judge/s01"
  assert_eq "$(chk $D/clip-1.json VID-1)" False static
  case "$(chk $D/clip-1.json VID-1 note)" in *near-still*) ;; *) exit 1;; esac
  assert_eq "$(chk $D/clip-2.json VID-2)" False flicker
  assert_eq "$(chk $D/clip-3.json VID-3)" False drift
  assert_eq "$(chk $D/clip-4.json VID-4)" False black
  assert_eq "$(chk $D/clip-5.json VID-5)" False freeze
  assert_eq "$(chk $D/clip-6.json VID-6)" False duration
  assert_eq "$(chk $D/clip-7.json VID-7)" False fps
  # H3's 480x864 is 1.2% off 9:16 and passes; a square take does not
  clip_take s01 9; clip_take s01 10
  FAKE_SIZE=480x864 sj clip --project "$P" --shot s01 --take 9 >/dev/null 2>&1
  FAKE_SIZE=864x864 sj clip --project "$P" --shot s01 --take 10 >/dev/null 2>&1
  assert_eq "$(chk $D/clip-9.json VID-9)" True h3-size
  assert_eq "$(chk $D/clip-10.json VID-9)" False square
  assert_eq "$(chk $D/clip-8.json VID-8)" False audio
  assert_eq "$(chk $D/clip-1.json VID-2)" True "steady luma is not flicker"
}

test_clip_lip_sync_question() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/c1.png"
  edit "$P/shots.json" "d['shots'][0]['visual']['motion']='subject: she speaks to camera'"
  clip_take s01 1
  FAKE_NO=VID-12 sj clip --project "$P" --shot s01 --take 1 >/dev/null 2>&1 || exit 1
  assert_eq "$(chk "$P/judge/s01/clip-1.json" VID-12)" False lipsync
  assert_eq "$(json "$P/judge/s01/clip-1.json" verdict)" ship "major alone ships"
  # visual.speaks decides over the words: false skips the check, true asks it with no speech words
  edit "$P/shots.json" "d['shots'][0]['visual']['speaks']=False"
  sj clip --project "$P" --shot s01 --take 1 --rejudge >/dev/null 2>&1 || exit 1
  assert_eq "$(chk "$P/judge/s01/clip-1.json" VID-12)" absent "speaks false"
  edit "$P/shots.json" "d['shots'][0]['visual']['speaks']=True; d['shots'][0]['visual']['motion']='subject: she lifts the cup'"
  FAKE_NO=VID-12 sj clip --project "$P" --shot s01 --take 1 --rejudge >/dev/null 2>&1 || exit 1
  assert_eq "$(chk "$P/judge/s01/clip-1.json" VID-12)" False "speaks true"
}

test_still_all_keeps_finished_and_trimmed_takes() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/c1.png"
  still_take s02 1; still_take s02 2
  sj still --project "$P" --shot s02 --all >/dev/null 2>&1 || exit 1
  best=$(json "$P/shots.json" shots.1.status.still)
  # keyframes finish replaces status.still with final-1.png; judging again keeps it, verdict and score stay
  printf png > "$P/takes/s02/final-1.png"
  printf '{"shot_id":"s02","kind":"still","from_take":"%s","ai_generated":true}\n' "$best" > "$P/takes/s02/final-1.json"
  edit "$P/shots.json" "d['shots'][1]['status']['still']='takes/s02/final-1.png'"
  sj still --project "$P" --shot s02 --all > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  assert_eq "$(json "$P/shots.json" shots.1.status.still)" takes/s02/final-1.png "finished still kept"
  assert_eq "$(json "$P/shots.json" shots.1.status.verdict)" ship verdict
  # the same for a trimmed clip (kept-1.json names its source take)
  clip_take s01 1
  sj clip --project "$P" --shot s01 --all >/dev/null 2>&1 || exit 1
  printf mp4 > "$P/takes/s01/kept-1.mp4"
  printf '{"shot_id":"s01","kind":"clip","source":"takes/s01/clip-1.mp4","ai_generated":true}\n' > "$P/takes/s01/kept-1.json"
  edit "$P/shots.json" "d['shots'][0]['status']['clip']='takes/s01/kept-1.mp4'"
  sj clip --project "$P" --shot s01 --all >/dev/null 2>&1 || exit 1
  assert_eq "$(json "$P/shots.json" shots.0.status.clip)" takes/s01/kept-1.mp4 "trimmed clip kept"
}

test_gate_one_shot_before_the_final() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/c1.png"
  clip_take s01 1
  sj gate --project "$P" --shot s01 --verdict ship >/dev/null 2>&1; assert_eq "$?" 1 "nothing chosen yet"
  sj clip --project "$P" --shot s01 --all >/dev/null 2>&1 || exit 1
  printf mp4 > "$P/takes/s01/kept-1.mp4"
  printf '{"shot_id":"s01","kind":"clip","source":"takes/s01/clip-1.mp4","ai_generated":true}\n' > "$P/takes/s01/kept-1.json"
  edit "$P/shots.json" "d['shots'][0]['status']['clip']='takes/s01/kept-1.mp4'"
  # the person approves the shot's chosen (trimmed) clip; no final exists yet
  sj gate --project "$P" --shot s01 --verdict ship --note "hands fine" > "$E/log" || { cat "$E/log"; exit 1; }
  grep -q "^approved=s01" "$E/log" || { cat "$E/log"; exit 1; }
  grep -q "^judge_verdict=ship" "$E/log" || { cat "$E/log"; exit 1; }
  assert_eq "$(json "$P/shots.json" shots.0.status.stage)" approved stage
  assert_eq "$(json "$P/shots.json" shots.0.status.clip)" takes/s01/kept-1.mp4 "path unchanged"
  assert_eq "$(json "$P/receipt.json" gates.0.target)" takes/s01/kept-1.mp4 receipt
  assert_no "$P/judge/feedback.jsonl"
  # a later clip --all on the same best take keeps the approval
  sj clip --project "$P" --shot s01 --all >/dev/null 2>&1 || exit 1
  assert_eq "$(json "$P/shots.json" shots.0.status.stage)" approved "approval kept"
  # an upscaled clip and a finished still are valid targets too
  printf mp4 > "$P/takes/s01/up-1.mp4"
  printf '{"source":"takes/s01/kept-1.mp4"}\n' > "$P/takes/s01/up-1.json"
  sj gate --project "$P" --target takes/s01/up-1.mp4 --verdict hold >/dev/null || exit 1
  sj gate --project "$P" --shot s01 --target takes/s01/up-1.mp4 --verdict ship >/dev/null 2>&1; assert_eq "$?" 2 "both"
  sj gate --project "$P" --target takes/s01/up-9.mp4 --verdict ship >/dev/null 2>&1; assert_eq "$?" 1 "missing file"
}

test_lock_busy_exits_3() {
  mk_home; mk_fakes || return 0
  printf png > "$P/sheets/c1.png"; still_take s01 1
  mkdir "$KAITO_HEAVY_LOCK"
  JUDGE_LOCK_TIMEOUT=0.5 sj still --project "$P" --shot s01 --take 1 > "$E/log" 2>&1; assert_eq "$?" 3 "lock busy"
  grep -q "heavy lock busy" "$E/log" || { cat "$E/log"; exit 1; }
  [ -d "$KAITO_HEAVY_LOCK" ] || { echo "removed a lock it did not hold"; exit 1; }
}

# A project ready for final: every shot judged, sidecars with seconds, captions, packshot, out/final.mp4.
mk_final() {
  for s in s01 s02 s03; do still_take $s 1; done
  clip_take s01 1
  printf png > "$P/sheets/packshot.png"
  edit "$P/shots.json" "
for s in d['shots']:
    s['status'].update({'stage':'judged','still':'takes/%s/still-1.png'%s['id'],'verdict':'ship','score':90})
    s['visual']['model']='z-image-turbo'
d['shots'][0]['status']['clip']='takes/s01/clip-1.mp4'
d['shots'][0]['status']['score']=88"
  mkdir -p "$P/captions"; printf png > "$P/captions/cap00.png"
  printf '{"version":1,"captions":[{"text":"চা","start":0.1,"end":2.0,"file":"cap00.png"}]}\n' > "$P/captions/captions.json"
  printf mp4 > "$P/out/final.mp4"
  FAKE_DUR=9.0; FAKE_CUTS=2.4,6.0; export FAKE_DUR FAKE_CUTS
}

test_final_ships_with_receipt() {
  mk_home; mk_fakes || return 0
  mk_final
  sj final --project "$P" > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  J="$P/judge/final.json"
  assert_eq "$(json "$J" verdict)" ship verdict
  assert_eq "$(json "$J" kind)" final kind
  for r in EDT-1 EDT-2 EDT-3 EDT-4 EDT-5 EDT-6 EDT-7 EDT-8 EDT-9 EDT-11 AUD-1 AUD-2 IMG-22; do
    assert_eq "$(chk "$J" $r)" True "$r"
  done
  assert_eq "$(chk "$J" EDT-10)" absent "no --against"
  assert_file "$P/out/contact.png"
  grep -q "tile=3x1" "$E/ff.log" || { grep tile "$E/ff.log"; exit 1; }
  R="$P/receipt.json"
  assert_eq "$(json "$R" version)" 1 version
  assert_eq "$(json "$R" asked)" "Good tea needs three minutes, not thirty seconds" asked
  assert_eq "$(json "$R" ai_label)" True ai_label
  assert_eq "$(json "$R" final.path)" out/final.mp4 path
  assert_eq "$(json "$R" final.duration_s)" 9.0 duration
  assert_eq "$(json "$R" final.lufs)" -14.2 lufs
  assert_eq "$(json "$R" final.verdict)" ship final-verdict
  assert_eq "$(json "$R" shots.0.id)" s01 id
  assert_eq "$(json "$R" shots.0.take_kept)" takes/s01/clip-1.mp4 kept
  assert_eq "$(json "$R" shots.0.model)" wan-comfyui model
  assert_eq "$(json "$R" shots.0.seed)" 9 seed
  assert_eq "$(json "$R" shots.0.takes_made)" 2 made
  assert_eq "$(json "$R" shots.0.score)" 88 score
  assert_eq "$(json "$R" shots.2.take_kept)" takes/s03/still-1.png kept3
  assert_eq "$(json "$R" stages.0.name)" stills stage
  assert_eq "$(json "$R" stages.0.seconds)" 90.0 still-seconds
  assert_eq "$(json "$R" stages.0.peak_gb)" 14.2 peak
  assert_eq "$(json "$R" stages.1.seconds)" 200.0 clip-seconds
  assert_eq "$(json "$R" generated_share)" 1.0 share
  grep -q "^generated_share=1.0" "$E/log" || exit 1
  # a second run keeps the first judge file and contact sheet in history
  sj final --project "$P" >/dev/null 2>&1 || exit 1
  assert_file "$P/judge/history/final.1.json"
  assert_file "$P/out/history/contact.1.png"
}

test_final_failures_block() {
  mk_home; mk_fakes || return 0
  mk_final
  edit "$P/shots.json" "d['ai_label']=False"
  sj final --project "$P" >/dev/null 2>&1; assert_eq "$?" 5 "unlabelled ai blocks"
  J="$P/judge/final.json"
  assert_eq "$(chk "$J" EDT-7)" False ai_label
  # stylised (clearly non-photoreal) shots need no label
  edit "$P/shots.json" "
for s in d['shots']: s['visual']['stylised']=True"
  sj final --project "$P" >/dev/null 2>&1
  assert_eq "$(chk "$J" EDT-7)" True stylised
  edit "$P/shots.json" "
for s in d['shots']: s['visual'].pop('stylised')"
  edit "$P/shots.json" "d['ai_label']=True
for s in d['shots']: s['duration_ms']=3000"
  rm "$P/captions/cap00.png"; rm "$P/sheets/packshot.png"
  FAKE_CUTS= FAKE_LUFS=-9.5 FAKE_TP=-0.2 FAKE_BLACK="4.0-4.4" FAKE_FREEZE="0-1.2" FAKE_SIZE=720x1280 FAKE_FPS=30/1 FAKE_DUR=12 \
    sj final --project "$P" >/dev/null 2>&1; assert_eq "$?" 5 exit
  for r in EDT-1 EDT-2 EDT-3 EDT-4 EDT-5 EDT-6 EDT-8 EDT-11 AUD-1 AUD-2; do
    assert_eq "$(chk "$J" $r)" False "$r"
  done
  assert_eq "$(json "$P/receipt.json" final.verdict)" block receipt-verdict
}

test_final_series_originality_and_blocked_shot() {
  mk_home; mk_fakes || return 0
  mk_final
  cp -R "$P" "$E/earlier"
  edit "$P/shots.json" "d['shots'][1]['status']['verdict']='block'"
  sj final --project "$P" --against "$E/earlier" >/dev/null 2>&1
  J="$P/judge/final.json"
  assert_eq "$(chk "$J" EDT-10)" False originality
  assert_eq "$(chk "$J" EDT-10 value)" 1.0 overlap
  assert_eq "$(chk "$J" EDT-9)" False blocked-shot
  rm -f "$P/out/final.mp4"
  sj final --project "$P" >/dev/null 2>&1; assert_eq "$?" 1 "no final"
}

test_gate_records_and_feedback() {
  mk_home; mk_fakes || return 0
  mk_final
  sj gate --project "$P" --verdict ship >/dev/null 2>&1; assert_eq "$?" 1 "gate before final"
  sj final --project "$P" >/dev/null 2>&1 || exit 1
  sj gate --project "$P" --verdict ship --note "looks right" > "$E/log" || exit 1
  assert_no "$P/judge/feedback.jsonl"
  assert_eq "$(json "$P/receipt.json" human.verdict)" ship human
  assert_eq "$(json "$P/shots.json" shots.0.status.stage)" approved approved
  sj gate --project "$P" --verdict block --note "hands morph at 3s, judge missed it" > "$E/log" || exit 1
  grep -q "^feedback=judge/feedback.jsonl" "$E/log" || exit 1
  F="$P/judge/feedback.jsonl"
  assert_eq "$(wc -l < "$F" | tr -d ' ')" 1 lines
  python3 - "$F" <<'PY' || exit 1
import json, sys
r = json.loads(open(sys.argv[1]).readline())
assert r["target"] == "out/final.mp4" and r["human_verdict"] == "block" and r["judge_verdict"] == "ship", r
assert r["note"].startswith("hands morph") and r["rules"] == [] and r["kind"] == "final", r
PY
  assert_eq "$(json "$P/receipt.json" gates.1.verdict)" block gates
  # a take gate: disagreement with a blocked take is logged with its failed rules
  still_take s02 2
  FAKE_SIZE=1024x1024 sj still --project "$P" --shot s02 --take 2 >/dev/null 2>&1
  sj gate --project "$P" --target takes/s02/still-2.png --verdict hold --note "fine after upscale" >/dev/null || exit 1
  tail -1 "$F" | grep -q '"rules": \["IMG-6"\]' || { tail -1 "$F"; exit 1; }
  sj gate --project "$P" --target takes/s02/still-2.png --verdict maybe >/dev/null 2>&1; assert_eq "$?" 2 usage
  # the receipt keeps gates when final runs again
  sj final --project "$P" >/dev/null 2>&1
  assert_eq "$(json "$P/receipt.json" gates.2.target)" takes/s02/still-2.png kept-gates
}

test_retry_plan_round_limit() {
  mk_home; mk_fakes || return 0
  still_take s01 1 41
  FAKE_PIXELS="255,0,0:2000;0,0,255:3184" FAKE_NO=IMG-11 sj still --project "$P" --shot s01 --take 1 >/dev/null 2>&1
  sj retry-plan --project "$P" --shot s01 > "$E/p1" || { cat "$E/p1"; exit 1; }
  grep -q "^round=1/3" "$E/p1" || exit 1
  grep -q "^hint=relaxed natural hands" "$E/p1" || exit 1
  grep -q "^hint=muted natural colours" "$E/p1" || exit 1
  grep -q "^negative=.*extra fingers" "$E/p1" || exit 1
  grep -q "^saturation_target=0.5" "$E/p1" || exit 1
  grep -q "^seed=" "$E/p1" && ! grep -q "^seed=41$" "$E/p1" || exit 1
  ! grep -q "^model=" "$E/p1" || exit 1
  sj retry-plan --project "$P" --shot s01 > "$E/p2" || exit 1
  sj retry-plan --project "$P" --shot s01 > "$E/p3" || exit 1
  grep -q "^round=3/3" "$E/p3" || exit 1
  grep -q "^model=flux3-image-klein" "$E/p3" || { cat "$E/p3"; exit 1; }
  [ "$(grep '^seed=' "$E/p1")" != "$(grep '^seed=' "$E/p2")" ] || { echo "same seed twice"; exit 1; }
  sj retry-plan --project "$P" --shot s01 > "$E/p4"; assert_eq "$?" 5 "fourth round"
  grep -q "^action=ask_user" "$E/p4" || exit 1
  assert_eq "$(json "$P/judge/s01/retry.json" rounds.2.round)" 3 rounds
  sj retry-plan --project "$P" --shot s02 >/dev/null 2>&1; assert_eq "$?" 1 "nothing judged"
}

test_calibrate() {
  mk_home; mk_fakes || return 0
  for n in 1 2 3 4; do still_take s02 $n; done
  cat > "$E/labels.jsonl" <<EOF
{"target": "takes/s02/still-1.png", "human_verdict": "ship"}
{"target": "takes/s02/still-2.png", "human_verdict": "block"}
{"project": "$P", "target": "takes/s02/still-3.png", "human_verdict": "ship"}

EOF
  sj calibrate --labels "$E/labels.jsonl" --project "$P" > "$E/log" 2>&1 || { cat "$E/log"; exit 1; }
  grep -q "^labels=3" "$E/log" || { cat "$E/log"; exit 1; }
  grep -q "^agreement=0.667" "$E/log" || { cat "$E/log"; exit 1; }
  grep -q "^rule.IMG-3=fired=0 precision=None recall=0.0" "$E/log" || { cat "$E/log"; exit 1; }
  grep -q "^suggest.ship=" "$E/log" || exit 1
  grep -q "^suggest.saturation_max_default=" "$E/log" || exit 1
  assert_no "$P/judge/s02/still-1.json"
  sj calibrate --labels "$E/labels.jsonl" --project "$P" --json > "$E/out.json" || exit 1
  assert_eq "$(json "$E/out.json" labels)" 3 json-labels
  assert_eq "$(json "$E/out.json" rules.IMG-6.fired)" 0 fired
  sj calibrate --labels "$E/labels.jsonl" --project "$P" --out "$E/thr.json" >/dev/null || exit 1
  assert_eq "$(json "$E/thr.json" from_labels)" 3 out
  sj calibrate --labels "$E/labels.jsonl" --project "$P" --out "$E/thr.json" >/dev/null 2>&1; assert_eq "$?" 1 "no overwrite"
  printf '{"target": "takes/s02/still-4.png", "human_verdict": "great"}\n' > "$E/bad.jsonl"
  sj calibrate --labels "$E/bad.jsonl" --project "$P" >/dev/null 2>&1; assert_eq "$?" 1 "bad label"
}

test_doctor() {
  mk_home; mk_fakes || return 0
  sj doctor > "$E/log" || { cat "$E/log"; exit 1; }
  grep -q "^ffmpeg=$E/ffmpeg" "$E/log" || exit 1
  grep -q "^ocr=ocr" "$E/log" || exit 1
  grep -q "^judge=ok" "$E/log" || exit 1
  grep -q "^judge_model=mlx-community/Qwen3-VL-8B-Instruct-4bit" "$E/log" || exit 1
  grep -q "^identity=insightface" "$E/log" || exit 1
  JUDGE_MODEL="$E" sj doctor --json > "$E/d.json" || exit 1
  assert_eq "$(json "$E/d.json" judge_model_cached)" yes cached
  FAKE_NO_VLM=1 FAKE_NO_ID=1 sj doctor > "$E/log2" || exit 1
  grep -q "^judge=missing" "$E/log2" && grep -q "^identity=missing" "$E/log2" || exit 1
  FFMPEG_BIN="$E/nope" sj doctor > "$E/log3"; assert_eq "$?" 4 "no ffmpeg"
  grep -q "^ffmpeg=missing" "$E/log3" || exit 1
}

test_rubric_valid() {
  mk_home; command -v python3 >/dev/null 2>&1 || return 0
  python3 - "$REPO/studio/shot-judge/references/rubric.json" <<'PY' || exit 1
import json, re, sys
r = json.load(open(sys.argv[1]))
ids = [x["id"] for x in r["rules"]]
assert len(ids) == len(set(ids)), "duplicate ids"
for x in r["rules"]:
    assert re.fullmatch(r"(IMG|VID|AUD|EDT)-\d+", x["id"]), x["id"]
    assert x["type"] in ("mechanical", "vision", "identity", "human"), x
    assert x["severity"] in ("critical", "major", "minor"), x
    assert isinstance(x["weight"], (int, float)) and x["weight"] > 0, x
    assert x["evidence"] in ("study", "platform policy", "repeated practice", "craft"), x
    assert x["text"].strip(), x
    if x["type"] == "vision":
        assert x.get("question", "").strip(), x["id"] + " has no question"
    if "threshold" in x:
        assert x["threshold"]["key"] in r["thresholds"], x
        assert x["threshold"]["pass_if"] in ("below", "above"), x
assert r["thresholds"]["ship"] == 75 and r["thresholds"]["hold"] == 50
assert not [i for i in ids if i.startswith("SCR-")], "SCR rules belong to video-script"
PY
}
