# scene_v3b.py: round v3b (2026-12-07), the art route. The dressing of the two proof stills with drawn cut-outs from
# kit/art_v3b/: 4.00 s (the town hall tower, shot 2, camera c2) and 52.60 s (the captain's coat, shot 28, camera c28).
# scene.py (next to this file) runs it in its own namespace at its end, only when the render has --v3b.
# The kit already swaps walls, ground, roofs, windows, doors, trees, lanterns, lamp posts, benches, barrels, crates,
# carts, pigeons, banners, the coat and the drum for painted art (use_art() in scene.py). This file adds what is
# specific to the two shots: it hides a few code-built parts the drawings replace and places extra cut-outs.
# V3B_STAGE: "all" (a normal render), "pre" (only what must exist before the bake), "cards" (the tuner re-runs this part).
T1, T5 = 4.0, 52.6


def studio_chars():
    import studio as _st
    return list(_st._CHARS)


def studio_art_dir():
    import studio as _st
    return _st.ART_DIR


def v3b_hide(prefixes, center, radius):
    """hide code-built objects whose name starts with one of `prefixes` within `radius` metres of `center`"""
    bpy.context.view_layer.update()
    c = V(center); n = 0
    for ob in bpy.data.objects:
        if not ob.name.startswith(tuple(prefixes)): continue
        p = ob.matrix_world.translation
        if (V((p.x, p.y, 0)) - V((c.x, c.y, 0))).length > radius: continue
        for o in [ob] + list(ob.children_recursive):
            if o.animation_data: o.animation_data_clear()
            o.hide_render = True; n += 1
    return n


def v3b_ground(cam, t, sx, sy, z=Z):
    """the point of the ground (height z) that shows at screen position (sx, sy) (0..1, y down) at time t.
    v3c: through the kit's Cam.ground(), which knows the lens shift of the upright camera"""
    return cam.ground(t, sx, sy, z)


def v3b_screen(cam, t, p):
    """(sx, sy, metres in front of the lens) of a world point at time t"""
    return cam.screen(p, t)


def hide_during(ob, cam):
    """a set prop that is in the way of one shot: hidden while that shot is on screen, there the rest of the time"""
    for o in [ob] + list(ob.children_recursive):
        if o.animation_data: o.animation_data_clear()
        o.hide_render = False; o.keyframe_insert("hide_render", frame=1)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=fr(cam.t0 - PAD))
        o.hide_render = False; o.keyframe_insert("hide_render", frame=fr(cam.t1 + PAD))
        _constant(o)


def v3b_report(tag, cam, t, pts):
    pos, R, lens, shy = cam.view(t)
    print(f"[v3b] {tag}: camera at {tuple(round(v, 2) for v in pos)} lens {lens:.1f} shift {shy:.3f}")
    for nm, p in pts:
        sx, sy, dz = v3b_screen(cam, t, p)
        print(f"[v3b]   {nm:<26} screen ({sx:5.2f}, {sy:5.2f}) depth {dz:6.1f}")
    for c_ in studio_chars():          # v3c: every figure the shot can see (feet and head)
        if not c_._visible(t): continue
        p_ = c_._pos(t)[0]
        sx, sy, dz = v3b_screen(cam, t, p_)
        if -0.3 < sx < 1.3 and -0.3 < sy < 1.6 and 0 < dz < 80:
            hx_, hy_, _ = v3b_screen(cam, t, p_ + V(0, 0, 1.45 * c_.k))
            print(f"[v3b]   char {c_.name:<20} feet ({sx:5.2f}, {sy:5.2f}) head ({hx_:5.2f}, {hy_:5.2f}) depth {dz:6.1f} at {tuple(round(v, 2) for v in p_)}")


if V3B_STAGE in ("all", "pre"):
    # v3c: the sentry by the right gate post showed as a sliver of a face between the first soldier and the coat (shot 28)
    for c_ in studio_chars():
        if c_.name.startswith("grenadier_") and (c_.pos0 - (KB + V(4.0, 4.35, 0.14))).length < 0.4:
            c_.hide(c28.t0 - PAD); c_.show(c28.t1 + PAD)


