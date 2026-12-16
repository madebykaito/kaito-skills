# Why Soldiers Break Step on Bridges: the worked example scene.
# Five sets 1000 m apart (each shot only sees one): A = the 1831 chain bridge, B = a park swing,
# C = the army office, D = a pastel London bridge with the sign, E = the 2000 footbridge.
# Every time below is tied to a spoken word (T.at("word")), so a new voice take keeps the cuts on the words.
from studio import *
from mathutils import Matrix

A, B, C, D, E = V(0, 0, 0), V(1000, 0, 0), V(0, 1000, 0), V(-1000, 0, 0), V(0, -1000, 0)
BANK = 2.2          # top of the river banks
FLOOR = 2.28        # where feet stand on banks, roads and decks
IRON = M("#2e3238", "metal", rough=0.45)
STONE = M("#b9ab92", "stone", scale=1.4)


def catenary(a, b, sag, n=24):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def river_set(O, river_w=17, length=200, seed=1, town_north=True, town_south=True, lit=False):
    """a river along X with raised grassy banks, stone walls, trees, houses, hills and sky"""
    water(O, size=(length, river_w + 2))
    box((length, river_w + 1, 0.6), O + V(0, 0, -1.2), M("#6d6247", "sand"), bevel=0)   # river bed, 0.6 m (two feet) down
    for s in (1, -1):
        yc = s * (river_w / 2 + 40)
        box((length, 80, BANK - 0.25), O + V(0, yc, 0), STONE, bevel=0.05)
        box((length, 80, 0.25), O + V(0, yc, BANK - 0.25), M(PAL["grass"], "grass", scale=3), bevel=0.04)
        box((length, 0.5, 0.35), O + V(0, s * (river_w / 2 + 0.25), BANK), M("#a99c84", "stone", scale=1.2), bevel=0.06)   # bank kerb
    rr = rnd(seed)
    for s, on in ((1, town_north), (-1, town_south)):
        y0 = s * (river_w / 2 + 2.5)
        for k in range(14):
            x = -60 + k * 9 + rr.uniform(-2, 2)
            if abs(x) < 7: continue
            tree(O + V(x, y0 + s * rr.uniform(0, 3), BANK), kind=rr.choice(["round", "round", "pine"]), h=rr.uniform(3.5, 5.5), seed=rr.randint(0, 999))
        if on and s > 0:
            house_row(O + V(-48, river_w / 2 + 22, BANK), n=8, seed=seed + 1, lit=lit)
            house_row(O + V(8, river_w / 2 + 22, BANK), n=8, seed=seed + 6, lit=lit)
        elif on:
            house_row(O + V(48, -(river_w / 2 + 22), BANK), n=8, seed=seed, lit=lit, facing=180)
            house_row(O + V(-8, -(river_w / 2 + 22), BANK), n=8, seed=seed + 5, lit=lit, facing=180)
        scatter(O + V(0, s * (river_w / 2 + 9), BANK), size=(90, 12), n=420, seed=seed + (s > 0) * 7, avoid=[(O.x - 2.5, -999, O.x + 2.5, 999)])
    mountains(O, n=11, seed=seed + 2)
    clouds(O, n=14, radius=90, height=(18, 34), seed=seed + 3)


# ====================================================================== A: the 1831 chain bridge
river_set(A, seed=3)
road(A + V(0, -45, BANK), A + V(0, -10.6, BANK), w=3.6, color="#a08a6a", kind="dirt")
road(A + V(0, 10.6, BANK), A + V(0, 45, BANK), w=3.6, color="#a08a6a", kind="dirt")
fence(A + V(-30, -9.6, BANK), A + V(-3, -9.6, BANK)); fence(A + V(3, -9.6, BANK), A + V(30, -9.6, BANK))
fence(A + V(-30, 9.6, BANK), A + V(-3, 9.6, BANK)); fence(A + V(3, 9.6, BANK), A + V(30, 9.6, BANK))
boat = group([prism([(-1.4, 0.3), (1.4, 0.3), (1.0, -0.15), (-1.0, -0.15)], 1.0, A + V(0, 0, 0), M("#8a4f2c", "planks", scale=0.4), axis="Y", name="hull"),
              box((0.9, 0.12, 0.08), A + V(0, 0, 0.25), M("#6b4423", "wood"), name="seat")], "boat", at=A)
boat.location = A + V(-14, -3.5, 0.12)
wobble(boat, 0, 64, axis=2, amp=0.04, hz=0.4)

# deck (pivots at its south end so the north corner can drop into the river)
DECK_TOP = FLOOR
deck_parts = [box((3.4, 21.4, 0.32), A + V(0, 0, DECK_TOP - 0.32), M("#8a6440", "planks", scale=0.35), bevel=0.03, name="deck")]
for s in (-1, 1):
    deck_parts.append(box((0.12, 21.4, 0.1), A + V(s * 1.62, 0, DECK_TOP + 0.85), M("#2e3238", "metal"), bevel=0.02, name="rail"))
    for y in range(-10, 11):
        deck_parts.append(box((0.06, 0.06, 0.85), A + V(s * 1.62, y, DECK_TOP), IRON, bevel=0.01, name="post"))
hangers = []
for s in (-1, 1):
    for y in range(-9, 10):
        top = 9.2 - 6.0 * (1 - (y / 10.2) ** 2)
        hangers.append(cyl(0.025, top - DECK_TOP, A + V(s * 1.75, y, DECK_TOP), IRON, seg=6, name="hanger"))
deck = group(deck_parts + hangers, "deck_group", at=A + V(0, -10.7, DECK_TOP - 0.16))

# towers: pairs of iron columns on stone plinths; the north-east one is its own group so it can topple
cols = {}
for sy in (-1, 1):
    for sx in (-1, 1):
        base = A + V(sx * 2.1, sy * 10.2, BANK)
        parts = [box((1.0, 1.0, 0.9), base, STONE, bevel=0.06, name="plinth"),
                 cyl(0.3, 6.4, base + V(0, 0, 0.9), M("#3a3f47", "metal", rough=0.4), seg=20, r2=0.24, name="column"),
                 cyl(0.42, 0.25, base + V(0, 0, 7.3), IRON, seg=20, name="capital"),
                 ball(0.33, base + V(0, 0, 7.85), M("#c9a24a", "gold"), seg=16, name="finial")]
        cols[(sx, sy)] = group(parts, "column_group", at=base)
