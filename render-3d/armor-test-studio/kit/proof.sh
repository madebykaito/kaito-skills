#!/bin/sh
# Draft proof: render the first second of the shipped example (half size, 8 samples) and write $KIT_OUT/proof.mp4.
set -e
: "${KIT_OUT:?set KIT_OUT to an output folder}"
python3 kit/setup.py
S="$KIT_OUT/story"
rm -rf "$S" && mkdir -p "$KIT_OUT" && cp -R examples/pink_studio_armor "$S"
python3 kit/render.py "$S" --scene examples/pink_studio_armor/scene.py --preview --start 1 --end 30
python3 kit/finish.py "$S" --out "$KIT_OUT/proof.mp4"
