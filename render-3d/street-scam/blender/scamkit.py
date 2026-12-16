"""scamkit: the Blender library for 3D "street scam explainer" shorts.

Realistic rigged people (Microsoft Rocketbox avatars, MIT licence) acting out a tourist scam on a clean
"void" stage: soft blue sky, glossy teal floor with a white grid, one landmark in the distance.

    import sys, importlib; sys.path.insert(0, r"K/blender"); import scamkit as sk; sk = importlib.reload(sk)
    sk.new_scene(fps=24)
    sk.stage(); sk.landmark("eiffel", at=(6, 48))
    guy = sk.person("Male_Adult_14", "scammer", at=(0.35, 0), face=200, shirt_text="ZeckFelms")
    her = sk.person("Female_Adult_05", "tourist", at=(-0.35, 0.05), face=20)
    guy.pose(1, "down"); guy.pose(30, "offer", side="R"); guy.talk(30, 70); her.look(1, guy.head())
    sk.shot("s01_wide", 1, 48, *sk.wide(guy, her))
    sk.look_dev(); sk.check_cams()

Everything takes frames (int). Directions for poses are in the CHARACTER's space: +x = their left, -y = their front, +z = up.
API reference: references/blender.md
"""
import bpy, bmesh, math, os, random, glob
from mathutils import Vector, Matrix, Quaternion, Euler

S = lambda: bpy.context.scene
AVATAR_DIRS = [os.environ.get("ROCKETBOX", ""), os.path.expanduser("~/rocketbox"), os.path.expanduser("~/Microsoft-Rocketbox"),
               os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "avatars")]


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


def upd():
    bpy.context.view_layer.update()

# ───────────────────────── scene + look ─────────────────────────

def new_scene(fps=24, res=(1080, 1920), clear=True):
    if clear:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    s = S()
    s.render.fps = fps
    s.render.resolution_x, s.render.resolution_y = res
    s.frame_start = 1
    return s


def look_dev(engine="CYCLES", samples=24, motion_blur=True, exposure=0.0):
    """Render settings for the clean, bright explainer look."""
    s = S()
    s.render.engine = "CYCLES" if engine.upper() == "CYCLES" else "BLENDER_EEVEE"
    if s.render.engine == "CYCLES":
        s.cycles.samples = samples
        s.cycles.use_denoising = True
        s.cycles.max_bounces = 6
        s.cycles.blur_glossy = 1.0
    else:
        s.eevee.taa_render_samples = max(16, samples)
    s.render.use_motion_blur = motion_blur
    s.render.motion_blur_shutter = 0.35
    try:
        s.view_settings.view_transform = "AgX"
        s.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    s.view_settings.exposure = exposure


def mat(name, color="#cccccc", rough=0.5, metal=0.0, emit=None, strength=1.0, alpha=1.0, coat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hexrgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(emit)
        b.inputs["Emission Strength"].default_value = strength
    return m


def link(o, coll=None):
    (coll or S().collection).objects.link(o)
    return o

# ───────────────────────── the void stage ─────────────────────────

def stage(sky_top="#4F6FE0", sky_horizon="#EEF2FF", floor="#3AA6C8", grid="#FFFFFF", cell=2.0, line=0.035, sun=3.2, sun_dir=(-35, 50)):
    """Soft blue gradient sky, glossy teal floor with a white grid, warm sun + sky fill. Returns the floor."""
    s = S()
    w = bpy.data.worlds.new("sky"); s.world = w; w.use_nodes = True
    nt = w.node_tree; n = nt.nodes; L = nt.links
    bg = n["Background"]
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ")
    mr = n.new("ShaderNodeMapRange"); ramp = n.new("ShaderNodeValToRGB")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], mr.inputs[0])
    mr.inputs["From Min"].default_value = -0.05; mr.inputs["From Max"].default_value = 0.75
    L.new(mr.outputs[0], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = hexrgb(sky_horizon); ramp.color_ramp.elements[1].color = hexrgb(sky_top)
    ramp.color_ramp.interpolation = "EASE"
    L.new(ramp.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0

    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    fl = bpy.context.active_object; fl.name = "floor"
    m = bpy.data.materials.new("floor"); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; L = nt.links
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])

    def gridline(axis):
        d = n.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = cell
        L.new(sep.outputs[axis], d.inputs[0])
        fr = n.new("ShaderNodeMath"); fr.operation = "PINGPONG"; fr.inputs[1].default_value = 0.5
        L.new(d.outputs[0], fr.inputs[0])
        lt = n.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = line / cell
        L.new(fr.outputs[0], lt.inputs[0])
        return lt
    gx, gy = gridline("X"), gridline("Y")
    mx = n.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L.new(gx.outputs[0], mx.inputs[0]); L.new(gy.outputs[0], mx.inputs[1])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(mx.outputs[0], mix.inputs["Factor"])
    mix.inputs[6].default_value = hexrgb(floor); mix.inputs[7].default_value = hexrgb(grid)
    L.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.25
    fl.data.materials.append(m)

    sl = bpy.data.lights.new("sun", "SUN"); sl.energy = sun; sl.angle = math.radians(4); sl.color = (1.0, 0.96, 0.9)
    so = link(bpy.data.objects.new("sun", sl))
    so.rotation_euler = (math.radians(sun_dir[1]), 0, math.radians(sun_dir[0]))
    return fl


