#!/usr/bin/env python3
"""The rig: a faceless capsule mannequin, 2-bone IK and the exercise library. Pure Python + numpy, no Blender.

Every exercise is a function  pose = EXERCISES[name](a, p, B)  where
  a  = how far into the rep the body is: 0 = start (top), 1 = end of the range (bottom)
  p  = the side's params from plan.json (depth, stance, plates...)
  B  = the body (dimensions of the figure style)
A side's tempo turns time into a (amount()). solve() turns a pose into joints (IK keeps feet and hands planted),
segments() turns joints into the capsules / spheres / ellipsoids the renderer draws.

World: metres, z up, the figure faces +x, its left is +y, the floor is z=0, its feet start around x=0.

  python3 rig.py --check squat           # prints joint heights over one rep (sanity check, no render)
"""
import argparse
import math

import numpy as np

# ---------------------------------------------------------------- bodies
# toon  = the side-view chunky stick figure (Light vs heavy look)
# pearl = the 3/4 mannequin with shoulders, chest, pelvis, feet (Full vs half look)
BODIES = {
    'toon': dict(ankle_h=0.068, foot_len=0.0, shin=0.42, thigh=0.42, hip_w=0.035, spine=0.50, neck=0.215,
                 head_r=0.135, sh_w=0.03, sh_drop=0.075, upper=0.27, fore=0.27,
                 r_limb=0.068, r_torso=0.082, r_hand=0.068, toe_out=0.0, stagger=0.045),
    'pearl': dict(ankle_h=0.085, foot_len=0.17, shin=0.40, thigh=0.41, hip_w=0.10, spine=0.55, neck=0.19,
                  head_r=0.112, sh_w=0.185, sh_drop=0.05, upper=0.29, fore=0.25,
                  r_limb=0.05, r_torso=0.10, r_hand=0.042, toe_out=10.0),
}

# muscle name -> segment names that glow (see segments())
MUSCLES = {
    'quads': ['thighL', 'thighR'], 'hamstrings': ['thighL', 'thighR'], 'glutes': ['gluteL', 'gluteR'],
    'calves': ['shinL', 'shinR'], 'biceps': ['upperL', 'upperR'], 'triceps': ['upperL', 'upperR'],
    'forearms': ['foreL', 'foreR'], 'chest': ['chest'], 'back': ['chest'], 'abs': ['abdomen', 'torso'],
    'shoulders': ['deltL', 'deltR'], 'core': ['abdomen', 'torso'],
}


def V(*a):
    return np.array(a, float)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def rad(d):
    return math.radians(d)


