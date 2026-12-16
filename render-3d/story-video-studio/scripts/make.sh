#!/usr/bin/env bash
# make.sh PART_DIR [OUT_DIR]
# One run of the engine on PART_DIR (for example myvideo/part1), which holds lines.json, film.html and sfx.json.
# The folder above it is the project: first use writes its engine/ from story_video_prompt.md and downloads three.js.
# Then: voice -> sound mix -> frames -> encode. Writes PART_DIR/<name>.mp4 (phone copy) and <name>_master.mp4,
# and copies the phone copy to OUT_DIR/video.mp4 when OUT_DIR is given.
# TAIL is the end card length in seconds after the last voice line (default 3.5); it must match film.html.
# Needs python3 with playwright soundfile faster-whisper numpy pillow imageio-ffmpeg (and kokoro-onnx for the
# default voice), plus Chromium: python3 -m playwright install chromium
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PART_DIR="$(cd "${1:?usage: make.sh PART_DIR [OUT_DIR]}" && pwd)"
PROJECT="$(dirname "$PART_DIR")"
PART="$(basename "$PART_DIR")"
PY="${PYTHON:-python3}"
OUT=""; [ -z "${2:-}" ] || OUT="$(mkdir -p "$2" && cd "$2" && pwd)"
[ -f "$PROJECT/engine/stage.js" ] || "$PY" "$HERE/extract_engine.py" "$PROJECT"
"$PY" "$PROJECT/engine/fetch_vendor.py"
cd "$PROJECT"
"$PY" engine/voice.py "$PART"
TOTAL="$("$PY" -c "
import json, re, sys
t = open(sys.argv[1] + '/timing.js').read().strip()
print(round(json.loads(re.sub(r'^\s*window\.TIMING\s*=\s*|;\s*\$', '', t))['voice_end'] + float(sys.argv[2]), 3))
" "$PART" "${TAIL:-3.5}")"
"$PY" engine/sound.py "$PART" "$TOTAL"
"$PY" engine/render.py "$PART/film.html" "$PART/frames"
"$PY" engine/encode.py "$PART"
if [ -n "$OUT" ]; then cp "$PART/$PART.mp4" "$OUT/video.mp4"; fi
echo "DONE $PROJECT/$PART/$PART.mp4"