def landmark(kind="eiffel", at=(6, 48), height=None, rot=0.0, color="#B9BCC2"):
    """Distant landmark: eiffel | clocktower | arch | obelisk. at=(x, y) on the floor. Returns the root empty."""
    root = link(bpy.data.objects.new(f"landmark_{kind}", None)); root.location = (at[0], at[1], 0); root.rotation_euler[2] = math.radians(rot)
    m = mat(f"lm_{kind}", color, rough=0.55, metal=0.25)

    def child(o):
        o.parent = root; o.data.materials.append(m); return o

    if kind == "eiffel":
        h = height or 46.0
        # tapered square tube, stacked, wireframed into a lattice
        segs = [(0.0, 0.30, 10.0, 5.6), (0.30, 0.62, 5.6, 2.6), (0.62, 0.97, 2.6, 0.9)]
        for i, (z0, z1, w0, w1) in enumerate(segs):
            bm = bmesh.new()
            nz = 7 if i else 5
            rings = []
            for k in range(nz + 1):
                u = k / nz; z = h * (z0 + (z1 - z0) * u)
                ww = (w0 + (w1 - w0) * (u ** (0.8 if i == 0 else 1.0))) * (h / 46) / 2
                rings.append([bm.verts.new((sx * ww, sy * ww, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            for a, b in zip(rings, rings[1:]):
                for j in range(4):
                    bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]))
            me = bpy.data.meshes.new(f"eiffel_{i}"); bm.to_mesh(me); bm.free()
            o = link(bpy.data.objects.new(f"eiffel_{i}", me)); child(o)
            sub = o.modifiers.new("sub", "SUBSURF"); sub.subdivision_type = "SIMPLE"; sub.levels = sub.render_levels = 2 if i < 2 else 1
            wf = o.modifiers.new("wf", "WIREFRAME"); wf.thickness = 0.16 * h / 46; wf.use_even_offset = True
        for z, wd in ((0.30, 7.2), (0.62, 3.6)):  # platforms
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, h * z)); o = bpy.context.active_object
            o.scale = (wd * h / 46, wd * h / 46, 0.9 * h / 46); child(o); o.location = (0, 0, h * z)
        bpy.ops.mesh.primitive_cone_add(radius1=0.35 * h / 46, depth=0.05 * h, location=(0, 0, h * 0.995)); child(bpy.context.active_object)
        # arches between the legs
        for r in (0, 90):
            bpy.ops.mesh.primitive_torus_add(major_radius=3.4 * h / 46, minor_radius=0.25 * h / 46, location=(0, 0, 0.11 * h), rotation=(math.radians(90), 0, math.radians(r)))
            child(bpy.context.active_object)
    elif kind == "clocktower":
        h = height or 40.0
        for z, wd, hh in ((0, 7, 0.62), (0.62, 8.2, 0.16), (0.78, 6, 0.08)):
            bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object
            o.scale = (wd, wd, h * hh); o.location = (0, 0, h * (z + hh / 2)); child(o)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=4.4, depth=h * 0.2, location=(0, 0, h * 0.96), rotation=(0, 0, math.radians(45))); child(bpy.context.active_object)
        cm = mat("clockface", "#F4F1E8", rough=0.4, emit="#FFF6D8", strength=0.4)
        for a in range(4):
            ang = a * math.pi / 2
            bpy.ops.mesh.primitive_cylinder_add(radius=2.8, depth=0.2, location=(4.2 * math.sin(ang), -4.2 * math.cos(ang), h * 0.7), rotation=(math.radians(90), 0, ang))
            o = bpy.context.active_object; o.parent = root; o.data.materials.append(cm)
    elif kind == "arch":
        h = height or 26.0
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object
            o.scale = (9, 11, h * 0.8); o.location = (sx * 9.5, 0, h * 0.4); child(o)
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object
        o.scale = (28, 11, h * 0.3); o.location = (0, 0, h * 0.85); child(o)
    elif kind == "obelisk":
        h = height or 24.0
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object; o.scale = (2.4, 2.4, h); o.location = (0, 0, h / 2); child(o)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.7, depth=2.2, location=(0, 0, h + 1.1), rotation=(0, 0, math.radians(45))); child(bpy.context.active_object)
    return root

# ───────────────────────── people ─────────────────────────

