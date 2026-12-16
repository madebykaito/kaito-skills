import bpy, math
import numpy as np
from chars import Acc, join_meshes, assign_materials, leg, soldier_materials, zombie_materials, TAU
import mats as M
from meta import meta_body


def mirror(p, s):
    return (p[0] * s, p[1], p[2])


# =============== SOLDIER ===============
def soldier_pose(mt, k, n=12, launcher=False):
    th = k / n * TAU
    segs = [((0, 0, 1.0), (0, 0.0, 1.3), 0.17, 0.18, 'blue'), ((0, 0, 1.3), (0, 0.02, 1.58), 0.19, 0.2, 'blue'),
            ((0, 0.04, 1.72), (0, 0.04, 1.86), 0.075, 0.07, 'skin')]
    blobs = [((0.11, 0.02, 1.56), 0.15, (1, 1, 1), 'blue'), ((-0.11, 0.02, 1.56), 0.15, (1, 1, 1), 'blue'),
             ((0, 0.05, 2.0), 0.13, (0.95, 1.0, 1.12), 'skin'), ((0, 0.13, 1.93), 0.07, (1.1, 1, 0.8), 'skin')]
    for s, ph in ((1, 0.0), (-1, math.pi)):
        sw = math.sin(th + ph) * 0.55
        bend = max(0.0, math.sin(th + ph + 1.3)) * 0.9 + 0.08
        hip = (s * 0.12, 0, 0.98)
        kn, an, to = leg(hip, sw, bend, 0.46, 0.45, 0.2)
        segs += [(hip, kn, 0.115, 0.085, 'blue'), (kn, an, 0.085, 0.065, 'blue'), (an, to, 0.075, 0.07, 'boot')]
        blobs += [((an[0], an[1] + 0.02, an[2] - 0.02), 0.085, (1, 1.2, 0.9), 'boot')]
    gz = 1.86 if launcher else 1.78
    shL, elL, haL = (0.25, 0.0, 1.7), (0.3, 0.3, 1.48), (-0.06, 0.62 if not launcher else 0.55, gz - 0.06)
    shR, elR, haR = (-0.25, 0.0, 1.7), (-0.36, 0.12, 1.48), (-0.2, 0.22, gz - 0.14)
    for sh, el, ha in ((shL, elL, haL), (shR, elR, haR)):
        segs += [(sh, el, 0.095, 0.075, 'blue'), (el, ha, 0.075, 0.055, 'blue')]
        blobs += [(ha, 0.065, (1, 1, 1), 'glove'), (sh, 0.11, (1, 1, 1), 'blue')]
    me, labels, lab = meta_body(f'sold{k}', segs, blobs, res=0.03)
    assign_materials(me, labels, lab, {'blue': mt['blue'], 'skin': mt['skin'], 'boot': mt['black'], 'glove': mt['black']})
    return me


