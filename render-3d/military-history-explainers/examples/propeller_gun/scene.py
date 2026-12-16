"""scene.py: "The Gun That Waited For Its Propeller" (1915 synchronized machine gun), the worked example.

15 shots, one per beat of script.md. Air shots: the plane stays put and the fields slide under it.
Workshop shots: the mechanism on test stands, slowed down, the cam and rod in orange, the red/green ring.
"""
import math

from mathutils import Vector

import bkit as K

Shot = K.Shot

FIELD_Z = -230.0      # fields this far below the plane
AIR_SPEED = 38.0      # m/s the fields slide past
GUN_R = 0.63          # where the gun's line crosses the propeller disc (metres above the hub)


# ---------------------------------------------------------------- shared builders
def air(ctx, markings="roundel_fr", wedges=False, sun_az=-55, trenches=False, field_z=FIELD_Z):
    K.sky_sun(az_deg=sun_az)
    m = K.fields_mat()
    f = K.mesh_obj("Fields", [(-20000, -20000, 0), (20000, -20000, 0), (20000, 20000, 0), (-20000, 20000, 0)], [(0, 1, 2, 3)], m)
    f.location = (0, 0, field_z)
    if trenches:
        # two zigzag front lines running across the flight path (the plane crosses them)
        for k, y in enumerate((70.0, 105.0)):
            tr = K.trench_lines(f"Trenches{k}", y0=-600, y1=600, x=0.0, z=0.3, zig=10.0, width=2.6, parent=f)
            tr.location = (0, y, 0.3)
            tr.rotation_euler = (0, 0, math.radians(90))
    P = K.monoplane("Plane", markings=markings, wedges=wedges)
    return P, f


def fly(fields, t, speed=AIR_SPEED):
    fields.location.y = -speed * t


def enemy(name, loc, markings="cross", scale=1.0, pitch=0.0):
    E = K.monoplane(name, markings=markings, gun=False, pilot_on=True)
    E["root"].location = loc
    E["root"].scale = (scale, scale, scale)
    E["root"].rotation_euler = (math.radians(pitch), 0, 0)
    return E


def aim_line(start, end, n=26, gap=0.45):
    """a dashed white line from the gun toward the target"""
    m = K.unlit("AimLine", "#ffffff", 2.0, alpha=0.75)
    s, e = Vector(start), Vector(end)
    objs = []
    for i in range(n):
        a, b = i / n, (i + 1 - gap) / n
        objs.append(K.strut(f"Aim{i}", s.lerp(e, a), s.lerp(e, b), r=0.02 + 0.06 * a, mat=m, segs=6))
    return objs


