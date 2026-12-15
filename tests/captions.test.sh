#!/bin/sh
. "$(dirname "$0")/lib.sh"
CAP="$REPO/studio/captions/scripts/captions.py"

need_py() { command -v python3 >/dev/null 2>&1 || { echo "skip: python3 not installed"; return 1; }; }
need_ff() { command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || { echo "skip: ffmpeg not installed"; return 1; }; }

# fake_chrome <path>: writes a 1x1 PNG where --screenshot=<file> says, and records the page it was given.
fake_chrome() {
  mkdir -p "$(dirname "$1")"
  cat > "$1" <<'EOF'
#!/usr/bin/env python3
import base64, sys
png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
out = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--screenshot=")][0]
open(out, "wb").write(png)
page = sys.argv[-1]
import os
d = os.environ.get("FAKE_PAGES")
if d and page.startswith("file://"):
    os.makedirs(d, exist_ok=True)
    src = page[7:]
    open(d + "/" + os.path.basename(src) + ".txt", "w").write(open(src, encoding="utf-8").read())
EOF
  chmod +x "$1"
}

parts_file() {
  cat > "$1" <<'EOF'
{"version":1,"duration":6.5,"lines":[
 {"text":"ক্ষ ন্দ্র স্ত্র","start":0.12,"end":2.0},
 {"text":"one two three four","start":2.5,"end":4.5},
 {"text":"last","start":5.0,"end":6.0,"caption":"LAST"}]}
EOF
}

test_captions_render_timing() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; FAKE_PAGES="$HOME/pages"; export CHROME FAKE_PAGES
  parts_file "$HOME/p.json"
  python3 "$CAP" render --parts "$HOME/p.json" --out-dir "$HOME/cap" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  for f in cap00.png cap01.png cap02.png blank.png captions.json concat.txt overlay.filter overlay.args; do assert_file "$HOME/cap/$f"; done
  python3 - "$HOME/cap" "$HOME/pages" <<'EOF' || exit 1
import json, sys
d = sys.argv[1]
pages = sys.argv[2]
c = json.load(open(d + "/captions.json", encoding="utf-8"))["captions"]
assert [(x["start"], x["end"]) for x in c] == [(0.12, 2.0), (2.5, 4.5), (5.0, 6.0)], c
assert c[2]["text"] == "LAST"
assert c[0]["text"] == "ক্ষ ন্দ্র স্ত্র"
# the page Chrome was given carries the text, full width, transparent
html = open(pages + "/cap00.html.txt", encoding="utf-8").read()
assert "ক্ষ ন্দ্র স্ত্র" in html and "background:transparent" in html and "text-wrap" not in html and "<br" not in html
# concat list: blank for the first 0.12 s, then caption, gaps are blank
rows = open(d + "/concat.txt").read().splitlines()
assert rows[-1] == "file blank.png"
assert rows[0] == "ffconcat version 1.0" and rows[1] == "file blank.png" and rows[2] == "duration 0.120"
assert "file cap01.png" in rows and "file cap02.png" in rows
total = sum(float(r.split()[1]) for r in rows if r.startswith("duration"))
assert abs(total - 6.5) < 0.01, total  # the trailing pause is kept
EOF
}

test_captions_max_words_split() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  echo '{"lines":[{"text":"aaaa bbbb cccc dddd","start":0,"end":4}]}' > "$HOME/p.json"
  python3 "$CAP" render --parts "$HOME/p.json" --out-dir "$HOME/cap" --max-words 2 --lead 1 >/dev/null 2>&1 || exit 1
  python3 - "$HOME/cap" <<'EOF' || exit 1
import json, sys
c = json.load(open(sys.argv[1] + "/captions.json"))["captions"]
assert [(x["text"], x["start"], x["end"]) for x in c] == [("aaaa bbbb", 1.0, 3.0), ("cccc dddd", 3.0, 5.0)], c
EOF
}

