#!/bin/sh
. "$(dirname "$0")/lib.sh"
test_preflight_rejects_96k() {
  mk_home
  command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo 'skip: ffmpeg missing'; return; }
  ffmpeg -v error -f lavfi -i color=s=1080x1920:r=25:d=3 -f lavfi -i sine=sample_rate=96000:duration=3 -c:v libx264 -profile:v high -pix_fmt yuv420p -c:a aac -ac 2 -ar 96000 -movflags +faststart -shortest "$HOME/bad.mp4"
  assert_file "$REPO/studio/reel-assemble/scripts/media-spec.py"
  if python3 "$REPO/studio/reel-assemble/scripts/media-spec.py" check "$HOME/bad.mp4" --target ig-reels 2>"$HOME/error"; then echo 'accepted 96 kHz'; return 1; fi
  grep '48 kHz' "$HOME/error" >/dev/null
}
test_assemble_fixture() {
  mk_home
  command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo 'skip: ffmpeg missing'; return; }
  ffmpeg -v error -f lavfi -i testsrc2=s=180x320:r=25:d=4 -c:v libx264 "$HOME/shot.mp4"
  ffmpeg -v error -f lavfi -i sine=frequency=440:duration=4 -ar 48000 "$HOME/voice.wav"
  ffmpeg -v error -f lavfi -i sine=frequency=220:duration=4 "$HOME/bed.wav"
  printf '{"voice":"voice.wav","duration":4,"lines":[]}' > "$HOME/parts.json"
  printf '{"y":1380,"captions":[]}' > "$HOME/captions.json"
  python3 "$REPO/studio/reel-assemble/scripts/reel-assemble.py" --shots "$HOME/shot.mp4" --parts "$HOME/parts.json" --captions "$HOME/captions.json" --bed "$HOME/bed.wav" --out "$HOME/out.mp4" || return 1
  python3 "$REPO/studio/reel-assemble/scripts/media-spec.py" check "$HOME/out.mp4" --target ig-reels
}

test_manifest_media_must_be_local_regular_files() {
  mk_home
  mkdir -p "$HOME/job/not-a-file"
  : > "$HOME/job/voice.wav"
  cat > "$HOME/fake-ffmpeg" <<'SH'
#!/bin/sh
: > "$HOME/ffmpeg-ran"
SH
  chmod +x "$HOME/fake-ffmpeg"
  export FFMPEG_BIN="$HOME/fake-ffmpeg"
  assemble() {
    python3 "$REPO/studio/reel-assemble/scripts/reel-assemble.py" --shots shot.mp4 --parts "$HOME/job/parts.json" \
      --captions "$HOME/job/captions.json" --bed bed.wav --out "$HOME/out.mp4" > "$HOME/stdout" 2> "$HOME/error"
  }
  printf '{"y":1380,"captions":[]}' > "$HOME/job/captions.json"
  for voice in "$HOME/job/voice.wav" '../missing.wav' 'not-a-file'; do
    printf '{"voice":"%s","duration":4}' "$voice" > "$HOME/job/parts.json"
    assemble; rc=$?
    assert_eq "$rc" 1 voice
    grep -q 'manifest media must be a relative regular file inside its directory' "$HOME/error" || exit 1
    assert_no "$HOME/ffmpeg-ran"
  done
  printf '{"voice":"voice.wav","duration":4}' > "$HOME/job/parts.json"
  printf '{"y":1380,"captions":[{"start":0,"end":1,"file":"not-a-file"}]}' > "$HOME/job/captions.json"
  assemble; rc=$?
  assert_eq "$rc" 1 caption
  grep -q 'manifest media must be a relative regular file inside its directory' "$HOME/error" || exit 1
  assert_no "$HOME/ffmpeg-ran"
  if ! skip_on_win "symlinks"; then
    : > "$HOME/placeholder.png"
    ln -s "$HOME/placeholder.png" "$HOME/job/caption.png" || exit 1
    printf '{"y":1380,"captions":[{"start":0,"end":1,"file":"caption.png"}]}' > "$HOME/job/captions.json"
    assemble; rc=$?
    assert_eq "$rc" 1 caption-symlink
    grep -q 'manifest media must be a relative regular file inside its directory' "$HOME/error" || exit 1
    assert_no "$HOME/ffmpeg-ran"
    rm "$HOME/job/caption.png"
  fi
  : > "$HOME/job/caption.png"
  printf '{"y":1380,"captions":[{"start":0,"end":1,"file":"caption.png"}]}' > "$HOME/job/captions.json"
  assemble || exit 1
  assert_file "$HOME/ffmpeg-ran"
}

# ---- project mode ----

