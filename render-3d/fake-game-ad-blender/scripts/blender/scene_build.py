import os as _os
BL = _os.environ.get('FGA_WORK', _os.getcwd()).replace(chr(92), '/')  # working folder (was a hard-coded sandbox path)
import bpy, sys, math, json, time
sys.path.insert(0, BL)
bpy.ops.wm.read_factory_settings(use_empty=True)
import numpy as np
import mats as M
from mats import N, new_mat
import chars as C1
import chars2 as C
import world as W
from chars import Acc

T0 = time.time()
sc = bpy.context.scene
ST = BL + '/state/'
info = json.load(open(ST + 'world.json'))
s0 = json.load(open(ST + 'f0000.json'))

# ---------------- render settings ----------------
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'; cy.samples = 4; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_quality = 'FAST'; cy.denoising_prefilter = 'FAST'
cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0; cy.transparent_max_bounces = 10; cy.volume_bounces = 0
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.use_fast_gi = False
cy.light_sampling_threshold = 0.05
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 540, 960, 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium High Contrast'; sc.view_settings.exposure = -0.4
sc.render.image_settings.file_format = 'PNG'
sc.render.fps = 30

# ---------------- world / light ----------------
wd = bpy.data.worlds.new('world'); sc.world = wd
wd.use_nodes = True
wt = wd.node_tree; wt.nodes.clear()
sky = wt.nodes.new('ShaderNodeTexSky')
try:
    sky.sky_type = 'NISHITA'
except Exception:
    pass
try:
    sky.sun_elevation = math.radians(42); sky.sun_rotation = math.radians(200); sky.air_density = 1.0; sky.dust_density = 3.0
except Exception:
    pass
bg = wt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.22
wt.nodes.remove(sky); bg.inputs[0].default_value = (0.5, 0.62, 0.85, 1); bg.inputs['Strength'].default_value = 0.65
# camera rays see a soft pale sky gradient instead of the physical sky
lp = wt.nodes.new('ShaderNodeLightPath')
bg2 = wt.nodes.new('ShaderNodeBackground'); bg2.inputs[0].default_value = (0.62, 0.74, 0.9, 1); bg2.inputs[1].default_value = 1.0
mx = wt.nodes.new('ShaderNodeMixShader')
wt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wt.links.new(bg.outputs[0], mx.inputs[1]); wt.links.new(bg2.outputs[0], mx.inputs[2])
wo = wt.nodes.new('ShaderNodeOutputWorld'); wt.links.new(mx.outputs[0], wo.inputs[0])
wd.mist_settings.start = 60; wd.mist_settings.depth = 330; wd.mist_settings.falloff = 'LINEAR'

sun_d = bpy.data.lights.new('sun', 'SUN'); sun_d.energy = 3.3; sun_d.angle = math.radians(2.5); sun_d.color = (1.0, 0.95, 0.88)
sun = bpy.data.objects.new('sun', sun_d); sc.collection.objects.link(sun)
# light from camera-left/behind, so shadows fall toward screen right and forward (like the reference)
sun.rotation_euler = (math.radians(42), math.radians(0), math.radians(-150))

# explosion lights pool
LC = W.coll('LIGHTS')
for i in range(8):
    ld = bpy.data.lights.new(f'xl{i}', 'POINT'); ld.energy = 0; ld.shadow_soft_size = 1.0; ld.color = (1.0, 0.55, 0.2)
    lo = bpy.data.objects.new(f'xl{i}', ld); LC.objects.link(lo)

# ---------------- camera ----------------
cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.lens_unit = 'FOV'; cd.angle_y = math.radians(38); cd.clip_start = 0.5; cd.clip_end = 900
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam

# ---------------- static world ----------------
W.build_environment(info)
barrels = W.build_barrels(info)
picks = W.build_pickups(info, barrels)
W.build_city()
W.build_gates(s0)
W.build_rockets(40)
print('world built', round(time.time() - T0, 1), flush=True)

# ---------------- geometry-node instancer ----------------
def make_instancer(name, src_coll, scale_vec=True):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nd = ng.nodes; lk = ng.links
    gi = nd.new('NodeGroupInput'); go = nd.new('NodeGroupOutput')
    ci = nd.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = src_coll
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    iop = nd.new('GeometryNodeInstanceOnPoints'); iop.inputs['Pick Instance'].default_value = True
    a_idx = nd.new('GeometryNodeInputNamedAttribute'); a_idx.data_type = 'INT'; a_idx.inputs['Name'].default_value = 'pidx'
    a_rot = nd.new('GeometryNodeInputNamedAttribute'); a_rot.data_type = 'FLOAT_VECTOR'; a_rot.inputs['Name'].default_value = 'rot'
    a_scl = nd.new('GeometryNodeInputNamedAttribute'); a_scl.data_type = 'FLOAT_VECTOR'; a_scl.inputs['Name'].default_value = 'scl'
    e2r = nd.new('FunctionNodeEulerToRotation')
    lk.new(gi.outputs[0], iop.inputs['Points']); lk.new(ci.outputs[0], iop.inputs['Instance'])
    lk.new(a_idx.outputs['Attribute'], iop.inputs['Instance Index'])
    lk.new(a_rot.outputs['Attribute'], e2r.inputs[0]); lk.new(e2r.outputs[0], iop.inputs['Rotation'])
    lk.new(a_scl.outputs['Attribute'], iop.inputs['Scale'])
    lk.new(iop.outputs[0], go.inputs[0])
    me = bpy.data.meshes.new(name + '_pts')
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    md = ob.modifiers.new('inst', 'NODES'); md.node_group = ng
    return ob