test_captions_overlay_filter_runs() {
  mk_home; need_py || return 0; need_ff || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  parts_file "$HOME/p.json"
  python3 "$CAP" render --parts "$HOME/p.json" --out-dir "$HOME/cap" --y 10 >/dev/null 2>&1 || exit 1
  grep -q "enable='gte(t,0.120)\\*lt(t,2.000)'" "$HOME/cap/overlay.filter" || { echo "  filter timing"; exit 1; }
  grep -q '\[vout\]' "$HOME/cap/overlay.filter" || { echo "  no vout"; exit 1; }
  set -- $(sed 's/^/ /' "$HOME/cap/overlay.args" | tr '\n' ' ')
  ffmpeg -v error -y -f lavfi -i "color=c=black:s=1080x1920:d=7:r=10" "$@" -filter_complex "$(cat "$HOME/cap/overlay.filter")" \
    -map '[vout]' -t 7 "$HOME/out.mp4" || { echo "  ffmpeg overlay failed"; exit 1; }
  assert_eq "$(ffprobe -v error -select_streams v -show_entries stream=width,height -of csv=p=0 "$HOME/out.mp4")" "1080,1920" size
  # the ffconcat list is readable by ffmpeg too
  ffmpeg -v error -y -f concat -safe 0 -i "$HOME/cap/concat.txt" -t 1 "$HOME/track.mp4" || { echo "  concat unreadable"; exit 1; }
}

test_captions_chrome_missing() {
  mk_home; need_py || return 0
  parts_file "$HOME/p.json"
  CHROME="$HOME/nope/chrome" python3 "$CAP" render --parts "$HOME/p.json" --out-dir "$HOME/cap" > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 4 rc
  grep -q 'CHROME' "$HOME/o.txt" || { echo "  no hint"; cat "$HOME/o.txt"; exit 1; }
  ! grep -q 'Traceback' "$HOME/o.txt" || { echo "  traceback"; exit 1; }
}

test_captions_bad_parts() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  echo '{"lines":[{"text":"x"}]}' > "$HOME/p.json"
  python3 "$CAP" render --parts "$HOME/p.json" --out-dir "$HOME/cap" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 2 rc
}

test_captions_transcribe_not_installed() {
  mk_home; need_py || return 0
  # the interpreter itself, not a shim that needs PATH to find it
  py=$(python3 -c 'import sys; print(sys.executable)'); : > "$HOME/v.mp4"
  PATH=/nonexistent "$py" "$CAP" transcribe --video "$HOME/v.mp4" --out-dir "$HOME/t" > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 4 rc
  grep -q 'brew install whisper-cpp' "$HOME/o.txt" || { echo "  no install hint"; cat "$HOME/o.txt"; exit 1; }
}