def rig(ctx, sync=True, wedges=False, prop_r=1.3):
    """the workshop test rig: engine + propeller on a stand, a gun above it, and (sync=True) the cam, shaft and rod"""
    K.shed("Shed", size=(9.0, 12.0, 4.2), window="back", win_center=(0.0, 2.05), win_size=(2.4, 1.7))
    hub = Vector((0, 0, 1.45))
    K.stand("EngineStand", height=1.05, width=0.9, depth=0.8, loc=(0, -0.15, 0))
    eng = K.rotary_engine("Engine", r=0.4, loc=(0, -0.1, hub.z))
    nose = K.empty("Nose", (0, 0.3, hub.z))
    prop = K.propeller("Prop", radius=prop_r, parent=nose, wedges=wedges, wedge_r=GUN_R)
    blur = K.prop_blur_disc("Blur", radius=prop_r, parent=nose)
    blur.hide_render = True
    gun_z = hub.z + GUN_R
    gun, muzzle = K.machine_gun("Gun", length=1.1, loc=(0, -0.62, gun_z))
    dark = K.mat("StandSteel", "#26272a", metal=0.7, rough=0.5)
    for sx in (-0.35, 0.35):
        K.strut(f"GunPost{sx}", (sx, -0.75, 0), (0.06 * (1 if sx > 0 else -1), -0.75, gun_z - 0.09), r=0.03, mat=dark)
    K.box("GunCradle", (0.24, 0.12, 0.05), loc=(0, -0.75, gun_z - 0.1), mat=dark)
    out = {"prop": prop, "blur": blur, "nose": nose, "gun": gun, "muzzle": muzzle, "hub": hub, "gun_z": gun_z}
    if sync:
        orange = K.mat("SyncOrange", "#f2861e", metal=0.25, rough=0.35)
        shaft = K.cyl("Shaft", r=0.035, depth=1.0, axis="Y", loc=(0, -0.75, hub.z), mat=K.mat_steel())
        stripe = K.box("ShaftMark", (0.02, 0.12, 0.075), loc=(0, -0.55, hub.z), mat=orange)
        cam = K.cam_disc("Cam", r=0.14, lobe=0.06, lobe_width_deg=55, thick=0.05, loc=(0, -1.0, hub.z), mat_=orange)
        rod = K.cyl("Rod", r=0.018, depth=gun_z - 0.08 - (hub.z + 0.14), loc=(0, -1.0, 0), mat=orange)
        K.box("RodGuide", (0.09, 0.07, 0.05), loc=(0, -1.0, hub.z + 0.32), mat=dark)
        K.stand("ShaftStand", height=hub.z - 0.04, width=0.5, depth=0.4, loc=(0, -1.25, 0))
        out.update({"cam": cam, "rod": rod, "shaft_mark": stripe, "rod_base": hub.z + 0.14})
    return out


def prop_angle(rate, t):
    return 2 * math.pi * rate * t


def set_prop(R, theta, fast=False):
    R["prop"].rotation_euler = (0, theta, 0)
    R["blur"].hide_render = not fast


def set_sync(R, theta):
    """cam turns with the propeller; its lobe lifts the rod when the blades are level (path clear)"""
    a = theta - math.pi / 2
    R["cam"].rotation_euler = (0, a, 0)
    R["shaft_mark"].rotation_euler = (0, theta, 0)
    R["shaft_mark"].location = (0.045 * math.sin(theta), -0.55, R["hub"].z + 0.045 * math.cos(theta))
    lift = K.cam_lift(a, r=0.14, lobe=0.06, lobe_width_deg=55)
    rod = R["rod"]
    length = rod.dimensions.z
    rod.location = (0, -1.0, R["rod_base"] + lift + length / 2)
    return lift


def clear_shots(rate, t0, t1):
    """times the gun fires: once per turn, when the blades are level"""
    out = []
    k = math.ceil((t0 * rate) - 0.25)
    while True:
        tt = (k + 0.25) / rate
        if tt > t1:
            break
        if tt >= t0:
            out.append(tt)
        k += 1
    return out


class Volley:
    """tracers leaving a muzzle at given times, flying along +Y"""

    def __init__(self, name, muzzle_pos, times, speed=9.0, length=0.5, reach=14.0, n=6, r=0.012):
        self.muzzle = Vector(muzzle_pos)
        self.times = times
        self.speed = speed
        self.reach = reach
        self.pool = [K.tracer(f"{name}{i}", length=length, r=r) for i in range(n)]
        self.flash = K.flash(name + "Flash", size=0.16, loc=self.muzzle)
        self.flash.scale = (0.001, 0.001, 0.001)

    def update(self, t):
        live = [tt for tt in self.times if 0 <= t - tt <= self.reach / self.speed]
        for i, tr in enumerate(self.pool):
            if i < len(live):
                d = (t - live[i]) * self.speed
                tr.hide_render = False
                tr.location = self.muzzle + Vector((0, d + 0.25, 0))
            else:
                tr.hide_render = True
        recent = [t - tt for tt in self.times if 0 <= t - tt < 0.07]
        s = 1.0 if recent else 0.001
        self.flash.scale = (s, s, s)


