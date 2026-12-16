"""scene.py: "The Machine That Carried Its Own Bridge" (the British Mark I tank, 1915-1916).

15 shots, one per beat of script.md. bkit has no tank, so this file builds one from bkit helpers:
  - the track loop: a rhomboid side outline (corners rounded), track plates as small boxes that move round it
  - hull, driver's cab, sponsons, steering tail and rivets: extrude_poly / box / cyl / strut
  - Little Willie: a long low track loop, a box hull and a dummy turret
  - the test trench: ground boxes with a gap, plank walls, a sandbag parapet; barbed wire posts and strands
The tank rests on the ground with a small solver: for each position along the course it tries pitch angles and keeps
the one with the lowest centre of mass that stays above the ground, so it tips over the parapet like a heavy box.
"""
import math
from bisect import bisect_right

import numpy as np
import bpy
from mathutils import Vector

import bkit as K

Shot = K.Shot

# side outline of the track loop (y forward, z up, metres): long flat run on the ground, the nose raised high
MK1_CORNERS = [(-2.9, 0.0), (2.1, 0.0), (4.1, 0.8), (4.9, 1.45), (4.85, 1.85), (4.4, 2.25), (3.5, 2.45),
               (-3.3, 2.45), (-4.2, 2.1), (-4.7, 1.35), (-4.3, 0.6)]
LW_CORNERS = [(-2.7, 0.0), (2.2, 0.0), (2.9, 0.35), (3.0, 0.8), (2.7, 1.15), (-2.6, 1.15), (-2.95, 0.8), (-2.95, 0.35)]
TRACK_X, TRACK_W = 1.30, 0.52      # Mark I track centre (each side) and width
LW_TX, LW_TW = 1.05, 0.50          # Little Willie
TW, TD, PH = 2.4, 2.25, 1.2        # trench width (8 ft = 2.4 m), trench depth, parapet height (4 ft = 1.2 m)
MK1_COM = (0.2, 1.0)
LW_COM = (0.0, 0.9)
CAM_HOME = (9.0, -24.0, 11.0)      # first and last shot share this viewpoint (high, behind and to the right of the tank)


# ---------------------------------------------------------------- pure geometry (no Blender needed)
def chaikin(pts, n=2, step=0.4):
    """round the corners of a closed outline: split long edges first, so only the last ~0.2 m before a corner curves"""
    dense = []
    m = len(pts)
    for i in range(m):
        (ay, az), (by, bz) = pts[i], pts[(i + 1) % m]
        k = max(1, int(math.hypot(by - ay, bz - az) / step))
        dense += [(ay + (by - ay) * j / k, az + (bz - az) * j / k) for j in range(k)]
    pts = dense
    for _ in range(n):
        out = []
        m = len(pts)
        for i in range(m):
            (ay, az), (by, bz) = pts[i], pts[(i + 1) % m]
            out.append((0.75 * ay + 0.25 * by, 0.75 * az + 0.25 * bz))
            out.append((0.25 * ay + 0.75 * by, 0.25 * az + 0.75 * bz))
        pts = out
    return pts


class Loop:
    """a closed outline (counter-clockwise, y right z up) walked by arc length"""

    def __init__(self, pts):
        self.pts = list(pts)
        n = len(self.pts)
        self.cum = [0.0]
        for i in range(n):
            (ay, az), (by, bz) = self.pts[i], self.pts[(i + 1) % n]
            self.cum.append(self.cum[-1] + math.hypot(by - ay, bz - az))
        self.P = self.cum[-1]

    def at(self, s):
        s %= self.P
        n = len(self.pts)
        i = min(n - 1, bisect_right(self.cum, s) - 1)
        (ay, az), (by, bz) = self.pts[i], self.pts[(i + 1) % n]
        L = max(1e-9, self.cum[i + 1] - self.cum[i])
        u = (s - self.cum[i]) / L
        return (ay + (by - ay) * u, az + (bz - az) * u), ((by - ay) / L, (bz - az) / L)

    def resample(self, step):
        k = max(8, int(self.P / step))
        return [self.at(self.P * i / k)[0] for i in range(k)]

    def offset(self, d, step=None):
        """points pushed outward by d (inward if d < 0)"""
        pts = self.resample(step) if step else self.pts
        n = len(pts)
        out = []
        for i in range(n):
            (ay, az), (by, bz) = pts[i - 1], pts[(i + 1) % n]
            ty, tz = by - ay, bz - az
            L = max(1e-9, math.hypot(ty, tz))
            out.append((pts[i][0] + d * tz / L, pts[i][1] - d * ty / L))
        return out


def ground_h(Y):
    """height of the test course along the path: flat, the trench gap, the parapet face, its top, its back slope"""
    Y = np.asarray(Y, dtype=float)
    H = np.zeros_like(Y)
    H = np.where((Y >= 0) & (Y < TW), -TD, H)
    H = np.where((Y >= TW) & (Y < TW + 0.15), PH * (Y - TW) / 0.15, H)
    H = np.where((Y >= TW + 0.15) & (Y < TW + 1.1), PH, H)
    H = np.where((Y >= TW + 1.1) & (Y < TW + 2.8), PH * (TW + 2.8 - Y) / 1.7, H)
    return H


def rest_poses(pts, y_refs, com, h=ground_h, smooth_m=0.5):
    """for each position: the pitch (radians, nose up > 0) and height that rest the outline on the ground
    with the lowest centre of mass (a heavy box tipping over edges), lightly smoothed along the path"""
    P = np.asarray(pts, float)
    ths = np.radians(np.arange(-34.0, 34.01, 0.5))
    c, s = np.cos(ths)[:, None], np.sin(ths)[:, None]
    Yr = P[None, :, 0] * c - P[None, :, 1] * s
    Zr = P[None, :, 0] * s + P[None, :, 1] * c
    comz = com[0] * np.sin(ths) + com[1] * np.cos(ths)
    th_out, z_out = [], []
    for y0 in y_refs:
        z = (h(y0 + Yr) - Zr).max(axis=1)
        e = z + comz + 0.002 * np.abs(ths)
        i = int(np.argmin(e))
        th_out.append(ths[i])
        z_out.append(z[i])
    th_out, z_out = np.array(th_out), np.array(z_out)
    if smooth_m and len(y_refs) > 3:
        dy = y_refs[1] - y_refs[0]
        k = max(1, int(smooth_m / dy))
        w = np.hanning(2 * k + 1)
        w /= w.sum()
        th_out = np.convolve(np.pad(th_out, k, mode="edge"), w, mode="valid")
        z_out = np.convolve(np.pad(z_out, k, mode="edge"), w, mode="valid")
    return th_out, z_out


