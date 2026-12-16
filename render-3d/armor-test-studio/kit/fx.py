"""fx.py: Deterministic impact VFX for headless Blender 5.2 EEVEE (zero blood, cartoon hits only).

Includes:
  - Blinding shotgun muzzle blast + temporary studio flash light
  - Cartoon dizzy stars orbiting overhead + comic red-orange impact ring (ZERO blood)
  - Wispy curling light-grey chest smoke after leather failure
  - Rapid white rifle tracer streaks & explosive bright white ricochet sparks on Iron
  - Massive dark-charcoal billowing smoke ring + glowing orange core on Diamond sniper impact
  - Giant foreground tumbling sniper bullet fly-by
  - Ballistic faceted shard cascade with floor bounce clamping
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import studio


def _emit_mat(name, color, strength=18.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.name = "EMIT"
        em.inputs["Color"].default_value = (*color, 1.0)
        em.inputs["Strength"].default_value = strength
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _matte_mat(name, color, roughness=0.92):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.0
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def spawn_flash_light(name, pos, f_fire, energy=2600.0, color=(1.0, 0.90, 0.62), dur=4):
    """Bright short-lived point flash that lights up the whole studio on heavy gunshots (matches orig 1.75s!)."""
    ld = bpy.data.lights.new(name, "POINT")
    ld.color = color
    ld.shadow_soft_size = 0.35
    ld.energy = 0.0
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(pos)

    studio.set_key_const(ld, "energy", 1, 0.0)
    studio.set_key_const(ld, "energy", max(1, f_fire - 1), 0.0)
    ld.energy = energy
    ld.keyframe_insert("energy", frame=f_fire)
    ld.energy = energy * 0.45
    ld.keyframe_insert("energy", frame=f_fire + 1)
    ld.energy = energy * 0.12
    ld.keyframe_insert("energy", frame=f_fire + 2)
    ld.energy = 0.0
    ld.keyframe_insert("energy", frame=f_fire + dur)
    return ob


def spawn_muzzle_flash(name, pos, f_fire, scale=0.38, color=(1.0, 0.90, 0.55), dur=3, emit=32.0):
    """Crisp emissive starburst flash at muzzle or chest impact."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=scale, location=pos)
    ob = bpy.context.active_object
    ob.name = name
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for i, v in enumerate(bm.verts):
        if i % 2 == 0:
            v.co *= 1.65
        v.co.x *= 1.35
    bm.to_mesh(ob.data)
    bm.free()

    ob.data.materials.append(_emit_mat(f"{name}_mat", color, emit))
    studio.show_range(ob, f_fire, f_fire + dur)
    ob.scale = (1.15, 1.15, 1.15)
    ob.keyframe_insert("scale", frame=f_fire)
    ob.scale = (0.70, 0.70, 0.70)
    ob.keyframe_insert("scale", frame=f_fire + 1)
    ob.scale = (0.08, 0.08, 0.08)
    ob.keyframe_insert("scale", frame=f_fire + dur)
    return ob