test_captions_transcribe_fake_whisper() {
  mk_home; need_py || return 0; need_ff || return 0
  mkdir -p "$HOME/bin"
  cat > "$HOME/bin/whisper-cli" <<'EOF'
#!/bin/sh
while [ $# -gt 0 ]; do case "$1" in -of) p="$2";; -m) m="$2";; -l) l="$2";; esac; shift; done
[ -f "$m" ] || exit 9
echo "lang=$l" > "$FAKE_ARGS"
cat > "$p.json" <<J
{"transcription":[{"offsets":{"from":0,"to":1500},"text":" Hello there."},{"offsets":{"from":1500,"to":3000},"text":"  "},{"offsets":{"from":3000,"to":4200},"text":" Second line."}]}
J
printf '1\n00:00:00,000 --> 00:00:01,500\nHello there.\n' > "$p.srt"
EOF
  chmod +x "$HOME/bin/whisper-cli"; : > "$HOME/model.bin"
  ffmpeg -v error -y -f lavfi -i "sine=frequency=300:duration=2" "$HOME/in.wav"
  FAKE_ARGS="$HOME/t.args" WHISPER_CPP="$HOME/bin/whisper-cli" WHISPER_MODEL="$HOME/model.bin" python3 "$CAP" transcribe --video "$HOME/in.wav" --out-dir "$HOME/t" --lang bn > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  assert_file "$HOME/t/whisper.srt"; assert_eq "$(cat "$HOME/t.args")" "lang=bn" lang
  python3 - "$HOME/t/transcript.json" <<'EOF' || exit 1
import json, sys
t = json.load(open(sys.argv[1]))
assert [(l["text"], l["start"], l["end"]) for l in t["lines"]] == [("Hello there.", 0.0, 1.5), ("Second line.", 3.0, 4.2)], t
EOF
  # a transcript is valid input for render
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome" python3 "$CAP" render --parts "$HOME/t/transcript.json" --out-dir "$HOME/cap" >/dev/null 2>&1 || { echo "  render from transcript failed"; exit 1; }
  # a missing model is a clean exit 4
  WHISPER_CPP="$HOME/bin/whisper-cli" WHISPER_MODEL="$HOME/nope.bin" python3 "$CAP" transcribe --video "$HOME/in.wav" --out-dir "$HOME/t2" >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 4 "model missing"
}

# Real Chrome, when one is installed: one frame, 1080 wide, transparent.
test_captions_real_chrome_frame() {
  mk_home; need_py || return 0; need_ff || return 0
  python3 "$CAP" render --out-dir "$HOME/cap" --test-text "ক্ষ ন্দ্র স্ত্র" > "$HOME/o.txt" 2>&1; rc=$?
  [ $rc != 4 ] || { echo "skip: no Chrome installed"; return 0; }
  [ $rc != 124 ] || { echo "skip: $(cat "$HOME/o.txt")"; return 0; }
  [ $rc = 0 ] || { cat "$HOME/o.txt"; exit 1; }
  assert_eq "$(ffprobe -v error -show_entries stream=width,pix_fmt -of csv=p=0 "$HOME/cap/cap00.png")" "1080,rgba" png
}

test_captions_style_values_checked() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  python3 "$CAP" render --out-dir "$HOME/cap" --test-text x --color 'red;}</style><script>x</script>' >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 2 "style injection"
}

test_captions_failed_render_keeps_nothing_stale() {
  mk_home; need_py || return 0
  mkdir -p "$HOME/cap" "$HOME/bin"; echo old > "$HOME/cap/cap00.png"
  printf '#!/bin/sh\nexit 1\n' > "$HOME/bin/chrome"; chmod +x "$HOME/bin/chrome"
  CHROME="$HOME/bin/chrome" python3 "$CAP" render --out-dir "$HOME/cap" --test-text x >/dev/null 2>&1; rc=$?
  assert_eq "$rc" 1 "chrome failed"
  assert_eq "$(cat "$HOME/cap/cap00.png")" old "old file untouched, no success reported"
}

test_captions_transcribe_keeps_existing_wav() {
  mk_home; need_py || return 0; need_ff || return 0
  mkdir -p "$HOME/bin" "$HOME/t"; echo precious > "$HOME/t/audio16k.wav"
  cat > "$HOME/bin/whisper-cli" <<'EOF'
#!/bin/sh
while [ $# -gt 0 ]; do case "$1" in -of) p="$2";; esac; shift; done
echo '{"transcription":[]}' > "$p.json"
EOF
  chmod +x "$HOME/bin/whisper-cli"; : > "$HOME/model.bin"
  ffmpeg -v error -y -f lavfi -i "sine=frequency=300:duration=1" "$HOME/in.wav"
  WHISPER_CPP="$HOME/bin/whisper-cli" WHISPER_MODEL="$HOME/model.bin" python3 "$CAP" transcribe --video "$HOME/in.wav" --out-dir "$HOME/t" >/dev/null 2>&1 || exit 1
  assert_eq "$(cat "$HOME/t/audio16k.wav")" precious "scratch audio is private"
}

test_captions_bad_line_type() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  echo '{"lines":["just text"]}' > "$HOME/p.json"
  python3 "$CAP" render --parts "$HOME/p.json" --out-dir "$HOME/cap" >/dev/null 2>&1; assert_eq "$?" 2 "scalar line"
}

# ---- phrases from aligned words, brand style, project mode ----

