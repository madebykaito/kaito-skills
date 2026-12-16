"""armors_weapons.py: Sculpted 3D Leather, Iron, and Diamond armor sets + 3 generic unbranded weapons.

Every mesh is procedurally sculpted in Blender bmesh with crisp beveled plates, straps, and facets
so EEVEE catches rich metallic/crystal highlights against the pastel pink cyclorama:
  - Leather Armor: diamond-quilted stitched brown leather helmet, tunic, pauldrons + torn fall-off flap
  - Iron Armor: polished forged silver-steel knight helmet, ribbed breastplate, layered pauldrons
  - Diamond Armor: faceted cyan crystal-metal crested helmet, breastplate, pauldrons + 30 shatter shards
  - Weapons (100% generic & unbranded): Pump Shotgun, Assault Carbine, Long Anti-Materiel Sniper Rifle
  - Giant Tumbling Sniper Projectile for the iconic foreground fly-by beat
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import studio


def _set_zero_sss(bsdf):
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0


def _mat_leather():
    """Diamond-quilted stitched warm brown leather shader."""
    mat = bpy.data.materials.get("QuiltedLeatherMat")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("QuiltedLeatherMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, math.radians(45.0), math.radians(45.0))
    mp.inputs["Scale"].default_value = (14.0, 14.0, 14.0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])

    # Diamond quilted stitch pattern via Voronoi Distance to Edge
    vor = N.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 1.6
    vor.inputs["Randomness"].default_value = 0.05
    L.new(mp.outputs["Vector"], vor.inputs["Vector"])

    # Leather grain noise
    ns = N.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 42.0
    ns.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], ns.inputs["Vector"])

    # Stitch grooves darker brown, quilted pillows warmer saddle brown
    seam = N.new("ShaderNodeMapRange")
    seam.clamp = True
    seam.inputs["From Min"].default_value = 0.0
    seam.inputs["From Max"].default_value = 0.14
    seam.inputs["To Min"].default_value = 0.0
    seam.inputs["To Max"].default_value = 1.0
    L.new(vor.outputs["Distance"], seam.inputs["Value"])

    mix_col = N.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    L.new(seam.outputs["Result"], mix_col.inputs["Factor"])
    mix_col.inputs["A"].default_value = studio.hex_to_linear_rgba("#381C0C")
    mix_col.inputs["B"].default_value = studio.hex_to_linear_rgba("#7E4624")

    # Combine quilt pillow height + fine grain into bump
    m_add = N.new("ShaderNodeMath")
    m_add.operation = "MULTIPLY_ADD"
    m_add.inputs[1].default_value = 0.80
    L.new(seam.outputs["Result"], m_add.inputs[0])
    L.new(ns.outputs["Fac"], m_add.inputs[2])

    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.015
    L.new(m_add.outputs["Value"], bump.inputs["Height"])

    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.68
    _set_zero_sss(bsdf)
    L.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    out = N.new("ShaderNodeOutputMaterial")
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _mat_iron():
    """Polished forged silver-steel plate shader (crisp studio reflections, zero white bloom blobs)."""
    mat = bpy.data.materials.get("ForgedIronMat")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("ForgedIronMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    tc = N.new("ShaderNodeTexCoord")
    ns = N.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 24.0
    ns.inputs["Detail"].default_value = 5.0
    L.new(tc.outputs["Object"], ns.inputs["Vector"])

    r_map = N.new("ShaderNodeMapRange")
    r_map.inputs["From Min"].default_value = 0.2
    r_map.inputs["From Max"].default_value = 0.8
    r_map.inputs["To Min"].default_value = 0.16
    r_map.inputs["To Max"].default_value = 0.28
    L.new(ns.outputs["Fac"], r_map.inputs["Value"])

    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    L.new(ns.outputs["Fac"], bump.inputs["Height"])

    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = studio.hex_to_linear_rgba("#CDD4DE")
    bsdf.inputs["Metallic"].default_value = 0.94
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    _set_zero_sss(bsdf)
    L.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    out = N.new("ShaderNodeOutputMaterial")
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _mat_diamond():
    """Bright glossy pale-teal & silver-cyan metallic crystal shader (zero emission glow)."""
    mat = bpy.data.materials.get("DiamondCrystalMat")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("DiamondCrystalMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42

    # Bright reflective teal-aqua core -> pale silver-cyan plate edge highlights
    col_ramp = N.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.10
    col_ramp.color_ramp.elements[0].color = studio.hex_to_linear_rgba("#38B2BE")
    col_ramp.color_ramp.elements[1].position = 0.72
    col_ramp.color_ramp.elements[1].color = studio.hex_to_linear_rgba("#C8FCFF")
    L.new(lw.outputs["Facing"], col_ramp.inputs["Fac"])

    tc = N.new("ShaderNodeTexCoord")
    ns = N.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 18.0
    ns.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], ns.inputs["Vector"])

    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    L.new(ns.outputs["Fac"], bump.inputs["Height"])

    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.86
    bsdf.inputs["Roughness"].default_value = 0.20
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    _set_zero_sss(bsdf)
    L.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    out = N.new("ShaderNodeOutputMaterial")
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _simple_mat(name, hex_col, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = studio.hex_to_linear_rgba(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    _set_zero_sss(bsdf)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _box_part(bm, sx, sy, sz, center=(0, 0, 0), rot_deg=(0, 0, 0), bevel=0.010, mat_idx=0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    mat_rot = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    mat_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
    mat_trans = Matrix.Translation(Vector(center))
    xf = mat_trans @ mat_rot @ mat_scale
    bmesh.ops.transform(bm, matrix=xf, verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx
    edges = list({e for v in verts for e in v.link_edges})
    if bevel > 0.0:
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=min(bevel, min(sx, sy, sz) * 0.22),
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
        for f in bev.get("faces", []):
            f.material_index = mat_idx


def _cyl_part(bm, radius, depth, center=(0, 0, 0), rot_deg=(0, 0, 0), segs=18, mat_idx=0):
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth
    )
    verts = ret["verts"]
    mat_rot = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    mat_trans = Matrix.Translation(Vector(center))
    bmesh.ops.transform(bm, matrix=mat_trans @ mat_rot, verts=verts)
    for v in verts:
        for f in v.link_faces:
            f.material_index = mat_idx


def _finish_mesh(name, bm, mats, smooth=False):
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        ob.data.materials.append(m)
    return ob


def _attach(child, parent):
    bpy.context.view_layer.update()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


def build_leather_armor(rory_rig):
    """Tier 1: Quilted brown leather helmet, tunic, pauldrons, plus torn slump-off tunic."""
    m_lth = _mat_leather()
    m_trim = _simple_mat("LeatherTrimMat", "#381D0F", metallic=0.0, roughness=0.78)
    m_brass = _simple_mat("LeatherBrassMat", "#C89B42", metallic=0.88, roughness=0.25)

    # Helmet (open-face sculpted quilted cap wrapping top/back/sides of Rory's head)
    bm = bmesh.new()
    _box_part(bm, 0.52, 0.51, 0.14, center=(0.0, 0.01, 1.80), bevel=0.022, mat_idx=0)  # crown
    _box_part(bm, 0.53, 0.14, 0.40, center=(0.0, 0.21, 1.60), bevel=0.018, mat_idx=0)  # back flap
    _box_part(bm, 0.08, 0.42, 0.36, center=(-0.25, 0.05, 1.60), bevel=0.015, mat_idx=0)  # left cheek
    _box_part(bm, 0.08, 0.42, 0.36, center=(0.25, 0.05, 1.60), bevel=0.015, mat_idx=0)  # right cheek
    _box_part(bm, 0.52, 0.12, 0.07, center=(0.0, -0.22, 1.76), bevel=0.012, mat_idx=1)  # stitched brow band
    helmet = _finish_mesh("Armor_Leather_Helmet", bm, [m_lth, m_trim, m_brass])
    _attach(helmet, rory_rig["head"])

    # Chestplate tunic (quilted torso wrap + brass belt buckle + stitched straps)
    bm = bmesh.new()
    _box_part(bm, 0.52, 0.32, 0.58, center=(0.0, 0.0, 1.03), bevel=0.022, mat_idx=0)  # main quilted tunic
    _box_part(bm, 0.54, 0.34, 0.07, center=(0.0, 0.0, 0.77), bevel=0.010, mat_idx=1)  # waist strap
    _box_part(bm, 0.11, 0.05, 0.09, center=(0.0, -0.17, 0.77), bevel=0.008, mat_idx=2)  # brass buckle
    _box_part(bm, 0.12, 0.35, 0.12, center=(-0.18, 0.0, 1.31), bevel=0.012, mat_idx=1)  # shoulder strap L
    _box_part(bm, 0.12, 0.35, 0.12, center=(0.18, 0.0, 1.31), bevel=0.012, mat_idx=1)  # shoulder strap R
    chest = _finish_mesh("Armor_Leather_Chest", bm, [m_lth, m_trim, m_brass])
    _attach(chest, rory_rig["torso"])

    # Shoulder pauldrons attached to Rory's arms
    pauls = []
    for side, piv, sx in (("L", rory_rig["arm_l"], -0.34), ("R", rory_rig["arm_r"], 0.34)):
        bm = bmesh.new()
        _box_part(bm, 0.26, 0.27, 0.20, center=(sx, 0.0, 1.27), bevel=0.024, mat_idx=0)
        _box_part(bm, 0.27, 0.28, 0.05, center=(sx, 0.0, 1.19), bevel=0.008, mat_idx=1)
        p = _finish_mesh(f"Armor_Leather_Pauldron{side}", bm, [m_lth, m_trim])
        _attach(p, piv)
        pauls.append(p)

    # Torn/slumping diagonal leather tunic piece (peels off chest toward left floor on shotgun hit!)
    bm = bmesh.new()
    _box_part(bm, 0.44, 0.12, 0.48, center=(0.0, 0.0, 0.0), rot_deg=(12, 24, -18), bevel=0.018, mat_idx=0)
    _box_part(bm, 0.32, 0.10, 0.24, center=(-0.14, -0.04, -0.18), rot_deg=(28, 42, -10), bevel=0.014, mat_idx=1)
    torn = _finish_mesh("Armor_Leather_Torn", bm, [m_lth, m_trim])

    return {
        "helmet": helmet,
        "chest": chest,
        "pauldrons": pauls,
        "torn": torn,
        "intact": [helmet, chest] + pauls,
    }


def build_iron_armor(rory_rig):
    """Tier 2: Sculpted polished silver-steel knight helmet, articulated ribbed breastplate & pauldrons."""
    m_iron = _mat_iron()
    m_dark = _simple_mat("IronTrimMat", "#262B34", metallic=0.65, roughness=0.40)
    m_gold = _simple_mat("IronRivetMat", "#D8A842", metallic=0.92, roughness=0.22)

    # Sculpted closed-mask chrome knight helmet (our own original design: visor brow, eye slit, nasal bridge & chin guard!)
    bm = bmesh.new()
    _box_part(bm, 0.53, 0.52, 0.16, center=(0.0, 0.01, 1.81), bevel=0.032, mat_idx=0)  # armored dome
    _box_part(bm, 0.10, 0.54, 0.12, center=(0.0, 0.02, 1.91), bevel=0.018, mat_idx=0)  # central crest ridge
    _box_part(bm, 0.54, 0.12, 0.46, center=(0.0, 0.22, 1.60), bevel=0.020, mat_idx=0)  # back helm guard
    _box_part(bm, 0.09, 0.48, 0.45, center=(-0.255, 0.02, 1.58), bevel=0.018, mat_idx=0)  # left cheek wrap
    _box_part(bm, 0.09, 0.48, 0.45, center=(0.255, 0.02, 1.58), bevel=0.018, mat_idx=0)  # right cheek wrap
    _box_part(bm, 0.53, 0.12, 0.09, center=(0.0, -0.228, 1.74), bevel=0.014, mat_idx=0)  # heavy brow visor
    # Closed face mask: sculpted lower chin/jaw guard + central nasal divider + dark eye-slit backing!
    _box_part(bm, 0.48, 0.09, 0.19, center=(0.0, -0.236, 1.44), bevel=0.014, mat_idx=0)  # lower face mask & chin guard
    _box_part(bm, 0.18, 0.09, 0.10, center=(-0.15, -0.235, 1.53), rot_deg=(0, 0, -8), bevel=0.012, mat_idx=0)  # cheek plate L
    _box_part(bm, 0.18, 0.09, 0.10, center=(0.15, -0.235, 1.53), rot_deg=(0, 0, 8), bevel=0.012, mat_idx=0)  # cheek plate R
    _box_part(bm, 0.085, 0.08, 0.24, center=(0.0, -0.252, 1.61), bevel=0.010, mat_idx=0)  # chrome nasal bridge
    _box_part(bm, 0.40, 0.04, 0.11, center=(0.0, -0.226, 1.62), bevel=0.004, mat_idx=1)  # dark recessed eye slit
    _box_part(bm, 0.22, 0.03, 0.03, center=(0.0, -0.278, 1.43), bevel=0.004, mat_idx=1)  # breather vent slit
    helmet = _finish_mesh("Armor_Iron_Helmet", bm, [m_iron, m_dark, m_gold], smooth=True)
    _attach(helmet, rory_rig["head"])

    # Sculpted articulated chestplate (pectoral plates + 3 overlapping steel ribs + dark trim grooves)
    bm = bmesh.new()
    _box_part(bm, 0.50, 0.30, 0.58, center=(0.0, 0.0, 1.03), bevel=0.018, mat_idx=1)  # dark under-harness
    _box_part(bm, 0.54, 0.34, 0.24, center=(0.0, -0.01, 1.19), bevel=0.026, mat_idx=0)  # upper breastplate
    _box_part(bm, 0.24, 0.08, 0.20, center=(-0.13, -0.16, 1.19), rot_deg=(0, 0, 8), bevel=0.020, mat_idx=0)  # pec L
    _box_part(bm, 0.24, 0.08, 0.20, center=(0.13, -0.16, 1.19), rot_deg=(0, 0, -8), bevel=0.020, mat_idx=0)  # pec R
    for i, rz in enumerate((1.03, 0.93, 0.83)):
        w = 0.51 - i * 0.02
        _box_part(bm, w, 0.33, 0.085, center=(0.0, -0.005, rz), bevel=0.016, mat_idx=0)  # articulated rib bands
    _box_part(bm, 0.10, 0.06, 0.10, center=(0.0, -0.18, 1.19), bevel=0.012, mat_idx=2)  # center gold crest rivet
    chest = _finish_mesh("Armor_Iron_Chest", bm, [m_iron, m_dark, m_gold], smooth=True)
    _attach(chest, rory_rig["torso"])

    # Layered overlapping shoulder pauldrons
    pauls = []
    for side, piv, sx in (("L", rory_rig["arm_l"], -0.35), ("R", rory_rig["arm_r"], 0.35)):
        sign = -1.0 if side == "L" else 1.0
        bm = bmesh.new()
        _box_part(bm, 0.28, 0.29, 0.14, center=(sx, 0.0, 1.32), rot_deg=(0, sign * 12, 0), bevel=0.026, mat_idx=0)
        _box_part(bm, 0.26, 0.27, 0.11, center=(sx + sign * 0.02, 0.0, 1.20), rot_deg=(0, sign * 18, 0), bevel=0.020, mat_idx=0)
        _box_part(bm, 0.27, 0.28, 0.04, center=(sx + sign * 0.01, 0.0, 1.25), bevel=0.008, mat_idx=1)
        p = _finish_mesh(f"Armor_Iron_Pauldron{side}", bm, [m_iron, m_dark], smooth=True)
        _attach(p, piv)
        pauls.append(p)

    return {
        "helmet": helmet,
        "chest": chest,
        "pauldrons": pauls,
        "intact": [helmet, chest] + pauls,
    }


def build_diamond_armor(rory_rig):
    """Tier 3: Ornate shiny pale-teal/silver knight helmet, layered sharp plates, cracked post-hit chest + 7 drop chunks."""
    m_dia = _mat_diamond()
    m_dark = _simple_mat("DiamondTrimMat", "#1D5E6B", metallic=0.82, roughness=0.26)
    m_silver = _simple_mat("DiamondEdgeSilver", "#B8F4FA", metallic=0.92, roughness=0.18)
    m_crack = _simple_mat("DiamondCrackMat", "#0A1C22", metallic=0.25, roughness=0.72)

    # Ornate spiky crested diamond knight helmet (tall layered crown blades + sweeping winged horns + V brow)
    bm = bmesh.new()
    _box_part(bm, 0.50, 0.50, 0.13, center=(0.0, 0.01, 1.81), bevel=0.018, mat_idx=0)  # armored skullcap
    _box_part(bm, 0.09, 0.54, 0.16, center=(0.0, 0.02, 1.94), bevel=0.010, mat_idx=0)  # tall central blade crest
    _box_part(bm, 0.07, 0.22, 0.20, center=(0.0, -0.14, 1.99), rot_deg=(-28, 0, 0), bevel=0.008, mat_idx=0)  # front crown spike
    _box_part(bm, 0.51, 0.11, 0.43, center=(0.0, 0.21, 1.60), bevel=0.014, mat_idx=0)  # back neck guard
    _box_part(bm, 0.07, 0.43, 0.41, center=(-0.245, 0.03, 1.59), bevel=0.012, mat_idx=0)  # left cheek
    _box_part(bm, 0.07, 0.43, 0.41, center=(0.245, 0.03, 1.59), bevel=0.012, mat_idx=0)  # right cheek
    _box_part(bm, 0.52, 0.10, 0.07, center=(0.0, -0.225, 1.75), bevel=0.010, mat_idx=0)  # armored brow
    _box_part(bm, 0.07, 0.05, 0.15, center=(0.0, -0.248, 1.70), bevel=0.006, mat_idx=1)  # central nasal bar
    # Double spiky swept knight wing-crests on both temples!
    for sign in (-1.0, 1.0):
        _box_part(bm, 0.06, 0.24, 0.28, center=(sign * 0.275, -0.02, 1.89), rot_deg=(-28, sign * 18, -sign * 8), bevel=0.008, mat_idx=0)
        _box_part(bm, 0.05, 0.18, 0.22, center=(sign * 0.295, 0.06, 1.98), rot_deg=(-38, sign * 24, -sign * 10), bevel=0.006, mat_idx=0)
        _box_part(bm, 0.05, 0.16, 0.16, center=(sign * 0.265, -0.14, 1.80), rot_deg=(-16, sign * 12, 0), bevel=0.006, mat_idx=1)
    helmet = _finish_mesh("Armor_Diamond_Helmet", bm, [m_dia, m_dark], smooth=False)
    _attach(helmet, rory_rig["head"])

    # Intact ornate layered sharp diamond breastplate
    bm = bmesh.new()
    _box_part(bm, 0.49, 0.29, 0.58, center=(0.0, 0.0, 1.03), bevel=0.012, mat_idx=1)  # dark teal under-cuirass
    _box_part(bm, 0.53, 0.34, 0.22, center=(0.0, -0.01, 1.20), bevel=0.016, mat_idx=0)  # upper chest
    # Sharp V-chevron layered chest plates
    _box_part(bm, 0.26, 0.09, 0.20, center=(-0.13, -0.165, 1.19), rot_deg=(0, 12, 14), bevel=0.012, mat_idx=0)
    _box_part(bm, 0.26, 0.09, 0.20, center=(0.13, -0.165, 1.19), rot_deg=(0, -12, -14), bevel=0.012, mat_idx=0)
    _box_part(bm, 0.18, 0.10, 0.18, center=(0.0, -0.185, 1.10), rot_deg=(0, 45, 0), bevel=0.010, mat_idx=0)
    for i, rz in enumerate((1.00, 0.89, 0.78)):
        _box_part(bm, 0.48 - i * 0.025, 0.33, 0.085, center=(0.0, -0.01, rz), rot_deg=(0, 0, 0), bevel=0.012, mat_idx=0)
        _box_part(bm, 0.16, 0.07, 0.08, center=(0.0, -0.175, rz), rot_deg=(0, 45, 0), bevel=0.008, mat_idx=0)
    chest = _finish_mesh("Armor_Diamond_Chest", bm, [m_dia, m_dark], smooth=False)
    _attach(chest, rory_rig["torso"])

    # Cracked post-impact chestplate (STAYS ON Rory at 16.75-19.73s with dark fracture scars & lower gap!)
    bm = bmesh.new()
    _box_part(bm, 0.51, 0.32, 0.22, center=(0.0, -0.01, 1.21), bevel=0.014, mat_idx=0)  # upper breastplate intact
    _box_part(bm, 0.25, 0.09, 0.19, center=(-0.13, -0.165, 1.20), rot_deg=(0, 12, 14), bevel=0.010, mat_idx=0)
    _box_part(bm, 0.24, 0.09, 0.17, center=(0.13, -0.165, 1.21), rot_deg=(0, -14, -14), bevel=0.010, mat_idx=0)
    # Left rib fragment & lower rim intact, right-center lower chunk missing so shirt peeks through!
    _box_part(bm, 0.22, 0.31, 0.16, center=(-0.13, -0.01, 1.00), rot_deg=(0, 4, 0), bevel=0.010, mat_idx=0)
    _box_part(bm, 0.16, 0.30, 0.12, center=(0.17, -0.01, 1.04), rot_deg=(0, -8, 0), bevel=0.010, mat_idx=0)
    _box_part(bm, 0.46, 0.31, 0.08, center=(0.0, -0.01, 0.77), bevel=0.010, mat_idx=1)  # belt trim remains
    # Visible dark jagged fracture crack scars across surviving breastplate
    _box_part(bm, 0.26, 0.03, 0.026, center=(-0.03, -0.185, 1.18), rot_deg=(0, 32, 0), bevel=0.002, mat_idx=2)
    _box_part(bm, 0.22, 0.03, 0.024, center=(0.06, -0.185, 1.14), rot_deg=(0, -38, 0), bevel=0.002, mat_idx=2)
    _box_part(bm, 0.18, 0.03, 0.022, center=(-0.08, -0.185, 1.05), rot_deg=(0, -24, 0), bevel=0.002, mat_idx=2)
    chest_cracked = _finish_mesh("Armor_Diamond_ChestCracked", bm, [m_dia, m_dark, m_crack], smooth=False)
    _attach(chest_cracked, rory_rig["torso"])

    # Ornate layered spiky diamond shoulder pauldrons (STAY ON Rory through ending!)
    pauls = []
    for side, piv, sx in (("L", rory_rig["arm_l"], -0.35), ("R", rory_rig["arm_r"], 0.35)):
        sign = -1.0 if side == "L" else 1.0
        bm = bmesh.new()
        _box_part(bm, 0.29, 0.29, 0.13, center=(sx, 0.0, 1.32), rot_deg=(0, sign * 18, 0), bevel=0.014, mat_idx=0)
        _box_part(bm, 0.22, 0.22, 0.14, center=(sx + sign * 0.06, 0.0, 1.42), rot_deg=(0, sign * 34, 0), bevel=0.010, mat_idx=0)
        _box_part(bm, 0.26, 0.27, 0.10, center=(sx + sign * 0.02, 0.0, 1.20), rot_deg=(0, sign * 14, 0), bevel=0.012, mat_idx=0)
        _box_part(bm, 0.24, 0.25, 0.04, center=(sx + sign * 0.01, 0.0, 1.26), rot_deg=(0, sign * 14, 0), bevel=0.006, mat_idx=1)
        p = _finish_mesh(f"Armor_Diamond_Pauldron{side}", bm, [m_dia, m_dark], smooth=False)
        _attach(p, piv)
        pauls.append(p)

    # Only 7 broken metallic dark-teal pieces detach from lower-front chestplate & drop onto floor!
    rng = random.Random(309)
    shards = []
    start_spots = [
        (0.02, -0.17, 1.02),
        (0.11, -0.17, 0.96),
        (-0.04, -0.17, 0.90),
        (0.08, -0.16, 0.85),
        (-0.12, -0.16, 0.87),
        (0.15, -0.14, 0.91),
        (0.00, -0.18, 0.98),
    ]
    for i, spot in enumerate(start_spots):
        bm = bmesh.new()
        sx = rng.uniform(0.11, 0.18)
        sy = rng.uniform(0.05, 0.08)
        sz = rng.uniform(0.09, 0.15)
        _box_part(bm, sx, sy, sz, center=(0, 0, 0), rot_deg=(rng.uniform(-22, 22), rng.uniform(-28, 28), rng.uniform(-22, 22)), bevel=0.008, mat_idx=0)
        ob = _finish_mesh(f"Armor_Diamond_Shard_{i:02d}", bm, [m_dia, m_dark], smooth=False)
        ob.location = Vector(spot)
        shards.append(ob)

    return {
        "helmet": helmet,
        "chest": chest,
        "chest_cracked": chest_cracked,
        "pauldrons": pauls,
        "shards": shards,
        "mat": m_dia,
        "intact": [helmet, chest] + pauls,
        "stay_on": [helmet] + pauls,
    }


def build_weapons(grit_rig):
    """Build 3 generic unbranded weapons pointing cleanly along -X (left toward Rory).

    All 3 attach to Grit's weapon pivot with world-aligned -X barrel aim.
    """
    m_metal = _simple_mat("WeapGunmetal", "#282C34", metallic=0.86, roughness=0.30)
    m_steel = _simple_mat("WeapSteel", "#4A5668", metallic=0.88, roughness=0.24)
    m_wood = _simple_mat("WeapWood", "#A85628", metallic=0.0, roughness=0.58)
    m_dark = _simple_mat("WeapDark", "#181B20", metallic=0.45, roughness=0.48)
    m_lens = _simple_mat("WeapLens", "#3CA8E8", metallic=0.35, roughness=0.10)

    # 1. Generic Pump-Action Shotgun (length ~0.96 m along -X)
    bm = bmesh.new()
    _box_part(bm, 0.30, 0.06, 0.11, center=(0.18, 0.0, -0.02), rot_deg=(0, 8, 0), bevel=0.010, mat_idx=1)  # wood stock
    _box_part(bm, 0.24, 0.075, 0.10, center=(-0.06, 0.0, 0.02), bevel=0.008, mat_idx=0)  # receiver
    _cyl_part(bm, 0.022, 0.56, center=(-0.44, 0.0, 0.045), rot_deg=(0, 90, 0), mat_idx=0)  # top barrel
    _cyl_part(bm, 0.019, 0.44, center=(-0.38, 0.0, 0.002), rot_deg=(0, 90, 0), mat_idx=2)  # lower tube
    _box_part(bm, 0.20, 0.075, 0.075, center=(-0.34, 0.0, -0.005), bevel=0.010, mat_idx=1)  # wood pump grip
    shotgun = _finish_mesh("Weapon_Shotgun", bm, [m_metal, m_wood, m_dark])

    # 2. Generic Assault Rifle / Carbine (length ~0.84 m along -X)
    bm = bmesh.new()
    _box_part(bm, 0.24, 0.06, 0.12, center=(0.16, 0.0, 0.0), bevel=0.008, mat_idx=2)  # stock
    _box_part(bm, 0.28, 0.08, 0.11, center=(-0.08, 0.0, 0.02), bevel=0.008, mat_idx=0)  # upper/lower receiver
    _box_part(bm, 0.07, 0.055, 0.18, center=(-0.08, 0.0, -0.10), rot_deg=(0, 14, 0), bevel=0.006, mat_idx=2)  # magazine
    _box_part(bm, 0.06, 0.05, 0.12, center=(0.04, 0.0, -0.07), rot_deg=(0, -18, 0), bevel=0.006, mat_idx=2)  # grip
    _box_part(bm, 0.24, 0.07, 0.08, center=(-0.32, 0.0, 0.025), bevel=0.008, mat_idx=2)  # handguard
    _cyl_part(bm, 0.018, 0.24, center=(-0.54, 0.0, 0.03), rot_deg=(0, 90, 0), mat_idx=0)  # barrel
    _box_part(bm, 0.16, 0.045, 0.05, center=(-0.08, 0.0, 0.095), bevel=0.006, mat_idx=2)  # carry sight rail
    rifle = _finish_mesh("Weapon_Rifle", bm, [m_metal, m_steel, m_dark])

    # 3. Generic Long Anti-Materiel Sniper Rifle (length ~1.42 m along -X, reaching near target!)
    bm = bmesh.new()
    _box_part(bm, 0.28, 0.065, 0.13, center=(0.20, 0.0, 0.0), bevel=0.008, mat_idx=2)  # sniper buttstock
    _box_part(bm, 0.34, 0.085, 0.12, center=(-0.08, 0.0, 0.02), bevel=0.008, mat_idx=1)  # steel-blue receiver
    _box_part(bm, 0.10, 0.06, 0.15, center=(-0.10, 0.0, -0.09), bevel=0.006, mat_idx=2)  # heavy box mag
    _box_part(bm, 0.06, 0.05, 0.12, center=(0.05, 0.0, -0.07), rot_deg=(0, -16, 0), bevel=0.006, mat_idx=2)  # grip
    _box_part(bm, 0.24, 0.075, 0.09, center=(-0.34, 0.0, 0.025), bevel=0.008, mat_idx=1)  # fluted handguard
    _cyl_part(bm, 0.022, 0.42, center=(-0.64, 0.0, 0.035), rot_deg=(0, 90, 0), mat_idx=0)  # long sniper barrel
    _box_part(bm, 0.09, 0.060, 0.052, center=(-0.86, 0.0, 0.035), bevel=0.006, mat_idx=2)  # rectangular muzzle brake
    # Top telescopic scope
    _cyl_part(bm, 0.032, 0.34, center=(-0.12, 0.0, 0.135), rot_deg=(0, 90, 0), mat_idx=2)
    _cyl_part(bm, 0.042, 0.09, center=(-0.29, 0.0, 0.135), rot_deg=(0, 90, 0), mat_idx=2)
    _cyl_part(bm, 0.034, 0.02, center=(-0.335, 0.0, 0.135), rot_deg=(0, 90, 0), mat_idx=3)  # front blue scope lens
    _box_part(bm, 0.03, 0.04, 0.06, center=(-0.04, 0.0, 0.095), bevel=0.004, mat_idx=0)  # mount 1
    _box_part(bm, 0.03, 0.04, 0.06, center=(-0.20, 0.0, 0.095), bevel=0.004, mat_idx=0)  # mount 2
    sniper = _finish_mesh("Weapon_Sniper", bm, [m_metal, m_steel, m_dark, m_lens])

    # Place all 3 cleanly at Grit's weapon pivot (compensating Grit's yaw so barrels point along world -X)
    wp = grit_rig["weapon"]
    for w in (shotgun, rifle, sniper):
        w.location = wp.location.copy()
        w.rotation_euler = Euler((0.0, 0.0, math.radians(-grit_rig["yaw_deg"])), "XYZ")
        _attach(w, wp)

    return {"shotgun": shotgun, "rifle": rifle, "sniper": sniper}


def build_giant_bullet():
    """Sleek copper-jacketed & brushed-steel conical projectile for the iconic 15.25s foreground flyby."""
    m_copper = _simple_mat("ShellCopperMat", "#C87556", metallic=0.88, roughness=0.22)
    m_steel = _simple_mat("ShellSteelMat", "#AEB6C2", metallic=0.94, roughness=0.20)
    m_band = _simple_mat("ShellBandMat", "#6A5A52", metallic=0.75, roughness=0.35)

    bm = bmesh.new()
    # Cylindrical steel/silver lower body
    _cyl_part(bm, 0.075, 0.24, center=(0.0, 0.0, -0.06), segs=28, mat_idx=1)
    # Crimped driving band
    _cyl_part(bm, 0.079, 0.032, center=(0.0, 0.0, 0.055), segs=28, mat_idx=2)
    # Tapered copper ogive nose cone (3 smooth stacked frustums)
    segs = 28
    tiers = [
        (0.06, 0.075, 0.14, 0.065),
        (0.14, 0.065, 0.22, 0.042),
        (0.22, 0.042, 0.29, 0.008),
    ]
    for z0, r0, z1, r1 in tiers:
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=(z1 - z0)
        )
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.0, 0.0, (z0 + z1) * 0.5)), verts=ret["verts"])
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    ob = _finish_mesh("GiantSniperBullet", bm, [m_copper, m_steel, m_band], smooth=True)
    return ob
