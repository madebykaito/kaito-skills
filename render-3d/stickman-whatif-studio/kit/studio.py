"""studio.py: the Blender side of the kit. story/scene.py does `from studio import *` and builds the whole Short with it.

Run through kit/render.py, never by hand:
    BLENDER -b --factory-startup --python kit/render.py -- story --stills auto      one still per shot (fast look check)
    BLENDER -b --factory-startup --python kit/render.py -- story                    the full render, frames to story/frames/

What is in here (all free, all built in code, no downloads):
    timing      T.at("word"), T.end("word"), T.line(i), T.dur   word times from story/timing.json
    looks       day / golden / night / dusk / indoor / overcast skies and sun, switched per shot
    materials   M(color, kind=...) paint wood planks brick stone cobble grass dirt sand water metal gold glass glow fabric rock snow
    shapes      box cyl cone ball rock_shape prism plane tube text3d, all with soft bevels
    props       tree bush rock lamp_post fence bench barrel crate cart flag house house_row window door table chair shelf
                candle lantern sign clouds mountains terrain water road rails chain arrow crowd_spots
    characters  C = char("name", at, face) then C.walk C.move C.say C.expr C.gesture C.gag C.tilt C.hide C.show
    camera      shot(t0, t1, target, yaw, pitch, dist, lens, ...): every shot moves; hard cut at each shot start
The 2.5D look: 3D sets with soft light and depth of field, flat 2D people who always turn to the camera."""
import bpy, bmesh, json, math, os, random
from mathutils import Vector, Euler, Matrix

STORY = os.environ["STUDIO_STORY"]
KIT = os.path.dirname(os.path.abspath(__file__))
FPS = 30
PREVIEW = os.environ.get("STUDIO_PREVIEW") == "1"
_MATS, _IMGS = {}, {}
_CHARS, _SHOTS, _LOOKS_AT = [], [], []
_RNG = random.Random(11)

# ------------------------------------------------------------------ small helpers

def fr(t):
    """time in seconds -> frame number (frame 1 = 0.0 s)"""
    return int(round(t * FPS)) + 1


def ease(s, kind="inout"):
    s = max(0.0, min(1.0, s))
    if kind == "in": return s * s * s
    if kind == "out": return 1 - (1 - s) ** 3
    if kind == "linear": return s
    if kind == "back":
        c = 1.70158 * 1.15
        return 1 + (c + 1) * (s - 1) ** 3 + c * (s - 1) ** 2
    return s * s * (3 - 2 * s)


def lerp(a, b, s):
    if isinstance(a, (int, float)): return a + (b - a) * s
    return Vector(a).lerp(Vector(b), s)


def V(*a):
    return Vector(a[0]) if len(a) == 1 else Vector(a)


def _try(obj, name, value):
    try:
        setattr(obj, name, value)
        return True
    except Exception:
        return False


def shash(text):
    """a stable number from a name (Python's own hash() changes every run)"""
    import zlib
    return zlib.crc32(str(text).encode("utf-8"))


def rnd(seed=None):
    return random.Random(seed) if seed is not None else _RNG


# ------------------------------------------------------------------ timing

class Timing:
    """word times from story/timing.json (written by kit/voice.py)"""

    def __init__(self, path):
        d = json.load(open(path, encoding="utf-8"))
        self.lines = d["lines"]
        self.words = []
        for li, L in enumerate(self.lines):
            for w in L["words"]:
                self.words.append({"w": w["w"], "n": _norm(w["w"]), "s": w["s"], "e": w["e"], "line": li})
        self.dur = float(d.get("video_end", d["voice_end"] + 0.35))
        self.voice_end = float(d["voice_end"])

    def _find(self, word, n=None, after=None):
        k = _norm(word)
        hits = [w for w in self.words if w["n"] == k and w["s"] >= (after or 0.0) - 1e-6]
        if len(hits) < (n or 1):
            near = sorted({w["w"] for w in self.words if k[:3] and w["n"].startswith(k[:3])})
            raise KeyError(f"word '{word}' (#{n or 1}, after {after or 0:.2f} s) is not in the narration. Similar: {near[:8]}")
        if n is None and after is None and len(hits) > 1:
            # "Every" also matches the "every" said 10 seconds earlier: a silent wrong time breaks shots, so stop here
            raise KeyError(f"word '{word}' is said {len(hits)} times (at " + ", ".join(f"{w['s']:.2f}" for w in hits) +
                           f" s): write T.at('{word}', after=SECONDS) with a time just before the one you mean")
        return hits[(n or 1) - 1]

    def at(self, word, n=None, after=None):
        """start time of this word. Said more than once? Add after=seconds (the first time it is said after that) or n=2"""
        return self._find(word, n, after)["s"]

    def end(self, word, n=None, after=None):
        return self._find(word, n, after)["e"]

    def line(self, i):
        L = self.lines[i]
        return L["start"], L["end"]

    def words_in(self, t0, t1):
        return [w for w in self.words if t0 - 1e-6 <= w["s"] < t1]


def _norm(w):
    return "".join(ch for ch in w.lower() if ch.isalnum())


T = Timing(os.path.join(STORY, "timing.json"))

# ------------------------------------------------------------------ scene setup and looks

LOOKS = {
    # zenith, horizon, ground bounce, world strength, sun energy, sun colour, sun elevation, sun azimuth (deg), haze
    "day":      dict(zen=(0.035, 0.20, 0.80), hor=(0.36, 0.62, 0.96), gnd=(0.30, 0.28, 0.22), world=1.0, sun=4.6, sun_col=(1.0, 0.93, 0.80), elev=42, azim=-35),
    "golden":   dict(zen=(0.10, 0.22, 0.66), hor=(1.0, 0.58, 0.30), gnd=(0.36, 0.25, 0.16), world=0.95, sun=4.6, sun_col=(1.0, 0.72, 0.44), elev=16, azim=-60),
    "dusk":     dict(zen=(0.08, 0.08, 0.32), hor=(0.95, 0.42, 0.36), gnd=(0.16, 0.12, 0.14), world=0.85, sun=2.2, sun_col=(1.0, 0.55, 0.45), elev=7, azim=-70),
    "night":    dict(zen=(0.010, 0.025, 0.11), hor=(0.06, 0.10, 0.30), gnd=(0.03, 0.04, 0.07), world=1.0, sun=1.1, sun_col=(0.55, 0.66, 1.0), elev=40, azim=140),
    "overcast": dict(zen=(0.40, 0.48, 0.60), hor=(0.70, 0.73, 0.76), gnd=(0.30, 0.30, 0.30), world=1.3, sun=1.4, sun_col=(0.9, 0.92, 1.0), elev=60, azim=-20),
    "indoor":   dict(zen=(0.30, 0.24, 0.18), hor=(0.36, 0.30, 0.24), gnd=(0.20, 0.16, 0.12), world=0.55, sun=0.0, sun_col=(1.0, 0.9, 0.8), elev=50, azim=0),
}


def setup(duration=None, samples=None):
    """empty scene, EEVEE, 1080x1920 at 30 fps, sky, sun, colour management, depth of field"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    dur = duration or T.dur
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, fr(dur) - 1
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 50 if PREVIEW else 100
    ee = sc.eevee
    _try(ee, "taa_render_samples", 8 if PREVIEW else int(samples or os.environ.get("STUDIO_SAMPLES", "24")))
    _try(ee, "use_raytracing", True)
    _try(ee, "use_shadows", True)
    _try(ee, "shadow_ray_count", 2)
    _try(ee, "shadow_step_count", 8)
    _try(ee, "use_fast_gi", True)
    _try(ee, "fast_gi_distance", 3.0)
    _try(ee, "use_volumetric_shadows", False)
    sc.render.use_motion_blur = not PREVIEW
    _try(sc.render, "motion_blur_shutter", 0.5)
    _try(sc.render, "motion_blur_position", "START")
    _try(sc.view_settings, "view_transform", os.environ.get("STUDIO_VIEW", "Standard"))
    _try(sc.view_settings, "look", os.environ.get("STUDIO_LOOK", "Medium High Contrast"))
    _try(sc.view_settings, "exposure", float(os.environ.get("STUDIO_EXPOSURE", "-0.3")))
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    _world()
    sd = bpy.data.lights.new("sun", "SUN"); sd.angle = math.radians(3.0)
    _try(sd, "shadow_maximum_resolution", 0.001)
    sun = bpy.data.objects.new("sun", sd); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
    cam.data.clip_start = 0.05; cam.data.clip_end = 900
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 4.0
    _bloom(sc)
    _apply_look("day", 1)
    return sc


def _world():
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links; N.clear()
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # up = max(z, 0) ** 0.55 blends horizon -> zenith; below the horizon: ground bounce
    up = N.new("ShaderNodeMath"); up.operation = "MAXIMUM"; up.inputs[1].default_value = 0.0; L.new(sep.outputs["Z"], up.inputs[0])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 0.55; L.new(up.outputs[0], pw.inputs[0])
    zen = N.new("ShaderNodeRGB"); zen.name = "ZEN"; hor = N.new("ShaderNodeRGB"); hor.name = "HOR"; gnd = N.new("ShaderNodeRGB"); gnd.name = "GND"
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; L.new(pw.outputs[0], mix.inputs["Factor"])
    L.new(hor.outputs[0], mix.inputs["A"]); L.new(zen.outputs[0], mix.inputs["B"])
    below = N.new("ShaderNodeMath"); below.operation = "LESS_THAN"; below.inputs[1].default_value = -0.02; L.new(sep.outputs["Z"], below.inputs[0])
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"; L.new(below.outputs[0], mix2.inputs["Factor"])
    L.new(mix.outputs["Result"], mix2.inputs["A"]); L.new(gnd.outputs[0], mix2.inputs["B"])
    bg = N.new("ShaderNodeBackground"); bg.name = "BG"
    L.new(mix2.outputs["Result"], bg.inputs["Color"])
    out = N.new("ShaderNodeOutputWorld"); L.new(bg.outputs[0], out.inputs["Surface"])


def _bloom(sc):
    """a soft glow on bright things (lamps, windows, the sun on water). Skipped quietly if this Blender can't."""
    try:
        if hasattr(sc, "compositing_node_group"):
            tree = bpy.data.node_groups.new("comp", "CompositorNodeTree")
            sc.compositing_node_group = tree
            gi = tree.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
            go = tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = tree.nodes.new("CompositorNodeRLayers")
            gl = tree.nodes.new("CompositorNodeGlare")
            out = tree.nodes.new("NodeGroupOutput")
            for k, v in (("glare_type", "BLOOM"), ("quality", "MEDIUM")):
                _try(gl, k, v)
            for nm, v in (("Threshold", 1.0), ("Strength", 0.35), ("Size", 0.6)):
                if nm in gl.inputs: gl.inputs[nm].default_value = v
            tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
            sat = float(os.environ.get("STUDIO_SAT", "1.12"))
            hs = tree.nodes.new("CompositorNodeHueSat")
            for nm, v in (("Saturation", sat), ("Value", 1.0), ("Hue", 0.5), ("Factor", 1.0), ("Fac", 1.0)):
                if nm in hs.inputs: hs.inputs[nm].default_value = v
            tree.links.new(gl.outputs["Image"], hs.inputs["Image"])
            tree.links.new(hs.outputs["Image"], out.inputs[0])
        else:
            sc.use_nodes = True
            tree = sc.node_tree; tree.nodes.clear()
            rl = tree.nodes.new("CompositorNodeRLayers"); gl = tree.nodes.new("CompositorNodeGlare"); comp = tree.nodes.new("CompositorNodeComposite")
            _try(gl, "glare_type", "BLOOM") or _try(gl, "glare_type", "FOG_GLOW")
            _try(gl, "mix", -0.75); _try(gl, "threshold", 1.0)
            tree.links.new(rl.outputs["Image"], gl.inputs["Image"]); tree.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception as e:
        print("bloom skipped:", e)


