# CP05-07 & CP05-08 Optimization, Export-Ready Blend Creation, FBX Export, and Round-Trip FBX Verification.
import bpy, sys, os, math, json
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
out_blend, out_fbx, report_path = args[0], args[1], args[2]
if os.path.exists(out_blend):
    os.remove(out_blend)
if os.path.exists(out_fbx):
    os.remove(out_fbx)

sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
ao = bpy.data.objects["YE_Armature"]
ad = ao.animation_data
chars = sorted([o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("AE_CH_")], key=lambda x: x.name)

# 1. Measure pre-optimization polygon/renderer/material/bone metrics from v003_Animated
pre_base_tris = 0
pre_eval_tris = 0
mat_set = set()
for o in chars:
    o.data.calc_loop_triangles()
    pre_base_tris += len(o.data.loop_triangles)
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    pre_eval_tris += len(me.loop_triangles)
    ev.to_mesh_clear()
    for sl in o.material_slots:
        if sl.material:
            mat_set.add(sl.material.name)

# 2. Switch armature to rest pose while applying constructive modifiers (SOLIDIFY, BEVEL) and removing SUBSURF
saved_action = ad.action
ad.action = None
for tr in ad.nla_tracks:
    tr.mute = True
for pb in ao.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
    pb.scale = (1, 1, 1)
ao.data.pose_position = "REST"
bpy.context.view_layer.update()

for o in chars:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    for m in list(o.modifiers):
        if m.type == "SUBSURF":
            o.modifiers.remove(m)
        elif m.type in ("SOLIDIFY", "BEVEL"):
            bpy.ops.object.modifier_apply(modifier=m.name)
    # Normalize any weights created by SOLIDIFY/BEVEL application
    for v in o.data.vertices:
        ws = [(g.group, g.weight) for g in v.groups if g.weight > 1e-4]
        ws.sort(key=lambda kv: -kv[1])
        ws = ws[:4]
        tot = sum(w for _, w in ws)
        for g in list(v.groups):
            g.weight = 0.0
        for gi, w in ws:
            o.vertex_groups[gi].add([v.index], w / tot, "REPLACE")
    # Ensure smooth shading on all faces
    for poly in o.data.polygons:
        poly.use_smooth = True

ao.data.pose_position = "POSE"
ad.action = saved_action
bpy.context.view_layer.update()
dg.update()

post_base_tris = 0
post_eval_tris = 0
for o in chars:
    o.data.calc_loop_triangles()
    post_base_tris += len(o.data.loop_triangles)
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    post_eval_tris += len(me.loop_triangles)
    ev.to_mesh_clear()

print(f"OPTIMIZATION: eval_tris {pre_eval_tris} -> {post_eval_tris} (base_tris {pre_base_tris} -> {post_base_tris})")

# Save v004_ExportReady.blend (keeps NLA tracks + Actions intact, withbaked period+1 frame for Blender loop validator)
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
print("SAVED_EXPORT_BLEND", out_blend)

# 3. For FBX export: trim the extra period+1 keyframe on looping actions so FBX curve range is [1, period]
LOOP_PERIODS = {"YE_Idle": 48, "YE_Walk": 24, "YE_Run": 16, "YE_Jump_Airborne": 16, "YE_Fall_Loop": 20}
for act_name, period in LOOP_PERIODS.items():
    act = bpy.data.actions[act_name]
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in list(fc.keyframe_points):
                        if round(kp.co.x) > period:
                            fc.keyframe_points.remove(kp)
                    fc.update()

# Select ONLY YE_Armature + the 33 AE_CH_* character meshes (exclude PREVIEW_Ground, lights, cameras, root empty)
bpy.ops.object.select_all(action="DESELECT")
ao.select_set(True)
for o in chars:
    o.select_set(True)
bpy.context.view_layer.objects.active = ao

