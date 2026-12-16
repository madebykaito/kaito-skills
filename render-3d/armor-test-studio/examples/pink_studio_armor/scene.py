"""scene.py: 1:1 Pink Studio Armor Test Short (592 frames @ 30 fps = 19.73 s).

Matches orig.mp4 framing, timing, pink studio cyclorama, armor drops, firing beats,
foreground tumbling sniper bullet, delayed diamond shatter, and verdict beats 1:1,
using 100% original blocky characters (Rory & Grit), unbranded generic weapons,
and cartoon hit feedback (dizzy stars + comic burst + chest soot — ZERO blood).
"""
import argparse
import json
import math
import os
import sys
import bpy
from mathutils import Vector, Euler

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
KIT_DIR = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "kit"))
if KIT_DIR not in sys.path:
    sys.path.insert(0, KIT_DIR)

import studio
import characters
import armors_weapons as aw
import fx

fr = studio.fr


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--start", type=int, default=None)
    ap.add_argument("--end", type=int, default=None)
    return ap.parse_args(argv)


def key_rot(obj, frame, deg_xyz, interp="BEZIER"):
    obj.rotation_euler = Euler([math.radians(a) for a in deg_xyz], "XYZ")
    obj.keyframe_insert("rotation_euler", frame=frame)
    if interp != "BEZIER":
        studio._set_last_interp(obj, "rotation_euler", frame, interp)


def key_loc(obj, frame, xyz, interp="BEZIER"):
    obj.location = Vector(xyz)
    obj.keyframe_insert("location", frame=frame)
    if interp != "BEZIER":
        studio._set_last_interp(obj, "location", frame, interp)


def reset_rory_pose(rory, f):
    """Hard-cut clean neutral standing pose on tier start."""
    key_rot(rory["torso"], f, (0, 0, 0), "CONSTANT")
    key_rot(rory["head"], f, (0, 0, 0), "CONSTANT")
    key_rot(rory["arm_l"], f, (4, 8, 0), "CONSTANT")
    key_rot(rory["arm_r"], f, (4, -8, 0), "CONSTANT")
    key_loc(rory["torso"], f, (0, 0, 0.68), "CONSTANT")


def set_grit_weapon_pose(grit, f, pitch_deg=0.0, recoil_x=0.0, interp="BEZIER"):
    """Pose Grit's weapon pivot + arms cleanly holding the weapon aimed toward Rory (-X)."""
    wp = grit["weapon"]
    wp.delta_location = Vector((recoil_x, 0.0, 0.0))
    wp.keyframe_insert("delta_location", frame=f)
    wp.delta_rotation_euler = Euler((0.0, math.radians(pitch_deg), 0.0), "XYZ")
    wp.keyframe_insert("delta_rotation_euler", frame=f)
    if interp != "BEZIER":
        studio._set_last_interp(wp, "delta_location", f, interp)
        studio._set_last_interp(wp, "delta_rotation_euler", f, interp)

    # Rotate arms forward (-Y -> +X pitch) and inward toward the gun across Grit's chest!
    # In local Grit coords (hanging along -Z): +X rotates forward toward -Y; +Y swings arm toward -X (left toward Rory)!
    # When barrel tilts down (negative pitch_deg), arms lower slightly; when aiming level (0 deg), arms reach cleanly to stock & forend!
    arm_fwd = 54.0 + pitch_deg * 0.42
    arm_l_side = -24.0 - pitch_deg * 0.15  # left arm reaches forward onto forend (-X)
    arm_r_side = +26.0 + pitch_deg * 0.15  # right arm swings inward onto stock grip!
    key_rot(grit["arm_l"], f, (arm_fwd, arm_l_side, -14.0), interp)
    key_rot(grit["arm_r"], f, (arm_fwd - 6.0, arm_r_side, 22.0), interp)


def animate_helmet_drop(helmet_ob, f_start, f_land, drop_z=0.92):
    """Smooth overhead drop of armor helmet onto Rory's head (exact orig 0.00-0.25s / 6.00-6.25s / 10.25-10.75s)."""
    helmet_ob.delta_location = Vector((0.0, 0.0, drop_z))
    helmet_ob.keyframe_insert("delta_location", frame=f_start)
    helmet_ob.delta_location = Vector((0.0, 0.0, -0.02))
    helmet_ob.keyframe_insert("delta_location", frame=f_land)
    helmet_ob.delta_location = Vector((0.0, 0.0, 0.0))
    helmet_ob.keyframe_insert("delta_location", frame=f_land + 3)


