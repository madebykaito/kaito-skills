#!/bin/sh
# Draft proof: the shipped smoke example (two people, one 4.6 s scene) at half size with the Kokoro voice. Writes $KIT_OUT/proof.mp4.
set -e
: "${KIT_OUT:?set KIT_OUT to an output folder}"
python3 kit/setup.py >/dev/null
PY=$(python3 -c "import json;print(json.load(open('kit/env.json'))['python'])")
BLENDER=$(python3 -c "import json;print(json.load(open('kit/env.json'))['blender'])")
S="$KIT_OUT/story"
rm -rf "$S" && mkdir -p "$KIT_OUT" && cp -R examples/smoke "$S"
"$PY" kit/chars.py "$S"
"$PY" kit/voice.py "$S"
"$BLENDER" -b --factory-startup --python kit/render.py -- "$S" --preview
"$PY" kit/finish.py "$S" --out "$KIT_OUT/proof.mp4"
