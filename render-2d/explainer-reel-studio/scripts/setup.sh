#!/bin/sh
# One-time setup of a reel folder: unpack the kit from explainer_prompt.md, install the Python and Node
# packages, fetch the voice, fonts and sounds (about 490 MB). Safe to run again.
#   sh scripts/setup.sh <work folder>
set -e
KIT="$(cd "$(dirname "$0")/.." && pwd)"
W="${1:?usage: sh scripts/setup.sh <work folder>}"
mkdir -p "$W" && cd "$W"
python3 -c "import re,os,sys;q=chr(96)*4;t=open(sys.argv[1],encoding='utf-8').read().replace(chr(13),'');fs=re.findall('<!-- FILE: ([a-zA-Z0-9_./-]+) -->\n'+q+'[a-z]*\n(.*?)\n'+q,t,re.S);[(os.makedirs(os.path.dirname(p) or '.',exist_ok=True),open(p,'w',encoding='utf-8',newline='').write(b+chr(10))) for p,b in fs];print('unpacked',len(fs),'files')" "$KIT/explainer_prompt.md"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q kokoro-onnx soundfile faster-whisper numpy pillow imageio-ffmpeg
[ -f package.json ] || npm init -y >/dev/null
npm i --no-audit --no-fund playwright@1.64.1 gsap@3.15.0
npx playwright install chromium
.venv/bin/python kit/fetch_assets.py