TOP = 7.4
# main chains (intact until the deck drops) and their slack versions after
main = {s: tube(catenary(A + V(s * 1.75, -10.2, TOP + BANK - 0.4), A + V(s * 1.75, 10.2, TOP + BANK - 0.4), 6.0), 0.07, IRON, name="main_chain") for s in (-1, 1)}
slack_w = tube(catenary(A + V(-1.75, -10.2, TOP + BANK - 0.4), A + V(-1.75, 10.2, TOP + BANK - 0.4), 7.3), 0.07, IRON, name="slack_w")
slack_e = tube([A + V(1.75, -10.2, TOP + BANK - 0.4), A + V(1.9, -6, 5.5), A + V(2.2, -2, 2.4), A + V(2.6, 1, 0.1)], 0.07, IRON, name="slack_e")
show_at(main[1], None, T.at("and", after=30.5)); show_at(main[-1], None, T.at("dropped") - 0.15)
show_at(slack_w, T.at("dropped") - 0.15, None); show_at(slack_e, T.at("and", after=30.5), None)

# back-stay chains down to the anchor blocks; the north-east one ends on the bad bolt
ANCH = A + V(2.1, 17.0, BANK)
stays = {}
for sy in (-1, 1):
    for sx in (-1, 1):
        a = A + V(sx * 2.1, sy * 10.2, BANK + TOP - 0.2)
        b = A + V(sx * 2.1, sy * 16.15, BANK + 0.65)
        stays[(sx, sy)] = chain(a, b, sag=0.35, link=0.3)
        box((1.6, 1.6, 1.0), A + V(sx * 2.1, sy * 17.0, BANK), STONE, bevel=0.08, name="anchor")
plate = box((0.5, 0.06, 0.5), ANCH + V(0, -0.83, 0.42), IRON, bevel=0.01, name="plate")
crack = box((0.012, 0.11, 0.11), ANCH + V(0.0, -0.9, 0.595), M("#111111"), bevel=0, name="crack")
bolt_l = group([cyl(0.05, 0.18, ANCH + V(-0.09, -0.9, 0.65), M("#6a6e75", "metal"), axis="X", seg=12, origin="center", name="bolt"),
                cyl(0.09, 0.06, ANCH + V(-0.18, -0.9, 0.65), IRON, axis="X", seg=6, origin="center", name="bolt_head"), crack], "bolt_l", at=ANCH + V(0.0, -0.9, 0.65))
bolt_r = group([cyl(0.05, 0.18, ANCH + V(0.09, -0.9, 0.65), M("#6a6e75", "metal"), axis="X", seg=12, origin="center", name="bolt"),
                cyl(0.09, 0.06, ANCH + V(0.18, -0.9, 0.65), IRON, axis="X", seg=6, origin="center", name="bolt_nut")], "bolt_r", at=ANCH + V(0.0, -0.9, 0.65))
snapped = tube([A + V(2.1, 10.2, BANK + TOP - 0.2), A + V(2.1, 11.6, BANK + 4.4), A + V(2.15, 12.2, BANK + 2.6)], 0.06, IRON, name="snapped_stay")
snap_t = T.at("crack")
t_fall = T.at("and", after=30.5)
show_at(stays[(1, 1)], None, snap_t); show_at(snapped, snap_t, t_fall)
# the bolt shakes harder with every stomp, then flies apart
for ob in (bolt_l, bolt_r):
    prop_bounce(ob, T.at("What"), snap_t, amp=0.006, hz=2.6, axis=2, grow=2.5, steps=True)
prop_bounce(stays[(1, 1)], T.at("What"), snap_t, amp=0.02, hz=2.6, axis=2, grow=2.0, steps=True)
key_move(bolt_l, snap_t, snap_t + 0.5, to=bolt_l.location + V(-0.9, -0.8, 0.5), rot=(0, -200, 40), kind="out")
key_move(bolt_l, snap_t + 0.5, snap_t + 0.9, to=bolt_l.location + V(-1.2, -1.2, -0.7), kind="in")
key_move(bolt_r, snap_t, snap_t + 0.5, to=bolt_r.location + V(0.8, -0.7, 0.6), rot=(0, 220, -30), kind="out")
key_move(bolt_r, snap_t + 0.5, snap_t + 0.9, to=bolt_r.location + V(1.1, -1.0, -0.7), kind="in")
splash(ANCH + V(0, -0.9, 0.65), snap_t, size=0.6, n=12, color="#cbbfa8")
# the north-east column topples toward the river, then the deck's north corner drops
key_move(cols[(1, 1)], T.at("iron", after=29) + 0.05, T.at("and", after=30.5), rot=(78, 0, 8), kind="in")
DROP = Euler((math.radians(-9), math.radians(7), 0))
key_move(deck, T.at("dropped") - 0.15, T.at("dropped") + 0.3, rot=(-9, 7, 0), kind="in")
splash(A + V(1.5, 9.5, 0.1), T.at("dropped") + 0.3, size=1.6, n=18)
sign("BROUGHTON", A + V(-3.4, -12.5, BANK + 1.3), w=2.8, h=0.7)
lamp_post(A + V(2.6, -11.0, BANK), lit=False); lamp_post(A + V(-2.6, 11.0, BANK), lit=False)
year = text3d("1831", A + V(0, 2, 14.5), size=4.2, mat=M("#ffe9a8", emit=0.9), depth=0.35, name="year")
year.rotation_euler = (math.radians(90), 0, math.radians(-25))
pop_in(year, T.at("1831") - 0.1, 0.4); show_at(year, None, T.at("You", after=6))

# the marching column: four abreast, in step (phase 0)
def on_deck(p):
    """where a point on the deck ends up after the drop"""
    piv = deck.location
    return piv + DROP.to_matrix() @ (Vector(p) - piv)