def soldier_static(mt, launcher=False):
    a = Acc()
    a.box(mt['navy'], (0, 0.03, 1.47), (0.5, 0.4, 0.5), bevel=0.07, segs=3)       # vest
    for x in (-0.13, 0.0, 0.13):
        a.box(mt['navy'], (x, 0.25, 1.38), (0.1, 0.07, 0.16), bevel=0.02)
        a.box(mt['gold'], (x, 0.29, 1.43), (0.06, 0.012, 0.025), bevel=0.004)
    a.box(mt['black'], (0, 0.0, 1.2), (0.46, 0.38, 0.07), bevel=0.02)
    a.box(mt['gold'], (0, 0.2, 1.2), (0.08, 0.02, 0.06), bevel=0.008)
    a.box(mt['navy'], (0, -0.27, 1.52), (0.36, 0.2, 0.44), bevel=0.06, segs=3)    # backpack
    a.box(mt['black'], (0, -0.38, 1.62), (0.28, 0.06, 0.12), bevel=0.02)
    a.cyl(mt['black'], (0, -0.3, 1.78), 0.07, 0.07, 0.34, rot=(0, math.pi / 2, 0), seg=14)  # bedroll
    for s in (-1, 1):
        a.sphere(mt['navy'], (s * 0.28, 0.0, 1.76), 0.13, (1.15, 1.15, 0.75), zcut=-0.2)
        a.box(mt['navy'], (s * 0.17, 0.1, 0.7), (0.13, 0.06, 0.15), bevel=0.03)   # knee pads
    a.sphere(mt['helmet'], (0, 0.03, 2.06), 0.205, (1.0, 1.06, 0.9), zcut=-0.08)
    a.torus(mt['helmet'], (0, 0.03, 2.03), 0.195, 0.026, seg=28, rseg=6)
    a.box(mt['visor'], (0, 0.2, 2.02), (0.27, 0.05, 0.075), bevel=0.02)
    a.box(mt['black'], (0, 0.17, 1.92), (0.18, 0.06, 0.09), bevel=0.03)
    if not launcher:
        ax = -0.16; z = 1.78
        a.box(mt['gunmetal'], (ax, 0.42, z), (0.2, 0.62, 0.24), bevel=0.04, segs=3)
        a.box(mt['gold'], (ax - 0.12, 0.42, z + 0.02), (0.05, 0.4, 0.14), bevel=0.015)
        a.box(mt['gunmetal'], (ax, 0.40, z - 0.22), (0.15, 0.28, 0.2), bevel=0.03)
        a.cyl(mt['black'], (ax, 0.20, z - 0.1), 0.035, 0.035, 0.22, rot=(0.3, 0, 0), seg=10)
        a.cyl(mt['chrome'], (ax, 0.78, z + 0.02), 0.12, 0.12, 0.07, rot=(math.pi / 2, 0, 0), seg=20)
        for kk in range(6):
            ang = kk / 6 * TAU
            a.cyl(mt['chrome'], (ax + 0.075 * math.cos(ang), 1.03, z + 0.02 + 0.075 * math.sin(ang)), 0.027, 0.027, 0.5, rot=(math.pi / 2, 0, 0), seg=10)
        a.cyl(mt['gold'], (ax, 1.26, z + 0.02), 0.125, 0.125, 0.07, rot=(math.pi / 2, 0, 0), seg=20)
        a.cyl(mt['gold'], (ax, 0.95, z + 0.02), 0.11, 0.11, 0.04, rot=(math.pi / 2, 0, 0), seg=20)
    else:
        ax = -0.2; z = 1.86
        a.cyl(mt['olive'], (ax, 0.35, z), 0.14, 0.14, 1.55, rot=(math.pi / 2, 0, 0), seg=20)
        a.cyl(mt['gold'], (ax, 1.17, z), 0.21, 0.14, 0.32, rot=(math.pi / 2, 0, 0), seg=20)
        a.cyl(mt['gunmetal'], (ax, -0.45, z), 0.18, 0.14, 0.14, rot=(math.pi / 2, 0, 0), seg=20)
        a.box(mt['gunmetal'], (ax + 0.13, 0.42, z + 0.13), (0.08, 0.3, 0.1), bevel=0.02)
        a.box(mt['black'], (ax, 0.42, z - 0.2), (0.07, 0.1, 0.22), bevel=0.02)
        for yy in (0.75, 0.0):
            a.cyl(mt['gold'], (ax, yy, z), 0.15, 0.15, 0.05, rot=(math.pi / 2, 0, 0), seg=20)
    return a.to_mesh('sold_acc_' + ('L' if launcher else 'R'))


