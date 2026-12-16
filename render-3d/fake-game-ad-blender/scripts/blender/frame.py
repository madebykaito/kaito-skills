import os as _os
BL = _os.environ.get('FGA_WORK', _os.getcwd()).replace(chr(92), '/')  # working folder (was a hard-coded sandbox path)
import bpy, sys, math, json, time, os
import numpy as np
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
F0, F1 = int(argv[0]), int(argv[1])
OUT = argv[2] if len(argv) > 2 else BL + '/frames'
SPP = int(argv[3]) if len(argv) > 3 else 0
RES = argv[4] if len(argv) > 4 else ''
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BL + '/scene.blend')
sc = bpy.context.scene
if SPP:
    sc.cycles.samples = SPP
if RES:
    w, h = RES.split('x'); sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
ST = BL + '/state/'
info = json.load(open(ST + 'world.json'))
TAU = math.tau
P = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)


def Bv(a):
    a = np.asarray(a, float)
    return np.stack([-a[..., 0], a[..., 2], a[..., 1]], -1)


def rot3(rx, ry, rz):
    """three.js Euler YXZ arrays -> Blender XYZ euler arrays."""
    rx, ry, rz = map(lambda v: np.asarray(v, float), (rx, ry, rz))
    n = rx.shape[0]
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    Rx = np.zeros((n, 3, 3)); Rx[:, 0, 0] = 1; Rx[:, 1, 1] = cx; Rx[:, 1, 2] = -sx; Rx[:, 2, 1] = sx; Rx[:, 2, 2] = cx
    Ry = np.zeros((n, 3, 3)); Ry[:, 1, 1] = 1; Ry[:, 0, 0] = cy; Ry[:, 0, 2] = sy; Ry[:, 2, 0] = -sy; Ry[:, 2, 2] = cy
    Rz = np.zeros((n, 3, 3)); Rz[:, 2, 2] = 1; Rz[:, 0, 0] = cz; Rz[:, 0, 1] = -sz; Rz[:, 1, 0] = sz; Rz[:, 1, 1] = cz
    R = P @ (Ry @ Rx @ Rz) @ P.T
    b = np.arcsin(np.clip(-R[:, 2, 0], -1, 1)); a = np.arctan2(R[:, 2, 1], R[:, 2, 2]); g = np.arctan2(R[:, 1, 0], R[:, 0, 0])
    return np.stack([a, b, g], -1)


def align_y(d):
    d = np.asarray(d, float); L = np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; d = d / L
    al = np.arcsin(np.clip(d[:, 2], -1, 1)); ga = np.arctan2(-d[:, 0], d[:, 1])
    return np.stack([al, np.zeros_like(al), ga], -1)


def set_points(ob, pos, attrs):
    me = ob.data
    me.clear_geometry()
    n = len(pos)
    if n:
        me.vertices.add(n); me.vertices.foreach_set('co', np.asarray(pos, np.float32).ravel())
    for name, (typ, arr) in attrs.items():
        if name in me.attributes:
            me.attributes.remove(me.attributes[name])
        a = me.attributes.new(name, typ, 'POINT')
        if n:
            key = {'INT': 'value', 'FLOAT': 'value', 'FLOAT_VECTOR': 'vector', 'FLOAT_COLOR': 'color'}[typ]
            dt = np.int32 if typ == 'INT' else np.float32
            a.data.foreach_set(key, np.asarray(arr, dt).ravel())
    me.update()


O = bpy.data.objects
cam = O['cam']; SOLD = O['SOLDIERS']; ZOMB = O['ZOMBIES']; FX = O['FX']; BOSS = O['BOSS']
bposes = [bpy.data.meshes[f'boss_pose{k:02d}'] for k in range(12)]
barrels = [(O[f'barrel{i:02d}'], O[f'num{i:02d}'], O[f'nsh{i:02d}']) for i in range(len(info['barrels']))]
picks = {int(o.name[4:]): o for o in O if o.name.startswith('pick')}
gates = [(O[f'gate{i:02d}'], [O[f'gateFrame{i:02d}'], O[f'gateTxt{i:02d}'], O[f'gateTxtO{i:02d}']]) for i in range(10)]
rockets = [O[f'rocket{i:02d}'] for i in range(40)]
xlights = [O[f'xl{i}'] for i in range(8)]
lasthp = [None] * len(barrels)


