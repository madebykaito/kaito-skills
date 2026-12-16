# Couple story skill

Low-poly 3D cartoon shorts about a guy and his girlfriend, told by a second-person narrator, with deadpan close-ups and red-box captions. 100% code: Three.js + headless Chrome + FFmpeg + the built-in computer voice. $0, no AI image models, no paid APIs.

Works with any coding agent (Claude Code, Codex, Cursor, others). Give your agent this folder and say:

> Read SKILL.md in this folder. Run `npm ci --ignore-scripts --no-audit --no-fund`, check Node 20+, Chrome and FFmpeg, then render examples/vacuum.json as a small preview and show me. Then write me a new episode about [your idea] by copying the example JSON, check the shot sheet, and render the final MP4.

Or by hand:

```sh
npm ci --ignore-scripts --no-audit --no-fund
node scripts/make.mjs --plan examples/vacuum.json --sheet --out shots.jpg
node scripts/make.mjs --plan examples/vacuum.json --out kevin.mp4
```

New episode = new JSON file. See SKILL.md for every field.
