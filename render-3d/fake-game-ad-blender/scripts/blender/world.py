import os as _os
BL = _os.environ.get('FGA_WORK', _os.getcwd()).replace(chr(92), '/')  # working folder (was a hard-coded sandbox path)
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import mats as M
from mats import N, new_mat
from chars import Acc, link

def _font(name):
    """Poppins from $FGA_FONTS, <work>/fonts, or the kit's assets/fonts; the old Linux path last."""
    for d in (_os.environ.get('FGA_FONTS'), BL + '/fonts', _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'assets', 'fonts')):
        if d and _os.path.exists(_os.path.join(d, name)): return _os.path.join(d, name)
    return '/usr/share/fonts/truetype/google-fonts/' + name


FONT = _font('Poppins-Bold.ttf')


def B(x, y, z):
    """three.js (x,y,z) -> Blender."""
    return (-x, z, y)


def coll(name, parent=None, hide=False):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    if hide:
        c.hide_render = True
        c.hide_viewport = True
    return c


def mesh_obj(name, me, c=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); (c or bpy.context.scene.collection).objects.link(o); o.location = loc
    return o


# ---------------- materials ----------------
def img_node(n, path, noncolor=False, interp='Linear'):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        im.colorspace_settings.name = 'Non-Color'
    t = n.n('ShaderNodeTexImage'); t.image = im; t.extension = 'REPEAT'; t.interpolation = interp
    return t


def asphalt_mat():
    m = new_mat('asphalt'); n = N(m)
    co = n.coord('Object')
    sep = n.n('ShaderNodeSeparateXYZ'); n.l(co, sep.inputs[0])
    uv = n.n('ShaderNodeCombineXYZ')
    n.l(n.math('ADD', n.math('DIVIDE', sep.outputs['X'], -12.4), 0.5), uv.inputs[0])
    n.l(n.math('DIVIDE', sep.outputs['Y'], 24.8), uv.inputs[1])
    tc = img_node(n, BL + '/tex_asphalt.png'); n.l(uv.outputs[0], tc.inputs[0])
    th = img_node(n, BL + '/tex_asphalt_h.png', True); n.l(uv.outputs[0], th.inputs[0])
    big = n.noise(co, 0.02, 0, 0.5)
    var = n.ramp(big.outputs['Fac'], [(0.3, (0.72, 0.72, 0.74)), (0.7, (0.9, 0.9, 0.9))])
    c = n.mix(1.0, tc.outputs['Color'], var, 'MULTIPLY')
    s = n.bsdf(c, 0.82)
    n.l(n.bump(th.outputs['Color'], 0.35, 0.02), s.inputs['Normal'])
    n.done(s.outputs[0])
    return m


def concrete_mat(name='concrete', col=(0.55, 0.55, 0.53), scale=1.0):
    m = new_mat(name); n = N(m)
    co = n.coord('Object')
    a = n.noise(co, 1.2 * scale, 5, 0.6); b = n.noise(co, 14 * scale, 6, 0.7)
    c = n.ramp(a.outputs['Fac'], [(0.3, tuple(x * 0.82 for x in col)), (0.7, col)])
    c = n.mix(n.math('MULTIPLY', b.outputs['Fac'], 0.3), c, (0.3, 0.3, 0.3), 'MULTIPLY')
    st = n.ramp(n.noise(co, 0.6 * scale, 3).outputs['Fac'], [(0.55, (1, 1, 1)), (0.75, (0.6, 0.58, 0.55))])
    c = n.mix(1.0, c, st, 'MULTIPLY')
    s = n.bsdf(c, 0.85)
    n.l(n.bump(b.outputs['Fac'], 0.25, 0.01), s.inputs['Normal'])
    n.done(s.outputs[0])
    return m


def steel_mat(name, col, rough=0.35):
    return M.metal_worn(name, col, (0.7, 0.72, 0.75), rough)


