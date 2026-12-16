"""bkit.py: the Blender side of military-history-explainers (runs inside Blender 4.2+ / 5.x, headless).

Everything here is plain geometry made in code: no downloaded models, no game assets.
A story's scene.py imports this module and builds each shot from these parts.

Axes: +Y is forward (the way a plane or a machine points), +Z is up, +X is right. Metres.

Main pieces
  setup_render(...)               1080x1920, 30 fps, EEVEE, AgX colour
  sky_world(hdr) / dark_world()   the cloudy-sky world (CC0 HDRI, or Blender's own sky if none) or a dark interior world
  sun(...)                        a sun lamp that throws crisp shadows
  fields(...)                     patchwork farm fields that fade into haze toward the horizon (move the object to "fly")
  shed(...)                       a warm wooden workshop room with a bright window, for test stands
  mat(...), wood_mat(...)         materials
  box / cyl / sphere / tube / strut / loft / extrude_poly   geometry helpers
  parts: propeller, rotary_engine, cowling, wheel, machine_gun, pilot, cross_pattee, roundel, cam_disc,
         ring_overlay, tracer, flash, shards, smoke_puffs, trench_lines, monoplane
  Camera(...)                     a camera with keyed moves (smooth), look-at targets, lens changes and a little handheld drift
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

FPS = 30
W, H = 1080, 1920


class Shot:
    """one shot of the video: from its start to the next shot's start. See runner.py for build/update."""

    def __init__(self, name, start, build, update, world="sky"):
        self.name, self.start, self.build, self.update, self.world = name, float(start), build, update, world
        self.end = None


# ---------------------------------------------------------------- small utilities
def _try(obj, attr, val):
    try:
        setattr(obj, attr, val)
        return True
    except Exception:
        return False


