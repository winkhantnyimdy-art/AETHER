# CP05.1 Comprehensive Continuous-Playback Validator + Keyframe Renderer (read-only on .blend).
# Validates Tasks 3, 4, 5, 6, 7, 8, 9, 10 on Production/AETHER_CP05_1_YoungExplorer_v005_Animated.blend.
import bpy, sys, os, math, json, bmesh
from mathutils import Vector, bvhtree
sys.path.insert(0, os.path.dirname(__file__))
import cp05_common as C

args = sys.argv[sys.argv.index("--") + 1:]
out_dir, report_path = args[0], args[1]
os.makedirs(out_dir, exist_ok=True)

ao = bpy.data.objects["YE_Armature"]
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
ad = ao.animation_data
DEFORM = [b.name for b in ao.data.bones if b.use_deform]
chars = sorted([o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("AE_CH_")], key=lambda x: x.name)

EXPECTED = [
    ("YE_Idle",          48, True,  "CAM_01_Front",        [1, 13, 25, 37]),
    ("YE_Walk",          24, True,  "CAM_05_ThreeQuarter", [1, 7, 13, 19]),
    ("YE_Run",           16, True,  "CAM_03_Left",         [1, 5, 9, 13]),
    ("YE_Jump_Start",    10, False, "CAM_05_ThreeQuarter", [1, 4, 7, 10]),
    ("YE_Jump_Airborne", 16, True,  "CAM_05_ThreeQuarter", [1, 5, 9, 13]),
    ("YE_Fall_Loop",     20, True,  "CAM_05_ThreeQuarter", [1, 6, 11, 16]),
    ("YE_Jump_Land",     12, False, "CAM_05_ThreeQuarter", [1, 4, 8, 12]),
]

CLIP_PAIRS = [
    ("AE_CH_Sleeve_L", "AE_CH_Pouch_Satchel_Left"),
    ("AE_CH_Hand_L", "AE_CH_Pouch_Satchel_Left"),
    ("AE_CH_Tunic_Layered_Hem_Panels", "AE_CH_Trousers_Plum"),
    ("AE_CH_Tunic_Coat", "AE_CH_Trousers_Plum"),
    ("AE_CH_Hood_Rim_Fold", "AE_CH_Scarf_Layers"),
    ("AE_CH_Pouch_Satchel_Left", "AE_CH_Trousers_Plum"),
    ("AE_CH_Pouch_Back", "AE_CH_Tunic_Layered_Hem_Panels"),
]

R = {"revision": "CP05.1", "checks": [], "actions": {}, "pass": True}

def check(name, ok, detail=""):
    R["checks"].append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        R["pass"] = False
    print(("PASS " if ok else "FAIL ") + name + (" :: " + str(detail) if detail else ""))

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

# Measure rest-pose baseline edge lengths & BVH overlaps
for tr in ad.nla_tracks:
    tr.mute = True
ad.action = None
for pb in ao.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
    pb.scale = (1, 1, 1)
ao.data.pose_position = "REST"
bpy.context.view_layer.update()
dg.update()

rest_max_edge = {}
for o in chars:
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in me.vertices]
    rest_max_edge[o.name] = max(((verts[e.vertices[0]] - verts[e.vertices[1]]).length for e in me.edges), default=0.0)
    ev.to_mesh_clear()

rest_trees = {n: build_bvh(n) for pair in CLIP_PAIRS for n in pair}
rest_overlaps = {f"{a}__vs__{b}": len(rest_trees[a].overlap(rest_trees[b])) for a, b in CLIP_PAIRS}
R["rest_overlaps"] = rest_overlaps

ao.data.pose_position = "POSE"
bpy.context.view_layer.update()

def snapshot_deform():
    bpy.context.view_layer.update()
    return {n: ((ao.matrix_world @ ao.pose.bones[n].head).copy(),
                (ao.matrix_world @ ao.pose.bones[n].tail).copy()) for n in DEFORM}

def snap_diff_mm(s1, s2):
    return max(((s1[n][0] - s2[n][0]).length + (s1[n][1] - s2[n][1]).length) * 500.0 for n in DEFORM)

def mirror_diff_mm(s1, s2):
    mx = 0.0
    for n in DEFORM:
        n2 = n[:-2] + ".R" if n.endswith(".L") else n[:-2] + ".L" if n.endswith(".R") else n
        for k in (0, 1):
            a = s1[n][k]; b = s2[n2][k]
            d = (Vector((-a.x, a.y, a.z)) - b).length * 1000.0
            if d > mx:
                mx = d
    return mx

nla_names = [tr.name for tr in ad.nla_tracks]
check("all 7 NLA tracks present", set(nla_names) == {x[0] for x in EXPECTED}, nla_names)

C.setup_render(448, 16)
first_last_snaps = {}
mid_snaps = {}