def barrel_mat():
    m = new_mat('barrel'); n = N(m)
    co = n.coord('Object'); geo = n.n('ShaderNodeNewGeometry')
    nz = n.noise(co, 6, 8, 0.65)
    wear = n.math('ADD', geo.outputs['Pointiness'], n.math('MULTIPLY', nz.outputs['Fac'], 0.3))
    wm = n.ramp(n.noise(co, 3.5, 2, 0.6).outputs['Fac'], [(0.72, (0, 0, 0)), (0.76, (1, 1, 1))])
    dirt = n.ramp(n.noise(co, 1.5, 4).outputs['Fac'], [(0.45, (1, 1, 1)), (0.7, (0.55, 0.45, 0.42))])
    red = n.mix(1.0, (0.7, 0.03, 0.035), dirt, 'MULTIPLY')
    c = n.mix(wm, red, (0.7, 0.7, 0.72))
    s = n.bsdf(c, n.math('ADD', 0.28, n.math('MULTIPLY', wm, 0.1)), wm, Coat_Weight=0.4, Coat_Roughness=0.15)
    sc = n.noise(co, 80, 3, 0.5)
    n.l(n.bump(sc.outputs['Fac'], 0.06, 0.004), s.inputs['Normal'])
    n.done(s.outputs[0])
    return m


def window_mat():
    m = new_mat('city'); n = N(m)
    uv = n.n('ShaderNodeUVMap').outputs[0]
    sc_ = n.n('ShaderNodeVectorMath', operation='MULTIPLY'); sc_.inputs[1].default_value = (1 / 8, 1 / 12, 1)
    n.l(uv, sc_.inputs[0])
    t = img_node(n, BL + '/tex_facade.png', interp='Linear'); n.l(sc_.outputs[0], t.inputs[0])
    roof = n.attr('roof', 'GEOMETRY').outputs['Fac']
    win = n.math('MULTIPLY', t.outputs['Alpha'], n.math('SUBTRACT', 1.0, roof))
    wall = n.attr('bcol', 'GEOMETRY').outputs['Color']
    c = n.mix(win, wall, t.outputs['Color'])
    s = n.bsdf(c, n.math('SUBTRACT', 0.85, n.math('MULTIPLY', win, 0.65)))
    n.done(s.outputs[0])
    return m


def text_obj(name, body, size, mat, c=None, extrude=0.03, bevel=0.012, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body; cu.size = size; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = 2
    cu.align_x = align; cu.align_y = 'CENTER'
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); (c or bpy.context.scene.collection).objects.link(o)
    return o


# ---------------- static environment ----------------
def build_environment(info):
    env = coll('ENV')
    asp = asphalt_mat()
    conc = concrete_mat()
    concTop = concrete_mat('concTop', (0.62, 0.62, 0.6), 2.0)
    steel = steel_mat('steelBlue', (0.03, 0.16, 0.55), 0.3)
    steelD = steel_mat('steelDark', (0.015, 0.06, 0.2), 0.4)
    railm = M.plastic('rail', (0.75, 0.78, 0.82), 0.25, metal=1.0, scratch=0.03)
    yellow = M.metal_worn('hazard', (0.95, 0.65, 0.02), (0.3, 0.3, 0.3), 0.5)
    strip = M.emission('laneStrip', (0.45, 0.85, 1.0), 3.0)

    def box(name, mat, loc3, size3, bevel=0.0):
        # loc3/size3 in three.js convention (centre, w,h,d)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(size3[0], size3[2], size3[1]), verts=bm.verts)
        if bevel:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.5)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = bevel > 0
        return mesh_obj(name, me, env, B(*loc3))

    DECK_W, DECK_L, DECK_Z0 = 12.4, 470, -40
    zc = DECK_Z0 + DECK_L / 2
    deck = box('deck', asp, (0, -0.05, zc), (DECK_W, 0.1, DECK_L))
    deck.data.materials[0] = asp
    box('deckSlab', concrete_mat('slab', (0.42, 0.43, 0.45)), (0, -1.0, zc), (DECK_W + 0.8, 1.8, DECK_L))
    # barriers + rails + posts
    postme = None
    for s in (-1, 1):
        box(f'jersey{s}', conc, (s * (DECK_W / 2 - 0.15), 0.42, zc), (0.45, 0.84, DECK_L), bevel=0.06)
        for y in (1.25, 1.65):
            box(f'rail{s}{y}', railm, (s * (DECK_W / 2 - 0.15), y, zc), (0.09, 0.09, DECK_L), bevel=0.02)
        a = Acc()
        for i in range(int(DECK_L / 2.4)):
            zz = DECK_Z0 + i * 2.4
            p = B(s * (DECK_W / 2 - 0.15), 1.25, zz)
            a.box(steel, p, (0.1, 0.1, 0.85), bevel=0.015)
        mesh_obj(f'posts{s}', a.to_mesh(f'posts{s}'), env)
    # platforms (barrel decks) + lane walls
    PZ0, PL, PX, PW = 25.5, 440, 4.0, 4.0
    for s in (-1, 1):
        box(f'plat{s}', concTop, (s * PX, 0.475, PZ0 + PL / 2), (PW, 0.95, PL), bevel=0.03)
        box(f'platSide{s}', steel, (s * (PX - PW / 2 - 0.02), 0.47, PZ0 + PL / 2), (0.08, 0.96, PL))
        box(f'wall{s}', steel, (s * 2.12, 0.8, PZ0 + PL / 2), (0.3, 1.6, PL), bevel=0.04)
        box(f'wallTop{s}', strip, (s * 2.12, 1.62, PZ0 + PL / 2), (0.2, 0.06, PL))
        box(f'hz{s}', yellow, (s * PX, 1.0, PZ0 + 0.28), (PW, 0.16, 0.5), bevel=0.03)
        # hazard stripes on platform front face
        a = Acc(); blk = M.plastic('hzBlack', (0.02, 0.02, 0.02), 0.5)
        for i in range(8):
            x0 = s * PX - PW / 2 + 0.25 + i * 0.5
            a.box(blk if i % 2 else yellow, B(x0, 0.47, PZ0 - 0.01), (0.5, 0.04, 0.9))
        mesh_obj(f'hzs{s}', a.to_mesh(f'hzs{s}'), env)
    # barrel rails on platforms (like reference: blue steel cradles)
    a = Acc()
    for b in info['barrels']:
        for dx in (-1.2, 1.2):
            a.box(steelD, B(b['x'] + dx, 1.1, b['z']), (0.25, 0.3, 2.0), bevel=0.03)
    mesh_obj('cradles', a.to_mesh('cradles'), env)
    return env


