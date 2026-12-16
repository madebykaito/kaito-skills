#!/bin/sh
# One-time setup (Mac / Linux). Everything goes under $WHATIF_ROOT (default ~/.cache/whatif-3d-studio), not into this folder:
# a Python venv, the Poly Haven assets and Kokoro model (about 570 MB). Blender 4.2+ must be installed (Linux can let blender_path.py fetch it).
set -e
export WHATIF_ROOT="${WHATIF_ROOT:-$HOME/.cache/whatif-3d-studio}"
mkdir -p "$WHATIF_ROOT"
if [ ! -x "$WHATIF_ROOT/venv/bin/python" ]; then
  python3 -m venv "$WHATIF_ROOT/venv"
  "$WHATIF_ROOT/venv/bin/python" -m pip install -q kokoro-onnx soundfile faster-whisper edge-tts numpy pillow imageio-ffmpeg
fi
"$WHATIF_ROOT/venv/bin/python" kit/fetch_assets.py
"$WHATIF_ROOT/venv/bin/python" kit/blender_path.py
echo "WHATIF_ROOT=$WHATIF_ROOT"
echo "PY=$WHATIF_ROOT/venv/bin/python"