SRC = W.coll('SRC', hide=True)


def src_coll(name, meshes):
    c = bpy.data.collections.new(name); SRC.children.link(c)
    for i, me in enumerate(meshes):
        o = bpy.data.objects.new(f'{name}_{i:02d}', me); c.objects.link(o)
    return c

# ---- soldiers: 12 rifle poses + 12 launcher poses
sm = C1.soldier_materials()
accR = C.soldier_static(sm, False); accL = C.soldier_static(sm, True)
sold_meshes = []
for L, acc in ((False, accR), (True, accL)):
    for k in range(12):
        body = C.soldier_pose(sm, k, launcher=L)
        sold_meshes.append(C1.join_meshes(f'sold{"L" if L else "R"}{k:02d}', [body, acc]))
        bpy.data.meshes.remove(body)
make_instancer('SOLDIERS', src_coll('srcSold', sold_meshes))
print('soldiers', round(time.time() - T0, 1), flush=True)

# ---- zombies: 12 walk + 1 fall
zm = C.zombie_materials2()
zmeshes = [C.zombie_pose(zm, k) for k in range(12)] + [C.zombie_pose(zm, 0, mode='fall')]
make_instancer('ZOMBIES', src_coll('srcZomb', zmeshes))
print('zombies', round(time.time() - T0, 1), flush=True)

# ---- boss: 12 poses, swapped per frame
bmt = C.boss_materials()
bposes = [C.boss_pose(bmt, k) for k in range(12)]
for me in bposes:
    me.use_fake_user = True
boss = bpy.data.objects.new('BOSS', bposes[0]); sc.collection.objects.link(boss)
boss['dmg'] = 0.0; boss['hitf'] = 0.0; boss.hide_render = True
print('boss', round(time.time() - T0, 1), flush=True)