if V3B_STAGE in ("all", "cards"):
    FLORA = ("tuft_a", "weed", "tuft_flowers", "tuft_daisies")
    # ------------------------------------------------------------------ TH: the town hall square (still 1, 4.00 s)
    v3b_hide(("arch",), TH + V(0, 2, 0), 17)                                # the white triangles over windows and doors: the drawn windows have their own
    v3b_hide(("stall",), TH + V(-9.2, 0.7, 0), 1.5)
    v3b_hide(("flower_box",), TH + V(0, 1.8, 0), 14)
    v3b_hide(("birds",), TH, 3)
    v3b_hide(("clock_rim", "clock_face", "tick", "clock_pin"), TH + V(-4, TF, 0), 3)
    put = lambda name, x, y, z=Z, **kw: art_card(name, TH + V(x, y, z), **kw)
    art_card("tower_clock", CLOCK + V(0, 0, -1.87), w=3.74, shadow=False, out=0.02)            # the kit's two hands turn in front of it
    put("stone_shield", -4.0, TF, 8.05, h=2.0, shadow=False, out=0.05)
    put("market_stall", -9.3, 0.95, h=3.0)
    put("shop_sign", -7.75, 1.98, 4.25, h=1.25, shadow=False, out=0.05)
    for x_ in (-11.9, 2.8, 5.2, 10.0, 12.2):          # v3c: the one at 0.4 was cut by the right frame edge of the tower still
        put("window_box", x_, 2.0, 0.92, w=1.35, shadow=False, out=0.2)
    for (x_, h_, fl_) in ((1.6, 3.3, False), (6.4, 2.7, True), (11.1, 3.5, False)):
        put("ivy", x_, 2.0, 0.45, h=h_, shadow=False, out=0.04, flip=fl_)
    put("ivy", -6.35, TF, 0.5, h=3.3, shadow=False, out=0.05, flip=True)
    # things standing about (turned to the camera)
    for (nm_, x_, y_, z_, h_, fl_) in (("sack", -7.8, 0.75, Z, 0.62, False), ("sack", -6.85, 0.3, Z, 0.5, True),
                                       ("flower_pot", -5.55, -0.95, 0.25, 0.72, False), ("flower_pot", -2.45, -0.95, 0.25, 0.72, True),
                                       ("cat", -2.95, -0.5, 0.5, 0.5, True), ("bucket", -0.75, 0.3, Z, 0.42, False),
                                       ("sack", -0.15, 1.05, Z, 0.6, True), ("hay_bales", 3.1, 1.0, Z, 1.0, False),
                                       ("wheelbarrow", -11.7, 0.1, Z, 0.95, False), ("hen", -10.5, -0.7, Z, 0.4, False),
                                       ("goose", -12.4, -1.0, Z, 0.62, True), ("well", 5.4, -1.9, Z, 2.7, False),
                                       ("dog", 2.7, -3.5, Z, 0.6, True), ("hand_cart", 3.4, 0.2, Z, 1.7, False)):          # v3c: the cart stood half out of the frame
        ob_ = put(nm_, x_, y_, z_, h=h_, billboard=True, flip=fl_)
        if nm_ == "well" and ob_ is not None:        # gate 3: in the statue shot the well's red roof sat behind the statue's feet like a stray piece
            for o_ in [ob_] + list(ob_.children_recursive):
                o_.hide_render = False; o_.keyframe_insert("hide_render", frame=1)
                o_.hide_render = True; o_.keyframe_insert("hide_render", frame=fr(c31.t0))
                o_.hide_render = False; o_.keyframe_insert("hide_render", frame=fr(c31.t1))
                _constant(o_)
    for (x_, y_, s_) in ((-5.3, -5.2, 1.0), (-4.75, -5.65, 0.9), (-6.2, -4.6, 1.0), (-3.3, -6.4, 1.05)):
        pigeon(TH + V(x_, y_, Z), rot=(0 if x_ > -5 else 180), scale=s_)
    art_scatter(FLORA, TH + V(-10.2, 1.62, Z), size=(5.6, 0.14), n=6, h=(0.2, 0.38), seed=31)
    art_scatter(FLORA, TH + V(6.6, 1.62, Z), size=(12.0, 0.14), n=11, h=(0.2, 0.38), seed=32)
    art_scatter(FLORA, TH + V(-7.02, 0.7, Z), size=(0.12, 1.5), n=3, h=(0.2, 0.34), seed=33)
    art_scatter(FLORA, TH + V(-0.98, 0.7, Z), size=(0.12, 1.5), n=3, h=(0.2, 0.34), seed=34)
    for k_, (x_, y_, z_) in enumerate(((-12.5, 1.0, 22.5), (-10.9, 1.6, 24.4), (-10.4, 0.6, 21.6), (-8.6, 1.4, 23.3), (-13.9, 2.2, 25.0), (-8.0, 0.4, 20.9))):
        put(("bird_fly_a", "bird_fly_b", "bird_fly_c", "bird_fly_d")[k_ % 4], x_, y_, z_, h=(0.8, 0.5, 0.62, 0.48)[k_ % 4],
            billboard=True, shadow=False, flip=(k_ % 3 == 0))
    G1 = lambda sx, sy: v3b_ground(c2, T1, sx, sy)
    # v3c: the blank signpost is gone (it also hid the heads of the marching soldiers); a dog and pigeons fill the paving in front
    for (nm_, sx_, sy_, h_, fl_) in (("dog", 0.52, 0.86, 0.55, True), ("pigeon_walk", 0.16, 0.90, 0.2, False), ("pigeon_peck", 0.30, 0.95, 0.17, True),
                                     ("pigeon_look", 0.70, 0.90, 0.2, True), ("pigeon_peck", 0.90, 0.945, 0.16, False)):       # pass 3: the dog a step nearer (its head sat under the caption)
        hide_outside(art_card(nm_, G1(sx_, sy_), h=h_, billboard=True, flip=fl_), c2)
    v3b_report("still 1", c2, T1, [("tower door", TH + V(-4, TF, 0.5)), ("stall", TH + V(-9.3, 0.95, Z)), ("hall left end", TH + V(-13, 2, 0)),
                                    ("hall right end", TH + V(13, 2, 0)), ("well", TH + V(5.4, -1.9, Z)), ("planter tree -19,-6", TH + V(-19, -6, 0.5)),
                                    ("front onlooker a", TH + V(-6.45, -9.9, Z)), ("front onlooker b", TH + V(-7.95, -9.6, Z)), ("clock", CLOCK)])

    # ------------------------------------------------------------------ KB: the barracks street (still 5, 52.60 s)
    v3b_hide(("sentry_box", "sentry_roof"), KB + V(0, 5.2, 0), 6)
    for sx_ in (-1, 1):
        art_card("sentry_box", KB + V(sx_ * 4.0, 5.2, 0.14), h=3.0, billboard=True, depth=1.0)
    v3b_hide(("clock_rim", "clock_face", "tick"), KB + V(0, 12.93, 0), 3)
    art_card("tower_clock", KB + V(0, 12.93, 16.3 - 1.8), w=3.6, shadow=False, out=0.02)
    _a5 = math.radians(152)
    v3b_hide(("skyline_hill_town",), KB + V(math.cos(_a5) * 120, math.sin(_a5) * 120, 0), 8)
    art_backdrop("far_town", KB, yaw=152, dist=150, width=230, z=-4)
    G5 = lambda sx, sy: v3b_ground(c28, T5, sx, sy)
    for (nm_, sx_, sy_, h_, fl_) in (("dog", 0.455, 0.845, 0.5, False), ("pigeon_walk", 0.80, 0.93, 0.2, True)):       # v3c: no bucket half behind the coat; pass 3: one pigeon (three stood like the tower still's)
        hide_outside(art_card(nm_, G5(sx_, sy_), h=h_, billboard=True, flip=fl_), c28)
    for ob_ in bpy.data.objects:        # pass 3: the drum stood against the left frame edge and looked oversized next to the soldiers
        if ob_.name.startswith("art_drum_root") and (ob_.location - (KB + V(8.9, -3.12, Z))).length < 0.6:
            ob_.location = G5(0.21, 0.80); ob_.scale = (0.82, 0.82, 0.82)
    pts5_ = [("coat", CS), ("drum", KB + V(8.9, -3.12, Z)), ("soldier 0", KB + V(8.6, -1.75, Z)), ("soldier 7", KB + V(8.6 - 5.6, -1.75, Z)),
             ("gate pillar L", KB + V(-2.6, 6.4, 0)), ("gate pillar R", KB + V(2.6, 6.4, 0)), ("sentry L", KB + V(-4, 5.2, 0)), ("sentry R", KB + V(4, 5.2, 0)),
             ("tower foot", KB + V(0, 13, 0)), ("tower clock", KB + V(0, 12.93, 16.3))]
    for ob_ in bpy.data.objects:        # v3c: the stone balls on the gate pillars stood between the soldiers' hats and the coat; the barrel was cut by the left edge
        if ob_.name.startswith("sidewalk") and abs(ob_.matrix_world.translation.y - (KB.y - 4.6)) < 0.5 and abs(ob_.matrix_world.translation.x - KB.x) < 60:
            # the camera stands over the near pavement: its pale edge was a grey wedge in the bottom left corner; it is paved like the street now
            # (pass 3: the yard's own material turned out to be plain sand, which was the smooth grey wedge the critics still saw)
            yd_ = next((o for o in bpy.data.objects if o.name.startswith("road") and (o.location - KB).length < 1.0 and o.data.materials), None)
            if yd_ is not None and yd_.data.materials and ob_.data.materials: ob_.data.materials[0] = yd_.data.materials[0]
        if ob_.name.startswith("pillar_ball") and (ob_.matrix_world.translation - KB).length < 12: hide_during(ob_, c28)
        if ob_.name.startswith("art_barrel_root") and (ob_.location - (KB + V(-1.8, -1.1, 0))).length < 1.0: hide_during(ob_, c28)
    for ob_ in bpy.data.objects:        # the yard tree at (4.2, -4.6): its drawn crown pokes into the left edge of the coat shot
        if ob_.name.startswith("art_town_tree_root") and (ob_.location - (KB + V(4.2, -4.6, 0.14))).length < 0.5: hide_during(ob_, c28)
    for ob_ in bpy.data.objects:
        if ob_.name.startswith(("art_town_tree_root", "art_lamp_post_root", "art_bench_root", "art_barrel_root", "art_crate_apples_root")) and (ob_.location - KB).length < 60:
            pts5_.append((ob_.name[4:-5] + f" {ob_.location.x - KB.x:.1f},{ob_.location.y - KB.y:.1f}", ob_.location))
    v3b_report("still 5", c28, T5, pts5_)

    # ================================================================== v3c stage 3: the other sets
    # Kit builders swap to drawn cut-outs by themselves in art round 2 (kit/studio.py _art2_swap: bookcase, shelf, portrait,
    # sconce, chandelier, fireplace, window with drapes, column, throne, cash box, fir tree, bush, fence, monument, floors,
    # tufts). What the story builds from boxes itself is swapped here: hide the boxes, stand a drawing in their place.
    def swap3(name, at, hide=(), near=None, radius=1.5, **kw):
        c_ = art_card(name, at, **kw)
        if c_ is not None and hide: v3b_hide(tuple(hide), near if near is not None else at, radius)
        return c_
    # OF: the grandfather clock on the back wall
    swap3("grandfather_clock", CLK, hide=("clock_case", "clock_hand", "pendulum"), radius=1.0, h=2.62, rot=0, shadow=False, out=0.26)
    # RG: six targets, sandbags by the firing line, a far tree line behind the berm
    for k_ in range(6):
        swap3("target", RG + V(-6.25 + k_ * 2.5, 15.9, 0), h=2.5, rot=0, shadow=False)
    if os.path.exists(os.path.join(studio_art_dir(), "target.png")): v3b_hide(("target", "ring"), RG + V(0, 16, 0), 9)
    for (x_, y_, fl_) in ((-9.6, 2.9, False), (9.2, 3.1, True)):
        swap3("sandbags", RG + V(x_, y_, 0.05), w=2.3, billboard=True, flip=fl_, depth=0.6)
    art_backdrop("far_trees", RG, yaw=90, dist=64, width=200, z=-1.5)
    # FR: the photographer's painted backdrop and his camera, a far fairground behind
    swap3("photo_backdrop", FR + V(0, 3.3, 0.5), hide=("backdrop", "painted_hill", "stage_curtain", "painted_cloud", "painted_sun"), near=FR + V(0, 3.55, 0),
          radius=3.0, w=4.6, rot=0, shadow=False)        # 4.6 wide: its top stays under the MEET THE CAPTAIN banner (5.3 hid the words)
    # FR: things on the fairground in front of the stage (the ground was bare), put by where they show in the wide view at 55.9 s
    GF = lambda sx, sy: v3b_ground(c30, 55.9, sx, sy, z=0.05)
    for (nm_, sx_, sy_, kw_) in (("hay_bales", 0.88, 0.52, dict(w=1.4)), ("bench", 0.15, 0.56, dict(w=1.5)), ("crate_apples", 0.84, 0.80, dict(w=0.75)),
                                 ("goose", 0.60, 0.72, dict(h=0.55)), ("hen", 0.33, 0.67, dict(h=0.36)), ("hen", 0.72, 0.61, dict(h=0.34, flip=True)),
                                 ("pigeon_peck", 0.45, 0.83, dict(h=0.17)), ("barrel", 0.10, 0.82, dict(h=0.95))):
        hide_outside(art_card(nm_, GF(sx_, sy_), billboard=True, depth=0.5, **kw_), c30)
    swap3("camera_tripod", CAMP, hide=("photo_camera",), radius=0.6, h=1.75, billboard=True, depth=0.5)
    art_backdrop("far_fair", FR, yaw=90, dist=75, width=170, z=-1.0)
    # BS: barred windows on the prison wall
    for x_ in (-20.0, -16.5, -13.0, -0.6, 2.6):
        swap3("barred_window", BS + V(x_, 5.97, 2.7), h=1.25, rot=0, shadow=False)
    # BS: a poster pillar on the pavement near the prison and one down the street, a stack of papers by the newsboy
    swap3("poster_pillar", BS + V(4.6, 4.75, 0.14), h=3.3, billboard=True, depth=1.0)
    swap3("poster_pillar", BS + V(31.5, 4.7, 0.14), h=3.3, billboard=True, depth=1.0, flip=True)
    swap3("newspaper_stack", BS + V(27.7, 1.2, 0.14), h=0.55, billboard=True, depth=0.4)