def ease(x):
    x = min(1.0, max(0.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def lerp(a, b, t):
    return a + (b - a) * t


def two_bone(a, t, l1, l2, pole):
    """IK: joint a, target t, bone lengths, pole direction -> (middle joint, end). End is clamped if out of reach."""
    d = t - a
    dist = np.linalg.norm(d)
    u = d / dist if dist > 1e-9 else V(0, 0, -1)
    dc = min(max(dist, abs(l1 - l2) + 1e-4), (l1 + l2) * 0.9995)
    v = pole - np.dot(pole, u) * u
    v = unit(v) if np.linalg.norm(v) > 1e-6 else unit(np.cross(u, V(0, 1, 0)))
    ca = (l1 * l1 + dc * dc - l2 * l2) / (2 * l1 * dc)
    ang = math.acos(max(-1.0, min(1.0, ca)))
    mid = a + l1 * (math.cos(ang) * u + math.sin(ang) * v)
    return mid, a + u * dc


def leg_len(B):
    return B['thigh'] + B['shin']


def stand_hip(B):
    return B['ankle_h'] + leg_len(B) * 0.995


# ---------------------------------------------------------------- pose -> joints
def solve(pose, B):
    P = V(*pose['pelvis'])
    lean = rad(pose.get('lean', 0.0))
    s = V(math.sin(lean), 0, math.cos(lean))          # spine direction (pelvis -> neck)
    c = V(math.cos(lean), 0, -math.sin(lean))         # chest normal (where the figure faces)
    y = V(0, 1, 0)
    J = {'pelvis': P, 's': s, 'c': c}
    neck = P + B['spine'] * s
    J['neck'] = neck
    nod = rad(pose.get('nod', 0.0))
    hd = math.cos(nod) * s + math.sin(nod) * c
    J['head'] = neck + B['neck'] * hd
    J['hd'] = hd
    for side, sg in (('L', 1), ('R', -1)):
        # legs (IK to the ankle target)
        hip = P + sg * B['hip_w'] * y
        ank = V(*pose['feet'][side])
        pole = V(*pose.get('knee', [1, 0, 0])) + V(0, sg * 0.18, 0)
        knee, ank2 = two_bone(hip, ank, B['thigh'], B['shin'], pole)
        J['hip' + side], J['knee' + side], J['ankle' + side] = hip, knee, ank2
        if B['foot_len'] > 0:
            yaw = rad(pose.get('toe_out', B['toe_out'])) * sg
            fp = pose.get('foot_pitch', {}).get(side)
            if fp is None:   # auto: keep the toe on the floor (heel rises when the ankle rises)
                fp = math.degrees(math.asin(max(-0.2, min(1.0, (ank2[2] - B['ankle_h']) / B['foot_len']))))
            fp = rad(fp)
            fd = V(math.cos(yaw) * math.cos(fp), math.sin(yaw) * math.cos(fp), -math.sin(fp))
            J['toe' + side] = ank2 + B['foot_len'] * fd
            J['heel' + side] = ank2 - 0.045 * V(math.cos(yaw), math.sin(yaw), 0) + V(0, 0, -0.02)
            J['fd' + side] = fd
        # arms
        sh = neck - B['sh_drop'] * s + sg * B['sh_w'] * y
        J['shoulder' + side] = sh
        arm = pose['arms'][side]
        if 'ik' in arm:
            pole = V(*arm.get('pole', [-1, 0, -0.3])) + V(0, sg * 0.25, 0)
            el, hand = two_bone(sh, V(*arm['ik']), B['upper'], B['fore'], pole)
        else:
            flex, abd, elb = (rad(x) for x in arm['fk'])
            d = unit(math.cos(flex) * math.cos(abd) * (-s) + math.sin(flex) * math.cos(abd) * c
                     + math.sin(abd) * sg * y)
            el = sh + B['upper'] * d
            bend = V(*arm['bend']) if 'bend' in arm else c
            perp = bend - np.dot(bend, d) * d
            if np.linalg.norm(perp) < 1e-6:
                perp = s - np.dot(s, d) * d
            perp = unit(perp)
            hand = el + B['fore'] * (math.cos(elb) * d + math.sin(elb) * perp)
        J['elbow' + side], J['hand' + side] = el, hand
    return J


# ---------------------------------------------------------------- joints -> drawable parts
def _frame(z, ref):
    z = unit(z)
    x = ref - np.dot(ref, z) * z
    if np.linalg.norm(x) < 1e-6:
        x = V(1, 0, 0) - z[0] * z
    x = unit(x)
    return np.stack([x, np.cross(z, x), z], 1)   # columns = local x, y, z


def segments(J, B, style):
    """list of parts: ('capsule', name, a, b, ra, rb) | ('ellipsoid', name, centre, R(3x3), radii) """
    c, s = J['c'], J['s']
    out = []

    def cap(name, a, b, ra, rb=None):
        out.append(('capsule', name, a, b, ra, ra if rb is None else rb))

    def ell(name, ctr, radii, R=None):
        if R is None:
            R = np.stack([c, np.cross(s, c), s], 1)   # x = forward, y = left, z = up the spine
        out.append(('ellipsoid', name, ctr, R, radii))

    if style == 'toon':
        cap('torso', J['pelvis'], J['neck'], B['r_torso'])
        ell('head', J['head'], (B['head_r'],) * 3)
        for sd in 'LR':
            cap('thigh' + sd, J['hip' + sd], J['knee' + sd], B['r_limb'])
            cap('shin' + sd, J['knee' + sd], J['ankle' + sd], B['r_limb'])
            cap('upper' + sd, J['shoulder' + sd], J['elbow' + sd], B['r_limb'] * 0.9)
            cap('fore' + sd, J['elbow' + sd], J['hand' + sd], B['r_limb'] * 0.9)
        return out

    # pearl mannequin
    P, N = J['pelvis'], J['neck']
    y = V(0, 1, 0)
    ell('pelvis', P + 0.02 * s, (0.105, 0.155, 0.11))
    cap('abdomen', P + 0.06 * s, N - 0.22 * s, 0.105, 0.115)
    ell('chest', N - 0.15 * s + 0.01 * c, (0.125, 0.19, 0.18))
    cap('neck', N - 0.03 * s, N + 0.09 * J['hd'], 0.045)
    ell('head', J['head'], (0.105, 0.098, 0.125), _frame(J['hd'], c))
    for sd, sg in (('L', 1), ('R', -1)):
        ell('glute' + sd, P - 0.065 * c - 0.035 * s + sg * 0.072 * y, (0.075, 0.075, 0.085))
        ell('delt' + sd, J['shoulder' + sd] + 0.01 * s, (0.062, 0.062, 0.062))
        cap('thigh' + sd, J['hip' + sd], J['knee' + sd], 0.092, 0.058)
        cap('shin' + sd, J['knee' + sd], J['ankle' + sd], 0.06, 0.039)
        cap('upper' + sd, J['shoulder' + sd], J['elbow' + sd], 0.055, 0.042)
        cap('fore' + sd, J['elbow' + sd], J['hand' + sd], 0.04, 0.03)
        ell('hand' + sd, J['hand' + sd] + 0.035 * unit(J['hand' + sd] - J['elbow' + sd]), (0.035, 0.03, 0.05),
            _frame(J['hand' + sd] - J['elbow' + sd], c))
        fd = J['fd' + sd]
        up = unit(V(0, 0, 1) - fd[2] * fd)
        cap('foot' + sd, J['ankle' + sd] - 0.05 * fd - 0.042 * up, J['toe' + sd] - 0.045 * up, 0.042, 0.034)
    return out


def part_transform(part):
    """-> (location, quaternion wxyz, scale) for the renderer. Capsules are modelled along +Z from 0 to length."""
    if part[0] == 'capsule':
        _, _, a, b, ra, rb = part
        R = _frame(b - a, V(1, 0, 0) if abs(unit(b - a)[0]) < 0.9 else V(0, 0, 1))
        return a, mat_to_quat(R), (1, 1, 1)
    _, _, ctr, R, radii = part
    return ctr, mat_to_quat(R), radii


def mat_to_quat(m):
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        S = math.sqrt(t + 1.0) * 2
        w, x, y, z = 0.25 * S, (m[2, 1] - m[1, 2]) / S, (m[0, 2] - m[2, 0]) / S, (m[1, 0] - m[0, 1]) / S
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        S = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        w, x, y, z = (m[2, 1] - m[1, 2]) / S, 0.25 * S, (m[0, 1] + m[1, 0]) / S, (m[0, 2] + m[2, 0]) / S
    elif m[1, 1] > m[2, 2]:
        S = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        w, x, y, z = (m[0, 2] - m[2, 0]) / S, (m[0, 1] + m[1, 0]) / S, 0.25 * S, (m[1, 2] + m[2, 1]) / S
    else:
        S = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        w, x, y, z = (m[1, 0] - m[0, 1]) / S, (m[0, 2] + m[2, 0]) / S, (m[1, 2] + m[2, 1]) / S, 0.25 * S
    q = np.array([w, x, y, z])
    return q / np.linalg.norm(q)


# ---------------------------------------------------------------- the exercise library
# Each returns a pose dict. Props: list of {'type': 'barbell'|'dumbbell'|'bench'|'mat'|'box', ...}
def _feet(B, w, x=0.0, z=None):
    z = B['ankle_h'] if z is None else z
    st = B.get('stagger', 0.0)       # toon side view: far foot a touch behind so both legs read
    return {'L': [x - st, w, z], 'R': [x, -w, z]}


def squat(a, p, B):
    """Back squat (barbell on the upper back) or bodyweight squat (p.bar = false, arms forward).
    p: depth 0..1 (1 = below parallel), stance (half width, m), lean_top/lean_bottom (deg), bar (bool)."""
    depth = p.get('depth', 1.0)
    w = p.get('stance', 0.07 if B['foot_len'] == 0 else 0.17)
    hip_top = stand_hip(B)
    hip_bot = B['ankle_h'] + leg_len(B) * 0.40
    z = lerp(hip_top, lerp(hip_top, hip_bot, depth), a)
    k = (hip_top - z) / max(1e-6, hip_top - hip_bot)          # 0..1 how deep we are now
    lean = lerp(p.get('lean_top', 9.0), p.get('lean_bottom', 30.0), k ** 1.1)
    L = rad(lean)
    mid = 0.035 if B['foot_len'] == 0 else 0.05            # midfoot, a bit in front of the ankle
    bar_up, bar_back = B['spine'] - p.get('bar_drop', 0.17 if B['foot_len'] == 0 else 0.09), B['r_torso'] + 0.045
    if p.get('bar', True):
        off = bar_up * math.sin(L) - bar_back * math.cos(L)
    else:
        off = 0.33 * math.sin(L) + 0.05 * k     # keep the trunk's weight over the feet; arms go forward
    px = mid - off - 0.045 * (1 - k)         # standing tall: hips over the ankles, bar over midfoot
    pose = {'pelvis': [px, 0, z], 'lean': lean, 'nod': -lean * 0.55, 'feet': _feet(B, w),
            'knee': [1, 0, 0.1], 'props': []}
    s, c = V(math.sin(L), 0, math.cos(L)), V(math.cos(L), 0, -math.sin(L))
    P = V(px, 0, z)
    if p.get('bar', True):
        bar = P + bar_up * s - bar_back * c
        g = p.get('grip', 0.30 if B['foot_len'] else 0.22)
        pose['arms'] = {'L': {'ik': list(bar + V(0, g, 0)), 'pole': [-1, 0, -0.6]},
                        'R': {'ik': list(bar - V(0, g, 0)), 'pole': [-1, 0, -0.6]}}
        pose['props'].append({'type': 'barbell', 'centre': list(bar), 'plates': p.get('plates')})
    else:
        f = lerp(15, 85, min(1, k * 1.6)) + lean * 0.0
        pose['arms'] = {sd: {'fk': [f + lean * 0.6, 8, 10]} for sd in 'LR'}
    return pose


def pushup(a, p, B):
    """Push-up. p: depth 0..1, hands (half width)."""
    depth = p.get('depth', 1.0)
    hw = p.get('hands', 0.2 if B['foot_len'] else 0.04)
    body = B['thigh'] + B['shin'] + 0.002
    ank_z = B['ankle_h'] + (B['foot_len'] * 0.92 if B['foot_len'] else 0.0)
    arm = B['upper'] + B['fore']
    sh_from_hip = B['spine'] - B['sh_drop']
    reach = body * 0.9995 + sh_from_hip                     # ankle -> shoulder along the body line
    hand_r = B['r_hand']
    top = math.asin((arm * 0.985 + hand_r - ank_z) / reach)
    bot = math.asin((0.25 * arm + hand_r + 0.02 - ank_z) / reach)
    th = lerp(top, lerp(top, bot, depth), a)
    d = V(math.cos(th), 0, math.sin(th))
    ank = V(0, 0, ank_z)
    P = ank + body * 0.9995 * d
    sh_top = ank + reach * V(math.cos(top), 0, math.sin(top))
    lean = 90 - math.degrees(th)
    hx = sh_top[0] + 0.02
    return {'pelvis': list(P), 'lean': lean, 'nod': -30, 'feet': {'L': [0, 0.08, ank_z], 'R': [0, -0.08, ank_z]},
            'knee': [0, 0, -1], 'foot_pitch': {'L': 70, 'R': 70},
            'arms': {'L': {'ik': [hx, hw, hand_r], 'pole': [-1, 0.6, 0.5]},
                     'R': {'ik': [hx, -hw, hand_r], 'pole': [-1, -0.6, 0.5]}},
            'props': [{'type': 'mat'}] if p.get('mat', True) else []}


def plank(a, p, B):
    """Forearm plank, held. a just makes it breathe. p: hips (deg, + = piked, - = sagging)."""
    body = B['thigh'] + B['shin'] + 0.002
    ank_z = B['ankle_h'] + (B['foot_len'] * 0.92 if B['foot_len'] else 0.0)
    sh_h = B['upper'] + B['r_limb'] * 0.9
    hips = rad(p.get('hips', 0.0) + 1.2 * math.sin(a * math.pi))
    # legs from the ankles up at angle th, trunk continues at th - hips; shoulders end at height sh_h
    sh_from_hip = B['spine'] - B['sh_drop']
    th = 0.2
    for _ in range(40):   # solve th so the shoulders sit at sh_h
        P = V(0, 0, ank_z) + body * 0.9995 * V(math.cos(th), 0, math.sin(th))
        tt = th - hips
        sh = P + sh_from_hip * V(math.cos(tt), 0, math.sin(tt))
        th -= (sh[2] - sh_h) * 0.5
    lean = 90 - math.degrees(th - hips)
    shx = sh[0]
    return {'pelvis': list(P), 'lean': lean, 'nod': -25, 'feet': {'L': [0, 0.08, ank_z], 'R': [0, -0.08, ank_z]},
            'knee': [0, 0, -1], 'foot_pitch': {'L': 70, 'R': 70},
            'arms': {'L': {'ik': [shx + B['fore'], 0.09, B['r_hand']], 'pole': [0, 0.3, -1]},
                     'R': {'ik': [shx + B['fore'], -0.09, B['r_hand']], 'pole': [0, -0.3, -1]}},
            'props': [{'type': 'mat'}] if p.get('mat', True) else []}


def jumping_jack(a, p, B):
    """Jumping jack: a = 0 feet together arms down, 1 = feet wide arms overhead. Hops on the way out and in."""
    w = lerp(0.07 if B['foot_len'] == 0 else 0.11, p.get('wide', 0.40), a)
    hop = 4 * a * (1 - a) * p.get('hop', 0.09)
    z = stand_hip(B) - 0.03 * a + hop
    feet = _feet(B, w, 0.0, B['ankle_h'] + hop * 0.9)
    # straight legs: keep the hip-ankle distance a hair under full length
    up = lerp(8, 172, a)
    return {'pelvis': [0, 0, z], 'lean': 0, 'feet': feet, 'knee': [1, 0, 0],
            'arms': {sd: {'fk': [0, up, lerp(5, 20, a)], 'bend': [0, 0, 1]} for sd in 'LR'}, 'props': []}


def curl(a, p, B):
    """Standing dumbbell curl, both arms. p: dumbbell (plate radius, m), elbow_top (deg)."""
    w = p.get('stance', 0.07 if B['foot_len'] == 0 else 0.13)
    e = lerp(p.get('elbow_bottom', 12), p.get('elbow_top', 145), a)
    f = lerp(2, 12, a)
    pose = {'pelvis': [0, 0, stand_hip(B)], 'lean': 2, 'feet': _feet(B, w), 'knee': [1, 0, 0],
            'arms': {sd: {'fk': [f, 6, e]} for sd in 'LR'}, 'props': []}
    J = solve(pose, B)
    for sd in 'LR':
        pose['props'].append({'type': 'dumbbell', 'centre': list(J['hand' + sd]), 'size': p.get('dumbbell', 0.06),
                              'color': p.get('color')})
    return pose


def lunge(a, p, B):
    """Static split squat / lunge. p: step (front-back distance), depth 0..1, front ('L' or 'R')."""
    step = p.get('step', 0.85)
    fr = p.get('front', 'L')
    bk = 'R' if fr == 'L' else 'L'
    w = 0.05 if B['foot_len'] == 0 else 0.11
    z_top = B['ankle_h'] + math.sqrt(max(0.0, (leg_len(B) * 0.985) ** 2 - (step / 2) ** 2))
    z_bot = B['ankle_h'] + B['shin'] * 0.95 + 0.02
    z = lerp(z_top, lerp(z_top, z_bot, p.get('depth', 1.0)), a)
    feet = {fr: [step * 0.5, w if fr == 'L' else -w, B['ankle_h']],
            bk: [-step * 0.5, w if bk == 'L' else -w, B['ankle_h'] + (0.05 if B['foot_len'] else 0.0)]}
    return {'pelvis': [-0.02, 0, z], 'lean': lerp(3, 8, a), 'nod': -4, 'feet': feet, 'knee': [1, 0, 0],
            'foot_pitch': {bk: 35} if B['foot_len'] else {},
            'arms': {sd: {'fk': [5, 8, 15]} for sd in 'LR'}, 'props': []}


def glute_bridge(a, p, B):
    """Glute bridge: lying on the back, feet flat, hips drive up. Head at -x, knees up."""
    sh = V(-0.30, 0, B['r_torso'] + 0.01)
    sh_from_hip = B['spine'] - B['sh_drop']
    phi = rad(lerp(4, p.get('top', 32), a))
    P = sh + sh_from_hip * V(math.cos(phi), 0, math.sin(phi))
    lean = -(90 + math.degrees(phi))
    ax = sh[0] + sh_from_hip + 0.50
    w = 0.08 if B['foot_len'] == 0 else 0.14
    return {'pelvis': list(P), 'lean': lean, 'nod': 60, 'feet': _feet(B, w, ax), 'knee': [0, 0, 1],
            'arms': {'L': {'ik': [sh[0] + 0.5, 0.25, B['r_hand']], 'pole': [0, 1, 1]},
                     'R': {'ik': [sh[0] + 0.5, -0.25, B['r_hand']], 'pole': [0, -1, 1]}},
            'props': [{'type': 'mat'}] if p.get('mat', True) else []}


def stand(a, p, B):
    """Idle standing, breathing."""
    w = 0.07 if B['foot_len'] == 0 else 0.12
    return {'pelvis': [0, 0, stand_hip(B) - 0.005 * a], 'lean': 1, 'feet': _feet(B, w), 'knee': [1, 0, 0],
            'arms': {sd: {'fk': [2, 7, 8]} for sd in 'LR'}, 'props': []}


# floor moves are built from the feet: shift them so the body sits centred on its spotlight
CENTER = {'pushup': -0.68, 'plank': -0.66, 'glute_bridge': -0.22}
# moves that only read from the front (side-view toon look turns these figures to face the camera)
FRONT_VIEW = {'jumping_jack'}

EXERCISES = {'squat': squat, 'pushup': pushup, 'plank': plank, 'jumping_jack': jumping_jack, 'curl': curl,
             'lunge': lunge, 'glute_bridge': glute_bridge, 'stand': stand}


# ---------------------------------------------------------------- time -> a
def amount(t, tempo, offset=0.0, rng=(0.0, 1.0)):
    """tempo = [down, hold_bottom, up, hold_top] seconds. Starts at the top (a = range low)."""
    down, hb, up, ht = tempo
    T = down + hb + up + ht
    u = (t + offset) % T
    if u < down:
        x = ease(u / down)
    elif u < down + hb:
        x = 1.0
    elif u < down + hb + up:
        x = 1.0 - ease((u - down - hb) / up)
    else:
        x = 0.0
    return rng[0] + (rng[1] - rng[0]) * x


def reps_done(t, tempo, offset=0.0):
    return int((t + offset) // sum(tempo))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', default='squat')
    ap.add_argument('--style', default='toon')
    a = ap.parse_args()
    B = BODIES[a.style]
    for k in range(0, 11):
        x = k / 10
        J = solve(EXERCISES[a.check](x, {}, B), B)
        dl = np.linalg.norm(J['ankleL'] - J['hipL']), B['thigh'] + B['shin']
        print(f"a={x:.1f} pelvis={np.round(J['pelvis'], 3)} knee={np.round(J['kneeL'], 3)} "
              f"ankle={np.round(J['ankleL'], 3)} head={np.round(J['head'], 3)} reach={dl[0]:.3f}/{dl[1]:.3f}")