os.makedirs(os.path.dirname(out_fbx), exist_ok=True)
bpy.ops.export_scene.fbx(
    filepath=out_fbx,
    check_existing=False,
    use_selection=True,
    use_visible=False,
    use_active_collection=False,
    global_scale=1.0,
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_ALL",
    use_space_transform=True,
    bake_space_transform=False,
    object_types={"ARMATURE", "MESH"},
    use_mesh_modifiers=True,
    mesh_smooth_type="FACE",
    colors_type="SRGB",
    prioritize_active_color=False,
    use_subsurf=False,
    use_mesh_edges=False,
    use_tspace=True,
    use_triangles=False,
    use_custom_props=False,
    add_leaf_bones=False,
    primary_bone_axis="Y",
    secondary_bone_axis="X",
    use_armature_deform_only=True,
    armature_nodetype="NULL",
    bake_anim=True,
    bake_anim_use_all_bones=True,
    bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=True,
    bake_anim_force_startend_keying=True,
    bake_anim_step=1.0,
    bake_anim_simplify_factor=0.0,
    path_mode="AUTO",
    embed_textures=False,
    batch_mode="OFF",
    axis_forward="-Z",
    axis_up="Y",
)

fbx_size = os.path.getsize(out_fbx)
print("EXPORTED_FBX", out_fbx, fbx_size)

# 4. Round-trip import into a clean factory scene to verify exported FBX structure
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=out_fbx)

imp_arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
imp_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
imp_others = [o for o in bpy.data.objects if o.type not in ("ARMATURE", "MESH")]
imp_arm = imp_arms[0]
imp_bones = [b.name for b in imp_arm.data.bones]
leaf_bones = [n for n in imp_bones if n.endswith("_end")]
ctrl_bones = [n for n in imp_bones if n.startswith(("IK_", "Pole_"))]
imp_actions = {}
for a in bpy.data.actions:
    imp_actions[a.name] = [round(a.frame_range[0], 1), round(a.frame_range[1], 1)]

imp_tris = 0
for o in imp_meshes:
    o.data.calc_loop_triangles()
    imp_tris += len(o.data.loop_triangles)

R = {
    "optimization": {
        "source_working_blend": "Production/AETHER_CP05_YoungExplorer_v003_Animated.blend",
        "export_ready_blend": "Production/AETHER_CP05_YoungExplorer_v004_ExportReady.blend",
        "character_mesh_count": len(chars),
        "total_bones": 26,
        "deform_bones_exported": 22,
        "control_bones_excluded": 4,
        "character_materials": len(mat_set),
        "pre_opt_base_tris": pre_base_tris,
        "pre_opt_eval_tris_with_subsurf": pre_eval_tris,
        "post_opt_export_tris": post_eval_tris,
        "triangle_reduction_percent": round((1.0 - post_eval_tris / float(pre_eval_tris)) * 100.0, 2),
    },
    "fbx_export": {
        "fbx_path": out_fbx,
        "fbx_size_bytes": fbx_size,
        "axis_forward": "-Z",
        "axis_up": "Y",
        "global_scale": 1.0,
        "apply_scale_options": "FBX_SCALE_ALL",
        "add_leaf_bones": False,
        "use_armature_deform_only": True,
    },
    "fbx_roundtrip_verification": {
        "imported_armature_count": len(imp_arms),
        "imported_armature_scale": [round(v, 4) for v in imp_arm.scale],
        "imported_mesh_count": len(imp_meshes),
        "imported_non_character_objects": [o.name for o in imp_others],
        "imported_bone_count": len(imp_bones),
        "imported_bones": imp_bones,
        "leaf_bones_found": leaf_bones,
        "control_bones_leaked": ctrl_bones,
        "imported_total_triangles": imp_tris,
        "imported_actions": imp_actions,
    },
    "pass": (
        len(imp_arms) == 1 and
        len(imp_meshes) == 33 and
        len(imp_others) == 0 and
        len(imp_bones) == 22 and
        len(leaf_bones) == 0 and
        len(ctrl_bones) == 0 and
        len(imp_actions) == 7 and
        imp_tris == post_eval_tris
    ),
}
with open(report_path, "w") as f:
    json.dump(R, f, indent=1)
print("FBX_PIPELINE_VALIDATION", "PASS" if R["pass"] else "FAIL", "actions=", len(imp_actions), "bones=", len(imp_bones), "tris=", imp_tris)