def _apply_look(name, frame):
    L = LOOKS[name]
    w = bpy.context.scene.world; N = w.node_tree.nodes
    for key, node in (("zen", "ZEN"), ("hor", "HOR"), ("gnd", "GND")):
        N[node].outputs[0].default_value = (*L[key], 1)
        N[node].outputs[0].keyframe_insert("default_value", frame=frame)
    N["BG"].inputs["Strength"].default_value = L["world"]; N["BG"].inputs["Strength"].keyframe_insert("default_value", frame=frame)
    sun = bpy.data.objects["sun"]
    sun.data.energy = L["sun"]; sun.data.keyframe_insert("energy", frame=frame)
    sun.data.color = L["sun_col"]; sun.data.keyframe_insert("color", frame=frame)
    sun.rotation_euler = Euler((math.radians(90 - L["elev"]), 0, math.radians(L["azim"])))
    sun.keyframe_insert("rotation_euler", frame=frame)


def _constant(idblock):
    ad = getattr(idblock, "animation_data", None)
    if not ad or not ad.action: return
    for fc in _fcurves(ad.action):
        for k in fc.keyframe_points: k.interpolation = "CONSTANT"


def _fcurves(action):
    """F-curves of an action in Blender 4.x (action.fcurves) and 5.x (layered actions)"""
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out += list(cb.fcurves)
    return out


# ------------------------------------------------------------------ materials

def _hex(c):
    if isinstance(c, str):
        h = c.lstrip("#")
        return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
    return tuple(c[:3])


def M(color="#bbbbbb", kind="paint", rough=None, scale=1.0, var=None, metal=None, emit=0.0, color2=None, bump=None, alpha=1.0, key=None):
    """a stylized procedural material. color: '#rrggbb' or (r, g, b) linear. kind:
    paint (soft mottled colour), wood, planks, brick, stone, cobble, grass, dirt, sand, rock, snow, water, metal, gold, glass,
    glow (emission), fabric (fine weave), stripes (color + color2), checker (color + color2). scale = metres per pattern."""
    k = key or f"{kind}|{color}|{color2}|{rough}|{scale}|{var}|{metal}|{emit}|{alpha}"
    if k in _MATS: return _MATS[k]
    c = _hex(color)
    c2 = _hex(color2) if color2 else None
    m = bpy.data.materials.new(kind); _MATS[k] = m
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    _try(b.inputs["Specular IOR Level"], "default_value", 0.3)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]

    def noise(sc=4.0, detail=3.0, rgh=0.55):
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = detail
        _try(n.inputs["Roughness"], "default_value", rgh); L.new(vec, n.inputs["Vector"]); return n

    def ramp(fac, a, bcol):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(fac, mx.inputs["Factor"]); mx.inputs["A"].default_value = (*a, 1); mx.inputs["B"].default_value = (*bcol, 1)
        return mx.outputs["Result"]

    def tone(col, k):
        return tuple(max(0.0, min(1.0, v * k)) for v in col)

    def bumpit(height, strength):
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
        L.new(height, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])

    v = var if var is not None else 0.18
    R = 0.6
    if kind in ("paint", "fabric", "snow"):
        n = noise(3.0 / max(scale, 1e-3) * scale, 3, 0.5)
        col = ramp(n.outputs["Fac"], tone(c, 1 - v), tone(c, 1 + v * 0.8))
        L.new(col, b.inputs["Base Color"]); R = 0.65 if kind != "snow" else 0.8
        if kind == "fabric":
            w = N.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 60; L.new(vec, w.inputs["Vector"]); bumpit(w.outputs["Fac"], 0.08)
        else:
            bumpit(n.outputs["Fac"], bump if bump is not None else 0.12)
    elif kind in ("wood", "planks"):
        w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; _try(w, "bands_direction", "Z") ; w.inputs["Scale"].default_value = 2.5
        w.inputs["Distortion"].default_value = 6.0; w.inputs["Detail"].default_value = 2.0; L.new(vec, w.inputs["Vector"])
        col = ramp(w.outputs["Fac"], tone(c, 0.72), tone(c, 1.15))
        if kind == "planks":
            br = N.new("ShaderNodeTexBrick"); L.new(vec, br.inputs["Vector"])
            br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = 0.012
            _try(br.inputs["Brick Width"], "default_value", 1.6); _try(br.inputs["Row Height"], "default_value", 0.22)
            br.offset = 0.5; br.squash = 1.0
            br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (0.82, 0.82, 0.82, 1)
            br.inputs["Mortar"].default_value = (0.15, 0.15, 0.15, 1)
            mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
            L.new(col, mul.inputs["A"]); L.new(br.outputs["Color"], mul.inputs["B"]); col = mul.outputs["Result"]
            bumpit(br.outputs["Fac"], 0.35)
        else:
            bumpit(w.outputs["Fac"], 0.15)
        L.new(col, b.inputs["Base Color"]); R = 0.7
    elif kind in ("brick", "stone"):
        # the brick texture is flat (X/Y), so project it per face: floors use X/Y, walls facing Y use X/Z, walls facing X use Y/Z
        # (without this, walls show vertical stripes instead of courses)
        def mth(op, a, b2=None):
            n_ = N.new("ShaderNodeMath"); n_.operation = op
            (L.new(a, n_.inputs[0]) if not isinstance(a, (int, float)) else n_.inputs[0].__setattr__("default_value", a))
            if b2 is not None:
                (L.new(b2, n_.inputs[1]) if not isinstance(b2, (int, float)) else n_.inputs[1].__setattr__("default_value", b2))
            return n_.outputs[0]
        sn = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Normal"], sn.inputs[0])
        ax, ay, az = (mth("ABSOLUTE", sn.outputs[i]) for i in range(3))
        wy = mth("MULTIPLY", mth("GREATER_THAN", ay, ax), mth("GREATER_THAN", ay, az))
        wx = mth("MULTIPLY", mth("GREATER_THAN", ax, ay), mth("GREATER_THAN", ax, az))
        sp = N.new("ShaderNodeSeparateXYZ"); L.new(vec, sp.inputs[0])
        px, py, pz = sp.outputs[0], sp.outputs[1], sp.outputs[2]
        u = mth("ADD", px, mth("MULTIPLY", wx, mth("SUBTRACT", py, px)))
        v = mth("ADD", py, mth("MULTIPLY", mth("ADD", wy, wx), mth("SUBTRACT", pz, py)))
        cv = N.new("ShaderNodeCombineXYZ"); L.new(u, cv.inputs[0]); L.new(v, cv.inputs[1])
        br = N.new("ShaderNodeTexBrick"); L.new(cv.outputs[0], br.inputs["Vector"])
        br.inputs["Scale"].default_value = 1.0 if kind == "brick" else 0.6
        br.inputs["Mortar Size"].default_value = 0.02 if kind == "brick" else 0.03
        _try(br.inputs["Brick Width"], "default_value", 0.5 if kind == "brick" else 0.9)
        _try(br.inputs["Row Height"], "default_value", 0.2 if kind == "brick" else 0.45)
        n = noise(6, 2, 0.5)
        a = ramp(n.outputs["Fac"], tone(c, 0.8), tone(c, 1.12)); a2 = ramp(n.outputs["Fac"], tone(c, 0.68), tone(c, 0.95))
        L.new(a, br.inputs["Color1"]); L.new(a2, br.inputs["Color2"])
        br.inputs["Mortar"].default_value = (*tone(c2 or (0.8, 0.78, 0.72), 1.0), 1)
        L.new(br.outputs["Color"], b.inputs["Base Color"]); bumpit(br.outputs["Fac"], 0.4); R = 0.85
    elif kind == "cobble":
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3.5; L.new(vec, vo.inputs["Vector"])
        _try(vo, "feature", "F1")
        vo2 = N.new("ShaderNodeTexVoronoi"); vo2.inputs["Scale"].default_value = 3.5; _try(vo2, "feature", "DISTANCE_TO_EDGE"); L.new(vec, vo2.inputs["Vector"])
        col = ramp(vo.outputs["Color"], tone(c, 0.8), tone(c, 1.1))
        edge = N.new("ShaderNodeMapRange"); edge.inputs["From Max"].default_value = 0.06; L.new(vo2.outputs["Distance"], edge.inputs["Value"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(edge.outputs["Result"], mx.inputs["Factor"])
        mx.inputs["A"].default_value = (*tone(c, 0.45), 1); L.new(col, mx.inputs["B"])
        L.new(mx.outputs["Result"], b.inputs["Base Color"]); bumpit(edge.outputs["Result"], 0.5); R = 0.8
    elif kind in ("grass", "dirt", "sand", "rock"):
        n = noise({"grass": 8, "dirt": 5, "sand": 14, "rock": 3}[kind], 4, 0.6)
        n2 = noise(40, 2, 0.5)
        k1 = {"grass": (0.75, 1.2), "dirt": (0.7, 1.15), "sand": (0.88, 1.08), "rock": (0.62, 1.2)}[kind]
        col = ramp(n.outputs["Fac"], tone(c, k1[0]), tone(c, k1[1]))
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
        L.new(col, mx.inputs["A"]); L.new(n2.outputs["Color"], mx.inputs["B"])
        L.new(mx.outputs["Result"] if kind != "grass" else col, b.inputs["Base Color"])
        bumpit(n2.outputs["Fac"] if kind != "rock" else n.outputs["Fac"], 0.25 if kind != "rock" else 0.6); R = 0.9
    elif kind == "water":
        b.inputs["Base Color"].default_value = (*c, 1); R = 0.06
        _try(b.inputs["Transmission Weight"], "default_value", 0.0)
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 3
        mp2 = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp2.inputs["Vector"]); L.new(mp2.outputs["Vector"], n.inputs["Vector"])
        d = mp2.inputs["Location"].driver_add("default_value", 2).driver; d.type = "SCRIPTED"; d.expression = "frame/90"
        d = mp2.inputs["Location"].driver_add("default_value", 0).driver; d.type = "SCRIPTED"; d.expression = "frame/240"
        bumpit(n.outputs["Fac"], 0.35)
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        col = ramp(lw.outputs["Facing"], c, tuple(min(1, x * 1.8 + 0.08) for x in c))
        L.new(col, b.inputs["Base Color"])
    elif kind in ("metal", "gold"):
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = 1.0
        n = noise(5, 3, 0.5); rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.22; rr.inputs["To Max"].default_value = 0.45
        L.new(n.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"]); R = None
    elif kind == "glass":
        b.inputs["Base Color"].default_value = (*c, 1); _try(b.inputs["Transmission Weight"], "default_value", 1.0); R = 0.05
        _try(m, "surface_render_method", "BLENDED")
    elif kind == "glow":
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit or 4.0; R = 0.5
    elif kind in ("stripes", "checker"):
        if kind == "stripes":
            w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = 2.0; L.new(vec, w.inputs["Vector"])
            st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.5; L.new(w.outputs["Fac"], st.inputs[0]); f = st.outputs[0]
        else:
            ch = N.new("ShaderNodeTexChecker"); ch.inputs["Scale"].default_value = 2.0; L.new(vec, ch.inputs["Vector"]); f = ch.outputs["Fac"]
        col = ramp(f, c, c2 or (0.95, 0.95, 0.92)); L.new(col, b.inputs["Base Color"]); R = 0.6
    else:
        b.inputs["Base Color"].default_value = (*c, 1)
    if R is not None:
        b.inputs["Roughness"].default_value = rough if rough is not None else R
    if metal is not None:
        b.inputs["Metallic"].default_value = metal
    if emit and kind != "glow":
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha; _try(m, "surface_render_method", "BLENDED")
    return m


# ------------------------------------------------------------------ shapes

def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _finish(ob, mat, bevel, smooth=True):
    if mat is not None:
        ob.data.materials.append(mat if not isinstance(mat, str) else M(mat))
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 3; bv.limit_method = "ANGLE"
        _try(bv, "harden_normals", True)
    if smooth:
        for p in ob.data.polygons: p.use_smooth = True
        _try(ob.data, "set_sharp_from_angle", None)
        try:
            ob.data.set_sharp_from_angle(angle=math.radians(35))
        except Exception:
            try:
                ob.modifiers.new("autosmooth", "SMOOTH_BY_ANGLE")
            except Exception:
                pass
    return ob


def box(size, at, mat="#cccccc", bevel=0.03, origin="bottom", rot=(0, 0, 0), name="box"):
    """a box of size (x, y, z) metres. origin bottom: `at` is the centre of its bottom face."""
    sx, sy, sz = size
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if origin == "bottom": v.co.z += sz / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, min(bevel, min(size) * 0.45) if bevel else 0)


def cyl(r, h, at, mat="#cccccc", axis="Z", seg=32, r2=None, bevel=0.0, origin="bottom", rot=None, name="cyl"):
    """a cylinder (or a cone/frustum with r2) along axis X, Y or Z"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if origin == "bottom":
        for v in bm.verts: v.co.z += h / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at
    if rot is not None: ob.rotation_euler = [math.radians(a) for a in rot]
    elif axis == "X": ob.rotation_euler = (0, math.radians(90), 0)
    elif axis == "Y": ob.rotation_euler = (math.radians(-90), 0, 0)
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, bevel)


def cone(r, h, at, mat="#cccccc", seg=24, name="cone"):
    return cyl(r, h, at, mat, seg=seg, r2=0.0, name=name)


def ball(r, at, mat="#cccccc", squash=(1, 1, 1), noise=0.0, seg=24, seed=None, name="ball"):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    rr = rnd(seed if seed is not None else shash(name) & 0xffff)
    for v in bm.verts:
        v.co.x *= squash[0]; v.co.y *= squash[1]; v.co.z *= squash[2]
        if noise: v.co *= 1 + noise * (rr.random() - 0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, 0)


def rock_shape(size, at, mat=None, seed=1, flat=0.7, name="rock"):
    """a lumpy low-poly rock about `size` metres across"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=size / 2)
    rr = rnd(seed)
    for v in bm.verts:
        v.co *= 0.75 + 0.5 * rr.random()
        v.co.z *= flat
        if v.co.z < -size * 0.12: v.co.z = -size * 0.12
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at; ob.rotation_euler = (0, 0, rr.random() * 6.28)
    return _finish(ob, mat or M("#8b8478", "rock", scale=1.5), 0, smooth=False)


def prism(profile, depth, at, mat="#cccccc", axis="Y", bevel=0.0, name="prism"):
    """extrude a 2D outline [(u, v), ...] (counter-clockwise, u = x, v = z) by depth along Y (centred)"""
    bm = bmesh.new()
    a = [bm.verts.new((u, -depth / 2, z)) for u, z in profile]
    b = [bm.verts.new((u, depth / 2, z)) for u, z in profile]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at
    if axis == "X": ob.rotation_euler = (0, 0, math.radians(90))
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, bevel, smooth=False)


