# CP05-04 Deformation QA (read-only on the blend file; writes renders + JSON report).
import bpy, sys, os, math, json
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(__file__))
import cp05_common as C

args = sys.argv[sys.argv.index("--") + 1:]
out_dir, report_path = args[0], args[1]
os.makedirs(out_dir, exist_ok=True)

ao = bpy.data.objects["YE_Armature"]
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
chars = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("AE_CH_")]

def reset_pose():
    for pb in ao.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def set_rot(name, rx=0, ry=0, rz=0):
    pb = ao.pose.bones[name]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")

def set_loc(name, x=0, y=0, z=0):
    ao.pose.bones[name].location = Vector((x, y, z))

reset_pose()
dg.update()
rest_max_edge = {}
for o in chars:
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in me.vertices]
    mx = max(((verts[e.vertices[0]] - verts[e.vertices[1]]).length for e in me.edges), default=0.0)
    rest_max_edge[o.name] = mx
    ev.to_mesh_clear()

POSES = [
    ("01_Shoulder_Elevation_Rotation", "CAM_01_Front", lambda: (
        set_rot("Shoulder.L", 0, 0, -12),
        set_rot("UpperArm.L", 20, -15, -38),
        set_rot("Shoulder.R", 0, 0, 10),
        set_rot("UpperArm.R", -25, 15, 28),
    )),
    ("02_Elbow_Bending", "CAM_05_ThreeQuarter", lambda: (
        set_rot("UpperArm.L", 18, 0, -10),
        set_rot("LowerArm.L", 55, 0, -25),
        set_rot("UpperArm.R", 10, 0, 10),
        set_rot("LowerArm.R", 50, 0, 20),
    )),
    ("03_Wrist_Rotation", "CAM_01_Front", lambda: (
        set_rot("LowerArm.L", 25, 0, -15),
        set_rot("Hand.L", 30, 25, -20),
        set_rot("LowerArm.R", 25, 0, 15),
        set_rot("Hand.R", -25, -25, 20),
    )),
    ("04_Torso_Bend_Twist", "CAM_05_ThreeQuarter", lambda: (
        set_rot("Hips", 4, -6, 0),
        set_rot("Spine", 8, 10, 5),
        set_rot("Chest", 10, 14, 5),
        set_rot("UpperArm.L", -12, 0, -10),
        set_rot("UpperArm.R", 14, 0, 10),
    )),
    ("05_Hip_Movement_Stride", "CAM_03_Left", lambda: (
        set_loc("Hips", 0, 0, -0.02),
        set_loc("IK_Foot.L", 0, -0.11, 0.06),
        set_rot("IK_Foot.L", -15, 0, 0),
        set_loc("IK_Foot.R", 0, 0.10, 0.02),
        set_rot("IK_Foot.R", 18, 0, 0),
    )),
    ("06_Knee_Bending", "CAM_03_Left", lambda: (
        set_loc("Hips", 0, 0, -0.04),
        set_loc("IK_Foot.L", 0, 0.08, 0.11),
        set_rot("IK_Foot.L", 35, 0, 0),
    )),
    ("07_Ankle_Rotation", "CAM_03_Left", lambda: (
        set_loc("IK_Foot.L", 0, -0.04, 0.05),
        set_rot("IK_Foot.L", -28, 0, 8),
        set_rot("Toes.L", -20, 0, 0),
        set_loc("IK_Foot.R", 0, 0.03, 0.04),
        set_rot("IK_Foot.R", 25, 0, -8),
    )),
    ("08_Head_Turn_Tilt", "CAM_01_Front", lambda: (
        set_rot("Neck", 5, 10, -4),
        set_rot("Head", 7, 22, -6),
    )),
]

C.setup_render(512, 16)
report = {"poses": [], "pass": True}
for name, cam, fn in POSES:
    reset_pose()
    fn()
    bpy.context.view_layer.update()
    dg.update()
    max_ratio = 1.0; worst_mesh = ""
    for o in chars:
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        verts = [ev.matrix_world @ v.co for v in me.vertices]
        mx = max(((verts[e.vertices[0]] - verts[e.vertices[1]]).length for e in me.edges), default=0.0)
        r = mx / max(rest_max_edge[o.name], 1e-6)
        if r > max_ratio:
            max_ratio, worst_mesh = r, o.name
        ev.to_mesh_clear()
    ev_eyes = bpy.data.objects["AE_CH_Eyes"].evaluated_get(dg); me_eyes = ev_eyes.to_mesh()
    eye_c = sum((ev_eyes.matrix_world @ v.co for v in me_eyes.vertices), Vector()) / len(me_eyes.vertices)
    ev_eyes.to_mesh_clear()
    head_head = ao.matrix_world @ ao.pose.bones["Head"].head
    eyes_dist = (eye_c - head_head).length
    eyes_ok = 0.10 < eyes_dist < 0.25
    img_path = os.path.join(out_dir, f"{name}.png")
    C.render_cam(cam, img_path)
    ok = max_ratio < 2.2 and eyes_ok and os.path.exists(img_path)
    if not ok:
        report["pass"] = False
    report["poses"].append({
        "pose": name, "camera": cam, "image": img_path,
        "max_edge_stretch_ratio": round(max_ratio, 3), "worst_mesh": worst_mesh,
        "eyes_head_distance_m": round(eyes_dist, 4), "eyes_attached": eyes_ok, "pass": ok,
    })
    print(f"POSE {name:34s} ratio={max_ratio:.3f} ({worst_mesh}) eyes_d={eyes_dist:.3f} ok={ok}")

reset_pose()
with open(report_path, "w") as f:
    json.dump(report, f, indent=1)
print("DEFORMATION_QA", "PASS" if report["pass"] else "FAIL")
