# scamkit API

All frames are ints. `f = lambda t: int(round(t * 24)) + 1` turns seconds into frames.

**Character space** (used by poses): +x is the character's LEFT, -y is their FRONT, +z is up. Facing 0° means facing -y. Facing 90° means facing +x.

## Scene
| call | does |
|---|---|
| `new_scene(fps=24, res=(1080,1920))` | empty scene, vertical frame |
| `stage(sky_top, sky_horizon, floor, grid, cell=2.0, sun=3.2)` | gradient sky world, glossy teal grid floor, warm sun |
| `landmark("eiffel" \| "clocktower" \| "arch" \| "obelisk", at=(x, y), height=None, rot=0)` | distant landmark; keep it 35–50 m behind the actors |
| `look_dev(engine="CYCLES", samples=24, motion_blur=True)` | AgX, denoise, motion blur |

## People
`p = person("Male_Adult_14", "scammer", at=(x, y), face=deg, shirt_text="ZeckFelms", shirt_color="#7B7FE8")`
- Imports a Rocketbox avatar (the `_facial` FBX with 170 face shapes) and fixes its textures, hair alpha and skin.
- Puts it at (x, y), arms down, and prints `shirt_text` on the chest so it moves with the body.
- `face_each_other(a, b, offset=15)` turns two people to face each other. A positive offset opens them toward the camera.

Points (world `Vector`s, evaluated at a frame):
- `p.head(f)`, `p.eyes(f)`, `p.chest(f)`, `p.hand("R", f)`
- `p.bone_pos("Bip01 L Forearm", f)`
- `p.front()`, `p.feet()`

Animation:
| call | does |
|---|---|
| `p.pose(f, name, side="both"\|"L"\|"R", amount=1.0, twist=None)` | key an arm pose. Names: `down relaxed offer give stop wave point shrug explain demand hip chest up hold shoulder`. `amount<1` blends toward `down` |
| `p.grip(f, side, amount=0.8)` | curl the fingers (0 open … 1 fist) |
| `p.look(f, point)` | turn spine, neck and head toward a point (clamped to 75°) |
| `p.turn(f, deg)` / `p.move(f, (x, y))` | key body facing / position (key the start too) |
| `p.reach(side, point_or_obj, f_in, f_out, ramp=6)` | IK the hand onto a target. `p.ik_move(side, f, point)` moves it while it's held |
| `p.face(f, "neutral"\|"smile"\|"grin"\|"smug"\|"shock"\|"worried"\|"angry", amount)` | key an expression |
| `p.talk(f0, f1, energy=0.8)` | lip flap with visemes + jaw |
| `p.blink(f0, f1)` / `p.breathe(f0, f1)` | life: blinks and a small idle sway, always add these |

Raw bones (Bip01 rig) for anything custom:
- body: `Bip01 Pelvis`, `Spine`, `Spine1`, `Spine2`, `Neck`, `Head`
- arms: `L/R Clavicle`, `UpperArm`, `Forearm`, `Hand`, `Finger0-4` (each finger has segments 1 and 2)
- legs: `L/R Thigh`, `Calf`, `Foot`
- face shape keys: `AA_VI_*` visemes and `AK_*` ARKit shapes (`AK_25_JawOpen`, `AK_44_MouthSmileLeft`, …)

## Props
- `bracelet(color, radius, loose=False)`: braided thread loop. `loose=True` is the hand-held version.
- `cash(n)`, `phone(screen)`, `clipboard(text)`
- `launcher()`: the cartoon punchline tube. Its barrel points along -y.
- `attach(obj, person, bone, frame, at="mid" | "head" | "tail" | 0..1, offset, rot)`: glue a prop to a bone so it follows the animation. The prop's Z runs along the bone.
- `bone_frame(person, bone, frame, at)`: world matrix of a bone, for placing things.
- `show(obj, frame, visible)`: pop a prop in or out. To hand a prop from one person to another, use two copies and swap them with `show`.

## Cameras
`shot(name, f0, f1, pos, look, lens=35, push=0.0, drift=(0,0,0), dof=None, fstop=2.8, look_end=None)`
- One camera per shot. It eases from `pos` toward `look` by `push`.
- `dof=True` focuses on the look point.
- Name shots `s01_…`, `s02_…` in order. `render_shots.py` and `cut_list()` read them.

Recipes, each returning `(pos, look)`:
- `wide(a, b, dist=3.6, height=1.25, angle=0)`: both people; `angle` swings around them
- `ots(over, at, frame, back=0.55, side=0.32)`: over `over`'s shoulder onto `at`'s face
- `close(p, "head" | "chest" | "hand_R" | "hand_L", frame, dist, angle, up)`
- `insert(point_or_obj, from_dir=(0.3, -1, 0.5), dist=0.45)`: macro on a prop

`check_cams([people])` lists any camera that starts or ends inside a body. It must be empty.

## Rendering
`blender -b scene.blend -P blender/render_shots.py -- --out shots --percent 50 --samples 16 [--only s03,s04] [--engine EEVEE]`