def plane(size, at, mat="#cccccc", rot=(0, 0, 0), name="plane", subdiv=0):
    sx, sy = size
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1 + subdiv, y_segments=1 + subdiv, size=0.5)
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, 0)


def tube(points, r, mat="#333333", seg=8, name="tube"):
    """a round tube through 3D points (ropes, cables, pipes, chains seen from afar)"""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = max(1, seg // 4)
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points): p.co = (*q, 1)
    ob = _link(bpy.data.objects.new(name, cu))
    ob.data.materials.append(M(mat) if isinstance(mat, str) else mat)
    return ob


def text3d(text, at, size=0.5, mat="#222222", depth=0.02, align="CENTER", rot=(90, 0, 0), font=None, name="text"):
    """3D text (signs, newspapers, labels). Standing up and facing -Y by default."""
    cu = bpy.data.curves.new(name, "FONT"); cu.body = text; cu.size = size; cu.extrude = depth
    cu.align_x = align; cu.align_y = "CENTER"
    f = font or os.environ.get("STUDIO_FONT")
    if f and os.path.exists(f):
        try: cu.font = bpy.data.fonts.load(f, check_existing=True)
        except Exception: pass
    ob = _link(bpy.data.objects.new(name, cu)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    ob.data.materials.append(M(mat) if isinstance(mat, str) else mat)
    return ob


def group(objs, name="group", at=None):
    """parent objects under one empty so they move together; returns the empty"""
    e = bpy.data.objects.new(name, None); _link(e)
    if at is not None: e.location = at
    inv = Matrix.LocRotScale(e.location, e.rotation_euler, e.scale).inverted()
    for o in objs:
        if o.parent is None:      # world = parent @ inverse @ own = own: nothing moves, no slow scene update needed
            o.parent = e; o.matrix_parent_inverse = inv
        else:
            bpy.context.view_layer.update()
            mw = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted(); o.matrix_world = mw
    return e


def light(kind, at, energy=200, color=(1, 0.8, 0.6), radius=0.2, reach=25, rot=(0, 0, 0), name="light"):
    """a local light: POINT, AREA or SPOT. reach = metres it affects (keeps far sets unlit by it)"""
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    _try(ld, "shadow_soft_size", radius); _try(ld, "use_custom_distance", True); _try(ld, "cutoff_distance", reach)
    if kind == "AREA": ld.size = radius
    ob = _link(bpy.data.objects.new(name, ld)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


# ------------------------------------------------------------------ keyframe helpers for props

def key_move(ob, t0, t1, to=None, rot=None, scale=None, kind="inout", frm=None):
    """animate an object from its current (or `frm`) state at t0 to `to` / rot (degrees) / scale at t1"""
    f0, f1 = fr(t0), fr(t1)
    a_loc, a_rot, a_sc = (Vector(frm) if frm else ob.location.copy()), ob.rotation_euler.copy(), ob.scale.copy()
    b_loc = Vector(to) if to is not None else a_loc
    b_rot = Euler([math.radians(x) for x in rot]) if rot is not None else a_rot
    b_sc = Vector(scale) if scale is not None else a_sc
    step = 1 if (f1 - f0) < 90 else 2
    for f in list(range(f0, f1, step)) + [f1]:
        s = ease((f - f0) / max(1, f1 - f0), kind)
        ob.location = a_loc.lerp(b_loc, s); ob.keyframe_insert("location", frame=f)
        ob.rotation_euler = Euler([a + (b - a) * s for a, b in zip(a_rot, b_rot)]); ob.keyframe_insert("rotation_euler", frame=f)
        ob.scale = a_sc.lerp(b_sc, s); ob.keyframe_insert("scale", frame=f)
    return ob


def pop_in(ob, t, dur=0.35, final=None):
    """scale up from nothing with a small overshoot at time t"""
    sc = Vector(final) if final else ob.scale.copy()
    ob.scale = (0.001, 0.001, 0.001); ob.keyframe_insert("scale", frame=max(1, fr(t) - 1))
    f0, f1 = fr(t), fr(t + dur)
    for f in range(f0, f1 + 1):
        ob.scale = sc * max(0.001, ease((f - f0) / max(1, f1 - f0), "back")); ob.keyframe_insert("scale", frame=f)
    return ob


def show_at(ob, t_on=None, t_off=None):
    """hard on/off: hidden before t_on and after t_off"""
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = t_on is not None; o.keyframe_insert("hide_render", frame=1)     # the state before anything happens
        if t_on is not None:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=fr(t_on))
        if t_off is not None:
            o.hide_render = True; o.keyframe_insert("hide_render", frame=fr(t_off))
        _constant(o)


def wobble(ob, t0, t1, axis=2, amp=0.05, hz=2.0, what="location"):
    """a sine shake/bounce on one axis between t0 and t1 (bridges, boats, nervous objects)"""
    f0, f1 = fr(t0), fr(t1)
    base = getattr(ob, what).copy()
    for f in range(f0, f1 + 1):
        t = (f - f0) / FPS
        env = min(1.0, (f - f0) / 8, (f1 - f) / 8)
        v = base.copy(); v[axis] = base[axis] + amp * env * math.sin(2 * math.pi * hz * t)
        setattr(ob, what, v); ob.keyframe_insert(what, frame=f)
    setattr(ob, what, base)


def bounce_value(t, t0, t1, amp, hz, grow=0.0, steps=False):
    """the shared shake curve of Char.bounce and prop_bounce (so people and floors move as one)"""
    if not (t0 <= t < t1): return 0.0
    env = min(1.0, (t - t0) / 0.25, (t1 - t) / 0.25)
    g = 1 + grow * (t - t0) / max(1e-3, t1 - t0)
    w = (2 * abs(math.sin(math.pi * hz * t)) - 1) if steps else math.sin(2 * math.pi * hz * (t - t0))
    return amp * env * g * w


def prop_bounce(ob, t0, t1, amp=0.05, hz=2.6, axis=2, grow=0.0, steps=False):
    """shake a prop (a bridge deck, a boat) with the same curve as Char.bounce: give both the same numbers"""
    base = ob.location.copy()
    for f in range(max(1, fr(t0) - 1), fr(t1) + 2):
        v = base.copy(); v[axis] += bounce_value((f - 1) / FPS, t0, t1, amp, hz, grow, steps)
        ob.location = v; ob.keyframe_insert("location", frame=f)
    ob.location = base


# ------------------------------------------------------------------ props (stylized, game-like)

PAL = {"wood": "#8a5a36", "dark_wood": "#5a3820", "stone": "#9a958c", "roof_red": "#a8442f", "roof_slate": "#4c5466",
       "leaf": "#4f8f3a", "leaf2": "#6aa84f", "trunk": "#6b4a2f", "grass": "#5e9a3e", "dirt": "#8a6a48", "water": "#1f5f8f",
       "brass": "#d4a23c", "iron": "#3a3d44", "cream": "#efe4cc", "brick": "#a6533b"}


def tree(at, kind="round", h=4.0, seed=None, leaf=None):
    """round (blob crown), pine (stacked cones) or palm"""
    rr = rnd(seed if seed is not None else int(abs(at[0] * 13 + at[1] * 7)))
    x, y, z = at
    parts = [cyl(h * 0.05, h * 0.55, (x, y, z), M(PAL["trunk"], "wood", scale=0.5), r2=h * 0.035, seg=10, name="trunk")]
    lc = leaf or rr.choice([PAL["leaf"], PAL["leaf2"], "#3f7f3a"])
    if kind == "pine":
        for i in range(3):
            parts.append(cone(h * (0.32 - i * 0.07), h * 0.42, (x, y, z + h * (0.3 + i * 0.2)), M(lc, "paint", var=0.25), seg=12, name="pine"))
    elif kind == "palm":
        for i in range(7):
            a = i / 7 * 6.28
            parts.append(ball(h * 0.22, (x + math.cos(a) * h * 0.18, y + math.sin(a) * h * 0.18, z + h * 0.58), M(lc, "paint", var=0.25), squash=(1.4, 0.5, 0.25), name="frond"))
    else:
        for i in range(5):
            dx, dy, dz = rr.uniform(-.25, .25) * h, rr.uniform(-.25, .25) * h, rr.uniform(0.55, 0.85) * h
            parts.append(ball(h * rr.uniform(0.22, 0.3), (x + dx * 0.6, y + dy * 0.6, z + dz), M(lc, "paint", var=0.25), noise=0.18, seg=14, seed=rr.randint(0, 999), name="leaves"))
    return group(parts, "tree")


def bush(at, r=0.6, seed=None, color=None):
    rr = rnd(seed if seed is not None else int(abs(at[0] * 31 + at[1] * 17)))
    parts = [ball(r * rr.uniform(0.7, 1.0), (at[0] + rr.uniform(-r, r) * 0.6, at[1] + rr.uniform(-r, r) * 0.6, at[2] + r * 0.5),
                  M(color or PAL["leaf"], "paint", var=0.3), noise=0.2, seg=12, seed=rr.randint(0, 999), name="bush") for _ in range(3)]
    return group(parts, "bush")


def rock(at, size=1.0, seed=1, color="#8b8478"):
    return rock_shape(size, at, M(color, "rock", scale=1.2), seed=seed)


def lamp_post(at, h=3.2, lit=True, color="#2b2d33"):
    x, y, z = at
    parts = [cyl(0.06, h, (x, y, z), M(color, "metal"), seg=12, name="post"),
             cyl(0.14, 0.12, (x, y, z), M(color, "metal"), seg=12, name="base"),
             box((0.28, 0.28, 0.36), (x, y, z + h), M(color, "metal"), bevel=0.02, name="lamp_cage"),
             box((0.2, 0.2, 0.28), (x, y, z + h + 0.04), M("#ffd27a", "glow", emit=6.0 if lit else 0.3), bevel=0.01, name="lamp_glass"),
             cone(0.24, 0.16, (x, y, z + h + 0.36), M(color, "metal"), seg=4, name="lamp_cap")]
    if lit:
        parts.append(light("POINT", (x, y, z + h + 0.15), energy=60, color=(1, 0.75, 0.45), radius=0.15, reach=12))
    return group(parts, "lamp")


def fence(a, b, h=0.9, color=PAL["wood"], gap=1.2):
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / gap) + 1)
    parts = []
    for i in range(n):
        p = a.lerp(b, i / (n - 1))
        parts.append(box((0.08, 0.08, h), p, M(color, "wood", scale=0.4), bevel=0.015, name="fence_post"))
    d = b - a; ang = math.degrees(math.atan2(d.y, d.x))
    for zz in (h * 0.4, h * 0.8):
        m = (a + b) / 2
        parts.append(box((d.length, 0.04, 0.09), (m.x, m.y, a.z + zz), M(color, "wood", scale=0.4), rot=(0, 0, ang), bevel=0.01, name="fence_rail"))
    return group(parts, "fence")


