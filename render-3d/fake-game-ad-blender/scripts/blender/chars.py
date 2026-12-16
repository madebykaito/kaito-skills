import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
import mats as M

TAU = math.tau


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def bake(ob):
    """Evaluate modifiers -> new plain mesh datablock."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    return me


def skin_mesh(name, J, E, Rad, root, sub=2, disp=0.0, disp_scale=0.4, seed=0, branch=0.6):
    names = list(J)
    idx = {k: i for i, k in enumerate(names)}
    me = bpy.data.meshes.new(name + '_skel')
    me.from_pydata([tuple(J[k]) for k in names], [(idx[a], idx[b]) for a, b, _ in E], [])
    ob = link(bpy.data.objects.new(name + '_skel', me))
    sk = ob.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = True; sk.branch_smoothing = branch
    for i, k in enumerate(names):
        me.skin_vertices[0].data[i].radius = Rad[k]
    me.skin_vertices[0].data[idx[root]].use_root = True
    if disp > 0:
        s0 = ob.modifiers.new('s0', 'SUBSURF'); s0.levels = s0.render_levels = 1
        tx = bpy.data.textures.new(name + '_tx', 'CLOUDS'); tx.noise_scale = disp_scale; tx.noise_depth = 2
        d = ob.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = disp; d.mid_level = 0.5
        d.texture_coords = 'OBJECT' if False else 'LOCAL'
        s = ob.modifiers.new('sub', 'SUBSURF'); s.levels = s.render_levels = sub - 1
    else:
        s = ob.modifiers.new('sub', 'SUBSURF'); s.levels = s.render_levels = sub
    out = bake(ob)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    # label faces by nearest skeleton segment
    seg = [(np.array(J[a]), np.array(J[b]), lab) for a, b, lab in E]
    n = len(out.polygons)
    cen = np.zeros(n * 3); out.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
    best = np.full(n, 1e9); lab = np.zeros(n, dtype=int)
    labels = []
    for si, (a, b, lb) in enumerate(seg):
        ab = b - a; L = max(ab @ ab, 1e-9)
        u = np.clip(((cen - a) @ ab) / L, 0, 1)
        p = a + u[:, None] * ab
        d = np.linalg.norm(cen - p, axis=1)
        if lb not in labels:
            labels.append(lb)
        m = d < best; best[m] = d[m]; lab[m] = labels.index(lb)
    return out, labels, lab


def assign_materials(me, labels, lab, matmap):
    slots = []
    for lb in labels:
        mt = matmap[lb]
        if mt.name not in [m.name for m in me.materials]:
            me.materials.append(mt)
        slots.append([m.name for m in me.materials].index(mt.name))
    mi = np.array([slots[x] for x in lab], dtype=np.int32)
    me.polygons.foreach_set('material_index', mi)


# ------------- primitive accessory builder (bmesh) -------------
class Acc:
    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, mat):
        if mat.name not in [m.name for m in self.mats]:
            self.mats.append(mat)
        return [m.name for m in self.mats].index(mat.name)

    def _tag(self, geom_verts, mi, mat_world):
        bmesh.ops.transform(self.bm, matrix=mat_world, verts=geom_verts)
        faces = set()
        for v in geom_verts:
            faces.update(v.link_faces)
        for f in faces:
            f.material_index = mi
            f.smooth = True

    def box(self, mat, loc, size, rot=(0, 0, 0), bevel=0.02, segs=2):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
        if bevel > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel, segments=segs, affect='EDGES', profile=0.5)
        self._merge(tmp, mat, loc, rot)

    def cyl(self, mat, loc, r1, r2, depth, rot=(0, 0, 0), seg=16, bevel=0.0):
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
        if bevel > 0:
            edges = [e for e in tmp.edges if not e.is_manifold or abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
            bmesh.ops.bevel(tmp, geom=edges, offset=bevel, segments=2, affect='EDGES', profile=0.5)
        self._merge(tmp, mat, loc, rot)

    def sphere(self, mat, loc, r, scale=(1, 1, 1), rot=(0, 0, 0), seg=24, rings=12, zcut=None):
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=seg, v_segments=rings, radius=r)
        if zcut is not None:
            dele = [v for v in tmp.verts if v.co.z < zcut * r - 1e-6]
            bmesh.ops.delete(tmp, geom=dele, context='VERTS')
        bmesh.ops.scale(tmp, vec=scale, verts=tmp.verts)
        self._merge(tmp, mat, loc, rot)

    def torus(self, mat, loc, R, r, rot=(0, 0, 0), seg=24, rseg=8):
        tmp = bmesh.new()
        for i in range(seg):
            a = i / seg * TAU
            ring = []
            for j in range(rseg):
                b = j / rseg * TAU
                ring.append(tmp.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
            if i:
                for j in range(rseg):
                    tmp.faces.new((prev[j], prev[(j + 1) % rseg], ring[(j + 1) % rseg], ring[j]))
            else:
                first = ring
            prev = ring
        for j in range(rseg):
            tmp.faces.new((prev[j], prev[(j + 1) % rseg], first[(j + 1) % rseg], first[j]))
        self._merge(tmp, mat, loc, rot)

    def _merge(self, tmp, mat, loc, rot):
        mi = self._mi(mat)
        me = bpy.data.meshes.new('tmp'); tmp.to_mesh(me); tmp.free()
        mw = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
        me.transform(mw)
        for p in me.polygons:
            p.material_index = mi; p.use_smooth = True
        n0 = len(self.bm.verts)
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def to_mesh(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        for m in self.mats:
            me.materials.append(m)
        return me


def join_meshes(name, parts):
    """parts: list of mesh datablocks -> one mesh (materials merged)."""
    bm = bmesh.new(); mats = []
    for me in parts:
        remap = []
        for m in me.materials:
            if m.name not in [x.name for x in mats]:
                mats.append(m)
            remap.append([x.name for x in mats].index(m.name))
        t = me.copy()
        mi = np.zeros(len(t.polygons), dtype=np.int32); t.polygons.foreach_get('material_index', mi)
        if remap:
            mi = np.array(remap, dtype=np.int32)[mi]
        t.polygons.foreach_set('material_index', mi)
        bm.from_mesh(t); bpy.data.meshes.remove(t)
    out = bpy.data.meshes.new(name); bm.to_mesh(out); bm.free()
    for m in mats:
        out.materials.append(m)
    for p in out.polygons:
        p.use_smooth = True
    return out


# ------------- leg FK -------------
def leg(hip, swing, bend, L1, L2, foot=0.24):
    hx, hy, hz = hip
    a = swing
    knee = (hx, hy + L1 * math.sin(a), hz - L1 * math.cos(a))
    b = a - bend
    ankle = (hx, knee[1] + L2 * math.sin(b), knee[2] - L2 * math.cos(b))
    toe = (hx, ankle[1] + foot, ankle[2] - 0.04)
    return knee, ankle, toe


# =============== SOLDIER ===============
def soldier_materials():
    return dict(
        blue=M.fabric('sold_blue', (0.03, 0.17, 0.95), (0.06, 0.26, 1.0), scale=55),
        navy=M.fabric('sold_navy', (0.015, 0.04, 0.16), (0.025, 0.06, 0.22), rough=0.6, scale=40),
        skin=M.plastic('sold_skin', (0.62, 0.40, 0.28), 0.5),
        black=M.plastic('sold_black', (0.015, 0.015, 0.018), 0.45, scratch=0.05),
        helmet=M.metal_worn('sold_helmet', (0.02, 0.05, 0.16), (0.3, 0.33, 0.38), 0.3),
        gunmetal=M.metal_worn('gun_metal', (0.05, 0.05, 0.055), (0.55, 0.55, 0.58), 0.32),
        gold=M.plastic('gun_gold', (0.95, 0.66, 0.25), 0.22, metal=1.0, scratch=0.04),
        chrome=M.plastic('gun_chrome', (0.85, 0.86, 0.88), 0.16, metal=1.0, scratch=0.03),
        olive=M.metal_worn('gun_olive', (0.16, 0.19, 0.07), (0.6, 0.58, 0.5), 0.4),
        visor=M.plastic('sold_visor', (0.02, 0.02, 0.02), 0.08, metal=0.6),
    )


def soldier_static(mt, launcher=False):
    a = Acc()
    # vest
    a.box(mt['navy'], (0, 0.03, 1.5), (0.5, 0.36, 0.5), bevel=0.06, segs=3)
    for x in (-0.12, 0.0, 0.12):
        a.box(mt['navy'], (x, 0.22, 1.42), (0.1, 0.07, 0.16), bevel=0.02)  # mag pouches
    a.box(mt['black'], (0, 0.0, 1.22), (0.52, 0.34, 0.07), bevel=0.02)   # belt
    a.box(mt['gold'], (0, 0.18, 1.22), (0.08, 0.02, 0.06), bevel=0.008)   # buckle
    a.box(mt['navy'], (0, -0.24, 1.55), (0.38, 0.18, 0.46), bevel=0.06, segs=3)  # backpack
    a.box(mt['black'], (0, -0.34, 1.66), (0.3, 0.06, 0.14), bevel=0.02)
    for s in (-1, 1):
        a.sphere(mt['navy'], (s * 0.3, 0.0, 1.76), 0.14, (1.1, 1.1, 0.8))  # shoulder pads
        a.box(mt['navy'], (s * 0.19, 0.14, 0.62), (0.12, 0.05, 0.14), bevel=0.02)  # knee pads (approx)
    # helmet + face
    a.sphere(mt['helmet'], (0, 0.03, 2.07), 0.2, (1.0, 1.06, 0.92), zcut=-0.05)
    a.torus(mt['helmet'], (0, 0.03, 2.05), 0.19, 0.025, seg=28, rseg=6)
    a.box(mt['visor'], (0, 0.19, 2.03), (0.26, 0.05, 0.07), bevel=0.02)
    a.box(mt['black'], (0, 0.17, 1.94), (0.17, 0.06, 0.08), bevel=0.025)  # mask
    if not launcher:
        # minigun held at shoulder height, muzzle at (−0.16, 1.3, 1.85)
        ax = -0.16; z = 1.78
        a.box(mt['gunmetal'], (ax, 0.42, z), (0.2, 0.62, 0.24), bevel=0.04, segs=3)
        a.box(mt['gold'], (ax - 0.12, 0.42, z + 0.02), (0.05, 0.4, 0.14), bevel=0.015)
        a.box(mt['gunmetal'], (ax, 0.40, z - 0.22), (0.14, 0.26, 0.2), bevel=0.03)  # ammo box
        a.cyl(mt['black'], (ax, 0.20, z - 0.1), 0.035, 0.035, 0.22, rot=(0.3, 0, 0), seg=10)  # grip
        a.cyl(mt['chrome'], (ax, 0.78, z + 0.02), 0.11, 0.11, 0.06, rot=(math.pi / 2, 0, 0), seg=20)
        for k in range(6):
            ang = k / 6 * TAU
            a.cyl(mt['chrome'], (ax + 0.07 * math.cos(ang), 1.03, z + 0.02 + 0.07 * math.sin(ang)), 0.024, 0.024, 0.5, rot=(math.pi / 2, 0, 0), seg=10)
        a.cyl(mt['gold'], (ax, 1.25, z + 0.02), 0.115, 0.115, 0.06, rot=(math.pi / 2, 0, 0), seg=20)
        a.cyl(mt['gunmetal'], (ax, 1.03, z + 0.02), 0.03, 0.03, 0.52, rot=(math.pi / 2, 0, 0), seg=10)
    else:
        ax = -0.2; z = 1.86
        a.cyl(mt['olive'], (ax, 0.35, z), 0.13, 0.13, 1.55, rot=(math.pi / 2, 0, 0), seg=20)
        a.cyl(mt['gold'], (ax, 1.17, z), 0.2, 0.13, 0.3, rot=(math.pi / 2, 0, 0), seg=20)
        a.cyl(mt['gunmetal'], (ax, -0.45, z), 0.17, 0.13, 0.12, rot=(math.pi / 2, 0, 0), seg=20)
        a.box(mt['gunmetal'], (ax + 0.12, 0.42, z + 0.12), (0.08, 0.3, 0.1), bevel=0.02)  # sight
        a.box(mt['black'], (ax, 0.42, z - 0.2), (0.07, 0.1, 0.22), bevel=0.02)
        a.cyl(mt['gold'], (ax, 0.75, z), 0.14, 0.14, 0.05, rot=(math.pi / 2, 0, 0), seg=20)
        a.cyl(mt['gold'], (ax, 0.0, z), 0.14, 0.14, 0.05, rot=(math.pi / 2, 0, 0), seg=20)
    return a.to_mesh('sold_acc_' + ('L' if launcher else 'R'))


def soldier_pose(mt, k, n=12, launcher=False):
    th = k / n * TAU
    J = {}; Rd = {}
    J['pelvis'] = (0, 0, 1.08); J['spine'] = (0, 0.0, 1.32); J['chest'] = (0, 0.02, 1.6); J['neck'] = (0, 0.04, 1.86); J['head'] = (0, 0.05, 2.02); J['headtop'] = (0, 0.05, 2.12)
    Rd.update(pelvis=(0.2, 0.15), spine=(0.19, 0.14), chest=(0.23, 0.15), neck=(0.07, 0.07), head=(0.12, 0.13), headtop=(0.08, 0.08))
    E = [('pelvis', 'spine', 'blue'), ('spine', 'chest', 'blue'), ('chest', 'neck', 'skin'), ('neck', 'head', 'skin'), ('head', 'headtop', 'skin')]
    for s, nm, ph in ((1, 'L', 0.0), (-1, 'R', math.pi)):
        sw = math.sin(th + ph) * 0.55
        bend = max(0.0, math.sin(th + ph + 1.3)) * 0.9 + 0.08
        hip = (s * 0.14, 0, 1.0)
        kn, an, to = leg(hip, sw, bend, 0.47, 0.47)
        J['hip' + nm] = hip; J['knee' + nm] = kn; J['ank' + nm] = an; J['toe' + nm] = to
        Rd['hip' + nm] = (0.12, 0.12); Rd['knee' + nm] = (0.085, 0.09); Rd['ank' + nm] = (0.07, 0.08); Rd['toe' + nm] = (0.06, 0.05)
        E += [('pelvis', 'hip' + nm, 'blue'), ('hip' + nm, 'knee' + nm, 'blue'), ('knee' + nm, 'ank' + nm, 'blue'), ('ank' + nm, 'toe' + nm, 'boot')]
    # arms holding the gun
    gz = 1.86 if launcher else 1.78
    J['shL'] = (0.27, 0.0, 1.74); J['elL'] = (0.28, 0.32, 1.5); J['haL'] = (-0.06, 0.62 if not launcher else 0.55, gz - 0.06)
    J['shR'] = (-0.27, 0.0, 1.74); J['elR'] = (-0.36, 0.12, 1.5); J['haR'] = (-0.2, 0.22, gz - 0.14)
    for nm in 'LR':
        Rd['sh' + nm] = (0.09, 0.09); Rd['el' + nm] = (0.07, 0.07); Rd['ha' + nm] = (0.06, 0.06)
        E += [('chest', 'sh' + nm, 'blue'), ('sh' + nm, 'el' + nm, 'blue'), ('el' + nm, 'ha' + nm, 'glove')]
    me, labels, lab = skin_mesh(f'sold{k}', J, E, Rd, 'pelvis', sub=2)
    assign_materials(me, labels, lab, {'blue': mt['blue'], 'skin': mt['skin'], 'boot': mt['black'], 'glove': mt['black']})
    return me


# =============== ZOMBIE ===============
def zombie_materials():
    return dict(skin=M.zombie_skin('zom_skin'), cloth=M.zombie_cloth('zom_cloth'))


def zombie_pose(mt, k, n=12, mode='walk'):
    th = k / n * TAU
    J = {}; Rd = {}
    J['pelvis'] = (0, 0, 0.98); J['spine'] = (0, 0.08, 1.24); J['chest'] = (0, 0.2, 1.48); J['neck'] = (0, 0.3, 1.64); J['head'] = (0.03, 0.36, 1.78); J['jaw'] = (0.03, 0.46, 1.7)
    Rd.update(pelvis=(0.18, 0.14), spine=(0.17, 0.13), chest=(0.21, 0.15), neck=(0.07, 0.07), head=(0.12, 0.13), jaw=(0.08, 0.07))
    E = [('pelvis', 'spine', 'shirt'), ('spine', 'chest', 'shirt'), ('chest', 'neck', 'skin'), ('neck', 'head', 'skin'), ('head', 'jaw', 'skin')]
    for s, nm, ph in ((1, 'L', 0.0), (-1, 'R', math.pi)):
        if mode == 'walk':
            sw = math.sin(th + ph) * 0.6; bend = max(0.0, math.sin(th + ph + 1.3)) * 0.8 + 0.15
        else:
            sw = 0.5 * s + 0.3; bend = 0.9
        hip = (s * 0.13, 0, 0.92)
        kn, an, to = leg(hip, sw, bend, 0.44, 0.44, 0.2)
        if mode != 'walk':
            kn = (kn[0] + s * 0.12, kn[1], kn[2]); an = (an[0] + s * 0.2, an[1], an[2]); to = (to[0] + s * 0.2, to[1], to[2])
        J['hip' + nm] = hip; J['knee' + nm] = kn; J['ank' + nm] = an; J['toe' + nm] = to
        Rd['hip' + nm] = (0.11, 0.11); Rd['knee' + nm] = (0.075, 0.08); Rd['ank' + nm] = (0.06, 0.06); Rd['toe' + nm] = (0.055, 0.045)
        E += [('pelvis', 'hip' + nm, 'pants'), ('hip' + nm, 'knee' + nm, 'pants'), ('knee' + nm, 'ank' + nm, 'skin'), ('ank' + nm, 'toe' + nm, 'skin')]
        # arms reaching forward
        if mode == 'walk':
            reach = math.sin(th + ph + math.pi) * 0.12
            sh = (s * 0.25, 0.2, 1.54); el = (s * 0.3, 0.5 + reach, 1.42 + 0.04 * s); ha = (s * 0.24, 0.84 + reach * 1.6, 1.38 + 0.05 * math.sin(th * 2 + s))
        else:
            sh = (s * 0.25, 0.2, 1.54); el = (s * 0.55, 0.25, 1.85); ha = (s * 0.7, 0.3, 2.2)
        J['sh' + nm] = sh; J['el' + nm] = el; J['ha' + nm] = ha; J['fi' + nm] = (ha[0], ha[1] + 0.12, ha[2] - 0.03)
        Rd['sh' + nm] = (0.08, 0.08); Rd['el' + nm] = (0.06, 0.06); Rd['ha' + nm] = (0.055, 0.04); Rd['fi' + nm] = (0.04, 0.025)
        E += [('chest', 'sh' + nm, 'shirt'), ('sh' + nm, 'el' + nm, 'skin'), ('el' + nm, 'ha' + nm, 'skin'), ('ha' + nm, 'fi' + nm, 'skin')]
    me, labels, lab = skin_mesh(f'zom{mode}{k}', J, E, Rd, 'pelvis', sub=2, disp=0.03, disp_scale=0.08)
    assign_materials(me, labels, lab, {'shirt': mt['cloth'], 'pants': mt['cloth'], 'skin': mt['skin']})
    return me


# =============== BOSS ===============
def boss_materials():
    return dict(flesh=M.boss_flesh('boss_flesh'), cloth=M.zombie_cloth('boss_cloth'),
                bone=M.plastic('boss_bone', (0.82, 0.76, 0.62), 0.45), metal=M.metal_worn('boss_metal', (0.12, 0.11, 0.1), (0.5, 0.48, 0.45), 0.4))


def boss_pose(mt, k, n=12, dead=False):
    th = k / n * TAU
    S = 1.0
    J = {}; Rd = {}
    J['pelvis'] = (0, 0, 3.5); J['belly'] = (0, 0.25, 4.3); J['chest'] = (0, 0.6, 5.3); J['upper'] = (0, 0.8, 6.0); J['neck'] = (0, 1.2, 6.35); J['head'] = (0, 1.55, 6.55); J['jaw'] = (0, 1.85, 6.3)
    Rd.update(pelvis=(1.0, 0.8), belly=(1.15, 0.95), chest=(1.35, 1.0), upper=(1.2, 0.9), neck=(0.5, 0.5), head=(0.48, 0.5), jaw=(0.36, 0.3))
    E = [('pelvis', 'belly', 'flesh'), ('belly', 'chest', 'flesh'), ('chest', 'upper', 'flesh'), ('upper', 'neck', 'flesh'), ('neck', 'head', 'flesh'), ('head', 'jaw', 'flesh')]
    for s, nm, ph in ((1, 'L', 0.0), (-1, 'R', math.pi)):
        sw = math.sin(th + ph) * 0.45; bend = max(0.0, math.sin(th + ph + 1.3)) * 0.7 + 0.25
        hip = (s * 0.7, 0, 3.3)
        kn, an, to = leg(hip, sw, bend, 1.6, 1.6, 0.6)
        kn = (kn[0] + s * 0.15, kn[1], kn[2]); an = (an[0] + s * 0.2, an[1], an[2]); to = (to[0] + s * 0.25, to[1], to[2])
        J['hip' + nm] = hip; J['knee' + nm] = kn; J['ank' + nm] = an; J['toe' + nm] = to
        Rd['hip' + nm] = (0.62, 0.62); Rd['knee' + nm] = (0.48, 0.5); Rd['ank' + nm] = (0.36, 0.38); Rd['toe' + nm] = (0.34, 0.24)
        E += [('pelvis', 'hip' + nm, 'cloth'), ('hip' + nm, 'knee' + nm, 'flesh'), ('knee' + nm, 'ank' + nm, 'flesh'), ('ank' + nm, 'toe' + nm, 'flesh')]
        asw = -math.sin(th + ph) * 0.35
        sh = (s * 1.65, 0.7, 5.85); el = (s * 2.35, 0.9 + asw * 1.2, 4.35); ha = (s * 2.3, 1.3 + asw * 2.2, 2.75); fi = (s * 2.25, 1.6 + asw * 2.4, 2.25)
        J['sh' + nm] = sh; J['el' + nm] = el; J['ha' + nm] = ha; J['fi' + nm] = fi
        Rd['sh' + nm] = (0.95, 0.9); Rd['el' + nm] = (0.62, 0.62); Rd['ha' + nm] = (0.62, 0.6); Rd['fi' + nm] = (0.55, 0.5)
        E += [('upper', 'sh' + nm, 'flesh'), ('sh' + nm, 'el' + nm, 'flesh'), ('el' + nm, 'ha' + nm, 'flesh'), ('ha' + nm, 'fi' + nm, 'flesh')]
    me, labels, lab = skin_mesh(f'boss{k}', J, E, Rd, 'pelvis', sub=3, disp=0.35, disp_scale=0.55, branch=0.4)
    assign_materials(me, labels, lab, {'flesh': mt['flesh'], 'cloth': mt['cloth']})
    # spikes on back + shoulder plates
    a = Acc()
    for i, (x, y, z, r, L) in enumerate([(0, 0.0, 6.3, 0.22, 1.1), (0.45, 0.05, 5.6, 0.2, 0.9), (-0.45, 0.05, 5.6, 0.2, 0.9), (0, -0.1, 5.0, 0.2, 0.95), (0.4, -0.2, 4.4, 0.16, 0.7), (-0.4, -0.2, 4.4, 0.16, 0.7)]):
        a.cyl(mt['bone'], (x, y - 0.55, z + 0.25), r, 0.01, L, rot=(-2.2, 0, 0.0), seg=12)
    for s in (-1, 1):
        sh = J['shL' if s == 1 else 'shR']
        a.sphere(mt['metal'], (sh[0] + s * 0.05, sh[1] - 0.05, sh[2] + 0.45), 0.85, (1.0, 1.0, 0.55), zcut=-0.1)
        for j in range(3):
            a.cyl(mt['bone'], (sh[0] + s * (0.35 - j * 0.3), sh[1] - 0.1, sh[2] + 0.95), 0.12, 0.01, 0.6, rot=(-0.3, s * 0.4, 0), seg=10)
        ha = J['haL' if s == 1 else 'haR']
        a.torus(mt['metal'], (ha[0], ha[1], ha[2] + 0.75), 0.6, 0.12, rot=(0, 0, 0), seg=24, rseg=8)  # wrist cuffs
    a.box(mt['metal'], (0, 0.9, 3.35), (2.2, 1.6, 0.3), bevel=0.08)  # belt
    teeth = Acc()
    jaw = J['jaw']
    for i in range(7):
        x = (i - 3) * 0.1
        a.cyl(mt['bone'], (jaw[0] + x, jaw[1] + 0.27, jaw[2] + 0.18), 0.04, 0.005, 0.18, rot=(0, 0, 0), seg=6)
    acc = a.to_mesh(f'boss_acc{k}')
    out = join_meshes(f'boss_pose{k:02d}', [me, acc])
    bpy.data.meshes.remove(me); bpy.data.meshes.remove(acc)
    return out
