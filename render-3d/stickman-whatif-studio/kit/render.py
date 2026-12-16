"""render.py: run story/scene.py inside Blender and render it. Always headless (-b), never a window.

  BLENDER -b --factory-startup --python kit/render.py -- STORY --stills auto          one still per shot (50% size) in STORY/stills/
  BLENDER -b --factory-startup --python kit/render.py -- STORY --stills 3.2,10.5      stills at these seconds (full size)
  BLENDER -b --factory-startup --python kit/render.py -- STORY                         every frame -> STORY/frames/0001.jpg ...
  BLENDER -b --factory-startup --python kit/render.py -- STORY --frames 1-300          only these frames (resume-safe: done frames are skipped)
Add --preview for 50% size and 8 samples (fast drafts). Add --save to also write STORY/scene.blend for inspection."""
import os, sys, time, traceback

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not argv:
    sys.exit(__doc__)
STORY = os.path.abspath(argv[0])
KIT = os.path.dirname(os.path.abspath(__file__))
opt = lambda k: argv[argv.index(k) + 1] if k in argv else None
os.environ["STUDIO_STORY"] = STORY
if "--preview" in argv or (opt("--stills") == "auto"):
    os.environ["STUDIO_PREVIEW"] = "1"
sys.path.insert(0, KIT)
t_start = time.time()

import bpy
import studio

try:
    studio.setup()
    code = open(os.path.join(STORY, "scene.py"), encoding="utf-8").read()
    g = {"__name__": "__scene__", "__file__": os.path.join(STORY, "scene.py")}
    exec(compile(code, os.path.join(STORY, "scene.py"), "exec"), g)
    studio.finalize()
except Exception:
    traceback.print_exc()
    print("SCENE FAILED: fix story/scene.py (the error is above)")
    sys.stdout.flush()
    os._exit(2)

sc = bpy.context.scene
print(f"scene built in {time.time() - t_start:.1f} s: {len(bpy.data.objects)} objects, frames {sc.frame_start}-{sc.frame_end}")
if "--save" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(STORY, "scene.blend"))

stills = opt("--stills")
if stills:
    out = os.path.join(STORY, "stills"); os.makedirs(out, exist_ok=True)
    if stills == "auto":
        times = [((s["t0"] + s["t1"]) / 2, f"shot{i:02d}") for i, s in enumerate(studio.shot_list())]
    else:
        times = [(float(x), f"t{float(x):06.2f}") for x in stills.split(",")]
    sc.render.use_overwrite = True
    sc.render.use_motion_blur = False
    for t, label in times:
        f = studio.fr(t)
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out, f"{label}.jpg")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"still {label} at {t:.2f} s (frame {f}) in {time.time() - t0:.1f} s")
    print("STILLS DONE:", out)
else:
    frames = opt("--frames")
    if frames:
        a, b = frames.split("-"); sc.frame_start, sc.frame_end = int(a), int(b)
    out = os.path.join(STORY, "frames"); os.makedirs(out, exist_ok=True)
    sc.render.filepath = os.path.join(out, "")
    sc.render.use_file_extension = True
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    n = sc.frame_end - sc.frame_start + 1
    print(f"RENDER DONE: {n} frames in {(time.time() - t0) / 60:.1f} min -> {out}")
sys.stdout.flush()
os._exit(0)