def bench(at, rot=0, color=PAL["wood"]):
    x, y, z = at
    p = [box((1.6, 0.45, 0.06), (0, 0, 0.45), M(color, "planks", scale=0.5), name="seat"),
         box((1.6, 0.06, 0.4), (0, 0.2, 0.55), M(color, "planks", scale=0.5), name="back")]
    for sx in (-0.7, 0.7):
        p.append(box((0.06, 0.45, 0.45), (sx, 0, 0), M(PAL["iron"], "metal"), name="leg"))
    g = group(p, "bench"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def barrel(at, r=0.32, h=0.85, color=PAL["wood"]):
    p = [cyl(r, h, at, M(color, "wood", scale=0.3), seg=20, name="barrel")]
    for zz in (0.12, h - 0.16):
        p.append(cyl(r * 1.03, 0.05, (at[0], at[1], at[2] + zz), M(PAL["iron"], "metal"), seg=20, name="hoop"))
    return group(p, "barrel")


def crate(at, s=0.7, color="#a8784a", rot=0):
    return box((s, s, s), at, M(color, "planks", scale=0.35), bevel=0.03, rot=(0, 0, rot), name="crate")


def cart(at, rot=0, color="#8a5a36"):
    p = [box((1.8, 1.0, 0.12), (0, 0, 0.55), M(color, "planks", scale=0.4), name="cart_bed")]
    for sy in (-0.52, 0.52):
        p.append(box((1.8, 0.06, 0.35), (0, sy, 0.62), M(color, "planks", scale=0.4), name="cart_side"))
        w = cyl(0.42, 0.08, (0.3, sy * 1.12, 0.42), M(PAL["dark_wood"], "wood"), axis="Y", seg=20, name="wheel")
        p.append(w)
    p.append(box((1.4, 0.06, 0.06), (1.5, 0, 0.6), M(color, "wood"), name="handle"))
    g = group(p, "cart"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def flag(at, h=3.0, color="#c0392b", color2=None, wave=True):
    x, y, z = at
    pole = cyl(0.04, h, at, M("#d8d2c4", "metal"), seg=10, name="pole")
    cloth = plane((1.0, 0.65), (x + 0.5, y, z + h - 0.38), M(color, "fabric") if not color2 else M(color, "stripes", color2=color2, scale=0.3), rot=(90, 0, 0), name="flag", subdiv=6)
    if wave:
        wv = cloth.modifiers.new("wave", "WAVE"); wv.height = 0.06; wv.width = 0.5; wv.speed = 0.08; wv.use_normal = False
        wv.use_x = True; wv.use_y = False
    return group([pole, cloth], "flag")


def window(at, w=0.9, h=1.2, rot=0, frame="#efe4cc", lit=False, shutters=None):
    """a window on a wall that faces -Y (rotate with rot degrees around Z)"""
    p = [box((w + 0.16, 0.08, h + 0.16), (0, 0, -0.08), M(frame), bevel=0.02, name="win_frame"),
         box((w, 0.1, h), (0, -0.01, 0), M("#ffd98a", "glow", emit=3.0) if lit else M("#2c3e57", "glass", rough=0.1), bevel=0.0, name="win_glass"),
         box((0.05, 0.12, h), (0, -0.02, 0), M(frame), bevel=0.0, name="win_bar"),
         box((w, 0.12, 0.05), (0, -0.02, h / 2 - 0.025), M(frame), bevel=0.0, name="win_bar2"),
         box((w + 0.3, 0.2, 0.07), (0, -0.06, -0.12), M(frame), bevel=0.02, name="sill")]
    if shutters:
        for s in (-1, 1):
            p.append(box((w * 0.45, 0.05, h + 0.1), (s * (w / 2 + w * 0.26), -0.03, -0.05), M(shutters, "planks", scale=0.25), bevel=0.01, name="shutter"))
    g = group(p, "window"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def door(at, w=1.0, h=2.1, rot=0, color="#6e3b23", frame="#efe4cc"):
    p = [box((w + 0.2, 0.1, h + 0.1), (0, 0.0, 0), M(frame), bevel=0.02, name="door_frame"),
         box((w, 0.12, h), (0, -0.02, 0), M(color, "planks", scale=0.3), bevel=0.02, name="door"),
         ball(0.05, (w * 0.35, -0.1, h * 0.48), M(PAL["brass"], "gold"), name="knob")]
    g = group(p, "door"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def house(at, w=5.0, d=4.0, h=3.2, wall="#e9d8b8", roof=PAL["roof_red"], floors=1, rot=0, lit=False, trim="#efe4cc", door_color="#6e3b23", seed=None, chimney=True):
    """a stylized house whose front faces -Y: walls, gabled roof, windows, a door, a chimney"""
    rr = rnd(seed if seed is not None else int(abs(at[0] * 3 + at[1] * 5)))
    H = h * floors
    p = [box((w, d, H), (0, 0, 0), M(wall, "paint", var=0.1), bevel=0.04, name="walls"),
         box((w + 0.12, d + 0.12, 0.25), (0, 0, 0), M("#8d8478", "stone", scale=0.6), bevel=0.02, name="plinth")]
    rp = [(-w / 2 - 0.35, H - 0.1), (w / 2 + 0.35, H - 0.1), (0, H + w * 0.42)]
    p.append(prism(rp, d + 0.5, (0, 0, 0), M(roof, "brick", scale=0.5, color2=roof), name="roof"))
    if chimney:
        cx = rr.choice([-1, 1]) * w * 0.28
        p.append(box((0.5, 0.5, w * 0.42), (cx, 0.4, H + w * 0.12), M(PAL["brick"], "brick", scale=0.6), bevel=0.02, name="chimney"))
    ncol = max(1, int(w / 1.6))
    for f in range(floors):
        for i in range(ncol):
            x = -w / 2 + w * (i + 0.5) / ncol
            if f == 0 and i == ncol // 2:
                p.append(door((x, -d / 2 - 0.02, 0.25), rot=0, color=door_color, frame=trim)); continue
            p.append(window((x, -d / 2 - 0.03, f * h + h * 0.55), w=0.8, h=1.0, frame=trim, lit=lit and rr.random() < 0.7,
                            shutters=rr.choice([None, "#3f6e8f", "#5b7f3a", "#8e3b30"])))
    g = group(p, "house"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def house_row(start, n=5, facing=0, spacing=0.3, seed=3, lit=False, floors=(1, 3)):
    """a street front of n houses, side by side along +X from `start`, fronts facing -Y (rotate with facing deg)"""
    rr = rnd(seed)
    walls = ["#e9d8b8", "#d9b38c", "#c98f6b", "#e6c88f", "#bfa38a", "#d7c7a8", "#b9c4c9", "#e3b9a0"]
    roofs = [PAL["roof_red"], PAL["roof_slate"], "#7a4a3a", "#5d6b4f", "#8c3b2e"]
    out, x = [], 0.0
    for i in range(n):
        w = rr.uniform(4.0, 6.0); fl = rr.randint(*floors)
        hs = house((x + w / 2, 0, 0), w=w, d=rr.uniform(4, 5), h=3.0, floors=fl, wall=rr.choice(walls), roof=rr.choice(roofs), lit=lit, seed=rr.randint(0, 999))
        out.append(hs); x += w + spacing
    g = group(out, "street"); g.location = start; g.rotation_euler = (0, 0, math.radians(facing)); return g


def table(at, w=1.6, d=0.9, h=0.78, color=PAL["wood"], rot=0):
    p = [box((w, d, 0.07), (0, 0, h - 0.07), M(color, "planks", scale=0.4), bevel=0.02, name="table_top")]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box((0.07, 0.07, h - 0.07), (sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0), M(color, "wood"), bevel=0.01, name="table_leg"))
    g = group(p, "table"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def chair(at, rot=0, color=PAL["wood"]):
    p = [box((0.5, 0.5, 0.06), (0, 0, 0.45), M(color, "wood"), bevel=0.01, name="seat"),
         box((0.5, 0.06, 0.55), (0, 0.22, 0.5), M(color, "wood"), bevel=0.01, name="back")]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box((0.05, 0.05, 0.45), (sx * 0.2, sy * 0.2, 0), M(color, "wood"), name="leg"))
    g = group(p, "chair"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def shelf(at, w=1.6, h=2.0, rot=0, color=PAL["dark_wood"], seed=4):
    rr = rnd(seed)
    p = [box((w, 0.4, h), (0, 0.2, 0), M(color, "wood"), bevel=0.02, name="shelf_back")]
    for k in range(4):
        z = 0.15 + k * (h - 0.2) / 4
        p.append(box((w, 0.42, 0.04), (0, 0.0, z), M(color, "wood"), name="shelf_board"))
        x = -w / 2 + 0.08
        while x < w / 2 - 0.1:
            bw = rr.uniform(0.04, 0.09); bh = rr.uniform(0.22, 0.34)
            p.append(box((bw, 0.25, bh), (x + bw / 2, -0.05, z + 0.04), M(rr.choice(["#8e3b30", "#2f5d7c", "#3f6e4f", "#c9a24b", "#5b4a7a"])), bevel=0.005, name="book"))
            x += bw + 0.005
    g = group(p, "shelf"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def candle(at, h=0.25, lit=True):
    p = [cyl(0.035, h, at, M("#f3ead2"), seg=12, name="candle"),
         ball(0.025, (at[0], at[1], at[2] + h + 0.03), M("#ffb347", "glow", emit=12.0), squash=(0.7, 0.7, 1.4), name="flame")]
    if lit:
        p.append(light("POINT", (at[0], at[1], at[2] + h + 0.12), energy=8, color=(1, 0.65, 0.35), radius=0.05, reach=6))
    return group(p, "candle")


def lantern(at, color="#2b2d33"):
    p = [box((0.22, 0.22, 0.3), at, M(color, "metal"), bevel=0.01, name="lantern"),
         box((0.16, 0.16, 0.22), (at[0], at[1], at[2] + 0.04), M("#ffcf6e", "glow", emit=8.0), name="lantern_glow"),
         light("POINT", (at[0], at[1], at[2] + 0.15), energy=25, color=(1, 0.7, 0.4), radius=0.1, reach=8)]
    return group(p, "lantern")


def sign(text, at, w=2.0, h=0.7, rot=0, board="#6b4423", ink="#f4ecd8", posts=True, size=None):
    """a wooden sign with words, facing -Y"""
    p = [box((w, 0.08, h), (0, 0, 0), M(board, "planks", scale=0.4), bevel=0.02, name="sign_board"),
         text3d(text, (0, -0.06, h / 2), size=size or h * 0.42, mat=M(ink), depth=0.01, name="sign_text")]
    if posts:
        for sx in (-w * 0.4, w * 0.4):
            p.append(box((0.08, 0.08, 1.2), (sx, 0.05, -1.2), M(board, "wood"), name="sign_post"))
    g = group(p, "sign"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def clouds(center, n=12, radius=70, height=(14, 26), seed=2, color="#ffffff"):
    """puffy 3D clouds in a ring around a set"""
    rr = rnd(seed); out = []
    for i in range(n):
        a = rr.uniform(0, 6.28); d = rr.uniform(radius * 0.6, radius)
        c = Vector(center) + Vector((math.cos(a) * d, math.sin(a) * d, rr.uniform(*height)))
        s = rr.uniform(2.5, 5.0)
        parts = [ball(s * rr.uniform(0.6, 1.0), c + Vector((rr.uniform(-1.5, 1.5) * s, rr.uniform(-0.4, 0.4) * s, rr.uniform(-0.2, 0.3) * s)),
                      M(color, "paint", var=0.04, rough=1.0, emit=0.6), squash=(1.3, 1.0, 0.7), seg=14, noise=0.1, seed=rr.randint(0, 999), name="cloud") for _ in range(4)]
        out.append(group(parts, "cloud"))
    return out


def mountains(center, n=9, dist=(110, 170), h=(22, 48), color="#a3bde0", seed=5, haze=0.55, snow=True):
    """a ring of distant stylized mountains for the horizon: wide jagged peaks, pale and hazy so they sit far away"""
    rr = rnd(seed); out = []
    m = M(color, "rock", scale=12, var=0.10, emit=haze)
    ms = M("#f4f7fb", "snow", emit=haze * 0.8)
    for i in range(n):
        a = rr.uniform(0, 6.28); d = rr.uniform(*dist)
        p = Vector(center) + Vector((math.cos(a) * d, math.sin(a) * d, -1))
        hh = rr.uniform(*h)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=11, radius1=hh * rr.uniform(1.5, 2.1), radius2=hh * 0.06, depth=hh)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > hh * 0.5], cuts=2)
        for v in bm.verts:
            v.co.z += hh / 2
            k = 1 - v.co.z / hh
            if 0.02 < v.co.z < hh * 0.98:
                v.co.x *= 1 + rr.uniform(-0.18, 0.18) * k; v.co.y *= 1 + rr.uniform(-0.18, 0.18) * k; v.co.z *= 1 + rr.uniform(-0.08, 0.06)
        me = bpy.data.meshes.new("mountain"); bm.to_mesh(me); bm.free()
        ob = _link(bpy.data.objects.new("mountain", me)); ob.location = p; ob.rotation_euler = (0, 0, rr.uniform(0, 6.28))
        me.materials.append(m)
        if snow:
            me.materials.append(ms)
            for poly in me.polygons:
                if poly.center.z > hh * 0.72: poly.material_index = 1
        out.append(ob)
    return out


def scatter(center, size=(30, 30), n=300, kinds=("tuft", "tuft", "flower"), seed=7, avoid=(), colors=None, grass="#4fae3c"):
    """small ground detail: grass tufts, flowers and pebbles spread over an area (cheap: they share meshes).
    avoid = list of (x0, y0, x1, y1) rectangles in world metres to keep clear (paths, roads, water)."""
    rr = rnd(seed); c = Vector(center)
    colors = colors or ["#f5d742", "#ffffff", "#e94f6b", "#9a6bff", "#ff9a3c"]
    meshes = {}

    def tuft_mesh():
        bm = bmesh.new()
        for k in range(5):
            ang = k / 5 * 6.28 + rr.uniform(0, 0.5); lean = rr.uniform(0.04, 0.09); hgt = rr.uniform(0.16, 0.28)
            base = Vector((math.cos(ang) * 0.03, math.sin(ang) * 0.03, 0))
            tip = Vector((math.cos(ang) * lean, math.sin(ang) * lean, hgt))
            side = Vector((-math.sin(ang), math.cos(ang), 0)) * 0.018
            bm.faces.new([bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)])
        me = bpy.data.meshes.new("tuft"); bm.to_mesh(me); bm.free(); me.materials.append(M(grass, "paint", var=0.08)); return me

    def flower_mesh(col):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.008, radius2=0.008, depth=0.2)
        for v in bm.verts: v.co.z += 0.1
        r = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=0.045)
        for v in r["verts"]: v.co.z = v.co.z * 0.5 + 0.21
        me = bpy.data.meshes.new("flower"); bm.to_mesh(me); bm.free()
        me.materials.append(M("#3f8f30")); me.materials.append(M(col, "paint", emit=0.15))
        for poly in me.polygons:
            if poly.center.z > 0.19: poly.material_index = 1
        return me

    def pebble_mesh():
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.07)
        for v in bm.verts: v.co.z *= 0.5; v.co *= 0.8 + 0.4 * rr.random()
        me = bpy.data.meshes.new("pebble"); bm.to_mesh(me); bm.free(); me.materials.append(M("#9a958c", "rock")); return me

    placed = 0; tries = 0
    while placed < n and tries < n * 6:
        tries += 1
        p = c + Vector((rr.uniform(-0.5, 0.5) * size[0], rr.uniform(-0.5, 0.5) * size[1], 0))
        if any(x0 <= p.x <= x1 and y0 <= p.y <= y1 for (x0, y0, x1, y1) in avoid): continue
        kind = rr.choice(kinds)
        key = kind if kind != "flower" else "flower" + str(rr.randrange(len(colors)))
        if key not in meshes:
            meshes[key] = tuft_mesh() if kind == "tuft" else pebble_mesh() if kind == "pebble" else flower_mesh(colors[int(key[6:])])
        ob = _link(bpy.data.objects.new(kind, meshes[key])); ob.location = p
        ob.rotation_euler = (0, 0, rr.uniform(0, 6.28)); sc_ = rr.uniform(0.8, 1.4); ob.scale = (sc_, sc_, sc_)
        placed += 1
    return placed