# =============== ZOMBIE ===============
def zombie_pose(mt, k, n=12, mode='walk'):
    th = k / n * TAU
    segs = [((0, 0, 0.93), (0, 0.07, 1.2), 0.16, 0.175, 'pants'), ((0, 0.07, 1.2), (0, 0.18, 1.45), 0.175, 0.2, 'shirt'),
            ((0, 0.26, 1.56), (0, 0.32, 1.66), 0.07, 0.065, 'skin')]
    blobs = [((0.11, 0.2, 1.47), 0.14, (1, 1, 1), 'shirt'), ((-0.11, 0.2, 1.47), 0.14, (1, 1, 1), 'shirt'),
             ((0.03, 0.38, 1.77), 0.125, (0.95, 1.0, 1.08), 'skin'), ((0.03, 0.47, 1.68), 0.075, (1, 1.0, 0.8), 'skin'),
             ((0.03, 0.45, 1.81), 0.06, (1.6, 0.8, 0.6), 'skin')]
    for s, ph in ((1, 0.0), (-1, math.pi)):
        if mode == 'walk':
            sw = math.sin(th + ph) * 0.6; bend = max(0.0, math.sin(th + ph + 1.3)) * 0.8 + 0.15
        else:
            sw = 0.45 * s + 0.25; bend = 0.9
        hip = (s * 0.12, 0, 0.9)
        kn, an, to = leg(hip, sw, bend, 0.43, 0.42, 0.19)
        if mode != 'walk':
            kn = (kn[0] + s * 0.12, kn[1], kn[2]); an = (an[0] + s * 0.2, an[1], an[2]); to = (to[0] + s * 0.2, to[1], to[2])
        segs += [(hip, kn, 0.11, 0.08, 'pants'), (kn, an, 0.08, 0.06, 'skin'), (an, to, 0.06, 0.05, 'skin')]
        if mode == 'walk':
            reach = math.sin(th + ph + math.pi) * 0.12
            sh = (s * 0.24, 0.2, 1.52); el = (s * 0.29, 0.5 + reach, 1.42 + 0.04 * s); ha = (s * 0.23, 0.84 + reach * 1.6, 1.38 + 0.05 * math.sin(th * 2 + s))
        else:
            sh = (s * 0.24, 0.2, 1.52); el = (s * 0.55, 0.25, 1.85); ha = (s * 0.7, 0.3, 2.2)
        fi = (ha[0], ha[1] + 0.12, ha[2] - 0.03)
        segs += [(sh, el, 0.085, 0.065, 'shirt' if s > 0 else 'skin'), (el, ha, 0.065, 0.05, 'skin'), (ha, fi, 0.05, 0.03, 'skin')]
        blobs += [(sh, 0.1, (1, 1, 1), 'shirt')]
    me, labels, lab = meta_body(f'zom{mode}{k}', segs, blobs, res=0.032, disp=0.02, disp_size=0.06)
    assign_materials(me, labels, lab, {'shirt': mt['cloth'], 'pants': mt['pants'], 'skin': mt['skin']})
    return me


def zombie_materials2():
    d = zombie_materials()
    d['pants'] = M.fabric('zom_pants', (0.06, 0.07, 0.09), (0.12, 0.1, 0.08), rough=0.85, scale=50, flash=True)
    return d


# =============== BOSS ===============
def boss_materials():
    return dict(flesh=M.boss_flesh('boss_flesh'), cloth=M.fabric('boss_cloth', (0.12, 0.08, 0.06), (0.2, 0.14, 0.1), rough=0.9, scale=20),
                bone=M.plastic('boss_bone', (0.82, 0.74, 0.58), 0.45), metal=M.metal_worn('boss_metal', (0.1, 0.09, 0.085), (0.5, 0.48, 0.45), 0.4),
                eye=M.emission('boss_eye', (1.0, 0.6, 0.1), 8.0))


