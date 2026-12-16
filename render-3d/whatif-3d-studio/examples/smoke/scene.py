"""Smoke test: the first 3.5 s of the pond example (dig a hole, fill it with a hose). One line of narration, two shots."""
CY = 0.6
LEVELS = [(1.0, -0.04), (0.95, -0.38), (0.72, -0.42), (0.6, -1.3)]
SURF = -0.1
F = (0.0, 0.9, -0.5)


def build(W, T):
    W.yard()
    OUT = W.blob(0.0, CY, 3.1, 2.6, wobble=0.07)
    W.pit("pond", OUT, LEVELS, t0=0.0, t1=1.7,
          extra=dict(pile=(-4.0, 1.3), pile_size=1.0, clods=28, start=0.5, arc=1.3))
    W.pipe("hose", [(9.5, 7.5, 0.04), (7.0, 5.5, 0.04), (5.2, 3.0, 0.04), (3.6, 2.2, 0.04), (3.0, 2.0, 0.45), (2.7, 2.0, 0.42)],
           0.035, W.flat("hose_m", (0.1, 0.45, 0.15), rough=0.4), t0=1.5, t1=2.1)
    W.flow("hose_water", [(2.7, 2.0, 0.42), (2.55, 2.0, 0.1), (2.45, 2.0, -0.5)], 1.9, 3.4, n=6, size=0.05)
    W.pit_liquid("water", OUT, LEVELS, W.M("water"), inset=0.0, keys=[(1.9, -1.4), (3.3, SURF)])
    W.sfx("pour", 1.9, 0.45, dur=1.6)
    return [W.view("wide", F, 0.0, 1.9, push=0.22, slide=0.6), W.view("left", F, 1.9, T.end, push=0.18, slide=-0.4)]