def terrain(center, size=(80, 80), color=PAL["grass"], kind="grass", hills=0.6, seed=1, scale=3.0):
    """a ground plane with soft bumps (the floor of an outdoor set)"""
    sx, sy = size
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=60, size=0.5)
    rr = rnd(seed); ph = [rr.uniform(0, 6.28) for _ in range(4)]
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy
        r = math.hypot(v.co.x, v.co.y) / (max(sx, sy) * 0.5)
        h = hills * (math.sin(v.co.x * 0.13 + ph[0]) * math.cos(v.co.y * 0.11 + ph[1]) + 0.5 * math.sin(v.co.x * 0.31 + ph[2]) * math.sin(v.co.y * 0.27 + ph[3]))
        v.co.z = h * min(1.0, max(0.0, (r - 0.15) / 0.35))
    me = bpy.data.meshes.new("terrain"); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new("terrain", me)); ob.location = center
    return _finish(ob, M(color, kind, scale=scale), 0)


def water(center, size=(40, 20), color=PAL["water"], z=0.0):
    sx, sy = size
    ob = plane((sx, sy), (center[0], center[1], center[2] + z), M(color, "water"), name="water", subdiv=0)
    return ob


def road(a, b, w=4.0, color="#8a8378", kind="cobble"):
    a, b = Vector(a), Vector(b); d = b - a
    ob = box((d.length, w, 0.06), ((a + b) / 2), M(color, kind, scale=1.0), bevel=0.02, rot=(0, 0, math.degrees(math.atan2(d.y, d.x))), name="road")
    return ob