t_go, t_stop = T.at("1831"), T.at("Left", after=20)
rows = [3.5, 2.4, 1.3, 0.2, -0.9]
xs = [-0.97, -0.32, 0.32, 0.97]
names = [f"rifleman_{i:02d}" for i in range(1, 13)] + ["rifleman_01", "rifleman_05", "rifleman_09", "rifleman_03",
                                                        "rifleman_07", "rifleman_11", "rifleman_02", "rifleman_06"]
sold = []
rr = rnd(21)
for r, y_end in enumerate(rows):
    for c_, x in enumerate(xs):
        k = r * 4 + c_
        travel = 1.2 * (t_stop - t_go)
        s = char(names[k], A + V(x, y_end - travel, FLOOR), face=1 if x > 0 else -1, scale=0.92)
        s.walk(t_go, t_stop, A + V(x, y_end, FLOOR), phase=0.0, hz=1.3)
        s.march(t_stop, snap_t, phase=0.0, hz=1.3)
        s.bounce(T.at("Then", after=10), snap_t, amp=0.035, hz=2.6, grow=2.2, steps=True)
        s.expr(T.at("felt") + 0.1, "shocked"); s.expr(T.at("instead"), rr.choice(["laugh", "grin", "happy"]))
        if r < 2 and c_ % 2 == 0: s.gesture(T.at("loved") - 0.2, T.at("Somebody") + 0.6, "raise")
        s.expr(T.at("stomped"), rr.choice(["grin", "determined", "laugh"]))
        s.expr(snap_t + 0.1, "shocked"); s.expr(T.at("dropped") - 0.1, rr.choice(["shocked", "worried"]))
        p_deck = A + V(x, y_end, FLOOR)
        s.move(T.at("dropped") - 0.15, T.at("dropped") + 0.3, on_deck(p_deck), kind="in")
        if y_end > 0.5 or (y_end > 0 and x > 0):
            side = 1 if x > 0 else -1
            land = A + V(side * rr.uniform(2.5, 4.8), y_end + rr.uniform(0.5, 3.0), -0.58)
            t_th = T.at("throwing") + rr.uniform(0.0, 0.7)
            s.move(t_th, t_th + 0.55, land, kind="in"); s.tilt(t_th, t_th + 0.5, 25 * side)
            splash(land + V(0, 0, 0.6), t_th + 0.55, size=0.9, n=12)
            s.expr(t_th + 0.6, rr.choice(["dizzy", "sad", "worried", "dizzy"]))
            if k == 4: s.gag(T.at("Luckily"), T.at("Every", after=37), "stars")
            if k == 1: s.gag(T.at("Luckily"), T.at("Every", after=37), "sweat")
        sold.append(s)
whistler = sold[1]   # front row, so nobody stands between it and the camera
whistler.expr(T.at("Somebody"), "whistle"); whistler.gag(T.at("Somebody") + 0.2, T.at("stomped") + 0.3, "notes")
whistler.expr(T.at("stomped") + 0.4, "grin")
sgt = char("sergeant", A + V(-1.15, 4.9 - 1.2 * (t_stop - t_go) + 1.5, FLOOR), face=1)
sgt.walk(t_go, t_stop - 0.2, A + V(-1.15, 4.9, FLOOR), phase=0.0, hz=1.3)
sgt.turn(t_stop - 0.2, -1)
sgt.bounce(T.at("Then", after=10), snap_t, amp=0.035, hz=2.6, grow=2.2, steps=True)
sgt.expr(T.at("felt"), "shocked"); sgt.expr(T.at("instead"), "laugh")
sgt.expr(t_stop - 0.1, "angry"); sgt.say(T.line(5)[0], T.line(5)[1]); sgt.gesture(t_stop, T.line(5)[1], "fist")
sgt.expr(T.line(5)[1] + 0.1, "grin")
sgt.expr(snap_t + 0.1, "shocked")
sgt.move(T.at("dropped") - 0.15, T.at("dropped") + 0.3, on_deck(A + V(-1.15, 4.9, FLOOR)), kind="in")
sgt.expr(T.at("Luckily"), "sad"); sgt.gesture(T.at("Luckily") + 0.3, T.at("Every", after=37), "facepalm")

# ====================================================================== B: the park swing
terrain(B, size=(140, 140), hills=0.9, seed=4)
scatter(B, size=(40, 40), n=700, seed=12, avoid=[(B.x - 2, -2.5, B.x + 2, 2.5)])
for k, (x, y) in enumerate([(-9, 6), (-5, 11), (4, 12), (9, 7), (13, 15), (-14, 14), (-3, 20), (8, 22)]):
    tree(B + V(x, y, 0), kind="round" if k % 3 else "pine", h=4.5 + (k % 3), seed=k + 40)
for k, (x, y) in enumerate([(-4, 4), (5, 5), (-7, -2), (6, -3)]):
    bush(B + V(x, y, 0), r=0.7, seed=k)
bench(B + V(-3.5, 2.5, 0), rot=10)
SW = B + V(0, 0, 2.7)
for sx in (-1.3, 1.3):
    for sy in (-0.9, 0.9):
        tube([B + V(sx, sy, 0), B + V(sx, 0, 2.75)], 0.07, M("#d24a3a", "paint"), name="swing_leg")
cyl(0.08, 2.9, SW + V(-1.45, 0, 0), M("#d24a3a", "paint"), axis="X", seg=12, origin="center", name="swing_bar").location = SW
pivot = group([cyl(0.015, 1.95, SW + V(s, 0, -1.95), M("#5a4a3a"), seg=6, name="rope") for s in (-0.32, 0.32)] +
              [box((0.8, 0.32, 0.06), SW + V(0, 0, -2.0), M("#f2c14e", "wood"), bevel=0.02, name="seat")], "swing", at=SW)