def boss_pose(mt, k, n=12):
    th = k / n * TAU
    segs = [((0, 0, 3.35), (0, 0.3, 4.2), 0.88, 1.0, 'cloth'), ((0, 0.3, 4.2), (0, 0.55, 5.2), 1.0, 1.08, 'flesh'),
            ((0, 0.6, 5.5), (0, 1.0, 6.25), 0.6, 0.45, 'flesh')]
    blobs = [((0.62, 1.0, 5.35), 0.72, (1, 0.8, 0.9), 'flesh'), ((-0.62, 1.0, 5.35), 0.72, (1, 0.8, 0.9), 'flesh'),
             ((0.75, 0.3, 6.1), 0.68, (1, 1, 0.8), 'flesh'), ((-0.75, 0.3, 6.1), 0.68, (1, 1, 0.8), 'flesh'),
             ((0, 1.3, 6.5), 0.44, (1, 1.05, 1.0), 'flesh'), ((0, 1.62, 6.27), 0.34, (1.2, 1, 0.8), 'flesh'),
             ((0, 1.58, 6.72), 0.24, (2.0, 0.8, 0.6), 'flesh'),
             ((0, 0.55, 4.25), 0.95, (1.05, 1.0, 0.9), 'flesh')]
    for s, ph in ((1, 0.0), (-1, math.pi)):
        sw = math.sin(th + ph) * 0.42; bend = max(0.0, math.sin(th + ph + 1.3)) * 0.7 + 0.25
        hip = (s * 0.68, 0, 3.15)
        kn, an, to = leg(hip, sw, bend, 1.5, 1.45, 0.55)
        kn = (kn[0] + s * 0.18, kn[1], kn[2]); an = (an[0] + s * 0.25, an[1], an[2]); to = (to[0] + s * 0.3, to[1], to[2])
        segs += [(hip, kn, 0.66, 0.5, 'flesh'), (kn, an, 0.52, 0.38, 'flesh'), (an, to, 0.38, 0.32, 'flesh')]
        blobs += [((hip[0] + s * 0.05, hip[1] + 0.3, hip[2] - 0.55), 0.55, (1, 1.1, 1.2), 'cloth')]
        asw = -math.sin(th + ph) * 0.32
        sh = (s * 1.55, 0.6, 5.85); el = (s * 2.15, 0.85 + asw * 1.2, 4.35); wr = (s * 2.25, 1.2 + asw * 2.2, 2.95); fi = (s * 2.25, 1.45 + asw * 2.4, 2.4)
        segs += [(sh, el, 0.7, 0.55, 'flesh'), (el, wr, 0.6, 0.5, 'flesh')]
        blobs += [(sh, 0.82, (1, 1, 0.95), 'flesh'), (((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2 + 0.25, (sh[2] + el[2]) / 2), 0.55, (1, 1, 1.3), 'flesh'),
                  (((el[0] + wr[0]) / 2, (el[1] + wr[1]) / 2 + 0.1, (el[2] + wr[2]) / 2 + 0.2), 0.62, (1, 1, 1.25), 'flesh'),
                  (fi, 0.6, (1, 1.1, 0.95), 'flesh')]
    me, labels, lab = meta_body(f'boss{k}', segs, blobs, res=0.07, disp=0.12, disp_size=0.5)
    assign_materials(me, labels, lab, {'flesh': mt['flesh'], 'cloth': mt['cloth']})
    a = Acc()
    for (x, y, z, r, L, rx) in [(0, -0.2, 6.2, 0.2, 1.0, -2.3), (0.5, -0.3, 5.6, 0.18, 0.9, -2.2), (-0.5, -0.3, 5.6, 0.18, 0.9, -2.2), (0, -0.55, 5.0, 0.2, 0.95, -2.0), (0.4, -0.6, 4.4, 0.15, 0.7, -1.9), (-0.4, -0.6, 4.4, 0.15, 0.7, -1.9)]:
        a.cyl(mt['bone'], (x, y, z), r, 0.01, L, rot=(rx, 0, 0), seg=12)
    for s in (-1, 1):
        a.sphere(mt['eye'], (s * 0.17, 1.7, 6.58), 0.06)
        a.cyl(mt['bone'], (s * 0.25, 1.85, 6.12), 0.05, 0.005, 0.22, rot=(0, 0, 0), seg=8)   # tusks
    acc = a.to_mesh(f'boss_acc{k}')
    out = join_meshes(f'boss_pose{k:02d}', [me, acc])
    bpy.data.meshes.remove(me); bpy.data.meshes.remove(acc)
    return out
