"""Runs INSIDE Blender (free, headless). Builds the figures + props from anim.json and renders transparent PNG frames.

  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P render_blender.py -- anim.json out_dir

anim.json is written by make.py (you never edit it). Out: out_dir/f_0001.png ... (RGBA, figures only, no background)
and out_dir/screen.json (where the anchor points land on screen, for the 2D layer).
Two looks:
  toon  = side view, pearl-white pill shading + grey outline (inverted hull), flat black plates with a white hub
  pearl = 3/4 view glossy mannequin under spot lights, coloured plates, muscles can glow
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
A = json.load(open(argv[0]))
OUT = argv[1]
os.makedirs(OUT, exist_ok=True)
STYLE = A['style']
N = A['frames']
sc = bpy.context.scene

# ---------------------------------------------------------------- reset
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- render settings
for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = e
        break
    except TypeError:
        pass
W, H = A['size']
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = A.get('percent', 100)
sc.render.film_transparent = True
sc.render.fps = A['fps']
sc.frame_start, sc.frame_end = 1, N
sc.eevee.taa_render_samples = A.get('samples', 24)
try:
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = STYLE == 'pearl'
    sc.eevee.use_gtao = STYLE == 'pearl'
except AttributeError:
    pass
sc.view_settings.view_transform = 'Standard' if STYLE == 'toon' else 'AgX'
try:
    sc.view_settings.look = 'None' if STYLE == 'toon' else 'AgX - Medium High Contrast'
except TypeError:
    pass
if A.get('border'):
    x0, y0, x1, y1 = A['border']          # pixels, top-left origin
    sc.render.use_border = True
    sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_max_x = x0 / W, x1 / W
    sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / H, 1 - y0 / H
img = sc.render.image_settings
img.file_format = 'PNG'
img.color_mode = 'RGBA'
img.color_depth = '8'
img.compression = 15
sc.render.filepath = os.path.join(OUT, 'f_')
world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.012, 0.013, 0.016, 1)
bg.inputs[1].default_value = 1.0 if STYLE == 'pearl' else 0.0


# ---------------------------------------------------------------- materials
def hexrgb(h, lin=True):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    if lin:
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, 1.0)


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out


def ramp(nt, stops, interp='EASE'):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    while len(els) > 1:
        els.remove(els[-1])
    els[0].position, els[0].color = stops[0][0], (*([stops[0][1]] * 3), 1) if isinstance(stops[0][1], float) else stops[0][1]
    for pos, col in stops[1:]:
        e = els.new(pos)
        e.color = (*([col] * 3), 1) if isinstance(col, float) else col
    return r


def flat_mat(name, rgba, cull=False):
    m, nt, out = new_mat(name)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = rgba
    nt.links.new(em.outputs[0], out.inputs[0])
    m.use_backface_culling = cull
    return m


def toon_mat(name, tint=None, glow_key=None):
    """pill shading: bright in the middle, grey toward the silhouette, a touch of top-left light, a soft highlight"""
    m, nt, out = new_mat(name)
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs[0].default_value = 0.42
    rf = ramp(nt, [(0.0, 0.985), (0.40, 0.93), (0.72, 0.78), (1.0, 0.56)])
    nt.links.new(lw.outputs['Facing'], rf.inputs[0])
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    rl = ramp(nt, [(0.0, 0.80), (0.5, 0.96), (1.0, 1.0)])
    nt.links.new(s2r.outputs[0], rl.inputs[0])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0
    nt.links.new(rf.outputs[0], mul.inputs[6])
    nt.links.new(rl.outputs[0], mul.inputs[7])
    col = mul.outputs[2]
    if tint is not None:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        val = nt.nodes.new('ShaderNodeValue')
        val.name = 'glow'
        val.outputs[0].default_value = 0.0
        nt.links.new(val.outputs[0], mix.inputs[0])
        nt.links.new(col, mix.inputs[6])
        mix.inputs[7].default_value = tint
        col = mix.outputs[2]
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(col, em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def pearl_mat(name, base=(0.90, 0.90, 0.92, 1), tint=None):
    m, nt, out = new_mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = base
    p.inputs['Roughness'].default_value = 0.34
    for k, v in (('Subsurface Weight', 0.12), ('Coat Weight', 0.35), ('Coat Roughness', 0.18),
                 ('Specular IOR Level', 0.55)):
        if k in p.inputs:
            p.inputs[k].default_value = v
    if 'Subsurface Radius' in p.inputs:
        p.inputs['Subsurface Radius'].default_value = (0.05, 0.05, 0.05)
    shader = p.outputs[0]
    if tint is not None:
        g = nt.nodes.new('ShaderNodeBsdfPrincipled')
        g.inputs['Base Color'].default_value = tint
        g.inputs['Roughness'].default_value = 0.3
        g.inputs['Emission Color'].default_value = tint
        g.inputs['Emission Strength'].default_value = 0.9
        if 'Coat Weight' in g.inputs:
            g.inputs['Coat Weight'].default_value = 0.4
        mix = nt.nodes.new('ShaderNodeMixShader')
        val = nt.nodes.new('ShaderNodeValue')
        val.name = 'glow'
        val.outputs[0].default_value = 0.0
        nt.links.new(val.outputs[0], mix.inputs[0])
        nt.links.new(shader, mix.inputs[1])
        nt.links.new(g.outputs[0], mix.inputs[2])
        shader = mix.outputs[0]
    nt.links.new(shader, out.inputs[0])
    return m


def plastic_mat(name, rgba, rough=0.45, metal=0.0):
    m, nt, out = new_mat(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = rgba
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    nt.links.new(p.outputs[0], out.inputs[0])
    return m


OUTLINE = flat_mat('outline', hexrgb(A.get('outline', '#4a4d54')), cull=True)
PLATE_OUTLINE = flat_mat('plate_outline', hexrgb(A.get('plate_outline', '#63666e')), cull=True)


def add_outline(obj, mat=OUTLINE, px=None):
    if STYLE != 'toon':
        return
    t = A.get('outline_m', 0.019) if px is None else px
    obj.data.materials.append(mat)
    mod = obj.modifiers.new('outline', 'SOLIDIFY')
    mod.thickness = t
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = len(obj.data.materials) - 1


# ---------------------------------------------------------------- meshes
def mesh_obj(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    me.materials.append(mat)
    ob.rotation_mode = 'QUATERNION'
    return ob


def lathe(profile, seg=40):
    """profile = [(radius, z)] bottom to top -> verts, faces around +Z"""
    verts, faces = [], []
    for r, z in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for k in range(len(profile) - 1):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    return verts, faces


def capsule(name, L, ra, rb, mat, rings=10, seg=40):
    th0 = math.asin(max(-1.0, min(1.0, (ra - rb) / L))) if L > 1e-6 else 0.0
    prof = []
    for i in range(rings + 1):
        ph = -math.pi / 2 + (th0 + math.pi / 2) * i / rings
        prof.append((ra * math.cos(ph), ra * math.sin(ph)))
    for i in range(1, rings + 1):
        ph = th0 + (math.pi / 2 - th0) * i / rings
        prof.append((rb * math.cos(ph), L + rb * math.sin(ph)))
    return mesh_obj(name, *lathe(prof, seg), mat)


def ellipsoid(name, radii, mat, rings=24, seg=40):
    prof = [(math.cos(-math.pi / 2 + math.pi * i / rings), math.sin(-math.pi / 2 + math.pi * i / rings))
            for i in range(rings + 1)]
    v, f = lathe(prof, seg)
    v = [(x * radii[0], y * radii[1], z * radii[2]) for x, y, z in v]
    return mesh_obj(name, v, f, mat)


def disc(name, r, t, mat, bevel=0.006, seg=56, hole=0.0):
    """a plate: cylinder along +Y (the bar axis), rounded edges"""
    b = min(bevel, t / 2.5, r / 4)
    prof = [(1e-5, -t / 2), (r - b, -t / 2), (r - b * 0.3, -t / 2 + b * 0.3), (r, -t / 2 + b), (r, t / 2 - b),
            (r - b * 0.3, t / 2 - b * 0.3), (r - b, t / 2), (1e-5, t / 2)]
    v, f = lathe(prof, seg)
    v = [(x, z, y) for x, y, z in v]      # axis Z -> Y
    ob = mesh_obj(name, v, f, mat, smooth=True)
    return ob


# ---------------------------------------------------------------- lights + camera
cam_d = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
C = A['camera']
cam.location = Vector(C['loc'])
cam.rotation_mode = 'QUATERNION'
cam.rotation_quaternion = (Vector(C['look_at']) - Vector(C['loc'])).to_track_quat('-Z', 'Y')
cam_d.lens = C['lens']
cam_d.sensor_fit = 'AUTO'
cam_d.sensor_width = 36
cam_d.clip_start, cam_d.clip_end = 0.1, 100


def light(kind, loc, look, energy, size=0.5, spot=None, color=(1, 1, 1)):
    ld = bpy.data.lights.new('L', kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    if kind == 'SPOT':
        ld.spot_size = math.radians(spot or 45)
        ld.spot_blend = 0.7
        ld.shadow_soft_size = size
    if kind == 'SUN':
        ld.angle = math.radians(8)
    ob = bpy.data.objects.new('L', ld)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y')
    return ob


def stage_mat(name, kind, tint, alpha_k):
    """pearl look: the light beam (kind='beam') or the lit floor pool (kind='pool'), see-through, tintable"""
    m, nt, out = new_mat(name)
    m.surface_render_method = 'BLENDED'
    val = nt.nodes.new('ShaderNodeValue')
    val.name = 'tint'
    val.outputs[0].default_value = 0.0
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(val.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = (1, 1, 1, 1)
    mix.inputs[7].default_value = tint
    tex = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tex.outputs['Object'], sep.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    ms = nt.nodes.new('ShaderNodeMixShader')
    if kind == 'beam':
        # brighter near the lamp, soft edges (facing), fades out toward the floor
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs[0].default_value = 0.5
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        nt.links.new(lw.outputs['Facing'], inv.inputs[1])
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2
        nt.links.new(inv.outputs[0], pw.inputs[0])
        zr = nt.nodes.new('ShaderNodeMapRange')
        nt.links.new(sep.outputs['Z'], zr.inputs[0])
        zr.inputs[1].default_value, zr.inputs[2].default_value = -0.2, A['beam_h']
        zr.inputs[3].default_value, zr.inputs[4].default_value = 0.25, 1.0
        top = nt.nodes.new('ShaderNodeMapRange')       # soft top: no hard edge where the frame or border cuts it
        nt.links.new(sep.outputs['Z'], top.inputs[0])
        top.inputs[1].default_value, top.inputs[2].default_value = A['beam_h'] * 0.76, A['beam_h'] * 0.42
        top.inputs[3].default_value, top.inputs[4].default_value = 0.0, 1.0
        zt = nt.nodes.new('ShaderNodeMath'); zt.operation = 'MULTIPLY'
        nt.links.new(zr.outputs[0], zt.inputs[0]); nt.links.new(top.outputs[0], zt.inputs[1])
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'
        nt.links.new(pw.outputs[0], a.inputs[0]); nt.links.new(zt.outputs[0], a.inputs[1])
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = alpha_k
        nt.links.new(a.outputs[0], k.inputs[0])
        alpha = k.outputs[0]
        nt.links.new(mix.outputs[2], em.inputs[0])
    else:
        # floor: the spot light's real pool + the figures' real shadows, faded out at the rim
        dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
        s2r = nt.nodes.new('ShaderNodeShaderToRGB')
        nt.links.new(dif.outputs[0], s2r.inputs[0])
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.0
        nt.links.new(s2r.outputs[0], mul.inputs[6]); nt.links.new(mix.outputs[2], mul.inputs[7])
        dim = nt.nodes.new('ShaderNodeMix'); dim.data_type = 'RGBA'; dim.blend_type = 'MULTIPLY'
        dim.inputs[0].default_value = 1.0
        nt.links.new(mul.outputs[2], dim.inputs[6])
        dim.inputs[7].default_value = (A.get('pool_k', 0.045),) * 3 + (1,)
        nt.links.new(dim.outputs[2], em.inputs[0])
        ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
        nt.links.new(tex.outputs['Object'], ln.inputs[0])
        rr = nt.nodes.new('ShaderNodeMapRange')
        nt.links.new(ln.outputs['Value'], rr.inputs[0])
        rr.inputs[1].default_value, rr.inputs[2].default_value = 0.0, A['pool_r']
        rr.inputs[3].default_value, rr.inputs[4].default_value = 1.0, 0.0
        sm = nt.nodes.new('ShaderNodeMath'); sm.operation = 'POWER'; sm.inputs[1].default_value = 0.8
        nt.links.new(rr.outputs[0], sm.inputs[0])
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = alpha_k
        nt.links.new(sm.outputs[0], k.inputs[0])
        alpha = k.outputs[0]
    em.inputs[1].default_value = 1.0
    nt.links.new(alpha, ms.inputs[0])
    nt.links.new(tr.outputs[0], ms.inputs[1])
    nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs[0])
    return m


tint_keys = []    # (material or light, keys, color)
if STYLE == 'toon':
    light('SUN', (C['loc'][0] - 3, C['loc'][1], 4), (0, 0, 0.8), 3.0)
else:
    A.setdefault('beam_h', 3.3)
    A.setdefault('pool_r', 0.95)
    for f in A['figures']:
        x, y = f['place'][:2]
        tint = hexrgb(f.get('tint_color', '#ffffff'))
        lo = light('SPOT', (x, y, 3.6), (x, y, 0.0), A.get('spot_w', 1000), size=0.25, spot=36)
        bm_ = stage_mat(f"beam_{f['name']}", 'beam', tint, A.get('beam_a', 0.16))
        bo = mesh_obj(f"beam_{f['name']}", *lathe([(A.get('beam_bot', 0.95), 0.0), (0.10, A['beam_h'])], 64), bm_)
        bo.location = (x, y, 0.0)
        pm_ = stage_mat(f"pool_{f['name']}", 'pool', tint, A.get('pool_a', 1.0))
        pv = [(0, 0, 0)] + [(A['pool_r'] * math.cos(2 * math.pi * i / 72), A['pool_r'] * math.sin(2 * math.pi * i / 72), 0)
                            for i in range(72)]
        po = mesh_obj(f"pool_{f['name']}", pv, [(0, i + 1, (i + 1) % 72 + 1) for i in range(72)], pm_)
        po.location = (x, y, 0.002)
        if f.get('tint_keys'):
            tint_keys.append((bm_, lo, f['tint_keys'], tint))
            tint_keys.append((pm_, None, f['tint_keys'], tint))
    cl = Vector(C['loc'])
    light('AREA', (cl.x * 0.6 - 1.2, cl.y * 0.75, 2.0), (0, 0, 1.0), A.get('fill_w', 260), size=3)
    light('AREA', (0, 3.5, 2.6), (0, 0, 1.2), A.get('rim_w', 140), size=2.5)

# camera moves (per-frame keys: loc, look_at, lens)
if C.get('keys'):
    cam_d.animation_data_create()
    for f, (lx, ly, lz, tx, ty, tz, lens) in enumerate(C['keys']):
        cam.location = (lx, ly, lz)
        cam.rotation_quaternion = (Vector((tx, ty, tz)) - Vector((lx, ly, lz))).to_track_quat('-Z', 'Y')
        cam_d.lens = lens
        cam.keyframe_insert('location', frame=f + 1)
        cam.keyframe_insert('rotation_quaternion', frame=f + 1)
        cam_d.keyframe_insert('lens', frame=f + 1)

# ---------------------------------------------------------------- figures
t0 = time.time()
anim_objs = []      # (object, per-frame [x,y,z,qw,qx,qy,qz])
glow_keys = []      # (material, keys)
for fi, F in enumerate(A['figures']):
    base_m = toon_mat(f'body{fi}') if STYLE == 'toon' else pearl_mat(f'body{fi}')
    seg_m = {}
    for gi, G in enumerate(F.get('glows', [])):
        tint = hexrgb(G['color'])
        gm = toon_mat(f'glow{fi}_{gi}', tint=tint) if STYLE == 'toon' else pearl_mat(f'glow{fi}_{gi}', tint=tint)
        glow_keys.append((gm, G['keys']))
        for s in G['segs']:
            seg_m.setdefault(s, gm)
    for pi, part in enumerate(F['parts']):
        m = seg_m.get(part['name'], base_m)
        if part['kind'] == 'capsule':
            ob = capsule(f"{fi}_{part['name']}", part['len'], part['ra'], part['rb'], m)
        else:
            ob = ellipsoid(f"{fi}_{part['name']}", part['radii'], m)
        add_outline(ob)
        anim_objs.append((ob, [fr[pi] for fr in F['xf']]))

# ---------------------------------------------------------------- props
for pi, P in enumerate(A['props']):
    k = P['kind']
    root = bpy.data.objects.new(f'prop{pi}', None)
    sc.collection.objects.link(root)
    root.rotation_mode = 'QUATERNION'
    parts = []
    if k == 'barbell':
        bar_c = hexrgb(P.get('bar_color', '#3a3d44' if STYLE == 'toon' else '#2b2d31'))
        barm = flat_mat(f'bar{pi}', bar_c) if STYLE == 'toon' else plastic_mat(f'bar{pi}', bar_c, 0.3, 0.8)
        L = P.get('bar_len', 1.5)
        y_far = L / 2
        if STYLE == 'toon':   # side view: bar from inside the body to the near hub (no stubs poking out)
            L = sum(t + P.get('gap', 0.012) for _, t in P['plates']) + 0.01
            y_far = -P.get('inner', 0.47) + 0.005
        b = capsule(f'bar{pi}', L, 0.016, 0.016, barm, rings=4, seg=20)
        b.rotation_quaternion = Quaternion((1, 0, 0), math.radians(90))   # +Z -> -Y
        b.location = (0, y_far, 0)
        parts.append(b)
        pc = P.get('plate_color', '#1b1d22')
        if STYLE == 'toon':
            pm = flat_mat(f'plate{pi}', hexrgb(pc))
        else:
            pm = plastic_mat(f'plate{pi}', hexrgb(pc), 0.42)
        hubm = flat_mat(f'hub{pi}', hexrgb(P.get('hub_color', '#c9cbd2'))) if STYLE == 'toon' else \
            plastic_mat(f'hub{pi}', hexrgb('#1a1a1c'), 0.3, 0.6)
        for sgn in ((-1,) if STYLE == 'toon' else (-1, 1)):    # toon: only the camera-side plates
            y = P.get('inner', 0.47)
            for j, (r, t) in enumerate(P['plates']):
                d = disc(f'pl{pi}_{sgn}_{j}', r, t, pm)
                d.location = (0, sgn * (y + t / 2), 0)
                add_outline(d, PLATE_OUTLINE, A.get('plate_outline_m', 0.026))
                parts.append(d)
                y += t + P.get('gap', 0.012)
            hub = disc(f'hub{pi}_{sgn}', P.get('hub_r', 0.044), 0.02, hubm, bevel=0.008)
            hub.location = (0, sgn * (y + 0.004), 0)
            parts.append(hub)
            if STYLE == 'pearl':
                sl = capsule(f'sleeve{pi}_{sgn}', 0.12, 0.024, 0.024, barm, rings=4, seg=20)
                sl.rotation_quaternion = Quaternion((1, 0, 0), math.radians(-90 if sgn > 0 else 90))
                sl.location = (0, sgn * (y - 0.01), 0)
                parts.append(sl)
        sy = math.radians(P.get('stack_yaw', 24 if STYLE == 'toon' else 0))
        if sy and len(P['plates']) > 1:
            # side view: fan the plate stack around the outer plate so 2-3 plates read as a stack (bar is hidden)
            y_out = P.get('inner', 0.47) + sum(t + P.get('gap', 0.012) for _, t in P['plates'][:-1]) + P['plates'][-1][1] / 2
            pivot = Vector((0, -y_out, 0))
            qz = Quaternion((0, 0, 1), sy)
            for ob in parts:
                ob.location = pivot + qz @ (Vector(ob.location) - pivot)
                ob.rotation_quaternion = qz @ ob.rotation_quaternion
    elif k == 'dumbbell':
        r = P.get('size', 0.06)
        dm = flat_mat(f'db{pi}', hexrgb(P.get('color') or '#2a2c31')) if STYLE == 'toon' else \
            plastic_mat(f'db{pi}', hexrgb(P.get('color') or '#2a2c31'), 0.4)
        h = capsule(f'dbh{pi}', 0.16, 0.016, 0.016, dm, rings=4, seg=16)
        h.rotation_quaternion = Quaternion((1, 0, 0), math.radians(90))
        h.location = (0, 0.08, 0)
        parts.append(h)
        for sgn in (-1, 1):
            d = disc(f'dbp{pi}_{sgn}', r, 0.05, dm, bevel=0.01)
            d.location = (0, sgn * 0.075, 0)
            add_outline(d, PLATE_OUTLINE, 0.012)
            parts.append(d)
    elif k == 'pole':
        pm = flat_mat(f'pole{pi}', hexrgb(P.get('color', '#4a4c52'))) if STYLE == 'toon' else \
            plastic_mat(f'pole{pi}', hexrgb(P.get('color', '#3a3c42')), 0.35, 0.7)
        a, bb = Vector(P['a']), Vector(P['b'])
        ob = capsule(f'pole{pi}', (bb - a).length, P.get('r', 0.007), P.get('r', 0.007), pm, rings=2, seg=16)
        ob.location = a
        ob.rotation_quaternion = (bb - a).to_track_quat('Z', 'Y')
        continue
    elif k == 'mat':
        mm = plastic_mat(f'mat{pi}', hexrgb(P.get('color', '#2a2c30')), 0.7)
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob = bpy.context.active_object
        ob.scale = (P.get('len', 1.9), P.get('wid', 0.7), 0.012)
        ob.location = Vector(P['loc'])
        ob.data.materials.append(mm)
        mod = ob.modifiers.new('bev', 'BEVEL')
        mod.width = 0.004
        mod.segments = 2
        continue
    for ob in parts:
        ob.parent = root
    if 'xf' in P:
        anim_objs.append((root, P['xf']))
    else:
        root.location = Vector(P['loc'])
        if 'quat' in P:
            root.rotation_quaternion = Quaternion(P['quat'])

# ---------------------------------------------------------------- keyframes
for ob, frames in anim_objs:
    for f, x in enumerate(frames):
        ob.location = x[:3]
        if len(x) >= 7:
            ob.rotation_quaternion = x[3:7]
            ob.keyframe_insert('rotation_quaternion', frame=f + 1)
        ob.keyframe_insert('location', frame=f + 1)
for m, keys in glow_keys:
    node = m.node_tree.nodes['glow']
    for f, v in keys:
        node.outputs[0].default_value = v
        node.outputs[0].keyframe_insert('default_value', frame=f + 1)
for m, lo, keys, tint in tint_keys:
    node = m.node_tree.nodes['tint']
    for f, v in keys:
        node.outputs[0].default_value = v
        node.outputs[0].keyframe_insert('default_value', frame=f + 1)
        if lo is not None:
            lo.data.color = [1 + (c - 1) * v * 0.8 for c in tint[:3]]
            lo.data.keyframe_insert('color', frame=f + 1)
print(f'built scene in {time.time() - t0:.1f}s', flush=True)

# ---------------------------------------------------------------- anchors -> screen
sc.frame_set(A.get('anchor_frame', 0) + 1)
bpy.context.view_layer.update()
scr = {}
for name, p in A.get('anchors', {}).items():
    co = world_to_camera_view(sc, cam, Vector(p))
    scr[name] = [co.x * W, (1 - co.y) * H]
json.dump(scr, open(os.path.join(OUT, 'screen.json'), 'w'), indent=1)

if A.get('only'):
    fr = A['only']
    for f in fr:
        sc.frame_set(f + 1)
        sc.render.filepath = os.path.join(OUT, f'f_{f + 1:04d}.png')
        bpy.ops.render.render(write_still=True)
else:
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print(f'rendered {N} frames in {time.time() - t0:.1f}s', flush=True)
