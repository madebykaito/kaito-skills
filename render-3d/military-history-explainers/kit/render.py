"""render.py: render a story's shots with Blender, headless (no window opens, nothing plays).

    python kit/render.py STORY --stills auto          one still in the middle of every shot -> STORY/stills/sheet.jpg (check these first)
    python kit/render.py STORY --stills 1.5,9,22      stills at chosen seconds
    python kit/render.py STORY                        every frame -> STORY/frames/ (about 20-30 min for 65 s on a mid graphics card)
    python kit/render.py STORY --shots cam,ring       re-render only some shots (after a fix)
    python kit/render.py STORY --resume               carry on after a stop
    add --preview for half size and fewer samples (fast look)

Only one Blender render runs at a time: this refuses to start if Blender is already running.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time

KIT = os.path.dirname(os.path.abspath(__file__))


def env():
    p = os.path.join(KIT, "env.json")
    if not os.path.exists(p):
        sys.exit("run python kit/setup.py first")
    return json.load(open(p, encoding="utf-8"))


def other_blender_running():
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe"], capture_output=True, text=True).stdout
            return "blender.exe" in out.lower()
        out = subprocess.run(["pgrep", "-x", "blender"], capture_output=True, text=True).stdout
        return bool(out.strip())
    except Exception:
        return False


def sheet(paths, out, cols=4, tw=270):
    from PIL import Image, ImageDraw, ImageFont
    if not paths:
        return
    th = int(tw * 16 / 9)
    rows = (len(paths) + cols - 1) // cols
    im = Image.new("RGB", (cols * tw, rows * (th + 26)), (18, 18, 18))
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("arial.ttf", 15)
    except Exception:
        f = ImageFont.load_default()
    for i, p in enumerate(paths):
        x, y = (i % cols) * tw, (i // cols) * (th + 26)
        im.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y + 26))
        d.text((x + 4, y + 5), os.path.basename(p)[6:-4], fill=(255, 220, 0), font=f)
    im.save(out, quality=88)
    print("SHEET:", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--stills", default=None)
    ap.add_argument("--shots", default=None)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--samples", type=int, default=16)
    a = ap.parse_args()
    e = env()
    story = os.path.abspath(a.story)
    for need in ("timing.json", "scene.py"):
        if not os.path.exists(os.path.join(story, need)):
            sys.exit(f"missing {need} in {story} (timing.json comes from python kit/voice.py STORY)")
    if other_blender_running():
        sys.exit("Blender is already running on this computer. Wait for it to finish: one render at a time.")
    stills = a.stills
    if stills == "auto":
        # one still in the middle of every shot: ask Blender for the shot list first (fast, no render)
        shots_p = os.path.join(story, "shots.json")
        cmd = [e["blender"], "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(KIT, "runner.py"), "--", "--story", story, "--stills", "-1"]
        subprocess.run(cmd, capture_output=True)
        if not os.path.exists(shots_p):
            sys.exit("could not read the shot list: run with --stills 1,5,10 to see the error")
        shots = json.load(open(shots_p))
        stills = ",".join(f"{(s['start'] + s['end']) / 2:.2f}" for s in shots)
    if stills:
        for old in glob.glob(os.path.join(story, "stills", "still_*.jpg")):
            os.remove(old)
    cmd = [e["blender"], "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(KIT, "runner.py"), "--",
           "--story", story, "--samples", str(a.samples)]
    if stills:
        cmd += ["--stills", stills]
    if a.shots:
        cmd += ["--shots", a.shots]
    if a.preview:
        cmd.append("--preview")
    if a.resume:
        cmd.append("--resume")
    t0 = time.time()
    log = open(os.path.join(story, "render_log.txt"), "w", encoding="utf-8")
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    for line in p.stdout:
        log.write(line)
        if line.startswith(("SHOT ", "STILL ", "RENDER DONE", "Traceback", "Error", "  File", "RuntimeError", "KeyError", "NameError", "AttributeError", "TypeError", "ValueError")) or "Error:" in line:
            print(line.rstrip(), flush=True)
    p.wait()
    log.close()
    if p.returncode != 0:
        sys.exit(f"Blender stopped with an error after {time.time() - t0:.0f} s: see {os.path.join(story, 'render_log.txt')}")
    if stills:
        paths = sorted(glob.glob(os.path.join(story, "stills", "still_*.jpg")))
        sheet(paths, os.path.join(story, "stills", "sheet.jpg"))
    else:
        n = len(glob.glob(os.path.join(story, "frames", "f_*.jpg")))
        print(f"FRAMES: {n} in {time.time() - t0:.0f} s. Next: python kit/finish.py {a.story}")


if __name__ == "__main__":
    main()