def build_all(story_dir, plan, samples, preview):
    dur = float(plan["duration_s"])
    total_end = int(plan["frames"])
    sc = studio.setup_scene(duration=dur, samples=samples, preview=preview, motion_blur=False, color_mode="Standard")
    sc.frame_end = total_end

    # 1. Exact flat pastel-pink studio cyclorama across ALL 3 tiers + lighting + locked eye-level camera
    studio.build_cyclorama(
        wall_hex=plan["studio"]["wall_hex"],
        floor_hex=plan["studio"]["floor_hex"],
    )
    studio.build_lighting(target=(0.0, 0.0, 1.05))
    # Exact measured orig.mp4 framing: heads near 36%, feet near 77%, generous pink floor underneath!
    cam = studio.setup_camera(loc=(0.0, -9.35, 1.21), target=(0.0, 0.0, 1.21), lens=50.0)

    # 2. Build 100% original blocky humanoids in bind pose
    tex_dir = os.path.join(story_dir, "tex")
    rory_atlas = os.path.join(tex_dir, "rory_faces.png")
    grit_atlas = os.path.join(tex_dir, "grit_faces.png")
    rory = characters.build_rory(rory_atlas, location=(-0.62, 0.0, 0.0), yaw_deg=15.0)
    grit = characters.build_grit(grit_atlas, location=(0.62, 0.0, 0.0), yaw_deg=-26.0)

    # 3. Attach all 3 sculpted armor sets to Rory & all 3 unbranded weapons to Grit BEFORE moving roots!
    leather = aw.build_leather_armor(rory)
    iron = aw.build_iron_armor(rory)
    diamond = aw.build_diamond_armor(rory)
    weapons = aw.build_weapons(grit)
    giant_bullet = aw.build_giant_bullet()

    # Now place both characters cleanly into studio world coordinates
    characters.place_rig(rory)
    characters.place_rig(grit)
    rory_mw = rory["root"].matrix_world.copy()

    # World-space anchor points for impact FX
    chest_w = rory_mw @ Vector((0.18, -0.14, 1.05))
    head_top_w = rory_mw @ Vector((0.0, 0.0, 2.02))

    # =========================================================================
    # TIER 1: LEATHER ARMOR (0.00 - 6.00 s, f001 - f180) vs Pump Shotgun -> FAIL
    # =========================================================================
    f1_s, f1_e = 1, fr(6.00) - 1  # f1..f180
    f1_shot = fr(1.75)            # f53 (exact muzzle blast!)
    f1_tear = fr(1.88)            # f57 (leather tunic rips off!)

    # Visibility
    studio.show_range(leather["helmet"], f1_s, f1_e, total_end)
    studio.show_range([leather["chest"]] + leather["pauldrons"], f1_s, f1_tear - 1, total_end)
    studio.show_range(leather["torn"], f1_tear, f1_e, total_end)
    studio.show_range(rory["soot"], f1_tear, f1_e, total_end)
    studio.show_range(weapons["shotgun"], f1_s, f1_e, total_end)

    # Helmet drops cleanly onto Rory's head (0.00 - 0.25 s)
    animate_helmet_drop(leather["helmet"], f1_s, fr(0.25), drop_z=0.95)

    # Rory reactions: calm -> nervous as shotgun raises -> shocked on blast -> cartoon dizzy!
    reset_rory_pose(rory, f1_s)
    characters.set_face(rory["face_mat"], f1_s, 0)         # calm
    characters.set_face(rory["face_mat"], fr(0.85), 1)     # nervous
    characters.set_face(rory["face_mat"], f1_shot, 2)      # shocked
    characters.set_face(rory["face_mat"], fr(2.15), 3)     # cartoon dizzy X_X

    # Subtle watching head turn toward shooter before blast
    key_rot(rory["head"], f1_s, (0, 0, -6))
    key_rot(rory["head"], fr(1.40), (0, 0, -14))
    # Recoil lean back on shotgun blast (cartoon stagger!)
    key_rot(rory["torso"], f1_shot - 1, (0, 0, 0))
    key_rot(rory["torso"], f1_shot + 4, (8, -22, 6))
    key_rot(rory["torso"], fr(2.60), (4, -14, 4))
    key_rot(rory["torso"], fr(4.80), (6, -16, 2))
    key_rot(rory["head"], f1_shot + 4, (-10, -18, 8))
    key_rot(rory["head"], fr(2.60), (14, -8, -12))
    key_rot(rory["arm_l"], f1_shot - 1, (4, 8, 0))
    key_rot(rory["arm_l"], f1_shot + 4, (32, 36, -15))
    key_rot(rory["arm_r"], f1_shot - 1, (4, -8, 0))
    key_rot(rory["arm_r"], f1_shot + 4, (38, -28, 12))

    # Grit holds shotgun angled diagonally UP-left ready at 0.00-0.80s (matching orig 0.75s!), levels to aim at 1.05s, fires 1.75s
    characters.set_face(grit["face_mat"], f1_s, 0, total_panels=2)
    set_grit_weapon_pose(grit, f1_s, pitch_deg=36.0, recoil_x=0.0, interp="CONSTANT")
    set_grit_weapon_pose(grit, fr(0.75), pitch_deg=30.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, fr(1.08), pitch_deg=0.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, f1_shot - 1, pitch_deg=0.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, f1_shot + 2, pitch_deg=14.0, recoil_x=0.14)  # sharp shotgun kickback!
    set_grit_weapon_pose(grit, fr(2.25), pitch_deg=-6.0, recoil_x=0.02)
    set_grit_weapon_pose(grit, fr(5.80), pitch_deg=-10.0, recoil_x=0.0)

    # Torn quilted leather tunic peels diagonally off chest and slumps onto pink floor left of Rory!
    t_ob = leather["torn"]
    key_loc(t_ob, f1_tear, (-0.56, -0.14, 1.02))
    key_rot(t_ob, f1_tear, (0, 8, 10))
    key_loc(t_ob, fr(2.35), (-0.80, -0.12, 0.72))
    key_rot(t_ob, fr(2.35), (14, 34, -18))
    key_loc(t_ob, fr(2.90), (-0.90, -0.06, 0.22))
    key_rot(t_ob, fr(2.90), (62, 48, -28))
    key_loc(t_ob, fr(3.30), (-0.92, -0.04, 0.13))
    key_rot(t_ob, fr(3.30), (76, 52, -32))

    # Tier 1 VFX (blinding warm studio flash + muzzle blast + cartoon hit ring + dizzy stars + wispy chest smoke, ZERO blood!)
    fx.spawn_flash_light("T1_StudioFlash", (-0.16, -0.35, 1.12), f1_shot, energy=3200.0, color=(1.0, 0.92, 0.65), dur=4)
    fx.spawn_muzzle_flash("T1_Muzzle", (-0.22, -0.22, 1.07), f1_shot, scale=0.40, color=(1.0, 0.94, 0.65), dur=3, emit=36.0)
    fx.spawn_muzzle_flash("T1_ChestBlast", chest_w, f1_shot, scale=0.48, color=(1.0, 0.92, 0.58), dur=4, emit=36.0)
    fx.spawn_shockwave_ring("T1_ComicRing", chest_w, f1_shot + 1, r_start=0.10, r_end=0.72, dur=10, color=(1.0, 0.45, 0.15))
    fx.spawn_dizzy_stars("T1_Dizzy", head_top_w + Vector((-0.14, 0.0, 0.10)), fr(2.10), f1_e, count=3, orbit_r=0.34)
    fx.spawn_wispy_smoke("T1_Smoke", chest_w + Vector((-0.05, -0.05, 0.06)), fr(2.05), fr(5.60), count=14, seed=11)
    studio.add_camera_shake(cam, f1_shot, amp_deg=0.75, duration_frames=7, seed=1)

    # =========================================================================
    # TIER 2: IRON ARMOR (6.00 - 10.25 s, f181 - f307) vs Assault Rifle -> PASS
    # =========================================================================
    f2_s, f2_e = fr(6.00), fr(10.25) - 1  # f181..f307
    studio.show_range(iron["intact"], f2_s, f2_e, total_end)
    studio.show_range(weapons["rifle"], f2_s, f2_e, total_end)

    animate_helmet_drop(iron["helmet"], f2_s, fr(6.25), drop_z=0.92)

    reset_rory_pose(rory, f2_s)
    characters.set_face(rory["face_mat"], f2_s, 0)        # calm
    characters.set_face(rory["face_mat"], fr(7.50), 1)    # braced/nervous
    characters.set_face(rory["face_mat"], fr(8.95), 4)    # confident smug grin!

    # Grit aims assault rifle steady, fires rapid 6-round burst (7.75-9.00s), lowers cleanly (9.25-10.00s)
    set_grit_weapon_pose(grit, f2_s, pitch_deg=-8.0, recoil_x=0.0, interp="CONSTANT")
    set_grit_weapon_pose(grit, fr(6.60), pitch_deg=0.0, recoil_x=0.0)
    burst_times = [7.75, 7.98, 8.20, 8.42, 8.65, 8.88]
    muzzle_t2 = Vector((-0.14, -0.22, 1.07))
    for i, bt in enumerate(burst_times):
        fb = fr(bt)
        set_grit_weapon_pose(grit, fb - 1, pitch_deg=0.0, recoil_x=0.0)
        set_grit_weapon_pose(grit, fb + 1, pitch_deg=3.5, recoil_x=0.05)
        set_grit_weapon_pose(grit, fb + 3, pitch_deg=0.0, recoil_x=0.0)
        # Tiny stoic flinch on Rory
        key_rot(rory["torso"], fb, (0, 0, 0))
        key_rot(rory["torso"], fb + 2, (1, -3.5, 0))
        key_rot(rory["torso"], fb + 4, (0, 0, 0))

        fx.spawn_muzzle_flash(f"T2_Muz_{i}", muzzle_t2, fb, scale=0.22, color=(1.0, 0.90, 0.55), dur=2, emit=28.0)
        fx.spawn_projectile(f"T2_Tr_{i}", muzzle_t2, chest_w, fb, fb + 2, radius=0.015, length=0.22, color=(1.0, 0.98, 0.90), emit=24.0)
        fx.spawn_spark_burst(
            f"T2_Spk_{i}",
            chest_w + Vector((0.02, -0.02, (i % 3 - 1) * 0.08)),
            fb + 1,
            count=14,
            speed=(3.4, 8.2),
            cone_dir=(0.75, -0.45, 0.25),
            color=(1.0, 0.98, 0.88),
            dur=11,
            seed=40 + i * 7,
        )
        studio.add_camera_shake(cam, fb + 1, amp_deg=0.28, duration_frames=3, seed=20 + i)

    # Grit lowers rifle smoothly after verdict tick pops (9.25 - 10.00 s)
    set_grit_weapon_pose(grit, fr(9.20), pitch_deg=0.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, fr(9.85), pitch_deg=-38.0, recoil_x=0.0)

    # =========================================================================
    # TIER 3: DIAMOND ARMOR (10.25 - 19.733 s, f308 - f592) vs Long Sniper -> AMBIGUOUS
    # =========================================================================
    f3_s, f3_e = fr(10.25), total_end     # f308..f592
    f3_shot = fr(13.00)                   # f391 (sniper shot hits chest -> dark smoke ring!)
    f3_shell_s = fr(14.75)                # f444 (giant bullet rebounds off chest)
    f3_shell_pk = fr(15.25)               # f459 (HUGE close-up foreground bullet!)
    f3_shell_e = fr(15.55)                # f468 (exits top-right)
    f3_shatter = fr(16.75)                # f504 (delayed crumble shatter!)

    # Helmet, pauldrons & cracked upper chestplate STAY ON through ending; only 7 chunks drop to floor (true X or ✓ cliffhanger!)
    studio.show_range(diamond["stay_on"], f3_s, f3_e, total_end)
    studio.show_range(diamond["chest"], f3_s, f3_shatter - 1, total_end)
    studio.show_range(diamond["chest_cracked"], f3_shatter, f3_e, total_end)
    studio.show_range(weapons["sniper"], f3_s, f3_e, total_end)

    animate_helmet_drop(diamond["helmet"], f3_s, fr(10.75), drop_z=0.98)

    reset_rory_pose(rory, f3_s)
    characters.set_face(rory["face_mat"], f3_s, 0)         # calm
    characters.set_face(rory["face_mat"], fr(11.80), 1)    # nervous facing sniper
    characters.set_face(rory["face_mat"], f3_shot, 2)      # shocked on huge sniper hit!
    characters.set_face(rory["face_mat"], fr(15.60), 0)    # calm / surprised it survived
    characters.set_face(rory["face_mat"], f3_shatter, 5)   # confused looking down at shattered shards!

    # Grit holds long sniper upright (10.25-11.20s), swings level (11.50s), aims steady (12.00-12.95s),
    # fires massive blast (13.00s), lowers sniper back down/upright (15.00-15.60s)
    set_grit_weapon_pose(grit, f3_s, pitch_deg=72.0, recoil_x=0.0, interp="CONSTANT")
    set_grit_weapon_pose(grit, fr(11.15), pitch_deg=68.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, fr(11.55), pitch_deg=0.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, f3_shot - 1, pitch_deg=0.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, f3_shot + 3, pitch_deg=5.0, recoil_x=0.10)
    set_grit_weapon_pose(grit, fr(13.80), pitch_deg=0.0, recoil_x=0.02)
    set_grit_weapon_pose(grit, fr(14.55), pitch_deg=0.0, recoil_x=0.0)
    set_grit_weapon_pose(grit, fr(15.10), pitch_deg=-68.0, recoil_x=0.0)  # lowered by 15.10s just like orig 15.25-19.50s!

    # Rory brace + subtle recoil on sniper hit + look down at shattered diamond shards
    key_rot(rory["torso"], f3_shot - 1, (0, 0, 0))
    key_rot(rory["torso"], f3_shot + 4, (3, -10, 0))
    key_rot(rory["torso"], fr(14.60), (0, 0, 0))
    key_rot(rory["head"], fr(16.65), (0, 0, 0))
    key_rot(rory["head"], fr(17.25), (20, 0, -4))  # looks down in confusion at shards on floor!

    # Zero emission glow on Diamond material (pure glossy pale-teal & silver reflections at all frames!)

    # Tier 3 VFX: massive sniper dark-smoke ring + fiery core (13.00-14.65s) + foreground giant bullet (14.75-15.55s) + delayed shatter (16.75-19.73s)
    fx.spawn_flash_light("T3_SniperFlash", chest_w + Vector((0.15, -0.25, 0.0)), f3_shot, energy=2400.0, color=(1.0, 0.78, 0.42), dur=6)
    fx.spawn_dark_smoke_ring("T3_DarkSmoke", chest_w + Vector((0.06, -0.05, 0.0)), f3_shot, dur=48, count=24, seed=77)
    fx.spawn_spark_burst("T3_Spk", chest_w + Vector((0.05, -0.04, 0.0)), f3_shot + 2, count=18, speed=(2.6, 6.4), cone_dir=(0.5, -0.6, 0.2), color=(1.0, 0.76, 0.28), dur=14, seed=91)
    studio.add_camera_shake(cam, f3_shot, amp_deg=0.85, duration_frames=9, seed=9)

    fx.animate_giant_shell(giant_bullet, chest_w, f3_shell_s, f3_shell_pk, f3_shell_e)
    fx.animate_shards_drop(diamond["shards"], rory_mw, f3_shatter, f3_e, floor_z=0.045, seed=303)

    return sc