def spawn_projectile(name, start_pos, end_pos, f_fire, f_hit, radius=0.018, length=0.22, color=(1.0, 0.96, 0.85), emit=22.0):
    """Bright crisp tracer streak traveling linearly from muzzle to target chest."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=length, location=(0, 0, 0))
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(_emit_mat(f"{name}_mat", color, emit))

    direction = Vector(end_pos) - Vector(start_pos)
    ob.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    studio.show_range(ob, f_fire, f_hit)

    ob.location = Vector(start_pos)
    ob.keyframe_insert("location", frame=f_fire)
    ob.location = Vector(end_pos)
    ob.keyframe_insert("location", frame=f_hit)
    studio._set_last_interp(ob, "location", f_fire, "LINEAR")
    return ob


def spawn_spark_burst(prefix, origin, f_hit, count=18, speed=(3.0, 7.5), cone_dir=(0.8, -0.4, 0.35),
                      color=(1.0, 0.97, 0.86), dur=12, seed=42):
    """Bright white-yellow ricochet spark streaks bouncing off Iron Armor (matches orig 8.00-9.00s)."""
    rng = random.Random(seed)
    base_dir = Vector(cone_dir).normalized()
    orig = Vector(origin)
    mat = _emit_mat(f"{prefix}_spark_mat", color, 26.0)

    mesh = bpy.data.meshes.new(f"{prefix}_needle")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.016, radius2=0.004, depth=0.18)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)

    g = 8.5
    objs = []
    for i in range(count):
        ob = bpy.data.objects.new(f"{prefix}_sp_{i:02d}", mesh)
        bpy.context.scene.collection.objects.link(ob)

        jitter = Vector((rng.uniform(-1.1, 1.1), rng.uniform(-0.9, 0.5), rng.uniform(-0.8, 1.1)))
        vel_dir = (base_dir + jitter).normalized()
        vel = vel_dir * rng.uniform(speed[0], speed[1])
        life = max(6, int(dur * rng.uniform(0.7, 1.2)))

        studio.show_range(ob, f_hit, f_hit + life)
        for k in range(0, life + 1, 2):
            t = k / float(studio.FPS)
            p = orig + vel * t + Vector((0.0, 0.0, -0.5 * g * t * t))
            if p.z < 0.04:
                p.z = 0.04
            v_now = vel + Vector((0.0, 0.0, -g * t))
            ob.location = p
            if v_now.length > 1e-4:
                ob.rotation_euler = v_now.to_track_quat("Z", "Y").to_euler()
            s = max(0.08, 1.0 - (k / float(life)) ** 1.3)
            ob.scale = (s, s, s * rng.uniform(0.7, 1.3))
            ob.keyframe_insert("location", frame=f_hit + k)
            ob.keyframe_insert("rotation_euler", frame=f_hit + k)
            ob.keyframe_insert("scale", frame=f_hit + k)
        objs.append(ob)
    return objs


def spawn_shockwave_ring(name, origin, f_hit, r_start=0.08, r_end=0.68, dur=10, color=(1.0, 0.42, 0.16)):
    """Comic impact shockwave ring (cartoon hit cue, zero blood)."""
    bpy.ops.mesh.primitive_torus_add(
        major_segments=32, minor_segments=10, major_radius=1.0, minor_radius=0.055, location=origin
    )
    ob = bpy.context.active_object
    ob.name = name
    ob.rotation_euler = Euler((math.radians(82), 0.0, math.radians(-16)), "XYZ")
    ob.data.materials.append(_emit_mat(f"{name}_mat", color, 16.0))
    studio.show_range(ob, f_hit, f_hit + dur)

    for k in range(0, dur + 1, 2):
        u = k / float(dur)
        rad = r_start + (r_end - r_start) * (1.0 - (1.0 - u) ** 2.2)
        thick = max(0.08, 1.0 - u)
        ob.scale = (rad, rad, thick * 0.45)
        ob.keyframe_insert("scale", frame=f_hit + k)
    return ob


def _make_star_mesh(name, outer_r=0.095, inner_r=0.042, depth=0.032):
    """Build a crisp 5-point cartoon dizzy star mesh."""
    bm = bmesh.new()
    top_verts = []
    bot_verts = []
    for i in range(10):
        ang = math.radians(i * 36.0 + 90.0)
        r = outer_r if i % 2 == 0 else inner_r
        x = r * math.cos(ang)
        y = r * math.sin(ang)
        top_verts.append(bm.verts.new((x, y, depth * 0.5)))
        bot_verts.append(bm.verts.new((x, y, -depth * 0.5)))
    bm.faces.new(top_verts)
    bm.faces.new(list(reversed(bot_verts)))
    for i in range(10):
        j = (i + 1) % 10
        bm.faces.new((bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]))
    bm.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def spawn_dizzy_stars(prefix, head_center, f_start, f_end, count=3, orbit_r=0.34):
    """Cartoon spinning bright-yellow stars orbiting above target's head after Leather hit (ZERO blood!)."""
    star_mesh = _make_star_mesh(f"{prefix}_StarMesh")
    star_mat = _emit_mat(f"{prefix}_StarMat", (1.0, 0.84, 0.08), strength=3.2)
    star_mesh.materials.append(star_mat)

    pivot = bpy.data.objects.new(f"{prefix}_OrbitPivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = Vector(head_center)
    pivot.rotation_euler = Euler((math.radians(14), math.radians(-10), 0.0), "XYZ")

    objs = []
    for i in range(count):
        ang = (2.0 * math.pi * i) / float(count)
        ob = bpy.data.objects.new(f"{prefix}_Star_{i}", star_mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = Vector((orbit_r * math.cos(ang), orbit_r * math.sin(ang), 0.0))
        ob.rotation_euler = Euler((math.radians(90), 0.0, ang), "XYZ")
        bpy.context.view_layer.update()
        ob.parent = pivot
        studio.show_range(ob, f_start, f_end)
        objs.append(ob)

    # Smooth continuous spin around Z across [f_start, f_end]
    dur_s = (f_end - f_start) / float(studio.FPS)
    total_rad = dur_s * math.radians(260.0)
    for step in range(0, (f_end - f_start) + 1, 6):
        u = step / float(max(1, f_end - f_start))
        pivot.rotation_euler = Euler((math.radians(14), math.radians(-10), u * total_rad), "XYZ")
        pivot.keyframe_insert("rotation_euler", frame=f_start + step)
    return objs


def spawn_wispy_smoke(prefix, origin, f_start, f_end, count=12, seed=19):
    """Gentle rising pale-grey smoke puffs curling upward off Rory's chest after Leather hit."""
    rng = random.Random(seed)
    orig = Vector(origin)
    mat = _matte_mat(f"{prefix}_SmokeMat", (0.76, 0.74, 0.76), roughness=0.96)
    objs = []
    span = max(12, f_end - f_start)
    for i in range(count):
        f0 = f_start + int((i / float(count)) * (span * 0.72))
        life = rng.randint(24, 38)
        f1 = min(f_end, f0 + life)
        if f1 <= f0 + 4:
            continue
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(0.055, 0.095), location=orig)
        ob = bpy.context.active_object
        ob.name = f"{prefix}_wisp_{i:02d}"
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.use_smooth = True
        studio.show_range(ob, f0, f1)

        drift = Vector((rng.uniform(-0.18, 0.14), rng.uniform(-0.12, 0.06), rng.uniform(0.45, 0.85)))
        ob.location = orig + Vector((rng.uniform(-0.08, 0.08), -0.04, rng.uniform(-0.05, 0.08)))
        ob.scale = (0.25, 0.25, 0.25)
        ob.keyframe_insert("location", frame=f0)
        ob.keyframe_insert("scale", frame=f0)

        fmid = f0 + int((f1 - f0) * 0.45)
        ob.location = orig + drift * 0.50
        sc = rng.uniform(1.1, 1.65)
        ob.scale = (sc, sc, sc)
        ob.keyframe_insert("location", frame=fmid)
        ob.keyframe_insert("scale", frame=fmid)

        ob.location = orig + drift
        ob.scale = (0.04, 0.04, 0.04)
        ob.keyframe_insert("location", frame=f1)
        ob.keyframe_insert("scale", frame=f1)
        objs.append(ob)
    return objs


def spawn_dark_smoke_ring(prefix, origin, f_hit, dur=48, count=22, seed=77):
    """Iconic billowing dark-charcoal smoke ring + fiery orange center flare (matches orig 13.00-14.75s!)."""
    rng = random.Random(seed)
    orig = Vector(origin)
    m_dark = _matte_mat(f"{prefix}_DarkSmoke", (0.025, 0.022, 0.030), roughness=0.98)
    m_mid = _matte_mat(f"{prefix}_MidSmoke", (0.075, 0.065, 0.075), roughness=0.96)
    objs = []

    # 1. Tight warm orange-white blast core (~1/3 size, crisp fiery hit inside dark smoke ring!)
    core_end = f_hit + int(dur * 0.78)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.072, location=orig + Vector((0.06, -0.06, 0.0)))
    core = bpy.context.active_object
    core.name = f"{prefix}_CoreFlare"
    core.data.materials.append(_emit_mat(f"{prefix}_CoreMat", (1.0, 0.58, 0.18), 16.0))
    studio.show_range(core, f_hit, core_end)
    core.scale = (0.25, 0.25, 0.25)
    core.keyframe_insert("scale", frame=f_hit)
    core.scale = (0.95, 0.85, 0.95)
    core.keyframe_insert("scale", frame=f_hit + 12)
    core.scale = (1.05, 0.90, 1.05)
    core.keyframe_insert("scale", frame=f_hit + 28)
    core.scale = (0.04, 0.04, 0.04)
    core.keyframe_insert("scale", frame=core_end)
    objs.append(core)

    # 2. Expanding ring of dark charcoal smoke puffs around the fiery core
    for i in range(count):
        ang = (2.0 * math.pi * i) / float(count) + rng.uniform(-0.18, 0.18)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(0.085, 0.145), location=orig)
        ob = bpy.context.active_object
        ob.name = f"{prefix}_dk_{i:02d}"
        ob.data.materials.append(m_dark if i % 3 != 0 else m_mid)
        for p in ob.data.polygons:
            p.use_smooth = True

        # Expand outward mostly in X-Z ring facing camera + slight swirl forward
        r_peak = rng.uniform(0.32, 0.56)
        v_ring = Vector((math.cos(ang) * r_peak * 0.72 + 0.14, rng.uniform(-0.18, 0.08), math.sin(ang) * r_peak))
        life = max(24, int(dur * rng.uniform(0.82, 1.12)))
        f_end = f_hit + life
        studio.show_range(ob, f_hit, f_end)

        ob.location = orig + v_ring * 0.18
        ob.scale = (0.28, 0.28, 0.28)
        ob.keyframe_insert("location", frame=f_hit)
        ob.keyframe_insert("scale", frame=f_hit)

        f_peak = f_hit + int(life * 0.55)
        ob.location = orig + v_ring
        s_pk = rng.uniform(1.15, 1.75)
        ob.scale = (s_pk, s_pk, s_pk)
        ob.keyframe_insert("location", frame=f_peak)
        ob.keyframe_insert("scale", frame=f_peak)

        ob.location = orig + v_ring * 1.32 + Vector((0.0, 0.0, 0.22))
        ob.scale = (0.03, 0.03, 0.03)
        ob.keyframe_insert("location", frame=f_end)
        ob.keyframe_insert("scale", frame=f_end)
        objs.append(ob)
    return objs


