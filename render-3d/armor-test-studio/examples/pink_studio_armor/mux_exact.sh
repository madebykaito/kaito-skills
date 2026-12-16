#!/bin/bash
# Exact rebuild: effects only, compressed and loudness-normalized to -14 LUFS (zero music).
# Usage: bash mux_exact.sh in.mp4 out.mp4
set -e
D="$(cd "$(dirname "$0")" && pwd)"
FF="$(python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())" 2>/dev/null || command -v ffmpeg)"
"$FF" -v error -y -i "$1" -i "$D/sfx_exact.wav" -filter_complex \
 "[1:a]acompressor=threshold=0.06:ratio=6:attack=3:release=150:makeup=6,alimiter=limit=0.9,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart "$2"