words_file() {  # Bengali words with conjuncts, two lines of the script
  cat > "$1" <<'EOF'
{"version":1,"language":"bn-IN","aligned":true,"words":[
 {"text":"তিরিশ","start":0.12,"end":0.5,"line_id":"l01"},
 {"text":"সেকেন্ডে","start":0.5,"end":1.0,"line_id":"l01"},
 {"text":"চা","start":1.05,"end":1.2,"line_id":"l01"},
 {"text":"হয়","start":1.2,"end":1.4,"line_id":"l01"},
 {"text":"না।","start":1.4,"end":1.8,"line_id":"l01"},
 {"text":"ক্ষমা","start":2.5,"end":2.9,"line_id":"l02"},
 {"text":"স্ত্রী","start":2.9,"end":3.3,"line_id":"l02"},
 {"text":"ইন্দ্র","start":3.3,"end":3.7,"line_id":"l02"},
 {"text":"লাগে","start":3.7,"end":4.0,"line_id":"l02"}]}
EOF
}

test_captions_clusters_keep_conjuncts() {
  mk_home; need_py || return 0
  python3 - "$REPO/studio/captions/scripts" <<'EOF' || exit 1
import sys
sys.path.insert(0, sys.argv[1])
import captions as c
for word, n in [("ক্ষ", 1), ("স্ত্র", 1), ("ন্দ্র", 1), ("क्ष", 1), ("श्र", 1), ("हिन्दी", 2), ("চা", 1), ("না।", 2)]:
    got = c.clusters(word)
    assert len(got) == n, (word, got)
    assert "".join(got) == word
lines = c.break_lines("এক দুই তিন চার পাঁচ ছয়".split(), 12, 2)
w = [c.width(l) for l in lines]
assert len(lines) == 2 and w[0] <= w[1] and max(w) <= 12, (lines, w)  # bottom heavy
lines = c.break_lines("क्षमा ज्ञान श्रम हिन्दी स्त्री".split(), 10, 2)
assert " ".join(" ".join(l) for l in lines) == "क्षमा ज्ञान श्रम हिन्दी स्त्री", lines  # whole words, Hindi kept
w = [c.width(l) for l in lines]
assert w[0] <= w[1] and max(w) <= 10, (lines, w)
assert c.break_lines(["অনেকগুলোশব্দএকসাথে"], 5, 2) is None  # one over-long word is never cut
EOF
}

test_captions_words_phrases_and_look() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; FAKE_PAGES="$HOME/pages"; export CHROME FAKE_PAGES
  words_file "$HOME/w.json"
  echo '{"version":1,"duration":4.5,"lines":[{"text":"x","start":0.12,"end":1.8},{"text":"y","start":2.5,"end":4.0}]}' > "$HOME/p.json"
  python3 "$CAP" render --parts "$HOME/p.json" --words "$HOME/w.json" --look "$REPO/tests/fixtures/reel/look.json" \
    --max-chars 12 --out-dir "$HOME/cap" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  grep -q '^aligned=true$' "$HOME/o.txt" && grep -q '^cps_over=' "$HOME/o.txt" || { cat "$HOME/o.txt"; exit 1; }
  python3 - "$HOME/cap" "$HOME/w.json" "$HOME/pages" "$REPO/studio/captions/scripts" <<'EOF' || exit 1
import json, sys
sys.path.insert(0, sys.argv[4])
import captions as c
doc = json.load(open(sys.argv[1] + "/captions.json", encoding="utf-8"))
words = json.load(open(sys.argv[2], encoding="utf-8"))["words"]
ph = doc["phrases"]
assert doc["source"] == "words" and doc["y"] == 1380 and doc["aligned"] is True
# round trip: the phrases hold every word, in order, unchanged
assert " ".join(p["text"] for p in ph) == " ".join(w["text"] for w in words), ph
# a sentence end closes a caption, and a caption never crosses a script line
assert ph[0]["text"].endswith("না।") and ph[1]["text"].startswith("ক্ষমা"), ph
for p in ph:
    assert " ".join(p["lines"]) == p["text"]  # lines are whole words
    assert len(p["lines"]) <= 2
    widths = [len(c.clusters(l)) for l in p["lines"]]
    assert all(x <= 12 for x in widths) or len(p["text"].split()) == 1, widths
    if len(widths) == 2:
        assert widths[0] <= widths[1], ("bottom heavy", p)