def animate_giant_shell(shell_ob, chest_pos, f_start, f_peak, f_end):
    """Animate the glossy copper/steel sniper bullet rebounding cleanly below the HUD (14.75-15.50s)."""
    studio.show_range(shell_ob, f_start, f_end)
    p0 = Vector(chest_pos) + Vector((0.12, -0.18, 0.02))
    # Peak frame (15.25s): smaller & lower-right strictly below the HUD (never covering title or icon!)
    p_peak = Vector((0.20, -3.95, 1.42))
    p_exit = Vector((0.88, -7.20, 1.92))

    shell_ob.location = p0
    shell_ob.scale = (0.42, 0.42, 0.42)
    shell_ob.rotation_euler = Euler((math.radians(-65), math.radians(25), math.radians(15)), "XYZ")
    shell_ob.keyframe_insert("location", frame=f_start)
    shell_ob.keyframe_insert("scale", frame=f_start)
    shell_ob.keyframe_insert("rotation_euler", frame=f_start)

    f_mid = int((f_start + f_peak) * 0.5)
    shell_ob.location = p0.lerp(p_peak, 0.48)
    shell_ob.scale = (0.64, 0.64, 0.64)
    shell_ob.rotation_euler = Euler((math.radians(-22), math.radians(-18), math.radians(-10)), "XYZ")
    shell_ob.keyframe_insert("location", frame=f_mid)
    shell_ob.keyframe_insert("scale", frame=f_mid)
    shell_ob.keyframe_insert("rotation_euler", frame=f_mid)

    # Hero foreground sweep (15.25s) — glossy conical bullet cleanly in center-right below HUD!
    shell_ob.location = p_peak
    shell_ob.scale = (0.88, 0.88, 0.88)
    shell_ob.rotation_euler = Euler((math.radians(38), math.radians(-42), math.radians(-16)), "XYZ")
    shell_ob.keyframe_insert("location", frame=f_peak)
    shell_ob.keyframe_insert("scale", frame=f_peak)
    shell_ob.keyframe_insert("rotation_euler", frame=f_peak)

    shell_ob.location = p_exit
    shell_ob.scale = (1.05, 1.05, 1.05)
    shell_ob.rotation_euler = Euler((math.radians(65), math.radians(-85), math.radians(-30)), "XYZ")
    shell_ob.keyframe_insert("location", frame=f_end)
    shell_ob.keyframe_insert("scale", frame=f_end)
    shell_ob.keyframe_insert("rotation_euler", frame=f_end)


