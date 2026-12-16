#!/bin/sh
# Draft proof: the shipped smoke example (a hole in the yard fills with a hose, 4.6 s) at half size with the Kokoro voice.
# Writes $KIT_OUT/proof.mp4.
set -e
: "${KIT_OUT:?set KIT_OUT to an output folder}"
export WHATIF_ROOT="${WHATIF_ROOT:-$HOME/.cache/whatif-3d-studio}"
sh kit/setup.sh >/dev/null
PY="$WHATIF_ROOT/venv/bin/python"
BLENDER=$("$PY" kit/blender_path.py)
S="$KIT_OUT/story"
rm -rf "$S" && mkdir -p "$KIT_OUT" && cp -R examples/smoke "$S"
"$PY" kit/voice.py "$S"
"$BLENDER" -b --factory-startup --python kit/build.py -- "$S" --preview
"$PY" kit/sound.py "$S"
FRAMES="$S/preview_frames" "$PY" kit/finish.py "$S"
cp "$S/final.mp4" "$KIT_OUT/proof.mp4"
