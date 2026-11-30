# CP05-05 & CP05-06 Animation & Loop Continuity Validator + Keyframe Renderer (read-only on .blend).
import bpy, sys, os, math, json
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import cp05_common as C

args = sys.argv[sys.argv.index("--") + 1:]
out_dir, report_path = args[0], args[1]
os.makedirs(out_dir, exist_ok=True)

ao = bpy.data.objects["YE_Armature"]
sc = bpy.context.scene
ad = ao.animation_data
DEFORM = [b.name for b in ao.data.bones if b.use_deform]

EXPECTED = [
    ("YE_Idle",          48, True,  "CAM_01_Front",        [1, 13, 25, 37]),
    ("YE_Walk",          24, True,  "CAM_05_ThreeQuarter", [1, 7, 13, 19]),
    ("YE_Run",           16, True,  "CAM_03_Left",         [1, 5, 9, 13]),
    ("YE_Jump_Start",    10, False, "CAM_05_ThreeQuarter", [1, 4, 7, 10]),
    ("YE_Jump_Airborne", 16, True,  "CAM_05_ThreeQuarter", [1, 5, 9, 13]),
    ("YE_Fall_Loop",     20, True,  "CAM_05_ThreeQuarter", [1, 6, 11, 16]),
    ("YE_Jump_Land",     12, False, "CAM_05_ThreeQuarter", [1, 4, 8, 12]),
]

R = {"checks": [], "actions": {}, "pass": True}

def check(name, ok, detail=""):
    R["checks"].append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        R["pass"] = False
    print(("PASS " if ok else "FAIL ") + name + (" :: " + str(detail) if detail else ""))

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

# Mute all NLA tracks while testing individual actions via ad.action
nla_names = [tr.name for tr in ad.nla_tracks]
for tr in ad.nla_tracks:
    tr.mute = True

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
    for f in range(1, last_baked + 1):
        sc.frame_set(f)
        s = snapshot_deform()
        snaps[f] = s
        rd = s["Root"][0].length * 1000.0
        if rd > root_drift:
            root_drift = rd
        for fn_bone in ("Foot.L", "Foot.R"):
            fz = s[fn_bone][1].z
            if fz < min_foot_z:
                min_foot_z = fz

    first_last_snaps[name] = (snaps[1], snaps[period])
    mid_snaps[name] = snaps[max(1, period // 2)]

    # Measure motion amplitude (max bone excursion from frame 1 across clip)
    max_exc_mm = max(snap_diff_mm(snaps[1], snaps[f]) for f in range(1, period + 1))
    check(f"{name}: meaningful motion amplitude (>15 mm)", max_exc_mm > 15.0, f"{max_exc_mm:.2f} mm")
    check(f"{name}: in-place Root bone (drift < 0.1 mm)", root_drift < 0.1, f"{root_drift:.4f} mm")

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

    # Render representative frames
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
        "loop_endpoint_error_mm": round(loop_err_mm, 4) if loop_err_mm is not None else None,
        "loop_wrap_step_mm": round(step_mm, 2) if step_mm is not None else None,
        "lr_symmetry_error_mm": round(sym_err_mm, 3) if sym_err_mm is not None else None,
        "min_foot_tail_z_mm": round(min_foot_z * 1000.0, 2),
        "rendered_frames": rendered,
    }

# Cross-action checks:
# 1. Jump chain continuity: YE_Jump_Start end == YE_Jump_Airborne start, YE_Jump_Land end == YE_Idle start
js_to_air = snap_diff_mm(first_last_snaps["YE_Jump_Start"][1], first_last_snaps["YE_Jump_Airborne"][0])
land_to_idle = snap_diff_mm(first_last_snaps["YE_Jump_Land"][1], first_last_snaps["YE_Idle"][0])
check("jump handoff: YE_Jump_Start(end) -> YE_Jump_Airborne(1) (< 0.5 mm)", js_to_air < 0.5, f"{js_to_air:.4f} mm")
check("jump recovery: YE_Jump_Land(end) -> YE_Idle(1) (< 0.5 mm)", land_to_idle < 0.5, f"{land_to_idle:.4f} mm")

# 2. Pairwise distinctness of mid-clip poses across all 7 actions
names = [x[0] for x in EXPECTED]
min_pair_diff = 9999.0; closest_pair = ()
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        d = snap_diff_mm(mid_snaps[names[i]], mid_snaps[names[j]])
        if d < min_pair_diff:
            min_pair_diff, closest_pair = d, (names[i], names[j])
check("all 7 actions have visually distinct mid-clip poses (> 15 mm)", min_pair_diff > 15.0,
      f"min diff {min_pair_diff:.2f} mm between {closest_pair}")

with open(report_path, "w") as f:
    json.dump(R, f, indent=1)
print("ANIMATION_VALIDATION", "PASS" if R["pass"] else "FAIL")