kid = char("kid", SW + V(0, 0, -1.97), face=1)
dad = char("dad", B + V(0.15, -1.75, 0.02), face=1)
t0s, t1s = T.at("Every", after=37), T.at("seventy-four", after=39)
ang = lambda t: math.radians((18 + 30 * (t - t0s) / (t1s - t0s)) * math.sin(2 * math.pi * 0.5 * (t - t0s) - math.pi / 2))
f = fr(t0s) - 2
while f <= fr(t1s) + 2:
    t = (f - 1) / FPS
    pivot.rotation_euler = (ang(t), 0, 0); pivot.keyframe_insert("rotation_euler", frame=f)
    f += 1
prev = None
steps_ = int((t1s - t0s + 0.2) * 15)
for i in range(steps_ + 1):
    ta = t0s - 0.1 + i / 15
    p = SW + Matrix.Rotation(ang(ta), 3, "X") @ Vector((0, 0, -1.97))
    if i: kid.move(ta - 1 / 15, ta, p, kind="linear")
    else: kid.pos0 = p.copy(); kid.root.location = p
kid.expr(t0s, "happy"); kid.expr(t0s + 1.2, "laugh"); kid.gesture(t0s, t1s, "raise")
dad.expr(t0s, "happy")
for n in range(3):
    tp = t0s + n * 2.0
    dad.gesture(tp - 0.25, tp + 0.25, "reach")

# ====================================================================== C: the army office
box((9, 7, 0.2), C + V(0, 0, -0.2), M("#7a5432", "planks", scale=0.5), bevel=0, name="floor")
box((9, 0.25, 3.6), C + V(0, 2.6, 0), M("#5f7d6a", "paint"), bevel=0, name="wall_back")
box((0.25, 7, 3.6), C + V(-3.8, 0, 0), M("#5f7d6a", "paint"), bevel=0, name="wall_left")
box((0.25, 7, 3.6), C + V(4.4, 0, 0), M("#5f7d6a", "paint"), bevel=0, name="wall_right")
box((9, 0.3, 0.3), C + V(0, 2.45, 0), M("#3d2a1a", "wood"), bevel=0.02, name="skirting")
window(C + V(1.9, 2.45, 1.7), w=1.4, h=1.6, frame="#efe4cc", lit=True)
light("AREA", C + V(1.9, 1.0, 2.2), energy=420, color=(1.0, 0.92, 0.8), radius=1.6, reach=12, rot=(70, 0, 180))
shelf(C + V(-2.2, 2.25, 0), w=1.8, h=2.4)
frame_ = box((1.5, 0.05, 1.0), C + V(-0.2, 2.45, 1.7), M("#c9a24a", "gold"), bevel=0.02, name="frame")
box((1.3, 0.03, 0.82), C + V(-0.2, 2.42, 1.79), M("#e9dcb8", "paint"), bevel=0, name="map")
for k in range(6):
    box((0.18 + 0.05 * (k % 3), 0.02, 0.12), C + V(-0.65 + k * 0.18, 2.4, 1.95 - (k % 2) * 0.25), M("#7fa36b"), bevel=0, name="land")
table(C + V(0, 0.4, 0), w=2.0, d=1.0)
chair(C + V(0.0, 1.2, 0), rot=180)
candle(C + V(-0.75, 0.3, 0.78))
light("POINT", C + V(-0.75, 0.2, 1.3), energy=60, color=(1.0, 0.7, 0.4), radius=0.1, reach=6)
for k in range(3):
    box((0.3, 0.42, 0.01), C + V(0.4 + k * 0.05, 0.35 - k * 0.03, 0.79 + k * 0.01), M("#f4ecd8"), bevel=0, rot=(0, 0, 8 * k - 8), name="paper")
cyl(0.05, 0.08, C + V(0.75, 0.55, 0.78), M("#1d2b4a", "glass"), seg=12, name="inkwell")
light("AREA", C + V(0, -1.5, 4.0), energy=500, color=(1.0, 0.95, 0.88), radius=4.0, reach=14)
OC = C + V(0.45, -0.25, 1.05)
order = group([box((0.95, 0.03, 0.7), OC, M("#f7f0dc"), bevel=0.01, name="order"),
               text3d("NEW RULE:", OC + V(0, -0.03, 0.55), size=0.13, mat=M("#7a1f1f"), depth=0.004),
               text3d("BREAK STEP", OC + V(0, -0.03, 0.36), size=0.16, mat=M("#111111"), depth=0.004),
               text3d("ON BRIDGES", OC + V(0, -0.03, 0.16), size=0.13, mat=M("#111111"), depth=0.004)], "order", at=OC + V(0, 0, 0.35))
pop_in(order, T.at("new", after=43) - 0.1, 0.35)
gen = char("general", C + V(-0.5, 0.95, 0.0), face=1)
gen.expr(T.at("So"), "determined"); gen.say(T.at("So"), T.at("rule") + 0.4)
gen.gesture(T.at("army"), T.at("rule"), "fist"); gen.gesture(T.at("rule"), T.at("step", after=44) + 0.3, "point")
gen.expr(T.at("rule") + 0.1, "smug")

# ====================================================================== D: a pastel London bridge with the sign
river_set(D, seed=8, lit=True)
road(D + V(0, -45, BANK), D + V(0, -10.6, BANK), w=4.4, color="#6f7378", kind="paint")
road(D + V(0, 10.6, BANK), D + V(0, 45, BANK), w=4.4, color="#6f7378", kind="paint")
PINK, BLUE, CREAM = "#e7a7bd", "#8fc3e6", "#f4ecd8"
d_parts = [box((4.4, 21.6, 0.36), D + V(0, 0, FLOOR - 0.36), M("#6f7378", "paint"), bevel=0.03, name="d_deck"),
           box((4.6, 21.6, 0.28), D + V(0, 0, FLOOR - 0.62), M(CREAM), bevel=0.03, name="d_girder")]
for s in (-1, 1):
    d_parts.append(box((0.1, 21.6, 0.08), D + V(s * 2.15, 0, FLOOR + 0.95), M(CREAM), bevel=0.02, name="d_rail"))
    for y in [i * 0.8 - 10.4 for i in range(27)]:
        d_parts.append(box((0.05, 0.05, 0.95), D + V(s * 2.15, y, FLOOR), M(CREAM), bevel=0.01, name="d_post"))