ARM = ("UpperArm", "Forearm", "Hand")
POSES = {  # side L directions (character space: +x their left, -y their front, +z up); R mirrors x
    "down":   [(0.16, 0.02, -1), (0.06, -0.22, -1), (0.0, -0.12, -1)],
    "relaxed": [(0.2, -0.05, -1), (0.1, -0.55, -0.85), (0.02, -0.7, -0.7)],
    "offer":  [(0.12, -0.32, -1), (-0.1, -1, 0.12), (-0.05, -1, 0.05)],
    "give":   [(0.05, -0.75, -0.6), (-0.05, -1, 0.05), (0, -1, 0)],
    "stop":   [(0.45, -0.35, -0.75), (0.05, -0.35, 1), (0, -0.1, 1)],
    "wave":   [(0.85, -0.15, -0.1), (0.15, -0.15, 1), (0.05, 0.0, 1)],
    "point":  [(0.1, -0.95, -0.2), (0.0, -1, 0.02), (0.0, -1, 0.0)],
    "shrug":  [(0.35, -0.05, -1), (0.75, -0.65, 0.12), (0.6, -0.5, 0.5)],
    "explain": [(0.18, -0.25, -1), (0.25, -0.95, 0.25), (0.25, -0.9, 0.3)],
    "demand": [(0.1, -0.45, -0.9), (0.0, -1, 0.3), (0.0, -1, 0.15)],
    "hip":    [(0.75, 0.25, -0.7), (-0.55, -0.2, -0.7), (-0.4, 0.05, -0.6)],
    "chest":  [(0.25, -0.15, -1), (-0.75, -0.55, 0.35), (-0.6, -0.4, 0.55)],
    "up":     [(0.25, -0.05, 1), (0.1, 0.0, 1), (0.05, 0.0, 1)],
    "hold":   [(0.1, -0.2, -1), (-0.05, -1, 0.25), (-0.05, -1, 0.3)],   # holding something in front
    "shoulder": [(0.25, -0.2, -1), (-0.35, -0.25, 1), (-0.3, 0.2, 1)],  # hand at own shoulder (shouldering a load)
}
TWIST = {"offer": 90, "give": 90, "demand": 90, "shrug": 90, "explain": 45}   # palm up for these (degrees about the hand axis)
VIS = ["AA_VI_10_aa", "AA_VI_13_O", "AA_VI_11_E", "AA_VI_14_U", "AA_VI_01_PP", "AA_VI_02_FF", "AA_VI_07_SS", "AA_VI_12_I", "AA_VI_08_nn"]
EXPR = {
    "neutral": {},
    "smile": {"AK_44_MouthSmileLeft": 0.7, "AK_45_MouthSmileRight": 0.7, "AK_07_CheekSquintLeft": 0.3, "AK_08_CheekSquintRight": 0.3},
    "grin": {"AK_44_MouthSmileLeft": 1, "AK_45_MouthSmileRight": 1, "AK_25_JawOpen": 0.15, "AK_19_EyeSquintLeft": 0.3, "AK_20_EyeSquintRight": 0.3},
    "shock": {"AK_21_EyeWideLeft": 0.9, "AK_22_EyeWideRight": 0.9, "AK_03_BrowInnerUp": 0.8, "AK_04_BrowOuterUpLeft": 0.6, "AK_05_BrowOuterUpRight": 0.6, "AK_25_JawOpen": 0.35},
    "angry": {"AK_01_BrowDownLeft": 0.9, "AK_02_BrowDownRight": 0.9, "AK_36_MouthPressLeft": 0.5, "AK_37_MouthPressRight": 0.5, "AK_19_EyeSquintLeft": 0.4, "AK_20_EyeSquintRight": 0.4},
    "worried": {"AK_03_BrowInnerUp": 0.9, "AK_30_MouthFrownLeft": 0.5, "AK_31_MouthFrownRight": 0.5},
    "smug": {"AK_44_MouthSmileLeft": 0.8, "AK_01_BrowDownLeft": 0.3, "AK_19_EyeSquintLeft": 0.4},
}