# ---------------------------------------------------------------- shots
def b_pov(ctx):
    P, f = air(ctx, markings="roundel_fr")
    K.hide_tree(P["pilot"])
    cam = K.Camera([(0.0, (0.2, 0.0, 1.0), (-0.02, 3.0, -0.25), 21), (1.0, (0.16, 0.15, 0.95), (-0.02, 3.0, -0.15), 23)], shake=0.004)
    enemy("Far", (-4, 90, 7), scale=1.0)
    return {"cam": cam, "P": P, "f": f}


def u_pov(S, t, u, ctx):
    fly(S["f"], t)
    K.spin(S["P"]["prop"], S["P"]["blur"], t, 20)
    S["cam"].update(u, t)


def b_aim(ctx):
    P, f = air(ctx, markings="roundel_fr")
    E = enemy("Enemy", (2.5, 38.0, 2.2))
    line = aim_line(Vector((0, 1.0, 0.63)), Vector((2.5, 37.0, 2.4)))
    cam = K.Camera([(0.0, (1.8, -9.5, 3.0), (0.4, 4.0, 0.6), 26), (0.5, (6.2, 0.2, 3.0), (0.0, 0.4, 0.3), 28),
                    (1.0, (5.2, 6.5, 2.2), (0.0, 0.5, 0.3), 30)], shake=0.02)
    return {"cam": cam, "P": P, "f": f, "E": E, "line": line}


def u_aim(S, t, u, ctx):
    fly(S["f"], t)
    K.spin(S["P"]["prop"], S["P"]["blur"], t, 20)
    K.spin(S["E"]["prop"], S["E"]["blur"], t, 20)
    show = K.ramp(t, ctx.T.word("pointing"), ctx.T.word("pointing") + 0.4)
    for i, o in enumerate(S["line"]):
        o.hide_render = (i / len(S["line"])) > show
    S["cam"].update(u, t)


def b_risk(ctx):
    P, f = air(ctx, markings="roundel_fr")
    t_hit = ctx.T.word("apart")
    sh = K.Shards("Chips", origin=(0.08, 1.5, GUN_R), n=24, kind="wood", speed=2.2, spread=0.9, direction=(0.6, 0.3, 0.6), size=0.06)
    sp = K.Shards("Spark", origin=(0.0, 1.5, GUN_R), n=10, kind="spark", speed=3.0, spread=1.0, direction=(0, -0.5, 0.5), size=0.04)
    tr = K.tracer("RiskTracer", length=0.25, r=0.01)
    cam = K.Camera([(0.0, (1.55, 2.75, 1.3), (0.0, 1.25, 0.62), 30), (1.0, (1.3, 2.45, 1.2), (0.0, 1.3, 0.62), 34)], shake=0.01)
    return {"cam": cam, "P": P, "f": f, "chips": sh, "sparks": sp, "tr": tr, "t_hit": t_hit}


def u_risk(S, t, u, ctx):
    fly(S["f"], t, speed=6.0)
    th = S["t_hit"]
    # slow motion: the blade comes round to the top just as the bullet arrives
    theta = 2 * math.pi * 0.35 * (t - th)
    S["P"]["prop"].rotation_euler = (0, theta, 0)
    S["P"]["blur"].hide_render = True
    d = (t - (th - 0.45)) * 1.6
    tr = S["tr"]
    tr.hide_render = not (0 <= d <= 0.72)
    tr.location = (0, 0.8 + d, GUN_R)
    S["chips"].update(t, th, gravity=3.0, life=2.0)
    S["sparks"].update(t, th, gravity=2.0, life=0.5)
    S["cam"].update(u, t)


def b_garros(ctx):
    P, f = air(ctx, markings="roundel_fr", wedges=True)
    cam = K.Camera([(0.0, (0.28, -0.25, 1.22), (0.0, 1.5, 0.58), 26), (1.0, (0.22, 0.05, 1.12), (0.0, 1.5, 0.6), 30)], shake=0.006)
    return {"cam": cam, "P": P, "f": f}


def u_garros(S, t, u, ctx):
    fly(S["f"], t, speed=10)
    S["P"]["prop"].rotation_euler = (0, 0.22 * math.sin(0.9 * t), 0)
    S["P"]["blur"].hide_render = True
    S["cam"].update(u, t)