d_deck = group(d_parts, "d_deck_group", at=D + V(0, 0, FLOOR))
DT = BANK + 8.5
for sy in (-1, 1):
    for sx in (-1, 1):
        b0 = D + V(sx * 2.5, sy * 10.0, BANK)
        cyl(0.34, 7.6, b0, M(PINK), seg=8, r2=0.26, bevel=0.02, name="d_column")
        cyl(0.48, 0.3, b0 + V(0, 0, 7.6), M(BLUE), seg=8, name="d_cap")
        cone(0.4, 1.1, b0 + V(0, 0, 7.9), M(BLUE), seg=8, name="d_spire")
        ball(0.12, b0 + V(0, 0, 9.05), M("#f2c14e", "gold"), seg=10, name="d_ball")
    box((5.4, 0.4, 0.5), D + V(0, sy * 10.0, BANK + 6.6), M(BLUE), bevel=0.05, name="d_beam")
    for sx in (-1, 1):   # little octagonal toll booths
        bt = D + V(sx * 3.9, sy * 9.3, BANK)
        cyl(0.7, 2.2, bt, M(CREAM), seg=8, name="booth"); cone(0.9, 0.9, bt + V(0, 0, 2.2), M(BLUE), seg=8, name="booth_roof")
bulbs = M("#fff2c4", "glow", emit=6.0)
for s in (-1, 1):
    pts = catenary(D + V(s * 2.3, -10.0, BANK + 7.5), D + V(s * 2.3, 10.0, BANK + 7.5), 5.6, n=40)
    tube(pts, 0.06, M(CREAM), name="d_chain")
    for p in pts[1:-1]:
        ball(0.09, p - V(0, 0, 0.12), bulbs, seg=8, name="bulb")
    for y in range(-9, 10):
        top = BANK + 7.5 - 5.6 * (1 - (y / 10.0) ** 2)
        cyl(0.02, top - FLOOR, D + V(s * 2.3, y, FLOOR), M(CREAM), seg=6, name="d_hanger")
    for k in range(5):  # the fan of straight stays from each tower top
        for sy in (-1, 1):
            tube([D + V(s * 2.4, sy * 10.0, BANK + 7.3), D + V(s * 2.3, sy * (8.6 - k * 1.5), FLOOR + 0.6)], 0.025, M(CREAM), name="d_stay")
for x in range(-40, 41, 8):
    if abs(x) > 4:
        lamp_post(D + V(x, -9.8, BANK), lit=True); lamp_post(D + V(x, 9.8, BANK), lit=True)
SIGN = D + V(2.75, -11.6, BANK)
sg = [box((2.2, 0.08, 1.15), SIGN + V(0, 0, 0.95), M("#1c2e4a", "paint"), bevel=0.03, name="sign_board"),
      box((2.36, 0.06, 1.3), SIGN + V(0, 0.03, 0.88), M(CREAM), bevel=0.02, name="sign_frame")]
for i, line in enumerate(["ALL TROOPS MUST", "BREAK STEP WHEN MARCHING", "OVER THIS BRIDGE"]):
    sg.append(text3d(line, SIGN + V(0, -0.05, 1.82 - i * 0.3), size=0.2 if i != 1 else 0.155, mat=M("#f4ecd8", emit=0.4), depth=0.005, name="sign_text"))
for sx in (-0.85, 0.85):
    sg.append(box((0.09, 0.09, 1.0), SIGN + V(sx, 0.05, 0), M("#1c2e4a"), bevel=0.01, name="sign_post"))
group(sg, "albert_sign", at=SIGN)
light("POINT", SIGN + V(-0.4, -1.4, 2.8), energy=90, color=(1.0, 0.88, 0.65), radius=0.2, reach=7)
# troopers: in step, then out of step past the sign
trp = []
for i in range(4):
    x = [-1.2, -0.4, 0.4, 1.2][i]
    tr = char(f"trooper_{i + 1:02d}", D + V(x, -13.6, FLOOR), face=1 if x > 0 else -1)
    tr.walk(0.0, T.at("step", after=1) - 0.2, D + V(x, -13.6 + 1.2 * (T.at("step", after=1) - 0.2), FLOOR), phase=0.0, hz=1.3)
    tr.walk(T.at("step", after=1) - 0.2, T.at("1831") + 0.1, D + V(x + [0.15, -0.1, 0.2, -0.2][i], -8.0, FLOOR), hz=[1.12, 1.42, 1.25, 1.55][i], phase=i * 1.7)
    tr.expr(0.0, "determined"); tr.expr(T.at("stop"), ["happy", "whistle", "smug", "happy"][i])
    tr.hide(T.at("1831") + 0.2)
    tr.show(T.at("When") - 0.15); tr.move(T.at("When") - 0.15, T.at("When") - 0.14, D + V(x, -12.6, FLOOR))
    tr.walk(T.at("When") - 0.14, T.at("There's"), D + V(x * 1.1, -10.7, FLOOR), hz=[1.12, 1.42, 1.25, 1.55][i], phase=i * 1.3)
    tr.hide(T.at("There's") + 0.05)
    tr.show(T.at("because", after=59) - 0.1); tr.move(T.at("because", after=59) - 0.1, T.at("because", after=59) - 0.09, D + V(x, -9.6, FLOOR))
    tr.walk(T.at("because", after=59) - 0.09, T.at("but") + 0.1, D + V(x * 1.05, -7.3, FLOOR), hz=[1.12, 1.42, 1.25, 1.55][i], phase=i * 2.1)
    tr.expr(T.at("because", after=59), ["happy", "smug", "whistle", "happy"][i])
    trp.append(tr)