for name, period, is_loop, cam, rframes in EXPECTED:
    act = bpy.data.actions.get(name)
    check(f"{name}: action exists & survived reopen", act is not None and act.use_fake_user)
    ad.action = act
    slots = [s for s in act.slots]
    if slots:
        ad.action_slot = slots[0]

    snaps = {}
    last_baked = period + 1 if is_loop else period
    root_drift = 0.0
    min_foot_z = 999.0
    max_stretch_ratio = 1.0
    worst_stretch_mesh = ""
    head_pitches = []
    max_overlaps = {f"{a}__vs__{b}": 0 for a, b in CLIP_PAIRS}
    eyes_attached_all = True

    for f in range(1, last_baked + 1):
        sc.frame_set(f)
        s = snapshot_deform()
        snaps[f] = s
        dg.update()

        rd = s["Root"][0].length * 1000.0
        if rd > root_drift:
            root_drift = rd
        for fn_bone in ("Foot.L", "Foot.R"):
            fz = s[fn_bone][1].z
            if fz < min_foot_z:
                min_foot_z = fz

        if f <= period:
            # Head world pitch
            head_pb = ao.pose.bones["Head"]
            head_up = (ao.matrix_world.to_3x3() @ head_pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
            pitch_fwd = math.degrees(math.atan2(-head_up.y, head_up.z))
            head_pitches.append(round(pitch_fwd, 2))

            # Continuous playback deformation ratio across all 33 meshes (Task 7)
            for o in chars:
                ev = o.evaluated_get(dg); me = ev.to_mesh()
                verts = [ev.matrix_world @ v.co for v in me.vertices]
                mx = max(((verts[e.vertices[0]] - verts[e.vertices[1]]).length for e in me.edges), default=0.0)
                r = mx / max(rest_max_edge[o.name], 1e-6)
                if r > max_stretch_ratio:
                    max_stretch_ratio, worst_stretch_mesh = r, o.name
                ev.to_mesh_clear()

            # Eyes attachment
            ev_eyes = bpy.data.objects["AE_CH_Eyes"].evaluated_get(dg); me_eyes = ev_eyes.to_mesh()
            eye_c = sum((ev_eyes.matrix_world @ v.co for v in me_eyes.vertices), Vector()) / len(me_eyes.vertices)
            ev_eyes.to_mesh_clear()
            eyes_dist = (eye_c - (ao.matrix_world @ ao.pose.bones["Head"].head)).length
            if not (0.10 < eyes_dist < 0.25):
                eyes_attached_all = False

            # Continuous playback clipping check (Task 8)
            trees = {n: build_bvh(n) for pair in CLIP_PAIRS for n in pair}
            for a, b in CLIP_PAIRS:
                key = f"{a}__vs__{b}"
                cnt = len(trees[a].overlap(trees[b]))
                if cnt > max_overlaps[key]:
                    max_overlaps[key] = cnt

    first_last_snaps[name] = (snaps[1], snaps[period])
    mid_snaps[name] = snaps[max(1, period // 2)]

    max_exc_mm = max(snap_diff_mm(snaps[1], snaps[f]) for f in range(1, period + 1))
    check(f"{name}: meaningful motion amplitude (>15 mm)", max_exc_mm > 15.0, f"{max_exc_mm:.2f} mm")
    check(f"{name}: in-place Root bone (drift < 0.1 mm)", root_drift < 0.1, f"{root_drift:.4f} mm")
    check(f"{name}: continuous playback mesh stretch (< 2.0)", max_stretch_ratio < 2.0, f"{max_stretch_ratio:.3f} ({worst_stretch_mesh})")
    check(f"{name}: eyes locked to Head across all frames", eyes_attached_all)
    check(f"{name}: zero Hand.L vs Satchel clipping", max_overlaps["AE_CH_Hand_L__vs__AE_CH_Pouch_Satchel_Left"] == 0,
          f"overlaps={max_overlaps['AE_CH_Hand_L__vs__AE_CH_Pouch_Satchel_Left']}")
    check(f"{name}: zero Trousers vs Tunic/Hem/Satchel clipping",
          max_overlaps["AE_CH_Tunic_Layered_Hem_Panels__vs__AE_CH_Trousers_Plum"] == 0 and
          max_overlaps["AE_CH_Tunic_Coat__vs__AE_CH_Trousers_Plum"] == 0 and
          max_overlaps["AE_CH_Pouch_Satchel_Left__vs__AE_CH_Trousers_Plum"] == 0,
          f"hem={max_overlaps['AE_CH_Tunic_Layered_Hem_Panels__vs__AE_CH_Trousers_Plum']}, coat={max_overlaps['AE_CH_Tunic_Coat__vs__AE_CH_Trousers_Plum']}, satchel={max_overlaps['AE_CH_Pouch_Satchel_Left__vs__AE_CH_Trousers_Plum']}")
    check(f"{name}: zero Hood Rim vs Scarf clipping", max_overlaps["AE_CH_Hood_Rim_Fold__vs__AE_CH_Scarf_Layers"] == 0)

    loop_err_mm = None
    step_mm = None
    if is_loop:
        loop_err_mm = snap_diff_mm(snaps[1], snaps[period + 1])
        step_mm = snap_diff_mm(snaps[period], snaps[1])
        check(f"{name}: loop endpoint continuity (frame 1 vs {period+1} < 0.5 mm)", loop_err_mm < 0.5, f"{loop_err_mm:.4f} mm")

    sym_err_mm = None
    if name in ("YE_Walk", "YE_Run"):
        half_f = 1 + period // 2
        sym_err_mm = mirror_diff_mm(snaps[1], snaps[half_f])
        check(f"{name}: L/R half-cycle symmetry (< 2.0 mm)", sym_err_mm < 2.0, f"{sym_err_mm:.3f} mm")
        check(f"{name}: no foot ground penetration (min foot tail z >= 25 mm)", min_foot_z >= 0.025, f"{min_foot_z*1000:.1f} mm")

    if name == "YE_Jump_Land":
        max_hp = max(head_pitches)
        check("YE_Jump_Land: controlled head pitch (< 15 deg so face/eyes stay visible)", max_hp < 15.0, f"max_head_pitch={max_hp:.2f} deg (was 55.02 deg in CP05)")

    rendered = []
    for rf in rframes:
        sc.frame_set(rf)
        bpy.context.view_layer.update()
        p = os.path.join(out_dir, f"{name}_f{rf:02d}.png")
        C.render_cam(cam, p)
        rendered.append(p)

    R["actions"][name] = {
        "period_frames": period,
        "looping": is_loop,
        "fake_user": bool(act.use_fake_user),
        "max_excursion_mm": round(max_exc_mm, 2),
        "root_drift_mm": round(root_drift, 4),
        "max_edge_stretch_ratio": round(max_stretch_ratio, 3),
        "worst_stretch_mesh": worst_stretch_mesh,
        "head_world_pitch_range_deg": [min(head_pitches), max(head_pitches)],
        "loop_endpoint_error_mm": round(loop_err_mm, 4) if loop_err_mm is not None else None,
        "loop_wrap_step_mm": round(step_mm, 2) if step_mm is not None else None,
        "lr_symmetry_error_mm": round(sym_err_mm, 3) if sym_err_mm is not None else None,
        "min_foot_tail_z_mm": round(min_foot_z * 1000.0, 2),
        "bvh_max_overlaps": max_overlaps,
        "rendered_frames": rendered,
    }

# Cross-action checks:
idle_to_js = snap_diff_mm(first_last_snaps["YE_Idle"][0], first_last_snaps["YE_Jump_Start"][0])
js_to_air = snap_diff_mm(first_last_snaps["YE_Jump_Start"][1], first_last_snaps["YE_Jump_Airborne"][0])
land_to_idle = snap_diff_mm(first_last_snaps["YE_Jump_Land"][1], first_last_snaps["YE_Idle"][0])
air_vs_fall_mm = snap_diff_mm(mid_snaps["YE_Jump_Airborne"], mid_snaps["YE_Fall_Loop"])

check("jump start: YE_Idle(1) -> YE_Jump_Start(1) (< 0.5 mm)", idle_to_js < 0.5, f"{idle_to_js:.4f} mm")
check("jump handoff: YE_Jump_Start(end) -> YE_Jump_Airborne(1) (< 0.5 mm)", js_to_air < 0.5, f"{js_to_air:.4f} mm")
check("jump recovery: YE_Jump_Land(end) -> YE_Idle(1) (< 0.5 mm)", land_to_idle < 0.5, f"{land_to_idle:.4f} mm")
check("Airborne vs Fall_Loop strong silhouette distinction (> 90 mm)", air_vs_fall_mm > 90.0, f"{air_vs_fall_mm:.2f} mm")

names = [x[0] for x in EXPECTED]
min_pair_diff = 9999.0; closest_pair = ()
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        d = snap_diff_mm(mid_snaps[names[i]], mid_snaps[names[j]])
        if d < min_pair_diff:
            min_pair_diff, closest_pair = d, (names[i], names[j])
check("all 7 actions have visually distinct mid-clip poses (> 25 mm)", min_pair_diff > 25.0,
      f"min diff {min_pair_diff:.2f} mm between {closest_pair}")

R["cross_action_metrics"] = {
    "idle_to_jump_start_mm": round(idle_to_js, 4),
    "jump_start_to_airborne_mm": round(js_to_air, 4),
    "jump_land_to_idle_mm": round(land_to_idle, 4),
    "airborne_vs_fall_loop_mid_diff_mm": round(air_vs_fall_mm, 2),
    "min_pairwise_mid_diff_mm": round(min_pair_diff, 2),
    "closest_pair": list(closest_pair),
}

with open(report_path, "w") as f:
    json.dump(R, f, indent=1)
print("CP05_1_VALIDATION", "PASS" if R["pass"] else "FAIL")