def main():
    args = parse_args()
    story_dir = os.path.abspath(args.story)
    plan = json.load(open(os.path.join(story_dir, "plan.json"), encoding="utf-8"))
    sc = build_all(story_dir, plan, samples=args.samples, preview=args.preview)

    blend_path = os.path.join(story_dir, "armor_test_exact.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"SAVED BLEND: {blend_path}")

    if args.stills:
        stills_dir = os.path.join(story_dir, "stills")
        os.makedirs(stills_dir, exist_ok=True)
        for tok in args.stills.split(","):
            tok = tok.strip()
            if not tok:
                continue
            t_sec = float(tok)
            f_num = max(1, min(sc.frame_end, fr(t_sec)))
            sc.frame_set(f_num)
            sc.render.filepath = os.path.join(stills_dir, f"still_{f_num:04d}_{t_sec:05.2f}s.jpg")
            bpy.ops.render.render(write_still=True)
            print(f"STILL OK: t={t_sec:.2f}s (f{f_num:04d}) -> {sc.render.filepath}")
    else:
        frames_dir = os.path.join(story_dir, "frames")
        os.makedirs(frames_dir, exist_ok=True)
        if args.start is not None:
            sc.frame_start = args.start
        if args.end is not None:
            sc.frame_end = args.end
        sc.render.filepath = os.path.join(frames_dir, "frame_")
        bpy.ops.render.render(animation=True)
        print(f"ANIMATION OK: frames {sc.frame_start}..{sc.frame_end} -> {frames_dir}")


if __name__ == "__main__":
    main()
