# Shot grammar

**Pace:** a cut every 1.0–2.0 s. The punchline shot holds 2.5–3 s.

**Lenses:**
- 30–36 mm for wides
- 35–40 mm for over-the-shoulder shots
- 45–50 mm for faces and inserts

**Focus:** f/2–2.8 on anything closer than 1.5 m, so the backgrounds melt into blue and teal.

**Movement:** every shot moves.
- `push=0.08–0.15` is the default.
- Add `drift=(0.15, 0, 0)` for a slow slide on wides.

| line type | shot | recipe |
|---|---|---|
| "If a stranger…" | establish: the scammer full-body, landmark behind, prop visible in hand | `close(guy, "chest", dist=2.6, angle=-20, up=0.05)`, lens 36 |
| "walks up to you" | OTS from behind the tourist, the scammer approaching | `ots(her, guy, back=0.6, side=0.3)`, dof |
| "offers a free…" | medium on the scammer, palm-up pose, smiling, talking | `close(guy, "chest", dist=1.3, angle=-25)` |
| names an object | insert: the object fills a third of the frame | `insert(obj_world_pos, from_dir=(-0.5,-1,0.5), dist=0.5)`, lens 50, f/2 |
| "before you can react" | reaction: the tourist's face, worried | `close(her, "head", dist=0.85, angle=25)`, lens 50 |
| the trap move | two-shot: hands on the wrist | `wide(guy, her, dist=1.9, angle=-20)`, lens 35, f/4 |
| the demand | OTS onto the scammer, palm-up "demand", angry | `ots(her, guy)` |
| "gets loud" | close on the scammer talking big | `close(guy, "head", dist=0.9, angle=-20)` |
| punchline | wide, both full-body, the prop huge in frame | `wide(guy, her, dist=3, angle=-30)`, lens 30, hold |

**Checks for every shot:**
- The camera isn't inside anyone (`check_cams`).
- Inserts aim at where the prop IS at that frame, not where it was.
- Faces are lit by the sun side. Swing the `angle` if a face is in shadow.
- The shirt print reads in at least 2 shots.