def build_barrels(info):
    bc = coll('BARRELS')
    bm_ = barrel_mat()
    cap = M.metal_worn('barrelCap', (0.45, 0.02, 0.03), (0.7, 0.7, 0.7), 0.35)
    white = new_mat('numWhite'); n = N(white)
    s = n.bsdf((0.95, 0.95, 0.95), 0.4); em = n.n('ShaderNodeEmission'); em.inputs['Color'].default_value = (1, 1, 1, 1); em.inputs['Strength'].default_value = 0.6
    ad = n.n('ShaderNodeAddShader'); n.l(s.outputs[0], ad.inputs[0]); n.l(em.outputs[0], ad.inputs[1]); n.done(ad.outputs[0])
    shadow = M.plastic('numShadow', (0.05, 0.0, 0.0), 0.6)
    # barrel mesh: cylinder along X with ribs
    a = Acc()
    R, L = 1.25, 3.85
    a.cyl(bm_, (0, 0, 0), R, R, L, rot=(0, math.pi / 2, 0), seg=40, bevel=0.06)
    for x in (-1.05, 0.0, 1.05):
        a.torus(bm_, (x, 0, 0), R, 0.055, rot=(0, math.pi / 2, 0), seg=40, rseg=8)
    for x in (-L / 2, L / 2):
        a.torus(cap, (x, 0, 0), R - 0.05, 0.07, rot=(0, math.pi / 2, 0), seg=40, rseg=8)
    a.cyl(cap, (L / 2 + 0.01, 0.4, 0.5), 0.17, 0.17, 0.06, rot=(0, math.pi / 2, 0), seg=16)
    bme = a.to_mesh('barrelMesh')
    out = []
    phi = math.radians(30)
    for i, b in enumerate(info['barrels']):
        o = mesh_obj(f'barrel{i:02d}', bme, bc, B(b['x'], b['y'], b['z']))
        # number on the face toward camera
        pos = Vector(B(b['x'], b['y'], b['z'])) + Vector((0, -math.cos(phi), math.sin(phi))) * (R + 0.02)
        t = text_obj(f'num{i:02d}', '12', 1.75, white, bc, extrude=0.02, bevel=0.0)
        t.location = pos; t.rotation_euler = (math.pi / 2 - phi, 0, 0)
        sh = text_obj(f'nsh{i:02d}', '12', 1.75, shadow, bc, extrude=0.01, bevel=0.035)
        sh.location = pos - Vector((0, -math.cos(phi), math.sin(phi))) * 0.012 + Vector((0.05, 0, -0.05)); sh.rotation_euler = t.rotation_euler
        out.append(dict(obj=o, num=t, sh=sh))
    return out


