# CP05.1 Step 1 — Baseline inspection of CP05 v003_Animated.blend across all frames of all 7 Actions
# + check FFMPEG video rendering capability in Blender 5.2.3 LTS.
import bpy, sys, os, math, json, bmesh
from mathutils import Vector, bvhtree

out_json = sys.argv[sys.argv.index("--") + 1]

sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
ao = bpy.data.objects["YE_Armature"]
ad = ao.animation_data

for tr in ad.nla_tracks:
    tr.mute = True

# Build rest-pose edge lengths for key meshes to check continuous playback deformation (Task 7)
KEY_MESHES = [
    "AE_CH_Trousers_Plum",
    "AE_CH_Tunic_Layered_Hem_Panels",
    "AE_CH_Tunic_Coat",
    "AE_CH_Boot_L_Shell",
    "AE_CH_Boot_R_Shell",
    "AE_CH_Sleeve_L",
    "AE_CH_Sleeve_R",
    "AE_CH_Hood_Shell",
    "AE_CH_Scarf_Layers",
]

ad.action = None
for pb in ao.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
    pb.scale = (1, 1, 1)
ao.data.pose_position = "REST"
bpy.context.view_layer.update()
dg.update()

rest_edges = {}
for mname in KEY_MESHES:
    o = bpy.data.objects[mname]
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    mw = o.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    elens = []
    for e in me.edges:
        l = (verts[e.vertices[0]] - verts[e.vertices[1]]).length
        elens.append((e.vertices[0], e.vertices[1], l))
    rest_edges[mname] = elens
    ev.to_mesh_clear()

# Pairwise BVH overlap checks for Task 8 (hood, scarf, sleeves, tunic, trousers, accessories)
CLIP_PAIRS = [
    ("AE_CH_Sleeve_L", "AE_CH_Pouch_Satchel_Left"),
    ("AE_CH_Hand_L", "AE_CH_Pouch_Satchel_Left"),
    ("AE_CH_Sleeve_R", "AE_CH_Tunic_Coat"),
    ("AE_CH_Tunic_Layered_Hem_Panels", "AE_CH_Trousers_Plum"),
    ("AE_CH_Tunic_Coat", "AE_CH_Trousers_Plum"),
    ("AE_CH_Hood_Rim_Fold", "AE_CH_Scarf_Layers"),
    ("AE_CH_Pouch_Satchel_Left", "AE_CH_Trousers_Plum"),
    ("AE_CH_Pouch_Back", "AE_CH_Tunic_Layered_Hem_Panels"),
]

def build_bvh(obj_name):
    o = bpy.data.objects[obj_name]
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.transform(bm, matrix=o.matrix_world, space=o.matrix_world)
    tree = bvhtree.BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    ev.to_mesh_clear()
    return tree

# Measure rest-pose baseline BVH overlap counts (since modeled meshes have intentional seams/tucks at rest)
rest_overlaps = {}
rest_trees = {n: build_bvh(n) for pair in CLIP_PAIRS for n in pair}
for a, b in CLIP_PAIRS:
    ov = rest_trees[a].overlap(rest_trees[b])
    rest_overlaps[f"{a}__vs__{b}"] = len(ov)

ao.data.pose_position = "POSE"
bpy.context.view_layer.update()

ACTIONS = [
    ("YE_Idle", 48, True),
    ("YE_Walk", 24, True),
    ("YE_Run", 16, True),
    ("YE_Jump_Start", 10, False),
    ("YE_Jump_Airborne", 16, True),
    ("YE_Fall_Loop", 20, True),
    ("YE_Jump_Land", 12, False),
]

BONES_TO_TRACK = [
    "Hips", "Spine", "Chest", "Neck", "Head",
    "UpperArm.L", "LowerArm.L", "Hand.L",
    "UpperArm.R", "LowerArm.R", "Hand.R",
    "UpperLeg.L", "LowerLeg.L", "Foot.L", "Toes.L",
    "UpperLeg.R", "LowerLeg.R", "Foot.R", "Toes.R",
]

