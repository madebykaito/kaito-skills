import bpy

class N:
    """Tiny node-tree helper."""
    def __init__(self, mat):
        mat.use_nodes = True
        self.t = mat.node_tree
        self.t.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')

    def n(self, kind, **kw):
        nd = self.t.nodes.new(kind)
        for k, v in kw.items():
            if k.startswith('i_'):
                key = k[2:].replace('_', ' ')
                nd.inputs[key].default_value = v
            else:
                setattr(nd, k, v)
        return nd

    def l(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=None, clamp=False):
        m = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate([a, b]):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                self.l(v, m.inputs[i])
        return m.outputs[0]

    def mix(self, fac, a, b, blend='MIX'):
        m = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for sock, v in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            elif isinstance(v, tuple):
                sock.default_value = v if len(v) == 4 else (*v, 1)
            else:
                self.l(v, sock)
        return m.outputs[2]

    def ramp(self, inp, stops, interp='LINEAR'):
        r = self.n('ShaderNodeValToRGB')
        r.color_ramp.interpolation = interp
        els = r.color_ramp.elements
        while len(els) > len(stops):
            els.remove(els[-1])
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, c) in zip(els, stops):
            e.position = p
            e.color = c if len(c) == 4 else (*c, 1)
        self.l(inp, r.inputs[0])
        return r.outputs[0]

    def noise(self, vec=None, scale=5.0, detail=4.0, rough=0.5, dim='3D'):
        nn = self.n('ShaderNodeTexNoise', noise_dimensions=dim)
        nn.inputs['Scale'].default_value = scale
        nn.inputs['Detail'].default_value = detail
        nn.inputs['Roughness'].default_value = rough
        if vec is not None:
            self.l(vec, nn.inputs['Vector'])
        return nn

    def coord(self, kind='Object'):
        return self.n('ShaderNodeTexCoord').outputs[kind]

    def attr(self, name, kind='INSTANCER'):
        a = self.n('ShaderNodeAttribute', attribute_name=name, attribute_type=kind)
        return a

    def bsdf(self, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, **kw):
        b = self.n('ShaderNodeBsdfPrincipled')
        for sock, v in (('Base Color', color), ('Roughness', rough), ('Metallic', metal)):
            if isinstance(v, (int, float)):
                b.inputs[sock].default_value = v
            elif isinstance(v, tuple):
                b.inputs[sock].default_value = v if len(v) == 4 else (*v, 1)
            else:
                self.l(v, b.inputs[sock])
        for k, v in kw.items():
            key = k.replace('_', ' ')
            if isinstance(v, (int, float)) or isinstance(v, tuple):
                b.inputs[key].default_value = v if not (isinstance(v, tuple) and len(v) == 3 and key.endswith('Color')) else (*v, 1)
            else:
                self.l(v, b.inputs[key])
        return b

    def bump(self, height, strength=0.3, dist=0.02, normal=None):
        b = self.n('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        self.l(height, b.inputs['Height'])
        if normal is not None:
            self.l(normal, b.inputs['Normal'])
        return b.outputs['Normal']

    def done(self, shader):
        self.l(shader, self.out.inputs['Surface'])


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    return bpy.data.materials.new(name)


def hitflash(n, shader, flash_attr='flash', color=(1, 1, 1)):
    """Mix shader with a white emission driven by an instance attribute."""
    em = n.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = 2.5
    f = n.attr(flash_attr).outputs['Fac']
    ms = n.n('ShaderNodeMixShader')
    n.l(f, ms.inputs[0])
    n.l(shader, ms.inputs[1])
    n.l(em.outputs[0], ms.inputs[2])
    return ms.outputs[0]


# ---------------- character materials ----------------
def fabric(name, col, col2, rough=0.72, scale=60.0, flash=False):
    m = new_mat(name); n = N(m)
    co = n.coord('Object')
    big = n.noise(co, 3.0, 3, 0.55)
    c = n.mix(big.outputs['Fac'], col, col2)
    weave = n.n('ShaderNodeTexWave', wave_type='BANDS')
    weave.inputs['Scale'].default_value = scale; weave.inputs['Distortion'].default_value = 2.0
    n.l(co, weave.inputs['Vector'])
    fine = n.noise(co, 140, 2, 0.5)
    h = n.math('ADD', weave.outputs['Fac'], fine.outputs['Fac'])
    s = n.bsdf(c, rough, 0.0, Sheen_Weight=0.25)
    n.l(n.bump(h, 0.12, 0.004), s.inputs['Normal'])
    out = s.outputs[0]
    if flash:
        out = hitflash(n, out)
    n.done(out)
    return m


def plastic(name, col, rough=0.4, metal=0.0, scratch=0.0, flash=False):
    m = new_mat(name); n = N(m)
    co = n.coord('Object')
    nz = n.noise(co, 25, 6, 0.6)
    r = n.math('ADD', n.math('MULTIPLY', nz.outputs['Fac'], 0.25), rough - 0.1)
    s = n.bsdf(col, r, metal)
    if scratch > 0:
        sc = n.noise(co, 220, 2, 0.4)
        n.l(n.bump(sc.outputs['Fac'], scratch, 0.002), s.inputs['Normal'])
    out = s.outputs[0]
    if flash:
        out = hitflash(n, out)
    n.done(out)
    return m


def metal_worn(name, col, edge=(0.75, 0.75, 0.78), rough=0.32, flash=False):
    """Painted / metallic with edge wear driven by pointiness."""
    m = new_mat(name); n = N(m)
    geo = n.n('ShaderNodeNewGeometry')
    co = n.coord('Object')
    nz = n.noise(co, 30, 8, 0.65)
    wear = n.math('ADD', geo.outputs['Pointiness'], n.math('MULTIPLY', nz.outputs['Fac'], 0.25))
    wm = n.ramp(wear, [(0.66, (0, 0, 0)), (0.72, (1, 1, 1))])
    c = n.mix(wm, col, edge)
    met = n.math('MULTIPLY', wm, 0.9)
    s = n.bsdf(c, rough, met)
    sc = n.noise(co, 160, 3, 0.5)
    n.l(n.bump(sc.outputs['Fac'], 0.05, 0.003), s.inputs['Normal'])
    out = s.outputs[0]
    if flash:
        out = hitflash(n, out)
    n.done(out)
    return m


def zombie_skin(name):
    m = new_mat(name); n = N(m)
    co = n.coord('Object')
    tint = n.attr('tint').outputs['Fac']
    base = n.ramp(tint, [(0.0, (0.5, 0.62, 0.42)), (0.35, (0.66, 0.6, 0.5)), (0.7, (0.55, 0.66, 0.6)), (1.0, (0.72, 0.56, 0.5))])
    blot = n.noise(co, 6, 6, 0.6)
    dark = n.mix(n.ramp(blot.outputs['Fac'], [(0.4, (0, 0, 0)), (0.7, (1, 1, 1))]), base, (0.25, 0.27, 0.22), 'MULTIPLY')
    vor = n.n('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 9
    n.l(co, vor.inputs['Vector'])
    blood_m = n.ramp(vor.outputs['Distance'], [(0.0, (1, 1, 1)), (0.12, (0, 0, 0))])
    blood_m2 = n.math('MULTIPLY', blood_m, n.ramp(n.noise(co, 3, 2).outputs['Fac'], [(0.5, (0, 0, 0)), (0.6, (1, 1, 1))]))
    c = n.mix(blood_m2, dark, (0.35, 0.03, 0.03))
    geo = n.n('ShaderNodeNewGeometry')
    cav = n.ramp(geo.outputs['Pointiness'], [(0.42, (0.35, 0.35, 0.35)), (0.52, (1, 1, 1))])
    c = n.mix(1.0, c, cav, 'MULTIPLY')
    s = n.bsdf(c, 0.62, 0.0, Subsurface_Weight=0.0)
    h = n.noise(co, 45, 6, 0.6)
    n.l(n.bump(h.outputs['Fac'], 0.35, 0.01), s.inputs['Normal'])
    n.done(hitflash(n, s.outputs[0], color=(1, 0.95, 0.85)))
    return m


def zombie_cloth(name):
    m = new_mat(name); n = N(m)
    co = n.coord('Object')
    tint = n.attr('tint').outputs['Fac']
    base = n.ramp(tint, [(0.0, (0.45, 0.25, 0.12)), (0.2, (0.15, 0.28, 0.5)), (0.4, (0.55, 0.5, 0.4)), (0.6, (0.5, 0.1, 0.08)), (0.8, (0.25, 0.38, 0.18)), (1.0, (0.62, 0.58, 0.5))], 'CONSTANT')
    dirt = n.noise(co, 8, 6, 0.65)
    c = n.mix(n.ramp(dirt.outputs['Fac'], [(0.35, (0, 0, 0)), (0.75, (1, 1, 1))]), base, (0.08, 0.06, 0.05))
    s = n.bsdf(c, 0.85)
    w = n.n('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 70
    n.l(co, w.inputs['Vector'])
    n.l(n.bump(w.outputs['Fac'], 0.15, 0.004), s.inputs['Normal'])
    n.done(hitflash(n, s.outputs[0], color=(1, 0.95, 0.85)))
    return m


def boss_flesh(name):
    m = new_mat(name); n = N(m)
    co = n.coord('Object')
    geo = n.n('ShaderNodeNewGeometry')
    big = n.noise(co, 1.2, 5, 0.6)
    base = n.ramp(big.outputs['Fac'], [(0.3, (0.55, 0.17, 0.11)), (0.55, (0.66, 0.27, 0.18)), (0.75, (0.48, 0.12, 0.09))])
    # veins
    vn = n.noise(co, 2.2, 3, 0.5)
    vw = n.n('ShaderNodeTexWave', wave_type='BANDS', wave_profile='SIN')
    vw.inputs['Scale'].default_value = 1.6; vw.inputs['Distortion'].default_value = 14; vw.inputs['Detail'].default_value = 4
    n.l(co, vw.inputs['Vector'])
    vm = n.ramp(vw.outputs['Fac'], [(0.0, (1, 1, 1)), (0.06, (0, 0, 0))])
    c = n.mix(n.math('MULTIPLY', vm, 0.7), base, (0.32, 0.06, 0.08))
    cav = n.ramp(geo.outputs['Pointiness'], [(0.40, (0.25, 0.12, 0.1)), (0.53, (1, 1, 1))])
    c = n.mix(1.0, c, cav, 'MULTIPLY')
    # damage glow (lava cracks) driven by object property via attribute 'dmg' (object attr)
    dmg = n.attr('dmg', 'OBJECT').outputs['Fac']
    vor = n.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vor.inputs['Scale'].default_value = 1.3
    wob = n.n('ShaderNodeVectorMath', operation='ADD'); n.l(co, wob.inputs[0]); n.l(n.noise(co, 2.0, 2).outputs['Color'], wob.inputs[1])
    n.l(wob.outputs[0], vor.inputs['Vector'])
    crack = n.ramp(vor.outputs['Distance'], [(0.0, (1, 1, 1)), (0.025, (0, 0, 0))])
    spread = n.noise(co, 0.9, 2).outputs['Fac']
    gate = n.math('MULTIPLY', n.math('SUBTRACT', n.math('ADD', spread, n.math('MULTIPLY', dmg, 0.75)), 0.85), 6.0, clamp=True)
    cm = n.math('MULTIPLY', crack, gate)
    s = n.bsdf(c, 0.55, 0.0, Coat_Weight=0.25, Coat_Roughness=0.3)
    h = n.math('ADD', n.noise(co, 9, 6, 0.6).outputs['Fac'], n.math('MULTIPLY', vm, 0.4))
    n.l(n.bump(h, 0.45, 0.04), s.inputs['Normal'])
    em = n.n('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.35, 0.05, 1); em.inputs['Strength'].default_value = 5
    ms = n.n('ShaderNodeMixShader'); n.l(cm, ms.inputs[0]); n.l(s.outputs[0], ms.inputs[1]); n.l(em.outputs[0], ms.inputs[2])
    # hit flash
    hf = n.attr('hitf', 'OBJECT').outputs['Fac']
    em2 = n.n('ShaderNodeEmission'); em2.inputs['Color'].default_value = (1, 0.55, 0.35, 1); em2.inputs['Strength'].default_value = 1.6
    ms2 = n.n('ShaderNodeMixShader'); n.l(hf, ms2.inputs[0]); n.l(ms.outputs[0], ms2.inputs[1]); n.l(em2.outputs[0], ms2.inputs[2])
    n.done(ms2.outputs[0])
    return m


def emission(name, col, strength=4.0, alpha_attr=None, alpha_kind='INSTANCER', col_attr=None):
    m = new_mat(name); n = N(m)
    em = n.n('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    if col_attr:
        n.l(n.attr(col_attr).outputs['Color'], em.inputs['Color'])
    else:
        em.inputs['Color'].default_value = (*col, 1)
    out = em.outputs[0]
    if alpha_attr:
        tr = n.n('ShaderNodeBsdfTransparent')
        ms = n.n('ShaderNodeMixShader')
        n.l(n.attr(alpha_attr, alpha_kind).outputs['Fac'], ms.inputs[0])
        n.l(tr.outputs[0], ms.inputs[1]); n.l(out, ms.inputs[2]); out = ms.outputs[0]
    n.done(out)
    return m