need_ff() { command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo 'skip: ffmpeg missing'; return 1; }; }
RA="$REPO/studio/reel-assemble/scripts/reel-assemble.py"

# fake_chrome <path>: a 1x1 PNG where --screenshot= says
fake_chrome() {
  mkdir -p "$(dirname "$1")"
  cat > "$1" <<'EOF'
#!/usr/bin/env python3
import base64, sys
png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
open([a.split("=", 1)[1] for a in sys.argv if a.startswith("--screenshot=")][0], "wb").write(png)
EOF
  chmod +x "$1"
}

# log_ff <dir>: FFMPEG_BIN that records every call, then runs the real ffmpeg
log_ff() {
  mkdir -p "$1"; real=$(command -v ffmpeg)
  printf '#!/bin/sh\necho "$*" >> "%s/ffmpeg.log"\nexec "%s" "$@"\n' "$1" "$real" > "$1/ffmpeg"; chmod +x "$1/ffmpeg"
  FFMPEG_BIN="$1/ffmpeg"; export FFMPEG_BIN
}

# reel_project <dir> [approve]: the fixture with a 25 fps red clip, a 30 fps green clip and a blue still,
# a voice, a bed, clip sound, an effect and one caption
reel_project() {
  d="$1"; mkdir -p "$d/takes/s01" "$d/takes/s02" "$d/takes/s03" "$d/voice" "$d/audio/sfx" "$d/captions"
  cp "$REPO"/tests/fixtures/reel/*.json "$d/"
  ffmpeg -v error -f lavfi -i color=c=red:s=180x320:r=25:d=3 -c:v libx264 -pix_fmt yuv420p "$d/takes/s01/clip-1.mp4"
  ffmpeg -v error -f lavfi -i color=c=green:s=180x320:r=30:d=2 -c:v libx264 -pix_fmt yuv420p "$d/takes/s02/clip-1.mp4"
  ffmpeg -v error -f lavfi -i color=c=blue:s=360x640 -frames:v 1 "$d/takes/s03/still-1.png"
  ffmpeg -v error -f lavfi -i "sine=frequency=440:duration=9" -ar 48000 "$d/voice/voice.wav"
  ffmpeg -v error -f lavfi -i "sine=frequency=220:duration=4" -ar 48000 "$d/audio/bed.wav"
  ffmpeg -v error -f lavfi -i "sine=frequency=880:duration=1" -ar 48000 "$d/audio/s01.wav"
  ffmpeg -v error -f lavfi -i "sine=frequency=1200:duration=0.3" -ar 48000 "$d/audio/sfx/click.wav"
  ffmpeg -v error -f lavfi -i color=c=white:s=1080x100 -frames:v 1 "$d/captions/cap00.png"
  echo '{"version":1,"y":1380,"captions":[{"index":0,"text":"x","start":0.5,"end":2.0,"file":"cap00.png"}]}' > "$d/captions/captions.json"
  python3 - "$d" "${2:-approve}" <<'EOF'
import json, sys
d, mode = sys.argv[1:3]
doc = json.load(open(d + "/shots.json", encoding="utf-8"))
s1, s2, s3 = doc["shots"]
s1["status"]["clip"] = "takes/s01/clip-1.mp4"
s2["status"]["clip"] = "takes/s02/clip-1.mp4"
s2["audio"]["sfx"] = [{"file": "audio/sfx/click.wav", "at_ms": 500}]
s3["status"]["still"] = "takes/s03/still-1.png"
s3["visual"]["type"] = "kenburns"
for s in doc["shots"]:
    s["status"]["stage"] = "approved" if mode == "approve" else "judged"
json.dump(doc, open(d + "/shots.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
EOF
}

# rgb_at <file> <seconds>: the mean colour of one frame, as "r g b"
rgb_at() {
  ffmpeg -v error -ss "$2" -i "$1" -frames:v 1 -vf scale=1:1:flags=area,format=rgb24 -f rawvideo - | od -An -tu1 | tr -s ' ' | sed 's/^ //'
}

test_reel_project_cuts_conform_and_loudness() {
  mk_home; need_ff || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME; log_ff "$HOME/bin"
  reel_project "$HOME/p"
  python3 "$RA" --project "$HOME/p" --preset veryfast > "$HOME/o.txt" 2> "$HOME/e.txt" || { cat "$HOME/e.txt"; exit 1; }
  assert_file "$HOME/p/out/final-1.mp4"; assert_file "$HOME/p/out/edl.json"
  cmp -s "$HOME/p/out/final-1.mp4" "$HOME/p/out/final.mp4" || { echo "  final.mp4 is not the newest render"; exit 1; }
  # one timeline rate: 25 and 30 fps clips come out at the shots.json 24 fps, 9 s exactly
  assert_eq "$(ffprobe -v error -select_streams v -show_entries stream=r_frame_rate,nb_frames,width,height -of csv=p=0 "$HOME/p/out/final.mp4")" "1080,1920,24/1,216" "rate and frames"
  python3 "$REPO/studio/reel-assemble/scripts/media-spec.py" check "$HOME/p/out/final.mp4" --target ig-reels || exit 1
  # cut times match shots.json (to the frame) and the right picture is on each side of a cut
  python3 - "$HOME/p" <<'EOF' || exit 1
import json, sys
d = sys.argv[1]
edl = json.load(open(d + "/out/edl.json", encoding="utf-8"))
shots = json.load(open(d + "/shots.json", encoding="utf-8"))["shots"]
assert [s["id"] for s in edl["shots"]] == ["s01", "s02", "s03"]
for e, s in zip(edl["shots"], shots):
    assert abs(e["start"] - s["start_ms"] / 1000) <= 0.5 / 24 + 1e-9, (e, s["start_ms"])
    assert abs(e["end"] - (s["start_ms"] + s["duration_ms"]) / 1000) <= 0.5 / 24 + 1e-9, e
assert [e["kind"] for e in edl["shots"]] == ["clip", "clip", "kenburns"]
assert edl["shots"][0]["source"] == "takes/s01/clip-1.mp4" and edl["shots"][0]["audio"] == ["audio/s01.wav"]
assert edl["shots"][1]["audio"] == ["audio/sfx/click.wav"]
assert edl["fps"] == 24 and edl["cuts_moved"] == 0 and edl["grade"]["grain"] == 6
assert edl["overlays"] == {"text": 2, "captions": 1}, edl["overlays"]
assert edl["loudness"]["target_lufs"] == -14.0 and edl["loudness"]["target_tp"] == -1.0
EOF
  set -- $(rgb_at "$HOME/p/out/final.mp4" 2.3); [ "$1" -gt 150 ] && [ "$2" -lt 90 ] || { echo "  2.3 s not red: $*"; exit 1; }
  set -- $(rgb_at "$HOME/p/out/final.mp4" 2.45); [ "$2" -gt 80 ] && [ "$1" -lt 90 ] || { echo "  2.45 s not green: $*"; exit 1; }
  set -- $(rgb_at "$HOME/p/out/final.mp4" 6.1); [ "$3" -gt 150 ] && [ "$1" -lt 90 ] || { echo "  6.1 s not blue: $*"; exit 1; }
  # two-pass loudness to -14 LUFS / -1 dBTP, measured and printed; 30 ms fades on clip sound; bed ducked
  grep -q 'loudnorm=I=-14.0:TP=-1.0:LRA=11:print_format=json' "$HOME/bin/ffmpeg.log" || { echo "  no measuring pass"; exit 1; }
  grep -q 'loudnorm=I=-14.0:TP=-1.0:LRA=11:measured_I=.*linear=true' "$HOME/bin/ffmpeg.log" || { echo "  no second pass"; exit 1; }
  grep -q 'afade=t=in:d=0.030' "$HOME/bin/ffmpeg.log" && grep -q 'sidechaincompress' "$HOME/bin/ffmpeg.log" || { echo "  fades or ducking"; exit 1; }
  grep -q 'ebur128=peak=true' "$HOME/bin/ffmpeg.log" || { echo "  final not measured"; exit 1; }
  lufs=$(sed -n 's/^lufs=//p' "$HOME/o.txt"); tp=$(sed -n 's/^true_peak=//p' "$HOME/o.txt")
  awk -v v="$lufs" 'BEGIN{exit !(v > -15.5 && v < -12.5)}' || { echo "  final loudness $lufs"; cat "$HOME/o.txt"; exit 1; }
  awk -v v="$tp" 'BEGIN{exit !(v <= -0.5)}' || { echo "  true peak $tp"; exit 1; }
  grep -q '^voice_lufs=' "$HOME/o.txt" || exit 1
  # captions are burned last: the caption overlay follows the text overlays and the grain
  python3 - "$HOME/bin/ffmpeg.log" <<'EOF' || exit 1
import sys
line = [l for l in open(sys.argv[1]) if "[vout]" in l][-1]
g, t, c = line.index("noise=alls=6"), line.index("[o1]"), line.index("[c0]")
assert g < t < c, "order: grade, text, captions"
EOF
}

test_reel_project_never_overwrites() {
  mk_home; need_ff || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  reel_project "$HOME/p"
  python3 "$RA" --project "$HOME/p" --preset veryfast --no-grade > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  cp "$HOME/p/out/final-1.mp4" "$HOME/first.mp4"
  python3 "$RA" --project "$HOME/p" --preset veryfast > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  grep -q "^video=.*/p/out/final-2.mp4$" "$HOME/o.txt" || { cat "$HOME/o.txt"; exit 1; }
  cmp -s "$HOME/first.mp4" "$HOME/p/out/final-1.mp4" || { echo "  first render changed"; exit 1; }
  cmp -s "$HOME/p/out/final-2.mp4" "$HOME/p/out/final.mp4" || { echo "  final.mp4 not the newest"; exit 1; }
  assert_file "$HOME/p/out/final-1.edl.json"; assert_file "$HOME/p/out/final-2.edl.json"
}

