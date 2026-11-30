# CP05-02 Build the humanoid deformation skeleton + leg IK controls.
# Opens the CP05 SOURCECOPY, adds an armature, saves a NEW versioned file (refuses overwrite).
# Usage: blender <SOURCECOPY.blend> --background --python cp05_02_build_armature.py -- <out.blend>
import bpy, sys, os, math
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
if os.path.exists(out):
    raise SystemExit(f"REFUSING TO OVERWRITE {out}")

# Joint positions measured from the actual mesh (see Logs/CP05-02_landmarks.log).
# Character faces -Y, character-left is +X, soles at Z=0, height 1.30 m.
CENTER = [
    # name, head, tail, parent, connect
    ("Root",  (0, 0, 0),     (0, -0.12, 0),  None,    False),
    ("Hips",  (0, 0, 0.45),  (0, 0, 0.54),   "Root",  False),
    ("Spine", (0, 0, 0.54),  (0, 0, 0.63),   "Hips",  True),
    ("Chest", (0, 0, 0.63),  (0, 0, 0.74),   "Spine", True),
    ("Neck",  (0, 0, 0.74),  (0, 0, 0.82),   "Chest", True),
    ("Head",  (0, 0, 0.82),  (0, 0, 1.10),   "Neck",  True),
]
SIDE = [  # left side; right side is mirrored in X
    ("Shoulder", (0.03, 0, 0.715),        (0.12, 0, 0.705),          "Chest",     False),
    ("UpperArm", (0.12, 0, 0.705),        (0.255, 0.008, 0.615),     "Shoulder",  True),
    ("LowerArm", (0.255, 0.008, 0.615),   (0.39, -0.02, 0.53),       "UpperArm",  True),
    ("Hand",     (0.39, -0.02, 0.53),     (0.44, -0.022, 0.425),     "LowerArm",  True),
    ("UpperLeg", (0.09, 0, 0.42),         (0.10, -0.012, 0.265),     "Hips",      False),
    ("LowerLeg", (0.10, -0.012, 0.265),   (0.102, 0.0, 0.10),        "UpperLeg",  True),
    ("Foot",     (0.102, 0.0, 0.10),      (0.102, -0.10, 0.03),      "LowerLeg",  True),
    ("Toes",     (0.102, -0.10, 0.03),    (0.102, -0.17, 0.03),      "Foot",      True),
]
CTRL = [  # non-deforming controls (left; mirrored)
    ("IK_Foot",   (0.102, 0.0, 0.10),  (0.102, -0.10, 0.03),  "Root"),
    ("Pole_Knee", (0.10, -0.35, 0.265), (0.10, -0.42, 0.265), "Root"),
]

def mx(p, s):
    return (p[0] * s, p[1], p[2])

sc = bpy.context.scene
arm = bpy.data.armatures.new("YE_Armature_Data")
ao = bpy.data.objects.new("YE_Armature", arm)
char_col = bpy.data.collections["AE_CH_YoungExplorer_CP03"]
char_col.objects.link(ao)
arm.display_type = "OCTAHEDRAL"
ao.show_in_front = True
for o in bpy.context.view_layer.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = ao
ao.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.edit_bones

def add(name, h, t, parent, connect, deform=True):
    b = eb.new(name)
    b.head, b.tail = Vector(h), Vector(t)
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect
    b.use_deform = deform
    return b

for n, h, t, p, c in CENTER:
    add(n, h, t, p, c)
for sfx, s in ((".L", 1), (".R", -1)):
    for n, h, t, p, c in SIDE:
        add(n + sfx, mx(h, s), mx(t, s), p if p in ("Chest", "Hips") else p + sfx, c)
    for n, h, t, p in CTRL:
        add(n + sfx, mx(h, s), mx(t, s), p, False, deform=False)

# Bone rolls: Z axis forward (-Y) for vertical/limb bones, Z up for foot/toes/root.
for b in eb:
    base = b.name.split(".")[0]
    if base in ("Foot", "Toes", "IK_Foot", "Root", "Pole_Knee"):
        b.align_roll(Vector((0, 0, 1)))
    else:
        b.align_roll(Vector((0, -1, 0)))
bpy.ops.object.mode_set(mode="OBJECT")

# Bone collections
cdef = arm.collections.new("DEF_Deform")
cctl = arm.collections.new("CTRL_Controls")
for b in arm.bones:
    (cdef if b.use_deform else cctl).assign(b)

# Leg IK: IK on LowerLeg (chain 2) -> IK_Foot, pole -> Pole_Knee; Foot copies IK_Foot world rotation.
bpy.ops.object.mode_set(mode="POSE")
for sfx in (".L", ".R"):
    ik = ao.pose.bones["LowerLeg" + sfx].constraints.new("IK")
    ik.name = "IK_Leg"
    ik.target = ao; ik.subtarget = "IK_Foot" + sfx
    ik.pole_target = ao; ik.pole_subtarget = "Pole_Knee" + sfx
    ik.chain_count = 2
    cr = ao.pose.bones["Foot" + sfx].constraints.new("COPY_ROTATION")
    cr.name = "IK_FootRot"
    cr.target = ao; cr.subtarget = "IK_Foot" + sfx
    cr.target_space = "WORLD"; cr.owner_space = "WORLD"
    ao.pose.bones["IK_Foot" + sfx]["ik_fk_note"] = "Legs are IK-driven; FBX bake samples the evaluated deform pose."
bpy.ops.object.mode_set(mode="OBJECT")

# Calibrate pole angle so the IK chain reproduces the rest pose exactly.
def rest_err(sfx):
    bpy.context.view_layer.update()
    err = 0.0
    for n in ("UpperLeg", "LowerLeg", "Foot"):
        pb = ao.pose.bones[n + sfx]
        err += (pb.matrix.to_3x3() - pb.bone.matrix_local.to_3x3()).median_scale if False else \
               sum(abs(a - b) for ra, rb in zip(pb.matrix, pb.bone.matrix_local) for a, b in zip(ra, rb))
    return err

calib = {}
for sfx in (".L", ".R"):
    ik = ao.pose.bones["LowerLeg" + sfx].constraints["IK_Leg"]
    best = None
    for deg in range(-180, 181, 1):
        ik.pole_angle = math.radians(deg)
        e = rest_err(sfx)
        if best is None or e < best[1]:
            best = (deg, e)
    ik.pole_angle = math.radians(best[0])
    calib[sfx] = best
    print(f"POLE_CALIB {sfx}: angle={best[0]} deg residual={best[1]:.6f}")

sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, copy=False)
print("SAVED", out)
