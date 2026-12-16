#!/bin/sh
# Proof render: the first three lines of examples/smile (6 drawings, about 12 s) through the real pipeline.
# Needs setup.py done once. Writes $KIT_OUT/story/out/smile_proof_9x16.mp4.
set -e
cd "$(dirname "$0")/.."
: "${KIT_OUT:?set KIT_OUT to the output folder}"
PY="${DARK_STORY_HOME:-$HOME/.cache/dark-story-reels}/venv/bin/python"
S="$KIT_OUT/story"
mkdir -p "$S/drawings"
cp examples/smile/scenes.js "$S/scenes.js"
"$PY" -c "
import json, sys
d = json.load(open('examples/smile/story.json'))
d['lines'] = d['lines'][:3]
d['slug'] = 'smile_proof'
json.dump(d, open(sys.argv[1] + '/story.json', 'w'), indent=1, ensure_ascii=False)" "$S"
DS="$PY scripts/dark_story.py"
$DS draw "$S" --only d01,d02,d03,d04,d05,d06
for step in prep voice plan music render encode; do $DS $step "$S"; done
