#!/bin/sh
# Make one reel from <work folder>/story.json: voice, frames, sound, files, checks. Run setup.sh first.
#   sh scripts/make.sh <work folder> <output folder>
set -e
W="${1:?usage: sh scripts/make.sh <work folder> <output folder>}"
OUT="${2:?usage: sh scripts/make.sh <work folder> <output folder>}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
cd "$W"
.venv/bin/python kit/voice.py
node kit/render.js final --workers 3
.venv/bin/python kit/sound.py
.venv/bin/python kit/finish.py
cp out/*.mp4 out/*_cover.jpg "$OUT"/
.venv/bin/python kit/check.py