def apply(st):
    # camera
    p = Vector(Bv(st['cam']['p'])); l = Vector(Bv(st['cam']['l']))
    cam.location = p; cam.rotation_euler = (l - p).to_track_quat('-Z', 'Y').to_euler()
    # soldiers
    S = np.array(st['sold'], float).reshape(-1, 4)
    if len(S):
        w = S[:, 2]; bob = np.abs(np.sin(w)) * 0.06
        pos = Bv(np.stack([S[:, 0], bob, S[:, 1]], -1))
        k = (np.round(w / TAU * 12).astype(int) % 12) + (12 if st['rocket'] else 0)
        rot = np.stack([np.full(len(S), -0.05), np.sin(w) * 0.03, np.zeros(len(S))], -1)
        scl = np.repeat((1.07 * S[:, 3])[:, None], 3, 1)
    else:
        pos = np.zeros((0, 3)); k = np.zeros(0); rot = scl = np.zeros((0, 3))
    set_points(SOLD, pos, {'pidx': ('INT', k), 'rot': ('FLOAT_VECTOR', rot), 'scl': ('FLOAT_VECTOR', scl)})
    # zombies
    Z = np.array(st['zomb'], float).reshape(-1, 13)
    if len(Z):
        stt = Z[:, 0]; w = Z[:, 8]; walk = stt == 0
        x, y, z = Z[:, 1], Z[:, 2], Z[:, 3]
        y = np.where(walk, np.abs(np.sin(w)) * 0.07, y)
        rx = np.where(walk, Z[:, 9] * 0.45, Z[:, 4]); ry = np.where(walk, math.pi, Z[:, 5]); rz = np.where(walk, np.sin(w) * 0.08 + Z[:, 10] * 0.1, Z[:, 6])
        pos = Bv(np.stack([x, y, z], -1)); rot = rot3(rx, ry, rz)
        k = np.where(walk, np.round(w / TAU * 12).astype(int) % 12, 12)
        scl = np.repeat(Z[:, 7][:, None] * 1.0, 3, 1)
        flash = np.clip(1 - Z[:, 11] / 0.15, 0, 1) * (stt > 0)
        tint = (Z[:, 12] / 7.0 + 0.07)
    else:
        pos = rot = scl = np.zeros((0, 3)); k = flash = tint = np.zeros(0)
    set_points(ZOMB, pos, {'pidx': ('INT', k), 'rot': ('FLOAT_VECTOR', rot), 'scl': ('FLOAT_VECTOR', scl), 'flash': ('FLOAT', flash), 'tint': ('FLOAT', tint)})
    # boss
    bs = st.get('boss')
    if bs and not (bs['dead'] >= 0 and bs['dead'] > 1.1):
        BOSS.hide_render = False
        w = bs['w']; kk = int(round((w % TAU) / TAU * 12)) % 12
        BOSS.data = bposes[kk]
        bd = min(1.0, bs['dead'] / 0.8) if bs['dead'] >= 0 else 0.0
        BOSS.location = Vector(Bv([bs['x'], abs(math.sin(w)) * 0.22 - bd * 3.2, bs['z']]))
        e = rot3([-bd * 1.1], [math.pi], [math.sin(w) * 0.03])[0]
        BOSS.rotation_euler = tuple(e); BOSS.scale = (1.15,) * 3
        BOSS['dmg'] = float(bs['dmg']); BOSS['hitf'] = float(max(0.0, 1 - bs['hit'] / 0.12) * 0.8)
    else:
        BOSS.hide_render = True
    # rockets
    for i, o in enumerate(rockets):
        if i < len(st['rk']):
            r = st['rk'][i]; o.hide_render = False
            o.location = Vector(Bv(r[:3])); d = Vector(Bv(r[3:6]))
            o.rotation_quaternion = d.to_track_quat('Y', 'Z')
        else:
            o.hide_render = True
    # gates
    for (root, parts), g in zip(gates, st['gates']):
        root.location = Vector(Bv([g[2], 0, g[3]])); root.scale = (g[5],) * 3
        for pp in parts:
            pp.hide_render = not g[4]
    # barrels
    for i, ((ob, num, sh), b) in enumerate(zip(barrels, st['bar'])):
        alive = bool(b[0])
        ob.hide_render = not alive; num.hide_render = not alive; sh.hide_render = not alive
        if b[1] != lasthp[i]:
            num.data.body = str(b[1]); sh.data.body = str(b[1]); lasthp[i] = b[1]
        if i in picks:
            picks[i].hide_render = not (b[2] == 1)
    # ---------------- FX ----------------
    pos, idx, rot, scl, col, alpha, goo = [], [], [], [], [], [], []

    def add(p_, i_, r_, s_, c_, a_, g_=None):
        n = len(p_)
        if not n:
            return
        pos.append(p_); idx.append(i_); rot.append(r_); scl.append(s_); col.append(c_); alpha.append(a_); goo.append(np.zeros(n) if g_ is None else g_)
    lights = []
    for pool, additive in ((st['pa'], False), (st['pd'], True)):
        A = np.array(pool, float).reshape(-1, 10)
        if not len(A):
            continue
        fr = A[:, 5].astype(int)
        pp = Bv(A[:, :3]); size = A[:, 3]; rr = A[:, 4]
        hsh = (np.abs(A[:, 0] * 13.7 + A[:, 2] * 7.3) * 10).astype(int) % 2
        kind = np.where(fr == 0, 0 + hsh, np.where(fr == 1, 2 + hsh, 4))
        al_ = A[:, 9]
        rad = np.where(fr == 0, 0.25 * size * np.sqrt(np.clip(al_ * 1.3, 0.12, 1)), np.where(fr == 1, np.minimum(0.19 * size * np.power(np.clip(al_ / 0.55, 0.05, 1), 0.6), 2.0), np.minimum(0.2 * size, 1.3)))
        r3 = np.stack([rr, rr * 0.7 + 1.0, rr * 1.3], -1)
        cc = np.concatenate([A[:, 6:9], np.ones((len(A), 1))], 1)
        aa = A[:, 9] * np.where(fr == 1, 0.6, 1.0)
        keep = ~((fr == 1) & (aa < 0.05)) & ~((fr == 0) & (aa < 0.04))
        pp, kind, r3, rad, cc, aa, fr, size, A = pp[keep], kind[keep], r3[keep], rad[keep], cc[keep], aa[keep], fr[keep], size[keep], A[keep]
        add(pp, kind, r3, np.repeat(rad[:, None], 3, 1), cc, aa)
        if additive or True:
            m = (fr != 1)
            for j in np.where(m)[0]:
                lights.append((size[j] * size[j] * A[j, 9] * (1.0 if fr[j] == 2 else 0.35), pp[j], A[j, 6:9]))
    S_ = np.array(st['st'], float).reshape(-1, 12)
    if len(S_):
        p0 = Bv(S_[:, 0:3]); p1 = Bv(S_[:, 3:6]); d = p1 - p0; L = np.linalg.norm(d, axis=1)
        wv = S_[:, 6] * 0.55
        sc3 = S_[:, 7:10].copy(); wh = (sc3.min(1) > 0.98); sc3[wh] = (1.0, 0.62, 0.22)
        S_[:, 7:10] = sc3
        add(p0, np.full(len(S_), 5), align_y(d), np.stack([wv, np.maximum(L, 0.05), wv], -1), np.concatenate([S_[:, 7:10], np.ones((len(S_), 1))], 1), S_[:, 10], S_[:, 11])
    D = np.array(st['deb'], float).reshape(-1, 11)
    if len(D):
        add(Bv(D[:, :3]), np.full(len(D), 6), np.stack([-D[:, 3], D[:, 4], D[:, 3] * 0.5], -1), np.stack([D[:, 5], D[:, 7], D[:, 6]], -1), np.concatenate([D[:, 8:11], np.ones((len(D), 1))], 1), np.ones(len(D)))
    Fl = np.array(st['flat'], float).reshape(-1, 10)
    if len(Fl):
        Fl = Fl[Fl[:, 0] != 0]
    if len(Fl):
        pp = Bv(Fl[:, 1:4]); pp[:, 2] += 0.03
        add(pp, 7 + Fl[:, 0].astype(int), np.stack([np.zeros(len(Fl)), np.zeros(len(Fl)), Fl[:, 9]], -1), np.repeat((Fl[:, 4] * 0.5)[:, None], 3, 1),
            np.concatenate([Fl[:, 6:9], np.ones((len(Fl), 1))], 1), Fl[:, 5] * np.where(Fl[:, 0] == 0, 0.35, 1.0))
    if pos:
        set_points(FX, np.concatenate(pos), {'pidx': ('INT', np.concatenate(idx)), 'rot': ('FLOAT_VECTOR', np.concatenate(rot)), 'scl': ('FLOAT_VECTOR', np.concatenate(scl)),
                                             'col': ('FLOAT_COLOR', np.concatenate(col)), 'alpha': ('FLOAT', np.concatenate(alpha)), 'goo': ('FLOAT', np.concatenate(goo))})
    else:
        set_points(FX, np.zeros((0, 3)), {})
    # dynamic explosion lights
    lights.sort(key=lambda q: -q[0])
    for i, lo in enumerate(xlights):
        if i < len(lights) and lights[i][0] > 0.6:
            e, pp, c = lights[i]
            lo.location = Vector(pp) + Vector((0, 0, 0.8)); lo.data.energy = float(min(60000, 700 * e))
            lo.data.color = tuple(np.clip(c * 0.6 + 0.4 * np.array([1, 0.6, 0.25]), 0, 1))
            lo.hide_render = False
        else:
            lo.data.energy = 0; lo.hide_render = True


T0 = time.time()
for f in range(F0, F1):
    if os.path.exists(f'{OUT}/f{f:04d}.png'):
        continue
    st = json.load(open(ST + f'f{f:04d}.json'))
    apply(st)
    sc.frame_current = f
    sc.render.filepath = f'{OUT}/f{f:04d}.png'
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time() - t1:.1f}s total {time.time() - T0:.0f}s', flush=True)