def b_bounce(ctx):
    P, f = air(ctx, markings="roundel_fr", wedges=True)
    t0, t1 = ctx.T.beat("bounce"), ctx.T.beat_end("bounce")
    rate = 0.22
    tmid = (t0 + t1) / 2
    shots, hits = [], []
    first = tmid - 0.76 / 2.2
    k = -int((first - (t0 - 0.4)) / 0.3)
    while True:
        tt = first + k * 0.3
        if tt > t1:
            break
        shots.append(tt)
        arrive = tt + 0.76 / 2.2
        dev = (math.degrees(2 * math.pi * rate * (arrive - tmid)) + 90) % 180 - 90
        if abs(dev) < 13:
            hits.append(arrive)
        k += 1
    sparks = [K.Shards(f"Sp{i}", origin=(0.0, 1.47, GUN_R), n=9, kind="spark", speed=2.6, spread=0.8, direction=(1 if i % 2 else -1, -0.6, 0.3), size=0.05, seed=i + 3) for i in range(len(hits))]
    bullets = [K.bullet(f"B{i}", scale=2.2) for i in range(len(shots))]
    cam = K.Camera([(0.0, (0.95, 0.75, 0.98), (0.0, 1.42, 0.62), 38), (1.0, (0.8, 0.9, 0.92), (0.0, 1.45, 0.63), 42)], shake=0.006)
    return {"cam": cam, "P": P, "f": f, "rate": rate, "tmid": tmid, "shots": shots, "hits": hits, "sparks": sparks, "bullets": bullets}


def u_bounce(S, t, u, ctx):
    fly(S["f"], t, speed=5)
    S["P"]["prop"].rotation_euler = (0, 2 * math.pi * S["rate"] * (t - S["tmid"]), 0)
    S["P"]["blur"].hide_render = True
    for b, ts in zip(S["bullets"], S["shots"]):
        d = (t - ts) * 2.2
        arrive = ts + 0.76 / 2.2
        hit = any(abs(arrive - h) < 1e-6 for h in S["hits"])
        if d < 0 or (not hit and d > 3.0):
            b.hide_render = True
            for c in b.children:
                c.hide_render = True
            continue
        vis = True
        if hit and d > 0.76:
            # ricochet sideways and up
            dd = d - 0.76
            p = Vector((0.9 * dd, 1.47 - 0.4 * dd, GUN_R + 0.5 * dd))
            vis = dd < 1.2
        else:
            p = Vector((0, 0.82 + d, GUN_R))
        b.location = p
        for c in b.children:
            c.hide_render = not vis
    for sp, h in zip(S["sparks"], S["hits"]):
        sp.update(t, h, gravity=2.5, life=0.45)
    S["cam"].update(u, t)


def b_kills(ctx):
    P, f = air(ctx, markings="roundel_fr", wedges=True)
    E = enemy("Victim", (0.4, 30, 1.4))
    smoke = K.Smoke("VSmoke", n=24, size=0.45, opacity=0.7)
    t0 = ctx.T.beat("kills")
    V = Volley("KV", (0, 0.8, 0.64), [t0 - 0.4 + k * 0.1 for k in range(14)], speed=45.0, length=1.3, reach=30, n=10, r=0.02)
    cam = K.Camera([(0.0, (2.8, -7.5, 2.6), (0.6, 14.0, 0.4), 28), (1.0, (2.4, -8.5, 2.2), (1.2, 16.0, -1.2), 28)], shake=0.02)
    return {"cam": cam, "P": P, "f": f, "E": E, "smoke": smoke, "t0": t0, "V": V, "hit": t0 + 0.6}