def rails(a, b, gauge=1.435, sleeper="#6b4a2f", rail="#5a5d66"):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; ang = math.degrees(math.atan2(d.y, d.x))
    u = d.normalized(); nrm = Vector((-u.y, u.x, 0))
    p = []
    n = int(L / 0.65)
    for i in range(n):
        c = a + u * (i + 0.5) * L / n
        p.append(box((0.24, gauge + 0.9, 0.14), c, M(sleeper, "wood", scale=0.4), bevel=0.02, rot=(0, 0, ang), name="sleeper"))
    for s in (-1, 1):
        c = (a + b) / 2 + nrm * s * gauge / 2
        p.append(box((L, 0.08, 0.12), c + Vector((0, 0, 0.14)), M(rail, "metal"), bevel=0.01, rot=(0, 0, ang), name="rail"))
    p.append(box((L, gauge + 1.6, 0.1), (a + b) / 2 - Vector((0, 0, 0.02)), M("#8c8378", "cobble", scale=0.35), bevel=0.05, rot=(0, 0, ang), name="ballast"))
    return group(p, "rails")


def chain(a, b, sag=0.3, link=0.12, mat=None):
    """an iron chain hanging between two points (built from torus-like links)"""
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / link))
    out = []
    mat = mat or M(PAL["iron"], "metal")
    for i in range(n):
        s = (i + 0.5) / n
        p = a.lerp(b, s) - Vector((0, 0, sag * 4 * s * (1 - s)))
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=10, radius=link * 0.45)
        me = bpy.data.meshes.new("link"); bm.to_mesh(me); bm.free()
        ob = _link(bpy.data.objects.new("link", me)); ob.location = p
        sk = ob.modifiers.new("skin", "SKIN")
        for v in me.skin_vertices[0].data: v.radius = (link * 0.09, link * 0.09)
        d = b - a
        ob.rotation_euler = (math.radians(90) if i % 2 else 0, 0, math.atan2(d.y, d.x))
        ob.data.materials.append(mat)
        out.append(ob)
    return group(out, "chain")


def arrow(at, length=1.5, color="#ffffff", rot=(0, 0, 0), name="arrow"):
    """a fat white arrow (forces, flows) pointing along +X before rotation"""
    L = length; w = L * 0.18
    prof = [(0, -w / 2), (L * 0.62, -w / 2), (L * 0.62, -w), (L, 0), (L * 0.62, w), (L * 0.62, w / 2), (0, w / 2)]
    ob = prism([(x, z) for x, z in prof], w * 0.5, at, M(color, emit=0.6), name=name)
    ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def crowd_spots(center, n, spread=(4, 3), seed=1, min_gap=0.7):
    """n ground spots around center for crowd characters, never closer than min_gap"""
    rr = rnd(seed); pts = []
    tries = 0
    while len(pts) < n and tries < n * 200:
        tries += 1
        p = Vector(center) + Vector((rr.uniform(-1, 1) * spread[0], rr.uniform(-1, 1) * spread[1], 0))
        if all((p - q).length >= min_gap for q in pts): pts.append(p)
    return pts


def splash(at, t, size=1.0, n=14, seed=None, color="#e8f4ff"):
    """water splash at time t: droplets fly up and fall back, plus a ring that spreads and fades"""
    rr = rnd(seed if seed is not None else int(t * 100))
    at = Vector(at)
    m = M(color, "paint", var=0.05, rough=0.15, emit=0.4)
    for i in range(n):
        a = rr.uniform(0, 6.28); sp = rr.uniform(0.4, 1.0) * size
        d = ball(rr.uniform(0.05, 0.11) * size, at, m, seg=10, name="drop")
        vx, vy, vz = math.cos(a) * sp * 1.2, math.sin(a) * sp * 1.2, rr.uniform(2.2, 3.6) * size
        f0 = fr(t)
        d.scale = (0.001,) * 3; d.keyframe_insert("scale", frame=max(1, f0 - 1))
        for f in range(f0, f0 + 26):
            tt = (f - f0) / FPS
            z = vz * tt - 4.9 * tt * tt
            d.location = at + Vector((vx * tt, vy * tt, max(-0.3, z)))
            d.scale = (1, 1, 1) if z > -0.05 else (0.001,) * 3
            d.keyframe_insert("location", frame=f); d.keyframe_insert("scale", frame=f)
    ring = cyl(0.3 * size, 0.04, at + Vector((0, 0, 0.02)), M("#ffffff", "paint", emit=0.6, alpha=0.8), seg=32, name="ring")
    ring.scale = (0.001,) * 3; ring.keyframe_insert("scale", frame=max(1, fr(t) - 1))
    key_move(ring, t, t + 0.9, scale=(4, 4, 1), frm=None, kind="out")
    ring.scale = (0.001,) * 3; ring.keyframe_insert("scale", frame=fr(t + 0.95))
    return ring


# ------------------------------------------------------------------ fast keyframes

class _Keys:
    """collects per-frame values and writes whole F-curves at once (much faster than keyframe_insert per frame)"""

    def __init__(self):
        self.d = {}

    def _put(self, idb, path, index, f, v, interp):
        k = (idb.as_pointer(), path, index)
        if k not in self.d: self.d[k] = (idb, path, index, {}, interp)
        self.d[k][3][f] = v

    def vec(self, idb, path, f, v, interp=1):
        for i, x in enumerate(v): self._put(idb, path, i, f, float(x), interp)

    def val(self, idb, path, f, v, interp=1):
        self._put(idb, path, -1, f, float(v), interp)

    def const(self, idb, path, f, v):
        self._put(idb, path, -1, f, float(v), 0)

    def flush(self):
        for (idb, path, index, fv, interp) in self.d.values():
            if idb.animation_data is None: idb.animation_data_create()
            if idb.animation_data.action is None:
                idb.animation_data.action = bpy.data.actions.new(idb.name + "_act")
            act = idb.animation_data.action
            idx = max(0, index)
            try:
                fc = act.fcurve_ensure_for_datablock(idb, path, index=idx)
            except AttributeError:
                fc = act.fcurves.find(path, index=idx) or act.fcurves.new(path, index=idx)
            items = sorted(fv.items())
            old = [(int(k.co[0]), k.co[1]) for k in fc.keyframe_points]
            if old:
                merged = dict(old); merged.update(items); items = sorted(merged.items())
                fc.keyframe_points.clear()
            n = len(items)
            fc.keyframe_points.add(n)
            co = [x for f, v in items for x in (f, v)]
            fc.keyframe_points.foreach_set("co", co)
            cuts = self.cuts.get(idb.as_pointer(), set()) if hasattr(self, "cuts") else set()
            fc.keyframe_points.foreach_set("interpolation", [0 if (interp == 0 or f in cuts) else 1 for f, v in items])
            fc.update()
        self.d = {}


KEYS = _Keys()
KEYS.cuts = {}

# ------------------------------------------------------------------ characters (flat 2D cut-outs in 3D)

_CAST = None


def _cast():
    global _CAST
    if _CAST is None:
        _CAST = json.load(open(os.path.join(STORY, "cast", "meta.json"), encoding="utf-8"))
    return _CAST


def _img(path):
    if path not in _IMGS:
        im = bpy.data.images.load(path, check_existing=True); im.alpha_mode = "STRAIGHT"; _IMGS[path] = im
    return _IMGS[path]


def _cutout_mat(path, flat=0.8):
    key = "cut|" + path
    if key in _MATS: return _MATS[key]
    m = bpy.data.materials.new(os.path.basename(path)); _MATS[key] = m
    m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = _img(path); t.interpolation = "Linear"; t.extension = "CLIP"
    L.new(t.outputs["Color"], b.inputs["Base Color"]); L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    L.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = flat
    b.inputs["Roughness"].default_value = 1.0; _try(b.inputs["Specular IOR Level"], "default_value", 0.0)
    _try(m, "surface_render_method", "DITHERED"); _try(m, "use_transparent_shadow", True)
    _try(m, "blend_method", "CLIP"); _try(m, "shadow_method", "CLIP")
    m.use_backface_culling = False
    return m