report = {
    "rest_overlaps": rest_overlaps,
    "actions": {},
}

for act_name, period, is_loop in ACTIONS:
    act = bpy.data.actions[act_name]
    ad.action = act
    slots = [s for s in act.slots]
    if slots:
        ad.action_slot = slots[0]

    bone_ranges = {b: {"rx": [999, -999], "ry": [999, -999], "rz": [999, -999]} for b in BONES_TO_TRACK}
    max_stretch = {m: 1.0 for m in KEY_MESHES}
    max_overlaps = {f"{a}__vs__{b}": {"max_count": 0, "worst_frame": 1, "delta_over_rest": 0} for a, b in CLIP_PAIRS}
    head_world_pitch_deg = []

    for f in range(1, period + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        dg.update()

        for b in BONES_TO_TRACK:
            pb = ao.pose.bones[b]
            rx, ry, rz = [math.degrees(v) for v in pb.rotation_euler]
            for k, val in (("rx", rx), ("ry", ry), ("rz", rz)):
                if val < bone_ranges[b][k][0]: bone_ranges[b][k][0] = round(val, 2)
                if val > bone_ranges[b][k][1]: bone_ranges[b][k][1] = round(val, 2)

        # World head forward vector pitch (in rest pose, head up is +Z, forward is -Y)
        head_pb = ao.pose.bones["Head"]
        head_up = (ao.matrix_world.to_3x3() @ head_pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
        # Pitch forward = angle toward -Y
        pitch_fwd = math.degrees(math.atan2(-head_up.y, head_up.z))
        head_world_pitch_deg.append((f, round(pitch_fwd, 2)))

        # Check stretch ratios on key meshes
        for mname in KEY_MESHES:
            o = bpy.data.objects[mname]
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            mw = o.matrix_world
            verts = [mw @ v.co for v in me.vertices]
            for v0, v1, l0 in rest_edges[mname]:
                if l0 > 0.002:
                    l1 = (verts[v0] - verts[v1]).length
                    r = l1 / l0 if l1 >= l0 else l0 / max(l1, 1e-6)
                    if r > max_stretch[mname]:
                        max_stretch[mname] = round(r, 3)
            ev.to_mesh_clear()

        # Check BVH overlaps
        trees = {n: build_bvh(n) for pair in CLIP_PAIRS for n in pair}
        for a, b in CLIP_PAIRS:
            key = f"{a}__vs__{b}"
            cnt = len(trees[a].overlap(trees[b]))
            if cnt > max_overlaps[key]["max_count"]:
                max_overlaps[key]["max_count"] = cnt
                max_overlaps[key]["worst_frame"] = f
                max_overlaps[key]["delta_over_rest"] = cnt - rest_overlaps[key]

    report["actions"][act_name] = {
        "period": period,
        "loop": is_loop,
        "head_world_pitch_range_deg": [min(x[1] for x in head_world_pitch_deg), max(x[1] for x in head_world_pitch_deg)],
        "head_world_pitch_by_frame": head_world_pitch_deg,
        "bone_ranges_deg": bone_ranges,
        "max_edge_stretch_ratio": max_stretch,
        "bvh_overlaps": max_overlaps,
    }
    print(f"INSPECTED {act_name:18s} head_pitch={report['actions'][act_name]['head_world_pitch_range_deg']} max_stretch_trousers={max_stretch['AE_CH_Trousers_Plum']}")

# Test FFMPEG capability
ffmpeg_ok = False
ffmpeg_err = ""
try:
    sc.render.image_settings.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    ffmpeg_ok = True
except Exception as e:
    ffmpeg_err = str(e)

report["ffmpeg_support"] = {"ok": ffmpeg_ok, "error": ffmpeg_err}
print("FFMPEG_SUPPORT:", ffmpeg_ok, ffmpeg_err)

with open(out_json, "w") as f:
    json.dump(report, f, indent=1)
print("WROTE", out_json)