def u_kills(S, t, u, ctx):
    fly(S["f"], t)
    K.spin(S["P"]["prop"], S["P"]["blur"], t, 20)
    K.spin(S["E"]["prop"], S["E"]["blur"], t, 20)
    dt = max(0.0, t - S["hit"])
    e = S["E"]["root"]

    def epos(tt):
        d = max(0.0, tt - S["hit"])
        return Vector((0.4 + 0.8 * d, 30 - 2.5 * d, 1.4 - 1.6 * d ** 1.4))
    e.location = epos(t)
    e.rotation_euler = (math.radians(-22 * min(1.0, dt)), math.radians(40 * dt), 0)
    S["V"].update(t)
    S["smoke"].update(t, lambda tt: epos(tt) + Vector((0, 0.8, 0.1)), S["hit"], rate=14, life=1.3, drift=(0, -26, 0.8))
    S["cam"].update(u, t)


def b_down(ctx):
    P, f = air(ctx, markings="roundel_fr", wedges=True, trenches=True, field_z=-60.0)
    smoke = K.Smoke("Smoke", n=40, size=0.35, hex_color="#4a4a4a", opacity=0.65)
    cam = K.Camera([(0.0, (-7.0, -9.0, 2.2), (0.0, 4.0, -2.0), 26), (1.0, (-6.0, -6.5, 0.8), (0.0, 6.0, -3.0), 26)], shake=0.025)
    return {"cam": cam, "P": P, "f": f, "smoke": smoke, "t0": ctx.T.beat("down"), "t1": ctx.T.beat_end("down")}


def u_down(S, t, u, ctx):
    dt = t - S["t0"]
    S["f"].location = (0, -26.0 * dt, -60.0 + 44.0 * K.smooth(u))
    S["P"]["root"].rotation_euler = (math.radians(-9), math.radians(4 * math.sin(dt * 1.3)), 0)
    S["P"]["prop"].rotation_euler = (0, 2 * math.pi * max(0.0, 1.2 - 0.6 * dt) * dt, 0)
    S["P"]["blur"].hide_render = True
    S["smoke"].update(t, lambda tt: (0.0, 1.0, 0.1), S["t0"] - 2.0, rate=14, life=2.6, drift=(0.0, -9.0, 0.9))
    S["cam"].update(u, t)


def b_copy(ctx):
    R = rig(ctx, sync=False, wedges=True)
    cam = K.Camera([(0.0, (3.0, -2.6, 2.3), (0.0, 0.6, 1.5), 22), (1.0, (2.2, -1.2, 2.2), (0.0, 0.4, 1.75), 26)], shake=0.012)
    return {"cam": cam, "R": R}


def u_copy(S, t, u, ctx):
    S["R"]["prop"].rotation_euler = (0, math.radians(12) + 0.15 * t, 0)
    S["cam"].update(u, t)


def b_fail(ctx):
    R = rig(ctx, sync=False, wedges=True)
    t_hit = ctx.T.word("hits", beat="fail") - 0.25
    sp = K.Shards("Steel", origin=(0.0, 0.27, R["gun_z"]), n=14, kind="steel", speed=2.4, spread=0.9, direction=(0.4, 0.6, 0.4), size=0.035)
    ch = K.Shards("Chip", origin=(0.0, 0.3, R["gun_z"] + 0.2), n=30, kind="wood", speed=2.2, spread=1.1, direction=(-0.2, 0.8, 0.5), size=0.07, seed=8)
    sk = K.Shards("Spk", origin=(0.0, 0.25, R["gun_z"]), n=12, kind="spark", speed=3.0, spread=1.0, direction=(0, -0.4, 0.4), size=0.05, seed=5)
    b = K.bullet("Bul", scale=2.5)
    cam = K.Camera([(0.0, (1.7, -0.95, 2.45), (0.0, 0.3, 2.0), 30), (1.0, (1.5, -0.7, 2.35), (0.0, 0.3, 2.05), 34)], shake=0.008)
    return {"cam": cam, "R": R, "t_hit": t_hit, "sp": sp, "ch": ch, "sk": sk, "b": b}