test_reel_project_refuses_unapproved() {
  mk_home; need_ff || return 0
  reel_project "$HOME/p" judged
  cat > "$HOME/ff" <<'SH'
#!/bin/sh
: > "$HOME/ffmpeg-ran"
SH
  chmod +x "$HOME/ff"
  FFMPEG_BIN="$HOME/ff" python3 "$RA" --project "$HOME/p" > "$HOME/o.txt" 2>&1; rc=$?
  assert_eq "$rc" 3 refused
  grep -q 'not approved: s01, s02, s03' "$HOME/o.txt" || { cat "$HOME/o.txt"; exit 1; }
  assert_no "$HOME/ffmpeg-ran"; assert_no "$HOME/p/out/final.mp4"
  # a draft cut is allowed when asked for
  unset FFMPEG_BIN; fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME
  python3 "$RA" --project "$HOME/p" --allow-unapproved --preset veryfast --no-grade > "$HOME/o.txt" 2>&1 || { cat "$HOME/o.txt"; exit 1; }
  assert_file "$HOME/p/out/final.mp4"
}

test_reel_project_transitions_guard_and_match() {
  mk_home; need_ff || return 0
  fake_chrome "$HOME/bin/chrome"; CHROME="$HOME/bin/chrome"; export CHROME; log_ff "$HOME/bin"
  reel_project "$HOME/p"
  ffmpeg -v error -f lavfi -i color=c=0x808070:s=64x64 -frames:v 1 "$HOME/p/sheets-ref.png"
  # a word spoken across the s03 cut at 6.0 s, a dissolve into s02 and a dip to black into s03
  echo '{"version":1,"language":"bn-IN","aligned":true,"words":[{"text":"লিংক","start":5.9,"end":6.1,"line_id":"l03"}]}' > "$HOME/p/voice/words.json"
  python3 - "$HOME/p" <<'EOF'
import json, sys
d = sys.argv[1]
doc = json.load(open(d + "/shots.json", encoding="utf-8"))
doc["shots"][1]["transition_in"] = "dissolve"
doc["shots"][2]["transition_in"] = "fade"
json.dump(doc, open(d + "/shots.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
look = json.load(open(d + "/look.json", encoding="utf-8"))
look["grade"]["reference_still"] = "sheets-ref.png"
json.dump(look, open(d + "/look.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
EOF
  python3 "$RA" --project "$HOME/p" --preset veryfast > "$HOME/o.txt" 2> "$HOME/e.txt" || { cat "$HOME/e.txt"; exit 1; }
  assert_eq "$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 "$HOME/p/out/final.mp4")" 216 "length kept"
  grep -q 'xfade=transition=fade:duration=0.4167:offset=2.4167' "$HOME/bin/ffmpeg.log" || { echo "  dissolve"; exit 1; }
  grep -q 'fade=t=out:st=' "$HOME/bin/ffmpeg.log" && grep -q 'fade=t=in:st=0' "$HOME/bin/ffmpeg.log" || { echo "  dip"; exit 1; }
  grep -q 'colorchannelmixer=rr=' "$HOME/bin/ffmpeg.log" || { echo "  no colour match"; exit 1; }
  grep -q '^cuts_moved=1$' "$HOME/o.txt" || { echo "  word guard"; cat "$HOME/o.txt"; exit 1; }
  python3 - "$HOME/p" <<'EOF' || exit 1
import json, sys
edl = json.load(open(sys.argv[1] + "/out/edl.json", encoding="utf-8"))
cut = edl["shots"][2]["start"]
assert not (5.9 - 0.03 < cut < 6.1 + 0.03) and abs(cut - 6.0) <= 0.2, cut
assert edl["shots"][2]["planned_start"] == 6.0
assert set(edl["grade"]["match"]) == {"s01", "s02", "s03"}, edl["grade"]
assert edl["shots"][0]["out"] > edl["shots"][0]["end"] - edl["shots"][0]["start"], "dissolve tail"
EOF
}