def outline_green(o, c, thick=0.06):
    gm = bpy.data.materials.get('outlineGreen')
    if not gm:
        gm = M.new_mat('outlineGreen'); n = N(gm)
        geo = n.n('ShaderNodeNewGeometry'); em = n.n('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.3, 1.0, 0.1, 1); em.inputs['Strength'].default_value = 4.0
        tr = n.n('ShaderNodeBsdfTransparent'); ms = n.n('ShaderNodeMixShader')
        n.l(geo.outputs['Backfacing'], ms.inputs[0]); n.l(em.outputs[0], ms.inputs[1]); n.l(tr.outputs[0], ms.inputs[2]); n.done(ms.outputs[0])
    o.data.materials.append(gm)
    sol = o.modifiers.new('outline', 'SOLIDIFY'); sol.thickness = thick; sol.offset = 1; sol.use_flip_normals = True
    sol.material_offset = len(o.data.materials) - 1; sol.use_rim = False


def build_pickups(info, barrels):
    pc = coll('PICKUPS')
    olive = M.metal_worn('pkOlive', (0.2, 0.2, 0.22), (0.7, 0.7, 0.72), 0.35)
    gold = M.plastic('pkGold', (0.95, 0.68, 0.25), 0.22, metal=1.0, scratch=0.04)
    dark = M.metal_worn('pkDark', (0.04, 0.04, 0.045), (0.5, 0.5, 0.5), 0.35)
    picks = {(1, 2): 'launcher', (-1, 5): 'turret', (1, 7): 'launcher', (-1, 9): 'launcher'}
    res = {}
    for i, b in enumerate(info['barrels']):
        kind = picks.get((b['side'], b['row']))
        if not kind:
            continue
        a = Acc()
        if kind == 'launcher':
            a.cyl(olive, (0, 0, 0), 0.2, 0.2, 2.6, rot=(math.pi / 2, 0, 0), seg=20)
            a.cyl(gold, (0, 1.4, 0), 0.3, 0.2, 0.5, rot=(math.pi / 2, 0, 0), seg=20)
            a.cyl(dark, (0, -1.35, 0), 0.26, 0.2, 0.2, rot=(math.pi / 2, 0, 0), seg=20)
            a.box(dark, (0, 0.2, 0.3), (0.24, 0.8, 0.24), bevel=0.04)
            a.box(dark, (0, 0.1, -0.35), (0.18, 0.2, 0.5), bevel=0.04)
            a.box(gold, (0.0, 0.6, 0.0), (0.44, 0.08, 0.44), bevel=0.03)
            sc, yaw = 1.45, (-0.2 if b['row'] != 9 else -0.1)
        else:
            a.cyl(gold, (0, 0, 0.2), 0.7, 0.55, 0.5, seg=24, bevel=0.03)
            a.box(olive, (0, 0, 0.8), (1.0, 1.0, 0.7), bevel=0.08, segs=3)
            for dx in (-0.3, 0, 0.3):
                a.cyl(dark, (dx, 1.0, 0.9), 0.09, 0.09, 1.6, rot=(math.pi / 2, 0, 0), seg=12)
                a.cyl(gold, (dx, 1.8, 0.9), 0.12, 0.12, 0.12, rot=(math.pi / 2, 0, 0), seg=12)
            a.box(dark, (0, -0.3, 1.25), (0.6, 0.4, 0.25), bevel=0.04)
            sc, yaw = 1.45, 0.15
        me = a.to_mesh(f'pick{i}')
        o = mesh_obj(f'pick{i:02d}', me, pc)
        o.location = Vector(B(b['x'] + 0.4, b['y'] + 1.25 + 0.3, b['z'] + 0.1))
        o.rotation_euler = (0, 0, -yaw + math.pi * 0)
        o.scale = (sc,) * 3
        outline_green(o, pc, 0.07)
        res[i] = o
    return res


def build_city(seed=4242):
    cc = coll('CITY')
    rnd = random.Random(seed)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    colA = bm.faces.layers.float_color.new('bcol')
    roofA = bm.faces.layers.float.new('roof')
    pal = [(0.82, 0.85, 0.9), (0.62, 0.68, 0.78), (0.86, 0.8, 0.7), (0.5, 0.56, 0.66), (0.74, 0.76, 0.8), (0.78, 0.66, 0.58), (0.56, 0.68, 0.72), (0.9, 0.9, 0.88)]

    def add_box(cx, cy, w, d, z0, z1, col, wsx=4.2, wsz=3.6):
        r = bmesh.ops.create_cube(bm, size=1.0)
        vs = r['verts']
        bmesh.ops.scale(bm, vec=(w, d, z1 - z0), verts=vs)
        bmesh.ops.translate(bm, vec=(cx, cy, (z0 + z1) / 2), verts=vs)
        faces = set()
        for v in vs:
            faces.update(v.link_faces)
        off = rnd.random() * 10
        for f in faces:
            nrm = f.normal
            f[colA] = (*col, 1)
            f[roofA] = 1.0 if abs(nrm.z) > 0.5 else 0.0
            for lp in f.loops:
                co = lp.vert.co
                if abs(nrm.z) > 0.5:
                    lp[uvl].uv = (0.5, 0.5)
                elif abs(nrm.x) > 0.5:
                    lp[uvl].uv = (co.y / wsx + off, co.z / wsz)
                else:
                    lp[uvl].uv = (co.x / wsx + off, co.z / wsz)
    # buildings around the bridge (three coords: x lateral, z forward) -> B(-x, z)
    gx = -330
    while gx < 330:
        gz = -120
        while gz < 520:
            step = rnd.uniform(14, 22)
            if abs(gx) > 13 and rnd.random() > 0.08:
                w, d = rnd.uniform(7, 15), rnd.uniform(7, 15)
                near = abs(gx) < 70
                top = rnd.uniform(-62, -22) if near else rnd.uniform(-50, 8) + (rnd.uniform(10, 40) if rnd.random() < 0.08 else 0)
                c = pal[rnd.randrange(len(pal))]; k = rnd.uniform(0.85, 1.0)
                col = tuple(x * k for x in c)
                cx, cy = -(gx + rnd.uniform(-3, 3)), gz + rnd.uniform(-3, 3)
                add_box(cx, cy, w, d, -160, top, col)
                if rnd.random() < 0.5:   # setback tier
                    add_box(cx + rnd.uniform(-1, 1), cy + rnd.uniform(-1, 1), w * 0.7, d * 0.7, top, top + rnd.uniform(4, 12), col)
                    top2 = top
                for _ in range(rnd.randint(1, 3)):  # roof units
                    add_box(cx + rnd.uniform(-w / 3, w / 3), cy + rnd.uniform(-d / 3, d / 3), rnd.uniform(1.2, 3), rnd.uniform(1.2, 3), top, top + rnd.uniform(0.8, 2.2), (0.55, 0.57, 0.6), 50, 50)
            gz += step
        gx += rnd.uniform(14, 21)
    me = bpy.data.meshes.new('city'); bm.to_mesh(me); bm.free()
    me.materials.append(window_mat())
    o = mesh_obj('city', me, cc)
    # water tanks
    return cc


# ---------------- gates ----------------
def build_gates(state0):
    gc = coll('GATES')
    out = []
    for gi, g in enumerate(state0['gates']):
        label, neg = g[0], g[1]
        col = (1.0, 0.18, 0.15) if neg else (0.15, 0.55, 1.0)
        post = M.metal_worn(f'gpost{neg}', tuple(x * 0.5 for x in col), (0.8, 0.8, 0.85), 0.3) if not bpy.data.materials.get(f'gpost{neg}') else bpy.data.materials[f'gpost{neg}']
        neon = bpy.data.materials.get(f'gneon{neg}') or M.emission(f'gneon{neg}', (1.0, 0.55, 0.5) if neg else (0.55, 0.9, 1.0), 6.0)
        glass = bpy.data.materials.get(f'gglass{neg}')
        if not glass:
            glass = new_mat(f'gglass{neg}'); n = N(glass)
            co = n.coord('Object'); sep = n.n('ShaderNodeSeparateXYZ'); n.l(co, sep.inputs[0])
            scan = n.math('MULTIPLY', n.math('SINE', n.math('MULTIPLY', sep.outputs['Z'], 40.0)), 0.5)
            em = n.n('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1)
            n.l(n.math('ADD', 0.8, n.math('MULTIPLY', scan, 0.3)), em.inputs['Strength'])
            tr = n.n('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*[0.6 + 0.4 * x for x in col], 1)
            ms = n.n('ShaderNodeMixShader'); ms.inputs[0].default_value = 0.42
            n.l(tr.outputs[0], ms.inputs[1]); n.l(em.outputs[0], ms.inputs[2]); n.done(ms.outputs[0])
        white = bpy.data.materials.get('gtext') or M.emission('gtext', (1, 1, 1), 2.5)
        root = bpy.data.objects.new(f'gate{gi:02d}', None); gc.objects.link(root)
        a = Acc(); w, h = 1.9, 2.1
        for sx in (-1, 1):
            a.box(post, (sx * w / 2, 0, h / 2 + 0.05), (0.16, 0.16, h + 0.1), bevel=0.03)
            a.box(neon, (sx * w / 2, -0.09, h / 2 + 0.05), (0.05, 0.02, h - 0.1))
        a.box(post, (0, 0, h + 0.12), (w + 0.16, 0.16, 0.14), bevel=0.03)
        a.box(neon, (0, -0.09, h + 0.12), (w, 0.02, 0.05))
        a.box(post, (0, 0, 0.04), (w + 0.16, 0.2, 0.08), bevel=0.02)
        a.box(glass, (0, 0, h / 2 + 0.06), (w - 0.1, 0.03, h - 0.04), bevel=0.0)
        fr = mesh_obj(f'gateFrame{gi:02d}', a.to_mesh(f'gateFrame{gi:02d}'), gc); fr.parent = root
        t = text_obj(f'gateTxt{gi:02d}', label, 1.25, white, gc, extrude=0.03, bevel=0.0)
        t.parent = root; t.location = (0, -0.16, h / 2 + 0.05); t.rotation_euler = (math.pi / 2, 0, 0)
        dk = bpy.data.materials.get('gtextDark') or M.plastic('gtextDark', (0.01, 0.02, 0.06), 0.5)
        t2 = text_obj(f'gateTxtO{gi:02d}', label, 1.25, dk, gc, extrude=0.02, bevel=0.045)
        t2.parent = root; t2.location = (0, -0.1, h / 2 + 0.05); t2.rotation_euler = (math.pi / 2, 0, 0)
        out.append(dict(root=root, parts=[fr, t, t2]))
    return out


# ---------------- rockets ----------------
def build_rockets(n=40):
    rc = coll('ROCKETS')
    body = M.plastic('rkBody', (0.85, 0.85, 0.8), 0.35, metal=0.3)
    nose = M.plastic('rkNose', (0.8, 0.08, 0.05), 0.3)
    fin = M.metal_worn('rkFin', (0.15, 0.17, 0.08), (0.6, 0.6, 0.6), 0.4)
    flame = M.emission('rkFlame', (1.0, 0.55, 0.15), 18.0)
    a = Acc()
    a.cyl(body, (0, 0, 0), 0.13, 0.13, 0.8, rot=(math.pi / 2, 0, 0), seg=16)
    a.cyl(nose, (0, 0.55, 0), 0.13, 0.01, 0.32, rot=(-math.pi / 2, 0, 0), seg=16)
    for k in range(4):
        ang = k * math.pi / 2
        a.box(fin, (0.17 * math.cos(ang), -0.32, 0.17 * math.sin(ang)), (0.14 if k % 2 == 0 else 0.02, 0.22, 0.02 if k % 2 == 0 else 0.14))
    a.cyl(flame, (0, -0.68, 0), 0.11, 0.02, 0.6, rot=(math.pi / 2, 0, 0), seg=12)
    me = a.to_mesh('rocket')
    objs = []
    for i in range(n):
        o = mesh_obj(f'rocket{i:02d}', me, rc); o.hide_render = True; o.rotation_mode = 'QUATERNION'; o.scale = (1.5,) * 3
        objs.append(o)
    return objs