def u_fail(S, t, u, ctx):
    R = S["R"]
    th = S["t_hit"]
    R["prop"].rotation_euler = (0, 0.25 * (t - th), 0)
    b = S["b"]
    d = (t - th) * 2.0
    vis = -0.8 <= d <= 0.0
    b.location = (0, 0.27 + d, R["gun_z"])
    for c in b.children:
        c.hide_render = not vis
    # the wedge on the top blade breaks off at the hit
    for ob in R["prop"].children_recursive:
        if ob.name.startswith("Prop_wedge0") or ob.name.startswith("Prop_blade0"):
            ob.hide_render = t >= th
    S["sp"].update(t, th, gravity=4.0, life=1.6)
    S["ch"].update(t, th, gravity=4.0, life=1.6)
    S["sk"].update(t, th, gravity=2.0, life=0.4)
    S["cam"].update(u, t)


def b_flip(ctx):
    R = rig(ctx, sync=True)
    cam = K.Camera([(0.0, (3.6, 2.6, 1.9), (0.0, -0.3, 1.6), 26), (1.0, (2.9, -2.4, 2.3), (0.0, -0.4, 1.7), 28)], shake=0.015)
    return {"cam": cam, "R": R}


def u_flip(S, t, u, ctx):
    theta = prop_angle(0.45, t)
    set_prop(S["R"], theta)
    set_sync(S["R"], theta)
    S["cam"].update(u, t)


def b_cam(ctx):
    R = rig(ctx, sync=True)
    cam = K.Camera([(0.0, (0.95, -1.95, 1.85), (0.0, -0.9, 1.55), 30), (0.6, (0.9, -1.8, 2.05), (0.0, -0.95, 1.8), 30),
                    (1.0, (0.85, -1.6, 2.35), (0.0, -0.9, 1.95), 30)], shake=0.006)
    return {"cam": cam, "R": R}


def u_cam(S, t, u, ctx):
    theta = prop_angle(0.4, t)
    set_prop(S["R"], theta)
    set_sync(S["R"], theta)
    S["cam"].update(u, t)


def b_rod(ctx):
    R = rig(ctx, sync=True)
    ring, red = K.ring_overlay("Ring", R=GUN_R, width=0.035, blocked=((76, 104), (256, 284)), loc=(0, 0.36, R["hub"].z))
    mk = K.sphere("Marker", r=0.035, loc=(0, 0.37, R["gun_z"]), mat=K.unlit("MarkerW", "#ffffff", 4.0))
    t0, t1 = ctx.T.beat("rod"), ctx.T.beat_end("rod")
    rate = 0.5
    V = Volley("V", (0, 0.13, R["gun_z"] + 0.01), clear_shots(rate, t0, t1), speed=5.0, length=0.45, reach=6)
    cam = K.Camera([(0.0, (1.7, 2.6, 2.0), (0.0, 0.2, 1.7), 34), (1.0, (0.9, 2.7, 1.85), (0.0, 0.2, 1.75), 38)], shake=0.008)
    return {"cam": cam, "R": R, "red": red, "V": V, "rate": rate}


def u_rod(S, t, u, ctx):
    theta = prop_angle(S["rate"], t)
    set_prop(S["R"], theta)
    set_sync(S["R"], theta)
    S["red"].rotation_euler = (0, 0, -theta)
    S["V"].update(t)
    S["cam"].update(u, t)


def b_gap(ctx):
    R = rig(ctx, sync=True)
    t0, t1 = ctx.T.beat("gap"), ctx.T.beat_end("gap")
    rate = 3.0
    V = Volley("G", (0, 0.13, R["gun_z"] + 0.01), clear_shots(rate, t0 - 1, t1), speed=7.0, length=0.6, reach=8, n=12)
    cam = K.Camera([(0.0, (0.25, -1.9, 2.25), (0.0, 3.0, 2.0), 30), (0.65, (0.15, -0.6, 2.15), (0.0, 4.0, 2.0), 28),
                    (1.0, (0.1, 2.6, 2.1), (0.0, 8.0, 2.2), 24)], shake=0.01)
    return {"cam": cam, "R": R, "V": V, "rate": rate}


