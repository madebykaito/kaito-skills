#!/usr/bin/env python3
"""One camera move on a still with DepthFlow. Run by DepthFlow's own Python (DEPTHFLOW_PYTHON), never by the skill's.

  depthflow_move.py --move push_in [--intensity 1.0] -- input --image still.png main --output clip.mp4 --width 1080 \
      --height 1920 --fps 24 --time 3.0

Everything after -- goes to DepthFlow's own command line (input, main). DepthFlow 1.0 has no built-in animation
presets, so the moves here set the camera each frame, in the way of DepthFlow's examples/presets.py. Depth Anything V2
(DepthFlow's default estimator) makes the depth map.
"""
import argparse
import math
import sys

MOVES = ("push_in", "pull_out", "pan_left", "pan_right", "tilt_up", "tilt_down", "drift")


def main(argv):
    if "--" not in argv:
        print("error: put DepthFlow's own arguments after --", file=sys.stderr)
        return 2
    cut = argv.index("--")
    ap = argparse.ArgumentParser(prog="depthflow_move.py")
    ap.add_argument("--move", choices=MOVES, default="push_in")
    ap.add_argument("--intensity", type=float, default=1.0)
    a = ap.parse_args(argv[:cut])
    rest = argv[cut + 1:]
    try:
        from attrs import define
        from depthflow.scene import DepthScene
    except ImportError as e:
        print(f"error: DepthFlow is not importable from this Python: {e}", file=sys.stderr)
        return 4
    k = max(0.0, min(2.0, a.intensity))

    def ease(t):
        return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))

    @define
    class Move(DepthScene):
        def update(self):
            t = ease(self.tau)
            s = self.state
            s.isometric = 0.6
            s.steady = 0.3
            if a.move == "push_in":
                s.height = 0.25 * k
                s.dolly = 0.0
                s.zoom = 1.0 - 0.12 * k * t
            elif a.move == "pull_out":
                s.height = 0.25 * k
                s.zoom = 1.0 - 0.12 * k * (1.0 - t)
            elif a.move in ("pan_left", "pan_right"):
                sign = -1.0 if a.move == "pan_left" else 1.0
                s.height = 0.2 * k
                s.offset = (sign * 0.6 * k * (t - 0.5), 0.0)
            elif a.move in ("tilt_up", "tilt_down"):
                sign = 1.0 if a.move == "tilt_up" else -1.0
                s.height = 0.2 * k
                s.offset = (0.0, sign * 0.6 * k * (t - 0.5))
            else:  # drift: a small arc, for locked, handheld and orbit shots
                s.height = 0.15 * k
                s.offset = (0.3 * k * math.sin(math.pi * t - math.pi / 2) * 0.5, 0.1 * k * math.sin(math.pi * t))

    scene = Move()
    scene.cli.meta(rest)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