# ---------------- FX source meshes ----------------
def puff_mesh(name, mat, seed, sub=3, disp=0.22):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    rng = np.random.default_rng(seed)
    dirs = rng.normal(size=(6, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    for v in bm.verts:
        p = np.array(v.co); p /= np.linalg.norm(p)
        bump = sum(max(0, p @ d) ** 3 for d in dirs) * disp
        v.co = tuple(p * (1 + bump - disp * 0.4))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return me


def fire_mat():
    m = new_mat('fxFire'); n = N(m)
    col = n.attr('col').outputs['Color']; al = n.attr('alpha').outputs['Fac']
    co = n.coord('Object')
    nz = n.noise(co, 1.8, 2, 0.5)
    lw = n.n('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    facing = n.math('SUBTRACT', 1.0, lw.outputs['Facing'])
    core = n.math('MULTIPLY', n.math('POWER', facing, 2.0), n.math('ADD', 0.6, n.math('MULTIPLY', nz.outputs['Fac'], 0.8)))
    # saturate the incoming ramp colour, then add a yellow-white core
    c2 = n.mix(1.0, col, col, 'MULTIPLY')
    c2 = n.mix(0.8, col, c2)
    hot = n.mix(n.math('MULTIPLY', core, 0.8, clamp=True), c2, (1.0, 0.78, 0.3))
    em = n.n('ShaderNodeEmission'); n.l(hot, em.inputs['Color'])
    n.l(n.math('ADD', 1.0, n.math('MULTIPLY', core, 1.5)), em.inputs['Strength'])
    n.done(em.outputs[0]); return m


def smoke_mat():
    m = new_mat('fxSmoke'); n = N(m)
    col = n.attr('col').outputs['Color']; al = n.attr('alpha').outputs['Fac']
    co = n.coord('Object')
    nz = n.noise(co, 1.6, 3, 0.55)
    lw = n.n('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.4
    facing = n.math('SUBTRACT', 1.0, lw.outputs['Facing'])
    c = n.mix(n.math('MULTIPLY', nz.outputs['Fac'], 0.6), col, (0.1, 0.1, 0.1), 'MULTIPLY')
    c = n.mix(1.0, c, (0.62, 0.58, 0.55), 'MULTIPLY')
    s = n.bsdf(c, 1.0)
    n.l(n.bump(nz.outputs['Fac'], 0.5, 0.3), s.inputs['Normal'])
    n.done(s.outputs[0]); return m


def glow_mat():
    m = new_mat('fxGlow'); n = N(m)
    col = n.attr('col').outputs['Color']; al = n.attr('alpha').outputs['Fac']
    lw = n.n('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    facing = n.math('SUBTRACT', 1.0, lw.outputs['Facing'])
    f = n.math('POWER', facing, 2.5)
    em = n.n('ShaderNodeEmission'); n.l(col, em.inputs['Color']); em.inputs['Strength'].default_value = 7.0
    a = n.math('MULTIPLY', al, f, clamp=True)
    tr = n.n('ShaderNodeBsdfTransparent'); ad = n.n('ShaderNodeAddShader')
    # additive: transparent + emission*alpha
    emw = n.n('ShaderNodeEmission'); n.l(col, emw.inputs['Color']); n.l(n.math('MULTIPLY', a, 9.0), emw.inputs['Strength'])
    n.l(tr.outputs[0], ad.inputs[0]); n.l(emw.outputs[0], ad.inputs[1])
    n.done(ad.outputs[0]); return m


def streak_mat():
    m = new_mat('fxStreak'); n = N(m)
    col = n.attr('col').outputs['Color']; al = n.attr('alpha').outputs['Fac']; goo = n.attr('goo').outputs['Fac']
    co = n.coord('Generated')
    sep = n.n('ShaderNodeSeparateXYZ'); n.l(co, sep.inputs[0])
    tail = n.math('POWER', sep.outputs['Y'], 1.5)   # bright head, fading tail
    em = n.n('ShaderNodeEmission'); n.l(n.mix(0.15, col, (1, 1, 0.9)), em.inputs['Color'])
    n.l(n.math('MULTIPLY', n.math('MULTIPLY', al, tail), 14.0), em.inputs['Strength'])
    tr = n.n('ShaderNodeBsdfTransparent'); ad = n.n('ShaderNodeAddShader')
    n.l(tr.outputs[0], ad.inputs[0]); n.l(em.outputs[0], ad.inputs[1])
    gs = n.bsdf((0.28, 0.01, 0.01), 0.25, Coat_Weight=0.6)
    ms = n.n('ShaderNodeMixShader'); n.l(goo, ms.inputs[0]); n.l(ad.outputs[0], ms.inputs[1]); n.l(gs.outputs[0], ms.inputs[2])
    n.done(ms.outputs[0]); return m


def debris_mat():
    m = new_mat('fxDebris'); n = N(m)
    col = n.attr('col').outputs['Color']
    co = n.coord('Object'); nz = n.noise(co, 6, 4)
    s = n.bsdf(n.mix(n.math('MULTIPLY', nz.outputs['Fac'], 0.6), col, (0.05, 0.05, 0.05), 'MULTIPLY'), 0.55, 0.3)
    n.done(s.outputs[0]); return m


def disc_mat(name, kind):
    m = new_mat(name); n = N(m)
    col = n.attr('col').outputs['Color']; al = n.attr('alpha').outputs['Fac']
    co = n.n('ShaderNodeUVMap').outputs[0]
    cc_ = n.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); cc_.inputs[1].default_value = (2, 2, 0); cc_.inputs[2].default_value = (-1, -1, 0)
    n.l(co, cc_.inputs[0]); co = cc_.outputs[0]
    r = n.n('ShaderNodeVectorMath', operation='LENGTH'); n.l(co, r.inputs[0])
    rr = r.outputs['Value']
    tr = n.n('ShaderNodeBsdfTransparent')
    if kind == 'glow':
        f = n.math('POWER', n.math('SUBTRACT', 1.0, rr, clamp=True), 2.0)
        em = n.n('ShaderNodeEmission'); n.l(col, em.inputs['Color']); n.l(n.math('MULTIPLY', n.math('MULTIPLY', f, al), 6.0), em.inputs['Strength'])
        ad = n.n('ShaderNodeAddShader'); n.l(tr.outputs[0], ad.inputs[0]); n.l(em.outputs[0], ad.inputs[1]); out = ad.outputs[0]
    elif kind == 'ring':
        d_ = n.math('DIVIDE', n.math('SUBTRACT', rr, 0.88), 0.07)
        f = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', d_, d_), clamp=True)
        em = n.n('ShaderNodeEmission'); n.l(col, em.inputs['Color']); n.l(n.math('MULTIPLY', n.math('MULTIPLY', f, al), 7.0), em.inputs['Strength'])
        ad = n.n('ShaderNodeAddShader'); n.l(tr.outputs[0], ad.inputs[0]); n.l(em.outputs[0], ad.inputs[1]); out = ad.outputs[0]
    else:  # scorch
        nz = n.noise(co, 3.0, 5, 0.6)
        edge = n.math('SUBTRACT', n.math('ADD', n.math('MULTIPLY', nz.outputs['Fac'], 0.6), 0.75), rr)
        f = n.math('MULTIPLY', n.math('MULTIPLY', edge, 3.0, clamp=True), al)
        s = n.bsdf((0.02, 0.018, 0.016), 0.9)
        ms = n.n('ShaderNodeMixShader'); n.l(f, ms.inputs[0]); n.l(tr.outputs[0], ms.inputs[1]); n.l(s.outputs[0], ms.inputs[2]); out = ms.outputs[0]
    n.done(out); return m


def disc_mesh(name, mat):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=1.0)
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for lp_ in f.loops:
            lp_[uvl].uv = (lp_.vert.co.x * 0.5 + 0.5, lp_.vert.co.y * 0.5 + 0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); return me


def streak_mesh(mat):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.5)
    for v in bm.verts:   # capsule along +Y from y=0 (tail) to y=1 (head)
        y = v.co.y
        v.co.y = (y + 0.5) if True else y
        v.co.y = 0.0 + (v.co.y)  # 0..1
    me = bpy.data.meshes.new('fxStreak'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return me


def debris_mesh(mat):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.12, segments=2, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new('fxDebris'); bm.to_mesh(me); bm.free(); me.materials.append(mat); return me


fm, smk, gm = fire_mat(), smoke_mat(), glow_mat()
fx_meshes = [puff_mesh('fxFireA', fm, 1), puff_mesh('fxFireB', fm, 2), puff_mesh('fxSmokeA', smk, 3, disp=0.3), puff_mesh('fxSmokeB', smk, 4, disp=0.3),
             puff_mesh('fxGlow', gm, 5, sub=2, disp=0.0), streak_mesh(streak_mat()), debris_mesh(debris_mat()),
             disc_mesh('fxGDisc', disc_mat('fxGDiscM', 'glow')), disc_mesh('fxRing', disc_mat('fxRingM', 'ring')), disc_mesh('fxScorch', disc_mat('fxScorchM', 'scorch'))]
make_instancer('FX', src_coll('srcFX', fx_meshes))

# ---------------- compositor: mist fog + bloom ----------------
vl = sc.view_layers[0]; vl.use_pass_mist = True
ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree')
ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
nd = ng.nodes; lk = ng.links
rl = nd.new('CompositorNodeRLayers'); rl.scene = sc
out = nd.new('NodeGroupOutput')
fogc = (0.5, 0.62, 0.8, 1)
mm = nd.new('ShaderNodeMath'); mm.operation = 'POWER'; mm.inputs[1].default_value = 0.85
mm2 = nd.new('ShaderNodeMath'); mm2.operation = 'MULTIPLY'; mm2.inputs[1].default_value = 0.7; mm2.use_clamp = True
lk.new(rl.outputs['Mist'], mm.inputs[0]); lk.new(mm.outputs[0], mm2.inputs[0])
mix = nd.new('ShaderNodeMix'); mix.data_type = 'RGBA'
lk.new(mm2.outputs[0], mix.inputs[0]); lk.new(rl.outputs['Image'], mix.inputs[6]); mix.inputs[7].default_value = fogc
gl = nd.new('CompositorNodeGlare')
try:
    gl.inputs['Type'].default_value = 'Bloom'
except Exception as e:
    print('glare type', e)
gl.inputs['Threshold'].default_value = 1.2; gl.inputs['Strength'].default_value = 0.55; gl.inputs['Size'].default_value = 0.6
try:
    gl.inputs['Quality'].default_value = 'Medium'
except Exception as e:
    print('glare q', e)
lk.new(mix.outputs[2], gl.inputs['Image'])
lk.new(gl.outputs['Image'], out.inputs[0])
sc.compositing_node_group = ng
sc.render.use_compositing = True

# ---- shader cost trimming
KEEP_BUMP = ('asphalt', 'boss_flesh', 'concrete', 'concTop', 'barrel', 'fxSmoke')
for m in bpy.data.materials:
    if not m.node_tree:
        continue
    for nd_ in list(m.node_tree.nodes):
        if nd_.type == 'TEX_NOISE':
            nd_.inputs['Detail'].default_value = min(nd_.inputs['Detail'].default_value, 2.0 if not m.name.startswith('asphalt') else 3.0)
        if nd_.type == 'TEX_WAVE':
            nd_.inputs['Detail'].default_value = min(nd_.inputs['Detail'].default_value, 1.0)
        if nd_.type == 'BUMP' and not m.name.startswith(KEEP_BUMP):
            m.node_tree.nodes.remove(nd_)
bpy.ops.wm.save_as_mainfile(filepath=BL + '/scene.blend')
print('saved', round(time.time() - T0, 1))
