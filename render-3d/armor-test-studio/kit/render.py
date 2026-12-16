"""render.py: Safe single-GPU headless Blender runner for armor-test-studio.

Enforces GPU safety: refuses to start if another blender process is running.
Supports keyframe stills (--stills), side-by-side comparison grids (--compare-orig),
half-res preview (--preview), and full 1080x1920 renders.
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
import hud


def load_env():
    env_path = os.path.join(KIT, "env.json")
    if not os.path.exists(env_path):
        sys.exit("Missing kit/env.json. Run: python kit/setup.py")
    return json.load(open(env_path, encoding="utf-8"))


def assert_no_other_blender():
    """Hard GPU safety check: confirm zero other blender.exe processes before rendering."""
    if os.name == "nt":
        proc = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq blender.exe"],
            capture_output=True,
            text=True,
        )
        out = proc.stdout or ""
        if "blender.exe" in out.lower():
            sys.exit(f"GPU SAFETY ABORT: another blender.exe process is already running:\n{out.strip()}")
    else:
        proc = subprocess.run(["pgrep", "-x", "blender"], capture_output=True, text=True)
        if proc.returncode == 0 and proc.stdout.strip():
            sys.exit(f"GPU SAFETY ABORT: another blender process is already running (PIDs: {proc.stdout.strip()})")


def build_stills_sheet(still_items, out_path):
    """Assemble labeled contact grid of rendered stills (with HUD) for quick visual QC."""
    if not still_items:
        return
    cols = min(4, len(still_items))
    rows = (len(still_items) + cols - 1) // cols
    tw, th = 360, 640
    label_h = 40
    pad = 10
    W = cols * tw + (cols + 1) * pad
    H = rows * (th + label_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (22, 24, 30))
    draw = ImageDraw.Draw(sheet)
    font = hud._load_font(22)

    for idx, (t_sec, f_num, img_path) in enumerate(still_items):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + label_h + pad)
        im = Image.open(img_path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0 + label_h))
        draw.text((x0 + 8, y0 + 8), f"t={t_sec:.2f}s (f{f_num:04d})", fill=(240, 244, 250), font=font)

    sheet.save(out_path, quality=92)
    print(f"STILLS SHEET: {out_path}")


def build_compare_grid(still_items, orig_mp4, ffmpeg_exe, out_path):
    """Build ONE side-by-side comparison grid: OUR stills on top row(s), ORIG frames at exact timestamps underneath."""
    if not still_items or not os.path.exists(orig_mp4):
        return
    tw, th = 320, 568
    label_h = 34
    pad = 8
    n = len(still_items)
    # 2 paired bands of 4 columns (ours top, orig underneath) so 8 stills fit cleanly at high readability
    cols = 4 if n > 4 else n
    bands = (n + cols - 1) // cols

    W = cols * tw + (cols + 1) * pad
    band_h = 2 * (th + label_h) + pad * 2
    H = bands * band_h + pad
    grid = Image.new("RGB", (W, H), (18, 20, 26))
    draw = ImageDraw.Draw(grid)
    font = hud._load_font(20)

    tmp_dir = os.path.join(os.path.dirname(out_path), "_orig_match_tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    for idx, (t_sec, f_num, our_path) in enumerate(still_items):
        band, col = divmod(idx, cols)
        x0 = pad + col * (tw + pad)
        y_our = pad + band * band_h
        y_orig = y_our + label_h + th + pad

        # Extract exact matching timestamp from orig.mp4
        orig_frame_p = os.path.join(tmp_dir, f"orig_{idx:02d}_{t_sec:05.2f}s.png")
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-loglevel", "error",
                "-ss", f"{t_sec:.3f}", "-i", orig_mp4,
                "-frames:v", "1", orig_frame_p,
            ],
            check=True,
        )

        im_our = Image.open(our_path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        grid.paste(im_our, (x0, y_our + label_h))
        draw.text((x0 + 6, y_our + 6), f"OURS  t={t_sec:.2f}s (f{f_num:03d})", fill=(120, 255, 165), font=font)

        if os.path.exists(orig_frame_p):
            im_orig = Image.open(orig_frame_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            grid.paste(im_orig, (x0, y_orig + label_h))
            draw.text((x0 + 6, y_orig + 6), f"ORIG  t={t_sec:.2f}s", fill=(255, 196, 120), font=font)

    grid.save(out_path, quality=93)
    print(f"COMPARE GRID: {out_path}")


def main():
    ap = argparse.ArgumentParser(description="Headless single-GPU Blender runner for armor-test-studio.")
    ap.add_argument("story", help="Path to story/run directory containing plan.json and scene.py")
    ap.add_argument("--scene", default=None, help="Override path to scene.py (default: STORY/scene.py)")
    ap.add_argument("--stills", default=None, help="Comma-separated timestamps in seconds")
    ap.add_argument("--compare-orig", default=None, help="Optional reference orig.mp4 to build top/bottom compare grid")
    ap.add_argument("--preview", action="store_true", help="Half-res 540x960 preview render (12 samples)")
    ap.add_argument("--samples", type=int, default=24, help="EEVEE TAA render samples (default 24)")
    ap.add_argument("--start", type=int, default=None, help="Start frame override")
    ap.add_argument("--end", type=int, default=None, help="End frame override")
    args = ap.parse_args()

    env = load_env()
    assert_no_other_blender()

    story_dir = os.path.abspath(args.story)
    scene_py = os.path.abspath(args.scene) if args.scene else os.path.join(story_dir, "scene.py")
    plan_path = os.path.join(story_dir, "plan.json")

    if not os.path.exists(scene_py):
        sys.exit(f"Missing scene script: {scene_py}")
    if not os.path.exists(plan_path):
        sys.exit(f"Missing plan.json: {plan_path}")

    # Generate Rory & Grit stylized face sprite sheets with system Pillow (Blender lacks Pillow)
    hud.generate_face_atlases(os.path.join(story_dir, "tex"))

    cmd = [
        env["blender"],
        "-b",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        scene_py,
        "--",
        "--story",
        story_dir,
        "--samples",
        str(args.samples),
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
    proc = subprocess.run(cmd)
    dt = time.time() - t0
    if proc.returncode != 0:
        sys.exit(f"Blender exited with code {proc.returncode} after {dt:.1f} s")

    plan = json.load(open(plan_path, encoding="utf-8"))
    fps = int(plan.get("fps", 30))

    if args.stills:
        hud_r = hud.HudRenderer(plan)
        stills_raw = os.path.join(story_dir, "stills")
        stills_hud = os.path.join(story_dir, "stills_hud")
        os.makedirs(stills_hud, exist_ok=True)
        items = []
        for tok in args.stills.split(","):
            tok = tok.strip()
            if not tok:
                continue
            t_sec = float(tok)
            f_num = int(round(t_sec * fps)) + 1
            raw_p = os.path.join(stills_raw, f"still_{f_num:04d}_{t_sec:05.2f}s.jpg")
            if os.path.exists(raw_p):
                im = Image.open(raw_p).convert("RGB")
                if im.size != (1080, 1920):
                    im = im.resize((1080, 1920), Image.Resampling.LANCZOS)
                hud_r.composite_on_frame(im, t_sec)
                out_p = os.path.join(stills_hud, os.path.basename(raw_p))
                im.save(out_p, quality=94)
                items.append((t_sec, f_num, out_p))
        build_stills_sheet(items, os.path.join(stills_hud, "stills_grid.jpg"))
        if args.compare_orig:
            build_compare_grid(
                items,
                os.path.abspath(args.compare_orig),
                env["ffmpeg"],
                os.path.join(stills_hud, "compare_vs_orig.jpg"),
            )
        stats = {
            "mode": "stills",
            "count": len(items),
            "wall_seconds": round(dt, 2),
            "sec_per_still": round(dt / max(1, len(items)), 2),
            "samples": args.samples,
            "blender_version": env.get("blender_version"),
        }
        with open(os.path.join(story_dir, "stills_stats.json"), "w", encoding="utf-8") as fh:
            json.dump(stats, fh, indent=2)
        print(f"STILLS DONE: {len(items)} stills in {dt:.2f} s ({stats['sec_per_still']:.2f} s/still)")
    else:
        frames_dir = os.path.join(story_dir, "frames")
        n_frames = len([f for f in os.listdir(frames_dir) if f.lower().endswith((".jpg", ".png"))]) if os.path.isdir(frames_dir) else 0
        stats = {
            "mode": "preview" if args.preview else "full",
            "frames": n_frames,
            "wall_seconds": round(dt, 2),
            "sec_per_frame": round(dt / max(1, n_frames), 3),
            "samples": 12 if args.preview else args.samples,
            "blender_version": env.get("blender_version"),
        }
        with open(os.path.join(story_dir, "render_stats.json"), "w", encoding="utf-8") as fh:
            json.dump(stats, fh, indent=2)
        print(f"RENDER DONE: {n_frames} frames in {dt:.1f} s ({stats['sec_per_frame']:.2f} s/frame)")


if __name__ == "__main__":
    main()