def animate_shards_drop(shard_objs, rory_root_mw, f_start, f_end, floor_z=0.045, seed=303):
    """Delayed crumble-and-cascade of faceted Diamond shards falling cleanly onto the pink studio floor."""
    rng = random.Random(seed)
    g = 9.4
    dt = 1.0 / float(studio.FPS)
    studio.show_range(shard_objs, f_start, f_end)

    for idx, ob in enumerate(shard_objs):
        # Convert Rory-local starting pos to world space
        start_w = rory_root_mw @ ob.location.copy()
        ob.location = start_w
        pos = start_w.copy()

        # Gentle crack outward + downward crumble cascade (matches orig 16.75-18.25s!)
        out_x = rng.uniform(-0.85, 1.15)
        out_y = rng.uniform(-0.75, 0.35)
        out_z = rng.uniform(0.15, 0.85)
        vel = Vector((out_x, out_y, out_z))
        omega = Vector((
            math.radians(rng.uniform(-420, 420)),
            math.radians(rng.uniform(-420, 420)),
            math.radians(rng.uniform(-320, 320)),
        ))
        rot = ob.rotation_euler.copy()
        spin_scale = 1.0
        # Slight staggered crumble delay (0..6 frames) so chest visibly cracks apart top-to-bottom
        delay = idx % 7

        total_steps = f_end - f_start
        for step in range(total_steps + 1):
            if step < delay:
                if step == 0 or step == delay - 1:
                    ob.location = start_w
                    ob.rotation_euler = rot
                    ob.keyframe_insert("location", frame=f_start + step)
                    ob.keyframe_insert("rotation_euler", frame=f_start + step)
                continue

            if (step - delay) % 2 == 0 or step == total_steps:
                ob.location = pos
                ob.rotation_euler = rot
                ob.keyframe_insert("location", frame=f_start + step)
                ob.keyframe_insert("rotation_euler", frame=f_start + step)

            vel.z -= g * dt
            pos += vel * dt
            rot = Euler((
                rot.x + omega.x * dt * spin_scale,
                rot.y + omega.y * dt * spin_scale,
                rot.z + omega.z * dt * spin_scale,
            ), "XYZ")
            if pos.z <= floor_z:
                pos.z = floor_z
                if abs(vel.z) > 0.32:
                    vel.z = -vel.z * 0.28
                    vel.x *= 0.65
                    vel.y *= 0.65
                    spin_scale *= 0.50
                else:
                    vel.z = 0.0
                    vel.x *= 0.72
                    vel.y *= 0.72
                    spin_scale *= 0.60
                    if vel.length < 0.04:
                        vel = Vector((0, 0, 0))
                        spin_scale = 0.0
