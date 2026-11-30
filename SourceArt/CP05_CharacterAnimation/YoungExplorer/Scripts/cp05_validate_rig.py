# CP05 rig validator (read-only). Usage:
#   blender <file.blend> --background --python cp05_validate_rig.py -- <report.json>
import bpy, sys, json, math
from mathutils import Vector

report_path = sys.argv[sys.argv.index("--") + 1]
R = {"checks": [], "pass": True}

def check(name, ok, detail=""):
    R["checks"].append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        R["pass"] = False
    print(("PASS " if ok else "FAIL ") + name + (" :: " + str(detail) if detail else ""))

ao = bpy.data.objects.get("YE_Armature")
check("armature object exists", ao is not None)
arm = ao.data
check("armature transform identity",
      all(abs(v) < 1e-6 for v in ao.location) and all(abs(v) < 1e-6 for v in ao.rotation_euler)
      and all(abs(v - 1) < 1e-6 for v in ao.scale), f"{tuple(ao.location)} {tuple(ao.scale)}")

HUMANOID_REQUIRED = ["Hips", "Spine", "Head", "UpperArm.L", "UpperArm.R", "LowerArm.L", "LowerArm.R",
                     "Hand.L", "Hand.R", "UpperLeg.L", "UpperLeg.R", "LowerLeg.L", "LowerLeg.R", "Foot.L", "Foot.R"]
HUMANOID_OPTIONAL = ["Chest", "Neck", "Shoulder.L", "Shoulder.R", "Toes.L", "Toes.R"]
names = [b.name for b in arm.bones]
missing = [n for n in HUMANOID_REQUIRED + HUMANOID_OPTIONAL if n not in names]
check("all humanoid bones present", not missing, missing)
deform = [b.name for b in arm.bones if b.use_deform]
ctrl = [b.name for b in arm.bones if not b.use_deform]
check("control bones are non-deforming", all(n.startswith(("IK_", "Pole_")) for n in ctrl), ctrl)
check("deform bone count", len(deform) == 22, f"{len(deform)} deform: {deform}")

EXPECT_PARENT = {"Hips": "Root", "Spine": "Hips", "Chest": "Spine", "Neck": "Chest", "Head": "Neck"}
for s in (".L", ".R"):
    EXPECT_PARENT.update({"Shoulder" + s: "Chest", "UpperArm" + s: "Shoulder" + s, "LowerArm" + s: "UpperArm" + s,
                          "Hand" + s: "LowerArm" + s, "UpperLeg" + s: "Hips", "LowerLeg" + s: "UpperLeg" + s,
                          "Foot" + s: "LowerLeg" + s, "Toes" + s: "Foot" + s})
bad = [(n, arm.bones[n].parent.name if arm.bones[n].parent else None, p) for n, p in EXPECT_PARENT.items()
       if (arm.bones[n].parent.name if arm.bones[n].parent else None) != p]
check("Unity-compatible hierarchy", not bad, bad)
# deform chain must not pass through a non-deform bone (else deform-only export breaks the hierarchy)
broken = [b.name for b in arm.bones if b.use_deform and b.parent and not b.parent.use_deform]
check("deform bones never parented to control bones", not broken, broken)

asym = []
for b in arm.bones:
    if b.name.endswith(".L"):
        o = arm.bones[b.name[:-2] + ".R"]
        for a, c in ((b.head_local, o.head_local), (b.tail_local, o.tail_local)):
            if (Vector((-a.x, a.y, a.z)) - c).length > 1e-4:
                asym.append(b.name)
check("left/right bone positions mirror", not asym, asym)

# roll mirror test through edit-mode-free data: compare X axes mirrored
roll_bad = []
for b in arm.bones:
    if b.name.endswith(".L"):
        o = arm.bones[b.name[:-2] + ".R"]
        zl = b.matrix_local.to_3x3().col[2]; zr = o.matrix_local.to_3x3().col[2]
        if (Vector((-zl.x, zl.y, zl.z)) - zr).length > 1e-3:
            roll_bad.append((b.name, tuple(round(v, 3) for v in zl), tuple(round(v, 3) for v in zr)))
check("left/right bone rolls mirror (Z axes)", not roll_bad, roll_bad)

zdir = []
for b in arm.bones:
    z = b.matrix_local.to_3x3().col[2]
    base = b.name.split(".")[0]
    want = Vector((0, 0, 1)) if base in ("Foot", "Toes", "IK_Foot", "Root", "Pole_Knee") else Vector((0, -1, 0))
    if z.dot(want) < 0.5:
        zdir.append((b.name, tuple(round(v, 3) for v in z)))
check("bone roll convention (Z forward / Z up for feet)", not zdir, zdir)

# Rest pose under constraints must equal edit rest (IK not distorting silhouette at frame with no action)
bpy.context.scene.frame_set(1)
ad = ao.animation_data
saved = ad.action if ad else None
dev = 0.0; worst = ""
for pb in ao.pose.bones:
    if pb.bone.use_deform:
        d = (pb.tail - pb.bone.tail_local).length + (pb.head - pb.bone.head_local).length
        if d > dev:
            dev, worst = d, pb.name
has_keys = bool(ad and (ad.action or len(ad.nla_tracks)))
if not has_keys:
    check("constraint-evaluated rest pose matches edit rest (<2 mm)", dev < 0.002, f"max {dev*1000:.2f} mm at {worst}")
else:
    R["rest_deviation_mm_with_animation"] = round(dev * 1000, 3)

# Joints lie inside the character's mesh bounds
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("AE_CH_")]
mn = Vector([min((o.matrix_world @ Vector(c))[i] for o in meshes for c in o.bound_box) for i in range(3)])
mxv = Vector([max((o.matrix_world @ Vector(c))[i] for o in meshes for c in o.bound_box) for i in range(3)])
outside = [b.name for b in arm.bones if b.use_deform and b.name != "Root" and
           not all(mn[i] - 1e-3 <= b.head_local[i] <= mxv[i] + 1e-3 for i in range(3))]
check("deform joints inside character bounds", not outside, outside)
R["character_bounds"] = [list(mn), list(mxv)]
R["bones"] = {b.name: {"head": [round(v, 4) for v in b.head_local], "tail": [round(v, 4) for v in b.tail_local],
                       "parent": b.parent.name if b.parent else None, "deform": b.use_deform,
                       "length": round(b.length, 4)} for b in arm.bones}
R["pole_angles_deg"] = {s: round(math.degrees(ao.pose.bones["LowerLeg" + s].constraints["IK_Leg"].pole_angle), 2)
                        for s in (".L", ".R")}
with open(report_path, "w") as f:
    json.dump(R, f, indent=1)
print("RIG_VALIDATION", "PASS" if R["pass"] else "FAIL")
