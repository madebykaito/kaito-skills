"""Render every shot camera in a .blend to its own video, in the background.

  blender -b project.blend -P render_shots.py -- --out shots [--only s01,s04] [--percent 100]
          [--engine EEVEE|CYCLES] [--samples 48] [--every 1] [--fps 24]

Each camera made by povkit stores its frame range; each becomes shots/<camera>.mp4 (ffmpeg on PATH),
or a folder of JPEGs if ffmpeg is missing. Skips frames already rendered, so it can resume."""
import bpy, os, sys, subprocess, shutil, time

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d

out = os.path.abspath(arg("--out", "shots"))
only = set(filter(None, (arg("--only", "") or "").split(",")))
s = bpy.context.scene
if arg("--engine"):
    s.render.engine = "CYCLES" if arg("--engine").upper() == "CYCLES" else "BLENDER_EEVEE"
if arg("--samples"):
    if s.render.engine == "CYCLES":
        s.cycles.samples = int(arg("--samples"))
    else:
        s.eevee.taa_render_samples = int(arg("--samples"))
s.render.resolution_percentage = int(arg("--percent", s.render.resolution_percentage))
every = int(arg("--every", 1))
fps = int(arg("--fps", s.render.fps))
s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 95
cams = sorted([o for o in bpy.data.objects if o.type == "CAMERA" and "pk_frames" in o], key=lambda o: o["pk_frames"][0])
for cam in cams:
    if only and not any(cam.name.startswith(x) for x in only):
        continue
    f0, f1 = cam["pk_frames"]
    d = os.path.join(out, cam.name); os.makedirs(d, exist_ok=True)
    s.camera = cam
    t0 = time.time()
    for f in range(f0, f1 + 1, every):
        fp = os.path.join(d, f"{f:04d}.jpg")
        if os.path.exists(fp):
            continue
        s.frame_set(f); s.render.filepath = fp
        bpy.ops.render.render(write_still=True)
    print(f"[render_shots] {cam.name}: frames {f0}-{f1} in {time.time() - t0:.0f}s", flush=True)
    if shutil.which("ffmpeg"):
        mp4 = os.path.join(out, cam.name + ".mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps / every), "-pattern_type", "glob", "-i", os.path.join(d, "*.jpg"),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", mp4], check=False)
        print(f"[render_shots] -> {mp4}", flush=True)
