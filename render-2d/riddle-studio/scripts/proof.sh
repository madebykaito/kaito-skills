#!/bin/sh
# Proof render: the moon_gem example, end to end, with the free local voice.
# PY = the venv python that setup.py prints. KIT_OUT = where to work (default ./out).
set -e
PY=${PY:-python3}
K=$(cd "$(dirname "$0")/.." && pwd)
W="${KIT_OUT:-out}/moon_gem"
rm -rf "$W" && mkdir -p "$W" && cp -R "$K/examples/moon_gem/." "$W"
cd "$W"
"$PY" "$K/scripts/prove.py" --project .
"$PY" "$K/scripts/check_script.py" --project .
"$PY" "$K/scripts/narrate.py" --project .
"$PY" "$K/scripts/plan.py" --project .
"$PY" "$K/renderer/render.py" frames --project . --workers "${WORKERS:-4}"
"$PY" "$K/scripts/sound.py" --project .
"$PY" "$K/scripts/encode.py" --project .
