# Example: "12 - wren's copier" (27.8 s, 18 shots)

Wren runs the copy desk and doesn't look up. Rex leans in with "coffee with me?" and gets a stack of paper in the
face. Ollie comes in with one sheet, "um... one copy?", gets the stare and turns to go. She stops him ("how many?",
"o-one..."), hands it over with a tiny heart drawn on it, calls "hey" as he reaches the door, says "cute tie" and
he faints flat with heart eyes while she giggles.

To render it: copy this folder somewhere of your own, then

    python <skill>/scripts/plan.py wrens-copier
    python <skill>/scripts/render.py wrens-copier shots
    python <skill>/scripts/render.py wrens-copier frames
    python <skill>/scripts/encode.py wrens-copier

Its sound cues (pop, whoosh, thud, bonk, paper, sparkle, gasp, giggle) and music.mp3 are files you add yourself
(see `sounds/README.md` in the skill); without them it renders silent.