def srgb(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def col(hex_str, a=1.0):
    s = hex_str.lstrip("#")
    return (srgb(int(s[0:2], 16) / 255), srgb(int(s[2:4], 16) / 255), srgb(int(s[4:6], 16) / 255), a)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def smoother(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def lerp(a, b, u):
    return a + (b - a) * u


def vlerp(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, smooth in between"""
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return smooth((t - t0) / (t1 - t0))


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for block in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for b in list(block):
            if b.users == 0:
                block.remove(b)


def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    return link(e, parent)


def mesh_obj(name, verts, faces, mat=None, parent=None, smooth_shade=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    if mat is not None:
        me.materials.append(mat)
    if smooth_shade:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def _bm_to_obj(name, bm, mat=None, parent=None, smooth_shade=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    if mat is not None:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth_shade
    return ob


def bevel(ob, width=0.02, segments=2):
    m = ob.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = segments
    _try(m, "limit_method", "ANGLE")
    return ob


# ---------------------------------------------------------------- render + world
def setup_render(samples=16, preview=False, look="AgX - Punchy", exposure=0.0):
    sc = bpy.context.scene
    engines = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 50 if preview else 100
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 93
    sc.render.film_transparent = False
    ee = sc.eevee
    _try(ee, "taa_render_samples", 8 if preview else samples)
    _try(ee, "use_gtao", True)
    _try(ee, "use_shadows", True)
    _try(ee, "shadow_ray_count", 1)
    _try(ee, "shadow_step_count", 6)
    _try(ee, "use_raytracing", False)
    _try(ee, "use_bloom", False)
    vs = sc.view_settings
    if not _try(vs, "view_transform", "AgX"):
        _try(vs, "view_transform", "Filmic")
    if not _try(vs, "look", look):
        _try(vs, "look", "AgX - Medium High Contrast")
    _try(vs, "exposure", exposure)
    return sc


_SKY = {"mapping": None, "sky": None, "sun_az": None, "sun_el": None, "horizon": None, "strength": 1.0, "rot": 0.0}


def _read_hdr(img):
    """find the sun (brightest pixel) and the colour just above the horizon in an equirectangular sky"""
    import numpy as np
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[..., :3]          # row 0 = bottom of the picture
    iy, ix = np.unravel_index(np.argmax(px.sum(-1)), (h, w))
    u, v = (ix + 0.5) / w, (iy + 0.5) / h
    az = 2 * math.pi * (0.5 - u)                # Blender's equirectangular mapping (checked by render)
    el = (v - 0.5) * math.pi
    band = px[h // 2: h // 2 + max(2, h // 90)]  # 0 to 2 degrees above the horizon
    return az, el, tuple(float(c) for c in band.reshape(-1, 3).mean(0))


def sky_world(hdr_path=None, strength=1.0, rotation_deg=0.0):
    """Cloudy daylight sky. hdr_path = a CC0 sky HDRI (setup.py fetches one); without it Blender's own sky is used.
    Then call sky_sun() for a sun lamp that matches the sky's sun (and optionally turn the sky so the sun sits where you want)."""
    wd = bpy.data.worlds.get("SkyWorld") or bpy.data.worlds.new("SkyWorld")
    bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    _SKY.update({"mapping": None, "sky": None, "strength": strength, "rot": rotation_deg})
    if hdr_path and os.path.exists(hdr_path):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdr_path, check_existing=True)
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value[2] = math.radians(rotation_deg)
        nt.links.new(coord.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        if _SKY.get("path") != hdr_path:
            _SKY["sun_az"], _SKY["sun_el"], _SKY["horizon"] = _read_hdr(env.image)
            _SKY["path"] = hdr_path
        _SKY["mapping"] = mp
        # a band of haze at the horizon (like real distance haze): the sky fades to the horizon colour below ~9 degrees
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(coord.outputs["Generated"], sep.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        _try(mr, "interpolation_type", "SMOOTHSTEP")
        mr.inputs["From Min"].default_value = -0.01
        mr.inputs["From Max"].default_value = 0.12
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[7].default_value = (*_SKY["horizon"], 1.0)
        nt.links.new(mr.outputs["Result"], mix.inputs[0])
        nt.links.new(env.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bg.inputs["Color"])
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        _try(sky, "sky_type", "NISHITA")
        _try(sky, "sun_elevation", math.radians(45))
        _try(sky, "sun_rotation", math.radians(-35 - rotation_deg))
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        _SKY.update({"sky": sky, "sun_az": math.radians(-35), "sun_el": math.radians(45), "horizon": (0.55, 0.62, 0.72), "path": None})
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return wd


def sky_sun(az_deg=None, energy=3.2, angle_deg=1.5, color="#fff4e2"):
    """a sun lamp lined up with the sun in the sky picture, so shadows match the sky.
    az_deg = where the sun should be (degrees, 0 = +X, 90 = +Y forward, -90 = behind); None keeps the sky as it is.
    For planes flying +Y with the camera behind or beside them, about -55 (behind, right) lights them well."""
    if _SKY["sun_az"] is None:
        return sun(energy=energy, angle_deg=angle_deg, color=color)
    rot = math.radians(_SKY["rot"])
    if az_deg is not None:
        rot = _SKY["sun_az"] - math.radians(az_deg)
        if _SKY["mapping"] is not None:
            _SKY["mapping"].inputs["Rotation"].default_value[2] = rot
        elif _SKY["sky"] is not None:
            _try(_SKY["sky"], "sun_rotation", math.radians(az_deg))
    az = _SKY["sun_az"] - rot
    el = _SKY["sun_el"]
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    ld = bpy.data.lights.new("Sun", "SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    ld.color = col(color)[:3]
    ob = bpy.data.objects.new("Sun", ld)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return link(ob)


def sky_horizon():
    """the sky's colour just above the horizon (linear RGB, times the sky strength): distant ground fades to this"""
    h = _SKY.get("horizon") or (0.55, 0.62, 0.72)
    return tuple(c * _SKY.get("strength", 1.0) for c in h)


def dark_world(hex_color="#1a1410", strength=1.0):
    wd = bpy.data.worlds.get("DarkWorld") or bpy.data.worlds.new("DarkWorld")
    bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = col(hex_color)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return wd


def sun(rot_deg=(50, 0, 140), energy=4.0, angle_deg=2.0, color="#fff6ea"):
    ld = bpy.data.lights.new("Sun", "SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    ld.color = col(color)[:3]
    ob = bpy.data.objects.new("Sun", ld)
    ob.rotation_euler = [math.radians(a) for a in rot_deg]
    return link(ob)


def area_light(name, loc, rot_deg, size=3.0, energy=500, color="#fff1dc"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = col(color)[:3]
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot_deg]
    return link(ob)


def point_light(name, loc, energy=200, color="#ffd9a8", radius=0.2):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = col(color)[:3]
    _try(ld, "shadow_soft_size", radius)
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    return link(ob)


# ---------------------------------------------------------------- materials
_MATS = {}


def mat(name, hex_color="#cccccc", metal=0.0, rough=0.5, emit=None, emit_strength=0.0, alpha=1.0, coat=0.0):
    key = (name, hex_color, metal, rough, emit, emit_strength, alpha, coat)
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = col(hex_color)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        for k in ("Coat Weight", "Clearcoat"):
            if k in p.inputs:
                p.inputs[k].default_value = coat
    if emit:
        k = "Emission Color" if "Emission Color" in p.inputs else "Emission"
        p.inputs[k].default_value = col(emit)
        p.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1.0:
        p.inputs["Alpha"].default_value = alpha
        if not _try(m, "surface_render_method", "BLENDED"):
            _try(m, "blend_method", "BLEND")
        _try(m, "use_transparency_overlap", False)
    _MATS[key] = m
    return m


def unlit(name, hex_color, strength=1.0, alpha=1.0):
    """flat glowing colour (overlays, tracers, flashes): emission only"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = col(hex_color)
    em.inputs["Strength"].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        if not _try(m, "surface_render_method", "BLENDED"):
            _try(m, "blend_method", "BLEND")
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def wood_mat(name="Wood", light="#b57a45", dark="#6e4224", scale=6.0, stripes=False, stripe_light="#d9a066"):
    """procedural wood grain; stripes=True gives the laminated look of old propellers"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.45
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 14.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0
    _try(wave, "wave_profile", "SAW")
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = col(dark)
    cr.color_ramp.elements[1].color = col(light)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], cr.inputs["Fac"])
    if stripes:
        st = nt.nodes.new("ShaderNodeTexWave")
        _try(st, "wave_type", "BANDS")
        _try(st, "bands_direction", "X")
        st.inputs["Scale"].default_value = 9.0
        st.inputs["Distortion"].default_value = 0.0
        stc = nt.nodes.new("ShaderNodeMath")
        stc.operation = "GREATER_THAN"
        stc.inputs[1].default_value = 0.55
        nt.links.new(tc.outputs["Object"], st.inputs["Vector"])
        nt.links.new(st.outputs["Fac"], stc.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[7].default_value = col(stripe_light)
        nt.links.new(stc.outputs[0], mix.inputs[0])
        nt.links.new(cr.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    else:
        nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    return m


def plank_mat(name="Planks", light="#7a5235", dark="#4a2f1d", plank_w=0.18, vertical=False):
    """wooden boards for floors and walls (brick texture used as board seams + grain)"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.7
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    if vertical:
        mp.inputs["Rotation"].default_value[1] = math.radians(90)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 2.4
    br.inputs["Row Height"].default_value = plank_w
    br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = col(light)
    br.inputs["Color2"].default_value = col(dark)
    br.inputs["Mortar"].default_value = col("#1e140c")
    _try(br, "offset", 0.37)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (12.0, 0.6, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], mp2.inputs["Vector"])
    nt.links.new(mp2.outputs["Vector"], noise.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    _try(mix, "blend_type", "OVERLAY")
    mix.inputs[0].default_value = 0.35
    nt.links.new(br.outputs["Color"], mix.inputs[6])
    nt.links.new(noise.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    return m


def fields_mat(name="Fields", haze=None, near=300.0, far=9000.0, cell=120.0,
               palette=("#7a9a52", "#93ae63", "#688a47", "#a5b170", "#b7aa78", "#9a8a60", "#819d57", "#c0b88a", "#70904b"),
               hedge="#4b5e32", hedge_w=0.012):
    """patchwork farm fields with thin hedgerows, fading into haze with distance from the camera.
    haze=None uses the sky's own horizon colour, so the ground meets the sky without a seam."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 1.0 / cell
    _try(vor, "feature", "F1")
    vedge = nt.nodes.new("ShaderNodeTexVoronoi")
    vedge.inputs["Scale"].default_value = 1.0 / cell
    _try(vedge, "feature", "DISTANCE_TO_EDGE")
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    els = cr.color_ramp.elements
    n = len(palette)
    els[0].position = 0.0
    els[0].color = col(palette[0])
    els[1].position = 1.0 / n
    els[1].color = col(palette[1])
    for i in range(2, n):
        e = els.new(i / n)
        e.color = col(palette[i])
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], vedge.inputs["Vector"])
    # colour id -> palette
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs[0], cr.inputs["Fac"])
    # field texture: furrow stripes per cell (cheap) + noise
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.08
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    mixn = nt.nodes.new("ShaderNodeMix")
    mixn.data_type = "RGBA"
    _try(mixn, "blend_type", "OVERLAY")
    mixn.inputs[0].default_value = 0.25
    nt.links.new(cr.outputs["Color"], mixn.inputs[6])
    nt.links.new(noise.outputs["Color"], mixn.inputs[7])
    # hedgerows: dark thin lines at cell edges
    edge = nt.nodes.new("ShaderNodeMath")
    edge.operation = "LESS_THAN"
    edge.inputs[1].default_value = hedge_w
    nt.links.new(vedge.outputs["Distance"], edge.inputs[0])
    mixh = nt.nodes.new("ShaderNodeMix")
    mixh.data_type = "RGBA"
    mixh.inputs[7].default_value = col(hedge)
    hm = nt.nodes.new("ShaderNodeMath")
    hm.operation = "MULTIPLY"
    hm.inputs[1].default_value = 0.7
    nt.links.new(edge.outputs[0], hm.inputs[0])
    nt.links.new(hm.outputs[0], mixh.inputs[0])
    nt.links.new(mixn.outputs[2], mixh.inputs[6])
    # haze by distance from camera
    cam = nt.nodes.new("ShaderNodeCameraData")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = near
    mr.inputs["From Max"].default_value = far
    nt.links.new(cam.outputs["View Distance"], mr.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 0.85
    nt.links.new(mr.outputs["Result"], pw.inputs[0])
    nt.links.new(mixh.outputs[2], p.inputs["Base Color"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*sky_horizon(), 1.0) if haze is None else col(haze)
    em.inputs["Strength"].default_value = 1.0
    mixs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs[0], mixs.inputs["Fac"])
    nt.links.new(p.outputs[0], mixs.inputs[1])
    nt.links.new(em.outputs[0], mixs.inputs[2])
    nt.links.new(mixs.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- geometry helpers
def box(name, size=(1, 1, 1), loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0), bevel_w=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = _bm_to_obj(name, bm, mat, parent)
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    if bevel_w:
        bevel(ob, bevel_w)
    return ob


def cyl(name, r=0.5, depth=1.0, loc=(0, 0, 0), axis="Z", mat=None, parent=None, segs=32, r2=None, smooth_shade=True, cap=True):
    """cylinder (or cone/frustum when r2 is given) along an axis, centred on loc"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r, radius2=(r if r2 is None else r2), depth=depth)
    if axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, "Y"))
    elif axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-90), 3, "X"))
    ob = _bm_to_obj(name, bm, mat, parent, smooth_shade)
    ob.location = loc
    if smooth_shade:
        _auto_smooth(ob)
    return ob


def _auto_smooth(ob, angle=40):
    try:
        mod = ob.modifiers.new("autosmooth", "NODES")
        ng = bpy.data.node_groups.get("Smooth by Angle")
        if ng is None:
            raise RuntimeError
        mod.node_group = ng
    except Exception:
        try:
            ob.modifiers.remove(ob.modifiers["autosmooth"])
        except Exception:
            pass
        me = ob.data
        if hasattr(me, "set_sharp_from_angle"):
            try:
                me.set_sharp_from_angle(angle=math.radians(angle))
            except Exception:
                pass


def sphere(name, r=0.5, loc=(0, 0, 0), mat=None, parent=None, scale=(1, 1, 1), segs=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(8, segs // 2), radius=r)
    ob = _bm_to_obj(name, bm, mat, parent, smooth_shade=True)
    ob.location = loc
    ob.scale = scale
    return ob


def torus(name, R=1.0, r=0.05, loc=(0, 0, 0), axis="Z", mat=None, parent=None, segs=64, rsegs=10, a0=0.0, a1=360.0):
    """a ring, or a ring segment from angle a0 to a1 (degrees, around the axis)"""
    verts, faces = [], []
    full = abs(a1 - a0) >= 359.999
    n = segs if full else max(2, int(segs * abs(a1 - a0) / 360) + 1)
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / (n if full else n - 1))
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            verts.append((x, y, z))
    rows = n if full else n - 1
    for i in range(rows):
        for j in range(rsegs):
            i2 = (i + 1) % n
            j2 = (j + 1) % rsegs
            faces.append((i * rsegs + j, i2 * rsegs + j, i2 * rsegs + j2, i * rsegs + j2))
    ob = mesh_obj(name, verts, faces, mat, parent, smooth_shade=True)
    if axis == "X":
        ob.rotation_euler = (0, math.radians(90), 0)
    elif axis == "Y":
        ob.rotation_euler = (math.radians(90), 0, 0)
    ob.location = loc
    return ob


def strut(name, p1, p2, r=0.02, mat=None, parent=None, segs=10):
    """a round rod between two points (struts, wires, push rods)"""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    ob = cyl(name, r=r, depth=d.length, mat=mat, parent=parent, segs=segs)
    ob.location = (p1 + p2) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return ob


def loft(name, sections, mat=None, parent=None, segs=28, exponent=2.6, cap=True, smooth_shade=True):
    """a body from cross-sections along Y: sections = [(y, half_width, half_height, z_centre), ...] (superellipse rings)"""
    verts, faces = [], []
    for (y, hw, hh, zc) in sections:
        for i in range(segs):
            a = 2 * math.pi * i / segs
            c, s = math.cos(a), math.sin(a)
            x = hw * math.copysign(abs(c) ** (2 / exponent), c)
            z = zc + hh * math.copysign(abs(s) ** (2 / exponent), s)
            verts.append((x, y, z))
    n = len(sections)
    for k in range(n - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            faces.append((k * segs + i, k * segs + i2, (k + 1) * segs + i2, (k + 1) * segs + i))
    if cap:
        faces.append(tuple(range(segs))[::-1])
        faces.append(tuple(range((n - 1) * segs, n * segs)))
    ob = mesh_obj(name, verts, faces, mat, parent, smooth_shade)
    if smooth_shade:
        _auto_smooth(ob, 50)
    return ob


def extrude_poly(name, pts2d, depth=0.01, plane="XZ", mat=None, parent=None, loc=(0, 0, 0)):
    """a flat shape (list of 2D points, counter-clockwise) given thickness; plane XZ faces +/-Y, XY faces +/-Z, YZ faces +/-X"""
    n = len(pts2d)
    verts = []
    for sgn in (-0.5, 0.5):
        for (u, v) in pts2d:
            if plane == "XZ":
                verts.append((u, sgn * depth, v))
            elif plane == "XY":
                verts.append((u, v, sgn * depth))
            else:
                verts.append((sgn * depth, u, v))
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    for i in range(n):
        i2 = (i + 1) % n
        faces.append((i, i2, n + i2, n + i))
    ob = mesh_obj(name, verts, faces, mat, parent)
    ob.location = loc
    return ob


def wing(name, span=9.0, chord=1.7, thick=0.12, loc=(0, 0, 0), mat=None, parent=None, tip_round=0.5, dihedral_deg=0.0, sweep=0.0):
    """a flat wing seen from above: rounded tips, thin airfoil-ish section (thicker at the leading edge)"""
    half = span / 2
    # plan outline points (x, y) going around: leading edge is +Y
    outline = []
    steps = 10
    for i in range(steps + 1):  # right tip round, from leading to trailing
        a = math.pi / 2 - math.pi * i / steps
        x = half - tip_round * chord * (1 - math.cos(a)) * 0.5
        y = chord / 2 * math.sin(a)
        outline.append((x, y))
    rows = []
    nx = 16
    verts, faces = [], []
    xs = [(-half + span * i / nx) for i in range(nx + 1)]
    secs = 9
    for x in xs:
        tipf = max(0.0, (abs(x) - (half - tip_round * chord)) / (tip_round * chord)) if tip_round > 0 else 0
        cfac = math.sqrt(max(0.05, 1 - tipf ** 2))
        c = chord * cfac
        z0 = abs(x) * math.tan(math.radians(dihedral_deg))
        y_off = -abs(x) * sweep
        ring = []
        for j in range(secs):
            u = j / (secs - 1)
            yy = c / 2 - u * c + y_off
            th = thick * cfac * (1.2 * math.sqrt(max(0.0, u)) * (1 - u) * 1.9 + 0.02)
            ring.append((x, yy, z0 + th / 2))
        for j in range(secs - 1, -1, -1):
            u = j / (secs - 1)
            yy = c / 2 - u * c + y_off
            th = thick * cfac * (1.2 * math.sqrt(max(0.0, u)) * (1 - u) * 1.9 + 0.02)
            ring.append((x, yy, z0 - th / 2))
        rows.append(ring)
    m = len(rows[0])
    for r in rows:
        verts.extend(r)
    for i in range(len(rows) - 1):
        for j in range(m):
            j2 = (j + 1) % m
            faces.append((i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j))
    faces.append(tuple(range(m)))
    faces.append(tuple(range((len(rows) - 1) * m, len(rows) * m))[::-1])
    ob = mesh_obj(name, verts, faces, mat, parent, smooth_shade=True)
    _auto_smooth(ob, 35)
    ob.location = loc
    return ob


# ---------------------------------------------------------------- parts
def propeller(name="Prop", radius=1.3, blades=2, mat=None, parent=None, chord=0.17, hub_r=0.09, twist_deg=28, wedges=False, wedge_mat=None, wedge_r=None):
    """a wooden propeller spinning around +Y. Returns the root empty (rotate root.rotation_euler.y to spin).
    wedges=True adds the 1915 steel deflector wedges on the back of each blade where the gun's bullets cross."""
    root = empty(name, parent=parent)
    if mat is None:
        mat = wood_mat(name + "Wood", light="#b8814b", dark="#7a4a26", stripes=True, stripe_light="#d8a56a")
    for b in range(blades):
        ang = 2 * math.pi * b / blades
        verts, faces = [], []
        ns = 14
        for i in range(ns + 1):
            u = i / ns
            rr = hub_r + (radius - hub_r) * u
            c = chord * (0.75 + 0.55 * math.sin(math.pi * min(1.0, u * 1.15)) ) * (1 - 0.55 * u ** 3)
            t = 0.045 * (1 - 0.7 * u)
            tw = math.radians(twist_deg * (1 - u) + 12)
            ring = []
            for (cx, ty) in ((-c / 2, 0), (0, t / 2), (c / 2, 0), (0, -t / 2)):
                # chord along X (local), thickness along Y, rotate by twist around the radial axis (Z local)
                x = cx * math.cos(tw) - ty * math.sin(tw)
                y = cx * math.sin(tw) + ty * math.cos(tw)
                ring.append((x, y, rr))
            verts.extend(ring)
        for i in range(ns):
            for j in range(4):
                j2 = (j + 1) % 4
                faces.append((i * 4 + j, i * 4 + j2, (i + 1) * 4 + j2, (i + 1) * 4 + j))
        faces.append((0, 1, 2, 3)[::-1])
        faces.append(tuple(range(ns * 4, ns * 4 + 4)))
        bl = mesh_obj(f"{name}_blade{b}", verts, faces, mat, root, smooth_shade=True)
        bl.rotation_euler = (0, ang, 0)  # spin axis is Y, blade points along local Z
        sub = bl.modifiers.new("sub", "SUBSURF")
        sub.levels = 1
        sub.render_levels = 2
        if wedges:
            wm = wedge_mat or _WEDGE_MAT()
            # a steel prism on the back of the blade, sharp edge toward the gun (-Y), across the bullets' path
            wd = extrude_poly(f"{name}_wedge{b}", [(-0.085, 0.0), (0.085, 0.0), (0.0, -0.13)], depth=0.2, plane="XY", mat=wm, parent=bl)
            wd.location = (0.0, -0.012, wedge_r if wedge_r else radius * 0.48)
    hub = cyl(f"{name}_hub", r=hub_r * 1.15, depth=0.16, axis="Y", mat=mat_dark_metal(), parent=root)
    cap = sphere(f"{name}_cap", r=hub_r * 0.9, loc=(0, 0.1, 0), mat=mat_steel(), parent=root, scale=(1, 0.7, 1))
    return root


def _WEDGE_MAT():
    return mat("WedgeSteel", "#55595e", metal=0.85, rough=0.55)


def prop_blur_disc(name, radius=1.3, parent=None, alpha=0.07, hex_color="#b08a62"):
    """the see-through disc a fast propeller makes on camera; show it with spinning blades at a slower visual speed"""
    m = mat(name + "Mat", hex_color, rough=0.6, alpha=alpha)
    d = cyl(name, r=radius, depth=0.01, axis="Y", mat=m, parent=parent, segs=64)
    return d


def mat_steel():
    return mat("Steel", "#c9ccd1", metal=1.0, rough=0.28)


def mat_dark_metal():
    return mat("DarkMetal", "#2b2b2d", metal=0.8, rough=0.45)


def mat_brass():
    return mat("Brass", "#c9a24a", metal=1.0, rough=0.3)


def rotary_engine(name="Engine", r=0.42, cyls=7, parent=None, loc=(0, 0, 0)):
    """a WW1 rotary/radial engine facing +Y: crankcase + finned cylinders in a star"""
    root = empty(name, loc, parent)
    dm = mat_dark_metal()
    st = mat("EngineSteel", "#8a8c90", metal=0.9, rough=0.35)
    cyl(f"{name}_case", r=r * 0.42, depth=0.28, axis="Y", mat=st, parent=root, segs=24)
    for i in range(cyls):
        a = 2 * math.pi * i / cyls
        c = empty(f"{name}_c{i}", parent=root)
        c.rotation_euler = (0, a, 0)
        cyl(f"{name}_barrel{i}", r=r * 0.17, depth=r * 0.62, loc=(0, 0, r * 0.62), mat=dm, parent=c, segs=16)
        for k in range(5):
            cyl(f"{name}_fin{i}_{k}", r=r * 0.21, depth=0.012, loc=(0, 0, r * 0.4 + k * r * 0.09), mat=dm, parent=c, segs=16)
        cyl(f"{name}_head{i}", r=r * 0.15, depth=0.06, loc=(0, 0, r * 0.97), mat=st, parent=c, segs=16)
    return root


def cowling(name="Cowl", r=0.5, depth=0.55, parent=None, loc=(0, 0, 0), gap_deg=0.0, mat_=None):
    """the round engine cover, open at the front (gap_deg > 0 leaves the bottom open like a horseshoe)"""
    m = mat_ or mat("Cowl", "#cfd2d6", metal=0.85, rough=0.22)
    a0 = -90 + gap_deg / 2
    a1 = 270 - gap_deg / 2
    seg = 48
    verts, faces = [], []
    n = seg if gap_deg <= 0 else seg + 1
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / (seg if gap_deg <= 0 else seg))
        for (y, rr) in ((depth / 2, r * 0.88), (depth / 2 - 0.05, r), (-depth / 2, r * 0.97)):
            verts.append((rr * math.cos(a), y, rr * math.sin(a)))
        for (y, rr) in ((-depth / 2, r * 0.93), (depth / 2 - 0.05, r * 0.94), (depth / 2, r * 0.85)):
            verts.append((rr * math.cos(a), y, rr * math.sin(a)))
    k = 6
    rows = n if gap_deg <= 0 else n - 1
    for i in range(rows):
        i2 = (i + 1) % n
        for j in range(k):
            j2 = (j + 1) % k
            faces.append((i * k + j, i2 * k + j, i2 * k + j2, i * k + j2))
    ob = mesh_obj(name, verts, faces, m, parent, smooth_shade=True)
    _auto_smooth(ob, 50)
    ob.location = loc
    return ob


def wheel(name="Wheel", r=0.33, w=0.1, parent=None, loc=(0, 0, 0)):
    root = empty(name, loc, parent)
    torus(f"{name}_tyre", R=r - w * 0.45, r=w * 0.5, axis="X", mat=mat("Tyre", "#1f1f1f", rough=0.8), parent=root, segs=40)
    cyl(f"{name}_disc", r=r - w * 0.6, depth=w * 0.6, axis="X", mat=mat("WheelCover", "#d8d4c8", rough=0.5), parent=root, segs=32)
    return root


def machine_gun(name="Gun", length=1.15, parent=None, loc=(0, 0, 0), jacket=True, belt=True):
    """a WW1 air-cooled machine gun pointing +Y: receiver, perforated cooling jacket, barrel, grips, ammo belt"""
    root = empty(name, loc, parent)
    blk = mat("GunBlack", "#1d1e20", metal=0.7, rough=0.42)
    dk = mat("GunDark", "#2e3033", metal=0.8, rough=0.35)
    box(f"{name}_recv", (0.13, length * 0.36, 0.16), loc=(0, -length * 0.2, 0), mat=blk, parent=root, bevel_w=0.008)
    if jacket:
        j = cyl(f"{name}_jacket", r=0.052, depth=length * 0.62, axis="Y", loc=(0, length * 0.29, 0.01), mat=dk, parent=root, segs=20)
        for k in range(9):
            cyl(f"{name}_slot{k}", r=0.054, depth=0.022, axis="Y", loc=(0, length * 0.05 + k * length * 0.058, 0.01), mat=blk, parent=root, segs=20)
    cyl(f"{name}_muzzle", r=0.03, depth=0.09, axis="Y", loc=(0, length * 0.62, 0.01), mat=blk, parent=root, segs=14)
    box(f"{name}_grip", (0.04, 0.05, 0.12), loc=(0, -length * 0.4, -0.08), mat=blk, parent=root, rot=(20, 0, 0))
    if belt:
        brass = mat_brass()
        for k in range(10):
            c = cyl(f"{name}_round{k}", r=0.011, depth=0.11, axis="X", loc=(0.13, -length * 0.2 + 0.03 - k * 0.0, -0.05 - k * 0.028), mat=brass, parent=root, segs=8)
    muzzle = empty(f"{name}_muzzlept", (0, length * 0.67, 0.01), root)
    return root, muzzle


def pilot(name="Pilot", parent=None, loc=(0, 0, 0), coat="#5a3b24", skin="#d9a383"):
    """a simple seated pilot: leather coat, flying cap and goggles"""
    root = empty(name, loc, parent)
    sphere(f"{name}_torso", r=0.25, loc=(0, 0, 0.0), mat=mat("Coat", coat, rough=0.6), parent=root, scale=(1.15, 0.85, 1.25))
    sphere(f"{name}_head", r=0.13, loc=(0, 0.02, 0.38), mat=mat("Skin", skin, rough=0.55), parent=root)
    sphere(f"{name}_cap", r=0.142, loc=(0, -0.005, 0.40), mat=mat("Cap", "#3d2716", rough=0.45, coat=0.3), parent=root, scale=(1.0, 1.05, 0.85))
    gm = mat("Goggle", "#9fb4c0", metal=0.6, rough=0.1)
    for sx in (-0.05, 0.05):
        torus(f"{name}_goggle{sx}", R=0.032, r=0.009, axis="Y", loc=(sx, 0.13, 0.41), mat=mat("GoggleRim", "#4b3a2a", metal=0.5, rough=0.4), parent=root, segs=20, rsegs=6)
        cyl(f"{name}_lens{sx}", r=0.03, depth=0.01, axis="Y", loc=(sx, 0.128, 0.41), mat=gm, parent=root, segs=16)
    torus(f"{name}_scarf", R=0.11, r=0.04, axis="Z", loc=(0, 0.0, 0.25), mat=mat("Scarf", "#e9e3d6", rough=0.8), parent=root, segs=24, rsegs=8)
    return root


def cross_pattee(name="Cross", size=0.9, plane="XY", parent=None, loc=(0, 0, 0), white_border=True, depth=0.006):
    """the black cross used on German aircraft in 1915 (on a white square). Built flat; plane XY lies on wings"""
    root = empty(name, loc, parent)
    s = size / 2
    w = 0.28 * s
    flare = 0.62 * s
    pts = []
    # 4 arms that widen outward (cross pattee)
    arms = []
    for k in range(4):
        a = k * math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        local = [(w, w), (flare, s), (-flare, s), (-w, w)]
        for (x, y) in local:
            arms.append((x * ca - y * sa, x * sa + y * ca))
    if white_border:
        sq = [(-s * 1.08, -s * 1.08), (s * 1.08, -s * 1.08), (s * 1.08, s * 1.08), (-s * 1.08, s * 1.08)]
        extrude_poly(f"{name}_white", sq, depth=depth, plane=plane, mat=mat("Wht", "#f2f2ee", rough=0.6), parent=root)
    # cross = centre square + 4 arms as separate quads
    blk = mat("CrossBlack", "#141414", rough=0.6)
    ctr = [(-w, -w), (w, -w), (w, w), (-w, w)]
    off = 0.6 * depth if plane == "XY" else 0
    c = extrude_poly(f"{name}_ctr", ctr, depth=depth, plane=plane, mat=blk, parent=root)
    for k in range(4):
        quad = arms[k * 4:(k + 1) * 4]
        quad = [quad[0], quad[1], quad[2], quad[3]]
        quad = [quad[0], quad[3], quad[2], quad[1]] if k % 2 else quad
        a = extrude_poly(f"{name}_arm{k}", _ccw(quad), depth=depth, plane=plane, mat=blk, parent=root)
        a.location = (0, 0, off) if plane == "XY" else (0, -off, 0)
    c.location = (0, 0, off) if plane == "XY" else (0, -off, 0)
    return root


def _ccw(pts):
    s = 0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += (x2 - x1) * (y2 + y1)
    return pts if s < 0 else pts[::-1]


def roundel(name="Roundel", size=0.9, colors=("#1f3f8f", "#f2f2ee", "#c0262d"), plane="XY", parent=None, loc=(0, 0, 0), depth=0.006):
    """concentric rings (French: blue outside, white, red centre; British: blue, white, red)"""
    root = empty(name, loc, parent)
    for i, c in enumerate(colors):
        r = size / 2 * (1 - i / len(colors))
        ax = "Z" if plane == "XY" else ("Y" if plane == "XZ" else "X")
        d = cyl(f"{name}_{i}", r=r, depth=depth, axis=ax, mat=mat(f"Roundel{c}", c, rough=0.6), parent=root, segs=48, smooth_shade=False)
        off = (i + 1) * 0.0015
        d.location = (0, 0, off) if plane == "XY" else ((0, -off, 0) if plane == "XZ" else (off, 0, 0))
    return root


def cam_disc(name="Cam", r=0.14, lobe=0.05, lobe_width_deg=50, thick=0.035, parent=None, loc=(0, 0, 0), mat_=None, axis="Y"):
    """a disc with one raised lobe; turning it pushes a follower rod once per turn"""
    pts = []
    n = 72
    for i in range(n):
        a = 2 * math.pi * i / n
        d = math.degrees(a)
        d = (d + 180) % 360 - 180
        bump = lobe * max(0.0, math.cos(math.radians(d) * 180 / lobe_width_deg / 2)) if abs(d) < lobe_width_deg else 0.0
        rr = r + bump
        pts.append((rr * math.sin(a), rr * math.cos(a)))  # lobe at +Z when rotation is 0
    m = mat_ or mat("CamOrange", "#f08a1c", metal=0.3, rough=0.35)
    ob = extrude_poly(name, pts, depth=thick, plane="XZ", mat=m, parent=parent, loc=loc)
    return ob


def cam_lift(angle_rad, r=0.14, lobe=0.05, lobe_width_deg=50):
    """how far the follower sits above the base circle for a cam rotated by angle (lobe at top when angle=0)"""
    d = (math.degrees(angle_rad) + 180) % 360 - 180
    if abs(d) >= lobe_width_deg:
        return 0.0
    return lobe * max(0.0, math.cos(math.radians(d) * 180 / lobe_width_deg / 2))


def ring_overlay(name="Ring", R=0.6, width=0.035, blocked=((-25, 25), (155, 205)), parent=None, axis="Y", loc=(0, 0, 0),
                 green="#3ddc6a", red="#ff3b30", strength=3.0):
    """the glowing ring of the format: green where the path is clear, red arcs where a blade blocks.
    Returns (root, red_root): spin red_root with the propeller so the red arcs follow the blades."""
    root = empty(name, loc, parent)
    if axis == "Y":
        root.rotation_euler = (math.radians(90), 0, 0)
    g = unlit(name + "G", green, strength)
    r_ = unlit(name + "R", red, strength)
    torus(name + "_green", R=R, r=width * 0.5, mat=g, parent=root, segs=96, rsegs=8)
    red_root = empty(name + "_redroot", parent=root)
    for i, (a0, a1) in enumerate(blocked):
        seg = torus(f"{name}_red{i}", R=R, r=width * 0.62, mat=r_, parent=red_root, segs=96, rsegs=8, a0=a0, a1=a1)
    return root, red_root


def tracer(name="Tracer", length=0.6, r=0.012, parent=None, hex_color="#fff2c4", strength=12.0):
    """a glowing bullet streak along +Y; move it along its path each frame"""
    m = unlit(name + "Mat", hex_color, strength)
    t = cyl(name, r=r, depth=length, axis="Y", mat=m, parent=parent, segs=8, r2=r * 0.35)
    return t


def bullet(name="Bullet", parent=None, scale=1.0):
    """a small round with a pointed nose along +Y (for slow-motion shots)"""
    root = empty(name, parent=parent)
    cyl(name + "_case", r=0.0075 * scale, depth=0.03 * scale, axis="Y", mat=mat_brass(), parent=root, segs=12)
    n = cyl(name + "_nose", r=0.0075 * scale, depth=0.02 * scale, axis="Y", loc=(0, 0.025 * scale, 0), mat=mat("Copper", "#b8733a", metal=1, rough=0.3), parent=root, segs=12, r2=0.001)
    return root


def flash(name="Flash", size=0.25, parent=None, loc=(0, 0, 0)):
    """a muzzle flash star (scale it up for 2 frames when the gun fires)"""
    root = empty(name, loc, parent)
    m = unlit(name + "Mat", "#ffd27a", 8.0)
    for k in range(4):
        c = cyl(f"{name}_spike{k}", r=size * 0.22, depth=size * 1.6, axis="Y", mat=m, parent=root, segs=8, r2=0.0)
        c.location = (0, size * 0.6, 0)
        c.rotation_euler = (math.radians(12 * math.cos(k * 1.57)), 0, math.radians(12 * math.sin(k * 1.57)))
    sphere(name + "_core", r=size * 0.35, mat=unlit(name + "Core", "#fff4d6", 10.0), parent=root)
    return root


class Shards:
    """bits that fly off a hit (wood chips, steel bits, sparks). spawn once, then call update(t) each frame"""

    def __init__(self, name, origin, n=14, kind="wood", parent=None, seed=1, speed=3.0, spread=1.0, direction=(0, -1, 0.4), size=0.03):
        rnd = random.Random(seed)
        self.items = []
        if kind == "spark":
            m = unlit(name + "Mat", "#ffd88a", 10.0)
        elif kind == "steel":
            m = mat_steel()
        else:
            m = wood_mat(name + "Wood", light="#c68f58", dark="#8a5a30")
        d = Vector(direction).normalized()
        for i in range(n):
            sz = size * rnd.uniform(0.5, 1.4)
            if kind == "spark":
                o = cyl(f"{name}{i}", r=sz * 0.15, depth=sz * 3, axis="Y", mat=m, parent=parent, segs=6)
            else:
                o = box(f"{name}{i}", (sz, sz * rnd.uniform(0.3, 1.0), sz * rnd.uniform(0.2, 0.6)), mat=m, parent=parent)
            v = (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * spread).normalized() * speed * rnd.uniform(0.5, 1.3)
            spin = Vector((rnd.uniform(-12, 12), rnd.uniform(-12, 12), rnd.uniform(-12, 12)))
            self.items.append((o, Vector(origin), v, spin))
            o.hide_render = True
            o.location = origin

    def update(self, t, t0, gravity=9.8, life=1.5):
        dt = t - t0
        for (o, p0, v, spin) in self.items:
            vis = 0 <= dt <= life
            o.hide_render = not vis
            if vis:
                o.location = p0 + v * dt + Vector((0, 0, -0.5 * gravity * dt * dt))
                o.rotation_euler = spin * dt


class Smoke:
    """a trail of soft grey puffs behind a moving point (engine smoke when a plane is hit). Puffs grow and fade."""

    def __init__(self, name, n=40, parent=None, hex_color="#5b5b5b", size=0.35, opacity=0.6):
        self.puffs = []
        m = bpy.data.materials.new(name + "Mat")
        m.use_nodes = True
        nt = m.node_tree
        p = nt.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = col(hex_color)
        p.inputs["Roughness"].default_value = 1.0
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        lw = nt.nodes.new("ShaderNodeLayerWeight")        # soft edges: fade where the puff turns away from the camera
        lw.inputs["Blend"].default_value = 0.5
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(lw.outputs["Facing"], inv.inputs[1])
        sq = nt.nodes.new("ShaderNodeMath")
        sq.operation = "POWER"
        sq.inputs[1].default_value = 2.0
        nt.links.new(inv.outputs[0], sq.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(oi.outputs["Alpha"], mul.inputs[0])
        nt.links.new(sq.outputs[0], mul.inputs[1])
        nt.links.new(mul.outputs[0], p.inputs["Alpha"])
        _try(m, "surface_render_method", "BLENDED")
        _try(m, "blend_method", "BLEND")
        _try(m, "use_transparent_shadow", True)
        for i in range(n):
            s = sphere(f"{name}{i}", r=size, mat=m, parent=parent, segs=10)
            s.hide_render = True
            _try(s, "visible_shadow", False)
            self.puffs.append(s)
        self.size = size
        self.opacity = opacity

    def update(self, t, emit_fn, t0, rate=12.0, life=2.5, drift=(0, -6, 0.6)):
        """emit_fn(t) -> world position of the source at time t"""
        for i, s in enumerate(self.puffs):
            born = t0 + i / rate
            age = t - born
            if age < 0 or age > life:
                s.hide_render = True
                continue
            s.hide_render = False
            p = Vector(emit_fn(born)) + Vector(drift) * age
            s.location = p
            a = age / life
            k = 0.4 + 1.6 * a
            s.scale = (k, k, k)
            s.color = (1, 1, 1, self.opacity * (1 - a) ** 1.5)


def hide_tree(ob, hidden=True):
    """hide (or show) an object and everything parented under it in the render"""
    ob.hide_render = hidden
    for c in ob.children_recursive:
        c.hide_render = hidden


def trench_lines(name="Trenches", y0=-400, y1=400, x=0.0, z=0.05, zig=18.0, width=3.0, parent=None):
    """a zigzag trench line on the ground (front line seen from the air)"""
    m = mat("TrenchMud", "#4a3a2a", rough=1.0)
    root = empty(name, (x, 0, z), parent)
    y = y0
    k = 0
    while y < y1:
        y2 = y + 14
        x1 = (zig if k % 2 else -zig) * 0.5
        x2 = -x1
        strut(f"{name}{k}", (x1, y, 0), (x2, y2, 0), r=width / 2, mat=m, parent=root, segs=6)
        y = y2
        k += 1
    root.scale = (1, 1, 0.08)
    return root


def shed(name="Shed", size=(9.0, 12.0, 4.0), window="back", win_center=(0.0, 2.0), win_size=(2.2, 1.6), parent=None, loc=(0, 0, 0)):
    """a warm wooden workshop: plank floor and walls, roof beams, a bright window ("back" = the +Y wall, "left" = the -X wall, None)"""
    root = empty(name, loc, parent)
    sx, sy, sz = size
    floor_m = plank_mat(name + "Floor", light="#7a5f48", dark="#54402f", plank_w=0.22)
    wall_m = plank_mat(name + "Wall", light="#5c4838", dark="#3e3026", plank_w=0.25, vertical=True)
    ceil_m = plank_mat(name + "Ceil", light="#45372b", dark="#30261e", plank_w=0.3)
    box(name + "_floor", (sx, sy, 0.1), loc=(0, 0, -0.05), mat=floor_m, parent=root)
    box(name + "_ceil", (sx, sy, 0.1), loc=(0, 0, sz + 0.05), mat=ceil_m, parent=root)
    walls = {"back": ((sx, 0.1, sz), (0, sy / 2, sz / 2)), "front": ((sx, 0.1, sz), (0, -sy / 2, sz / 2)),
             "left": ((0.1, sy, sz), (-sx / 2, 0, sz / 2)), "right": ((0.1, sy, sz), (sx / 2, 0, sz / 2))}
    for side, (dims, pos) in walls.items():
        if side != window:
            box(f"{name}_{side}", dims, loc=pos, mat=wall_m, parent=root)
            continue
        # a wall with a window hole: 4 pieces around it. u runs along the wall, v is height
        wu, wv = win_center
        ww, wh = win_size
        length = sx if side in ("back", "front") else sy
        pieces = [((length, wv - wh / 2), (0, (wv - wh / 2) / 2)),
                  ((length, sz - (wv + wh / 2)), (0, sz - (sz - (wv + wh / 2)) / 2)),
                  (((wu - ww / 2) + length / 2, wh), ((-length / 2 + ((wu - ww / 2) + length / 2) / 2), wv)),
                  ((length / 2 - (wu + ww / 2), wh), ((length / 2 - (length / 2 - (wu + ww / 2)) / 2), wv))]
        for k, ((pu, pv), (cu, cv)) in enumerate(pieces):
            if pu <= 0.01 or pv <= 0.01:
                continue
            if side in ("back", "front"):
                box(f"{name}_{side}{k}", (pu, 0.1, pv), loc=(cu, pos[1], cv), mat=wall_m, parent=root)
            else:
                box(f"{name}_{side}{k}", (0.1, pu, pv), loc=(pos[0], cu, cv), mat=wall_m, parent=root)
        frame_m = wood_mat(name + "Frame", light="#3e2a1b", dark="#2a1c12")
        out_ground = unlit(name + "Outside", "#bcd8a8", 2.4)
        out_sky = unlit(name + "OutsideSky", "#e3f0fb", 3.0)
        if side in ("back", "front"):
            sgn = 1 if side == "back" else -1
            y = pos[1] + sgn * 3.0
            box(name + "_outside", (ww * 4, 0.05, wh * 1.6), loc=(wu, y, wv - wh * 0.55), mat=out_ground, parent=root)
            box(name + "_outsky", (ww * 4, 0.05, wh * 2.0), loc=(wu, y + sgn * 0.02, wv + wh * 0.9), mat=out_sky, parent=root)
            for (du, dv, fw, fh) in ((0, wh / 2, ww + 0.16, 0.08), (0, -wh / 2, ww + 0.16, 0.08), (ww / 2, 0, 0.08, wh), (-ww / 2, 0, 0.08, wh)):
                box(f"{name}_frame{du}{dv}", (fw, 0.16, fh), loc=(wu + du, pos[1] - sgn * 0.03, wv + dv), mat=frame_m, parent=root)
            area_light(name + "_winlight", (wu, pos[1] - sgn * 0.3, wv), (90 * sgn, 0, 0), size=2.2, energy=1600, color="#f4f7ff")
        else:
            x = pos[0] - 3.0
            box(name + "_outside", (0.05, ww * 4, wh * 1.6), loc=(x, wu, wv - wh * 0.55), mat=out_ground, parent=root)
            box(name + "_outsky", (0.05, ww * 4, wh * 2.0), loc=(x - 0.02, wu, wv + wh * 0.9), mat=out_sky, parent=root)
            area_light(name + "_winlight", (pos[0] + 0.3, wu, wv), (0, -90, 0), size=2.2, energy=1600, color="#f4f7ff")
    beam_m = wood_mat(name + "Beam", light="#5e3f28", dark="#3b2617")
    for k in range(-2, 3):
        box(f"{name}_beam{k}", (sx, 0.22, 0.25), loc=(0, k * sy / 5, sz - 0.12), mat=beam_m, parent=root)
    area_light(name + "_top", (0, 0, sz - 0.4), (0, 0, 0), size=4.0, energy=1000, color="#ffe2b8")
    point_light(name + "_warm", (sx / 2 - 1.2, -sy / 2 + 2.0, 2.5), energy=450, color="#ffc98a", radius=0.5)
    return root


def stand(name="Stand", height=1.2, width=0.8, depth=0.6, parent=None, loc=(0, 0, 0)):
    """a dark steel test frame (two A-legs and a top bar) to hold an engine or a gun"""
    root = empty(name, loc, parent)
    m = mat("StandSteel", "#26272a", metal=0.7, rough=0.5)
    for sx in (-width / 2, width / 2):
        strut(f"{name}_l{sx}a", (sx, -depth / 2, 0), (sx * 0.6, 0, height), r=0.035, mat=m, parent=root)
        strut(f"{name}_l{sx}b", (sx, depth / 2, 0), (sx * 0.6, 0, height), r=0.035, mat=m, parent=root)
        box(f"{name}_foot{sx}", (0.12, depth + 0.1, 0.05), loc=(sx, 0, 0.025), mat=m, parent=root)
    box(f"{name}_top", (width * 0.7, 0.12, 0.08), loc=(0, 0, height), mat=m, parent=root)
    return root


# ---------------------------------------------------------------- a 1915-style monoplane
def monoplane(name="Plane", markings="cross", parent=None, wedges=False, gun=True, body="#e9e4d8", pilot_on=True, prop_radius=1.3):
    """a 1915 shoulder-wing monoplane with a rotary engine, a two-blade propeller and an optional gun over the nose.
    markings: "cross" (German), "roundel_fr" (French), "roundel_gb" (British), None.
    Returns dict with root, prop (spin its rotation_euler.y), blur (prop disc), gun, muzzle, pilot, nose (empty at the prop hub)."""
    root = empty(name, parent=parent)
    skin = mat(name + "Skin", body, rough=0.55)
    silver = mat("Cowl", "#cfd2d6", metal=0.85, rough=0.22)
    # fuselage: round metal nose, then fabric box tapering to the tail
    loft(name + "_fuse", [
        (1.05, 0.40, 0.40, 0.0), (0.7, 0.42, 0.42, 0.0), (0.2, 0.40, 0.42, 0.02), (-0.6, 0.36, 0.40, 0.04),
        (-1.6, 0.30, 0.34, 0.06), (-3.0, 0.20, 0.24, 0.10), (-4.4, 0.11, 0.14, 0.16), (-5.2, 0.05, 0.06, 0.2)
    ], mat=skin, parent=root, exponent=3.4)
    cowl = cowling(name + "_cowl", r=0.47, depth=0.5, loc=(0, 1.2, 0), parent=root, gap_deg=70, mat_=silver)
    eng = rotary_engine(name + "_engine", r=0.4, loc=(0, 1.25, 0), parent=root)
    eng.scale = (0.95, 0.95, 0.95)
    nose = empty(name + "_nose", (0, 1.55, 0), root)
    prop = propeller(name + "_prop", radius=prop_radius, parent=nose, wedges=wedges, wedge_r=0.63)
    blur = prop_blur_disc(name + "_blur", radius=prop_radius, parent=nose)
    blur.hide_render = True
    # wing at the shoulder, wires to a cabane above the cockpit
    wing(name + "_wing", span=9.4, chord=1.75, thick=0.11, loc=(0, 0.15, 0.38), mat=skin, parent=root, tip_round=0.35, dihedral_deg=1.5)
    cab_top = Vector((0, -0.2, 1.25))
    wire_m = mat("Wire", "#5c5c5c", metal=0.8, rough=0.3)
    strut(name + "_cabL", (-0.28, -0.1, 0.42), cab_top, r=0.025, mat=wire_m, parent=root)
    strut(name + "_cabR", (0.28, -0.1, 0.42), cab_top, r=0.025, mat=wire_m, parent=root)
    strut(name + "_cabB", (0, -0.6, 0.42), cab_top, r=0.025, mat=wire_m, parent=root)
    for sx in (-1, 1):
        for yy in (0.8, -0.45):
            strut(f"{name}_wire{sx}{yy}", cab_top, (sx * 3.6, yy, 0.45), r=0.005, mat=wire_m, parent=root)
            strut(f"{name}_wireb{sx}{yy}", (0, yy * 0.5, -0.6), (sx * 3.6, yy, 0.34), r=0.005, mat=wire_m, parent=root)
    # tail
    wing(name + "_tailplane", span=3.0, chord=0.9, thick=0.05, loc=(0, -4.95, 0.18), mat=skin, parent=root, tip_round=0.6)
    fin = [(0.0, 0.0), (0.35, 0.05), (0.55, 0.5), (0.4, 1.05), (0.0, 1.15), (-0.45, 0.9), (-0.55, 0.3), (-0.4, 0.0)]
    rud = extrude_poly(name + "_rudder", [(y, z) for (y, z) in fin], depth=0.04, plane="YZ", mat=skin, parent=root, loc=(0, -5.25, 0.15))
    # landing gear
    gear_m = mat("Gear", "#3a3a3a", metal=0.6, rough=0.4)
    for sx in (-1, 1):
        strut(f"{name}_gearF{sx}", (sx * 0.25, 0.6, -0.3), (sx * 0.95, 0.35, -1.25), r=0.03, mat=gear_m, parent=root)
        strut(f"{name}_gearB{sx}", (sx * 0.25, -0.2, -0.3), (sx * 0.95, 0.35, -1.25), r=0.03, mat=gear_m, parent=root)
        wheel(f"{name}_wheel{sx}", r=0.34, w=0.1, loc=(sx * 1.02, 0.35, -1.25), parent=root)
    strut(name + "_axle", (-1.0, 0.35, -1.25), (1.0, 0.35, -1.25), r=0.025, mat=gear_m, parent=root)
    strut(name + "_skid", (0, -4.9, -0.05), (0, -5.1, -0.35), r=0.025, mat=gear_m, parent=root)
    # cockpit rim
    torus(name + "_rim", R=0.32, r=0.04, loc=(0, -0.75, 0.41), mat=mat("Leather", "#4a2f1c", rough=0.5), parent=root, segs=32)
    out = {"root": root, "prop": prop, "blur": blur, "nose": nose, "gun": None, "muzzle": None, "pilot": None, "cowl": cowl}
    if pilot_on:
        out["pilot"] = pilot(name + "_pilot", parent=root, loc=(0, -0.8, 0.45))
    if gun:
        g, mz = machine_gun(name + "_gun", length=1.1, parent=root, loc=(0.0, 0.05, 0.62))
        box(name + "_gunmount", (0.1, 0.5, 0.16), loc=(0, -0.1, 0.5), mat=mat("GunBlack", "#1d1e20", metal=0.7, rough=0.42), parent=root)
        out["gun"], out["muzzle"] = g, mz
    # markings
    if markings == "cross":
        for sx in (-1, 1):
            cross_pattee(f"{name}_wcross{sx}", size=1.1, plane="XY", parent=root, loc=(sx * 3.5, 0.15, 0.47))
            cross_pattee(f"{name}_ucross{sx}", size=1.1, plane="XY", parent=root, loc=(sx * 3.5, 0.15, 0.30)).rotation_euler = (math.radians(180), 0, 0)
        for sx in (-1, 1):
            c = cross_pattee(f"{name}_fcross{sx}", size=0.55, plane="YZ", parent=root, loc=(sx * 0.13, -4.0, 0.16))
        cross_pattee(name + "_rcross", size=0.6, plane="YZ", parent=root, loc=(0.03, -5.25, 0.7))
    elif markings in ("roundel_fr", "roundel_gb"):
        cols = ("#1f3f8f", "#f2f2ee", "#c0262d")
        for sx in (-1, 1):
            roundel(f"{name}_wround{sx}", size=1.2, colors=cols, plane="XY", parent=root, loc=(sx * 3.4, 0.15, 0.46))
            r2 = roundel(f"{name}_uround{sx}", size=1.2, colors=cols, plane="XY", parent=root, loc=(sx * 3.4, 0.15, 0.31))
            r2.rotation_euler = (math.radians(180), 0, 0)
    return out


def spin(prop_root, blur_obj, t, rev_per_s, show_blur=None, visual_rev_per_s=2.3):
    """turn a propeller. Fast props (> 6 rev/s) show the blur disc and turn the blades at a slower visual speed,
    the way a camera sees them; slow-motion props turn for real."""
    fast = rev_per_s > 6 if show_blur is None else show_blur
    rate = visual_rev_per_s if fast else rev_per_s
    prop_root.rotation_euler = (0, 2 * math.pi * rate * t, 0)
    if blur_obj is not None:
        blur_obj.hide_render = not fast


# ---------------------------------------------------------------- camera
class Camera:
    """keyed camera: keys = [(u, location, look_at, lens_mm), ...] with u from 0 to 1 over the shot.
    Positions blend with a smooth curve; look_at can be a point or an object (its world position).
    shake = metres of slow handheld drift (0 = locked)."""

    def __init__(self, keys, shake=0.02, seed=3, roll_deg=0.0):
        cd = bpy.data.cameras.new("Cam")
        cd.lens = keys[0][3]
        cd.clip_start = 0.02
        cd.clip_end = 30000
        cd.sensor_fit = "VERTICAL"
        cd.sensor_height = 24
        self.ob = link(bpy.data.objects.new("Cam", cd))
        bpy.context.scene.camera = self.ob
        self.keys = sorted(keys, key=lambda k: k[0])
        self.shake = shake
        self.seed = seed
        self.roll = roll_deg

    @staticmethod
    def _pos(p):
        if hasattr(p, "matrix_world"):
            return p.matrix_world.translation.copy()
        return Vector(p)

    def _interp(self, u):
        ks = self.keys
        if u <= ks[0][0]:
            return ks[0][1], ks[0][2], ks[0][3], 0.0
        if u >= ks[-1][0]:
            return ks[-1][1], ks[-1][2], ks[-1][3], 0.0
        for a, b in zip(ks, ks[1:]):
            if a[0] <= u <= b[0]:
                w = smooth((u - a[0]) / max(1e-6, b[0] - a[0]))
                return (self._pos(a[1]).lerp(self._pos(b[1]), w), self._pos(a[2]).lerp(self._pos(b[2]), w), lerp(a[3], b[3], w), w)
        return ks[-1][1], ks[-1][2], ks[-1][3], 0.0

    def update(self, u, t):
        loc, tgt, lens, _ = self._interp(u)
        loc, tgt = self._pos(loc), self._pos(tgt)
        if self.shake:
            s = self.shake
            loc = loc + Vector((s * math.sin(t * 0.9 + self.seed), s * math.sin(t * 1.3 + 2 * self.seed), s * 0.6 * math.sin(t * 1.1 + 3 * self.seed)))
        self.ob.location = loc
        d = tgt - loc
        q = d.to_track_quat("-Z", "Y")
        self.ob.rotation_mode = "QUATERNION"
        if self.roll:
            q = q @ Matrix.Rotation(math.radians(self.roll), 4, "Z").to_quaternion()
        self.ob.rotation_quaternion = q
        self.ob.data.lens = lens


def world_pos(ob):
    bpy.context.view_layer.update()
    return ob.matrix_world.translation.copy()