# the replay on D: men in step push the deck at its own rhythm (white arrows on every footfall)
t_r0, t_r1 = T.at("seventy-four", after=39), T.at("So")
prop_bounce(d_deck, t_r0, t_r1, amp=0.05, hz=2.6, grow=1.8, steps=True)
rep = []
for r, y in enumerate([-3.0, -4.1, -5.2]):
    for c_, x in enumerate([-1.3, -0.45, 0.45, 1.3]):
        m_ = char(names[(r * 4 + c_ + 3) % 12], D + V(x, y - 3.3, FLOOR), face=1 if x > 0 else -1, scale=0.92)
        m_.hide(0.0); m_.show(t_r0 - 0.05); m_.hide(t_r1 + 0.05)
        m_.walk(t_r0 - 0.05, t_r1 + 0.05, D + V(x, y, FLOOR), phase=0.0, hz=1.3)
        m_.bounce(t_r0, t_r1, amp=0.05, hz=2.6, grow=1.8, steps=True)
        m_.expr(t_r0, "determined")
        rep.append(m_)
for k, x in enumerate([-1.3, 1.3]):
    ar = arrow(D + V(x, -4.0, 5.2), length=1.3, color="#ffffff", rot=(0, 90, 0), name="push_arrow")
    tb = math.ceil(t_r0 * 2.6) / 2.6
    ar.scale = (0.001,) * 3; ar.keyframe_insert("scale", frame=1); ar.keyframe_insert("scale", frame=fr(tb - 0.12) - 1)
    while tb < t_r1 - 0.1:
        f0 = fr(tb - 0.12)
        ar.location = D + V(x, -4.0 + 1.2 * (tb - t_r0), 5.6); ar.scale = (1, 1, 1)
        ar.keyframe_insert("location", frame=f0); ar.keyframe_insert("scale", frame=f0)
        ar.location = D + V(x, -4.0 + 1.2 * (tb - t_r0), 4.6)
        ar.keyframe_insert("location", frame=fr(tb)); ar.keyframe_insert("scale", frame=fr(tb))
        ar.scale = (0.001,) * 3; ar.keyframe_insert("scale", frame=fr(tb) + 2)
        tb += 1 / 2.6

# ====================================================================== E: the 2000 footbridge
river_set(E, river_w=30, seed=13)
METAL = M("#c9ced6", "metal", rough=0.3)
e_parts = [box((4.0, 36.0, 0.3), E + V(0, 0, FLOOR - 0.3), M("#8f9aa6", "metal", rough=0.5), bevel=0.02, name="e_deck"),
           box((4.0, 36.0, 0.04), E + V(0, 0, FLOOR - 0.02), M("#b8a078", "planks", scale=0.3), bevel=0, name="e_boards")]
for s in (-1, 1):
    e_parts.append(box((0.08, 36.0, 0.06), E + V(s * 1.95, 0, FLOOR + 1.05), METAL, bevel=0.02, name="e_rail"))
    for y in [i * 1.2 - 17.4 for i in range(30)]:
        e_parts.append(box((0.05, 0.05, 1.05), E + V(s * 1.95, y, FLOOR), METAL, bevel=0.01, name="e_post"))
    for dz in (0.35, 0.65):
        e_parts.append(tube(catenary(E + V(s * 2.15, -18, FLOOR + 1.6), E + V(s * 2.15, 18, FLOOR + 1.6), 1.6 - dz * 0.0 + 0.3, n=30), 0.05, METAL, name="e_cable"))
e_deck = group(e_parts, "e_deck_group", at=E + V(0, 0, FLOOR))
for sy in (-7.5, 7.5):
    cyl(0.6, 1.3, E + V(0, sy, -0.6), M("#d8d2c4", "stone"), seg=16, name="pier")
    for s in (-1, 1):
        tube([E + V(0, sy, 0.7), E + V(s * 2.15, sy, FLOOR - 0.2)], 0.18, METAL, name="pier_arm")
DOME = E + V(-6, 70, BANK)
cyl(9, 7, DOME, M("#e6dcc6", "stone", scale=2), seg=40, name="drum")
for k in range(24):
    a = k / 24 * 6.28
    cyl(0.35, 5, DOME + V(math.cos(a) * 9.4, math.sin(a) * 9.4, 7), M("#f1ead8"), seg=10, name="colonnade")
cyl(9.6, 0.6, DOME + V(0, 0, 12), M("#e6dcc6", "stone"), seg=40, name="drum_top")
ball(8.6, DOME + V(0, 0, 12.6), M("#9fb3b8", "metal", rough=0.5), squash=(1, 1, 1.15), seg=40, name="dome")
cyl(1.4, 4, DOME + V(0, 0, 21.8), M("#f1ead8"), seg=16, name="lantern")
ball(0.8, DOME + V(0, 0, 26.2), M("#e0b64a", "gold"), seg=16, name="dome_ball")
for k in range(9):   # a modern city edge on both banks
    x = -70 + k * 17
    if abs(x + 6) < 14: continue
    hgt = 8 + (k * 7) % 14
    box((12, 10, hgt), E + V(x, 48 + (k % 3) * 4, BANK), M(["#c7c2b8", "#9fb0bf", "#d8cdb9", "#b5a99a"][k % 4], "paint"), bevel=0.1, name="block")
box((40, 18, 14), E + V(8, -52, BANK), M("#8c4a33", "brick", scale=1.2), bevel=0.1, name="power_station")
box((5, 5, 30), E + V(8, -52, BANK + 14), M("#8c4a33", "brick", scale=1.2), bevel=0.1, name="chimney")
yr2 = text3d("2000", E + V(0, 6, 17), size=5.0, mat=M("#ffe9a8", emit=0.9), depth=0.4, name="year2000")
yr2.rotation_euler = (math.radians(90), 0, math.radians(-35))
pop_in(yr2, T.at("2000") - 0.1, 0.4); show_at(yr2, None, T.at("footbridge") + 0.6)
barrier = group([box((4.6, 0.18, 0.22), E + V(0, -18.6, FLOOR + 0.9), M("#d23b2f", "stripes", color2="#ffffff", scale=2.5), bevel=0.03, name="barrier_bar")] +
                [box((0.16, 0.16, 1.1), E + V(s * 2.3, -18.6, FLOOR), M("#eeeeee"), bevel=0.02, name="barrier_post") for s in (-1, 1)] +
                [box((1.6, 0.06, 0.5), E + V(0, -18.72, FLOOR + 1.5), M("#d23b2f"), bevel=0.02, name="closed_board"),
                 text3d("CLOSED", E + V(0, -18.76, FLOOR + 1.5), size=0.32, mat=M("#ffffff", emit=0.3), depth=0.005, name="closed")], "barrier", at=E + V(0, -18.6, FLOOR))
