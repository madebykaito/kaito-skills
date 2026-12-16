#!/usr/bin/env bash
# make.sh WORK [draft|full] [STORY]
# STORY is optional: a folder with your own copy of the sim files (main.js and the rest of scripts/sim/). Its files
# replace the kit's in WORK, so the gameplay beats come from your copy.
# One run of the whole pipeline: sim -> textures -> scene -> audio -> frames -> HUD and encode. Writes WORK/ad.mp4.
#   draft: 270x480 at 2 samples (about 15 minutes on an Apple-silicon Mac)
#   full:  540x960 at 4 samples, then post.py upscales to 1080x1920
# Needs: blender (or BLENDER=/path), python3 (or PYTHON=/path) with numpy scipy pillow opencv-python playwright,
#        Playwright Chromium (python3 -m playwright install chromium), node and npm, ffmpeg.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mkdir -p "${1:?usage: make.sh WORK [draft|full] [STORY]}" && cd "$1" && pwd)"
STORY=""; [ -z "${3:-}" ] || STORY="$(cd "$3" && pwd)"
MODE="${2:-draft}"
PY="${PYTHON:-python3}"
BLENDER="${BLENDER:-blender}"
case "$MODE" in
  draft) SPP=2; RES=270x480 ;;
  full) SPP=4; RES=540x960 ;;
  *) echo "mode must be draft or full" >&2; exit 2 ;;
esac
export FGA_WORK="$WORK" FGA_FONTS="$HERE/../assets/fonts"
cp "$HERE"/blender/*.py "$HERE"/sim/* "$WORK"/
[ -z "$STORY" ] || cp -R "$STORY"/. "$WORK"/
cd "$WORK"
[ -d node_modules/three ] || { [ -f package.json ] || npm init -y >/dev/null; npm i three >/dev/null; }
"$PY" -m http.server 8765 >http.log 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null || true' EXIT
sleep 1
"$PY" export_state.py
"$PY" gen_tex.py
"$BLENDER" -b --factory-startup -P scene_build.py
"$PY" audio.py
"$BLENDER" -b --factory-startup -P frame.py -- 0 810 "$WORK/frames" "$SPP" "$RES"
"$PY" post.py render "$WORK/ad.mp4"
echo "DONE $WORK/ad.mp4"