def find_avatar(name):
    """Path to a Rocketbox avatar FBX (the _facial version when present). name like 'Male_Adult_14' or a path."""
    if os.path.exists(name):
        return name
    for d in AVATAR_DIRS:
        if not d:
            continue
        hits = glob.glob(os.path.join(d, "**", name, "Export", f"{name}_facial.fbx"), recursive=True) or \
               glob.glob(os.path.join(d, "**", name, "Export", f"{name}.fbx"), recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(f"avatar {name} not found. Run fetch_avatars.py {name} (or set ROCKETBOX=/path/to/Microsoft-Rocketbox)")


class Person:
    def __init__(self, arm, meshes, root, name):
        self.arm, self.meshes, self.root, self.name = arm, meshes, root, name
        self.pb = arm.pose.bones
        self.body = max(meshes, key=lambda m: len(m.data.vertices))
        self._ik = {}
        for p in self.pb:
            p.rotation_mode = "QUATERNION"

    # world-space helpers
    def bone_pos(self, bone, frame=None, tail=False):
        if frame is not None:
            S().frame_set(frame)
        p = self.pb[bone]
        return self.arm.matrix_world @ (p.tail if tail else p.head)

    def head(self, frame=None):
        return self.bone_pos("Bip01 Head", frame) + self._dir((0, -0.03, 0.1))

    def eyes(self, frame=None):
        return (self.bone_pos("Bip01 LEye", frame) + self.bone_pos("Bip01 REye", frame)) / 2

    def chest(self, frame=None):
        return self.bone_pos("Bip01 Spine2", frame) + self._dir((0, -0.05, 0.08))

    def hand(self, side="R", frame=None):
        return self.bone_pos(f"Bip01 {side} Hand", frame) + self._dir((0, 0, -0.06))

    def feet(self):
        return self.root.matrix_world.translation.copy()

    def front(self):
        return self._dir((0, -1, 0)).normalized()

    def _dir(self, v):
        return self.root.matrix_world.to_3x3() @ Vector(v)

    # posing
    def _aim(self, bone, world_dir, twist=0.0):
        upd()
        p = self.pb[bone]
        kids = [c for c in p.children if not any(c.name.endswith(f"Finger{k}") for k in "01234")] or list(p.children)
        if kids:
            cur = (kids[0].head - p.head)
        else:  # the hand: use the middle finger base
            mid = [c for c in p.children if c.name.endswith("Finger2")]
            cur = (mid[0].head - p.head) if mid else (p.tail - p.head)
        tgt = self.arm.matrix_world.to_3x3().inverted() @ Vector(world_dir)
        q = cur.normalized().rotation_difference(tgt.normalized())
        if twist:
            q = Quaternion(tgt.normalized(), math.radians(twist)) @ q
        loc = p.matrix.translation.copy()
        m = q.to_matrix().to_4x4() @ p.matrix
        m.translation = loc
        p.matrix = m

    def _key(self, frame, bones):
        for b in bones:
            self.pb[b].keyframe_insert("rotation_quaternion", frame=frame)

    def pose(self, frame, name="down", side="both", twist=None, amount=1.0):
        """Key an arm pose from POSES at frame. side 'L' | 'R' | 'both'. amount<1 blends toward 'down'."""
        S().frame_set(frame)
        sides = "LR" if side == "both" else side
        keyed = []
        for sd in sides:
            sx = 1 if sd == "L" else -1
            dirs = POSES[name]
            base = POSES["down"]
            tw = TWIST.get(name, 0) if twist is None else twist
            for part, d, d0 in zip(ARM, dirs, base):
                v = Vector(d).normalized() * amount + Vector(d0).normalized() * (1 - amount)
                v = Vector((v.x * sx, v.y, v.z))
                bn = f"Bip01 {sd} {part}"
                self._aim(bn, self._dir(v), twist=(tw * sx if part == "Hand" else 0))
                keyed.append(bn)
        self._key(frame, keyed)
        return self

    def grip(self, frame, side="R", amount=0.8, thumb=0.5):
        """Curl fingers (0 open … 1 fist)."""
        S().frame_set(frame)
        keyed = []
        for k in "01234":
            for seg in ("", "1", "2"):
                bn = f"Bip01 {side} Finger{k}{seg}"
                if bn not in self.pb:
                    continue
                a = (thumb if k == "0" else amount) * (35 if seg == "" else 55)
                self.pb[bn].rotation_quaternion = Quaternion((0, 0, 1), math.radians(-a if side == "L" else a)) if k != "0" else Quaternion((1, 0, 0), math.radians(a * 0.6))
                keyed.append(bn)
        self._key(frame, keyed)
        return self

    def look(self, frame, target, amount=1.0):
        """Turn head + neck (+ a little spine) toward a world point at frame."""
        S().frame_set(frame)
        upd()
        tgt = Vector(target)
        for bone, share in (("Bip01 Spine2", 0.2), ("Bip01 Neck", 0.35), ("Bip01 Head", 1.0)):
            p = self.pb[bone]
            origin = self.arm.matrix_world @ p.head
            # bone "front" = character front at rest, carried by the bone's current rotation
            cur_front = (self.arm.matrix_world.to_3x3() @ p.matrix.to_3x3()) @ self._front_local(bone)
            want = (tgt - origin).normalized()
            cf = cur_front.normalized()
            # never turn a head more than ~75 degrees from where the body faces
            ang = cf.angle(want, 0.0)
            lim = math.radians(75)
            if ang > lim:
                want = cf.slerp(want, lim / ang) if hasattr(cf, "slerp") else cf.lerp(want, lim / ang).normalized()
            want = cf.lerp(want, share * amount).normalized()
            q = (self.arm.matrix_world.to_3x3().inverted() @ cur_front).normalized().rotation_difference(
                (self.arm.matrix_world.to_3x3().inverted() @ want).normalized())
            loc = p.matrix.translation.copy(); m = q.to_matrix().to_4x4() @ p.matrix; m.translation = loc
            p.matrix = m
            upd()
        self._key(frame, ["Bip01 Spine2", "Bip01 Neck", "Bip01 Head"])
        return self

    def _front_local(self, bone):
        if not hasattr(self, "_fl"):
            self._fl = {}
        if bone not in self._fl:
            p = self.pb[bone]
            rest = self.arm.data.bones[bone].matrix_local.to_3x3()
            world_front_rest = self.root.matrix_world.to_3x3() @ Vector((0, -1, 0))
            self._fl[bone] = (self.arm.matrix_world.to_3x3() @ rest).inverted() @ world_front_rest
        return self._fl[bone]

    def turn(self, frame, deg):
        """Key the whole body's facing (degrees, absolute, 0 = facing -y)."""
        self.root.rotation_euler[2] = math.radians(deg)
        self.root.keyframe_insert("rotation_euler", index=2, frame=frame)
        return self

    def move(self, frame, at):
        self.root.location = (at[0], at[1], 0)
        self.root.keyframe_insert("location", frame=frame)
        return self

    # hands onto targets
    def reach(self, side, target, f_in, f_out=None, ramp=6, pole=(0.5, 0.6, -0.4)):
        """IK the hand onto target (Object or point) from f_in (blend over ramp frames) until f_out."""
        key = side
        if key not in self._ik:
            e = link(bpy.data.objects.new(f"{self.name}_ik_{side}", None)); e.empty_display_size = 0.04
            pe = link(bpy.data.objects.new(f"{self.name}_pole_{side}", None)); pe.empty_display_size = 0.04
            pe.parent = self.root
            sx = 1 if side == "L" else -1
            pe.location = (pole[0] * sx, pole[1], 1.0 + pole[2])
            c = self.pb[f"Bip01 {side} Forearm"].constraints.new("IK")
            c.target = e; c.chain_count = 2; c.pole_target = pe; c.pole_angle = math.radians(-90)
            c.influence = 0; c.keyframe_insert("influence", frame=1)
            self._ik[key] = (e, c)
        e, c = self._ik[key]
        if isinstance(target, bpy.types.Object):
            cc = e.constraints.new("COPY_LOCATION"); cc.target = target
        else:
            e.location = Vector(target); e.keyframe_insert("location", frame=f_in)
        for f, v in ((f_in - ramp, 0), (f_in, 1)):
            c.influence = v; c.keyframe_insert("influence", frame=max(1, f))
        if f_out:
            for f, v in ((f_out, 1), (f_out + ramp, 0)):
                c.influence = v; c.keyframe_insert("influence", frame=f)
        return e

    def ik_move(self, side, frame, point):
        """Move an existing reach target (key it at frame)."""
        e, c = self._ik[side]
        e.location = Vector(point); e.keyframe_insert("location", frame=frame)

    # face
    def _sk(self, key):
        for m in self.meshes:
            if m.data.shape_keys and key in m.data.shape_keys.key_blocks:
                yield m.data.shape_keys.key_blocks[key]

    def face(self, frame, expr="neutral", amount=1.0, hold=None):
        """Key an expression from EXPR (resets the others) at frame; hold = frames to keep it."""
        keys = set(k for e in EXPR.values() for k in e)
        for k in keys:
            v = EXPR[expr].get(k, 0) * amount
            for kb in self._sk(k):
                kb.value = v; kb.keyframe_insert("value", frame=frame)
                if hold:
                    kb.keyframe_insert("value", frame=frame + hold)
        return self

    def talk(self, f0, f1, energy=0.8, seed=None):
        """Lip-flap visemes + jaw between f0 and f1 (re-time to the voice later if you like)."""
        rnd = random.Random(seed if seed is not None else hash(self.name) & 0xffff)
        fps = S().render.fps
        step = max(2, round(fps * 0.09))
        f = f0
        allk = VIS + ["AK_25_JawOpen"]
        for k in allk:
            for kb in self._sk(k):
                kb.value = 0; kb.keyframe_insert("value", frame=f0 - 1)
        while f < f1:
            v = rnd.choice(VIS)
            for k in allk:
                for kb in self._sk(k):
                    val = 0.0
                    if k == v:
                        val = rnd.uniform(0.5, 1.0) * energy
                    elif k == "AK_25_JawOpen":
                        val = rnd.uniform(0.05, 0.3) * energy
                    kb.value = val; kb.keyframe_insert("value", frame=f)
            f += step + rnd.randint(0, 2)
        for k in allk:
            for kb in self._sk(k):
                kb.value = 0; kb.keyframe_insert("value", frame=f1 + 1)
        return self

    def blink(self, f0, f1, every=(50, 110)):
        rnd = random.Random(7)
        f = f0 + rnd.randint(5, 30)
        while f < f1:
            for k in ("AK_09_EyeBlinkLeft", "AK_10_EyeBlinkRight"):
                for kb in self._sk(k):
                    for ff, v in ((f - 2, 0), (f, 1), (f + 3, 0)):
                        kb.value = v; kb.keyframe_insert("value", frame=ff)
            f += rnd.randint(*every)
        return self

    def breathe(self, f0, f1, amount=1.5):
        """Tiny idle sway on spine so nobody is a statue."""
        fps = S().render.fps
        p = self.pb["Bip01 Spine1"]
        ph = random.Random(hash(self.name)).random() * 6
        for f in range(f0, f1 + 1, max(1, fps // 2)):
            a = math.radians(amount * math.sin(f / fps * 1.6 + ph))
            p.rotation_quaternion = Quaternion((1, 0, 0), a) @ Quaternion((0, 0, 1), a * 0.6)
            p.keyframe_insert("rotation_quaternion", frame=f)
        return self


def _relink_textures(fbx, objs):
    tex = os.path.join(os.path.dirname(os.path.dirname(fbx)), "Textures")
    mats = {s.material for o in objs if o.type == "MESH" for s in o.material_slots if s.material}
    for m in mats:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                b = os.path.basename(n.image.filepath.replace("\\", "/"))
                cand = os.path.join(tex, b)
                if not os.path.exists(cand):
                    alts = glob.glob(os.path.join(tex, os.path.splitext(b)[0] + ".*"))
                    cand = alts[0] if alts else cand
                if os.path.exists(cand):
                    n.image.filepath = cand; n.image.reload()
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        # skin/cloth: kill the plastic look; specular maps are used as roughness hints only
        if bsdf.inputs["Roughness"].is_linked:
            m.node_tree.links.remove(bsdf.inputs["Roughness"].links[0])
        bsdf.inputs["Roughness"].default_value = 0.55
        if "Specular IOR Level" in bsdf.inputs:
            if bsdf.inputs["Specular IOR Level"].is_linked:
                m.node_tree.links.remove(bsdf.inputs["Specular IOR Level"].links[0])
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
        if "head" in m.name.lower():
            bsdf.inputs["Subsurface Weight"].default_value = 0.08
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        if "opacity" in m.name.lower():  # hair cards, lashes: drive alpha from the texture
            texs = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
            if texs and not bsdf.inputs["Alpha"].is_linked:
                m.node_tree.links.new(texs[0].outputs["Alpha"], bsdf.inputs["Alpha"])
            try:
                m.surface_render_method = "DITHERED"
            except Exception:
                pass


def person(avatar, name, at=(0, 0), face=0.0, shirt_text=None, shirt_color="#7B7FE8", shirt_size=0.065, pose="down"):
    """Import a Rocketbox avatar, put it at (x, y) facing `face` degrees (0 = toward -y), arms down.
    shirt_text adds a printed logo on the chest (your channel name)."""
    fbx = find_avatar(avatar)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, automatic_bone_orientation=True)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == "ARMATURE"][0]
    arm.name = name
    meshes = [o for o in new if o.type == "MESH"]
    for m in meshes:
        m.name = f"{name}_mesh"
    _relink_textures(fbx, new)
    root = link(bpy.data.objects.new(f"{name}_root", None))
    upd()
    w = arm.matrix_world.copy()
    arm.parent = root
    arm.matrix_world = w
    root.location = (at[0], at[1], 0)
    root.rotation_euler[2] = math.radians(face)
    for o in new:
        if o.animation_data:
            o.animation_data_clear()
    p = Person(arm, meshes, root, name)
    upd()
    if pose:
        p.pose(1, pose)
    if shirt_text:
        shirt_print(p, shirt_text, shirt_color, shirt_size)
    return p


def face_each_other(a, b, offset=0.0):
    """Turn a and b to face each other (offset degrees opens them up toward the camera side)."""
    d = b.feet() - a.feet()
    ang = math.degrees(math.atan2(d.y, d.x))
    a.root.rotation_euler[2] = math.radians(ang + 90 + offset)
    b.root.rotation_euler[2] = math.radians(ang - 90 - offset)
    upd()
    for p in (a, b):
        if hasattr(p, "_fl"):
            del p._fl


def shirt_print(p, text, color="#7B7FE8", size=0.065, depth=0.112, slant=12):
    """A printed logo on the chest that moves with the body. depth = how far the shirt surface sits in front of
    the spine (raise it if the print sinks in, lower it if it floats)."""
    upd()
    c = p.chest() + Vector((0, 0, 0.02)) + p.front() * depth
    cu = bpy.data.curves.new(f"{p.name}_print", "FONT")
    cu.body = text; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = size; cu.extrude = 0.0008
    cu.shear = math.tan(math.radians(slant)) if slant else 0
    o = link(bpy.data.objects.new(f"{p.name}_print", cu))
    o.data.materials.append(mat(f"{p.name}_ink", color, rough=0.7))
    o.visible_shadow = False
    o.rotation_euler = (math.radians(90), 0, p.root.rotation_euler[2])
    o.location = c
    # follow the chest bone
    upd()
    mw = o.matrix_world.copy()
    o.parent = p.arm; o.parent_type = "BONE"; o.parent_bone = "Bip01 Spine2"
    upd(); o.matrix_world = mw
    return o

# ───────────────────────── props ─────────────────────────

def bracelet(name="bracelet", color="#D8202A", radius=0.042, strands=3, twists=9, thick=0.0035, loose=False):
    """A braided thread bracelet (red by default). loose=True makes it a bigger open loop for 'offering'."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = thick; cu.bevel_resolution = 3
    R = radius * (1.35 if loose else 1.0)
    for k in range(strands):
        sp = cu.splines.new("POLY"); n = 220
        sp.points.add(n - 1)
        for i in range(n):
            t = i / (n - 1) * 2 * math.pi
            ph = t * twists + k * 2 * math.pi / strands
            r = R + thick * 1.3 * math.cos(ph)
            sp.points[i].co = (r * math.cos(t), r * math.sin(t), thick * 1.3 * math.sin(ph), 1)
        sp.use_cyclic_u = True
    o = link(bpy.data.objects.new(name, cu))
    o.data.materials.append(mat(f"{name}_m", color, rough=0.75))
    return o


def cash(name="cash", n=5, color="#7FAF7A", fan=30):
    root = link(bpy.data.objects.new(name, None))
    m = mat(f"{name}_m", color, rough=0.6)
    for i in range(n):
        bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.active_object; o.name = f"{name}_{i}"
        o.scale = (0.156, 0.066, 1); o.parent = root; o.data.materials.append(m)
        o.rotation_euler = (0, 0, math.radians((i - (n - 1) / 2) * fan / max(1, n - 1))); o.location = (0, 0, i * 0.0008)
    return root


def phone(name="phone", screen="#1D9BF0"):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object; o.name = name
    o.scale = (0.072, 0.15, 0.008); b = o.modifiers.new("b", "BEVEL"); b.width = 0.008; b.segments = 4
    o.data.materials.append(mat(f"{name}_body", "#111111", rough=0.3))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.0045)); s = bpy.context.active_object
    s.scale = (0.066, 0.142, 1); s.parent = o; s.data.materials.append(mat(f"{name}_screen", screen, emit=screen, strength=2))
    return o


def clipboard(name="clipboard", text="PETITION"):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object; o.name = name
    o.scale = (0.23, 0.32, 0.006); o.data.materials.append(mat(f"{name}_m", "#A2774E", rough=0.6))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.01, 0.004)); s = bpy.context.active_object
    s.scale = (0.21, 0.27, 1); s.parent = o; s.data.materials.append(mat(f"{name}_paper", "#F7F7F2", rough=0.8))
    cu = bpy.data.curves.new(f"{name}_t", "FONT"); cu.body = text; cu.size = 0.03; cu.align_x = "CENTER"
    t = link(bpy.data.objects.new(f"{name}_t", cu)); t.parent = o; t.location = (0, 0.09, 0.006); t.data.materials.append(mat("ink", "#222222"))
    return o


def launcher(name="launcher", color="#4B5320"):
    """The over-the-top punchline prop (a cartoon shoulder rocket tube). Point -y along its barrel."""
    root = link(bpy.data.objects.new(name, None))
    m = mat(f"{name}_m", color, rough=0.55); dark = mat(f"{name}_d", "#1E1E1E", rough=0.4)
    def add(o, mm):
        o.parent = root; o.data.materials.append(mm); return o
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=1.1, rotation=(math.radians(90), 0, 0)); add(bpy.context.active_object, m)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.095, depth=0.22, location=(0, -0.5, 0), rotation=(math.radians(90), 0, 0)); add(bpy.context.active_object, m)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.085, depth=0.2, location=(0, 0.5, 0), rotation=(math.radians(90), 0, 0)); add(bpy.context.active_object, m)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.08, -0.12, 0.08)); o = add(bpy.context.active_object, dark); o.scale = (0.05, 0.16, 0.07)
    for y in (-0.1, 0.15):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, -0.11)); o = add(bpy.context.active_object, dark); o.scale = (0.035, 0.05, 0.13)
    return root


def bone_frame(person, bone, frame=None, at="head"):
    """World matrix of a bone: origin at head/tail/mid, Z axis along the limb, scale removed."""
    if frame is not None:
        S().frame_set(frame)
    upd()
    p = person.pb[bone]
    mw = person.arm.matrix_world
    kids = [c for c in p.children if not any(c.name.endswith(f"Finger{k}") for k in "01234")]
    if not kids:
        kids = [c for c in p.children if c.name.endswith("Finger2")]
    h = mw @ p.head
    t = (mw @ kids[0].head) if kids else (mw @ p.tail)
    o = {"head": h, "tail": t, "mid": (h + t) / 2}[at] if isinstance(at, str) else h.lerp(t, at)
    z = (t - h).normalized()
    side = (mw.to_3x3() @ p.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
    y = z.cross(side).normalized(); x = y.cross(z).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = o
    return m


def attach(obj, person, bone="Bip01 R Hand", frame=1, at="mid", offset=(0, 0, 0), rot=(0, 0, 0)):
    """Glue a prop to a bone so it follows the animation. at = 'head' | 'tail' | 'mid' | 0..1 along the bone;
    the prop's Z axis runs along the bone. offset (m) and rot (deg) are applied in that bone frame."""
    m = bone_frame(person, bone, frame, at)
    local = Matrix.Translation(Vector(offset)) @ Euler(tuple(math.radians(a) for a in rot)).to_matrix().to_4x4()
    obj.parent = None
    obj.matrix_world = m @ local
    upd()
    mw = obj.matrix_world.copy()
    obj.parent = person.arm; obj.parent_type = "BONE"; obj.parent_bone = bone
    upd()
    obj.matrix_world = mw
    return obj


def show(obj, frame, visible=True):
    """Pop an object (and its children) in/out at frame."""
    for o in [obj] + list(obj.children_recursive):
        o.hide_render = not visible; o.hide_viewport = not visible
        o.keyframe_insert("hide_render", frame=frame); o.keyframe_insert("hide_viewport", frame=frame)
        o.hide_render = visible; o.hide_viewport = visible
        o.keyframe_insert("hide_render", frame=frame - 1); o.keyframe_insert("hide_viewport", frame=frame - 1)

# ───────────────────────── cameras ─────────────────────────

def shot(name, f0, f1, pos, look, lens=35, push=0.0, drift=(0, 0, 0), dof=None, fstop=2.8, look_end=None):
    """A camera for frames f0..f1. pos/look are world points (or callables taking a frame).
    push moves toward the subject by that fraction of the distance; drift adds a world offset by the end."""
    s = S()
    pos0 = Vector(pos(f0) if callable(pos) else pos)
    lk0 = Vector(look(f0) if callable(look) else look)
    lk1 = Vector(look_end(f1) if callable(look_end) else (look_end or (look(f1) if callable(look) else look)))
    pos1 = pos0 + (lk0 - pos0) * push + Vector(drift)
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.02; cd.clip_end = 600
    cam = link(bpy.data.objects.new(name, cd))
    tgt = link(bpy.data.objects.new(f"{name}_aim", None)); tgt.empty_display_size = 0.05
    tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    for f, p, l in ((f0, pos0, lk0), (f1, pos1, lk1)):
        cam.location = p; cam.keyframe_insert("location", frame=f)
        tgt.location = l; tgt.keyframe_insert("location", frame=f)
    for o in (cam, tgt):
        for fc in (o.animation_data.action.fcurves if hasattr(o.animation_data.action, "fcurves") else []):
            for k in fc.keyframe_points:
                k.interpolation = "BEZIER"; k.easing = "EASE_IN_OUT"
    if dof is not None:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        if isinstance(dof, bpy.types.Object):
            cd.dof.focus_object = dof
        else:
            cd.dof.focus_object = tgt
    cam["pk_frames"] = (f0, f1)
    if s.frame_end < f1:
        s.frame_end = f1
    if s.camera is None:
        s.camera = cam
    return cam


# recipes: each returns (pos, look) for shot(...)
def wide(a, b=None, dist=3.6, height=1.25, angle=0.0, side=0.0):
    """Both people in frame, from the side the landmark is behind. angle rotates around them (deg)."""
    mid = (a.feet() + (b.feet() if b else a.feet())) / 2
    d = Vector((math.sin(math.radians(angle)), -math.cos(math.radians(angle)), 0))
    pos = mid + d * dist + Vector((side, 0, height))
    return pos, mid + Vector((0, 0, 1.05))


def ots(over, at, frame=1, back=0.55, side=0.32, up=0.12, lens=40):
    """Over-the-shoulder of `over`, looking at `at`'s face."""
    h = over.head(frame); t = at.head(frame)
    fwd = (t - h); fwd.z = 0; fwd.normalize()
    right = fwd.cross(Vector((0, 0, 1)))
    pos = h - fwd * back + right * side + Vector((0, 0, up))
    return pos, t


def close(p, part="head", frame=1, dist=0.75, angle=20, up=0.0):
    """Close-up of a part ('head' | 'chest' | 'hand_R' | 'hand_L') from the person's front, angle degrees off-axis."""
    tgt = {"head": p.head, "chest": p.chest}.get(part, None)
    tgt = tgt(frame) if tgt else p.hand(part[-1], frame)
    f = p.front()
    rot = Matrix.Rotation(math.radians(angle), 3, "Z")
    pos = tgt + (rot @ f) * dist + Vector((0, 0, up))
    return pos, tgt


def insert(point, from_dir=(0.3, -1, 0.5), dist=0.45):
    """Macro on a prop or a point (bracelet on a wrist, cash in a palm)."""
    pt = point.matrix_world.translation if isinstance(point, bpy.types.Object) else Vector(point)
    return pt + Vector(from_dir).normalized() * dist, pt


def check_cams(people=(), min_dist=0.22):
    """Warn when a camera starts or ends inside someone (the #1 way these shots break)."""
    bad = []
    for cam in [o for o in bpy.data.objects if o.type == "CAMERA" and "pk_frames" in o]:
        for f in cam["pk_frames"]:
            S().frame_set(f)
            cp = cam.matrix_world.translation
            for p in people:
                for bn in ("Bip01 Head", "Bip01 Spine2", "Bip01 Pelvis"):
                    if (cp - p.bone_pos(bn)).length < min_dist:
                        bad.append((cam.name, f, p.name, bn))
    for b in bad:
        print("[scamkit] camera inside a person:", b)
    return bad


def cut_list(path):
    """Write the shot order + frame ranges to json (render_shots.py + cut.py read it)."""
    import json
    cams = sorted([o for o in bpy.data.objects if o.type == "CAMERA" and "pk_frames" in o], key=lambda o: o["pk_frames"][0])
    json.dump([{"name": c.name, "frames": list(c["pk_frames"])} for c in cams], open(path, "w"), indent=1)
    return cams