pop_in(barrier, T.at("shut") - 0.2, 0.35)
t_w = T.at("wobble")
prop_bounce(e_deck, t_w - 0.3, T.at("Two", after=57), amp=0.09, hz=1.0, axis=0, grow=1.2)
crowd_names = [f"crowd_{i:02d}" for i in range(1, 19)]  # cast.json "crowd": count 18 -> crowd_01 ... crowd_18
spots = crowd_spots(E + V(0, -6, FLOOR), 30, spread=(1.45, 9.5), seed=5, min_gap=0.85)
people = []
rr = rnd(77)
for i, p in enumerate(spots):
    pp = char(crowd_names[i % 18], p, face=rr.choice([1, -1]), scale=rr.uniform(0.85, 1.0))
    t_a = T.at("Then", after=49)
    pp.walk(t_a, t_w, p + V(0, 1.0 * (t_w - t_a), 0), hz=rr.uniform(0.9, 1.4), phase=rr.uniform(0, 6))
    pp.walk(t_w, T.at("they", after=56), p + V(rr.uniform(-0.2, 0.2), 1.0 * (T.at("they", after=56) - t_a), 0), hz=rr.uniform(0.95, 1.2), phase=rr.uniform(0, 6))
    pp.walk(T.at("they", after=56), T.at("Two", after=57) + 0.1, p + V(0, 1.0 * (T.at("Two", after=57) + 0.1 - t_a), 0), hz=1.0, phase=0.0)
    pp.bounce(t_w - 0.3, T.at("Two", after=57), amp=0.09, hz=1.0, axis=0, grow=1.2)
    pp.expr(t_a, rr.choice(["happy", "neutral", "smug", "happy"])); pp.expr(t_w + 0.15, rr.choice(["shocked", "worried", "neutral"]))
    pp.expr(T.at("without"), rr.choice(["whistle", "happy", "neutral", "smug"]))
    if i < 16:   # the people at the barrier and the punch line (on the south bank)
        bank_p = E + V(-2.2 + (i % 6) * 0.9 + rr.uniform(-0.2, 0.2), -20.6 - (i // 6) * 1.1 - rr.uniform(0, 0.4), FLOOR)
        pp.move(T.at("Two", after=57) + 0.05, T.at("Two", after=57) + 0.06, bank_p)
        pp.expr(T.at("Two", after=57) + 0.1, rr.choice(["sad", "worried", "sad"]))
        pp.march(T.at("but") - 0.05, T.dur + 1, phase=0.0, hz=1.0)
        pp.bounce(T.at("but") - 0.05, T.dur + 1, amp=0.1, hz=1.0, axis=0)
        pp.expr(T.at("but"), rr.choice(["happy", "whistle", "smug", "laugh"]))
    else:
        pp.hide(T.at("Two", after=57) + 0.05)
    people.append(pp)
guard = char("guard", E + V(2.9, -18.3, FLOOR), face=-1)
guard.hide(0.0); guard.show(T.at("Two", after=57)); guard.expr(T.at("Two", after=57), "determined"); guard.gesture(T.at("shut"), T.at("because", after=59), "hips")
gen2 = char("general", E + V(0.5, -18.95, FLOOR), face=-1)
gen2.hide(0.0); gen2.show(T.at("but") - 0.05); gen2.expr(T.at("but"), "angry"); gen2.gesture(T.at("but"), T.dur + 1, "point")
gen2.gag(T.at("thousand", after=62) - 0.1, T.dur + 1, "steam")
guard.hide(T.at("but") - 0.05)

# ====================================================================== the shots (a hard cut at each start)
sh = shot
P = lambda o, x, y, z: o + V(x, y, z)
sh(0.00, T.at("stop") + 0.5, P(D, 0, -12.9, 3.2), target_b=P(D, 0, -11.2, 3.2), yaw=(194, 186), pitch=(3, 5), dist=(6.2, 4.4), lens=(22, 24), fstop=3.2)
sh(T.at("stop") + 0.5, T.at("bridge", after=3), P(D, 0.6, -11.2, 3.0), target_b=P(D, 0.6, -9.6, 3.0), yaw=(58, 72), pitch=(5, 6), dist=(6.2, 5.6), lens=(24, 26), fstop=3.5)
sh(T.at("bridge", after=3), T.at("1831"), P(D, 0, -5, 4.5), yaw=(40, 26), pitch=(13, 9), dist=(23, 19), lens=(24, 24), fstop=8)
sh(T.at("1831"), T.at("You", after=6), P(A, 0, 1, 5.5), yaw=(-40, -28), pitch=(12, 9), dist=(28, 24), lens=(24, 24), fstop=8)
sh(T.at("You", after=6), T.at("across"), P(A, 0, -13.7, 3.3), target_b=P(A, 0, -11.4, 3.3), yaw=(184, 176), pitch=(3, 6), dist=(5.2, 4.2), lens=(22, 24), fstop=3.2)
sh(T.at("across"), T.at("Then", after=10), P(A, 0, 0, 4.8), yaw=(38, 52), pitch=(9, 12), dist=(24, 21), lens=(24, 24), fstop=8)
sh(T.at("Then", after=10), T.at("bouncing"), P(A, -0.6, -6.5, 3.7), target_b=P(A, -0.6, -4.8, 3.7), yaw=(160, 168), pitch=(4, 4), dist=(3.8, 3.1), lens=(28, 30), fstop=2.4)
sh(T.at("bouncing"), T.at("And", after=14), P(A, 0, -7.6, 2.75), target_b=P(A, 0, -4.9, 2.75), yaw=(96, 86), pitch=(2, 3), dist=(5.6, 5.0), lens=(24, 24), fstop=4)
sh(T.at("And", after=14), T.at("Somebody"), P(A, 0, -3.9, 3.5), target_b=P(A, 0, -1.9, 3.5), yaw=(198, 186), pitch=(6, 5), dist=(4.6, 3.8), lens=(26, 26), fstop=2.8)
sh(T.at("Somebody"), T.at("stomped"), P(A, -0.32, -1.6, 3.55), target_b=P(A, -0.32, 1.0, 3.55), yaw=(148, 164), pitch=(4, 3), dist=(3.4, 2.9), lens=(30, 30), fstop=2.2)
sh(T.at("stomped"), T.at("Left", after=20), P(A, 0, 0.7, 3.0), target_b=P(A, 0, 2.9, 3.0), yaw=(158, 202), pitch=(8, 4), dist=(7.2, 5.6), lens=(22, 22), fstop=4)
sh(T.at("Left", after=20), T.at("What"), P(A, -1.15, 4.9, 3.7), yaw=(168, 174), pitch=(5, 4), dist=(3.0, 2.3), lens=(30, 30), fstop=2.0, shake=0.015)
sh(T.at("What"), T.at("single"), P(A, 2.1, 10.6, 8.7), target_b=P(A, 2.1, 15.6, 3.2), yaw=(112, 100), pitch=(5, 8), dist=(8.5, 4.6), lens=(28, 32), fstop=4)
sh(T.at("single"), T.at("And", after=25), P(A, 2.0, 16.1, 2.85), yaw=(-28, -12), pitch=(8, 4), dist=(1.7, 1.25), lens=(35, 38), fstop=2.0)
sh(T.at("And", after=25), T.at("Then", after=27), P(A, 2.1, 15.6, 3.3), yaw=(38, 54), pitch=(12, 10), dist=(2.7, 2.1), lens=(30, 30), fstop=2.4, shake=0.01)
sh(T.at("Then", after=27), T.at("An"), P(A, 2.0, 15.9, 3.1), yaw=(-22, -32), pitch=(6, 9), dist=(3.3, 3.9), lens=(28, 28), fstop=2.8, shake=0.03)
sh(T.at("An"), T.at("bridge", after=31), P(A, 1.5, 4.5, 5.0), yaw=(58, 68), pitch=(8, 10), dist=(19, 17), lens=(24, 24), fstop=8)
sh(T.at("bridge", after=31), T.at("throwing"), P(A, 0.8, 2.0, 2.6), yaw=(100, 110), pitch=(6, 4), dist=(13.5, 12), lens=(24, 24), fstop=6, shake=0.01)
sh(T.at("throwing"), T.at("Luckily"), P(A, 2.6, 3.6, 1.4), yaw=(100, 112), pitch=(10, 13), dist=(9.0, 8.0), lens=(24, 24), fstop=5.6)
sh(T.at("Luckily"), T.at("Every", after=37), P(A, 3.0, 3.8, 0.9), yaw=(96, 106), pitch=(6, 7), dist=(7.2, 6.4), lens=(24, 24), fstop=4)
sh(T.at("Every", after=37), T.at("seventy-four", after=39), P(B, 0, -0.5, 1.4), yaw=(150, 138), pitch=(8, 11), dist=(6.4, 5.4), lens=(26, 26), fstop=4)
sh(T.at("seventy-four", after=39), T.at("So"), P(D, 0, -4.6, 3.3), target_b=P(D, 0, -2.4, 3.3), yaw=(122, 102), pitch=(14, 10), dist=(9.5, 8.2), lens=(24, 24), fstop=5.6)
sh(T.at("So"), T.at("When"), P(C, 0.12, 0.5, 1.45), yaw=(-14, 4), pitch=(8, 6), dist=(4.3, 3.5), lens=(28, 28), look="indoor", fstop=2.8)
sh(T.at("When"), T.at("There's"), P(D, 0.4, -11.4, 3.1), target_b=P(D, 0.4, -10.4, 3.1), yaw=(32, 48), pitch=(5, 5), dist=(6.2, 5.8), lens=(26, 26), fstop=3.5)
sh(T.at("There's"), T.at("Bridge", after=46), P(D, 0, 0, 6.0), yaw=(-50, -36), pitch=(8, 6), dist=(31, 27), lens=(24, 24), look="night", fstop=8)
sh(T.at("Bridge", after=46), T.at("Then", after=49), P(D, 2.75, -11.6, 3.4), yaw=(-8, 4), pitch=(2, 2), dist=(6.4, 5.5), lens=(30, 30), look="night", fstop=2.8)
sh(T.at("Then", after=49), T.at("footbridge"), P(E, 0, 0, 5.5), yaw=(-42, -30), pitch=(9, 7), dist=(42, 35), lens=(24, 24), fstop=8)
sh(T.at("footbridge"), T.at("Ninety", after=53), P(E, 0, -1.5, 3.9), yaw=(70, 80), pitch=(5, 5), dist=(12.5, 11), lens=(24, 24), fstop=5.6)
sh(T.at("Ninety", after=53), T.at("without"), P(E, 0, 1.5, 3.2), yaw=(20, 34), pitch=(34, 29), dist=(23, 20), lens=(26, 26), fstop=8)
sh(T.at("without"), T.at("Two", after=57), P(E, 0, 4.0, 3.9), target_b=P(E, 0, 5.8, 3.9), yaw=(168, 176), pitch=(4, 4), dist=(5.2, 4.3), lens=(24, 24), fstop=3.2)
sh(T.at("Two", after=57), T.at("because", after=59), P(E, 0, -19.6, 3.2), yaw=(-14, 0), pitch=(7, 6), dist=(8.4, 6.8), lens=(24, 24), fstop=4)
sh(T.at("because", after=59), T.at("but"), P(D, 0, -8.6, 3.2), target_b=P(D, 0, -7.6, 3.2), yaw=(-8, 8), pitch=(7, 7), dist=(6.6, 6.0), lens=(26, 26), fstop=3.5)
sh(T.at("but"), T.dur + 0.1, P(E, 0.5, -19.5, 3.0), yaw=(98, 86), pitch=(5, 5), dist=(8.4, 6.8), lens=(24, 24), fstop=3.5)
