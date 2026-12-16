"""cast.py: Original low-poly blocky toy-block characters & props for Sound Town (rule-world-studio).

100% original geometric toy characters (beveled cube heads, rosy-cheek vector faces, saturated
color-blocked outfits, handheld props). Zero third-party game IP, names, faces, logos, or skins.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

_MAT_CACHE = {}


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    """Convert #RRGGBB sRGB hex to true linear RGB for rich saturated Standard-view renders."""
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i : i + 2], 16) / 255.0) for i in (0, 2, 4))


def srgb_tuple(rgb):
    return tuple(srgb_to_linear(c) for c in rgb)


def mat_solid(name, rgb, roughness=0.52, metallic=0.0, emit=0.0, is_linear=False):
    if name in _MAT_CACHE and _MAT_CACHE[name].name in bpy.data.materials:
        return _MAT_CACHE[name]
    lin = rgb if is_linear else srgb_tuple(rgb)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    if emit > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    _MAT_CACHE[name] = m
    return m


def mat_image(name, img_path, emit=0.16, roughness=0.45):
    key = f"IMG_{name}_{os.path.basename(img_path)}"
    if key in _MAT_CACHE and _MAT_CACHE[key].name in bpy.data.materials:
        return _MAT_CACHE[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit > 0 and "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _MAT_CACHE[key] = m
    return m


def make_bevel_box(name, size, loc, mat, bevel=0.04, rot=(0, 0, 0), parent=None):
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.28), segments=2, affect="EDGES")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler(rot, "XYZ")
    ob.data.materials.append(mat)
    if parent is not None:
        bpy.context.view_layer.update()
        ob.parent = parent
    return ob


def make_cyl(name, radius, depth, loc, mat, rot=(0, 0, 0), segs=16, parent=None):
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler(rot, "XYZ")
    ob.data.materials.append(mat)
    if parent is not None:
        bpy.context.view_layer.update()
        ob.parent = parent
    return ob


def make_face_plane(name, w, h, loc, img_path, emit=0.14, parent=None):
    """Flat front-facing (-Y) UV-mapped plane for crisp 2D faces or signs."""
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm = bmesh.new()
    v0 = bm.verts.new((-w * 0.5, 0.0, -h * 0.5))
    v1 = bm.verts.new((w * 0.5, 0.0, -h * 0.5))
    v2 = bm.verts.new((w * 0.5, 0.0, h * 0.5))
    v3 = bm.verts.new((-w * 0.5, 0.0, h * 0.5))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.verify()
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.data.materials.append(mat_image(name, img_path, emit=emit, roughness=0.45))
    if parent is not None:
        bpy.context.view_layer.update()
        ob.parent = parent
    return ob