def u_gap(S, t, u, ctx):
    theta = prop_angle(S["rate"], t)
    set_prop(S["R"], theta)
    set_sync(S["R"], theta)
    S["V"].update(t)
    S["cam"].update(u, t)
    near = abs(S["cam"].ob.location.y - 0.3) < 0.25
    for ob in [S["R"]["prop"]] + list(S["R"]["prop"].children_recursive):
        ob.hide_render = near


def b_scourge(ctx):
    P, f = air(ctx, markings="cross")
    E = enemy("Allied", (-1.5, 30.0, 2.0), markings="roundel_fr")
    t0, t1 = ctx.T.beat("scourge"), ctx.T.beat_end("scourge")
    times = [t0 + 0.6 + k * 0.11 for k in range(int((t1 - t0 - 1.2) / 0.11))]
    times = [x for i, x in enumerate(times) if (i // 6) % 2 == 0]
    V = Volley("S", (0, 0.8, 0.64), times, speed=55.0, length=1.4, reach=60, n=10, r=0.02)
    cam = K.Camera([(0.0, (3.2, -7.5, 2.2), (-0.3, 12.0, 0.8), 30), (1.0, (2.0, -6.0, 1.7), (-0.8, 16.0, 1.2), 32)], shake=0.02)
    return {"cam": cam, "P": P, "f": f, "E": E, "V": V}


def u_scourge(S, t, u, ctx):
    fly(S["f"], t)
    K.spin(S["P"]["prop"], S["P"]["blur"], t, 20)
    K.spin(S["E"]["prop"], S["E"]["blur"], t, 20)
    S["E"]["root"].location = (-1.5 + 0.6 * math.sin(t * 0.8), 30.0, 2.0 + 0.4 * math.sin(t * 1.1))
    S["E"]["root"].rotation_euler = (0, math.radians(10 * math.sin(t * 0.8)), 0)
    S["V"].update(t)
    S["cam"].update(u, t)


def b_kick(ctx):
    P, f = air(ctx, markings="cross")
    K.hide_tree(P["pilot"])
    t0, t1 = ctx.T.beat("kick"), ctx.T.beat_end("kick")
    times = [t0 + 0.4 + k * 0.12 for k in range(int((t1 - t0) / 0.12))]
    V = Volley("K", (0, 0.8, 0.64), times, speed=40.0, length=1.2, reach=40, n=10, r=0.018)
    cam = K.Camera([(0.0, (0.0, -1.2, 1.02), (0.0, 9.0, 0.72), 18), (1.0, (0.0, -1.45, 1.1), (0.0, 9.0, 0.7), 17)], shake=0.005)
    return {"cam": cam, "P": P, "f": f, "V": V}


def u_kick(S, t, u, ctx):
    fly(S["f"], t)
    K.spin(S["P"]["prop"], S["P"]["blur"], t, 20)
    S["V"].update(t)
    S["cam"].update(u, t)


def shots(T):
    return [
        Shot("pov", 0.0, b_pov, u_pov),
        Shot("aim", T.beat("aim"), b_aim, u_aim),
        Shot("risk", T.beat("risk"), b_risk, u_risk),
        Shot("garros", T.beat("garros"), b_garros, u_garros),
        Shot("bounce", T.beat("bounce"), b_bounce, u_bounce),
        Shot("kills", T.beat("kills"), b_kills, u_kills),
        Shot("down", T.beat("down"), b_down, u_down),
        Shot("copy", T.beat("copy"), b_copy, u_copy, world="dark"),
        Shot("fail", T.beat("fail"), b_fail, u_fail, world="dark"),
        Shot("flip", T.beat("flip"), b_flip, u_flip, world="dark"),
        Shot("cam", T.beat("cam"), b_cam, u_cam, world="dark"),
        Shot("rod", T.beat("rod"), b_rod, u_rod, world="dark"),
        Shot("gap", T.beat("gap"), b_gap, u_gap, world="dark"),
        Shot("scourge", T.beat("scourge"), b_scourge, u_scourge),
        Shot("kick", T.beat("kick"), b_kick, u_kick),
    ]
