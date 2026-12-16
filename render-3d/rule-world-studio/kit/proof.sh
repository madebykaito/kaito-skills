#!/bin/sh
# Draft proof: render the first second of the shipped example (half size, 8 samples) and write $KIT_OUT/proof.mp4.
# words.json ships with the example, so no voice model is needed; the picture has captions and no audio.
set -e
: "${KIT_OUT:?set KIT_OUT to an output folder}"
python3 kit/setup.py >/dev/null
S="$KIT_OUT/story"
rm -rf "$S" && mkdir -p "$KIT_OUT" && cp -R examples/sound_town "$S"
ln -s "$PWD/kit" "$S/kit"   # scene.py looks for the kit next to itself
python3 kit/render.py "$S" --preview --start 1 --end 30
python3 kit/finish.py "$S" --out "$KIT_OUT/proof.mp4"
