"""Demo: 'The tourist bracelet scam', 10 shots, ~16 s at 24 fps.
blender -b -P example/build_bracelet.py -- --save /tmp/bracelet.blend      (or run it through the MCP)"""
import sys, os, math
try:
    K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError:  # run through the MCP: set K yourself
    K = os.path.expanduser("~/.claude/skills/street-scam")
sys.path.insert(0, os.path.join(K, "blender"))
import bpy, importlib, scamkit as sk
sk = importlib.reload(sk)
from mathutils import Vector

FPS = 24
f = lambda t: int(round(t * FPS)) + 1           # seconds -> frame

sk.new_scene(fps=FPS)
sk.stage()
sk.landmark("eiffel", at=(5.5, 42))

her = sk.person("Female_Adult_05", "tourist", at=(-0.4, 0.0), face=90)
guy = sk.person("Male_Adult_14", "scammer", at=(1.9, 0.6), face=-110, shirt_text="ZeckFelms")


# ── blocking ──
guy.move(1, (1.9, 0.6)); guy.move(f(1.4), (1.9, 0.6)); guy.move(f(3.0), (0.42, 0.0))
guy.turn(1, -110); guy.turn(f(3.0), -90)
for p in (guy, her):
    p.blink(1, f(16)); p.breathe(1, f(16))

# bracelet in his right hand (loose loop), later knotted on her left wrist
loose = sk.bracelet("bracelet_hand", loose=True)
tied = sk.bracelet("bracelet_wrist")
guy.pose(1, "relaxed", side="R"); guy.grip(1, "R", 0.35)
sk.attach(loose, guy, "Bip01 R Hand", frame=1, at=0.75, offset=(0, -0.02, 0), rot=(90, 0, 0))

# 1-2  approach, smiling
guy.face(1, "smile"); her.face(1, "neutral")
her.look(1, Vector((0, -3, 1.6)))                  # looking at the sights
her.look(f(1.8), guy.head(f(2.6)))
guy.look(f(1.0), her.head(f(1.0)))
# 3  offer
guy.pose(f(3.0), "relaxed", side="R"); guy.pose(f(3.4), "offer", side="R"); guy.pose(f(3.6), "explain", side="L", amount=0.6)
guy.talk(f(3.0), f(4.6))
guy.look(f(3.2), her.head(f(3.2)))
# 5  her reaction
her.face(f(5.4), "worried"); her.look(f(5.6), loose.matrix_world.translation)
# 6  he grabs her wrist and ties it
her.pose(f(6.6), "down", side="L"); her.pose(f(7.0), "give", side="L", amount=0.85); her.pose(f(10.0), "give", side="L", amount=0.85)
w = sk.bone_frame(her, "Bip01 L Forearm", f(7.2), at="tail").translation
guy.reach("R", w + Vector((0.02, -0.05, 0.03)), f(7.2), f(9.6), ramp=5)
guy.reach("L", w + Vector((0.0, 0.05, -0.02)), f(7.3), f(9.6), ramp=5)
guy.ik_move("R", f(8.0), w + Vector((0.0, -0.03, 0.05))); guy.ik_move("R", f(8.6), w + Vector((0.03, -0.06, 0.02)))
guy.face(f(6.8), "smug")
sk.show(loose, f(7.6), False)
sk.attach(tied, her, "Bip01 L Forearm", frame=f(7.6), at=0.92)
sk.show(tied, f(7.6), True)
her.face(f(8.0), "shock")
# 8  demands cash
guy.pose(f(10.0), "demand", side="R"); guy.pose(f(10.0), "down", side="L"); guy.face(f(10.0), "angry")
her.pose(f(10.5), "down", side="L")
guy.talk(f(10.1), f(13.0), energy=1.0)
guy.pose(f(11.6), "explain", side="both"); guy.pose(f(12.4), "demand", side="both")
her.pose(f(12.0), "stop", side="both", amount=0.8)
# 10  the punchline
tube = sk.launcher()
her.pose(f(13.4), "hold", side="both")
S = bpy.context.scene; S.frame_set(f(13.6))
sh = her.bone_pos("Bip01 R UpperArm") + Vector((0.05, 0, 0.12))
tube.location = sh; tube.rotation_euler = (0, 0, math.radians(90))   # barrel (-y) toward +x (him)
sk.show(tube, f(13.4), True)
her.face(f(13.4), "smug"); guy.face(f(13.6), "shock"); guy.pose(f(13.8), "stop", side="both")

# ── cameras ──
sk.shot("s01_wide", 1, f(1.6), *sk.close(guy, "chest", frame=1, dist=2.6, angle=-20, up=0.05), lens=36, push=0.1)
sk.shot("s02_ots", f(1.6), f(3.0), lambda fr: sk.ots(her, guy, frame=f(2.8), back=0.6, side=0.3)[0], guy.head(f(2.8)), lens=35, push=0.1, dof=True, fstop=2.8)
sk.shot("s03_offer", f(3.0), f(4.6), *sk.close(guy, "chest", frame=f(3.8), dist=1.3, angle=-25, up=0.1), lens=35, push=0.12, dof=True)
sk.shot("s04_insert", f(4.6), f(5.6), *sk.insert(loose.matrix_world.translation.copy() if not bpy.context.scene.frame_set(f(5.0)) else None, from_dir=(-0.5, -1, 0.5), dist=0.6), lens=50, push=0.15, dof=True, fstop=2.0)
sk.shot("s05_react", f(5.6), f(6.8), *sk.close(her, "head", frame=f(6.0), dist=0.85, angle=25), lens=50, push=0.1, dof=True, fstop=2.0)
sk.shot("s06_tie", f(6.8), f(8.6), *sk.wide(guy, her, dist=1.9, angle=-20, height=1.25), lens=35, push=0.15, dof=True, fstop=4)
sk.shot("s07_knot", f(8.6), f(10.0), *sk.insert(tied.matrix_world.translation.copy() if not bpy.context.scene.frame_set(f(9.2)) else None, from_dir=(-0.3, -1, 0.45), dist=0.5), lens=50, push=0.15, dof=True, fstop=2.0)
sk.shot("s08_demand", f(10.0), f(11.8), *sk.ots(her, guy, frame=f(10.8), back=0.55, side=0.3), lens=35, push=0.1, dof=True)
sk.shot("s09_loud", f(11.8), f(13.2), *sk.close(guy, "head", frame=f(12.4), dist=0.9, angle=-20), lens=45, push=0.15, dof=True, fstop=2.4)
sk.shot("s10_punch", f(13.2), f(16.0), *sk.wide(guy, her, dist=3.0, angle=-30, height=1.3), lens=30, push=0.12)
S.frame_end = f(16.0)

sk.look_dev(samples=16)
print("cams inside people:", sk.check_cams([guy, her]))
if "--save" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--save") + 1])