# times come from the words: first word start, a gap before the next caption, at least the minimum time
assert ph[0]["start"] == 0.12 and ph[1]["start"] == 2.5
assert 1.8 <= ph[0]["end"] <= 2.5 - 0.08 + 1e-9, ph[0]
assert ph[-1]["end"] <= 4.5
for p in ph:
    assert p["end"] - p["start"] >= 0.8 - 1e-9, p
html = open(sys.argv[3] + "/cap00.html.txt", encoding="utf-8").read()
assert "'Hind Siliguri'" in html and "color:#F3EDE2" in html and "#1E1E1C" in html and "padding:0 60px" in html, html
assert '<span class="l">' in html and "সেকেন্ডে" in html
EOF
  # the box height follows the look's size and line count
  assert_eq "$(python3 -c "import json;print(json.load(open('$HOME/cap/captions.json'))['height'])")" 220 height
}

test_captions_word_highlight() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; FAKE_PAGES="$HOME/pages"; export CHROME FAKE_PAGES
  words_file "$HOME/w.json"
  python3 "$CAP" render --words "$HOME/w.json" --look "$REPO/tests/fixtures/reel/look.json" --highlight \
    --out-dir "$HOME/cap" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  python3 - "$HOME/cap" "$HOME/pages" <<'EOF' || exit 1
import json, sys
doc = json.load(open(sys.argv[1] + "/captions.json", encoding="utf-8"))
caps = doc["captions"]
assert len(caps) == 9 and doc["highlight"] is True, len(caps)
for a, b in zip(caps, caps[1:]):
    assert a["end"] <= b["start"] + 1e-9, (a, b)  # one word state at a time
assert caps[1]["start"] == 0.5 and caps[1]["word"] == 1
html = open(sys.argv[2] + "/cap01.html.txt", encoding="utf-8").read()
assert '<span class="on">সেকেন্ডে</span>' in html and ".on{color:#C8553D}" in html, html
EOF
}

test_captions_project_mode() {
  mk_home; need_py || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  mkdir -p "$HOME/p/voice"; cp "$REPO"/tests/fixtures/reel/*.json "$HOME/p/"
  words_file "$HOME/p/voice/words.json"
  echo '{"version":1,"voice":"voice.wav","duration":4.5,"lines":[{"id":"l01","text":"তিরিশ সেকেন্ডে চা হয় না।","start":0.12,"end":1.8},{"id":"l02","text":"ক্ষমা স্ত্রী ইন্দ্র লাগে","start":2.5,"end":4.0}]}' > "$HOME/p/voice/parts.json"
  python3 "$CAP" render --project "$HOME/p" > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  assert_file "$HOME/p/captions/captions.json"; assert_file "$HOME/p/captions/overlay.filter"
  grep -q '^phrases=' "$HOME/o.txt" || { echo "  words not used"; exit 1; }
  python3 "$CAP" render --project "$HOME/p" > "$HOME/o.txt" 2>&1; assert_eq "$?" 3 "no overwrite"
  python3 "$CAP" render --project "$HOME/p" --redo > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  assert_file "$HOME/p/captions.prev-1/captions.json"; assert_file "$HOME/p/captions/captions.json"
  # without words.json the line captions are drawn, in the look's style
  rm "$HOME/p/voice/words.json"
  python3 "$CAP" render --project "$HOME/p" --redo > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  ! grep -q '^phrases=' "$HOME/o.txt" || { echo "  phrases without words"; exit 1; }
  assert_eq "$(python3 -c "import json;print(len(json.load(open('$HOME/p/captions/captions.json'))['captions']))")" 2 "line captions"
}
