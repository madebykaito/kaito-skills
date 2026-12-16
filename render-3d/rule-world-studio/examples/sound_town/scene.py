"""scene.py: Sound Town 36-shot Blender 5.2 EEVEE proof scene for a rule-world story Short (rule-world-studio).

All 9 vibrant low-poly sets sit at clean X offsets (0..240). Each shot hard-cuts the camera
and swaps character visibility/day-night lighting with CONSTANT keyframes.
Simple motion ONLY: gentle idle bob, arm raises, head turns, prop holds. Zero running/contact.
"""
import argparse
import json
import math
import os
import sys
import bpy
from mathutils import Vector, Euler

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
KIT_CANDS = [
    os.path.abspath(os.path.join(THIS_DIR, "..", "release", "rule-world-studio", "kit")),
    os.path.abspath(os.path.join(THIS_DIR, "..", "..", "kit")),
    os.path.abspath(os.path.join(THIS_DIR, "kit")),
]
for _kc in KIT_CANDS:
    if os.path.isdir(_kc) and os.path.exists(os.path.join(_kc, "cast.py")):
        sys.path.insert(0, _kc)
        break

import cast
import sets


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--start", type=int, default=None)
    ap.add_argument("--end", type=int, default=None)
    return ap.parse_args(argv)


def _try(obj, attr, val):
    try:
        setattr(obj, attr, val)
    except Exception:
        pass


def _set_const(id_block, data_path, frame):
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return
    act = ad.action
    fcurves = []
    if hasattr(act, "fcurves"):
        try:
            fcurves.extend(list(act.fcurves))
        except Exception:
            pass
    if hasattr(act, "layers"):
        for layer in act.layers:
            for strip in getattr(layer, "strips", []):
                for cbag in getattr(strip, "channelbags", []):
                    fcurves.extend(list(getattr(cbag, "fcurves", [])))
    for fc in fcurves:
        if data_path is None or fc.data_path == data_path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.1:
                    kp.interpolation = "CONSTANT"


def key_const(obj, path, frame, value):
    setattr(obj, path, value)
    obj.keyframe_insert(data_path=path, frame=frame)
    _set_const(obj, path, frame)


def collect_hierarchy(root):
    out = [root]
    for ch in root.children:
        out.extend(collect_hierarchy(ch))
    return out


def set_group_vis(objs, frame, visible):
    for ob in objs:
        key_const(ob, "hide_viewport", frame, not visible)
        key_const(ob, "hide_render", frame, not visible)


def look_at_euler(cam_loc, target_loc):
    d = Vector(target_loc) - Vector(cam_loc)
    return d.to_track_quat("-Z", "Y").to_euler("XYZ")


