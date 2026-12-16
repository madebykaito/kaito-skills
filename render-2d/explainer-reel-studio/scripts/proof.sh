#!/bin/sh
# Proof render: the shipped example reel (examples/claude_skills_story.json, about 52 s) from an empty folder.
# Takes about 10 minutes and downloads about 490 MB the first time. Writes $KIT_OUT/claude_skills.mp4.
set -e
KIT="$(cd "$(dirname "$0")/.." && pwd)"
: "${KIT_OUT:?set KIT_OUT to the output folder}"
mkdir -p "$KIT_OUT"
W="$KIT_OUT/work"
sh "$KIT/scripts/setup.sh" "$W"
cp "$KIT/examples/claude_skills_story.json" "$W/story.json"
sh "$KIT/scripts/make.sh" "$W" "$KIT_OUT"
