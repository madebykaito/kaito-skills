"""runner.py: runs INSIDE Blender (render.py starts it). Builds and renders a story's shots.

A story's scene.py defines:   def shots(T): return [Shot(...), ...]
  Shot(name, start, build, update, world="sky")
    start  : seconds, or T.beat("id") / T.word("cam") times
    build  : build(ctx) -> state (a dict); make the objects and a bkit.Camera in it as state["cam"]
    update : update(state, t, u, ctx) -> set every moving thing for time t (u = 0..1 through the shot)
             and call state["cam"].update(u, t)
  A shot runs from its start to the next shot's start (the last one to the end of the voice).

ctx: ctx.K (bkit), ctx.T (timing), ctx.env (paths: sky HDRI), ctx.story (folder), ctx.preview (bool)
"""
import argparse
import importlib.util
import json
import os
import sys
import time

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import bpy  # noqa: E402
import bkit as K  # noqa: E402


class Timing:
    def __init__(self, timing):
        self.data = timing
        self.duration = timing["duration"]
        self.beats = {b["id"]: b for b in timing["beats"]}
        self.words = timing["words"]

    def beat(self, bid):
        if bid not in self.beats:
            raise KeyError(f"no beat [{bid}] in script.md (beats: {', '.join(self.beats)})")
        return self.beats[bid]["start"]

    def beat_end(self, bid):
        return self.beats[bid]["end"]

    def word(self, text, n=1, beat=None, end=False):
        """time of the n-th spoken word that matches text (case and punctuation ignored); beat= limits it to one beat"""
        want = "".join(c for c in text.lower() if c.isalnum())
        k = 0
        for w in self.words:
            if beat and w["beat"] != beat:
                continue
            if "".join(c for c in w["w"].lower() if c.isalnum()) == want:
                k += 1
                if k == n:
                    return w["end"] if end else w["start"]
        raise KeyError(f"word '{text}' (#{n}) is not in the script")


Shot = K.Shot


class Ctx:
    pass


def load_scene(path):
    spec = importlib.util.spec_from_file_location("story_scene", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["story_scene"] = mod
    spec.loader.exec_module(mod)
    return mod


def prepare(ctx, shot, samples, preview):
    K.clear_scene()
    K._MATS.clear()
    K.setup_render(samples=samples, preview=preview, look=ctx.env.get("look", "AgX - Punchy"), exposure=ctx.env.get("exposure", 0.0))
    if shot.world == "sky":
        K.sky_world(ctx.env.get("sky_hdr"), strength=ctx.env.get("sky_strength", 1.0), rotation_deg=ctx.env.get("sky_rotation", 0.0))
    elif shot.world == "dark":
        K.dark_world()
    state = shot.build(ctx)
    if not isinstance(state, dict) or "cam" not in state:
        raise RuntimeError(f"shot '{shot.name}': build() must return a dict with a bkit.Camera in state['cam']")
    return state


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", default=None)
    ap.add_argument("--shots", default=None, help="only these shots (comma names)")
    ap.add_argument("--resume", action="store_true", help="skip frames already on disk")
    a = ap.parse_args(argv)
    story = os.path.abspath(a.story)
    env = json.load(open(os.path.join(KIT, "env.json"), encoding="utf-8"))
    timing = json.load(open(os.path.join(story, "timing.json"), encoding="utf-8"))
    ctx = Ctx()
    ctx.K, ctx.T, ctx.env, ctx.story, ctx.preview = K, Timing(timing), env, story, a.preview
    mod = load_scene(os.path.join(story, "scene.py"))
    shots = sorted(mod.shots(ctx.T), key=lambda s: s.start)
    shots[0].start = 0.0
    for s, nxt in zip(shots, shots[1:] + [None]):
        s.end = nxt.start if nxt else ctx.T.duration
        if s.end - s.start < 0.3:
            raise RuntimeError(f"shot '{s.name}' is only {s.end - s.start:.2f} s long: check its start")
    json.dump([{"name": s.name, "start": s.start, "end": s.end} for s in shots], open(os.path.join(story, "shots.json"), "w"), indent=1)
    fps = K.FPS
    sc = bpy.context.scene
    if a.stills:
        out = os.path.join(story, "stills")
        os.makedirs(out, exist_ok=True)
        times = [float(x) for x in a.stills.split(",") if x.strip()]
        for s in shots:
            mine = [t for t in times if s.start <= t < s.end]
            if not mine:
                continue
            state = prepare(ctx, s, a.samples, a.preview)
            for t in mine:
                u = (t - s.start) / max(1e-6, s.end - s.start)
                s.update(state, t, u, ctx)
                bpy.context.view_layer.update()
                sc.render.filepath = os.path.join(out, f"still_{t:06.2f}s_{s.name}.jpg")
                bpy.ops.render.render(write_still=True)
                print(f"STILL {t:.2f}s [{s.name}]")
        return
    frames = os.path.join(story, "frames")
    os.makedirs(frames, exist_ok=True)
    only = set(a.shots.split(",")) if a.shots else None
    total = int(round(ctx.T.duration * fps))
    t_all = time.time()
    for s in shots:
        if only and s.name not in only:
            continue
        f0, f1 = int(round(s.start * fps)), min(total, int(round(s.end * fps)))
        todo = [f for f in range(f0, f1) if not (a.resume and os.path.exists(os.path.join(frames, f"f_{f:05d}.jpg")))]
        if not todo:
            continue
        state = prepare(ctx, s, a.samples, a.preview)
        t0 = time.time()
        for f in todo:
            t = f / fps
            u = (t - s.start) / max(1e-6, s.end - s.start)
            s.update(state, t, u, ctx)
            bpy.context.view_layer.update()
            sc.render.filepath = os.path.join(frames, f"f_{f:05d}.jpg")
            bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"SHOT {s.name}: {len(todo)} frames in {dt:.0f} s ({dt / max(1, len(todo)):.2f} s/frame)", flush=True)
    print(f"RENDER DONE in {time.time() - t_all:.0f} s")


if __name__ == "__main__":
    main()
