"""studio.py: Blender 5.2 EEVEE studio cyclorama, lighting, reflection cards, and locked camera.

Built for vertical 1080x1920 30fps armor-test Shorts matching the classic pink studio format:
  - Seamless curved pastel-pink studio cyclorama (wall #CF748A, floor #E59AB2)
  - Soft 3-point studio lighting + off-camera reflection cards for crisp silver/diamond speculars
  - Locked eye-level tripod camera with subtle damped impact micro-shake (<= 1.0 deg)
  - Fast EEVEE setup with Standard color management for faithful pastel studio hues
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler

FPS = 30


def _try(obj, attr, val):
    try:
        setattr(obj, attr, val)
        return True
    except Exception:
        return False


def srgb_to_linear(c):
    """Convert a single 0..1 sRGB channel to linear light space."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_str, alpha=1.0):
    s = str(hex_str).lstrip("#")
    r = srgb_to_linear(int(s[0:2], 16) / 255.0)
    g = srgb_to_linear(int(s[2:4], 16) / 255.0)
    b = srgb_to_linear(int(s[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def fr(t_sec):
    """Convert time in seconds to 1-based Blender frame index."""
    return int(round(t_sec * FPS)) + 1


def _all_fcurves(id_block):
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    fcurves = []
    if hasattr(act, "fcurves"):
        try:
            fcurves.extend(list(act.fcurves))
        except Exception:
            pass
    if hasattr(act, "layers"):
        for layer in act.layers:
            for strip in getattr(layer, "strips", []):
                for cbag in getattr(strip, "channelbags", []):
                    fcurves.extend(list(getattr(cbag, "fcurves", [])))
    return fcurves


def _set_last_interp(id_block, data_path, frame, interp="CONSTANT"):
    for fc in _all_fcurves(id_block):
        if fc.data_path == data_path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.1:
                    kp.interpolation = interp


def set_key_const(obj, data_path, frame, value):
    setattr(obj, data_path, value)
    obj.keyframe_insert(data_path=data_path, frame=frame)
    _set_last_interp(obj, data_path, frame, "CONSTANT")


def key_node_const(node_tree, socket_owner, attr, frame, value):
    setattr(socket_owner, attr, value)
    socket_owner.keyframe_insert(data_path=attr, frame=frame)
    for fc in _all_fcurves(node_tree):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.1:
                kp.interpolation = "CONSTANT"


def show_range(objs, f_start, f_end, total_end=9999):
    """Show objects strictly on frames [f_start, f_end] using constant hide keyframes."""
    if not isinstance(objs, (list, tuple)):
        objs = [objs]
    for ob in objs:
        if f_start > 1:
            set_key_const(ob, "hide_viewport", 1, True)
            set_key_const(ob, "hide_render", 1, True)
        set_key_const(ob, "hide_viewport", f_start, False)
        set_key_const(ob, "hide_render", f_start, False)
        if f_end < total_end:
            set_key_const(ob, "hide_viewport", f_end + 1, True)
            set_key_const(ob, "hide_render", f_end + 1, True)


def setup_scene(duration=19.733, samples=24, preview=False, motion_blur=False, color_mode="Standard"):
    """Initialize a clean Blender 5.2 EEVEE 1080x1920 30fps studio scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = int(round(duration * FPS))

    engines = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
    if "BLENDER_EEVEE" in engines:
        sc.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in engines:
        sc.render.engine = "BLENDER_EEVEE_NEXT"

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 50 if preview else 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    sc.render.use_overwrite = True
    sc.render.use_motion_blur = bool(motion_blur and not preview)
    _try(sc.render, "motion_blur_shutter", 0.30)

    ee = sc.eevee
    _try(ee, "taa_render_samples", 12 if preview else int(samples))
    _try(ee, "use_raytracing", True)
    _try(ee, "ray_tracing_method", "SCREEN")
    rto = getattr(ee, "ray_tracing_options", None)
    if rto is not None:
        _try(rto, "resolution_scale", "2")
        _try(rto, "trace_max_roughness", 0.55)
        _try(rto, "use_denoise", True)
    _try(ee, "use_shadows", True)
    _try(ee, "shadow_ray_count", 2 if preview else 3)
    _try(ee, "shadow_step_count", 8 if preview else 12)
    _try(ee, "shadow_pool_size", "1024")
    _try(ee, "use_fast_gi", True)
    _try(ee, "fast_gi_method", "GLOBAL_ILLUMINATION")
    _try(ee, "fast_gi_distance", 4.0)
    _try(ee, "fast_gi_resolution", "2")
    _try(ee, "fast_gi_step_count", 8)
    _try(ee, "fast_gi_ray_count", 2)

    # Standard keeps pastel pink studio hues (#CF748A / #E59AB2) bright and true
    if color_mode == "Standard":
        _try(sc.view_settings, "view_transform", "Standard")
        _try(sc.view_settings, "look", "None")
        _try(sc.view_settings, "exposure", 0.0)
    else:
        if not _try(sc.view_settings, "view_transform", "AgX"):
            _try(sc.view_settings, "view_transform", "Standard")
        _try(sc.view_settings, "look", "AgX - Punchy")
        _try(sc.view_settings, "exposure", 0.05)

    _setup_world(sc)
    _setup_bloom(sc)
    return sc


def _setup_world(sc):
    """Soft rose-tinted ambient world so metal/diamond armor reflects the pink studio."""
    w = bpy.data.worlds.new("StudioWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.name = "WORLD_BG"
    bg.inputs["Color"].default_value = hex_to_linear_rgba("#E095AA")
    bg.inputs["Strength"].default_value = 0.55
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    _try(w, "probe_resolution", "512")


def _setup_bloom(sc):
    """Subtle high-threshold Fog Glow so ONLY bright muzzle/impact flashes bloom (never armor)."""
    try:
        if hasattr(sc, "compositing_node_group"):
            ng = bpy.data.node_groups.new("StudioComp", "CompositorNodeTree")
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl = ng.nodes.new("CompositorNodeRLayers")
            glare = ng.nodes.new("CompositorNodeGlare")
            if "Type" in glare.inputs:
                _try(glare.inputs["Type"], "default_value", "Fog Glow")
            else:
                _try(glare, "glare_type", "FOG_GLOW")
            if "Quality" in glare.inputs:
                _try(glare.inputs["Quality"], "default_value", "Medium")
            else:
                _try(glare, "quality", "MEDIUM")
            if "Threshold" in glare.inputs:
                glare.inputs["Threshold"].default_value = 9.0
            else:
                _try(glare, "threshold", 9.0)
            if "Size" in glare.inputs:
                glare.inputs["Size"].default_value = 6
            else:
                _try(glare, "size", 6)
            if "Mix" in glare.inputs:
                glare.inputs["Mix"].default_value = -0.55
            else:
                _try(glare, "mix", -0.55)
            out = ng.nodes.new("NodeGroupOutput")
            ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
            ng.links.new(glare.outputs["Image"], out.inputs["Image"])
            sc.compositing_node_group = ng
            _try(sc.render, "use_compositing", True)
    except Exception as exc:
        print(f"studio._setup_bloom note: {exc}")
        _try(sc.render, "use_compositing", False)


def build_cyclorama(
    wall_hex="#CF748A",
    floor_hex="#E59AB2",
    width=22.0,
    floor_front=-14.0,
    curve_start=1.4,
    radius=2.2,
    back_height=12.0,
):
    """Build a seamless curved pastel-pink studio cyclorama (bright pink floor -> soft rose wall)."""
    mesh = bpy.data.meshes.new("CycloramaMesh")
    bm = bmesh.new()

    profile = [(floor_front, 0.0), (curve_start, 0.0)]
    segs = 28
    for i in range(1, segs + 1):
        ang = (math.pi * 0.5) * (i / segs)
        y = curve_start + radius * math.sin(ang)
        z = radius * (1.0 - math.cos(ang))
        profile.append((y, z))
    profile.append((curve_start + radius, back_height))

    hw = width * 0.5
    rows = []
    for y, z in profile:
        v_l = bm.verts.new((-hw, y, z))
        v_r = bm.verts.new((hw, y, z))
        rows.append((v_l, v_r))
    for i in range(len(rows) - 1):
        a, b = rows[i]
        c, d = rows[i + 1]
        bm.faces.new((a, b, d, c))

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    ob = bpy.data.objects.new("Cyclorama", mesh)
    bpy.context.scene.collection.objects.link(ob)

    # Blend brighter floor (#E59AB2) smoothly into dusty-rose wall (#CF748A) along Z
    mat = bpy.data.materials.new("CycloramaMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links

    geom = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Smooth transition across curve Z = 0.02..1.65 m
    ramp = N.new("ShaderNodeMapRange")
    ramp.clamp = True
    ramp.interpolation_type = "SMOOTHSTEP"
    ramp.inputs["From Min"].default_value = 0.02
    ramp.inputs["From Max"].default_value = 1.65
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Z"], ramp.inputs["Value"])

    col_floor = N.new("ShaderNodeRGB")
    col_floor.name = "CYC_FLOOR"
    col_floor.outputs[0].default_value = hex_to_linear_rgba(floor_hex)

    col_wall = N.new("ShaderNodeRGB")
    col_wall.name = "CYC_WALL"
    col_wall.outputs[0].default_value = hex_to_linear_rgba(wall_hex)

    mix_col = N.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    L.new(ramp.outputs["Result"], mix_col.inputs["Factor"])
    L.new(col_floor.outputs[0], mix_col.inputs["A"])
    L.new(col_wall.outputs[0], mix_col.inputs["B"])

    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "CYC_BSDF"
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    # Subtle wall self-lift keeps top pink clean without washing out the rose pink floor
    if "Emission Color" in bsdf.inputs:
        L.new(mix_col.outputs["Result"], bsdf.inputs["Emission Color"])
        em_map = N.new("ShaderNodeMapRange")
        em_map.clamp = True
        em_map.inputs["From Min"].default_value = 0.0
        em_map.inputs["From Max"].default_value = 1.0
        em_map.inputs["To Min"].default_value = 0.0
        em_map.inputs["To Max"].default_value = 0.14
        L.new(ramp.outputs["Result"], em_map.inputs["Value"])
        L.new(em_map.outputs["Result"], bsdf.inputs["Emission Strength"])

    L.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    ob.data.materials.append(mat)
    return ob, mat


def _aim_object(ob, target):
    direction = Vector(target) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _add_area_light(name, loc, target, energy, size_x, size_y, color=(1.0, 1.0, 1.0), shadow=True, spread_deg=110):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    _try(ld, "use_shadow", shadow)
    _try(ld, "spread", math.radians(spread_deg))
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    _aim_object(ob, target)
    return ob


def _add_reflection_card(name, loc, target, sx, sy, color=(1.0, 1.0, 1.0), emit=6.0):
    """Off-camera specular card visible to glossy/metallic rays but invisible to camera."""
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm = bmesh.new()
    hx, hy = sx * 0.5, sy * 0.5
    v0 = bm.verts.new((-hx, -hy, 0))
    v1 = bm.verts.new((hx, -hy, 0))
    v2 = bm.verts.new((hx, hy, 0))
    v3 = bm.verts.new((-hx, hy, 0))
    bm.faces.new((v0, v1, v2, v3))
    bm.to_mesh(mesh)
    bm.free()

    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(loc)
    _aim_object(ob, target)
    _try(ob, "visible_camera", False)
    _try(ob, "visible_shadow", False)

    mat = bpy.data.materials.new(name + "Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = emit
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    ob.data.materials.append(mat)
    return ob


def build_lighting(target=(0.0, 0.0, 1.05)):
    """Soft studio lighting + high-contrast reflection cards for lush pink cyclorama & glossy chrome armor."""
    lights = {}
    # Main overhead-front key light casting grounded floor shadows without overexposing the pink floor
    lights["key"] = _add_area_light(
        "KeyLight", (-1.8, -3.6, 4.5), target, energy=185.0, size_x=3.0, size_y=2.6, color=(1.0, 0.97, 0.96), shadow=True
    )
    # Soft front-right fill keeping faces & quilted leather crisp
    lights["fill"] = _add_area_light(
        "FillLight", (2.8, -3.2, 2.3), target, energy=95.0, size_x=3.2, size_y=2.4, color=(1.0, 0.94, 0.97), shadow=False
    )
    # Back rim separating blocky silhouettes from the dusty-rose wall
    lights["rim"] = _add_area_light(
        "RimLight", (0.0, 2.4, 3.8), target, energy=175.0, size_x=3.8, size_y=1.4, color=(1.0, 0.95, 0.98), shadow=False
    )

    # High-contrast off-camera studio cards (bright strips + dark baffles) so Iron & Diamond read as sculpted chrome
    _add_reflection_card("ReflStripLeft", (-3.2, -1.6, 2.2), target, 1.2, 3.4, color=(1.0, 0.99, 0.98), emit=3.6)
    _add_reflection_card("ReflStripRight", (3.2, -1.4, 2.0), target, 1.2, 3.0, color=(0.95, 0.99, 1.0), emit=3.4)
    _add_reflection_card("ReflStripTop", (0.0, -1.0, 5.2), target, 3.8, 1.2, color=(1.0, 1.0, 1.0), emit=1.5)
    _add_reflection_card("DarkBaffleLeft", (-2.2, -3.4, 1.1), target, 1.4, 2.4, color=(0.04, 0.04, 0.05), emit=0.05)
    _add_reflection_card("DarkBaffleRight", (2.2, -3.2, 1.2), target, 1.2, 2.2, color=(0.04, 0.04, 0.05), emit=0.05)
    return lights


def setup_camera(loc=(0.0, -9.2, 1.38), target=(0.0, 0.0, 1.38), lens=50.0):
    """Locked studio tripod camera matched 1:1 to orig.mp4 vertical framing (feet ~78%, head ~43%)."""
    cd = bpy.data.cameras.new("StudioCam")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24.0
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("StudioCam", cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    _aim_object(cam, target)
    bpy.context.scene.camera = cam

    cam.keyframe_insert(data_path="location", frame=1)
    cam.keyframe_insert(data_path="rotation_euler", frame=1)
    return cam


def add_camera_shake(cam, frame_hit, amp_deg=0.65, duration_frames=6, seed=1):
    """Subtle damped tripod impact shake (<= 1.0 deg), returns cleanly to tripod zero."""
    rng = random.Random(seed + frame_hit)
    base_rot = cam.rotation_euler.copy()
    cam.rotation_euler = base_rot
    cam.keyframe_insert(data_path="rotation_euler", frame=frame_hit - 1)
    amp = math.radians(min(amp_deg, 1.0))
    for i in range(duration_frames):
        decay = (1.0 - i / float(duration_frames)) ** 1.5
        dx = rng.uniform(-1.0, 1.0) * amp * decay
        dy = rng.uniform(-0.5, 0.5) * amp * decay
        dz = rng.uniform(-1.0, 1.0) * amp * decay
        cam.rotation_euler = Euler((base_rot.x + dx, base_rot.y + dy, base_rot.z + dz), "XYZ")
        cam.keyframe_insert(data_path="rotation_euler", frame=frame_hit + i)
    cam.rotation_euler = base_rot
    cam.keyframe_insert(data_path="rotation_euler", frame=frame_hit + duration_frames)
