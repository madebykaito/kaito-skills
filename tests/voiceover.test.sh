#!/bin/sh
. "$(dirname "$0")/lib.sh"
VO="$REPO/studio/voiceover/scripts/voiceover.py"

# need_tools: end the test with a skip line when ffmpeg or python3 is missing (CI has no ffmpeg).
need_tools() {
  # the heavy-model lock lives in the temp home, never the real /tmp one; no real aligner is reachable
  KAITO_HEAVY_LOCK="$HOME/heavy.lock"; KAITO_LOCK_POLL=0.1; export KAITO_HEAVY_LOCK KAITO_LOCK_POLL
  unset WHISPER_MODEL WHISPER_CPP MLX_AUDIO_PYTHON ALIGN_MODEL
  command -v python3 >/dev/null 2>&1 || { echo "skip: python3 not installed"; return 1; }
  command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || { echo "skip: ffmpeg not installed"; return 1; }
}

# fake_svara <dir>: a stand-in for `python -m mlx_audio.tts.generate`. Line N lasts 1+0.5N seconds.
fake_svara() {
  mkdir -p "$1"
  cat > "$1/fake-svara" <<'EOF'
#!/bin/sh
echo "$*" >> "$FAKE_LOG"
[ -z "$KAITO_HEAVY_LOCK" ] || [ ! -d "$KAITO_HEAVY_LOCK" ] || echo locked >> "$FAKE_LOG.lock"
[ -z "$FAKE_FAIL" ] || exit 1
while [ $# -gt 0 ]; do case "$1" in --output_path) o="$2";; --file_prefix) p="$2";; esac; shift; done
n=${p#l}
d=$(awk "BEGIN{print 1+0.5*$n}")
ffmpeg -v error -y -f lavfi -i "sine=frequency=440:duration=$d" -ar 24000 "$o/${p}_000.wav"
EOF
  chmod +x "$1/fake-svara"
}

# log_ffmpeg <dir>: a wrapper first in PATH that records every ffmpeg call, then runs the real one.
log_ffmpeg() {
  real=$(command -v ffmpeg); mkdir -p "$1"
  printf '#!/bin/sh\necho "$*" >> "%s/ffmpeg.log"\nexec "%s" "$@"\n' "$1" "$real" > "$1/ffmpeg"
  chmod +x "$1/ffmpeg"
}

lines_file() {
  cat > "$1" <<'EOF'
{"language":"en-IN","lines":[
 {"text":"One.","tone":"warm","pause_after":0.4},
 {"text":"Two, with a <happy> tag left out by the agent.","tone":"calm","pause_after":0.2},
 {"text":"Three.","pause_after":0.5}]}
EOF
}

test_voiceover_svara_parts() {
  mk_home; need_tools || return 0
  fake_svara "$HOME/bin"; log_ffmpeg "$HOME/bin"; PATH="$HOME/bin:$PATH"
  FAKE_LOG="$HOME/svara.log"; export FAKE_LOG SVARA_PYTHON="$HOME/bin/fake-svara"
  lines_file "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" > "$HOME/o.txt" 2>&1; rc=$?
  [ $rc = 0 ] || { cat "$HOME/o.txt"; exit 1; }
  assert_file "$HOME/out/voice.wav"; assert_file "$HOME/out/parts.json"; assert_file "$HOME/out/lines/line02.wav"
  assert_eq "$(ffprobe -v error -show_entries stream=sample_rate -of csv=p=0 "$HOME/out/voice.wav")" 48000 rate
  assert_eq "$(wc -l < "$HOME/svara.log" | tr -d ' ')" 3 "one request per line"
  # the model and voice reach the engine, and emotion tags are stripped before the engine sees the text
  grep -q 'kenpath/svara-tts-v1' "$HOME/svara.log" || { echo "  model missing"; exit 1; }
  ! grep -q '<happy>' "$HOME/svara.log" || { echo "  emotion tag reached svara"; exit 1; }
  python3 - "$HOME/out" <<'EOF' || exit 1
import json, subprocess, sys
out = sys.argv[1]
p = json.load(open(out + "/parts.json"))
def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())
L = p["lines"]
assert len(L) == 3 and p["sample_rate"] == 48000 and p["version"] == 1
assert L[0]["clip_start"] == 0
for i, l in enumerate(L):
    assert abs(dur(out + "/" + l["file"]) - l["duration"]) < 0.01, ("file duration", i)
    assert abs(l["start"] - l["clip_start"] - 0.12) < 0.002, ("speech starts after the breath", i)
    assert abs(l["clip_end"] - l["clip_start"] - l["duration"]) < 0.002, ("clip", i)
    assert abs((l["clip_end"] - l["end"]) - l["pause_after"]) < 0.01, ("pause", i)
    assert l["end"] > l["start"], ("end", i)
    if i:
        assert abs(L[i - 1]["clip_end"] - l["clip_start"]) < 0.002, ("gap", i)
assert abs(sum(l["duration"] for l in L) - dur(out + "/voice.wav")) < 0.05, "parts add up to voice.wav"
assert abs(p["duration"] - dur(out + "/voice.wav")) < 0.01
EOF
}

test_voiceover_loudnorm_called() {
  mk_home; need_tools || return 0
  fake_svara "$HOME/bin"; log_ffmpeg "$HOME/bin"; PATH="$HOME/bin:$PATH"
  FAKE_LOG="$HOME/svara.log"; export FAKE_LOG SVARA_PYTHON="$HOME/bin/fake-svara"
  lines_file "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1 || exit 1
  grep -q 'loudnorm=I=-16' "$HOME/bin/ffmpeg.log" || { echo "  loudnorm not called"; exit 1; }
  grep -q 'silenceremove' "$HOME/bin/ffmpeg.log" || { echo "  trim not called"; exit 1; }
  grep -q 'linear=true' "$HOME/bin/ffmpeg.log" || { echo "  second loudnorm pass missing"; exit 1; }
  lufs=$(ffmpeg -hide_banner -nostats -i "$HOME/out/voice.wav" -af ebur128 -f null - 2>&1 | awk '/ I: / {v=$2} END {print v}')
  awk -v v="$lufs" 'BEGIN{exit !(v > -17.5 && v < -14.5)}' || { echo "  loudness $lufs not near -16"; exit 1; }
}

test_voiceover_engine_missing() {
  mk_home; need_tools || return 0
  lines_file "$HOME/l.json"
  SVARA_PYTHON="$HOME/nope/python" python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 4 rc
  grep -q 'SVARA_PYTHON' "$HOME/o.txt" || { echo "  no hint"; exit 1; }
}

test_voiceover_bad_lines() {
  mk_home; need_tools || return 0
  echo '{"lines":[]}' > "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 2 rc
}

test_voiceover_cloud_refused_without_consent() {
  mk_home; need_tools || return 0
  mkdir -p "$HOME/.config/sarvam"; echo 'SARVAM_API_KEY=sk-test-secret-123' > "$HOME/.config/sarvam/lumen-tea.env"
  lines_file "$HOME/l.json"
  KAITO_HOME="$HOME/.kaito" python3 "$VO" --engine sarvam --owner lumen-tea --lines "$HOME/l.json" --out-dir "$HOME/out" > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 3 rc
  grep -q 'cloud' "$HOME/o.txt" || { echo "  no cloud message"; exit 1; }
  ! grep -q 'sk-test-secret' "$HOME/o.txt" || { echo "  key printed"; exit 1; }
  assert_no "$HOME/out/voice.wav"
}

test_voiceover_cloud_consent_tool() {
  mk_home; need_tools || return 0; command -v node >/dev/null 2>&1 || { echo "skip: node not installed"; return 0; }
  mkdir -p "$HOME/.config/sarvam" "$KAITO_HOME/store/business/scripts"
  echo 'SARVAM_API_KEY=sk-test-secret-123' > "$HOME/.config/sarvam/lumen-tea.env"
  # a consent tool that says no: the call is refused even with --cloud-ok
  echo 'process.exit(3)' > "$KAITO_HOME/store/business/scripts/kaito-engines.mjs"
  lines_file "$HOME/l.json"
  python3 "$VO" --engine sarvam --owner lumen-tea --cloud-ok --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 3 "tool says no"
}

grant_sarvam_fixture() {
  mkdir -p "$KAITO_HOME/owners/lumen-tea"
  node "$REPO/ops/business/scripts/kaito-engines.mjs" consent sarvam --owner lumen-tea --grant >/dev/null || exit 1
}

test_voiceover_sarvam_stub() {
  mk_home; need_tools || return 0
  grant_sarvam_fixture
  mkdir -p "$HOME/.config/sarvam" "$HOME/srv"
  echo 'SARVAM_API_KEY=sk-test-secret-123' > "$HOME/.config/sarvam/lumen-tea.env"
  ffmpeg -v error -y -f lavfi -i "sine=frequency=300:duration=1" -ar 44100 "$HOME/srv/a.wav"
  cat > "$HOME/srv/stub.py" <<'EOF'
import base64, http.server, json, sys
audio = base64.b64encode(open(sys.argv[1] + "/a.wav", "rb").read()).decode()
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers["Content-Length"]); body = json.loads(self.rfile.read(n))
        assert self.headers["api-subscription-key"] == "sk-test-secret-123" and body["text"]
        out = json.dumps({"audios": [audio]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass
s = http.server.HTTPServer(("127.0.0.1", 0), H)
open(sys.argv[1] + "/port", "w").write(str(s.server_port))
s.serve_forever()
EOF
  python3 "$HOME/srv/stub.py" "$HOME/srv" & pid=$!
  i=0; while [ ! -s "$HOME/srv/port" ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done
  lines_file "$HOME/l.json"
  SARVAM_API="http://127.0.0.1:$(cat "$HOME/srv/port")/tts" python3 "$VO" --engine sarvam --owner lumen-tea --cloud-ok \
    --lines "$HOME/l.json" --out-dir "$HOME/out" > "$HOME/o.txt" 2>&1; rc=$?
  kill $pid 2>/dev/null
  [ $rc = 0 ] || { cat "$HOME/o.txt"; exit 1; }
  assert_eq "$(ffprobe -v error -show_entries stream=sample_rate -of csv=p=0 "$HOME/out/voice.wav")" 48000 rate
  ! grep -q 'sk-test-secret' "$HOME/o.txt" "$HOME/out/parts.json" || { echo "  key leaked"; exit 1; }
}

test_voiceover_consent_status_not_granted() {
  mk_home; need_tools || return 0; command -v node >/dev/null 2>&1 || { echo "skip: node not installed"; return 0; }
  mkdir -p "$HOME/.config/sarvam" "$KAITO_HOME/store/business/scripts"
  echo 'SARVAM_API_KEY=sk-test-secret-123' > "$HOME/.config/sarvam/lumen-tea.env"
  # the real tool exits 0 for "not granted": that is still a refusal
  echo 'console.log("sarvam for lumen-tea: not granted")' > "$KAITO_HOME/store/business/scripts/kaito-engines.mjs"
  lines_file "$HOME/l.json"
  python3 "$VO" --engine sarvam --owner lumen-tea --cloud-ok --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 3 "not granted"
  # granted passes consent; with no key file the next stop is exit 4
  echo 'console.log("sarvam for ira-das: granted")' > "$KAITO_HOME/store/business/scripts/kaito-engines.mjs"
  python3 "$VO" --engine sarvam --owner ira-das --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 4 "granted, no key"
}

test_voiceover_sarvam_endpoint_pinned() {
  mk_home; command -v python3 >/dev/null 2>&1 || { echo "skip: python3 not installed"; return 0; }
  u=$(SARVAM_API=http://evil.example/steal python3 -c "import sys; sys.path.insert(0, '$REPO/studio/voiceover/scripts'); import voiceover; print(voiceover.sarvam_url())")
  assert_eq "$u" "https://api.sarvam.ai/text-to-speech" pinned
  u=$(SARVAM_API=http://127.0.0.1:9/x python3 -c "import sys; sys.path.insert(0, '$REPO/studio/voiceover/scripts'); import voiceover; print(voiceover.sarvam_url())")
  assert_eq "$u" "http://127.0.0.1:9/x" local
}

test_voiceover_owner_id_checked() {
  mk_home; need_tools || return 0
  lines_file "$HOME/l.json"
  python3 "$VO" --engine sarvam --owner ../../etc/x --cloud-ok --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 2 "path as owner"
}

test_voiceover_bad_types() {
  mk_home; need_tools || return 0
  echo '{"lines":[{"text":5}]}' > "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; assert_eq "$?" 2 "numeric text"
  echo '{"lines":[{"text":"a","pause_after":"x"}]}' > "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; assert_eq "$?" 2 "bad pause"
  echo '5' > "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; assert_eq "$?" 2 "scalar"
}

test_voiceover_engine_package_missing() {
  mk_home; need_tools || return 0
  printf '#!/bin/sh\necho "/x/python: No module named mlx_audio" >&2\nexit 1\n' > "$HOME/py"; chmod +x "$HOME/py"
  lines_file "$HOME/l.json"
  SVARA_PYTHON="$HOME/py" python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 4 "package missing is not found"
}

test_voiceover_caption_text_has_no_tags() {
  mk_home; need_tools || return 0
  fake_svara "$HOME/bin"; PATH="$HOME/bin:$PATH"
  FAKE_LOG="$HOME/svara.log"; export FAKE_LOG SVARA_PYTHON="$HOME/bin/fake-svara"
  lines_file "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1 || exit 1
  ! grep -q '<happy>' "$HOME/out/parts.json" || { echo "  tag in parts.json"; exit 1; }
}

test_voiceover_short_clip_loudnorm_falls_back() {
  mk_home; need_tools || return 0
  ffmpeg -v error -y -f lavfi -i "sine=frequency=440:duration=0.25" "$HOME/s.wav"
  f=$(python3 -c "import sys; sys.path.insert(0, '$REPO/studio/voiceover/scripts'); import voiceover; print(voiceover.loudnorm_filter('$HOME/s.wav', -16))")
  ffmpeg -v error -y -i "$HOME/s.wav" -af "$f" "$HOME/o.wav" || { echo "  filter rejected: $f"; exit 1; }
}

test_voiceover_sarvam_redirect_not_followed() {
  mk_home; need_tools || return 0
  grant_sarvam_fixture
  mkdir -p "$HOME/.config/sarvam" "$HOME/srv"
  echo 'SARVAM_API_KEY=sk-test-secret-123' > "$HOME/.config/sarvam/lumen-tea.env"
  cat > "$HOME/srv/stub.py" <<'PY'
import http.server, sys
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(307); self.send_header("Location", "http://127.0.0.1:1/x"); self.send_header("Content-Length", "0"); self.end_headers()
    def log_message(self, *a): pass
s = http.server.HTTPServer(("127.0.0.1", 0), H)
open(sys.argv[1] + "/port", "w").write(str(s.server_port))
s.serve_forever()
PY
  python3 "$HOME/srv/stub.py" "$HOME/srv" & pid=$!
  i=0; while [ ! -s "$HOME/srv/port" ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done
  lines_file "$HOME/l.json"
  SARVAM_API="http://127.0.0.1:$(cat "$HOME/srv/port")/tts" python3 "$VO" --engine sarvam --owner lumen-tea --cloud-ok \
    --lines "$HOME/l.json" --out-dir "$HOME/out" > "$HOME/o.txt" 2>&1; rc=$?
  kill $pid 2>/dev/null
  assert_eq "$rc" 1 "redirect is a failure"
  grep -q 'sarvam request failed' "$HOME/o.txt" || { echo "  expected a refused redirect"; cat "$HOME/o.txt"; exit 1; }
}

# ---- project mode ----

# project_copy <dir>: the shared reel fixture, copied so the test may write into it
project_copy() { mkdir -p "$1"; cp "$REPO"/tests/fixtures/reel/*.json "$1/"; }

svara_env() {
  fake_svara "$HOME/bin"; log_ffmpeg "$HOME/bin"; PATH="$HOME/bin:$PATH"
  FAKE_LOG="$HOME/svara.log"; export FAKE_LOG SVARA_PYTHON="$HOME/bin/fake-svara"
}

test_voiceover_project_mode() {
  mk_home; need_tools || return 0; svara_env
  project_copy "$HOME/p"
  python3 "$VO" --project "$HOME/p" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  for f in voice.wav parts.json words.json stats.json lines/line02.wav; do assert_file "$HOME/p/voice/$f"; done
  grep -q '^aligned=false$' "$HOME/o.txt" || { echo "  aligned line"; cat "$HOME/o.txt"; exit 1; }
  grep -q '^wps_bn-IN=' "$HOME/o.txt" || { echo "  no rate"; exit 1; }
  grep -q '^shots_measured=3$' "$HOME/o.txt" || { echo "  measured count"; cat "$HOME/o.txt"; exit 1; }
  # the engine ran while the lock was held, and the lock is gone now
  assert_eq "$(wc -l < "$HOME/svara.log.lock" | tr -d ' ')" 3 "lock held for every line"
  assert_no "$KAITO_HEAVY_LOCK"
  grep -q 'afade=t=in' "$HOME/bin/ffmpeg.log" && grep -q 'afade=t=out' "$HOME/bin/ffmpeg.log" || { echo "  no fades at joins"; exit 1; }
  python3 - "$HOME/p" "$REPO/tests/fixtures/reel" "$KAITO_HOME" <<'PY' || exit 1
import json, sys
p, fx, kh = sys.argv[1:4]
script = json.load(open(fx + "/script.json", encoding="utf-8"))
parts = json.load(open(p + "/voice/parts.json", encoding="utf-8"))
words = json.load(open(p + "/voice/words.json", encoding="utf-8"))
L = parts["lines"]
assert [l["id"] for l in L] == ["l01", "l02", "l03"], L
# Bengali round trip: the text in parts and words is the script text, every mark kept
for l, s in zip(L, script["lines"]):
    assert l["text"] == s["text"], (l["text"], s["text"])
    ws = [w for w in words["words"] if w["line_id"] == l["id"]]
    assert " ".join(w["text"] for w in ws) == s["text"], ws
    assert all(l["start"] - 0.001 <= w["start"] < w["end"] <= l["end"] + 0.001 for w in ws), ws
    assert l["aligned"] is False
assert words["version"] == 1 and words["aligned"] is False and words["language"] == "bn-IN"
# pauses are nudged, not metronomic: the planned value is kept beside the one used
assert L[0]["pause_planned"] == 0.3 and L[0]["pause_after"] != 0.3, L[0]
assert "pause_planned" not in L[2] and L[2]["pause_after"] == 0.0
# shots.json: measured_ms set from the line clip times share, every other key as it was
old = json.load(open(fx + "/shots.json", encoding="utf-8"))
new = json.load(open(p + "/shots.json", encoding="utf-8"))
for so, sn in zip(old["shots"], new["shots"]):
    l = next(x for x in L if x["id"] == so["line_id"])
    assert sn["vo"]["measured_ms"] == round((l["clip_end"] - l["clip_start"]) * 1000 * so["share"]), sn["vo"]
    sn["vo"]["measured_ms"] = None
assert new == old, "other keys changed"
raw = open(p + "/shots.json", encoding="utf-8").read()
assert "তিরিশ" in raw and raw.endswith("}\n") and '\n  "version"' in raw, "ensure_ascii, indent 2, final newline"
r = json.load(open(kh + "/voice/rates.json"))
assert r["rates"]["bn-IN"]["svara"]["runs"] == 1 and r["rates"]["bn-IN"]["svara"]["wps"] > 0, r
st = json.load(open(p + "/voice/stats.json"))
assert len(st["lines"]) == 3 and all(x["wps"] > 0 for x in st["lines"])
PY
}

test_voiceover_project_never_overwrites() {
  mk_home; need_tools || return 0; svara_env
  project_copy "$HOME/p"
  python3 "$VO" --project "$HOME/p" >/dev/null 2>&1 || exit 1
  cp "$HOME/p/voice/voice.wav" "$HOME/first.wav"
  python3 "$VO" --project "$HOME/p" > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 3 "second run refused"
  grep -q -- '--redo' "$HOME/o.txt" || { echo "  no hint"; exit 1; }
  python3 "$VO" --project "$HOME/p" --redo > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  cmp -s "$HOME/first.wav" "$HOME/p/voice.prev-1/voice.wav" || { echo "  first take not kept"; exit 1; }
  assert_file "$HOME/p/voice/voice.wav"
  # the learned rate adds up across runs
  assert_eq "$(python3 -c "import json;print(json.load(open('$KAITO_HOME/voice/rates.json'))['rates']['bn-IN']['svara']['runs'])")" 2 runs
}

test_voiceover_lock_busy_refuses() {
  mk_home; need_tools || return 0; svara_env
  mkdir "$KAITO_HEAVY_LOCK"
  lines_file "$HOME/l.json"
  python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" --lock-timeout 0.5 > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 3 "lock busy"
  [ -d "$KAITO_HEAVY_LOCK" ] || { echo "  someone else's lock was removed"; exit 1; }
  assert_no "$HOME/svara.log"
}

test_voiceover_lock_released_on_failure() {
  mk_home; need_tools || return 0; svara_env
  lines_file "$HOME/l.json"
  FAKE_FAIL=1 python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 1 "engine failed"
  assert_no "$KAITO_HEAVY_LOCK"
}

# fake_whisper <dir>: three words heard at 0.12-0.5, 0.9-1.3 and 1.35-1.7 s of whatever it is given
fake_whisper() {
  mkdir -p "$1"
  cat > "$1/whisper-cli" <<'SH'
#!/bin/sh
echo "$*" >> "$HOME/whisper.args"
while [ $# -gt 0 ]; do case "$1" in -of) p="$2";; esac; shift; done
cat > "$p.json" <<J
{"transcription":[{"offsets":{"from":120,"to":500},"text":" a"},{"offsets":{"from":900,"to":1300},"text":" b"},{"offsets":{"from":1350,"to":1700},"text":" c"}]}
J
SH
  chmod +x "$1/whisper-cli"; : > "$1/model.bin"
}

test_voiceover_whisper_alignment_hindi() {
  mk_home; need_tools || return 0; svara_env
  fake_whisper "$HOME/w"
  printf '%s\n' '{"language":"hi-IN","lines":[{"id":"l01","text":"कमल नयन सजल।","pause_after":0.2},{"id":"l02","text":"क्षमा ज्ञान श्रम","pause_after":0}]}' > "$HOME/l.json"
  WHISPER_CPP="$HOME/w/whisper-cli" WHISPER_MODEL="$HOME/w/model.bin" \
    python3 "$VO" --lines "$HOME/l.json" --out-dir "$HOME/out" --align whisper > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  grep -q '^aligned=true$' "$HOME/o.txt" || { echo "  not aligned"; exit 1; }
  grep -q -- '-l hi -ml 1 -sow -oj' "$HOME/whisper.args" || { echo "  whisper flags"; cat "$HOME/whisper.args"; exit 1; }
  python3 - "$HOME/out" "$HOME/l.json" <<'PY' || exit 1
import json, sys
w = json.load(open(sys.argv[1] + "/words.json", encoding="utf-8"))
src = json.load(open(sys.argv[2], encoding="utf-8"))["lines"]
parts = json.load(open(sys.argv[1] + "/parts.json", encoding="utf-8"))["lines"]
assert w["aligned"] is True and w["aligner"] == "whisper.cpp", w
for s, p in zip(src, parts):
    ws = [x for x in w["words"] if x["line_id"] == s["id"]]
    assert " ".join(x["text"] for x in ws) == s["text"], ws  # Hindi round trip, danda and conjuncts kept
    assert p["text"] == s["text"]
# equal-weight words land on the heard words, the pause inside the line is kept
first = [x for x in w["words"] if x["line_id"] == "l01"]
c0 = parts[0]["clip_start"]
assert abs(first[0]["start"] - (c0 + 0.12)) < 0.002 and abs(first[1]["start"] - (c0 + 0.9)) < 0.002, first
PY
}

# fake_mlx <path>: a python stand-in for mlx-audio TTS (-m mlx_audio.tts.generate) and the aligner (-c runner)
fake_mlx() {
  cat > "$1" <<'SH'
#!/bin/sh
echo "$*" >> "$FAKE_LOG"
[ -z "$KAITO_HEAVY_LOCK" ] || [ ! -d "$KAITO_HEAVY_LOCK" ] || echo locked >> "$FAKE_LOG.lock"
if [ "$1" = "-c" ]; then echo 'ALIGN[["One", 0.15, 0.4], ["more", 0.6, 0.9]]'; exit 0; fi
while [ $# -gt 0 ]; do case "$1" in --output_path) o="$2";; --file_prefix) p="$2";; esac; shift; done
ffmpeg -v error -y -f lavfi -i "sine=frequency=330:duration=1.2" -ar 24000 "$o/$p.wav"
SH
  chmod +x "$1"
}

test_voiceover_mlx_engines_and_aligner() {
  mk_home; need_tools || return 0; svara_env
  fake_mlx "$HOME/bin/fake-mlx"; MLX_AUDIO_PYTHON="$HOME/bin/fake-mlx"; export MLX_AUDIO_PYTHON
  printf '%s\n' '{"language":"en-IN","lines":[{"id":"l01","text":"One more.","tone":"calm"}]}' > "$HOME/en.json"
  python3 "$VO" --engine maya2 --lines "$HOME/en.json" --out-dir "$HOME/m" --align mlx > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  grep -q -- '--model maya-research/maya2-native' "$FAKE_LOG" && grep -q -- '--voice Ahana' "$FAKE_LOG" && grep -q -- '--lang_code en' "$FAKE_LOG" \
    || { echo "  maya2 call"; cat "$FAKE_LOG"; exit 1; }
  grep -q 'Qwen3-ForcedAligner-0.6B-8bit' "$FAKE_LOG" || { echo "  aligner not called"; exit 1; }
  assert_eq "$(python3 -c "import json;print(json.load(open('$HOME/m/words.json'))['aligner'])")" qwen3-forced-aligner aligner
  # rumik: tone and language go in the delivery description
  printf '%s\n' '{"language":"bn-IN","lines":[{"text":"তিন মিনিট।","tone":"warm"}]}' > "$HOME/bn.json"
  python3 "$VO" --engine rumik --lines "$HOME/bn.json" --out-dir "$HOME/r" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  grep -q -- '--instruct warm and friendly, Bengali accent, steady pace' "$FAKE_LOG" || { echo "  rumik instruct"; exit 1; }
  grep -q -- 'rumik-ai/rumik-oss-1-mlx-8bit' "$FAKE_LOG" || { echo "  rumik model"; exit 1; }
  # chatterbox has Hindi but no Bengali: a clean usage error
  python3 "$VO" --engine chatterbox --lines "$HOME/bn.json" --out-dir "$HOME/c" > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 2 "chatterbox bn"
  printf '%s\n' '{"language":"hi-IN","lines":[{"text":"तीन मिनट।","tone":"excited"}]}' > "$HOME/hi.json"
  python3 "$VO" --engine chatterbox --lines "$HOME/hi.json" --out-dir "$HOME/c" >/dev/null 2>&1 || exit 1
  grep -q -- '--lang_code hi --exaggeration 0.7' "$FAKE_LOG" || { echo "  chatterbox call"; exit 1; }
  # Bengali has no forced aligner: --align mlx says so instead of guessing
  python3 "$VO" --engine rumik --lines "$HOME/bn.json" --out-dir "$HOME/r2" --align mlx >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 2 "aligner has no Bengali"
  assert_no "$KAITO_HEAVY_LOCK"
}

test_voiceover_engine_table_override() {
  mk_home; need_tools || return 0; svara_env
  fake_mlx "$HOME/bin/fake-mlx"; MLX_AUDIO_PYTHON="$HOME/bin/fake-mlx"; export MLX_AUDIO_PYTHON
  mkdir -p "$KAITO_HOME/voice"
  echo '{"engines":{"maya2":{"voice":"Siddhant"},"house":{"kind":"mlx","model":"org/house-voice"},"sarvam":{"local":true}}}' > "$KAITO_HOME/voice/engines.json"
  python3 "$VO" --list-engines > "$HOME/list.txt" || exit 1
  grep -q '^house=mlx org/house-voice local$' "$HOME/list.txt" && grep -q '^sarvam=sarvam .* cloud$' "$HOME/list.txt" || { cat "$HOME/list.txt"; exit 1; }
  printf '%s\n' '{"language":"bn-IN","lines":[{"text":"তিন মিনিট।"}]}' > "$HOME/bn.json"
  python3 "$VO" --engine maya2 --lines "$HOME/bn.json" --out-dir "$HOME/m" >/dev/null 2>&1 || exit 1
  grep -q -- '--voice Siddhant' "$FAKE_LOG" || { echo "  override ignored"; exit 1; }
  python3 "$VO" --engine house --lines "$HOME/bn.json" --out-dir "$HOME/h" >/dev/null 2>&1 || exit 1
  grep -q -- '--model org/house-voice' "$FAKE_LOG" || { echo "  added engine"; exit 1; }
  python3 "$VO" --engine nope --lines "$HOME/bn.json" --out-dir "$HOME/n" >/dev/null 2>&1; assert_eq "$?" 2 "unknown engine"
}

test_voiceover_planned_voice_stays_with_its_engine() {
  mk_home; need_tools || return 0; svara_env
  fake_mlx "$HOME/bin/fake-mlx"; MLX_AUDIO_PYTHON="$HOME/bin/fake-mlx"; export MLX_AUDIO_PYTHON
  # lines.json from video-script carries the brief's svara voice; a real Maya2 run refused that name
  printf '%s\n' '{"language":"bn-IN","voice":"Bengali (Female)","lines":[{"text":"তিন মিনিট।"}]}' > "$HOME/bn.json"
  python3 "$VO" --engine maya2 --lines "$HOME/bn.json" --out-dir "$HOME/m" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  grep -q -- '--voice Ahana' "$FAKE_LOG" || { echo "  maya2 did not use its own voice"; cat "$FAKE_LOG"; exit 1; }
  if grep -q -- 'Bengali (Female)' "$FAKE_LOG"; then echo "  svara voice leaked into maya2"; exit 1; fi
  python3 "$VO" --engine maya2 --voice Anirban --lines "$HOME/bn.json" --out-dir "$HOME/m2" >/dev/null 2>&1 || exit 1
  grep -q -- '--voice Anirban' "$FAKE_LOG" || { echo "  --voice ignored"; exit 1; }
}

test_voiceover_sarvam_text_prep() {
  mk_home; command -v python3 >/dev/null 2>&1 || { echo "skip: python3 not installed"; return 0; }
  python3 - "$REPO/studio/voiceover/scripts" <<'PY' || exit 1
import sys, unicodedata
sys.path.insert(0, sys.argv[1])
import voiceover as v
def letters(s):
    return [c for c in s if unicodedata.category(c)[0] in "LM"]
for text, lang, want in [
    ("তিরিশ সেকেন্ডে চা হয় না.", "bn-IN", "তিরিশ সেকেন্ডে চা হয় না।"),
    ("ভালো পাতার… লাগে তিন মিনিট", "bn-IN", "ভালো পাতার, লাগে তিন মিনিট"),
    ("क्षमा ज्ञान श्रम. अब बस...", "hi-IN", "क्षमा ज्ञान श्रम। अब बस"),
    ("Price is 499 rupees.", "en-IN", "Price is 499 rupees."),
]:
    got = v.sarvam_text(text, lang)
    assert got == want, (got, want)
    assert letters(got) == letters(text), "a letter or mark was dropped"
chunks = v.sarvam_chunks("এক। দুই। তিন।", 9)
assert chunks == ["এক। দুই।", "তিন।"], chunks
PY
}

test_voiceover_sarvam_body() {
  mk_home; need_tools || return 0
  grant_sarvam_fixture
  mkdir -p "$HOME/.config/sarvam" "$HOME/srv"
  echo 'SARVAM_API_KEY=sk-test-secret-123' > "$HOME/.config/sarvam/lumen-tea.env"
  ffmpeg -v error -y -f lavfi -i "sine=frequency=300:duration=1" -ar 44100 "$HOME/srv/a.wav"
  cat > "$HOME/srv/stub.py" <<'PY'
import base64, http.server, json, sys
audio = base64.b64encode(open(sys.argv[1] + "/a.wav", "rb").read()).decode()
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with open(sys.argv[1] + "/bodies.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(body, ensure_ascii=False) + "\n")
        out = json.dumps({"audios": [audio]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass
s = http.server.HTTPServer(("127.0.0.1", 0), H)
open(sys.argv[1] + "/port", "w").write(str(s.server_port))
s.serve_forever()
PY
  python3 "$HOME/srv/stub.py" "$HOME/srv" & pid=$!
  i=0; while [ ! -s "$HOME/srv/port" ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done
  printf '%s\n' '{"language":"bn-IN","lines":[{"id":"l01","text":"তিরিশ সেকেন্ডে চা হয় না.","tone":"calm"}]}' > "$HOME/l.json"
  SARVAM_API="http://127.0.0.1:$(cat "$HOME/srv/port")/tts" python3 "$VO" --engine sarvam --owner lumen-tea \
    --lines "$HOME/l.json" --out-dir "$HOME/out" --sarvam-numerals en-IN > "$HOME/o.txt" 2>&1; rc=$?
  kill $pid 2>/dev/null
  [ $rc = 0 ] || { cat "$HOME/o.txt"; exit 1; }
  python3 - "$HOME/srv/bodies.jsonl" "$HOME/out" <<'PY' || exit 1
import json, sys
b = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
assert len(b) == 1 and b[0]["text"] == "তিরিশ সেকেন্ডে চা হয় না।", b
assert b[0]["enable_preprocessing"] is True and b[0]["language_code"] == "en-IN", b
p = json.load(open(sys.argv[2] + "/parts.json", encoding="utf-8"))
assert p["lines"][0]["text"] == "তিরিশ সেকেন্ডে চা হয় না.", "captions keep the script text"
PY
  ! grep -q 'sk-test-secret' "$HOME/o.txt" "$HOME/out/parts.json" "$HOME/out/words.json" || { echo "  key leaked"; exit 1; }
}

test_voiceover_auto_cross_check() {
  mk_home; need_tools || return 0; svara_env
  fake_mlx "$HOME/bin/fake-mlx"; MLX_AUDIO_PYTHON="$HOME/bin/fake-mlx"; export MLX_AUDIO_PYTHON
  fake_whisper "$HOME/w"; WHISPER_CPP="$HOME/w/whisper-cli"; WHISPER_MODEL="$HOME/w/model.bin"; export WHISPER_CPP WHISPER_MODEL
  printf '%s\n' '{"language":"en-IN","lines":[{"id":"l01","text":"One more.","tone":"calm"}]}' > "$HOME/en.json"
  python3 "$VO" --engine maya2 --lines "$HOME/en.json" --out-dir "$HOME/m" --align auto > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  python3 - "$HOME/m/words.json" <<'PY' || exit 1
import json, sys
w = json.load(open(sys.argv[1]))
assert w["aligner"] == "qwen3-forced-aligner" and isinstance(w.get("cross_check_ms"), int), w
PY
  # an aligner that fails falls through to whisper.cpp in auto mode
  printf '#!/bin/sh\nexit 1\n' > "$HOME/bin/bad-py"; chmod +x "$HOME/bin/bad-py"
  printf '%s\n' '{"language":"en-IN","lines":[{"id":"l01","text":"One more.","tone":"calm"}]}' > "$HOME/en.json"
  MLX_AUDIO_PYTHON="$HOME/bin/bad-py" python3 "$VO" --lines "$HOME/en.json" --out-dir "$HOME/s" --align auto > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  assert_eq "$(python3 -c "import json;print(json.load(open('$HOME/s/words.json'))['aligner'])")" whisper.cpp fallback
}

test_voiceover_project_lines_json_and_provider_text() {
  mk_home; need_tools || return 0; svara_env
  project_copy "$HOME/p"
  # video-script lines: ids, and a spoken form that differs from the shown text
  printf '%s\n' '{"language":"bn-IN","lines":[{"id":"l01","text":"৩০ সেকেন্ডে চা হয় না।","provider_text":"তিরিশ সেকেন্ডে চা হয় না।","pause_after":0.3},{"id":"l02","text":"ভালো পাতার লাগে তিন মিনিট।","pause_after":0.3},{"id":"l03","text":"বায়োর লিংক থেকে অর্ডার করুন।","pause_after":0}]}' > "$HOME/p/lines.json"
  python3 "$VO" --project "$HOME/p" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  grep -q 'তিরিশ সেকেন্ডে' "$FAKE_LOG" || { echo "  provider text not spoken"; exit 1; }
  ! grep -q '৩০' "$FAKE_LOG" || { echo "  shown text reached the engine"; exit 1; }
  python3 - "$HOME/p/voice" <<'PY' || exit 1
import json, sys
p = json.load(open(sys.argv[1] + "/parts.json", encoding="utf-8"))["lines"]
w = json.load(open(sys.argv[1] + "/words.json", encoding="utf-8"))["words"]
assert p[0]["text"] == "৩০ সেকেন্ডে চা হয় না।" and p[0]["spoken"] == "তিরিশ সেকেন্ডে চা হয় না।", p[0]
assert w[0]["text"] == "৩০", w[0]  # captions show what is shown
PY
  # a project line with no id is a usage error
  printf '%s\n' '{"lines":[{"text":"এক।"}]}' > "$HOME/p/lines.json"
  python3 "$VO" --project "$HOME/p" --redo >/dev/null 2>&1; assert_eq "$?" 2 "no id"
}