def add_idle_bob(root, f0, f1, amp=0.025):
    z0 = root.location.z
    step = 15
    for f in range(f0, f1 + 1, step):
        phase = ((f - f0) // step) % 2
        root.location.z = z0 + (amp if phase else 0.0)
        root.keyframe_insert("location", index=2, frame=f)


def build_scene(story_dir, samples=16, preview=False):
    plan = json.load(open(os.path.join(story_dir, "plan.json"), encoding="utf-8"))
    fps = int(plan.get("fps", 30))
    total_frames = int(plan.get("total_frames", round(plan["duration_s"] * fps)))
    tex_dir = os.path.join(story_dir, "tex")
    tex_paths = {os.path.splitext(f)[0]: os.path.join(tex_dir, f) for f in os.listdir(tex_dir) if f.endswith(".png")}

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = fps
    sc.frame_start = 1
    sc.frame_end = total_frames
    engines = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 50 if preview else 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.use_overwrite = True

    ee = sc.eevee
    _try(ee, "taa_render_samples", 8 if preview else int(samples))
    _try(ee, "use_shadows", True)
    _try(ee, "shadow_ray_count", 2)
    _try(ee, "shadow_step_count", 8)
    _try(sc.view_settings, "view_transform", "Standard")
    _try(sc.view_settings, "look", "None")
    _try(sc.view_settings, "exposure", -0.10)

    # LightPath World sky: camera sees bright sky-blue / purple night, while scene illumination stays crisp neutral warm!
    w = bpy.data.worlds.new("SoundTownSky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.name = "SKY_CAM"
    bg_cam.inputs["Color"].default_value = (*cast.hex_rgb("#3EAFF8"), 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.name = "SKY_AMB"
    bg_amb.inputs["Color"].default_value = (*cast.hex_rgb("#FFF8EC"), 1.0)
    bg_amb.inputs["Strength"].default_value = 0.55
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(mix_sh.outputs["Shader"], out_w.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun", "SUN")
    sun_d.energy = 2.5
    sun = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = Euler((math.radians(46), math.radians(16), math.radians(-30)), "XYZ")

    fill_d = bpy.data.lights.new("Fill", "SUN")
    fill_d.energy = 0.85
    fill = bpy.data.objects.new("Fill", fill_d)
    sc.collection.objects.link(fill)
    fill.rotation_euler = Euler((math.radians(65), math.radians(-20), math.radians(145)), "XYZ")

    # Local warm point lights for interiors & night scenes (Mall, Gym, Night Party, Park Bench, Plaza Night)
    for lname, loc, col, en in [
        ("PlazaLampL", (-3.2, 1.6, 3.3), (1.0, 0.88, 0.56), 240.0),
        ("PlazaLampR", (3.2, 1.6, 3.3), (1.0, 0.88, 0.56), 240.0),
        ("TubGlow",    (30.0, 2.0, 2.2), (1.0, 0.90, 0.48), 220.0),
        ("MallLight1", (60.0, 0.5, 5.2), (1.0, 0.98, 0.96), 520.0),
        ("MallLight2", (60.0, 4.8, 5.8), (1.0, 0.98, 0.96), 460.0),
        ("GymLight1",  (88.5, 1.0, 4.4), (0.98, 0.99, 1.0), 420.0),
        ("GymLight2",  (91.5, 3.2, 4.4), (0.98, 0.99, 1.0), 420.0),
        ("PartyLight", (150.0, 0.0, 3.8), (1.0, 0.88, 0.98), 460.0),
        ("ParkLamp",   (178.4, 2.4, 3.6), (1.0, 0.88, 0.62), 340.0),
    ]:
        ld = bpy.data.lights.new(lname, "POINT")
        ld.color = col
        ld.energy = en
        ld.shadow_soft_size = 0.6
        lo = bpy.data.objects.new(lname, ld)
        sc.collection.objects.link(lo)
        lo.location = Vector(loc)

    refs = sets.build_all_sets(tex_paths)
    F = lambda k: tex_paths[f"face_{k}"]

    # All original Sound Town cast placements (100% original toy characters)
    # tuple: (shirt, pants, loc, face_path, scale, yaw, hat, hair_hex, prop, badge, arm_l, arm_r, head)
    cast_defs = {
        # SET 1: PLAZA (X=0)
        "hero_plaza":       ("#F57C1F", "#2A3242", (0.0, 0.2, 0.0),    F("neutral"),    1.0,  0,   "spiky",    "#8B5228", None,        True,  (0,0,0),    (0,0,0),    (0,0,0)),
        "hero_worried":     ("#F57C1F", "#2A3242", (0.0, 0.2, 0.0),    F("worried"),    1.0,  0,   "spiky",    "#8B5228", None,        True,  (30,-14,0), (42,14,0),  (-6,0,6)),
        "hero_night_sad":   ("#F57C1F", "#2A3242", (0.0, 0.2, 0.0),    F("sad"),        1.0,  0,   "spiky",    "#8B5228", None,        True,  (12,-10,0), (12,10,0),  (14,0,0)),
        "hero_night_shock1":("#F57C1F", "#2A3242", (0.0, 0.2, 0.0),    F("shocked"),    1.0,  0,   "spiky",    "#8B5228", None,        True,  (65,-24,0), (65,24,0),  (-8,0,0)),
        "hero_night_shock2":("#F57C1F", "#2A3242", (0.0, 0.2, 0.0),    F("shocked"),    1.0,  0,   "spiky",    "#8B5228", None,        True,  (138,-22,0),(138,22,0), (-10,0,0)),
        "hero_night_happy": ("#F57C1F", "#2A3242", (0.0, 0.4, 0.0),    F("happy"),      1.0,  0,   "spiky",    "#8B5228", None,        True,  (135,-24,0),(135,24,0), (-6,0,0)),
        "hero_million":     ("#F57C1F", "#2A3242", (0.0, 6.2, 0.10),   F("happy"),      1.0,  0,   "spiky",    "#8B5228", None,        True,  (148,-24,0),(148,24,0), (-12,0,0)),
        "town1":            ("#38A3A5", "#2B3A4A", (-2.2, 1.0, 0.0),   F("happy"),      0.98, 16,  None,       "#3B2B22", None,        False, (0,0,0),    (35,0,0),   (0,0,0)),
        "town2":            ("#E85D75", "#333D4B", (2.2, 1.2, 0.0),    F("neutral"),    0.98,-16,  None,       "#2A2420", None,        False, (0,0,0),    (0,0,0),    (0,0,0)),
        "mayor_balcony":    ("#F3EFE6", "#30343E", (8.2, 3.8, 0.24),   F("smug"),       1.02,-14,  "glasses",  "#DCDCE4", "phone",     False, (0,0,0),    (88,16,0),  (-4,0,-6)),
        "mayor_broke":      ("#F3EFE6", "#30343E", (0.0, 0.0, 0.0),    F("sad"),        1.02, 0,   "glasses",  "#DCDCE4", "phone",     False, (12,-14,0), (24,14,0),  (16,0,0)),
        "baby_stroller":    ("#7AD4FF", "#54B6E8", (-5.4, 2.3, 0.62),  F("happy"),      0.56, 8,   "curl",     None,      "rattle",    False, (28,-12,0), (88,16,0),  (-4,0,0)),
        "baby_read":        ("#7AD4FF", "#54B6E8", (-5.4, 2.3, 0.62),  F("happy"),      0.56, 4,   "curl",     None,      "open_book", False, (48,14,0),  (78,-12,0), (8,0,0)),
        "town1_side":       ("#4EA8DE", "#2B3A4A", (-6.3, 2.5, 0.0),   F("happy"),      0.96, 36,  None,       "#4D3222", None,        False, (58,0,0),   (58,0,0),   (0,0,0)),

        # SET 2: GOLDEN HOT TUB (X=30) — characters chest-deep in compact golden tub with clear readable faces!
        "mayor_tub":        ("#F3EFE6", "#30343E", (30.0, 2.0, 0.08),  F("calm_smile"), 1.06, 0,   "glasses",  "#DCDCE4", "phone",     False, (28,-38,0), (78,24,0),  (-4,0,0)),
        "mayor_tub_read":   ("#F3EFE6", "#30343E", (30.0, 2.0, 0.08),  F("determined"), 1.06, 0,   "glasses",  "#DCDCE4", "open_book", False, (52,16,0),  (82,-12,0), (8,0,0)),
        "hero_tub_win":     ("#F57C1F", "#2A3242", (30.0, 2.0, 0.08),  F("happy"),      1.06, 0,   "spiky",    "#8B5228", None,        True,  (125,-34,0),(125,34,0), (-6,0,0)),

        # SET 3: PASTEL MALL (X=60)
        "laugh_mall":       ("#E84A98", "#35324A", (60.0, 2.4, 0.0),   F("happy"),      1.0,  0,   "hairband", "#4E2A1A", "bags",      False, (20,-12,0), (72,18,0),  (-4,0,0)),
        "laugh_mall_read":  ("#E84A98", "#35324A", (60.0, 2.4, 0.0),   F("determined"), 1.0,  0,   "hairband", "#4E2A1A", "open_book", False, (48,16,0),  (80,-12,0), (8,0,0)),

        # SET 4: MODERN GYM (X=90)
        "gym_flex":         ("#2D313A", "#1E222A", (90.0, 1.8, 0.0),   F("determined"), 1.04, 0,   "headband", "#2B221C", None,        False, (108,-32,0),(108,32,0), (-4,0,0)),
        "gym_read":         ("#2D313A", "#1E222A", (90.0, 1.8, 0.0),   F("determined"), 1.04, 0,   "headband", "#2B221C", "open_book", False, (52,16,0),  (82,-12,0), (8,0,0)),

        # SET 5: SUNNY PORCH (X=120)
        "hero_porch_book":  ("#F57C1F", "#2A3242", (120.0, 1.6, 0.16), F("neutral"),    1.0,  0,   "spiky",    "#8B5228", "book",      True,  (0,0,0),    (84,12,0),  (0,0,0)),
        "hero_porch_sad":   ("#F57C1F", "#2A3242", (120.0, 1.6, 0.16), F("sad"),        1.0,  0,   "spiky",    "#8B5228", None,        True,  (10,-12,0), (10,12,0),  (14,0,0)),
        "grandma_porch":    ("#9B7EDE", "#4B4268", (119.2, 1.6, 0.16), F("happy"),      0.96, 16,  None,       "#ECECF4", "open_book", False, (36,12,0),  (80,-10,0), (0,0,0)),
        "menu_guy":         ("#38A3A5", "#2B3A4A", (120.8, 1.6, 0.16), F("squint"),     1.0, -16,  None,       "#3B2A20", "menu",      False, (32,12,0),  (84,-12,0), (6,0,0)),

        # SET 6: NIGHT PARTY (X=150)
        "hero_party_det":   ("#F57C1F", "#2A3242", (150.0, 1.8, 0.0),  F("determined"), 1.0,  0,   "spiky",    "#8B5228", None,        True,  (72,-28,0), (72,28,0),  (-4,0,0)),
        "hero_party_books": ("#F57C1F", "#2A3242", (150.0, 1.8, 0.0),  F("happy"),      1.0,  0,   "spiky",    "#8B5228", "book",      True,  (42,-14,0), (88,16,0),  (0,0,0)),
        "hero_party_sad":   ("#F57C1F", "#2A3242", (149.2, 1.8, 0.0),  F("sad"),        1.0,  16,  "spiky",    "#8B5228", None,        True,  (8,-10,0),  (8,10,0),   (14,0,0)),
        "hero_party_smug":  ("#F57C1F", "#2A3242", (150.0, 1.8, 0.0),  F("smug"),       1.0,  0,   "spiky",    "#8B5228", None,        True,  (48,-20,0), (48,20,0),  (-4,0,0)),
        "party_bg1":        ("#4EA8DE", "#2E3440", (147.8, 3.0, 0.0),  F("happy"),      0.98, 14,  None,       "#3B2A20", "cup",       False, (0,0,0),    (72,10,0),  (0,0,0)),
        "party_bg2":        ("#F4A261", "#2E3440", (152.2, 3.0, 0.0),  F("happy"),      0.98,-14,  None,       "#2C2422", "cup",       False, (0,0,0),    (72,10,0),  (0,0,0)),
        "party_cup1":       ("#E84A98", "#35324A", (150.5, 1.5, 0.0),  F("happy"),      0.98,-18,  "hairband", "#4E2A1A", "cup",       False, (0,0,0),    (82,10,0),  (0,0,0)),
        "party_cup2":       ("#4EA8DE", "#2E3440", (151.6, 1.9, 0.0),  F("happy"),      0.98,-24,  None,       "#3B2A20", "cup",       False, (0,0,0),    (76,10,0),  (0,0,0)),
        "party_chip1":      ("#4EA8DE", "#2E3440", (149.2, 1.4, 0.0),  F("happy"),      0.98, 12,  None,       "#3B2A20", "chips",     False, (0,0,0),    (88,12,0),  (0,0,0)),
        "party_chip2":      ("#F4A261", "#2E3440", (150.8, 1.6, 0.0),  F("happy"),      0.98,-12,  None,       "#2C2422", "chips",     False, (0,0,0),    (88,12,0),  (0,0,0)),
        "crunch_kid":       ("#52C41A", "#2A3242", (151.0, 1.4, 0.0),  F("happy"),      0.96, 0,   "spiky",    "#4C2E1A", "chips",     False, (132,-24,0),(132,24,0), (-6,0,0)),
        "party_read1":      ("#4EA8DE", "#2E3440", (148.8, 2.2, 0.0),  F("neutral"),    0.98, 10,  None,       "#3B2A20", "open_book", False, (48,14,0),  (78,-12,0), (10,0,0)),
        "party_read2":      ("#F4A261", "#2E3440", (151.2, 2.2, 0.0),  F("neutral"),    0.98,-10,  None,       "#2C2422", "open_book", False, (48,14,0),  (78,-12,0), (10,0,0)),

        # SET 7: QUIET PARK BENCH COURT (X=180)
        "kid_bench_study":  ("#1E9E5A", "#26323C", (180.6, 3.5, 0.22), F("calm_smile"), 0.96, 0,   "beanie",   None,      "open_book", False, (52,18,0),  (76,-14,0), (12,0,0)),
        "hero_park_walk":   ("#F57C1F", "#2A3242", (180.0, 0.8, 0.08), F("shocked"),    1.0,  0,   "spiky",    "#8B5228", None,        True,  (128,-24,0),(128,24,0), (-8,0,0)),
        "hero_park_shock":  ("#F57C1F", "#2A3242", (178.8, 1.4, 0.08), F("shocked"),    1.0,  18,  "spiky",    "#8B5228", None,        True,  (62,-20,0), (62,20,0),  (-4,0,0)),

        # SET 8: TOWN QUIZ STAGE (X=210)
        "kid_quiz_win":     ("#1E9E5A", "#26323C", (209.8, 2.0, 0.34), F("happy"),      0.98, 0,   "beanie",   None,      None,        False, (132,-24,0),(132,24,0), (-6,0,0)),
        "kid_quiz_calm":    ("#1E9E5A", "#26323C", (209.8, 1.6, 0.34), F("calm_smile"), 0.98, 8,   "beanie",   None,      None,        False, (10,-8,0),  (10,8,0),   (0,0,0)),
        "mayor_quiz":       ("#F3EFE6", "#30343E", (211.2, 2.0, 0.34), F("worried"),    1.02,-24,  "glasses",  "#DCDCE4", None,        False, (32,-14,0), (42,14,0),  (4,0,-8)),

        # SET 9: GRAND LIBRARY FINALE (X=240)
        "hero_lib":         ("#F57C1F", "#2A3242", (239.1, 1.8, 0.08), F("happy"),      1.0,  16,  "spiky",    "#8B5228", None,        True,  (18,0,0),   (92,24,0),  (0,0,0)),
        "kid_lib":          ("#1E9E5A", "#26323C", (240.9, 1.8, 0.08), F("calm_smile"), 0.98,-16,  "beanie",   None,      "book",      False, (12,0,0),   (78,12,0),  (0,0,0)),
        "kid_lib_flip":     ("#1E9E5A", "#26323C", (240.8, 1.8, 0.08), F("calm_smile"), 0.98, 0,   "beanie",   None,      "open_book", False, (52,18,0),  (80,-14,0), (8,0,0)),
    }

    actors = {}
    actor_objs = {}
    for cid, spec in cast_defs.items():
        shirt, pants, loc, fp, sc_val, yaw, hat, hair, prop, badge, al, ar, hd = spec
        rig = cast.build_character(
            cid, shirt, pants, loc, fp, scale=sc_val, yaw_deg=yaw,
            hat=hat, hair_hex=hair, prop=prop, badge=badge, arm_l_deg=al, arm_r_deg=ar, head_deg=hd
        )
        actors[cid] = rig
        actor_objs[cid] = collect_hierarchy(rig["root"])
        set_group_vis(actor_objs[cid], 1, False)

    cam_d = bpy.data.cameras.new("MainCam")
    cam_d.clip_start = 0.1
    cam_d.clip_end = 250.0
    cam = bpy.data.objects.new("MainCam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    for shot in plan["shots"]:
        f0 = max(1, int(round(shot["start_s"] * fps)) + 1)
        f1 = min(total_frames, int(round(shot["end_s"] * fps)))
        if f1 < f0:
            f1 = f0

        c0 = Vector(shot["cam"])
        tgt = Vector(shot["target"])
        dir_v = (tgt - c0).normalized()
        c1 = c0 + dir_v * 0.24
        rot = look_at_euler(c0, tgt)

        key_const(cam, "location", f0, c0)
        key_const(cam, "rotation_euler", f0, rot)
        key_const(cam_d, "lens", f0, float(shot.get("lens", 42)))
        if f1 > f0 + 4:
            cam.location = c1
            cam.keyframe_insert("location", frame=f1)

        # Day / Night sky & neutral ambient switch (vibrant sky-blue day vs rich purple-indigo night!)
        is_night = shot.get("lighting") == "night"
        bg_cam.inputs["Color"].default_value = (*cast.hex_rgb("#261B5E"), 1.0) if is_night else (*cast.hex_rgb("#3EAFF8"), 1.0)
        bg_cam.inputs["Color"].keyframe_insert("default_value", frame=f0)
        bg_cam.inputs["Strength"].default_value = 0.85 if is_night else 1.0
        bg_cam.inputs["Strength"].keyframe_insert("default_value", frame=f0)
        bg_amb.inputs["Color"].default_value = (*cast.hex_rgb("#4C467A"), 1.0) if is_night else (*cast.hex_rgb("#FFF8EC"), 1.0)
        bg_amb.inputs["Color"].keyframe_insert("default_value", frame=f0)
        bg_amb.inputs["Strength"].default_value = 0.32 if is_night else 0.58
        bg_amb.inputs["Strength"].keyframe_insert("default_value", frame=f0)
        _set_const(nt, None, f0)
        key_const(sun_d, "energy", f0, 0.55 if is_night else 2.8)
        key_const(fill_d, "energy", f0, 0.32 if is_night else 0.75)

        ba = bool(shot.get("bank_after", False))
        set_group_vis([refs["bank_before"]], f0, not ba)
        set_group_vis([refs["bank_after"], refs["bank_door_1m"]], f0, ba)
        set_group_vis(refs["confetti"], f0, bool(shot.get("confetti", False)))
        set_group_vis(refs["plaza_moon"], f0, is_night)

        wanted = set(shot.get("cast", []))
        for cid, objs in actor_objs.items():
            vis = cid in wanted
            set_group_vis(objs, f0, vis)
            if vis:
                add_idle_bob(actors[cid]["root"], f0, f1)

    return sc


def main():
    args = parse_args()
    sc = build_scene(args.story, samples=args.samples, preview=args.preview)

    if args.stills:
        out_dir = os.path.join(args.story, "stills")
        os.makedirs(out_dir, exist_ok=True)
        for tok in args.stills.split(","):
            tok = tok.strip()
            if not tok:
                continue
            t_sec = float(tok)
            f_num = max(sc.frame_start, min(sc.frame_end, int(round(t_sec * sc.render.fps)) + 1))
            sc.frame_set(f_num)
            sc.render.filepath = os.path.join(out_dir, f"still_{f_num:04d}_{t_sec:05.2f}s.jpg")
            bpy.ops.render.render(write_still=True)
    else:
        out_dir = os.path.join(args.story, "frames")
        os.makedirs(out_dir, exist_ok=True)
        if args.start is not None:
            sc.frame_start = args.start
        if args.end is not None:
            sc.frame_end = args.end
        sc.render.filepath = os.path.join(out_dir, "####.jpg")
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
