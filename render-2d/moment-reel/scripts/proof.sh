#!/bin/sh
# Proof render: the Hand of God example, end to end, with the free local voice.
# PY = the venv python that setup.py prints. KIT_OUT = where to work (default ./out).
set -e
PY=${PY:-python3}
K=$(cd "$(dirname "$0")/.." && pwd)
W="${KIT_OUT:-out}/hand_of_god"
rm -rf "$W" && mkdir -p "$W" && cp -R "$K/examples/hand_of_god/." "$W"
cd "$W"
"$PY" "$K/scripts/check_script.py" --project .
"$PY" "$K/scripts/narrate.py" --project .
"$PY" "$K/scripts/plan.py" --project .
"$PY" "$K/renderers/cartoon/render.py" frames --project . --workers "${WORKERS:-4}"
"$PY" "$K/scripts/sound.py" --project .
"$PY" "$K/scripts/encode.py" --project .
