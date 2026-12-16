import bpy, math
import numpy as np
from mathutils import Vector

K_CHAIN = 0.70   # visible radius / influence radius for chained balls
K_ONE = 0.574    # for isolated ellipsoids


def meta_body(name, segs, blobs=(), res=0.035, disp=0.0, disp_size=0.3, smooth=0):
    """segs: (p0, p1, r0, r1, label); blobs: (p, r, (sx,sy,sz), label). Returns mesh, labels, per-face label idx."""
    mb = bpy.data.metaballs.new(name + '_mb'); mb.resolution = res; mb.render_resolution = res; mb.threshold = 0.6
    ob = bpy.data.objects.new(name + '_mb', mb); bpy.context.scene.collection.objects.link(ob)
    centers = []
    for p0, p1, r0, r1, lab in segs:
        p0 = np.array(p0, float); p1 = np.array(p1, float)
        L = np.linalg.norm(p1 - p0)
        n = max(2, int(math.ceil(L / (0.3 * min(r0, r1) / K_CHAIN))) + 1)
        for i in range(n):
            u = i / (n - 1)
            r = (r0 + (r1 - r0) * u) / K_CHAIN
            e = mb.elements.new(); e.co = tuple(p0 + (p1 - p0) * u); e.radius = r; e.stiffness = 2.0
            centers.append((p0 + (p1 - p0) * u, r * K_CHAIN, lab))
    for p, r, s, lab in blobs:
        e = mb.elements.new(type='ELLIPSOID'); e.co = p; e.radius = r / K_ONE; e.stiffness = 2.0
        e.size_x, e.size_y, e.size_z = s
        centers.append((np.array(p, float), r * max(s), lab))
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
    if disp > 0 or smooth:
        o2 = bpy.data.objects.new(name + '_tmp', me); bpy.context.scene.collection.objects.link(o2)
        if disp > 0:
            tx = bpy.data.textures.new(name + '_tx', 'CLOUDS'); tx.noise_scale = disp_size; tx.noise_depth = 3
            d = o2.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = disp; d.mid_level = 0.5; d.texture_coords = 'LOCAL'
        if smooth:
            s = o2.modifiers.new('s', 'CORRECTIVE_SMOOTH'); s.iterations = smooth; s.smooth_type = 'LENGTH_WEIGHTED'; s.use_only_smooth = True
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(o2.evaluated_get(dg))
        bpy.data.objects.remove(o2); bpy.data.meshes.remove(me); me = me2
    # labels
    n = len(me.polygons)
    cen = np.zeros(n * 3); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
    labels = []
    best = np.full(n, 1e9); lab = np.zeros(n, dtype=int)
    for c, r, lb in centers:
        if lb not in labels:
            labels.append(lb)
        d = np.linalg.norm(cen - c, axis=1) - r
        m = d < best; best[m] = d[m]; lab[m] = labels.index(lb)
    for p in me.polygons:
        p.use_smooth = True
    return me, labels, lab
