"""characters.py: 100% original blocky humanoid rigs (Left Target 'Rory' & Right Range Shooter 'Grit').

Matches the exact blocky humanoid proportions and screen scale of the studio armor-test format
with completely original characters, faces, hair, headgear, and outfits:
  - Rory (Left Target): warm tan skin, sculpted messy auburn hair, forest-sage utility shirt,
    charcoal slate trousers, brown lace boots, 6-expression reactive UV face atlas.
  - Grit (Right Range Shooter): warm olive-tan human range operator,
    tactical headset + orange safety visor goggles, sand-khaki range vest over charcoal sleeves.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler
import studio


def _make_pbr(name, hex_col, metallic=0.0, roughness=0.65, bump_str=0.04):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = studio.hex_to_linear_rgba(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    if bump_str > 0.0:
        tc = N.new("ShaderNodeTexCoord")
        ns = N.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 32.0
        ns.inputs["Detail"].default_value = 4.0
        bmp = N.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_str
        L.new(tc.outputs["Object"], ns.inputs["Vector"])
        L.new(ns.outputs["Fac"], bmp.inputs["Height"])
        L.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_box(name, sx, sy, sz, center=(0, 0, 0), bevel=0.008, mat=None):
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + center[0]
        v.co.y = v.co.y * sy + center[1]
        v.co.z = v.co.z * sz + center[2]
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(sx, sy, sz) * 0.18),
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def _make_uv_plane(name, w, h, mat, loc=(0, 0, 0)):
    """Front-facing UV quad facing -Y (toward camera) for crisp reactive character face."""
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = w * 0.5, h * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat)
    return ob


def _attach(child, parent):
    bpy.context.view_layer.update()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


def _make_empty(name, loc=(0, 0, 0), parent=None):
    em = bpy.data.objects.new(name, None)
    em.empty_display_size = 0.12
    bpy.context.scene.collection.objects.link(em)
    em.location = Vector(loc)
    if parent is not None:
        _attach(em, parent)
    return em


def _mat_face_atlas(name, atlas_path, panels=6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.name = "FACE_MAP"
    mp.inputs["Scale"].default_value = (1.0 / float(panels), 1.0, 1.0)
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    L.new(tc.outputs["UV"], mp.inputs["Vector"])

    tex = N.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(atlas_path, check_existing=True)
    tex.extension = "CLIP"
    tex.interpolation = "Closest"
    L.new(mp.outputs["Vector"], tex.inputs["Vector"])

    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    L.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    out = N.new("ShaderNodeOutputMaterial")
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def generate_face_atlases(out_dir):
    """Generate crisp stylized face sprite sheets for Rory (6 expressions) and Grit (2 expressions)."""
    from PIL import Image, ImageDraw

    os.makedirs(out_dir, exist_ok=True)
    rory_path = os.path.join(out_dir, "rory_faces.png")
    grit_path = os.path.join(out_dir, "grit_faces.png")

    # ---- Rory (6 panels: calm, nervous, shocked, dizzy, smug, confused) ----
    pw, ph = 256, 256
    skin = (232, 180, 140)
    skin_shade = (206, 150, 110)
    hair = (78, 42, 24)
    white = (252, 252, 255)
    iris = (46, 86, 124)
    pupil = (18, 22, 28)
    brow = (68, 36, 22)
    mouth_dark = (88, 42, 36)
    blush = (224, 134, 118)

    img = Image.new("RGB", (pw * 6, ph), skin)

    def draw_rory(idx, fn):
        p = Image.new("RGB", (pw, ph), skin)
        d = ImageDraw.Draw(p)
        # Subtle warm blocky cheeks & nose bridge (original stylized look)
        d.rectangle([0, 0, pw, 40], fill=hair)  # forehead hairline
        d.rectangle([0, 0, 26, 76], fill=hair)  # left sideburn
        d.rectangle([pw - 26, 0, pw, 76], fill=hair)  # right sideburn
        d.polygon([(26, 40), (112, 40), (92, 64), (26, 56)], fill=hair)  # swept fringe
        d.rectangle([114, 142, 142, 162], fill=skin_shade)  # crisp blocky nose
        d.rectangle([28, 148, 62, 166], fill=blush)
        d.rectangle([pw - 62, 148, pw - 28, 166], fill=blush)
        fn(d)
        img.paste(p, (idx * pw, 0))

    # 0: calm (looking slightly right toward shooter)
    def f_calm(d):
        d.rectangle([42, 82, 102, 94], fill=brow)
        d.rectangle([154, 82, 214, 94], fill=brow)
        # Eyes looking right
        d.rectangle([44, 102, 102, 138], fill=white)
        d.rectangle([72, 106, 100, 136], fill=iris)
        d.rectangle([82, 114, 96, 130], fill=pupil)
        d.rectangle([154, 102, 212, 138], fill=white)
        d.rectangle([182, 106, 210, 136], fill=iris)
        d.rectangle([192, 114, 206, 130], fill=pupil)
        # Calm neutral mouth
        d.rectangle([98, 190, 158, 202], fill=mouth_dark)

    # 1: nervous (raised brows, wide glancing eyes, tense mouth)
    def f_nervous(d):
        d.line([(42, 84), (102, 72)], fill=brow, width=11)
        d.line([(154, 72), (214, 84)], fill=brow, width=11)
        d.rectangle([42, 98, 104, 142], fill=white)
        d.rectangle([76, 106, 102, 136], fill=iris)
        d.rectangle([86, 114, 98, 128], fill=pupil)
        d.rectangle([152, 98, 214, 142], fill=white)
        d.rectangle([186, 106, 212, 136], fill=iris)
        d.rectangle([196, 114, 208, 128], fill=pupil)
        # Tense grit-teeth mouth
        d.rectangle([90, 186, 166, 206], fill=mouth_dark)
        d.rectangle([96, 192, 160, 200], fill=white)

    # 2: shocked (huge wide eyes, open O mouth)
    def f_shocked(d):
        d.line([(40, 74), (100, 64)], fill=brow, width=12)
        d.line([(156, 64), (216, 74)], fill=brow, width=12)
        d.rectangle([38, 92, 106, 148], fill=white)
        d.rectangle([68, 110, 92, 132], fill=pupil)
        d.rectangle([150, 92, 218, 148], fill=white)
        d.rectangle([180, 110, 204, 132], fill=pupil)
        d.rounded_rectangle([96, 178, 160, 224], radius=14, fill=mouth_dark)

    # 3: dizzy (cartoon X_X stunned eyes + wavy stunned mouth — zero blood!)
    def f_dizzy(d):
        d.line([(44, 78), (100, 88)], fill=brow, width=11)
        d.line([(156, 88), (212, 78)], fill=brow, width=11)
        for cx in (72, 184):
            d.line([(cx - 24, 100), (cx + 24, 144)], fill=pupil, width=12)
            d.line([(cx + 24, 100), (cx - 24, 144)], fill=pupil, width=12)
        # Wavy stunned mouth
        pts = [(84, 198), (104, 186), (128, 202), (152, 186), (172, 198)]
        d.line(pts, fill=mouth_dark, width=11, joint="curve")

    # 4: smug (confident tilted grin after Iron Armor stops bullets)
    def f_smug(d):
        d.line([(44, 84), (102, 92)], fill=brow, width=11)
        d.line([(154, 92), (212, 80)], fill=brow, width=11)
        d.rectangle([44, 108, 102, 136], fill=white)
        d.rectangle([70, 110, 96, 134], fill=iris)
        d.rectangle([80, 116, 92, 128], fill=pupil)
        d.rectangle([154, 108, 212, 136], fill=white)
        d.rectangle([180, 110, 206, 134], fill=iris)
        d.rectangle([190, 116, 202, 128], fill=pupil)
        # Confident smirk
        d.line([(94, 196), (132, 198), (168, 182)], fill=mouth_dark, width=11, joint="curve")

    # 5: confused (looking down at shattered diamond shards)
    def f_confused(d):
        d.line([(42, 86), (102, 76)], fill=brow, width=11)
        d.line([(154, 82), (214, 90)], fill=brow, width=11)
        d.rectangle([44, 100, 102, 142], fill=white)
        d.rectangle([62, 120, 88, 140], fill=iris)
        d.rectangle([70, 126, 82, 138], fill=pupil)
        d.rectangle([154, 100, 212, 142], fill=white)
        d.rectangle([172, 120, 198, 140], fill=iris)
        d.rectangle([180, 126, 192, 138], fill=pupil)
        d.rounded_rectangle([110, 188, 146, 212], radius=8, fill=mouth_dark)

    for i, fn in enumerate((f_calm, f_nervous, f_shocked, f_dizzy, f_smug, f_confused)):
        draw_rory(i, fn)
    img.save(rory_path)

    # ---- Grit (2 panels: focused aim, calm neutral) ----
    g_skin = (208, 164, 126)
    g_shade = (182, 136, 98)
    g_brow = (52, 44, 38)
    g_img = Image.new("RGB", (pw * 2, ph), g_skin)

    def draw_grit(idx, squinting=True):
        p = Image.new("RGB", (pw, ph), g_skin)
        d = ImageDraw.Draw(p)
        d.rectangle([0, 0, pw, 32], fill=(48, 54, 64))  # dark tactical cap trim
        d.rectangle([116, 140, 140, 162], fill=g_shade)
        if squinting:
            d.line([(42, 88), (104, 98)], fill=g_brow, width=12)
            d.line([(152, 98), (214, 88)], fill=g_brow, width=12)
            d.rectangle([44, 106, 102, 132], fill=white)
            d.rectangle([48, 110, 74, 130], fill=(42, 48, 56))
            d.rectangle([154, 106, 212, 132], fill=white)
            d.rectangle([158, 110, 184, 130], fill=(42, 48, 56))
            d.rectangle([98, 190, 158, 200], fill=(78, 46, 36))
        else:
            d.rectangle([42, 84, 102, 94], fill=g_brow)
            d.rectangle([154, 84, 214, 94], fill=g_brow)
            d.rectangle([44, 102, 102, 136], fill=white)
            d.rectangle([50, 108, 76, 132], fill=(42, 48, 56))
            d.rectangle([154, 102, 212, 136], fill=white)
            d.rectangle([160, 108, 186, 132], fill=(42, 48, 56))
            d.rectangle([102, 192, 154, 200], fill=(78, 46, 36))
        g_img.paste(p, (idx * pw, 0))

    draw_grit(0, True)
    draw_grit(1, False)
    g_img.save(grit_path)
    return rory_path, grit_path


def set_face(face_mat, frame, panel_idx, total_panels=6):
    """Switch UV expression panel cleanly on exact frame (CONSTANT interpolation)."""
    nt = face_mat.node_tree
    mp = nt.nodes["FACE_MAP"]
    u_off = float(panel_idx) / float(total_panels)
    studio.key_node_const(nt, mp.inputs["Location"], "default_value", frame, (u_off, 0.0, 0.0))


def build_rory(face_atlas_path, location=(-0.74, 0.0, 0.0), yaw_deg=14.0):
    """Build left blocky target character 'Rory' (100% original skin, hair, sage shirt, slate pants)."""
    m_skin = _make_pbr("RorySkin", "#E8B48C", roughness=0.72, bump_str=0.02)
    m_hair = _make_pbr("RoryHair", "#4E2A18", roughness=0.78, bump_str=0.08)
    m_shirt = _make_pbr("RoryShirt", "#3A6B50", roughness=0.82, bump_str=0.06)
    m_collar = _make_pbr("RoryCollar", "#D6CCBA", roughness=0.82, bump_str=0.04)
    m_pants = _make_pbr("RoryPants", "#353C4A", roughness=0.84, bump_str=0.06)
    m_boot = _make_pbr("RoryBoot", "#5E3A24", roughness=0.68, bump_str=0.05)
    m_belt = _make_pbr("RoryBelt", "#2B201A", roughness=0.55, bump_str=0.04)
    m_face = _mat_face_atlas("RoryFaceMat", face_atlas_path, panels=6)

    # Build in neutral origin pose first (clean parenting), then move root at the end!
    root = _make_empty("Rory_Root", (0.0, 0.0, 0.0))
    pelvis = _make_empty("Rory_Pelvis", (0.0, 0.0, 0.68), root)
    torso_piv = _make_empty("Rory_TorsoPiv", (0.0, 0.0, 0.68), root)
    head_piv = _make_empty("Rory_HeadPiv", (0.0, 0.0, 1.34), torso_piv)
    arm_l_piv = _make_empty("Rory_ArmLPiv", (-0.33, 0.0, 1.24), torso_piv)
    arm_r_piv = _make_empty("Rory_ArmRPiv", (0.33, 0.0, 1.24), torso_piv)
    leg_l_piv = _make_empty("Rory_LegLPiv", (-0.115, 0.0, 0.68), pelvis)
    leg_r_piv = _make_empty("Rory_LegRPiv", (0.115, 0.0, 0.68), pelvis)

    # Legs (pants + boots)
    for side, lp in (("L", leg_l_piv), ("R", leg_r_piv)):
        sx = -0.115 if side == "L" else 0.115
        pant = _make_box(f"Rory_Leg{side}", 0.215, 0.225, 0.50, center=(sx, 0.0, 0.43), mat=m_pants)
        boot = _make_box(f"Rory_Boot{side}", 0.225, 0.255, 0.18, center=(sx, -0.015, 0.09), mat=m_boot)
        _attach(pant, lp)
        _attach(boot, lp)

    # Torso (sage utility shirt + belt + cream collar trim)
    torso = _make_box("Rory_Torso", 0.46, 0.26, 0.66, center=(0.0, 0.0, 1.01), mat=m_shirt)
    belt = _make_box("Rory_Belt", 0.475, 0.275, 0.07, center=(0.0, 0.0, 0.715), mat=m_belt)
    collar = _make_box("Rory_Collar", 0.28, 0.27, 0.05, center=(0.0, -0.005, 1.325), mat=m_collar)
    for ob in (torso, belt, collar):
        _attach(ob, torso_piv)

    # Arms (rolled sage sleeve upper + skin forearm)
    for side, ap in (("L", arm_l_piv), ("R", arm_r_piv)):
        sx = -0.33 if side == "L" else 0.33
        sleeve = _make_box(f"Rory_Sleeve{side}", 0.205, 0.215, 0.28, center=(sx, 0.0, 1.20), mat=m_shirt)
        forearm = _make_box(f"Rory_Arm{side}", 0.19, 0.195, 0.38, center=(sx, 0.0, 0.88), mat=m_skin)
        _attach(sleeve, ap)
        _attach(forearm, ap)

    # Head + UV front face + sculpted blocky hair tufts
    head = _make_box("Rory_Head", 0.45, 0.45, 0.45, center=(0.0, 0.0, 1.565), bevel=0.010, mat=m_skin)
    face_quad = _make_uv_plane("Rory_Face", 0.435, 0.435, m_face, loc=(0.0, -0.228, 1.565))
    hair_top = _make_box("Rory_HairTop", 0.48, 0.48, 0.12, center=(0.0, 0.01, 1.78), bevel=0.012, mat=m_hair)
    hair_back = _make_box("Rory_HairBack", 0.475, 0.16, 0.38, center=(0.0, 0.17, 1.58), bevel=0.010, mat=m_hair)
    hair_tuft1 = _make_box("Rory_HairTuft1", 0.22, 0.14, 0.10, center=(-0.09, -0.20, 1.80), bevel=0.010, mat=m_hair)
    hair_tuft2 = _make_box("Rory_HairTuft2", 0.18, 0.12, 0.08, center=(0.11, -0.18, 1.82), bevel=0.010, mat=m_hair)
    for ob in (head, face_quad, hair_top, hair_back, hair_tuft1, hair_tuft2):
        _attach(ob, head_piv)

    # Optional soot smudge patch on chest (shown ONLY after Leather armor tears off — cartoon hit!)
    m_soot = _make_pbr("RorySoot", "#222428", roughness=0.95, bump_str=0.10)
    soot = _make_box("Rory_ChestSoot", 0.24, 0.02, 0.22, center=(0.02, -0.132, 1.03), bevel=0.005, mat=m_soot)
    _attach(soot, torso_piv)

    rig = {
        "root": root,
        "pelvis": pelvis,
        "torso": torso_piv,
        "head": head_piv,
        "arm_l": arm_l_piv,
        "arm_r": arm_r_piv,
        "leg_l": leg_l_piv,
        "leg_r": leg_r_piv,
        "face_mat": m_face,
        "soot": soot,
        "location": Vector(location),
        "yaw_deg": yaw_deg,
    }
    return rig


def place_rig(rig):
    """Move rig root into final world location/yaw AFTER armor has been attached in bind pose."""
    rig["root"].location = rig["location"]
    rig["root"].rotation_euler = Euler((0.0, 0.0, math.radians(rig["yaw_deg"])), "XYZ")
    bpy.context.view_layer.update()


def build_grit(face_atlas_path, location=(0.74, 0.0, 0.0), yaw_deg=-26.0):
    """Build right blocky range shooter 'Grit'."""
    m_skin = _make_pbr("GritSkin", "#D0A47E", roughness=0.72, bump_str=0.02)
    m_vest = _make_pbr("GritVest", "#C8B388", roughness=0.84, bump_str=0.08)
    m_sleeve = _make_pbr("GritSleeve", "#464E5C", roughness=0.80, bump_str=0.05)
    m_pants = _make_pbr("GritPants", "#4F574A", roughness=0.85, bump_str=0.06)
    m_boot = _make_pbr("GritBoot", "#242830", roughness=0.62, bump_str=0.04)
    m_glove = _make_pbr("GritGlove", "#2A2E36", roughness=0.58, bump_str=0.04)
    m_cap = _make_pbr("GritCap", "#363D48", roughness=0.72, bump_str=0.05)
    m_orange = _make_pbr("GritOrange", "#F2741F", metallic=0.1, roughness=0.28, bump_str=0.02)
    m_visor = _make_pbr("GritVisor", "#FF9A2E", metallic=0.25, roughness=0.14, bump_str=0.01)
    m_face = _mat_face_atlas("GritFaceMat", face_atlas_path, panels=2)

    root = _make_empty("Grit_Root", (0.0, 0.0, 0.0))
    pelvis = _make_empty("Grit_Pelvis", (0.0, 0.0, 0.68), root)
    torso_piv = _make_empty("Grit_TorsoPiv", (0.0, 0.0, 0.68), root)
    head_piv = _make_empty("Grit_HeadPiv", (0.0, 0.0, 1.34), torso_piv)
    arm_l_piv = _make_empty("Grit_ArmLPiv", (-0.33, 0.0, 1.24), torso_piv)
    arm_r_piv = _make_empty("Grit_ArmRPiv", (0.33, 0.0, 1.24), torso_piv)
    leg_l_piv = _make_empty("Grit_LegLPiv", (-0.115, 0.0, 0.68), pelvis)
    leg_r_piv = _make_empty("Grit_LegRPiv", (0.115, 0.0, 0.68), pelvis)
    # Dedicated weapon mount empty parented to torso so aiming/recoil is rock-solid and clean
    weapon_piv = _make_empty("Grit_WeaponPiv", (-0.10, -0.22, 1.04), torso_piv)

    for side, lp in (("L", leg_l_piv), ("R", leg_r_piv)):
        sx = -0.115 if side == "L" else 0.115
        pant = _make_box(f"Grit_Leg{side}", 0.215, 0.225, 0.50, center=(sx, 0.0, 0.43), mat=m_pants)
        boot = _make_box(f"Grit_Boot{side}", 0.225, 0.255, 0.18, center=(sx, -0.015, 0.09), mat=m_boot)
        _attach(pant, lp)
        _attach(boot, lp)

    # Torso (khaki range vest + dark pouches + chest strap)
    torso = _make_box("Grit_Torso", 0.46, 0.26, 0.66, center=(0.0, 0.0, 1.01), mat=m_sleeve)
    vest = _make_box("Grit_Vest", 0.49, 0.295, 0.54, center=(0.0, 0.0, 1.02), mat=m_vest)
    pouch_l = _make_box("Grit_PouchL", 0.13, 0.06, 0.14, center=(-0.12, -0.16, 0.88), mat=m_cap)
    pouch_r = _make_box("Grit_PouchR", 0.13, 0.06, 0.14, center=(0.12, -0.16, 0.88), mat=m_cap)
    for ob in (torso, vest, pouch_l, pouch_r):
        _attach(ob, torso_piv)

    # Arms (tactical sleeves + dark gloves)
    for side, ap in (("L", arm_l_piv), ("R", arm_r_piv)):
        sx = -0.33 if side == "L" else 0.33
        sleeve = _make_box(f"Grit_Sleeve{side}", 0.20, 0.205, 0.46, center=(sx, 0.0, 1.09), mat=m_sleeve)
        glove = _make_box(f"Grit_Glove{side}", 0.195, 0.20, 0.18, center=(sx, 0.0, 0.77), mat=m_glove)
        _attach(sleeve, ap)
        _attach(glove, ap)

    # Head + tactical range cap + ear-pro headset + orange safety goggles on forehead
    head = _make_box("Grit_Head", 0.45, 0.45, 0.45, center=(0.0, 0.0, 1.565), bevel=0.010, mat=m_skin)
    face_quad = _make_uv_plane("Grit_Face", 0.435, 0.435, m_face, loc=(0.0, -0.228, 1.565))
    cap = _make_box("Grit_Cap", 0.48, 0.48, 0.14, center=(0.0, 0.01, 1.77), bevel=0.012, mat=m_cap)
    brim = _make_box("Grit_Brim", 0.44, 0.14, 0.04, center=(0.0, -0.27, 1.72), bevel=0.008, mat=m_cap)
    goggle_frame = _make_box("Grit_GogFrame", 0.44, 0.09, 0.11, center=(0.0, -0.24, 1.76), bevel=0.010, mat=m_cap)
    goggle_lens = _make_box("Grit_GogLens", 0.36, 0.04, 0.075, center=(0.0, -0.28, 1.76), bevel=0.006, mat=m_visor)
    ear_l = _make_box("Grit_EarL", 0.08, 0.16, 0.18, center=(-0.255, 0.0, 1.57), bevel=0.012, mat=m_cap)
    ear_r = _make_box("Grit_EarR", 0.08, 0.16, 0.18, center=(0.255, 0.0, 1.57), bevel=0.012, mat=m_cap)
    ear_ring_l = _make_box("Grit_EarRingL", 0.03, 0.11, 0.13, center=(-0.295, 0.0, 1.57), bevel=0.006, mat=m_orange)
    ear_ring_r = _make_box("Grit_EarRingR", 0.03, 0.11, 0.13, center=(0.295, 0.0, 1.57), bevel=0.006, mat=m_orange)
    for ob in (head, face_quad, cap, brim, goggle_frame, goggle_lens, ear_l, ear_r, ear_ring_l, ear_ring_r):
        _attach(ob, head_piv)

    return {
        "root": root,
        "pelvis": pelvis,
        "torso": torso_piv,
        "head": head_piv,
        "arm_l": arm_l_piv,
        "arm_r": arm_r_piv,
        "leg_l": leg_l_piv,
        "leg_r": leg_r_piv,
        "weapon": weapon_piv,
        "face_mat": m_face,
        "location": Vector(location),
        "yaw_deg": yaw_deg,
    }
