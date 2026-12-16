"""extract_engine.py PROJECT_DIR: write the six engine files from story_video_prompt.md into PROJECT_DIR/engine/.
The guide says to save each `### engine/<name>` code block exactly as written; this does it in one step."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = os.path.join(HERE, "..", "story_video_prompt.md")
project = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
text = open(PROMPT, encoding="utf-8").read()
blocks = re.findall(r"^### (engine/[\w./-]+)\n```\w*\n(.*?)\n```$", text, re.S | re.M)
if len(blocks) != 6:
    sys.exit(f"expected 6 engine files in {PROMPT}, found {len(blocks)}")
for rel, body in blocks:
    path = os.path.join(project, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(body + "\n")
    print("wrote", path)