def _cutout(path, wh, pivot, name):
    """a vertical plane (XZ, facing -Y) showing a PNG; wh and pivot in metres, pivot measured from the image's top-left"""
    w, h = wh; px, py = pivot
    bm = bmesh.new()
    vs = [bm.verts.new((-px, 0, py - h)), bm.verts.new((w - px, 0, py - h)), bm.verts.new((w - px, 0, py)), bm.verts.new((-px, 0, py))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): loop[uv].uv = co
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me))
    ob.data.materials.append(_cutout_mat(path))
    ob.visible_shadow = True
    return ob


class Char:
    """one flat character standing in the 3D set, always turned to the camera.
    at = ground point, face = 1 (looks right on screen) or -1 (left), scale = overall size (1.0 = 1.6 m tall)."""

    def __init__(self, name, at, face=1, scale=1.0, expr="neutral"):
        meta = _cast()
        if name not in meta["chars"]:
            raise KeyError(f"no character '{name}' in story/cast.json (have: {sorted(meta['chars'])[:12]})")
        cm = meta["chars"][name]; self.name = name
        d = os.path.join(STORY, "cast", name)
        k = scale * cm.get("height", 1.0); self.k = k
        self.root = bpy.data.objects.new(f"char_{name}", None); _link(self.root)
        self.root.location = at; self.root.scale = (k, k, k)
        self.face0 = face
        # LOCKED_TRACK drops a negative scale on the root, so the mirror (face=-1) lives on a child empty no constraint touches
        self.flip = bpy.data.objects.new(f"flip_{name}", None); _link(self.flip)
        self.flip.parent = self.root; self.flip.scale = (face, 1, 1)
        con = self.root.constraints.new("LOCKED_TRACK"); con.target = bpy.context.scene.camera
        con.track_axis = "TRACK_NEGATIVE_Y"; con.lock_axis = "LOCK_Z"
        LEG, ARM = meta["leg"], meta["arm"]; BW, BH = meta["body"]; HD = meta["head_d"]
        self.hip = LEG
        self.body_z = LEG - 0.04
        self.shoulder_z = self.body_z + BH - 0.15
        self.head_z = self.body_z + BH - 0.03 + HD * 0.42
        P = lambda part, img: _cutout(os.path.join(d, img), (cm[part]["w"], cm[part]["h"]), cm[part]["pivot"], f"{name}_{img[:-4]}")
        self.leg_l = P("leg_l", "leg_l.png"); self.leg_r = P("leg_r", "leg_r.png")
        self.body = P("body", "body.png")
        self.arm_l = P("arm", "arm.png"); self.arm_r = P("arm", "arm.png")
        self.head = P("head", "head.png")
        self.faces = {}
        for fn in sorted(os.listdir(d)):
            if fn.startswith("face_"):
                _, e, mo = fn[:-4].split("_")
                self.faces[(e, int(mo))] = P("head", fn)
        self.parts = [self.leg_l, self.leg_r, self.body, self.arm_l, self.arm_r, self.head] + list(self.faces.values())
        for o in self.parts: o.parent = self.flip
        for f in self.faces.values():
            f.parent = self.head; f.location = (0, -0.006, 0)
        # base positions (root space; -y is toward the camera)
        self.base = {self.leg_l: Vector((-0.07, 0.006, LEG)), self.leg_r: Vector((0.07, 0.004, LEG)),
                     self.body: Vector((0, 0.0, self.body_z)),
                     self.arm_l: Vector((-(BW / 2 - 0.035), -0.004, self.shoulder_z)), self.arm_r: Vector((BW / 2 - 0.035, -0.006, self.shoulder_z)),
                     self.head: Vector((0, -0.010, self.head_z))}
        self.moves = []        # (t0, t1, a, b, walk, kind)
        self.facing = [(0.0, face)]
        self.exprs = [(0.0, expr)]
        self.talks = []        # (t0, t1)
        self.gestures = []     # (t0, t1, kind)
        self.tilts = []        # (t0, t1, deg)
        self.vis = []          # (t, visible)
        self.gags = []
        self.marches = []
        self.bounces = []
        self.phase = (shash(name) % 628) / 100.0
        self.hz = 1.3
        self.pos0 = Vector(at)
        self.seed = shash(name) & 0xff
        _CHARS.append(self)

    # --- verbs (all times in seconds) ---
    def walk(self, t0, t1, to, face=None, phase=None, hz=1.3):
        """walk to a ground point between t0 and t1 (legs and arms swing). A walk covers about 1.2 m a second.
        phase: give marching soldiers the same phase (0) so they step together; leave None for a natural random step."""
        if face is not None: self.facing.append((t0, face))
        self.moves.append((t0, t1, None, Vector(to), True, "linear", hz, phase)); return self

    def march(self, t0, t1, phase=0.0, hz=1.3):
        """step on the spot (legs swing, no travel): marching in place, stomping, waiting impatiently"""
        self.marches.append((t0, t1, phase, hz)); return self

    def bounce(self, t0, t1, amp=0.08, hz=2.6, axis=2, grow=0.0, steps=False):
        """an extra shake added to the position (axis 2 = up/down, 0 = sideways): standing on a bouncing bridge, a boat, a shaking floor.
        grow > 0 makes it get bigger over time (amp * (1 + grow * s)). steps=True dips on every footfall of an in-step walk
        (walk/march phase 0): use the same numbers in prop_bounce() on the floor so feet and floor move together."""
        self.bounces.append((t0, t1, amp, hz, axis, grow, steps)); return self

    def move(self, t0, t1, to, kind="inout"):
        """slide to a point without walking (carried, falling, floating, sitting down)"""
        self.moves.append((t0, t1, None, Vector(to), False, kind, None, None)); return self

    def turn(self, t, face):
        self.facing.append((t, face)); return self

    def expr(self, t, name):
        """swap the face at time t: neutral happy grin smug angry shocked worried sad laugh sleep determined"""
        self.exprs.append((t, name)); return self

    def say(self, t0, t1):
        """mouth flaps on the spoken words between t0 and t1 (use T.line(i) for a quoted line)"""
        self.talks.append((t0, t1)); return self

    def gesture(self, t0, t1, kind):
        """arm pose between t0 and t1: point, raise, wave, shrug, hips, hold, scratch, fist, facepalm, reach, salute, cover"""
        self.gestures.append((t0, t1, kind)); return self

    def tilt(self, t0, t1, deg):
        """lean the whole body (deg > 0 leans back, < 0 forward) between t0 and t1"""
        self.tilts.append((t0, t1, deg)); return self

    def hide(self, t):
        self.vis.append((t, False)); return self

    def show(self, t):
        self.vis.append((t, True)); return self

    def gag(self, t0, t1, kind):
        """a cartoon effect by the head: steam, sweat, question, exclaim, zzz, stars, sparkle, heart, notes (music), cross (anger mark)"""
        self.gags.append((t0, t1, kind)); return self

    # --- evaluation ---
    def _pos(self, t):
        """position at time t, whether walking, and the step rhythm (hz, phase) of the walk in progress"""
        p = self.pos0.copy(); walking = False; rhythm = (self.hz, self.phase)
        for (t0, t1, a, b, wk, kind, hz, ph) in sorted(self.moves, key=lambda m: m[0]):
            if t < t0: break
            start = p.copy()
            if t >= t1: p = b.copy(); continue
            s = (t - t0) / max(1e-3, t1 - t0)
            p = start.lerp(b, ease(s, "linear" if wk else kind)); walking = wk
            if wk: rhythm = (hz or self.hz, self.phase if ph is None else ph)
            break
        return p, walking, rhythm

    def _at(self, lst, t, default):
        v = default
        for tt, x in sorted(lst, key=lambda e: e[0]):
            if tt <= t + 1e-6: v = x
        return v

    def _arms(self, t, idle):
        """returns (left, right) arm angles in degrees: 0 = hanging down, 90 = straight out to the side, 180 = up"""
        aL, aR = 8 + idle * 4, 8 - idle * 4
        for (t0, t1, kind) in self.gestures:
            if t0 - 0.2 <= t <= t1 + 0.2:
                w = min(1.0, (t - (t0 - 0.2)) / 0.2, ((t1 + 0.2) - t) / 0.2)
                w = ease(w)
                ph = (t - t0)
                gL, gR = {
                    "point": (10, 95), "raise": (155, 155), "wave": (10, 150 + 20 * math.sin(ph * 12)), "shrug": (60, 60),
                    "hips": (150 - 120, 30), "hold": (40, 55), "scratch": (10, 165), "fist": (10, 140 + 12 * math.sin(ph * 14)),
                    "facepalm": (10, 170), "reach": (10, 75), "salute": (10, 150), "cover": (165, 165)}.get(kind, (aL, aR))
                aL, aR = aL + (gL - aL) * w, aR + (gR - aR) * w
        return aL, aR

    def _visible(self, t):
        ev = sorted(self.vis)
        v = not (ev and ev[0][1] is True and ev[0][0] > 0)
        for tt, x in ev:
            if tt <= t + 1e-6: v = x
        return v

    def _active_frames(self):
        """frames where a shot looks at this character's set (characters elsewhere are not baked: faster)"""
        fs = set()
        end = bpy.context.scene.frame_end
        for sh in _SHOTS:
            if min((sh["target"] - self.pos0).length, (sh["target_b"] - self.pos0).length) < 90:
                fs.update(range(max(1, fr(sh["t0"]) - 2), min(end + 2, fr(sh["t1"]) + 3)))
        return sorted(fs)

    def bake(self):
        face_now = "unset"
        K = KEYS
        frames = self._active_frames()
        for f in frames:
            t = (f - 1) / FPS
            p, walking, (whz, wph) = self._pos(t)
            face = self._at(self.facing, t, self.face0)
            k = self.k
            ph = t * whz * 2 * math.pi + wph
            for (m0, m1, mph, mhz) in self.marches:
                if m0 <= t < m1:
                    walking = True; ph = t * mhz * 2 * math.pi + mph
            idle = math.sin(t * 1.7 + self.seed)
            extra = Vector((0, 0, 0))
            for (b0, b1, amp, bhz, axis, grow, steps) in self.bounces:
                extra[axis] += bounce_value(t, b0, b1, amp, bhz, grow, steps)
            bob = 0.035 * abs(math.sin(ph)) if walking else 0.008 * math.sin(t * 2.2 + self.seed)
            loc = p + Vector((0, 0, bob * k)) + extra
            K.vec(self.root, "location", f, loc)
            K.vec(self.root, "scale", f, (k, k, k)); K.vec(self.flip, "scale", f, (face, 1, 1))
            tilt = 0.0
            for (t0, t1, deg) in self.tilts:
                if t0 - 0.2 <= t <= t1 + 0.2:
                    tilt = deg * ease(min(1.0, (t - (t0 - 0.2)) / 0.25, ((t1 + 0.2) - t) / 0.25))
            sway = (3.0 * math.sin(ph) if walking else 1.2 * idle)
            sw = 26 * math.sin(ph) if walking else 0.0
            rot = math.radians(-tilt + sway * 0.4)
            c, sn = math.cos(rot), math.sin(rot)

            def around_hip(v):
                dz = v.z - self.hip
                return Vector((v.x * c + dz * sn, v.y, self.hip + (-v.x * sn + dz * c)))
            K.vec(self.leg_l, "location", f, self.base[self.leg_l]); K.vec(self.leg_l, "rotation_euler", f, (0, math.radians(sw), 0))
            K.vec(self.leg_r, "location", f, self.base[self.leg_r]); K.vec(self.leg_r, "rotation_euler", f, (0, math.radians(-sw), 0))
            K.vec(self.body, "location", f, around_hip(self.base[self.body])); K.vec(self.body, "rotation_euler", f, (0, rot, 0))
            aL, aR = self._arms(t, idle)
            if walking and not any(g0 - 0.2 <= t <= g1 + 0.2 for (g0, g1, _) in self.gestures):
                aL, aR = 12 + 22 * math.sin(ph), 12 - 22 * math.sin(ph)
            K.vec(self.arm_l, "location", f, around_hip(self.base[self.arm_l])); K.vec(self.arm_l, "rotation_euler", f, (0, math.radians(aL) + rot, 0))
            K.vec(self.arm_r, "location", f, around_hip(self.base[self.arm_r])); K.vec(self.arm_r, "rotation_euler", f, (0, -math.radians(aR) + rot, 0))
            hb = self.base[self.head].copy(); hb.z += 0.006 * math.sin(t * 2.2 + self.seed + 1)
            hrot = rot + math.radians(2.5 * math.sin(t * 1.3 + self.seed))
            K.vec(self.head, "location", f, around_hip(hb)); K.vec(self.head, "rotation_euler", f, (0, hrot, 0))
            # face: expression + mouth (sparse visibility keys)
            e = self._at(self.exprs, t, "neutral")
            mo = 0
            for (t0, t1) in self.talks:
                if t0 <= t < t1:
                    for w in T.words_in(t0 - 0.01, t1):
                        if w["s"] <= t < w["e"]:
                            mo = 1 if int((t - w["s"]) * 9) % 2 == 0 else 0
            if (e, mo) not in self.faces: mo = 0
            if (e, 0) not in self.faces: e = "neutral"
            cur = (e, mo) if self._visible(t) else None
            if cur != face_now:
                for key, ob in self.faces.items():
                    K.const(ob, "hide_render", f, key != cur)
                face_now = cur
        if not frames:
            for key, ob in self.faces.items():
                K.const(ob, "hide_render", 1, key != (self._at(self.exprs, 0, "neutral"), 0))
        # hide/show the whole character
        body = [self.leg_l, self.leg_r, self.body, self.arm_l, self.arm_r, self.head]
        ev = sorted(self.vis)
        if ev:
            for o in body: K.const(o, "hide_render", 1, not self._visible(0.0))   # the first key sets the state before it too
            for (t, v) in ev:
                for o in body: K.const(o, "hide_render", fr(t), not v)
        self._bake_gags()

    def _bake_gags(self):
        meta = _cast()
        for i, (t0, t1, kind) in enumerate(self.gags):
            g = meta["gags"].get(kind)
            if not g: print("unknown gag", kind); continue
            path = os.path.join(STORY, "cast", "gags", kind + ".png")
            pos = {"steam": (0.32, -0.03, self.head_z + 0.18), "sweat": (0.3, -0.03, self.head_z + 0.12), "question": (0.0, -0.03, self.head_z + 0.62),
                   "exclaim": (0.05, -0.03, self.head_z + 0.62), "zzz": (0.25, -0.03, self.head_z + 0.35), "stars": (0.0, -0.03, self.head_z + 0.4),
                   "sparkle": (0.35, -0.03, self.head_z + 0.3), "heart": (0.3, -0.03, self.head_z + 0.45),
                   "notes": (0.38, -0.03, self.head_z + 0.3), "cross": (0.3, -0.03, self.head_z + 0.4)}[kind]
            obs = []
            sides = (1, -1) if kind == "steam" else (1,)
            for s in sides:
                ob = _cutout(path, (g["w"], g["h"]), (g["w"] / 2 if kind != "steam" else 0.05, g["h"] / 2), f"{self.name}_gag_{kind}_{i}")
                ob.parent = self.flip; ob.location = (pos[0] * s, pos[1] - 0.01, pos[2]); ob.scale = (s, 1, 1)
                obs.append(ob)
            for ob in obs:
                KEYS.const(ob, "hide_render", 1, True); KEYS.const(ob, "hide_render", fr(t0), False); KEYS.const(ob, "hide_render", fr(t1), True)
                base = ob.location.copy(); bs = ob.scale.copy()
                for f in range(fr(t0), fr(t1) + 1):
                    tt = (f - fr(t0)) / FPS
                    pul = 1 + 0.12 * math.sin(tt * 14) if kind in ("steam", "exclaim", "stars", "cross") else 1.0
                    KEYS.vec(ob, "location", f, base + Vector((0, 0, 0.03 * math.sin(tt * 6))))
                    KEYS.vec(ob, "scale", f, (bs.x * pul, bs.y, bs.z * pul))


