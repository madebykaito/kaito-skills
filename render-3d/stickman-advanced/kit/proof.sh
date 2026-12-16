#!/bin/sh
# Draft proof: the shipped example "The Shoemaker Who Robbed a Town Hall", first second only (half size, art look).
# It runs in a copy under $KIT_OUT because the kit writes kit/env.json and drawn hands into kit/art_v3b/. Writes $KIT_OUT/proof.mp4.
# Needs the setup step done once: python3 kit/setup.py, python3 kit/assets.py fetch, python3 kit/assets.py kenney.
set -e
: "${KIT_OUT:?set KIT_OUT to an output folder}"
W="$KIT_OUT/work"
rm -rf "$W" && mkdir -p "$W"
cp -R kit examples "$W/"
rm -f "$W/kit/env.json"
cd "$W"
cp -R examples/shoemaker story
python3 kit/setup.py >/dev/null
PY=$(python3 -c "import json;print(json.load(open('kit/env.json'))['python'])")
BLENDER=$(python3 -c "import json;print(json.load(open('kit/env.json'))['blender'])")
"$PY" kit/chars.py story
"$PY" kit/chars_art2.py story
"$PY" kit/voice.py story
"$BLENDER" -b --factory-startup --python kit/render.py -- story --v3b --preview --frames 1-30
"$PY" kit/finish.py story --no-dissolves --out "$KIT_OUT/proof.mp4"