def to_world(pts, y0, z0, th):
    c, s = math.cos(th), math.sin(th)
    return [(y0 + y * c - z * s, z0 + y * s + z * c) for (y, z) in pts]


def piecewise(keys, t):
    """keys [(t, value), ...]: linear between keys, held outside"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (ta, va), (tb, vb) in zip(keys, keys[1:]):
        if t <= tb:
            return va + (vb - va) * (t - ta) / max(1e-9, tb - ta)
    return keys[-1][1]


# ---------------------------------------------------------------- materials
def camo_mat(name="Camo"):
    """the 1916 four-colour scheme, kept soft so the shape still reads"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.72
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.45
    nz.inputs["Detail"].default_value = 1.5
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    els = cr.color_ramp.elements
    els[0].position, els[0].color = 0.0, K.col("#5e5a3c")
    els[1].position, els[1].color = 0.42, K.col("#7a6a47")
    e = els.new(0.55)
    e.color = K.col("#54452f")
    e = els.new(0.66)
    e.color = K.col("#857451")
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    return m


def iron():
    return K.mat("TrackIron", "#3a3632", metal=0.6, rough=0.55)


def orange():
    return K.mat("TrackOrange", "#f2861e", metal=0.25, rough=0.4)


def add_haze(m, near=120.0, far=2500.0):
    """fade a ground material into the sky's horizon colour with distance (like bkit.fields_mat)"""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    src = out.inputs["Surface"].links[0].from_socket
    cam = nt.nodes.new("ShaderNodeCameraData")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = near
    mr.inputs["From Max"].default_value = far
    nt.links.new(cam.outputs["View Distance"], mr.inputs["Value"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*K.sky_horizon(), 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(src, mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def mud_mat(name="Mud", light="#6a5640", dark="#3f3224", scale=0.5, haze=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6.0
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.35, K.col(dark)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.68, K.col(light)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return add_haze(m) if haze else m


def sandbag_mat(name="Sandbags"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.9
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[0] = math.radians(90)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 2.6
    br.inputs["Brick Width"].default_value = 0.62
    br.inputs["Row Height"].default_value = 0.24
    br.inputs["Mortar Size"].default_value = 0.035
    if "Mortar Smooth" in br.inputs:
        br.inputs["Mortar Smooth"].default_value = 0.8
    br.inputs["Color1"].default_value = K.col("#8a7a57")
    br.inputs["Color2"].default_value = K.col("#776849")
    br.inputs["Mortar"].default_value = K.col("#3b3124")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], p.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    nt.links.new(br.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


# ---------------------------------------------------------------- small helpers
def clone(ob, name, parent=None):
    """another object sharing ob's mesh (cheap copies of track plates and far-away tanks)"""
    o = bpy.data.objects.new(name, ob.data)
    return K.link(o, parent)


def studs(name, pts, size, mat, parent=None):
    """many small cubes (rivet heads) as one mesh"""
    verts, faces = [], []
    h = size / 2
    for (x, y, z) in pts:
        b = len(verts)
        for dx in (-h, h):
            for dy in (-h, h):
                for dz in (-h, h):
                    verts.append((x + dx, y + dy, z + dz))
        faces += [(b, b + 1, b + 3, b + 2), (b + 4, b + 6, b + 7, b + 5), (b, b + 4, b + 5, b + 1),
                  (b + 2, b + 3, b + 7, b + 6), (b, b + 2, b + 6, b + 4), (b + 1, b + 5, b + 7, b + 3)]
    return K.mesh_obj(name, verts, faces, mat, parent)


def unit_rod(name, r, mat, parent=None, segs=8):
    """a rod 1 m long along Z; place it between two points with set_rod"""
    ob = K.cyl(name, r=r, depth=1.0, mat=mat, parent=parent, segs=segs, smooth_shade=False)
    ob.rotation_mode = "QUATERNION"
    return ob


def set_rod(ob, p1, p2):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    ob.location = (p1 + p2) / 2
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized() if d.length > 1e-6 else Vector((0, 0, 1)))
    ob.scale = (1, 1, max(1e-3, d.length))


# ---------------------------------------------------------------- tracks
def make_track(name, loop, x, mat, parent, width, pitch=0.42, thick=0.075):
    n = max(8, int(round(loop.P / pitch)))
    proto = K.box(f"{name}_p0", (width, loop.P / n * 0.78, thick), mat=mat, parent=parent)
    plates = [proto] + [clone(proto, f"{name}_p{k}", parent) for k in range(1, n)]
    return {"plates": plates, "x": x, "n": n, "loop": loop, "thick": thick}


def set_track(tr, offset, sag=None, visible=None):
    """move the plates round the loop. offset grows -> plates on the ground run backwards (the tank drives forward)"""
    loop, n = tr["loop"], tr["n"]
    for k, ob in enumerate(tr["plates"]):
        s = (k * loop.P / n - offset) % loop.P
        (py, pz), (ty, tz) = loop.at(s)
        cy, cz = py + tz * tr["thick"] * 0.5, pz - ty * tr["thick"] * 0.5
        if sag:
            cz -= sag(cy, cz)
        ob.location = (tr["x"], cy, cz)
        ob.rotation_euler = (math.atan2(tz, ty), 0, 0)
        if visible is not None:
            ob.hide_render = not visible(s)


# ---------------------------------------------------------------- the Mark I
def mark1(name="Tank", track_mat=None, plates=True, tail=True, sponsons=True, rivets=True, parent=None, body=None):
    """the Mark I ("Mother" shape): rhomboid track frames, hull between them, cab, sponsons with guns, steering tail.
    Returns a dict: root (set location / rotation_euler.x = pitch), loop, tracks, tail pivot and wheels, sponsons."""
    root = K.empty(name, parent=parent)
    body = body or camo_mat(name + "Camo")
    tm = track_mat or iron()
    dark = K.mat("Rivet", "#2b2722", metal=0.5, rough=0.5)
    loop = Loop(chaikin(MK1_CORNERS))
    out = {"root": root, "loop": loop, "tracks": [], "sponsons": [], "body": body, "frames": []}
    fdepth = TRACK_W * 0.88
    for sx in (-1, 1):
        out["frames"].append(K.extrude_poly(f"{name}_frame{sx}", loop.pts, depth=fdepth, plane="YZ", mat=body, parent=root,
                                            loc=(sx * TRACK_X, 0, 0)))
        if plates:
            out["tracks"].append(make_track(f"{name}_trk{sx}", loop, sx * TRACK_X, tm, root, TRACK_W))
        else:
            band = K.extrude_poly(f"{name}_band{sx}", loop.offset(0.075), depth=TRACK_W * 0.7, plane="YZ", mat=tm, parent=root,
                                  loc=(sx * TRACK_X, 0, 0))
            out["frames"].append(band)
        if rivets:
            xs = sx * (TRACK_X + fdepth / 2 + 0.01)
            pts = [(xs, y, z) for (y, z) in Loop(loop.offset(-0.16)).resample(0.32)]
            pts += [(xs, y, z) for (y, z) in Loop(loop.offset(-0.55)).resample(0.45)]
            studs(f"{name}_rivets{sx}", pts, 0.045, dark, root)
    # hull between the frames, driver's cab on the front of the roof
    hw = 2 * (TRACK_X - fdepth / 2) + 0.02
    K.extrude_poly(f"{name}_hull", [(-3.95, 0.55), (3.3, 0.55), (3.8, 1.4), (3.8, 2.32), (-3.6, 2.32), (-4.0, 1.4)],
                   depth=hw, plane="YZ", mat=body, parent=root)
    K.box(f"{name}_cab", (1.9, 1.25, 0.34), loc=(0, 3.1, 2.49), mat=body, parent=root, bevel_w=0.02)
    slit = K.mat("Slit", "#111111", rough=0.6)
    for sx in (-0.45, 0.0, 0.45):
        K.box(f"{name}_slit{sx}", (0.28, 0.03, 0.05), loc=(sx, 3.73, 2.52), mat=slit, parent=root)
    K.cyl(f"{name}_exhaust", r=0.07, depth=0.55, loc=(0.0, -1.2, 2.55), mat=dark, parent=root, segs=12)
    K.box(f"{name}_hatch", (0.7, 0.8, 0.06), loc=(0, -0.6, 2.35), mat=body, parent=root, bevel_w=0.01)
    if sponsons:
        for sx in (-1, 1):
            xo = sx * (TRACK_X + fdepth / 2 + 0.31)
            sp = K.extrude_poly(f"{name}_sponson{sx}", [(-1.05, 0.55), (1.35, 0.55), (1.8, 1.25), (1.35, 2.0), (-1.05, 2.0), (-1.4, 1.25)],
                                depth=0.62, plane="YZ", mat=body, parent=root, loc=(xo, 0, 0))
            mant = K.cyl(f"{name}_mantlet{sx}", r=0.17, depth=0.2, axis="Y", loc=(xo + sx * 0.05, 1.82, 1.28), mat=body, parent=root, segs=20)
            barrel = K.cyl(f"{name}_barrel{sx}", r=0.052, depth=1.0, axis="Y", loc=(xo + sx * 0.05, 2.35, 1.28), mat=dark, parent=root, segs=14)
            out["sponsons"] += [sp, mant]
            if rivets:
                pts = [(xo + sx * 0.32, y, z) for (y, z) in Loop([(-0.95, 0.68), (1.25, 0.68), (1.62, 1.25), (1.25, 1.87), (-0.95, 1.87), (-1.25, 1.25)]).resample(0.3)]
                studs(f"{name}_sprivets{sx}", pts, 0.04, dark, root)
    if tail:
        pivot = K.empty(f"{name}_tailpivot", (0, -3.95, 1.25), root)
        for sx in (-1, 1):
            K.strut(f"{name}_tailarm{sx}", (sx * 0.38, 0.1, 0.0), (sx * 0.38, -1.6, -0.63), r=0.06, mat=dark, parent=pivot)
        K.strut(f"{name}_axle", (-0.62, -1.6, -0.63), (0.62, -1.6, -0.63), r=0.05, mat=dark, parent=pivot)
        wheels = []
        for sx in (-1, 1):
            w = K.empty(f"{name}_tw{sx}", (sx * 0.52, -1.6, -0.63), pivot)
            K.torus(f"{name}_tyre{sx}", R=0.58, r=0.05, axis="X", mat=dark, parent=w, segs=40, rsegs=8)
            K.cyl(f"{name}_hub{sx}", r=0.11, depth=0.16, axis="X", mat=dark, parent=w, segs=16)
            for k in range(6):
                K.box(f"{name}_spoke{sx}{k}", (0.05, 1.12, 0.05), rot=(30 * k, 0, 0), mat=dark, parent=w)
            wheels.append(w)
        out["tail"] = {"pivot": pivot, "wheels": wheels, "hinge": (-3.95, 1.25), "arm": (-1.6, -0.63), "r": 0.62}
    # collision points for the ground solver: the track outline and the sponson bellies
    col = [p for p in loop.resample(0.05) if p[1] < 2.0]
    if sponsons:
        col += [(y, 0.55) for y in np.arange(-1.05, 1.36, 0.1)] + [(1.35 + 0.45 * u, 0.55 + 0.7 * u) for u in np.arange(0, 1.01, 0.1)]
    out["col"] = col
    # the front lower edge (ground contact to nose), to squash wire posts under it
    out["front_chain"] = sorted([p for p in loop.pts if p[0] > 1.5 and p[1] < 1.6])
    out["front_contact"] = 2.0
    return out


def tank_offset(T, dist):
    for tr in T["tracks"]:
        set_track(tr, dist)


def tail_follow(T, y0, z0, th, dist, h=ground_h):
    """steering tail: hinged at the hull, its wheels follow the ground; wheels roll with the distance driven"""
    tl = T.get("tail")
    if not tl:
        return
    hy, hz = to_world([tl["hinge"]], y0, z0, th)[0]
    ay, az = tl["arm"]
    L = math.hypot(ay, az)
    a0 = math.atan2(-az, -ay)
    a = a0
    for _ in range(3):
        wy = hy - L * math.cos(a)
        sa = (hz - float(h(np.array([wy]))[0]) - tl["r"]) / L
        a = math.asin(max(-0.5, min(0.95, sa)))
        a = min(a, a0 + math.radians(35))
    tl["pivot"].rotation_euler = (a - a0 - th, 0, 0)
    for w in tl["wheels"]:
        w.rotation_euler = (-dist / tl["r"], 0, 0)


class Drive:
    """the tank's path: keys [(t, y), ...] (linear, held after the last key); poses come from rest_poses"""

    def __init__(self, T, keys, com=MK1_COM, x=0.0, h=ground_h):
        self.T, self.keys, self.x, self.h = T, keys, x, h
        ys = [k[1] for k in keys]
        self.grid = np.arange(min(ys) - 1.0, max(ys) + 1.0, 0.04)
        self.th, self.z = rest_poses(T["col"], self.grid, com, h)
        self.y0 = keys[0][1]

    def pose(self, y):
        return float(np.interp(y, self.grid, self.th)), float(np.interp(y, self.grid, self.z))

    def apply(self, t, extra_pitch=0.0, jitter=0.0):
        y = piecewise(self.keys, t)
        th, z = self.pose(y)
        th += extra_pitch
        root = self.T["root"]
        root.location = (self.x, y, z + jitter)
        root.rotation_euler = (th, 0, 0)
        tank_offset(self.T, y - self.y0)
        tail_follow(self.T, y, z, th, y - self.y0, self.h)
        self.state = (y, z, th)
        return y, z, th

    def under(self, yw):
        """height of the tank's front lower edge above world y (None if the edge is not over yw)"""
        y, z, th = self.state
        ch = to_world(self.T["front_chain"], y, z, th)
        ys = [p[0] for p in ch]
        if yw < ys[0] or yw > ys[-1]:
            return None
        return float(np.interp(yw, ys, [p[1] for p in ch]))

    def front_contact_y(self):
        y, z, th = self.state
        return to_world([(self.T["front_contact"], 0.0)], y, z, th)[0][0]


# ---------------------------------------------------------------- Little Willie
def little_willie(name="LW", track_mat=None):
    root = K.empty(name)
    plate = K.mat("Boilerplate", "#6f6b5e", metal=0.35, rough=0.6)
    dark = K.mat("Rivet", "#2b2722", metal=0.5, rough=0.5)
    tm = track_mat or orange()
    loop = Loop(chaikin(LW_CORNERS))
    out = {"root": root, "loop": loop, "tracks": []}
    for sx in (-1, 1):
        K.extrude_poly(f"{name}_frame{sx}", loop.pts, depth=LW_TW * 0.86, plane="YZ", mat=plate, parent=root, loc=(sx * LW_TX, 0, 0))
        out["tracks"].append(make_track(f"{name}_trk{sx}", loop, sx * LW_TX, tm, root, LW_TW, pitch=0.4))
        xs = sx * (LW_TX + LW_TW * 0.43 + 0.01)
        studs(f"{name}_rivets{sx}", [(xs, y, z) for (y, z) in Loop(loop.offset(-0.14)).resample(0.3)], 0.04, dark, root)
    K.extrude_poly(f"{name}_hull", [(-2.6, 1.12), (2.25, 1.12), (2.75, 1.6), (2.3, 2.3), (-2.55, 2.3)], depth=2.5, plane="YZ", mat=plate, parent=root)
    K.cyl(f"{name}_turret", r=0.62, depth=0.5, loc=(0, -0.45, 2.55), mat=plate, parent=root, segs=32)
    K.cyl(f"{name}_turtop", r=0.5, depth=0.1, loc=(0, -0.45, 2.85), mat=plate, parent=root, segs=32)
    K.cyl(f"{name}_mg", r=0.04, depth=0.7, axis="Y", loc=(0, 0.4, 2.58), mat=dark, parent=root, segs=10)
    for sx in (-1, 1):
        studs(f"{name}_hullriv{sx}", [(sx * 1.26, y, z) for y in np.arange(-2.4, 2.2, 0.3) for z in (1.22, 2.2)], 0.04, dark, root)
    slit = K.mat("Slit", "#111111", rough=0.6)
    K.box(f"{name}_slit", (0.9, 0.03, 0.06), loc=(0, 2.62, 1.8), mat=slit, parent=root, rot=(-45, 0, 0))
    pivot = K.empty(f"{name}_tailpivot", (0, -2.7, 1.3), root)
    for sx in (-1, 1):
        K.strut(f"{name}_tailarm{sx}", (sx * 0.35, 0.1, 0.0), (sx * 0.35, -1.4, -0.75), r=0.055, mat=dark, parent=pivot)
    K.strut(f"{name}_axle", (-0.6, -1.4, -0.75), (0.6, -1.4, -0.75), r=0.045, mat=dark, parent=pivot)
    wheels = []
    for sx in (-1, 1):
        w = K.empty(f"{name}_tw{sx}", (sx * 0.5, -1.4, -0.75), pivot)
        K.torus(f"{name}_tyre{sx}", R=0.51, r=0.045, axis="X", mat=dark, parent=w, segs=40, rsegs=8)
        K.cyl(f"{name}_hub{sx}", r=0.1, depth=0.15, axis="X", mat=dark, parent=w, segs=16)
        for k in range(6):
            K.box(f"{name}_spoke{sx}{k}", (0.045, 1.0, 0.045), rot=(30 * k, 0, 0), mat=dark, parent=w)
        wheels.append(w)
    out["tail"] = {"pivot": pivot, "wheels": wheels, "hinge": (-2.7, 1.3), "arm": (-1.4, -0.75), "r": 0.55}
    out["col"] = [p for p in loop.resample(0.05)]
    return out


# ---------------------------------------------------------------- the test course (trench, parapet, wire)
def fields_around(hole=150.0, z=-0.02):
    """farm fields out to the horizon with a square hole in the middle (the course's own ground fills it;
    one big plane would lie over the trench and hide it)"""
    F, h = 20000.0, hole
    v = [(-F, -F, 0), (F, -F, 0), (F, F, 0), (-F, F, 0), (-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    f = K.mesh_obj("Fields", v, faces, K.fields_mat())
    f.location = (0, 0, z)
    return f


def course(sun_az=35.0, front_wire=True, craters=True):
    K.sky_sun(az_deg=sun_az)
    f = fields_around()
    mud = mud_mat()
    K.box("GroundNear", (300, 150, 3), loc=(0, -75, -1.5), mat=mud)
    K.box("GroundFar", (300, 150 - TW, 3), loc=(0, TW + (150 - TW) / 2, -1.5), mat=mud)
    K.box("TrenchFloor", (300, TW, 0.4), loc=(0, TW / 2, -TD - 0.2), mat=K.plank_mat("Duckboard", light="#6e5238", dark="#46331f", plank_w=0.2))
    walls = K.plank_mat("Revetment", light="#5f4a33", dark="#3e2f20", plank_w=0.22, vertical=True)
    K.box("WallNear", (300, 0.05, TD), loc=(0, 0.025, -TD / 2), mat=walls)
    K.box("WallFar", (300, 0.05, TD), loc=(0, TW - 0.025, -TD / 2), mat=walls)
    K.extrude_poly("Parapet", [(TW, 0.0), (TW + 2.8, 0.0), (TW + 1.1, PH), (TW + 0.15, PH)], depth=300, plane="YZ", mat=sandbag_mat())
    if craters:
        rnd = np.random.RandomState(4)
        rim = mud_mat("CraterRim", light="#5a4835", dark="#3a2d21", scale=1.2, haze=False)
        hole = K.mat("CraterHole", "#2c231a", rough=1.0)
        for i in range(26):
            x, y = rnd.uniform(-40, 40), rnd.uniform(-60, -6)
            if abs(x) < 3.5:
                x += 7 * np.sign(x if x else 1)
            if x > 3.0 and y > -34.0:
                continue
            r = rnd.uniform(1.0, 2.6)
            K.cyl(f"Crater{i}", r=r, depth=0.02, loc=(x, y, 0.005), mat=hole, segs=24, smooth_shade=False)
            tor = K.torus(f"CraterRim{i}", R=r, r=r * 0.2, loc=(x, y, 0.0), mat=rim, segs=28, rsegs=8)
            tor.scale = (1, 1, 0.25)
    wire = wire_belt("Belt", (9.6, 10.5), x_half=4.3, x_c=-1.8)
    if front_wire:
        for side in (-1, 1):
            wire_belt(f"Front{side}", (-4.6, -3.9), x_half=9.0, x_c=side * 13.0, crush=False)
    return {"wire": wire, "fields": f}


def wire_belt(name, rows, x_half=6.0, x_c=0.0, step=1.3, crush=True):
    """two rows of wooden stakes with three strands each and diagonal strands between the rows"""
    post_m = K.wood_mat(name + "Stake", light="#6b5236", dark="#3f2e1d")
    wire_m = K.mat("Wire", "#2f2f30", metal=0.8, rough=0.45)
    posts = []
    for r, y in enumerate(rows):
        n = int(2 * x_half / step) + 1
        for i in range(n):
            x = x_c - x_half + i * step + (step / 2 if r else 0.0)
            pv = K.empty(f"{name}Post{r}_{i}", (x, y, 0))
            K.cyl(f"{name}Stake{r}_{i}", r=0.06, depth=1.15, loc=(0, 0, 0.575), mat=post_m, parent=pv, segs=8)
            posts.append({"pv": pv, "x": x, "y": y, "h": 1.15, "row": r, "i": i})
    strands = []
    for r in range(len(rows)):
        row = [p for p in posts if p["row"] == r]
        for a, b in zip(row, row[1:]):
            for hgt in (0.3, 0.68, 1.05):
                strands.append((unit_rod(f"{name}W{r}{a['i']}_{hgt}", 0.016, wire_m), a, hgt, b, hgt))
    r0 = [p for p in posts if p["row"] == 0]
    r1 = [p for p in posts if p["row"] == 1]
    for a, b in zip(r0, r1):
        strands.append((unit_rod(f"{name}D{a['i']}", 0.016, wire_m), a, 1.05, b, 0.35))
        strands.append((unit_rod(f"{name}E{a['i']}", 0.016, wire_m), a, 0.35, b, 1.05))
    belt = {"posts": posts, "strands": strands, "crush": crush}
    update_wire(belt, None)
    return belt


def update_wire(belt, drive):
    """posts under the tank's front edge bend forward; once the track has run over them they lie flat"""
    for p in belt["posts"]:
        top = p["h"]
        if belt["crush"] and drive is not None and abs(p["x"]) < 2.3:
            if p["y"] <= drive.front_contact_y():
                top = 0.07
            else:
                u = drive.under(p["y"])
                if u is not None:
                    top = max(0.07, min(p["h"], u))
        p["tilt"] = math.acos(max(-1.0, min(1.0, top / p["h"])))
        p["pv"].rotation_euler = (-p["tilt"], 0, 0)

    def attach(p, a):
        return (p["x"], p["y"] + a * math.sin(p["tilt"]), a * math.cos(p["tilt"]) + 0.01)
    for (ob, a, ha, b, hb) in belt["strands"]:
        set_rod(ob, attach(a, ha), attach(b, hb))


def green_bar(T, x):
    """the green 'clear path' bar under the track where it spans the gap"""
    g = K.unlit("ClearGreen", "#3ddc6a", 4.0)
    bar = K.cyl("SpanBar", r=0.09, depth=1.0, axis="Y", mat=g, parent=T["root"], segs=12)
    ends = [K.sphere(f"SpanEnd{i}", r=0.15, mat=g, parent=T["root"], segs=12) for i in range(2)]
    return {"bar": bar, "ends": ends, "x": x}


def set_green(G, drive, show):
    y, z, th = drive.state
    a = (0.0 - y) / math.cos(th)
    b = (TW - y) / math.cos(th)
    a, b = max(-2.8, a), min(2.05, b)
    vis = show > 0.01 and b - a > 0.2
    for o in [G["bar"]] + G["ends"]:
        o.hide_render = not vis
    if not vis:
        return
    b = a + (b - a) * show
    G["bar"].location = (G["x"], (a + b) / 2, -0.12)
    G["bar"].scale = (1, b - a, 1)
    G["ends"][0].location = (G["x"], a, -0.12)
    G["ends"][1].location = (G["x"], b, -0.12)


def lowpoly_master(name="LowTank"):
    """a light Mark I for crowds: frames, a dark track band, hull, cab, sponsons; copied with dup_tank"""
    T = mark1(name, plates=False, tail=False, rivets=False)
    T["root"].location = (0, 0, -500)
    return T


def dup_tank(src_root, name, loc, pitch=0.0, rot_z=0.0):
    r = K.empty(name, loc)
    r.rotation_euler = (pitch, 0, rot_z)
    for c in src_root.children:
        if c.type != "MESH":
            continue
        o = clone(c, f"{name}_{c.name}", r)
        o.location = c.location.copy()
        o.rotation_mode = c.rotation_mode
        o.rotation_euler = c.rotation_euler.copy()
        o.rotation_quaternion = c.rotation_quaternion.copy()
        o.scale = c.scale.copy()
    return r


def shed_room():
    K.shed("Shed", size=(30.0, 26.0, 8.0), window="left", win_center=(0.0, 3.2), win_size=(6.0, 2.6))
    K.area_light("Key", (9.0, 7.0, 6.5), (55, 0, 135), size=6.0, energy=2600, color="#ffe6c4")
    K.area_light("Fill", (-6.0, -6.0, 6.0), (40, 0, -45), size=6.0, energy=900, color="#ffd9a8")


def on_stands(T, lift=0.7):
    T["root"].location = (0, 0, lift)
    for y in (-2.2, 1.8):
        K.stand(f"Stand{y}", height=lift + 0.55, width=1.6, depth=0.9, loc=(0, y, 0))


# ---------------------------------------------------------------- shots
def b_pov(ctx):
    C = course(front_wire=False)
    T = mark1("Tank")
    D = Drive(T, [(0.0, -10.5), (ctx.T.beat_end("pov"), -7.6)])
    cam = K.Camera([(0.0, CAM_HOME, (0.0, -4.5, 0.0), 19), (1.0, (8.4, -22.0, 10.2), (0.0, -3.5, 0.0), 20)], shake=0.01)
    return {"cam": cam, "T": T, "D": D, "C": C}


def u_pov(S, t, u, ctx):
    S["D"].apply(t)
    S["cam"].update(u, t)


def b_stuck(ctx):
    K.sky_sun(az_deg=20)
    f = K.mesh_obj("Fields", [(-20000, -20000, 0), (20000, -20000, 0), (20000, 20000, 0), (-20000, 20000, 0)], [(0, 1, 2, 3)], K.fields_mat())
    band = K.box("NoMansLand", (1400, 52, 0.1), loc=(0, 15, 0.0), mat=mud_mat("BandMud", scale=0.08, haze=False))
    trench_m = K.mat("TrenchDark", "#2a2018", rough=1.0)
    for k, y in enumerate((-17.0, 47.0)):
        tr = K.trench_lines(f"Trenches{k}", y0=-700, y1=700, x=0.0, z=0.3, zig=10.0, width=4.0, parent=f)
        tr.location = (0, y, 0.15)
        tr.rotation_euler = (0, 0, math.radians(90))
        for c in tr.children:
            c.data.materials[0] = trench_m
    rnd = np.random.RandomState(7)
    hole = K.mat("CraterHole", "#2c231a", rough=1.0)
    for i in range(70):
        K.cyl(f"Crater{i}", r=rnd.uniform(1.5, 4.0), depth=0.05, loc=(rnd.uniform(-300, 300), rnd.uniform(-10, 40), 0.08), mat=hole, segs=16)
    puffs, spots = [], []
    cam = K.Camera([(0.0, (-30, -175, 88), (15, 40, 0), 26), (1.0, (-14, -146, 74), (15, 46, 0), 26)], shake=0.3)
    return {"cam": cam, "puffs": puffs, "spots": spots, "t0": ctx.T.beat("stuck")}


def u_stuck(S, t, u, ctx):
    for k, (sm, p) in enumerate(zip(S["puffs"], S["spots"])):
        sm.update(t, lambda tt, p=p: p, S["t0"] - 2.0 + k * 0.7, rate=6, life=3.6, drift=(2.0, 0, 5.0))
    S["cam"].update(u, t)


def b_cut(ctx):
    C = course()
    wire_belt("CutWire", (-1.9, -1.2), x_half=4.0, x_c=-2.0, crush=False)
    gun, muzzle = K.machine_gun("MG", length=1.1, loc=(-0.8, TW + 0.7, PH + 0.2), jacket=True, belt=False)
    gun.rotation_euler = (0, 0, math.pi)
    dark = K.mat("GunBlack", "#1d1e20", metal=0.7, rough=0.42)
    for a in (-0.35, 0.35):
        K.strut(f"Leg{a}", (-0.8 + a, TW + 1.0, PH), (-0.8, TW + 0.8, PH + 0.16), r=0.025, mat=dark)
    bpy.context.view_layer.update()
    mz = K.world_pos(muzzle)
    t0, t1 = ctx.T.beat("cut"), ctx.T.beat_end("cut")
    times = [t0 + 0.15 + k * 0.11 for k in range(int((t1 - t0) / 0.11))]
    times = [x for i, x in enumerate(times) if (i // 7) % 3 != 2]
    rnd = np.random.RandomState(3)
    cam_p = Vector((2.6, -6.0, 0.8))
    aims = [cam_p + Vector((rnd.choice([-1, 1]) * rnd.uniform(0.9, 1.8), -4.0, rnd.uniform(-0.3, 1.0))) for _ in times]
    pool = [K.tracer(f"Tr{i}", length=1.4, r=0.02) for i in range(12)]
    fl = K.flash("MGFlash", size=0.22, loc=mz)
    fl.rotation_euler = (0, 0, math.pi)
    cam = K.Camera([(0.0, (2.6, -6.0, 0.9), (-0.7, 2.4, 1.45), 38), (1.0, (2.2, -5.0, 0.9), (-0.75, 2.4, 1.5), 44)], shake=0.012)
    return {"cam": cam, "mz": mz, "times": times, "aims": aims, "pool": pool, "fl": fl}


def u_cut(S, t, u, ctx):
    live = []
    for tt, aim in zip(S["times"], S["aims"]):
        d = (t - tt) * 32.0
        if 0 <= d < (aim - S["mz"]).length:
            live.append((d, aim))
    for i, tr in enumerate(S["pool"]):
        if i < len(live):
            d, aim = live[i]
            v = (aim - S["mz"]).normalized()
            tr.hide_render = False
            tr.location = S["mz"] + v * d
            tr.rotation_mode = "QUATERNION"
            tr.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(-v)
        else:
            tr.hide_render = True
    recent = [t - tt for tt in S["times"] if 0 <= t - tt < 0.05]
    s = 1.0 if recent else 0.001
    S["fl"].scale = (s, s, s)
    S["cam"].update(u, t)


def b_willie(ctx):
    shed_room()
    L = little_willie("LW")
    cam = K.Camera([(0.0, (8.4, 9.0, 3.2), (0.0, 0.2, 1.1), 20), (1.0, (9.8, 3.6, 2.5), (0.0, -0.3, 1.1), 20)], shake=0.008)
    return {"cam": cam, "L": L}


def u_willie(S, t, u, ctx):
    for tr in S["L"]["tracks"]:
        set_track(tr, 0.35 * t)
    S["cam"].update(u, t)


def b_jam(ctx):
    C = course(front_wire=False)
    L = little_willie("LW")
    t_jam = ctx.T.word("jams", beat="jam")
    t0 = ctx.T.beat("jam")
    D = Drive(L, [(t0, -4.6), (t_jam, -0.75)], com=LW_COM)
    ring = K.torus("JamRing", R=0.55, r=0.04, axis="X", mat=K.unlit("JamRed", "#ff3b30", 4.0), loc=(LW_TX + 0.45, 0.72, -0.2))
    cam = K.Camera([(0.0, (14.0, -1.2, 2.6), (0.0, -1.4, 0.6), 22), (1.0, (12.0, -0.6, 2.2), (0.0, -0.6, 0.3), 22)], shake=0.008)
    return {"cam": cam, "L": L, "D": D, "t_jam": t_jam, "t_sag": ctx.T.word("sags", beat="jam") - 0.5, "ring": ring}


def u_jam(S, t, u, ctx):
    D, L = S["D"], S["L"]
    tj = S["t_jam"]
    shake = 0.02 * math.exp(-6 * (t - tj)) * math.sin(55 * (t - tj)) if t >= tj else 0.0
    y, z, th = D.apply(t, jitter=shake)
    amp = 0.32 * K.ramp(t, S["t_sag"], S["t_sag"] + 0.7)
    front = y + 2.2

    def sag(cy, cz):
        if cz > 0.1:
            return 0.0
        yw = y + cy
        span = min(TW, front)
        if 0.0 < yw < span:
            return amp * math.sin(math.pi * yw / span)
        return 0.0
    for tr in L["tracks"]:
        set_track(tr, y - D.y0, sag=sag)
    S["ring"].hide_render = t < S["t_sag"] + 0.4
    k = 1.0 + 0.12 * math.sin(9 * t)
    S["ring"].scale = (k, k, k)
    S["cam"].update(u, t)


def b_wilson(ctx):
    shed_room()
    T = mark1("Tank", track_mat=orange())
    on_stands(T)
    t_run = ctx.T.word("run", beat="wilson")
    t_end = ctx.T.word("around", beat="wilson", end=True)
    cam = K.Camera([(0.0, (12.0, 9.5, 3.6), (0.0, 0.4, 1.8), 19), (1.0, (14.5, 2.0, 2.4), (0.0, 0.3, 1.7), 17)], shake=0.01)
    return {"cam": cam, "T": T, "t_run": t_run, "t_end": t_end}


def u_wilson(S, t, u, ctx):
    T = S["T"]
    prog = K.ramp(t, S["t_run"] - 0.1, S["t_end"])
    off = 0.6 * t
    for tr in T["tracks"]:
        P = tr["loop"].P
        set_track(tr, off, visible=lambda s, P=P: ((s + off) % P) < prog * P)
    S["cam"].update(u, t)


def b_shape(ctx):
    shed_room()
    T = mark1("Tank", track_mat=orange())
    on_stands(T)
    glow = K.unlit("ShapeGlow", "#f2861e", 4.0)
    pts = Loop(T["loop"].offset(0.2)).resample(0.35)
    xg = TRACK_X + TRACK_W * 0.5 + 0.9
    segs = [K.strut(f"Glow{i}", (xg, *pts[i]), (xg, *pts[(i + 1) % len(pts)]), r=0.035, mat=glow, parent=T["root"], segs=8)
            for i in range(len(pts))]
    t_r = ctx.T.word("rhomboid", beat="shape")
    cam = K.Camera([(0.0, (14.5, 0.2, 1.9), (0.0, 0.2, 1.7), 17), (0.8, (14.0, 0.8, 1.9), (0.0, 0.5, 1.7), 17),
                    (1.0, (9.5, 7.5, 1.0), (0.0, 2.6, 2.0), 20)], shake=0.01)
    return {"cam": cam, "T": T, "segs": segs, "t_r": t_r}


def u_shape(S, t, u, ctx):
    tank_offset(S["T"], 0.5 * t)
    prog = K.ramp(t, S["t_r"] - 0.35, S["t_r"] + 0.8)
    n = len(S["segs"])
    for i, o in enumerate(S["segs"]):
        o.hide_render = i >= prog * n
    S["cam"].update(u, t)


def b_climb(ctx):
    C = course()
    T = mark1("Tank", track_mat=orange())
    D = Drive(T, [(ctx.T.beat("climb"), -3.3), (ctx.T.beat_end("climb"), -0.9)])
    cam = K.Camera([(0.0, (13.5, 0.4, 3.2), (0.0, 0.9, 0.7), 22), (1.0, (12.0, 0.9, 2.8), (0.0, 1.5, 1.0), 22)], shake=0.008)
    return {"cam": cam, "T": T, "D": D, "C": C}


def u_climb(S, t, u, ctx):
    S["D"].apply(t)
    S["cam"].update(u, t)


def b_span(ctx):
    C = course()
    T = mark1("Tank", track_mat=orange())
    D = Drive(T, [(ctx.T.beat("span"), -0.7), (ctx.T.beat_end("span"), 1.0)])
    G = green_bar(T, TRACK_X + TRACK_W * 0.5 + 0.12)
    cam = K.Camera([(0.0, (10.5, 1.2, -0.9), (0.0, 1.0, 0.9), 20), (1.0, (7.2, 1.2, -0.7), (0.0, 1.0, 1.0), 20)], shake=0.008)
    return {"cam": cam, "T": T, "D": D, "G": G, "t_g": ctx.T.word("spans", beat="span")}


def u_span(S, t, u, ctx):
    S["D"].apply(t)
    set_green(S["G"], S["D"], K.ramp(t, S["t_g"] - 0.2, S["t_g"] + 0.5))
    S["cam"].update(u, t)


def b_wire(ctx):
    C = course()
    T = mark1("Tank", track_mat=orange())
    D = Drive(T, [(ctx.T.beat("wire"), 5.6), (ctx.T.beat_end("wire"), 8.4)])
    cam = K.Camera([(0.0, (4.6, 19.0, 0.55), (-0.8, 9.8, 1.0), 24), (1.0, (4.0, 18.0, 0.5), (-0.8, 10.0, 0.9), 25)], shake=0.008)
    return {"cam": cam, "T": T, "D": D, "C": C}


def u_wire(S, t, u, ctx):
    S["D"].apply(t)
    update_wire(S["C"]["wire"], S["D"])
    S["cam"].update(u, t)


def b_sponson(ctx):
    C = course()
    T = mark1("Tank")
    D = Drive(T, [(ctx.T.beat("sponson"), -1.3), (ctx.T.beat_end("sponson"), -0.8)])
    red = K.unlit("GhostRed", "#ff3b30", 2.2, alpha=0.75)
    ghost = [K.cyl("GhostTurret", r=1.05, depth=1.0, loc=(0, -0.2, 2.82), mat=red, parent=T["root"], segs=32),
             K.cyl("GhostGun", r=0.1, depth=1.9, axis="Y", loc=(0, 1.6, 2.95), mat=red, parent=T["root"], segs=12)]
    cam = K.Camera([(0.0, (11.0, 7.0, 4.8), (0.8, -0.8, 1.7), 20), (1.0, (12.0, 3.0, 3.8), (0.8, -0.9, 1.5), 20)], shake=0.01)
    return {"cam": cam, "T": T, "D": D, "ghost": ghost, "t_so": ctx.T.word("so", beat="sponson"),
            "t_sp": ctx.T.word("sponsons", beat="sponson"), "body": T["body"], "glow": orange()}


def u_sponson(S, t, u, ctx):
    show = t < S["t_so"] + 0.1
    rock = math.radians(2.2) * math.sin(2 * math.pi * 0.8 * t) if show else 0.0
    S["D"].apply(t, extra_pitch=rock)
    for g in S["ghost"]:
        g.hide_render = not show
    m = S["glow"] if t >= S["t_sp"] - 0.15 else S["body"]
    for o in S["T"]["sponsons"]:
        o.material_slots[0].material = m
    S["cam"].update(u, t)


def b_flers(ctx):
    K.sky_sun(az_deg=-20, energy=3.0)
    f = K.mesh_obj("Fields", [(-20000, -20000, 0), (20000, -20000, 0), (20000, 20000, 0), (-20000, 20000, 0)], [(0, 1, 2, 3)], K.fields_mat())
    tr = K.trench_lines("Front", y0=-900, y1=900, x=0.0, z=0.3, zig=9.0, width=2.6, parent=f)
    tr.location = (0, 70, 0.15)
    tr.rotation_euler = (0, 0, math.radians(90))
    hero = [mark1(f"Hero{i}") for i in range(2)]
    for i, T in enumerate(hero):
        T["root"].location = (i * 22.0, 0, 0)
    M = lowpoly_master()
    crowd = [dup_tank(M["root"], f"Low{i}", (i * 22.0, 0, 0)) for i in range(2, 49)]
    cam = K.Camera([(0.0, (-16.0, 1.5, 9.0), (40.0, 2.5, 0.0), 24), (1.0, (-15.0, 3.0, 9.5), (45.0, 5.0, 0.0), 24)], shake=0.02)
    return {"cam": cam, "hero": hero, "crowd": crowd, "t0": ctx.T.beat("flers")}


def u_flers(S, t, u, ctx):
    d = 1.0 * (t - S["t0"])
    for i, T in enumerate(S["hero"]):
        T["root"].location = (i * 22.0, d, 0)
        tank_offset(T, d)
        tail_follow(T, d, 0.0, 0.0, d, lambda Y: np.zeros_like(np.asarray(Y, float)))
    for i, r in enumerate(S["crowd"]):
        r.location = ((i + 2) * 22.0, d + 0.6 * math.sin(i * 1.7), 0)
    S["cam"].update(u, t)


def b_cross(ctx):
    C = course()
    T = mark1("Tank")
    D = Drive(T, [(ctx.T.beat("cross"), -2.2), (ctx.T.beat_end("cross"), 0.4)])
    S2 = mark1("Stuck", plates=True, tail=True)
    S2["root"].location = (-11.5, -9.0, -0.8)
    S2["root"].rotation_euler = (math.radians(-22), math.radians(9), math.radians(-25))
    tank_offset(S2, 0.0)
    src = K.empty("SmokeSrc", (0, -0.6, 2.5), S2["root"])
    bpy.context.view_layer.update()
    sp = K.world_pos(src)
    nose = K.empty("NosePt", (0, 3.0, 0.0), S2["root"])
    bpy.context.view_layer.update()
    npt = K.world_pos(nose)
    hole = K.mat("CraterHole", "#2c231a", rough=1.0)
    K.cyl("StuckHole", r=3.3, depth=0.02, loc=(npt.x, npt.y, 0.006), mat=hole, segs=28)
    rim = K.torus("StuckRim", R=3.4, r=0.9, loc=(npt.x, npt.y, 0.0), mat=mud_mat("StuckRimMud", scale=1.2, haze=False), segs=32, rsegs=8)
    rim.scale = (1, 1, 0.4)
    smoke = K.Smoke("StuckSmoke", n=40, size=1.3, hex_color="#4a4642", opacity=0.8)
    cam = K.Camera([(0.0, (4.5, 13.0, 5.8), (-4.8, -4.0, 0.6), 22), (1.0, (5.5, 11.5, 5.2), (-4.5, -3.5, 0.8), 22)], shake=0.012)
    return {"cam": cam, "T": T, "D": D, "smoke": smoke, "t0": ctx.T.beat("cross"), "sp": tuple(sp)}


def u_cross(S, t, u, ctx):
    S["D"].apply(t)
    S["smoke"].update(t, lambda tt: S["sp"], S["t0"] - 3.0, rate=12, life=3.3, drift=(0.8, 0.3, 1.6))
    S["cam"].update(u, t)


def b_haig(ctx):
    K.sky_sun(az_deg=10)
    K.mesh_obj("Fields", [(-20000, -20000, 0), (20000, -20000, 0), (20000, 20000, 0), (-20000, 20000, 0)], [(0, 1, 2, 3)], K.fields_mat())
    M = lowpoly_master()
    tanks = []
    for r in range(12):
        for c in range(10):
            tanks.append(dup_tank(M["root"], f"T{r}_{c}", (c * 18.0 + (r % 2) * 9.0, r * 26.0, 0)))
    cam = K.Camera([(0.0, (-26.0, -34.0, 9.0), (70.0, 100.0, 0.0), 24), (1.0, (-40.0, -70.0, 50.0), (75.0, 125.0, 0.0), 26)], shake=0.05)
    return {"cam": cam, "tanks": tanks, "t0": ctx.T.beat("haig")}


def u_haig(S, t, u, ctx):
    d = 1.0 * (t - S["t0"])
    for k, r in enumerate(S["tanks"]):
        r.location.y = (k // 10) * 26.0 + d
    S["cam"].update(u, t)


def b_kick(ctx):
    C = course(front_wire=False)
    T = mark1("Tank", track_mat=orange())
    D = Drive(T, [(ctx.T.beat("kick"), 0.1), (ctx.T.beat_end("kick"), 1.1)])
    G = green_bar(T, TRACK_X + TRACK_W * 0.5 + 0.12)
    cam = K.Camera([(0.0, CAM_HOME, (0.0, -0.5, 0.4), 19), (0.35, (8.4, -20.0, 10.0), (0.2, 0.0, 0.3), 21),
                    (1.0, (10.5, -9.0, 6.0), (1.1, 1.0, 0.0), 24)], shake=0.01)
    return {"cam": cam, "T": T, "D": D, "G": G, "t_g": ctx.T.word("track", beat="kick")}


def u_kick(S, t, u, ctx):
    S["D"].apply(t)
    set_green(S["G"], S["D"], K.ramp(t, S["t_g"] - 0.2, S["t_g"] + 0.5))
    S["cam"].update(u, t)


def shots(T):
    return [
        Shot("pov", 0.0, b_pov, u_pov),
        Shot("stuck", T.beat("stuck"), b_stuck, u_stuck),
        Shot("cut", T.beat("cut"), b_cut, u_cut),
        Shot("willie", T.beat("willie"), b_willie, u_willie, world="dark"),
        Shot("jam", T.beat("jam"), b_jam, u_jam),
        Shot("wilson", T.beat("wilson"), b_wilson, u_wilson, world="dark"),
        Shot("shape", T.beat("shape"), b_shape, u_shape, world="dark"),
        Shot("climb", T.beat("climb"), b_climb, u_climb),
        Shot("span", T.beat("span"), b_span, u_span),
        Shot("wire", T.beat("wire"), b_wire, u_wire),
        Shot("sponson", T.beat("sponson"), b_sponson, u_sponson),
        Shot("flers", T.beat("flers"), b_flers, u_flers),
        Shot("cross", T.beat("cross"), b_cross, u_cross),
        Shot("haig", T.beat("haig"), b_haig, u_haig),
        Shot("kick", T.beat("kick"), b_kick, u_kick),
    ]