def char(name, at, face=1, scale=1.0, expr="neutral"):
    return Char(name, at, face, scale, expr)


# ------------------------------------------------------------------ camera

def orbit_pos(target, yaw, pitch, dist):
    """camera position around a target: yaw 0 = camera south of the target (-Y) looking north, 90 = east; pitch up in degrees"""
    y, p = math.radians(yaw), math.radians(pitch)
    return Vector(target) + dist * Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))


def shot(t0, t1, target, yaw=(0, 0), pitch=(8, 8), dist=(6, 5), lens=(30, 30), target_b=None, look="day", kind="inout",
         fstop=4.0, focus=None, shake=0.0, roll=0.0, whip_out=False):
    """one camera shot from t0 to t1 (seconds). The camera orbits `target` (moving to target_b if given):
    yaw / pitch / dist / lens are (start, end) pairs, so every shot moves. look = the sky preset for this shot.
    fstop: lower = blurrier background (2.0 close-ups, 5.6 wide). shake: metres of handheld wobble.
    whip_out: a fast pan in the last 5 frames, blurred, into the next shot."""
    pair = lambda v: v if isinstance(v, (tuple, list)) and len(v) == 2 and not isinstance(v[0], (tuple, list)) else (v, v)
    _SHOTS.append(dict(t0=t0, t1=t1, target=Vector(target), target_b=Vector(target_b) if target_b is not None else Vector(target),
                       yaw=pair(yaw), pitch=pair(pitch), dist=pair(dist), lens=pair(lens), look=look, kind=kind, fstop=fstop,
                       focus=focus, shake=shake, roll=roll, whip=whip_out))


def _bake_camera():
    cam = bpy.context.scene.camera
    if not _SHOTS: raise RuntimeError("no shots: add shot(...) calls that cover the whole video")
    shots = sorted(_SHOTS, key=lambda s: s["t0"])
    end = bpy.context.scene.frame_end
    t = 0.0
    for s in shots:
        if s["t0"] > t + 0.05: print(f"WARNING: no shot between {t:.2f} and {s['t0']:.2f} s")
        t = max(t, s["t1"])
    if t < (end - 1) / FPS - 0.05: print(f"WARNING: shots stop at {t:.2f} s but the video runs to {(end - 1) / FPS:.2f} s")
    last_look = None
    cut_frames = set()
    for i, s in enumerate(shots):
        f0 = fr(s["t0"]); f1 = min(end + 2, fr(s["t1"]))
        if i + 1 < len(shots): f1 = min(f1, fr(shots[i + 1]["t0"]))
        if s["look"] != last_look:
            _apply_look(s["look"], f0); last_look = s["look"]
        cut_frames.add(f1 - 1)
        for f in range(f0, f1):
            u = (f - f0) / max(1, f1 - f0 - 1)
            e = ease(u, s["kind"])
            tg = s["target"].lerp(s["target_b"], e)
            yaw = lerp(*s["yaw"], e); pitch = lerp(*s["pitch"], e); dist = lerp(*s["dist"], e); lens = lerp(*s["lens"], e)
            if s["whip"] and f >= f1 - 5:
                yaw += (f - (f1 - 5)) ** 2 * 3.0
            pos = orbit_pos(tg, yaw, pitch, dist)
            if s["shake"]:
                tt = f / FPS
                pos += Vector((math.sin(tt * 37.3 + 1), math.sin(tt * 31.1 + 2), math.sin(tt * 43.7 + 3))) * s["shake"]
            q = (tg - pos).to_track_quat("-Z", "Y")
            eul = q.to_euler(); eul.rotate_axis("Z", math.radians(s["roll"]))
            KEYS.vec(cam, "location", f, pos); KEYS.vec(cam, "rotation_euler", f, eul)
            KEYS.val(cam.data, "lens", f, lens)
            fp = Vector(s["focus"]) if s["focus"] is not None else tg
            KEYS.val(cam.data, "dof.focus_distance", f, max(0.2, (fp - pos).length))
            KEYS.val(cam.data, "dof.aperture_fstop", f, s["fstop"])
    KEYS.cuts[cam.as_pointer()] = cut_frames
    KEYS.cuts[cam.data.as_pointer()] = cut_frames
    for idb in (bpy.context.scene.world.node_tree, bpy.data.objects["sun"], bpy.data.objects["sun"].data):
        _constant(idb)


def shot_list():
    return sorted(_SHOTS, key=lambda s: s["t0"])


def finalize():
    """bake every character and the camera. kit/render.py calls this after story/scene.py."""
    import time
    t0 = time.time()
    for c in _CHARS: c.bake()
    _bake_camera()
    KEYS.flush()
    print(f"baked {len(_CHARS)} characters and {len(_SHOTS)} shots in {time.time() - t0:.1f} s")