def make_prop(kind, name, loc, parent=None):
    """Build bright readable low-poly handheld props for Sound Town."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(loc)
    if parent is not None:
        bpy.context.view_layer.update()
        root.parent = parent

    if kind == "book":
        m_cov = mat_solid("BookBlue", (0.16, 0.44, 0.86), roughness=0.45)
        m_pg = mat_solid("BookPages", (0.98, 0.96, 0.90), roughness=0.65)
        make_bevel_box(name + "_cov", (0.28, 0.08, 0.34), (0, 0, 0.14), m_cov, bevel=0.015, parent=root)
        make_bevel_box(name + "_pg", (0.25, 0.06, 0.31), (0.02, 0, 0.14), m_pg, bevel=0.008, parent=root)
    elif kind == "open_book":
        m_cov = mat_solid("BookGreen", (0.14, 0.62, 0.36), roughness=0.45)
        m_pg = mat_solid("BookPages", (0.99, 0.97, 0.92), roughness=0.60)
        make_bevel_box(name + "_l", (0.22, 0.28, 0.04), (-0.11, 0, 0.02), m_cov, bevel=0.008, rot=(0, math.radians(-14), 0), parent=root)
        make_bevel_box(name + "_r", (0.22, 0.28, 0.04), (0.11, 0, 0.02), m_cov, bevel=0.008, rot=(0, math.radians(14), 0), parent=root)
        make_bevel_box(name + "_pl", (0.20, 0.25, 0.03), (-0.10, 0, 0.05), m_pg, bevel=0.005, rot=(0, math.radians(-14), 0), parent=root)
        make_bevel_box(name + "_pr", (0.20, 0.25, 0.03), (0.10, 0, 0.05), m_pg, bevel=0.005, rot=(0, math.radians(14), 0), parent=root)
        # Mid-flip white page sticking up!
        make_bevel_box(name + "_flip", (0.18, 0.24, 0.015), (0.02, 0, 0.12), m_pg, bevel=0.003, rot=(0, math.radians(-58), 0), parent=root)
    elif kind == "phone":
        m_ph = mat_solid("PhoneBlk", (0.10, 0.12, 0.16), roughness=0.25, metallic=0.6)
        m_scr = mat_solid("PhoneScr", (0.35, 0.85, 1.0), roughness=0.15, emit=1.6)
        make_bevel_box(name + "_b", (0.14, 0.03, 0.24), (0, 0, 0.10), m_ph, bevel=0.01, parent=root)
        make_bevel_box(name + "_s", (0.11, 0.015, 0.19), (0, -0.014, 0.10), m_scr, bevel=0.004, parent=root)
    elif kind == "bags":
        m_p1 = mat_solid("BagPink", (0.98, 0.36, 0.68), roughness=0.45)
        m_p2 = mat_solid("BagGold", (0.98, 0.78, 0.20), roughness=0.40)
        make_bevel_box(name + "_b1", (0.24, 0.14, 0.28), (-0.06, 0, 0.0), m_p1, bevel=0.02, parent=root)
        make_bevel_box(name + "_b2", (0.22, 0.14, 0.25), (0.10, -0.05, -0.02), m_p2, bevel=0.02, parent=root)
    elif kind == "chips":
        m_ch = mat_solid("ChipsRed", (0.94, 0.22, 0.18), roughness=0.40)
        m_st = mat_solid("ChipsYel", (0.98, 0.84, 0.16), roughness=0.45)
        make_bevel_box(name + "_bag", (0.24, 0.12, 0.30), (0, 0, 0.12), m_ch, bevel=0.03, parent=root)
        make_bevel_box(name + "_str", (0.25, 0.13, 0.08), (0, 0, 0.14), m_st, bevel=0.01, parent=root)
    elif kind == "rattle":
        m_g = mat_solid("GoldProp", (0.98, 0.78, 0.14), roughness=0.20, metallic=0.88)
        make_cyl(name + "_h", 0.035, 0.22, (0, 0, 0.06), m_g, parent=root)
        make_bevel_box(name + "_top", (0.14, 0.14, 0.14), (0, 0, 0.20), m_g, bevel=0.05, parent=root)
    elif kind == "cup":
        m_r = mat_solid("PartyCup", (0.92, 0.16, 0.24), roughness=0.35)
        make_cyl(name + "_c", 0.08, 0.18, (0, 0, 0.09), m_r, parent=root)
    elif kind == "menu":
        m_m = mat_solid("MenuRed", (0.72, 0.16, 0.20), roughness=0.50)
        m_p = mat_solid("BookPages", (0.99, 0.97, 0.92), roughness=0.60)
        make_bevel_box(name + "_m", (0.30, 0.04, 0.36), (0, 0, 0.14), m_m, bevel=0.01, parent=root)
        make_bevel_box(name + "_p", (0.25, 0.02, 0.30), (0, -0.02, 0.14), m_p, bevel=0.005, parent=root)
    return root


def build_character(name, shirt_hex, pants_hex, loc, face_path, scale=1.0, yaw_deg=0.0,
                    hat=None, hair_hex=None, prop=None, badge=False,
                    arm_l_deg=(0, 0, 0), arm_r_deg=(0, 0, 0), head_deg=(0, 0, 0)):
    """Build one clean original toy-block character at loc."""
    root = bpy.data.objects.new(f"Char_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(loc)
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.scale = (scale, scale, scale)

    m_skin = mat_solid("ToySkin", (0.99, 0.85, 0.70), roughness=0.52)
    m_shirt = mat_solid(f"Shirt_{name}", hex_rgb(shirt_hex), roughness=0.52, is_linear=True)
    m_pants = mat_solid(f"Pants_{name}", hex_rgb(pants_hex), roughness=0.60, is_linear=True)
    m_shoe = mat_solid("ShoeDark", (0.16, 0.18, 0.24), roughness=0.48)

    make_bevel_box(f"{name}_leg_l", (0.23, 0.24, 0.62), (-0.15, 0, 0.36), m_pants, bevel=0.04, parent=root)
    make_bevel_box(f"{name}_leg_r", (0.23, 0.24, 0.62), (0.15, 0, 0.36), m_pants, bevel=0.04, parent=root)
    make_bevel_box(f"{name}_shoe_l", (0.24, 0.30, 0.10), (-0.15, -0.03, 0.05), m_shoe, bevel=0.03, parent=root)
    make_bevel_box(f"{name}_shoe_r", (0.24, 0.30, 0.10), (0.15, -0.03, 0.05), m_shoe, bevel=0.03, parent=root)

    make_bevel_box(f"{name}_torso", (0.58, 0.34, 0.66), (0, 0, 1.01), m_shirt, bevel=0.06, parent=root)
    if badge:
        m_b = mat_solid("HeroTag", (0.98, 0.98, 1.0), roughness=0.45)
        make_bevel_box(f"{name}_tag", (0.18, 0.03, 0.12), (0.13, -0.175, 1.12), m_b, bevel=0.006, parent=root)

    # Arms pivoted at shoulders
    arm_l_piv = bpy.data.objects.new(f"{name}_armL_piv", None)
    bpy.context.scene.collection.objects.link(arm_l_piv)
    arm_l_piv.location = Vector((-0.41, 0, 1.26))
    arm_l_piv.rotation_euler = Euler([math.radians(a) for a in arm_l_deg], "XYZ")
    bpy.context.view_layer.update()
    arm_l_piv.parent = root
    make_bevel_box(f"{name}_arm_l", (0.20, 0.22, 0.56), (0, 0, -0.22), m_shirt, bevel=0.05, parent=arm_l_piv)
    make_bevel_box(f"{name}_hand_l", (0.17, 0.17, 0.14), (0, 0, -0.52), m_skin, bevel=0.04, parent=arm_l_piv)

    arm_r_piv = bpy.data.objects.new(f"{name}_armR_piv", None)
    bpy.context.scene.collection.objects.link(arm_r_piv)
    arm_r_piv.location = Vector((0.41, 0, 1.26))
    arm_r_piv.rotation_euler = Euler([math.radians(a) for a in arm_r_deg], "XYZ")
    bpy.context.view_layer.update()
    arm_r_piv.parent = root
    make_bevel_box(f"{name}_arm_r", (0.20, 0.22, 0.56), (0, 0, -0.22), m_shirt, bevel=0.05, parent=arm_r_piv)
    make_bevel_box(f"{name}_hand_r", (0.17, 0.17, 0.14), (0, 0, -0.52), m_skin, bevel=0.04, parent=arm_r_piv)

    if prop:
        p_ob = make_prop(prop, f"{name}_prop", (-0.05, -0.15, -0.58), parent=arm_r_piv)
        p_ob.scale = (1.28, 1.28, 1.28)

    head_piv = bpy.data.objects.new(f"{name}_head_piv", None)
    bpy.context.scene.collection.objects.link(head_piv)
    head_piv.location = Vector((0, 0, 1.38))
    head_piv.rotation_euler = Euler([math.radians(a) for a in head_deg], "XYZ")
    bpy.context.view_layer.update()
    head_piv.parent = root

    make_bevel_box(f"{name}_head", (0.56, 0.52, 0.54), (0, 0, 0.27), m_skin, bevel=0.10, parent=head_piv)
    make_face_plane(f"{name}_face", 0.44, 0.44, (0, -0.264, 0.27), face_path, parent=head_piv)

    if hair_hex:
        m_hair = mat_solid(f"Hair_{name}", hex_rgb(hair_hex), roughness=0.62, is_linear=True)
        make_bevel_box(f"{name}_hair_top", (0.60, 0.56, 0.16), (0, 0.02, 0.52), m_hair, bevel=0.05, parent=head_piv)
        make_bevel_box(f"{name}_hair_back", (0.58, 0.14, 0.34), (0, 0.22, 0.34), m_hair, bevel=0.04, parent=head_piv)

    if hat == "spiky":
        m_h = mat_solid("SpikyBrown", hex_rgb(hair_hex or "#8B5228"), roughness=0.58, is_linear=True)
        for ox in (-0.16, 0.0, 0.16):
            make_bevel_box(f"{name}_sp_{ox:.2f}", (0.14, 0.18, 0.16), (ox, -0.08, 0.60), m_h, bevel=0.03, rot=(0, 0, 0), parent=head_piv)
    elif hat == "beanie":
        m_b = mat_solid("GreenBeanie", (0.10, 0.62, 0.36), roughness=0.62)
        m_w = mat_solid("BeanieBand", (0.95, 0.96, 0.98), roughness=0.55)
        make_bevel_box(f"{name}_btop", (0.60, 0.56, 0.24), (0, 0, 0.56), m_b, bevel=0.09, parent=head_piv)
        make_bevel_box(f"{name}_bband", (0.62, 0.58, 0.08), (0, 0, 0.46), m_w, bevel=0.02, parent=head_piv)
    elif hat == "headband":
        m_r = mat_solid("GymBandRed", (0.92, 0.16, 0.20), roughness=0.45)
        make_bevel_box(f"{name}_hb", (0.60, 0.56, 0.10), (0, 0, 0.46), m_r, bevel=0.02, parent=head_piv)
    elif hat == "glasses":
        m_g = mat_solid("MayorGold", (0.96, 0.78, 0.18), roughness=0.25, metallic=0.85)
        make_bevel_box(f"{name}_gl", (0.16, 0.04, 0.12), (-0.12, -0.28, 0.30), m_g, bevel=0.015, parent=head_piv)
        make_bevel_box(f"{name}_gr", (0.16, 0.04, 0.12), (0.12, -0.28, 0.30), m_g, bevel=0.015, parent=head_piv)
    elif hat == "hairband":
        m_y = mat_solid("LaughBandYel", (0.98, 0.84, 0.16), roughness=0.38)
        make_bevel_box(f"{name}_yb", (0.62, 0.14, 0.12), (0, -0.02, 0.58), m_y, bevel=0.03, parent=head_piv)
    elif hat == "curl":
        m_y = mat_solid("BabyCurl", (0.98, 0.82, 0.24), roughness=0.48)
        make_bevel_box(f"{name}_curl", (0.14, 0.14, 0.14), (0, -0.08, 0.58), m_y, bevel=0.05, parent=head_piv)

    return {"root": root, "arm_l": arm_l_piv, "arm_r": arm_r_piv, "head": head_piv}
