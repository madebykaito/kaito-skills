"""sets.py: 9 packed, bustling low-poly toy-town sets for a rule-world story Short (rule-world-studio).

Zero empty backgrounds or single-color voids:
  - Layered green mountains, puffy clouds (white day / dark purple night), palm & puff trees
  - Asphalt roads with dashed center marks, crosswalks, tiled plazas, colorful toy cars, benches, lamps
  - 24+ background townsfolk on outdoor plazas, mall shoppers, gymgoers, party balcony crowd, quiz spectators
  - Packed 3-story mall with 60+ product boxes on shelves, palm planters, pink LAUGH MALL face banner & bunting
  - Bright windowed modern gym with sunny hill view, wall mirrors, dumbbell racks, mats & benches
  - Multi-level night party with glowing string lights, moon, dark clouds, balloons & 12 balcony guests
  - Falling 3D colorful confetti strips for the low-angle SOUND BANK finale
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import cast


def _srgb(hex_str):
    return cast.hex_rgb(hex_str)


def _mat(name, hex_str, roughness=0.55, metallic=0.0, emit=0.0):
    return cast.mat_solid(name, _srgb(hex_str), roughness=roughness, metallic=metallic, emit=emit, is_linear=True)


def _mountain(name, loc, r, h, hex_col="#2BA84A"):
    m = _mat(f"Mtn_{hex_col}", hex_col, roughness=0.78)
    mesh = bpy.data.meshes.new(name + "_m")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=7, radius1=r, radius2=r * 0.14, depth=h)
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector((loc[0], loc[1], loc[2] + h * 0.48))
    ob.data.materials.append(m)
    return ob


def _cloud(name, loc, sx=3.2, hex_col="#FFFFFF", emit=0.35):
    mc = _mat(f"Cloud_{hex_col}", hex_col, roughness=0.90, emit=emit)
    x, y, z = loc
    cast.make_bevel_box(name + "_c1", (sx, 1.3, 0.85), (x, y, z), mc, bevel=0.35)
    cast.make_bevel_box(name + "_c2", (sx * 0.64, 1.1, 0.72), (x - sx * 0.22, y, z + 0.44), mc, bevel=0.30)
    cast.make_bevel_box(name + "_c3", (sx * 0.56, 1.0, 0.62), (x + sx * 0.26, y, z + 0.34), mc, bevel=0.25)


def _palm_tree(name, loc, scale=1.0):
    m_tr = _mat("PalmTrunk", "#945B32", roughness=0.72)
    m_lf = _mat("PalmLeaf", "#2CB844", roughness=0.55)
    x, y, z = loc
    s = scale
    cast.make_cyl(name + "_t1", 0.17 * s, 2.2 * s, (x, y, z + 1.1 * s), m_tr)
    cast.make_cyl(name + "_t2", 0.14 * s, 2.0 * s, (x + 0.12 * s, y, z + 3.0 * s), m_tr, rot=(0, math.radians(8), 0))
    for i in range(6):
        ang = i * (math.pi / 3.0)
        fx = x + (0.20 + math.cos(ang) * 0.92) * s
        fy = y + math.sin(ang) * 0.92 * s
        cast.make_bevel_box(
            f"{name}_f{i}", (1.50 * s, 0.40 * s, 0.10 * s), (fx, fy, z + 3.92 * s), m_lf, bevel=0.03 * s,
            rot=(0, math.radians(24), ang),
        )


def _puff_tree(name, loc, scale=1.0, dark=False):
    m_tr = _mat("TreeTrunk", "#7A4B28", roughness=0.75)
    m_lf = _mat("TreeDark" if dark else "TreeLeaf", "#1B5E2E" if dark else "#2DC448", roughness=0.58)
    x, y, z = loc
    s = scale
    cast.make_cyl(name + "_tr", 0.22 * s, 1.5 * s, (x, y, z + 0.75 * s), m_tr)
    cast.make_bevel_box(name + "_c1", (1.6 * s, 1.6 * s, 1.4 * s), (x, y, z + 2.0 * s), m_lf, bevel=0.40 * s)
    cast.make_bevel_box(name + "_c2", (1.1 * s, 1.1 * s, 1.0 * s), (x, y, z + 2.95 * s), m_lf, bevel=0.30 * s)


def _house(name, loc, size, wall_hex, roof_hex, lit_windows=False):
    w, d, h = size
    mw = _mat(f"Wall_{wall_hex}", wall_hex, roughness=0.62)
    mr = _mat(f"Roof_{roof_hex}", roof_hex, roughness=0.50)
    mwin = _mat("WinLit" if lit_windows else "WinSky", "#FFE57F" if lit_windows else "#9ADCF8", roughness=0.20, emit=2.2 if lit_windows else 0.15)
    cast.make_bevel_box(name + "_b", (w, d, h), (loc[0], loc[1], loc[2] + h * 0.5), mw, bevel=0.08)
    cast.make_bevel_box(name + "_r", (w + 0.35, d + 0.35, 0.38), (loc[0], loc[1], loc[2] + h + 0.18), mr, bevel=0.06)
    for ox in (-w * 0.26, w * 0.26):
        cast.make_bevel_box(f"{name}_w_{ox:.1f}", (0.82, 0.12, 0.92), (loc[0] + ox, loc[1] - d * 0.5 - 0.02, loc[2] + h * 0.56), mwin, bevel=0.03)


def _toy_car(name, loc, hex_col, yaw_deg=0.0):
    mc = _mat(f"Car_{hex_col}", hex_col, roughness=0.30)
    mwin = _mat("CarGlass", "#B8E8FF", roughness=0.15)
    mw = _mat("CarWheel", "#1C2028", roughness=0.65)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(loc)
    root.rotation_euler = Euler((0, 0, math.radians(yaw_deg)), "XYZ")
    cast.make_bevel_box(name + "_b", (1.95, 1.05, 0.52), (0, 0, 0.42), mc, bevel=0.08, parent=root)
    cast.make_bevel_box(name + "_cab", (1.05, 0.94, 0.44), (-0.08, 0, 0.86), mwin, bevel=0.08, parent=root)
    for ox in (-0.58, 0.58):
        for oy in (-0.52, 0.52):
            cast.make_cyl(f"{name}_wh_{ox:.1f}_{oy:.1f}", 0.22, 0.14, (ox, oy, 0.22), mw, rot=(math.radians(90), 0, 0), parent=root)


def _balloon_bunch(name, loc):
    cols = ["#FF4D79", "#FFD23F", "#38C8FF", "#8C54FF", "#4CE86B"]
    x, y, z = loc
    m_st = _mat("BalString", "#E8E8EE", roughness=0.5)
    cast.make_cyl(name + "_st", 0.02, 1.4, (x, y, z + 0.7), m_st)
    for i, c in enumerate(cols):
        ang = i * (2.0 * math.pi / len(cols))
        mb = _mat(f"Bal_{c}", c, roughness=0.25, emit=0.12)
        cast.make_bevel_box(f"{name}_{i}", (0.36, 0.36, 0.44), (x + math.cos(ang) * 0.22, y + math.sin(ang) * 0.22, z + 1.55 + (i % 2) * 0.22), mb, bevel=0.14)


def _bunting_line(name, p0, p1, count=11, sag=0.45):
    cols = ["#FF4D79", "#FFD23F", "#38C8FF", "#4CE86B", "#FF8C32", "#A855F7"]
    v0, v1 = Vector(p0), Vector(p1)
    for i in range(count):
        u = (i + 0.5) / float(count)
        pos = v0.lerp(v1, u)
        pos.z -= math.sin(u * math.pi) * sag
        mc = _mat(f"Bunt_{cols[i % len(cols)]}", cols[i % len(cols)], roughness=0.40, emit=0.15)
        cast.make_bevel_box(f"{name}_{i}", (0.32, 0.05, 0.38), tuple(pos), mc, bevel=0.02, rot=(0, math.radians(45), 0))


def _string_lights(name, p0, p1, count=10, sag=0.45):
    v0, v1 = Vector(p0), Vector(p1)
    m_bulb = _mat("StringBulb", "#FFF099", roughness=0.20, emit=7.0)
    for i in range(count):
        u = (i + 0.5) / float(count)
        pos = v0.lerp(v1, u)
        pos.z -= math.sin(u * math.pi) * sag
        cast.make_bevel_box(f"{name}_{i}", (0.16, 0.16, 0.16), tuple(pos), m_bulb, bevel=0.06)


def _bench(name, loc, yaw_deg=0.0):
    mw = _mat("BenchWood", "#A86634", roughness=0.65)
    ml = _mat("BenchLeg", "#2B303A", roughness=0.55)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(loc)
    root.rotation_euler = Euler((0, 0, math.radians(yaw_deg)), "XYZ")
    cast.make_bevel_box(name + "_s", (1.65, 0.52, 0.10), (0, 0, 0.46), mw, bevel=0.02, parent=root)
    cast.make_bevel_box(name + "_b", (1.65, 0.08, 0.42), (0, 0.24, 0.74), mw, bevel=0.02, parent=root)
    for ox in (-0.65, 0.65):
        cast.make_bevel_box(f"{name}_l_{ox:.1f}", (0.10, 0.48, 0.44), (ox, 0, 0.22), ml, bevel=0.02, parent=root)


def _lamp(name, loc):
    mp = _mat("LampPole", "#2E3440", roughness=0.50)
    mh = _mat("LampGlow", "#FFE88A", roughness=0.20, emit=7.0)
    x, y, z = loc
    cast.make_cyl(name + "_p", 0.075, 3.6, (x, y, z + 1.8), mp)
    cast.make_bevel_box(name + "_h", (0.38, 0.38, 0.34), (x, y, z + 3.68), mh, bevel=0.08)


def _crowd_batch(name, spots, seed=1):
    """Build dozens of lightweight colorful low-poly townsfolk merged into 4 fast meshes (1 draw call per color)."""
    rng = random.Random(seed)
    shirt_cols = ["#FF595E", "#1982C4", "#8AC926", "#FFCA3A", "#6A4C93", "#FF924C", "#2EC4B6", "#E84A98"]
    m_skin = _mat("CrowdSkin", "#FCDAB8", roughness=0.55)
    m_pants = _mat("CrowdPants", "#2E3646", roughness=0.65)
    m_hair = _mat("CrowdHair", "#4A2E1B", roughness=0.68)

    bm_skin, bm_pants, bm_hair = bmesh.new(), bmesh.new(), bmesh.new()
    shirt_bms = {c: bmesh.new() for c in shirt_cols}

    def add_box(bm, sx, sy, sz, pos, yaw=0.0):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        xf = Matrix.Translation(Vector(pos)) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.transform(bm, matrix=xf, verts=ret["verts"])

    for (x, y, z) in spots:
        s = rng.uniform(0.84, 1.02)
        yaw = rng.uniform(-0.8, 0.8)
        col = rng.choice(shirt_cols)
        add_box(bm_pants, 0.42 * s, 0.24 * s, 0.62 * s, (x, y, z + 0.31 * s), yaw)
        add_box(shirt_bms[col], 0.56 * s, 0.30 * s, 0.62 * s, (x, y, z + 0.93 * s), yaw)
        add_box(shirt_bms[col], 0.88 * s, 0.20 * s, 0.46 * s, (x, y, z + 0.95 * s), yaw)
        add_box(bm_skin, 0.48 * s, 0.46 * s, 0.48 * s, (x, y, z + 1.50 * s), yaw)
        add_box(bm_hair, 0.52 * s, 0.48 * s, 0.16 * s, (x, y, z + 1.74 * s), yaw)

    for suffix, bm, mat in [
        ("skin", bm_skin, m_skin),
        ("pants", bm_pants, m_pants),
        ("hair", bm_hair, m_hair),
    ] + [(f"sh_{i}", shirt_bms[c], _mat(f"CrowdSh_{c}", c, roughness=0.52)) for i, c in enumerate(shirt_cols)]:
        if len(bm.verts) == 0:
            bm.free()
            continue
        mesh = bpy.data.meshes.new(f"{name}_{suffix}_m")
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(f"{name}_{suffix}", mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mat)


def _confetti_batch(name, center, count=65, seed=99):
    """Colorful 3D falling confetti strips hovering across the low-angle SOUND BANK finale!"""
    rng = random.Random(seed)
    cols = ["#FF4D79", "#FFD23F", "#38C8FF", "#4CE86B", "#FF8C32", "#FFFFFF"]
    objs = []
    for ci, hex_c in enumerate(cols):
        bm = bmesh.new()
        for k in range(count // len(cols) + 2):
            x = center[0] + rng.uniform(-4.2, 4.2)
            y = center[1] + rng.uniform(-2.2, 3.2)
            z = center[2] + rng.uniform(1.0, 7.6)
            ret = bmesh.ops.create_cube(bm, size=1.0)
            rot = Euler((rng.uniform(0, 3.14), rng.uniform(0, 3.14), rng.uniform(0, 3.14)), "XYZ").to_matrix().to_4x4()
            xf = Matrix.Translation((x, y, z)) @ rot @ Matrix.Diagonal((0.18, 0.08, 0.02, 1.0))
            bmesh.ops.transform(bm, matrix=xf, verts=ret["verts"])
        mesh = bpy.data.meshes.new(f"{name}_{ci}_m")
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(f"{name}_{ci}", mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(_mat(f"Conf_{hex_c}", hex_c, roughness=0.35, emit=0.35))
        objs.append(ob)
    return objs


def build_all_sets(tex_paths):
    """Build all 9 packed, bustling Sound Town sets and return dynamic references."""
    refs = {}
    m_road = _mat("RoadGrey", "#363A44", roughness=0.82)
    m_walk = _mat("WalkCream", "#ECE8DC", roughness=0.70)
    m_grass = _mat("GrassBright", "#46C44E", roughness=0.72)
    m_white = _mat("WhiteMat", "#F8F8FA", roughness=0.48)
    m_gold = _mat("GoldMat", "#F7BE1E", roughness=0.22, metallic=0.80)
    m_gold_w = _mat("GoldWater", "#FFD226", roughness=0.14, emit=0.75)
    m_wood = _mat("WoodWarm", "#A66534", roughness=0.66)
    m_lamp = _mat("LampWarm", "#FFE88A", roughness=0.20, emit=7.0)
    m_dark_g = _mat("DarkFloor", "#262838", roughness=0.82)
    m_bank = _mat("BankCream", "#F5EEDB", roughness=0.52)

    # =========================================================================
    # SET 1: BUSTLING TOY TOWN PLAZA + SOUND BANK + SIDE MALL + CARS + CROWD (X = 0)
    # =========================================================================
    cast.make_bevel_box("S1_Grass", (56, 56, 0.4), (0, 6, -0.22), m_grass, bevel=0.0)
    # Layered green mountains behind the whole town (exact aerial silhouette!)
    _mountain("S1_M1", (-16, 24, 0), 10.5, 13.5, "#32A84C")
    _mountain("S1_M2", (0, 27, 0), 12.5, 16.0, "#2A9844")
    _mountain("S1_M3", (15, 23, 0), 10.5, 14.0, "#36B050")
    _mountain("S1_M4", (-8, 21, 0), 8.5, 10.5, "#42BE58")
    _mountain("S1_M5", (9, 21, 0), 8.2, 10.0, "#42BE58")
    # Daytime fluffy clouds + night moon & dark clouds (toggled per day/night shot!)
    _cloud("S1_C1", (-8.5, 19.0, 13.5), sx=4.6)
    _cloud("S1_C2", (7.5, 19.5, 12.8), sx=4.2)
    _cloud("S1_C3", (0.5, 22.0, 15.0), sx=5.0)
    m_moon = _mat("TownMoon", "#FFFCEB", roughness=0.20, emit=7.5)
    refs["plaza_moon"] = [
        cast.make_bevel_box("S1_Moon", (1.6, 1.6, 1.6), (-4.2, 16.0, 8.8), m_moon, bevel=0.72),
    ]
    _cloud("S1_NCl1", (-2.0, 15.5, 7.6), sx=3.6, hex_col="#3B2E78", emit=0.05)

    # Main street + cross street + dashed white lane markings + zebra crosswalk!
    cast.make_bevel_box("S1_RoadH", (44, 5.2, 0.06), (0, -0.6, 0.0), m_road, bevel=0.0)
    cast.make_bevel_box("S1_RoadV", (5.2, 24, 0.06), (-4.6, -9.5, 0.0), m_road, bevel=0.0)
    cast.make_bevel_box("S1_Plaza", (22, 11.5, 0.12), (0, 6.2, 0.02), m_walk, bevel=0.03)
    cast.make_bevel_box("S1_WalkS", (40, 4.0, 0.12), (2.0, -5.2, 0.02), m_walk, bevel=0.02)
    for ox in (-2.4, -1.2, 0.0, 1.2, 2.4):
        cast.make_bevel_box(f"S1_Cross_{ox:.1f}", (0.60, 2.8, 0.02), (ox, -0.6, 0.04), m_white, bevel=0.0)
    for oy in (-15.0, -12.0, -9.0, -6.0):
        cast.make_bevel_box(f"S1_Dash_{oy:.1f}", (0.22, 1.5, 0.02), (-4.6, oy, 0.04), m_white, bevel=0.0)
    for ox in (-12.0, -9.0, 5.5, 8.5, 11.5):
        cast.make_bevel_box(f"S1_HDash_{ox:.1f}", (1.5, 0.22, 0.02), (ox, -0.6, 0.04), m_white, bevel=0.0)

    # 4 colorful toy cars on the roads!
    _toy_car("S1_Car1", (-3.4, -7.8, 0.04), "#E63946", yaw_deg=90)
    _toy_car("S1_Car2", (-5.8, -11.5, 0.04), "#FFD23F", yaw_deg=-90)
    _toy_car("S1_Car3", (7.4, -1.4, 0.04), "#38B6FF", yaw_deg=0)
    _toy_car("S1_Car4", (-10.2, 0.4, 0.04), "#4CE86B", yaw_deg=180)

    # Grand SOUND BANK center landmark (X=0, Y=10.2)
    cast.make_bevel_box("S1_BankBase", (7.4, 4.4, 6.6), (0, 10.2, 3.3), m_bank, bevel=0.10)
    cast.make_bevel_box("S1_BankTop", (4.8, 3.4, 2.4), (0, 10.2, 7.6), m_bank, bevel=0.10)
    cast.make_cyl("S1_BankDome", 1.25, 1.5, (0, 10.2, 9.2), m_gold)
    cast.make_bevel_box("S1_BankTrim", (7.8, 4.8, 0.40), (0, 10.2, 6.6), m_gold, bevel=0.06)
    cast.make_bevel_box("S1_Door", (2.5, 0.4, 3.0), (0, 7.95, 1.5), m_dark_g, bevel=0.04)
    refs["bank_door_1m"] = cast.make_face_plane("S1_DoorSign", 2.1, 0.72, (0, 7.70, 2.55), tex_paths["sign_bank_door"], emit=0.55)
    for ox in (-3.1, 3.1):
        cast.make_cyl(f"S1_Col_{ox:.1f}", 0.25, 6.2, (ox, 7.9, 3.1), m_white)
    refs["bank_before"] = cast.make_face_plane("S1_LeadBefore", 4.8, 2.55, (0, 7.72, 4.90), tex_paths["sign_bank_before"], emit=0.45)
    refs["bank_after"] = cast.make_face_plane("S1_LeadAfter", 4.8, 2.55, (0, 7.72, 4.90), tex_paths["sign_bank_after"], emit=0.55)
    refs["confetti"] = _confetti_batch("S1_Conf", (0.0, 5.8, 1.2), count=72, seed=76)

    # Pastel LAUGH MALL building on the left side of town (visible in 0-3s aerial opener!)
    m_pink_m = _mat("SideMallPink", "#F9A8D4", roughness=0.52)
    cast.make_bevel_box("S1_MallBody", (6.8, 5.2, 5.0), (-9.8, 6.8, 2.5), m_pink_m, bevel=0.10)
    cast.make_face_plane("S1_MallSign", 5.2, 2.1, (-9.8, 4.15, 3.7), tex_paths["sign_mall_banner"], emit=0.25)

    # Golden balcony terrace on right (Mayor Click 6.15-8.85s)
    cast.make_bevel_box("S1_BalcFloor", (5.0, 2.8, 0.24), (8.2, 4.0, 0.12), m_walk, bevel=0.04)
    cast.make_bevel_box("S1_BalcRail", (5.0, 0.16, 0.14), (8.2, 2.75, 0.92), m_gold, bevel=0.03)
    cast.make_bevel_box("S1_BalcRoof", (5.4, 3.0, 0.34), (8.2, 4.0, 3.75), m_gold, bevel=0.06)
    for ox in (6.0, 8.2, 10.4):
        cast.make_cyl(f"S1_BalcCol_{ox:.1f}", 0.18, 3.6, (ox, 2.75, 1.9), m_white)

    # Colorful houses, shops, trees, benches, balloons, lamps & 24 bustling plaza townsfolk!
    _house("S1_H1", (8.8, 10.5, 0), (5.0, 3.8, 4.8), "#8ED1FC", "#2F76A8", lit_windows=True)
    _house("S1_H2", (14.4, 6.2, 0), (4.6, 3.6, 4.2), "#FFD166", "#E07A22", lit_windows=True)
    _house("S1_H3", (3.2, -9.8, 0), (5.2, 3.8, 3.8), "#A7F3D0", "#1E9E66")
    _house("S1_H4", (-11.0, -6.0, 0), (4.8, 3.6, 4.0), "#FDE68A", "#D97706")
    for loc in [(-5.4, 6.6, 0), (5.4, 6.6, 0), (-7.8, -4.4, 0), (6.2, -4.2, 0), (-1.4, -6.6, 0)]:
        _palm_tree(f"S1_P_{loc[0]:.1f}_{loc[1]:.1f}", loc)
    for loc in [(-13.8, 10.0, 0), (13.4, 11.4, 0), (8.6, -7.2, 0)]:
        _puff_tree(f"S1_T_{loc[0]:.1f}", loc)
    for lx in (-3.8, 3.8, -8.5, 8.5):
        _lamp(f"S1_L_{lx:.1f}", (lx, 2.2, 0))
    _bench("S1_B1", (-3.2, 3.6, 0.08))
    _bench("S1_B2", (3.2, 3.6, 0.08))
    _balloon_bunch("S1_Bal1", (-4.8, 4.8, 0.08))
    _balloon_bunch("S1_Bal2", (4.8, 4.8, 0.08))

    # Golden Baby Stroller on sunny sidewalk (-5.4, 2.6)
    cast.make_bevel_box("S1_StrolTub", (1.0, 0.65, 0.44), (-5.4, 2.6, 0.64), m_gold, bevel=0.06)
    cast.make_bevel_box("S1_StrolHood", (0.54, 0.65, 0.42), (-5.12, 2.6, 0.98), m_gold, bevel=0.08)
    for ox in (-5.80, -5.00):
        for oy in (2.28, 2.92):
            cast.make_cyl(f"S1_SW_{ox:.2f}_{oy:.2f}", 0.16, 0.08, (ox, oy, 0.16), m_dark_g, rot=(math.radians(90), 0, 0))

    # 24 small colorful bustling townsfolk across the plaza & sidewalks!
    plaza_crowd = [
        (-4.2, 5.2, 0.08), (-2.8, 5.6, 0.08), (-1.4, 5.8, 0.08), (1.5, 5.8, 0.08), (3.1, 5.5, 0.08), (4.6, 5.1, 0.08),
        (-6.2, 4.2, 0.08), (-3.6, 4.5, 0.08), (2.4, 4.2, 0.08), (5.0, 3.8, 0.08), (-7.2, 2.8, 0.08), (6.0, 2.4, 0.08),
        (-2.2, -3.8, 0.08), (0.8, -4.0, 0.08), (3.4, -4.2, 0.08), (-6.8, -3.8, 0.08), (5.4, -3.6, 0.08), (-8.4, 5.0, 0.08),
        (-1.8, 6.8, 0.08), (2.0, 6.9, 0.08), (-4.0, 6.5, 0.08), (4.0, 6.4, 0.08), (0.0, -5.6, 0.08), (2.6, -5.4, 0.08),
    ]
    _crowd_batch("S1_Crowd", plaza_crowd, seed=10)

    # =========================================================================
    # SET 2: SUNLIT MANSION GOLDEN HOT TUB TERRACE (X = 30 — ZERO yellow void!)
    # =========================================================================
    cast.make_bevel_box("S2_Grass", (36, 36, 0.4), (30, 4, -0.22), m_grass, bevel=0.0)
    _mountain("S2_M1", (22, 18, 0), 8.5, 10.5, "#32A84C")
    _mountain("S2_M2", (36, 19, 0), 9.5, 11.5, "#2A9844")
    _cloud("S2_C1", (26.5, 16.0, 9.2), sx=3.6)
    _cloud("S2_C2", (34.0, 16.5, 8.6), sx=3.2)
    # Sunlit cream villa patio + golden terrace rail + pastel villa facade behind
    cast.make_bevel_box("S2_Deck", (11.0, 8.5, 0.24), (30, 2.2, 0.10), m_walk, bevel=0.05)
    cast.make_bevel_box("S2_RailB", (10.8, 0.16, 0.14), (30, 6.2, 1.0), m_gold, bevel=0.03)
    for ox in (25.2, 27.6, 30.0, 32.4, 34.8):
        cast.make_cyl(f"S2_RP_{ox:.1f}", 0.07, 0.92, (ox, 6.2, 0.56), m_white)
    _house("S2_VillaL", (23.2, 7.6, 0), (5.0, 4.0, 4.6), "#FFE5B4", "#E67E22")
    _house("S2_VillaR", (36.8, 7.8, 0), (5.0, 4.0, 4.4), "#FFB5C5", "#E84A98")
    # Poolside loungers & umbrellas flanking the golden hot tub
    m_lng = _mat("LoungerCyan", "#38C8FF", roughness=0.45)
    cast.make_bevel_box("S2_LngL", (0.9, 1.8, 0.28), (26.6, 2.2, 0.34), m_lng, bevel=0.05)
    cast.make_bevel_box("S2_LngR", (0.9, 1.8, 0.28), (33.4, 2.2, 0.34), m_lng, bevel=0.05)
    _balloon_bunch("S2_Bal", (33.0, 4.2, 0.22))
    # Compact gleaming golden hot tub with distinct raised rim, recessed warm-gold water & foamy bubbles!
    m_rim = _mat("TubRimGold", "#E09A10", roughness=0.22, metallic=0.85)
    m_water = _mat("TubAquaGold", "#FFE36E", roughness=0.14, emit=0.45)
    cast.make_cyl("S2_TubOuter", 1.28, 1.02, (30, 2.0, 0.52), m_gold, segs=24)
    # Visible raised 3D rim ring around outer edge of tub (8 beveled rim arcs)
    for i in range(12):
        ang = i * (2.0 * math.pi / 12.0)
        cast.make_bevel_box(
            f"S2_Rim_{i}", (0.72, 0.24, 0.16),
            (30 + math.cos(ang) * 1.18, 2.0 + math.sin(ang) * 1.18, 1.05),
            m_rim, bevel=0.05, rot=(0, 0, ang + math.pi * 0.5),
        )
    cast.make_cyl("S2_TubWater", 1.08, 0.12, (30, 2.0, 0.94), m_water, segs=24)
    m_bub = _mat("TubBubble", "#FFFFFF", roughness=0.22, emit=0.25)
    for i in range(10):
        ang = i * (2.0 * math.pi / 10.0)
        r_b = 0.72 if i % 2 == 0 else 0.92
        cast.make_bevel_box(f"S2_Bub_{i}", (0.22, 0.22, 0.14), (30 + math.cos(ang) * r_b, 2.0 + math.sin(ang) * r_b, 1.02), m_bub, bevel=0.07)
    _palm_tree("S2_P1", (26.2, 5.2, 0))
    _palm_tree("S2_P2", (33.8, 5.2, 0))
    _puff_tree("S2_T1", (30.2, 10.5, 0), scale=1.25)

    # =========================================================================
    # SET 3: PACKED 3-STORY PASTEL SHOPPING MALL (X = 60 — shelves, palms, sign, shoppers!)
    # =========================================================================
    m_tile1 = _mat("MallTileA", "#F7F1E8", roughness=0.35)
    m_tile2 = _mat("MallTileB", "#FCE2EE", roughness=0.35)
    m_mall_w = _mat("MallCream", "#F8ECE6", roughness=0.52)
    m_rail = _mat("MallRail", "#38C2D8", roughness=0.28)
    cast.make_bevel_box("S3_Floor", (22, 22, 0.4), (60, 2, -0.20), m_tile1, bevel=0.0)
    # Checkered pastel atrium floor tiles
    for tx in range(-4, 5):
        for ty in range(-3, 5):
            if (tx + ty) % 2 == 0:
                cast.make_bevel_box(f"S3_T_{tx}_{ty}", (1.6, 1.6, 0.03), (60 + tx * 1.6, ty * 1.6, 0.015), m_tile2, bevel=0.0)
    cast.make_bevel_box("S3_BackWall", (20, 1.0, 11.5), (60, 8.2, 5.75), m_mall_w, bevel=0.04)
    # Giant pink LAUGH MALL overhead sign with our own cute smiling face emblem!
    cast.make_face_plane("S3_MallBanner", 6.2, 2.45, (60, 6.2, 6.75), tex_paths["sign_mall_banner"], emit=0.25)
    _bunting_line("S3_Bunt", (53.5, 3.6, 5.6), (66.5, 3.6, 5.6), count=11, sag=0.55)

    # 3 levels of brightly stocked shops with 60+ tiny colorful product boxes on shelves!
    prod_cols = ["#FF4D79", "#FFD23F", "#38C8FF", "#4CE86B", "#A855F7", "#FF8C32", "#FFFFFF"]
    rng_m = random.Random(33)
    for level in range(2):
        z_fl = level * 2.65
        cast.make_bevel_box(f"S3_Balc_{level}", (18.5, 1.4, 0.24), (60, 6.8, z_fl + 0.12), m_wood, bevel=0.04)
        cast.make_bevel_box(f"S3_Rail_{level}", (18.5, 0.12, 0.44), (60, 6.18, z_fl + 0.46), m_rail, bevel=0.02)
        for j in range(5):
            sx = 54.0 + j * 3.0
            bg_c = prod_cols[(level * 5 + j) % len(prod_cols)]
            cast.make_bevel_box(f"S3_Shop_{level}_{j}", (2.5, 0.28, 2.05), (sx, 7.45, z_fl + 1.25), _mat(f"ShopBg_{bg_c}", bg_c, roughness=0.45, emit=0.14), bevel=0.04)
            # 2 shelves with 6 colorful product boxes each (= 60 product boxes!)
            for sz_off in (0.75, 1.42):
                cast.make_bevel_box(f"S3_Shf_{level}_{j}_{sz_off:.1f}", (2.2, 0.36, 0.08), (sx, 7.18, z_fl + sz_off), m_white, bevel=0.01)
                for k in range(5):
                    px = sx - 0.85 + k * 0.42
                    pc = rng_m.choice(prod_cols)
                    cast.make_bevel_box(f"S3_Pr_{level}_{j}_{sz_off:.1f}_{k}", (0.24, 0.20, 0.28), (px, 7.12, z_fl + sz_off + 0.18), _mat(f"Prod_{pc}", pc, roughness=0.35), bevel=0.02)

    # 4 indoor palm planters lining the mall walkway + 8 background shoppers!
    for px, py in [(56.4, 3.6), (63.6, 3.6), (57.2, 0.6), (62.8, 0.6)]:
        cast.make_bevel_box(f"S3_Planter_{px:.1f}_{py:.1f}", (1.1, 1.1, 0.55), (px, py, 0.28), m_white, bevel=0.06)
        _palm_tree(f"S3_P_{px:.1f}_{py:.1f}", (px, py, 0.45), scale=0.82)
    _crowd_batch("S3_Shoppers", [
        (57.8, 4.6, 0.02), (62.2, 4.8, 0.02), (55.2, 2.6, 0.02), (64.4, 2.8, 0.02),
        (58.4, 5.6, 0.02), (61.5, 5.4, 0.02), (56.6, 6.4, 2.75), (63.0, 6.4, 2.75),
    ], seed=30)

    # =========================================================================
    # SET 4: BRIGHT MODERN WINDOWED GYM (X = 90 — ZERO black void!)
    # =========================================================================
    m_gym_fl = _mat("GymFloor", "#4B5563", roughness=0.72)
    m_gym_w = _mat("GymWall", "#788496", roughness=0.60)
    m_mir = _mat("GymMirror", "#C8E6FA", roughness=0.08, metallic=0.82)
    m_led = _mat("GymLED", "#FFFFFF", roughness=0.15, emit=5.5)
    m_red = _mat("GymRed", "#E63946", roughness=0.40)
    m_blue = _mat("GymMatBlue", "#38BDF8", roughness=0.55)
    cast.make_bevel_box("S4_Floor", (20, 20, 0.4), (90, 2, -0.20), m_gym_fl, bevel=0.0)
    # Left back wall + right mirror wall with huge OPEN PANORAMIC WINDOW in center showing sunny mountains & palms!
    cast.make_bevel_box("S4_WallL", (5.5, 0.6, 6.2), (84.2, 6.2, 3.1), m_gym_w, bevel=0.04)
    cast.make_bevel_box("S4_WallR", (5.5, 0.6, 6.2), (95.8, 6.2, 3.1), m_gym_w, bevel=0.04)
    cast.make_bevel_box("S4_WinSill", (7.0, 0.7, 1.25), (90.0, 6.2, 0.62), m_gym_w, bevel=0.04)
    cast.make_bevel_box("S4_WinHead", (7.0, 0.7, 1.05), (90.0, 6.2, 5.65), m_gym_w, bevel=0.04)
    cast.make_bevel_box("S4_MirR", (3.2, 0.12, 2.8), (94.6, 5.82, 2.2), m_mir, bevel=0.04)
    # Sunny green mountains & palms visible right through the panoramic gym window!
    _mountain("S4_OutM", (90, 16, 0), 9.0, 8.5, "#32B04C")
    _palm_tree("S4_OutP1", (88.4, 8.8, 0), scale=0.95)
    _palm_tree("S4_OutP2", (91.8, 9.2, 0), scale=0.95)
    _cloud("S4_OutC", (90.0, 14.5, 7.6), sx=3.6)
    # Striped overhead LED bars
    for ox in (-3.6, -1.2, 1.2, 3.6):
        cast.make_bevel_box(f"S4_LED_{ox:.1f}", (0.28, 9.0, 0.10), (90 + ox, 2.0, 5.2), m_led, bevel=0.02)
    # Colorful exercise mats, red weight bench, dumbbell rack, and squat barbell!
    cast.make_bevel_box("S4_Mat1", (1.6, 2.4, 0.05), (87.6, 1.4, 0.03), m_blue, bevel=0.02)
    cast.make_bevel_box("S4_Mat2", (1.6, 2.4, 0.05), (92.6, 1.4, 0.03), m_red, bevel=0.02)
    cast.make_bevel_box("S4_Bench", (1.7, 0.62, 0.18), (87.6, 3.8, 0.58), m_red, bevel=0.04)
    cast.make_bevel_box("S4_Rack", (2.4, 0.65, 1.15), (92.8, 4.4, 0.58), m_dark_g, bevel=0.04)
    for ox in (91.9, 92.4, 92.9, 93.4):
        cast.make_cyl(f"S4_DB_{ox:.1f}", 0.14, 0.32, (ox, 4.3, 1.22), m_red, rot=(math.radians(90), 0, 0))
    cast.make_cyl("S4_Bar", 0.04, 2.3, (91.8, 2.6, 0.44), m_white, rot=(0, math.radians(90), 0))
    for ox in (90.8, 92.8):
        cast.make_cyl(f"S4_Pl_{ox:.1f}", 0.34, 0.14, (ox, 2.6, 0.44), m_red, rot=(0, math.radians(90), 0))
    _crowd_batch("S4_GymCrowd", [(87.8, 4.6, 0.02), (92.2, 4.8, 0.02), (89.4, 4.9, 0.02)], seed=40)

    # =========================================================================
    # SET 5: SUNNY TERRACOTTA HOME PORCH (X = 120)
    # =========================================================================
    m_terra = _mat("PorchTerra", "#DF743A", roughness=0.60)
    cast.make_bevel_box("S5_Grass", (32, 32, 0.4), (120, 4, -0.22), m_grass, bevel=0.0)
    _mountain("S5_M1", (114, 18, 0), 8.5, 9.5, "#32A84C")
    _mountain("S5_M2", (126, 18, 0), 8.5, 9.5, "#2A9844")
    _cloud("S5_C1", (118, 15.0, 9.0), sx=3.6)
    cast.make_bevel_box("S5_Porch", (9.0, 6.5, 0.22), (120, 2.0, 0.06), m_terra, bevel=0.03)
    _house("S5_Home", (120, 7.6, 0), (8.2, 3.6, 4.8), "#F5EAD8", "#C87850")
    _palm_tree("S5_P1", (115.0, 4.8, 0))
    _puff_tree("S5_T1", (125.2, 5.2, 0))
    cast.make_bevel_box("S5_Table", (1.6, 0.9, 0.10), (121.8, 2.0, 0.84), m_wood, bevel=0.02)
    for ox in (121.2, 122.4):
        cast.make_cyl(f"S5_Leg_{ox:.1f}", 0.05, 0.80, (ox, 2.0, 0.42), m_wood)
    for ci in range(3):
        cast.make_cyl(f"S5_Coin_{ci}", 0.09, 0.03, (121.8, 1.95, 0.91 + ci * 0.035), m_gold)

    # =========================================================================
    # SET 6: PACKED MULTI-LEVEL NIGHT PARTY (X = 150 — string lights, balcony crowd, moon!)
    # =========================================================================
    m_carpet = _mat("PartyCarpet", "#C41E3A", roughness=0.72)
    m_party_w = _mat("PartyWall", "#342854", roughness=0.65)
    cast.make_bevel_box("S6_Floor", (32, 32, 0.4), (150, 4, -0.22), m_dark_g, bevel=0.0)
    cast.make_bevel_box("S6_Carpet", (5.8, 11.0, 0.04), (150, 1.5, 0.02), m_carpet, bevel=0.0)
    # Moon + dark purple clouds + glowing overhead string lights across night sky!
    cast.make_bevel_box("S6_Moon", (1.3, 1.3, 1.3), (146.6, 15.0, 8.6), m_moon, bevel=0.58)
    _cloud("S6_NCl", (152.5, 14.5, 8.0), sx=3.8, hex_col="#3B2E78", emit=0.05)
    _string_lights("S6_Str1", (144.0, 2.2, 5.2), (156.0, 2.2, 5.2), count=11, sag=0.45)
    _string_lights("S6_Str2", (145.0, 4.6, 4.9), (155.0, 4.6, 4.9), count=9, sag=0.35)
    # 2-story party balcony packed with 12 dancing balcony guests under glowing LAUGH'S PARTY marquee!
    cast.make_bevel_box("S6_FacBot", (13.0, 2.2, 2.6), (150, 6.8, 1.3), m_party_w, bevel=0.08)
    cast.make_bevel_box("S6_BalcDeck", (13.4, 2.6, 0.24), (150, 6.2, 2.65), m_walk, bevel=0.04)
    cast.make_bevel_box("S6_BalcRail", (13.4, 0.14, 0.12), (150, 5.05, 3.35), m_gold, bevel=0.02)
    for ox in (-4.4, -2.2, 0.0, 2.2, 4.4):
        cast.make_bevel_box(f"S6_Win_{ox:.1f}", (1.3, 0.16, 1.3), (150 + ox, 5.65, 1.45), m_lamp, bevel=0.04)
    cast.make_face_plane("S6_Banner", 5.2, 1.35, (150, 5.4, 5.35), tex_paths["sign_party"], emit=1.15)
    _crowd_batch("S6_BalcCrowd", [
        (145.6, 5.6, 2.75), (146.8, 5.8, 2.75), (148.0, 5.6, 2.75), (149.1, 5.7, 2.75),
        (150.2, 5.6, 2.75), (151.3, 5.8, 2.75), (152.4, 5.6, 2.75), (153.6, 5.7, 2.75),
        (146.2, 3.6, 0.02), (147.2, 3.9, 0.02), (152.8, 3.6, 0.02), (153.8, 3.9, 0.02),
    ], seed=60)
    _balloon_bunch("S6_BalL", (147.0, 2.2, 0.02))
    _balloon_bunch("S6_BalR", (153.0, 2.2, 0.02))
    _palm_tree("S6_P1", (145.2, 4.4, 0))
    _palm_tree("S6_P2", (154.8, 4.4, 0))
    cast.make_bevel_box("S6_Table", (2.8, 1.0, 0.92), (150, 1.6, 0.46), m_wood, bevel=0.04)
    for ox in (149.1, 150.0, 150.9):
        cast.make_prop("book", f"S6_Bk_{ox:.1f}", (ox, 1.5, 0.94))
        cast.make_prop("cup", f"S6_Cp_{ox:.1f}", (ox, 1.5, 1.06))

    # =========================================================================
    # SET 7: MOONLIT QUIET PARK & WOODEN BENCH (X = 180 — zero basketball!)
    # =========================================================================
    m_park_g = _mat("ParkNightGrass", "#1D5A2D", roughness=0.78)
    m_path = _mat("ParkStonePath", "#9499A6", roughness=0.75)
    m_bush = _mat("ParkBush", "#164A26", roughness=0.75)
    m_fence = _mat("ParkFence", "#785438", roughness=0.70)
    cast.make_bevel_box("S7_Grass", (36, 36, 0.4), (180, 4, -0.22), m_park_g, bevel=0.0)
    _mountain("S7_M1", (173, 18, 0), 8.5, 9.0, "#1B4A28")
    _mountain("S7_M2", (187, 18, 0), 9.5, 10.5, "#174224")
    cast.make_bevel_box("S7_Moon", (1.4, 1.4, 1.4), (176.5, 15.0, 8.2), m_moon, bevel=0.62)
    _cloud("S7_NCl", (180.8, 14.5, 7.6), sx=3.8, hex_col="#3B2E78", emit=0.05)
    # Stone park footpath + stepping pavers + warm lit park bench + low park fence + lush shrubs!
    cast.make_bevel_box("S7_PathH", (16.0, 2.4, 0.08), (180, 1.4, 0.02), m_path, bevel=0.03)
    cast.make_bevel_box("S7_PathV", (2.4, 9.0, 0.08), (180, -2.8, 0.02), m_path, bevel=0.03)
    cast.make_bevel_box("S7_BenchPad", (3.6, 2.2, 0.09), (180.4, 3.6, 0.03), m_path, bevel=0.03)
    _bench("S7_Bench", (180.6, 3.6, 0.06))
    _lamp("S7_Lamp", (178.4, 3.8, 0.04))
    _lamp("S7_LampR", (183.6, 2.6, 0.04))
    # Low park fence & dark green park bushes/shrubs behind the bench
    cast.make_bevel_box("S7_FenceR", (12.0, 0.12, 0.12), (180, 5.2, 0.65), m_fence, bevel=0.02)
    for fx in range(175, 186, 2):
        cast.make_bevel_box(f"S7_FP_{fx}", (0.14, 0.14, 0.90), (fx, 5.2, 0.45), m_fence, bevel=0.02)
    for bx, by in [(177.2, 4.4), (182.6, 4.4), (176.2, 1.8), (183.8, 0.6), (178.8, 5.6), (181.6, 5.6)]:
        cast.make_bevel_box(f"S7_Bush_{bx:.1f}_{by:.1f}", (1.3, 1.1, 0.85), (bx, by, 0.40), m_bush, bevel=0.35)
    for loc in [(175.4, 6.2, 0), (184.6, 6.2, 0), (178.4, 7.8, 0), (182.2, 8.0, 0)]:
        _puff_tree(f"S7_T_{loc[0]:.1f}", loc, dark=True)

    # =========================================================================
    # SET 8: SUNNY OUTDOOR TOWN QUIZ STAGE + 50-0 SCOREBOARD + CROWD (X = 210)
    # =========================================================================
    m_stage = _mat("StageBlue", "#42A5F5", roughness=0.48)
    cast.make_bevel_box("S8_Grass", (36, 36, 0.4), (210, 4, -0.22), m_grass, bevel=0.0)
    _mountain("S8_M1", (202, 19, 0), 8.5, 10.0, "#32A84C")
    _mountain("S8_M2", (218, 19, 0), 9.5, 11.0, "#2A9844")
    _cloud("S8_C1", (206.5, 15.5, 9.2), sx=3.6)
    _cloud("S8_C2", (214.0, 16.0, 8.6), sx=3.2)
    cast.make_bevel_box("S8_Stage", (9.2, 5.8, 0.36), (210, 2.4, 0.16), m_stage, bevel=0.06)
    cast.make_cyl("S8_PoleL", 0.11, 4.4, (208.3, 5.4, 2.2), m_road)
    cast.make_cyl("S8_PoleR", 0.11, 4.4, (211.7, 5.4, 2.2), m_road)
    cast.make_face_plane("S8_Score", 4.4, 2.1, (210, 5.25, 3.85), tex_paths["sign_quiz"], emit=0.55)
    _bunting_line("S8_Bunt", (204.5, 3.0, 4.8), (215.5, 3.0, 4.8), count=11, sag=0.45)
    _palm_tree("S8_P1", (205.2, 5.4, 0))
    _palm_tree("S8_P2", (214.8, 5.4, 0))
    _puff_tree("S8_T1", (207.2, 8.4, 0))
    _puff_tree("S8_T2", (213.2, 8.4, 0))
    _balloon_bunch("S8_Bal1", (206.2, 2.4, 0.02))
    _balloon_bunch("S8_Bal2", (213.8, 2.4, 0.02))
    _crowd_batch("S8_Spectators", [
        (206.4, 4.2, 0.02), (207.5, 4.5, 0.02), (212.5, 4.5, 0.02), (213.6, 4.2, 0.02),
        (205.8, 1.0, 0.02), (214.2, 1.0, 0.02), (206.6, -0.4, 0.02), (213.4, -0.4, 0.02),
    ], seed=80)

    # =========================================================================
    # SET 9: WORLD'S BIGGEST GRAND LIBRARY FINALE (X = 240)
    # =========================================================================
    cast.make_bevel_box("S9_Grass", (36, 36, 0.4), (240, 4, -0.22), m_grass, bevel=0.0)
    _mountain("S9_M1", (232, 20, 0), 9.0, 10.5, "#32A84C")
    _mountain("S9_M2", (248, 20, 0), 9.5, 11.5, "#2A9844")
    _cloud("S9_C1", (236.5, 16.0, 9.5), sx=3.8)
    _cloud("S9_C2", (244.0, 16.5, 9.0), sx=3.4)
    cast.make_bevel_box("S9_Plaza", (15.0, 10.0, 0.16), (240, 2.0, 0.04), m_walk, bevel=0.04)
    cast.make_bevel_box("S9_Main", (9.2, 4.6, 5.8), (240, 8.0, 2.9), m_bank, bevel=0.10)
    cast.make_bevel_box("S9_Roof", (9.8, 5.0, 0.48), (240, 8.0, 5.95), m_gold, bevel=0.08)
    for ox in (-3.8, -1.9, 1.9, 3.8):
        cast.make_cyl(f"S9_Col_{ox:.1f}", 0.25, 5.4, (240 + ox, 5.6, 2.7), m_white)
    cast.make_face_plane("S9_Sign", 5.4, 1.85, (240, 5.45, 4.25), tex_paths["sign_library"], emit=0.28)
    bcols = ["#E63946", "#2A9D8F", "#F4A226", "#38BDF8", "#A855F7"]
    for sx in (235.0, 245.0):
        cast.make_bevel_box(f"S9_Shelf_{sx:.1f}", (1.9, 0.9, 3.6), (sx, 4.4, 1.8), m_wood, bevel=0.05)
        for rz in (0.7, 1.5, 2.3, 3.1):
            mb = _mat(f"BkRow_{rz:.1f}", bcols[int(rz * 2) % len(bcols)], roughness=0.45)
            cast.make_bevel_box(f"S9_Row_{sx:.1f}_{rz:.1f}", (1.6, 0.65, 0.42), (sx, 4.2, rz), mb, bevel=0.02)
    _palm_tree("S9_P1", (233.4, 6.2, 0))
    _palm_tree("S9_P2", (246.6, 6.2, 0))
    _balloon_bunch("S9_BalL", (236.8, 3.6, 0.08))
    _balloon_bunch("S9_BalR", (243.2, 3.6, 0.08))
    _crowd_batch("S9_Readers", [
        (236.8, 5.0, 0.08), (243.2, 5.0, 0.08), (235.2, 2.2, 0.08), (244.8, 2.2, 0.08),
    ], seed=90)

    return refs
