"""render.py: Safe single-GPU headless Blender runner for rule-world-studio.

Refuses to start if another blender.exe is running (checks tasklist).
Supports --stills, --compare-orig <clip.mp4> (ours on top, reference underneath at exact timestamps),
and full 1080x1920 30fps renders.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from PIL import Image, ImageDraw

KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import captions
import faces


def load_env():
    env_path = os.path.join(KIT, "env.json")
    if not os.path.exists(env_path):
        sys.exit("Missing kit/env.json. Run: python kit/setup.py")
    return json.load(open(env_path, encoding="utf-8"))


def assert_no_other_blender():
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe"], capture_output=True, text=True).stdout or ""
        if "blender.exe" in out.lower():
            sys.exit(f"GPU SAFETY ABORT: another blender.exe is running:\n{out.strip()}")
    else:
        proc = subprocess.run(["pgrep", "-x", "blender"], capture_output=True, text=True)
        if proc.returncode == 0 and proc.stdout.strip():
            sys.exit("GPU SAFETY ABORT: another blender process is running.")


def build_compare_grid(items, orig_mp4, ffmpeg_exe, out_path):
    """Build ONE side-by-side comparison grid when an optional reference clip is provided."""
    if not items or not os.path.exists(orig_mp4):
        return
    tw, th = 300, 534
    label_h = 34
    pad = 8
    cols = 4 if len(items) > 4 else len(items)
    bands = (len(items) + cols - 1) // cols

    W = cols * tw + (cols + 1) * pad
    band_h = 2 * (th + label_h) + pad * 2
    H = bands * band_h + pad
    grid = Image.new("RGB", (W, H), (18, 20, 26))
    draw = ImageDraw.Draw(grid)
    font = captions.load_font(20)

    tmp_dir = os.path.join(os.path.dirname(out_path), "_orig_match_tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    for idx, (t_sec, f_num, our_p) in enumerate(items):
        band, col = divmod(idx, cols)
        x0 = pad + col * (tw + pad)
        y_our = pad + band * band_h
        y_orig = y_our + label_h + th + pad

        orig_p = os.path.join(tmp_dir, f"orig_{idx:02d}_{t_sec:05.2f}s.png")
        subprocess.run(
            [ffmpeg_exe, "-y", "-loglevel", "error", "-ss", f"{t_sec:.3f}", "-i", orig_mp4, "-frames:v", "1", orig_p],
            check=True,
        )
        im_our = Image.open(our_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        grid.paste(im_our, (x0, y_our + label_h))
        draw.text((x0 + 6, y_our + 6), f"OURS  t={t_sec:.1f}s (f{f_num:04d})", fill=(120, 255, 165), font=font)

        if os.path.exists(orig_p):
            im_orig = Image.open(orig_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            grid.paste(im_orig, (x0, y_orig + label_h))
            draw.text((x0 + 6, y_orig + 6), f"ORIG  t={t_sec:.1f}s", fill=(255, 196, 120), font=font)

    grid.save(out_path, quality=92)
    print(f"COMPARE GRID: {out_path}")


def main():
    ap = argparse.ArgumentParser(description="Single-GPU headless Blender runner for rule-world-studio.")
    ap.add_argument("story", help="Story folder containing plan.json and scene.py")
    ap.add_argument("--stills", default=None, help="Comma-separated timestamps in seconds")
    ap.add_argument("--compare-orig", default=None, help="Optional reference clip.mp4 for top/bottom comparison grid")
    ap.add_argument("--samples", type=int, default=16, help="EEVEE samples (default 16 for crisp toy-town look)")
    ap.add_argument("--preview", action="store_true", help="Half-res 540x960 preview")
    ap.add_argument("--start", type=int, default=None, help="Optional start frame override")
    ap.add_argument("--end", type=int, default=None, help="Optional end frame override")
    args = ap.parse_args()

    env = load_env()
    assert_no_other_blender()

    story_dir = os.path.abspath(args.story)
    scene_py = os.path.join(story_dir, "scene.py")
    plan_path = os.path.join(story_dir, "plan.json")
    if not os.path.exists(scene_py) or not os.path.exists(plan_path):
        sys.exit(f"Missing scene.py or plan.json in {story_dir}")

    # Generate all face expressions & Sound Town signs with system Pillow before Blender launches
    faces.generate_story_textures(os.path.join(story_dir, "tex"))

    cmd = [
        env["blender"], "-b", "--factory-startup", "--python-exit-code", "1",
        "--python", scene_py, "--",
        "--story", story_dir, "--samples", str(args.samples),
    ]
    if args.stills:
        cmd.extend(["--stills", args.stills])
    if args.preview:
        cmd.append("--preview")
    if args.start is not None:
        cmd.extend(["--start", str(args.start)])
    if args.end is not None:
        cmd.extend(["--end", str(args.end)])

    print("RUN:", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    t0 = time.time()
    rc = subprocess.run(cmd).returncode
    dt = time.time() - t0
    if rc != 0:
        sys.exit(f"Blender exited with code {rc} after {dt:.1f} s")

    plan = json.load(open(plan_path, encoding="utf-8"))
    fps = int(plan.get("fps", 30))

    if args.stills:
        words_p = os.path.join(story_dir, "words.json")
        words = json.load(open(words_p, encoding="utf-8")) if os.path.exists(words_p) else []
        ov = captions.CaptionOverlay(words, pops=plan.get("pops", []))
        stills_dir = os.path.join(story_dir, "stills")
        stills_hud = os.path.join(story_dir, "stills_hud")
        os.makedirs(stills_hud, exist_ok=True)
        items = []
        for tok in args.stills.split(","):
            tok = tok.strip()
            if not tok:
                continue
            t_sec = float(tok)
            f_num = int(round(t_sec * fps)) + 1
            raw_p = os.path.join(stills_dir, f"still_{f_num:04d}_{t_sec:05.2f}s.jpg")
            if os.path.exists(raw_p):
                im = Image.open(raw_p).convert("RGB")
                if im.size != (1080, 1920):
                    im = im.resize((1080, 1920), Image.Resampling.LANCZOS)
                ov.composite_on_frame(im, t_sec)
                out_p = os.path.join(stills_hud, os.path.basename(raw_p))
                im.save(out_p, quality=92)
                items.append((t_sec, f_num, out_p))
        if items:
            cols = min(4, len(items))
            rows = (len(items) + cols - 1) // cols
            tw, th, lh, pad = 270, 480, 34, 10
            sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + lh) + (rows + 1) * pad), (20, 22, 28))
            draw = ImageDraw.Draw(sheet)
            font = captions.load_font(20)
            for idx, (t_sec, f_num, pth) in enumerate(items):
                r, c = divmod(idx, cols)
                x0, y0 = pad + c * (tw + pad), pad + r * (th + lh + pad)
                sheet.paste(Image.open(pth).resize((tw, th), Image.Resampling.LANCZOS), (x0, y0 + lh))
                draw.text((x0 + 8, y0 + 6), f"t={t_sec:.1f}s (f{f_num:04d})", fill=(240, 244, 250), font=font)
            grid_p = os.path.join(stills_hud, "stills_grid.jpg")
            sheet.save(grid_p, quality=92)
            print(f"STILLS SHEET: {grid_p}")
            if args.compare_orig:
                build_compare_grid(items, os.path.abspath(args.compare_orig), env["ffmpeg"], os.path.join(stills_hud, "compare_vs_orig.jpg"))
        print(f"STILLS DONE: {len(items)} stills in {dt:.2f} s")
    else:
        frames_dir = os.path.join(story_dir, "frames")
        n_frames = len([f for f in os.listdir(frames_dir) if f.lower().endswith((".jpg", ".png"))]) if os.path.isdir(frames_dir) else 0
        stats = {
            "frames": n_frames,
            "wall_seconds": round(dt, 2),
            "sec_per_frame": round(dt / max(1, n_frames), 3),
            "samples": args.samples,
            "blender_version": env.get("blender_version"),
        }
        with open(os.path.join(story_dir, "render_stats.json"), "w", encoding="utf-8") as fh:
            json.dump(stats, fh, indent=2)
        print(f"RENDER DONE: {n_frames} frames in {dt:.1f} s ({stats['sec_per_frame']:.2f} s/frame)")


if __name__ == "__main__":
    main()
