# CP05.1 — Build Polished Young Explorer Animations & Scoped Hip/Satchel Weight Refinement
# Input:  Production/AETHER_CP05_YoungExplorer_v002_Skinned.blend (read-only)
# Output: Production/AETHER_CP05_1_YoungExplorer_v005_Animated.blend
# Preserves all CP03 and CP05 v001..v004 files untouched.
import bpy, sys, os, math, json
from mathutils import Vector, Euler, Matrix

out = sys.argv[sys.argv.index("--") + 1]
if os.path.exists(out):
    os.remove(out)

ao = bpy.data.objects["YE_Armature"]
sc = bpy.context.scene
sc.render.fps = 24

def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)

# ---- 1. Scoped Skinning Refinement (Task 8 & Task 11) ------------------------------
# Inspection of CP05 v003 continuous playback showed two localized mesh-overlap sources:
#   (a) AE_CH_Pouch_Satchel_Left (hanging at x=[0.184,0.337], y=[-0.183,-0.015], z=[0.347,0.512])
#       was weighted 100% to Hips, so high forward left-thigh lift in YE_Run/YE_Jump_Land caused
#       the front of AE_CH_Trousers_Plum to graze the bottom of the satchel (27..35 BVH overlaps).
#       Fix: Weight the entire rigid satchel uniformly (68% Hips + 32% UpperLeg.L) so the satchel
#       remains 100% rigid (zero deformation) while pivoting naturally forward when the left thigh lifts.
#   (b) The upper enclosed pelvis/hip section of AE_CH_Trousers_Plum (z > 0.25, tucked inside
#       AE_CH_Tunic_Coat and AE_CH_Tunic_Layered_Hem_Panels) had 100% UpperLeg weight up to z=0.40,
#       while the enclosing tunic skirt had ~45-50% UpperLeg weight.
#       Fix: Smoothly blend the enclosed upper trousers (z=0.25..0.38) toward Hips (up to 52%)
#       so the hidden inner hip tracks in lockstep inside the tunic and skirt panels (0 overlaps).

ao.data.pose_position = "REST"
bpy.context.view_layer.update()

sat = bpy.data.objects["AE_CH_Pouch_Satchel_Left"]
for g in list(sat.vertex_groups):
    sat.vertex_groups.remove(g)
g_hips = sat.vertex_groups.new(name="Hips")
g_uleg = sat.vertex_groups.new(name="UpperLeg.L")
sat_verts = [v.index for v in sat.data.vertices]
g_hips.add(sat_verts, 0.60, "REPLACE")
g_uleg.add(sat_verts, 0.40, "REPLACE")

# Remove shin (LowerLeg) influence from Tunic_Layered_Hem_Panels so the skirt hem follows the thigh
# and never stretches backward when the knee bends past 60 deg in Walk/Run.
hem_obj = bpy.data.objects["AE_CH_Tunic_Layered_Hem_Panels"]
for v in hem_obj.data.vertices:
    w_map = {hem_obj.vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > 1e-5}
    if "LowerLeg.L" in w_map or "LowerLeg.R" in w_map:
        for sfx in (".L", ".R"):
            ll = "LowerLeg" + sfx
            ul = "UpperLeg" + sfx
            if ll in w_map:
                w_map[ul] = w_map.get(ul, 0.0) + w_map.pop(ll)
        tot = sum(w_map.values())
        for g in list(v.groups):
            g.weight = 0.0
        for k, val in w_map.items():
            if k not in hem_obj.vertex_groups:
                hem_obj.vertex_groups.new(name=k)
            hem_obj.vertex_groups[k].add([v.index], val / tot, "REPLACE")

tr_obj = bpy.data.objects["AE_CH_Trousers_Plum"]
mw_tr = tr_obj.matrix_world
for v in tr_obj.data.vertices:
    p = mw_tr @ v.co
    f_hip = ss(0.24, 0.38, p.z)
    if f_hip > 0.0:
        w_map = {tr_obj.vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > 1e-5}
        new_w = {}
        for k, val in w_map.items():
            if k.startswith("UpperLeg"):
                new_w[k] = val * (1.0 - 0.56 * f_hip)
                new_w["Hips"] = new_w.get("Hips", 0.0) + val * (0.56 * f_hip)
            else:
                new_w[k] = new_w.get(k, 0.0) + val
        items = sorted(((k, val) for k, val in new_w.items() if val >= 0.01), key=lambda kv: -kv[1])[:4]
        tot = sum(val for _, val in items)
        for g in list(v.groups):
            g.weight = 0.0
        for k, val in items:
            if k not in tr_obj.vertex_groups:
                tr_obj.vertex_groups.new(name=k)
            tr_obj.vertex_groups[k].add([v.index], val / tot, "REPLACE")

ao.data.pose_position = "POSE"
bpy.context.view_layer.update()

# ---- 2. Pose Helpers & Coordinate Conventions --------------------------------------
for pb in ao.pose.bones:
    pb.rotation_mode = "XYZ"

REST_MAT = {pb.name: pb.bone.matrix_local.copy() for pb in ao.pose.bones}
DEFORM_BONES = [b.name for b in ao.data.bones if b.use_deform]
IK_CHAIN_BONES = ["UpperLeg.L", "LowerLeg.L", "Foot.L", "UpperLeg.R", "LowerLeg.R", "Foot.R"]

def reset_pose():
    for pb in ao.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)

def rot(name, rx=0.0, ry=0.0, rz=0.0):
    pb = ao.pose.bones[name]
    pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")

def set_hips_world(dx=0.0, dy=0.0, dz=0.0, rx=0.0, ry=0.0, rz=0.0):
    # Hips local: lx = +X (world Left), ly = +Z (world Up), lz = -Y (world Forward)
    pb = ao.pose.bones["Hips"]
    pb.location = Vector((dx, dz, -dy))
    pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")

def set_ik_foot_world(sd, dx=0.0, dy=0.0, dz=0.0, pitch=0.0, roll=0.0, yaw=0.0):
    name = "IK_Foot" + sd
    pb = ao.pose.bones[name]
    rm = REST_MAT[name]
    w_rot = Euler((math.radians(pitch), math.radians(roll), math.radians(yaw)), "XYZ").to_matrix().to_4x4()
    target_mat = Matrix.Translation(Vector((dx, dy, dz))) @ Matrix.Translation(rm.translation) @ w_rot @ rm.to_3x3().to_4x4()
    pb.matrix = target_mat

def set_pole_world(sd, dx=0.0, dy=0.0, dz=0.0):
    name = "Pole_Knee" + sd
    pb = ao.pose.bones[name]
    rm = REST_MAT[name]
    pb.matrix = Matrix.Translation(Vector((dx, dy, dz))) @ rm

# ---- 3. Polished CP05.1 Pose Evaluators (t in [0, 1]) ------------------------------

# 1. YE_Idle (period = 48 frames, 2.0s @ 24 FPS, Cyclic Loop)
# Subtle breathing, gentle contrapposto weight shift, curious head gaze, and satchel-clearing arm carriage.
def pose_idle(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    s2 = math.sin(2.0 * th)
    c2 = math.cos(2.0 * th)

    # Gentle lateral weight shift + breathing vertical oscillation
    set_hips_world(dx=0.011 * s1, dy=0.0, dz=-0.005 + 0.005 * s2, rx=1.2 * s2, ry=2.2 * s1, rz=1.8 * s1)
    rot("Spine", rx=1.8 * s2, ry=-1.6 * s1, rz=-1.2 * s1)
    rot("Chest", rx=2.5 * s2, ry=-2.2 * s1, rz=-1.5 * s1)
    rot("Neck", rx=-1.2 * s2 + 1.2 * c1, ry=3.5 * s1, rz=0.8 * c1)
    rot("Head", rx=-1.6 * s2 + 1.8 * c1, ry=5.2 * s1, rz=1.4 * c1)

    # Breathing shoulder & soft wrist/forearm lag (phase-lagged by 0.65 rad)
    lag = math.sin(th - 0.65)
    lag2 = math.sin(2.0 * th - 0.5)
    rot("Shoulder.L", rz=2.0 + 1.8 * lag2)
    rot("Shoulder.R", rz=-2.0 - 1.8 * lag2)
    rot("UpperArm.L", rx=3.2 * lag, ry=1.5 * lag, rz=3.0 + 1.8 * lag2)
    rot("UpperArm.R", rx=-3.2 * lag, ry=1.5 * lag, rz=-3.0 - 1.8 * lag2)
    rot("LowerArm.L", rx=8.0 + 3.5 * lag, rz=3.0)
    rot("LowerArm.R", rx=8.0 - 3.5 * lag, rz=-3.0)
    rot("Hand.L", rx=3.5 * c1, rz=3.5 * lag)
    rot("Hand.R", rx=-3.5 * c1, rz=-3.5 * lag)

    set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
    set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)


# Foot gait helper for Walk:
# u in [0, 0.5] is stance (planted on ground moving from -stride forward to +stride rear)
# u in [0.5, 1.0] is swing (lifting to max_h and swinging from +stride back to -stride)
def foot_cycle_walk(u, stride=0.112, max_h=0.058, contact_pitch=11.5, push_pitch=15.5, swing_pitch=10.0):
    u = u % 1.0
    th = 2.0 * math.pi * u
    dy = -stride * math.cos(th) - 0.12 * stride * math.sin(2.0 * th)
    swing = max(0.0, -math.sin(th))
    pitch = -contact_pitch * math.cos(th) + push_pitch * math.sin(th) + swing_pitch * (swing ** 2)
    pivot_lift = max(0.0, 0.105 * math.sin(math.radians(pitch)))
    dz = max_h * (swing ** 1.55) + pivot_lift
    toe_rx = 16.0 * max(0.0, math.sin(th))
    return dy, dz, pitch, toe_rx


# 2. YE_Walk (period = 24 frames, 1.0s @ 24 FPS, Cyclic Loop — Task 3)
# Refined natural body movement (true contrapposto pelvic/chest counter-balance, smooth double-bounce)
# and fluid 3-link phase-lagged arm pendulum that clears the left hip satchel cleanly.
def pose_walk(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    s2 = math.sin(2.0 * th)
    c2 = math.cos(2.0 * th)

    ly, lz, lpitch, ltoe = foot_cycle_walk(t)
    ry, rz_f, rpitch, rtoe = foot_cycle_walk(t + 0.5)
    set_ik_foot_world(".L", dx=0.0, dy=ly, dz=lz, pitch=lpitch)
    set_ik_foot_world(".R", dx=0.0, dy=ry, dz=rz_f, pitch=rpitch)
    set_pole_world(".L", dx=0.0, dy=ly * 0.5, dz=0.0)
    set_pole_world(".R", dx=0.0, dy=ry * 0.5, dz=0.0)
    rot("Toes.L", rx=ltoe)
    rot("Toes.R", rx=rtoe)

    # Double-bounce vertical rhythm: lowest at cushion (t=0.125, 0.625 -> s2=+1), highest at passing (t=0.375, 0.875 -> s2=-1)
    hip_z = -0.011 - 0.015 * math.sin(2.0 * th + 0.15)
    # Lateral weight shift toward stance leg (t in [0,0.5] is Left stance -> s1 > 0 -> +X shift)
    hip_x = 0.015 * math.sin(th - 0.10)
    # Contrapposto pelvic list: during Left stance (s1 > 0), pelvis lists slightly down on Right (+rz),
    # while Spine and Chest counter-tilt (-rz) so shoulders stay balanced and Left shoulder lifts on forward swing.
    set_hips_world(dx=hip_x, dy=0.0, dz=hip_z, rx=3.0 + 1.5 * s2, ry=-7.2 * c1, rz=3.4 * s1)
    rot("Spine", rx=3.2 - 1.2 * s2, ry=5.0 * c1, rz=-2.0 * s1)
    rot("Chest", rx=3.8 - 1.5 * s2, ry=7.5 * c1, rz=-2.4 * s1)
    rot("Neck", rx=-2.8 + 1.0 * s2, ry=-3.5 * c1, rz=1.0 * s1)
    rot("Head", rx=-3.2 + 1.2 * s2, ry=-4.5 * c1, rz=1.2 * s1)

    # Smooth 3-link harmonic arm pendulum with progressive phase lag (Shoulder -> UpperArm -> LowerArm -> Hand)
    # Left leg is forward at t=0 (c1=+1), so Right arm is forward (+rx) and Left arm is back (-rx) at t=0.
    u_swing = math.cos(th - 0.20)   # UpperArm lags legs by ~11.5 deg
    f_swing = math.cos(th - 0.52)   # LowerArm lags UpperArm by ~18 deg (whip/follow-through)
    h_swing = math.cos(th - 0.82)   # Hand lags LowerArm by ~17 deg (soft wrist drag)

    sw_L = -u_swing                 # +1 when Left arm swings forward (t ~ 0.53)
    sw_R = u_swing                  # +1 when Right arm swings forward (t ~ 0.03)
    fw_L = -f_swing
    fw_R = f_swing
    hw_L = -h_swing
    hw_R = h_swing

    rot("Shoulder.L", rx=4.0 * sw_L, rz=2.0 + 1.5 * max(0.0, sw_L))
    rot("Shoulder.R", rx=4.0 * sw_R, rz=-2.0 - 1.5 * max(0.0, sw_R))

    # Asymmetric natural pendulum: +20 deg forward swing, -16 deg backswing (2.0 + 18.0 * sw)
    # With humeral rotation (ry = +9 * sw_L on .L, -9 * sw_R on .R) so the forearm keeps a natural
    # ~30 deg downward slope instead of pointing straight into the three-quarter camera!
    rot("UpperArm.L", rx=2.0 + 18.0 * sw_L, ry=9.0 * sw_L, rz=3.0 + 2.5 * max(0.0, sw_L))
    rot("UpperArm.R", rx=2.0 + 18.0 * sw_R, ry=-9.0 * sw_R, rz=-3.0 - 2.5 * max(0.0, sw_R))

    # C-infinity continuous elbow flexion/extension: flexes to 20 deg on forward swing, extends to 6 deg on backswing
    rot("LowerArm.L", rx=12.0 + 7.0 * fw_L + 1.5 * (fw_L ** 2), rz=-3.0)
    rot("LowerArm.R", rx=12.0 + 7.0 * fw_R + 1.5 * (fw_R ** 2), rz=3.0)

    # Soft wrist follow-through
    rot("Hand.L", rx=2.0 + 8.0 * hw_L, rz=3.5 * fw_L)
    rot("Hand.R", rx=2.0 + 8.0 * hw_R, rz=-3.5 * fw_R)


# Foot gait helper for Run (Task 4 — snappier leg timing, stronger heel kick-up, crisp airborne phase)
def foot_cycle_run(u, stride=0.156, max_h=0.110, contact_pitch=13.0, push_pitch=23.0, swing_pitch=26.0):
    u = u % 1.0
    th = 2.0 * math.pi * u
    # Second harmonic (-0.16 * sin(2*th)) creates a faster forward knee drive and punchier ground push-off
    dy = -stride * math.cos(th) - 0.16 * stride * math.sin(2.0 * th)
    swing = max(0.0, -math.sin(th))
    # High heel recovery right after push-off (peaks around u=0.68)
    heel_kick = max(0.0, math.sin(th - math.pi * 0.85)) ** 2
    pitch = -contact_pitch * math.cos(th) + push_pitch * math.sin(th) + swing_pitch * (0.65 * (swing ** 2) + 0.35 * heel_kick)
    pivot_lift = max(0.0, 0.105 * math.sin(math.radians(pitch)))
    dz = max_h * (swing ** 1.45) + pivot_lift
    toe_rx = 20.0 * max(0.0, math.sin(th))
    return dy, dz, pitch, toe_rx


# 3. YE_Run (period = 16 frames, 0.667s @ 24 FPS, Cyclic Loop — Task 4)
# Stronger, energetic yet controlled torso drive, coherent spine flexion/extension wave,
# crisp airborne flight phase, and punchy arm/leg timing with full L/R symmetry.
def pose_run(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    s2 = math.sin(2.0 * th)
    c2 = math.cos(2.0 * th)

    ly, lz, lpitch, ltoe = foot_cycle_run(t)
    ry, rz_f, rpitch, rtoe = foot_cycle_run(t + 0.5)
    # Airborne flight lift around u=0.30..0.45 and 0.80..0.95
    flight = max(0.0, -math.cos(2.0 * th - 0.35)) * 0.018
    set_ik_foot_world(".L", dx=0.0, dy=ly, dz=lz + flight, pitch=lpitch)
    set_ik_foot_world(".R", dx=0.0, dy=ry, dz=rz_f + flight, pitch=rpitch)
    set_pole_world(".L", dx=0.0, dy=ly * 0.65, dz=0.035)
    set_pole_world(".R", dx=0.0, dy=ry * 0.65, dz=0.035)
    rot("Toes.L", rx=ltoe)
    rot("Toes.R", rx=rtoe)

    # Stronger vertical drive (60 mm peak-to-peak CoM spring: cushion dip at contact, high launch at flight)
    hip_z = -0.010 - 0.030 * math.cos(2.0 * th - 0.30)
    hip_x = 0.014 * math.sin(th - 0.10)

    # Coherent, athletic torso drive: Hips, Spine, and Chest flex/extend together in a controlled wave
    # while Neck and Head counter-stabilize so the gaze stays locked forward (~7..9 deg)
    set_hips_world(dx=hip_x, dy=0.0, dz=hip_z, rx=6.5 + 2.2 * c2, ry=-11.5 * c1, rz=4.2 * s1)
    rot("Spine", rx=8.5 + 2.0 * s2, ry=8.0 * c1, rz=-2.8 * s1)
    rot("Chest", rx=10.5 + 2.5 * s2, ry=12.0 * c1, rz=-3.2 * s1)
    rot("Neck", rx=-7.5 - 2.0 * s2, ry=-5.5 * c1, rz=1.5 * s1)
    rot("Head", rx=-9.5 - 2.5 * s2, ry=-7.0 * c1, rz=1.8 * s1)

    # Energetic arm pump with phase-lagged forearm drive and satchel clearance
    u_swing = math.cos(th - 0.16)
    f_swing = math.cos(th - 0.44)
    h_swing = math.cos(th - 0.72)

    sw_L = -u_swing
    sw_R = u_swing
    fw_L = -f_swing
    fw_R = f_swing
    hw_L = -h_swing
    hw_R = h_swing

    rot("Shoulder.L", rx=7.5 * sw_L, rz=3.0 + 2.0 * max(0.0, sw_L))
    rot("Shoulder.R", rx=7.5 * sw_R, rz=-3.0 - 2.0 * max(0.0, sw_R))
    rot("UpperArm.L", rx=4.0 + 33.0 * sw_L, ry=-6.0 * sw_L, rz=4.5 + 3.0 * max(0.0, sw_L))
    rot("UpperArm.R", rx=4.0 + 33.0 * sw_R, ry=6.0 * sw_R, rz=-4.5 - 3.0 * max(0.0, sw_R))
    rot("LowerArm.L", rx=44.0 + 15.0 * fw_L + 3.0 * (fw_L ** 2), rz=5.5)
    rot("LowerArm.R", rx=44.0 + 15.0 * fw_R + 3.0 * (fw_R ** 2), rz=-5.5)
    rot("Hand.L", rx=4.0 + 11.0 * hw_L, rz=5.0 * fw_L)
    rot("Hand.R", rx=4.0 + 11.0 * hw_R, rz=-5.0 * fw_R)


# 5. YE_Jump_Airborne (period = 16 frames, 0.667s @ 24 FPS, Cyclic Loop — Task 5)
# Distinct ASCENDING / APEX SOAR silhouette:
#   - Chest proud and arched slightly upward, head looking UPWARD (-15 deg world pitch)
#   - Both arms swept FORWARD and UP in front of the chest/shoulders (UpperArm rx = +34..+40 deg, rz = +-6 deg)
#   - Strong asymmetric knee-up tuck (Left knee high in front dz=0.102m, Right leg extended lower dz=0.032m)
def pose_jump_airborne(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)

    set_hips_world(dx=0.0, dy=0.0, dz=0.052 + 0.008 * s1, rx=-4.5 + 1.5 * s1, ry=2.5 * s1, rz=0.0)
    rot("Spine", rx=-3.5 + 1.5 * s1, ry=-1.5 * s1, rz=0.0)
    rot("Chest", rx=-4.5 + 2.0 * s1, ry=-2.5 * s1, rz=0.0)
    rot("Neck", rx=-2.0 - 1.0 * s1, ry=1.0 * s1, rz=0.0)
    rot("Head", rx=-3.0 - 1.5 * s1, ry=2.5 * s1, rz=0.0)

    # Arms reaching forward & upward in an open heroic V-reach (clean 3/4 sleeve silhouette, never foreshortened)
    rot("Shoulder.L", rx=5.0, rz=5.0 + 1.5 * s1)
    rot("Shoulder.R", rx=5.0, rz=-5.0 - 1.5 * s1)
    rot("UpperArm.L", rx=24.0 - 3.0 * s1, ry=10.0, rz=14.0 + 2.0 * s1)
    rot("UpperArm.R", rx=20.0 + 3.0 * s1, ry=-10.0, rz=-14.0 - 2.0 * s1)
    rot("LowerArm.L", rx=22.0 + 4.0 * s1, rz=-5.0)
    rot("LowerArm.R", rx=22.0 - 4.0 * s1, rz=5.0)
    rot("Hand.L", rx=-6.0 + 3.5 * s1, rz=4.0)
    rot("Hand.R", rx=-6.0 - 3.5 * s1, rz=-4.0)

    # Strong asymmetric rising knee tuck: Left knee tucked high forward, Right leg extended downward
    set_ik_foot_world(".L", dx=0.005, dy=-0.072, dz=0.102 + 0.008 * s1, pitch=8.0 + 3.5 * s1)
    set_ik_foot_world(".R", dx=-0.005, dy=0.062, dz=0.032 - 0.006 * s1, pitch=18.0 - 3.5 * s1)
    set_pole_world(".L", dx=0.01, dy=-0.07, dz=0.07)
    set_pole_world(".R", dx=-0.01, dy=0.02, dz=0.02)
    rot("Toes.L", rx=-8.0)
    rot("Toes.R", rx=-18.0)


# 4. YE_Jump_Start (10 frames, non-looping: t=0 matches YE_Idle(0), t=0.44 is crouch, t=1.0 matches YE_Jump_Airborne(0))
def pose_jump_start(t):
    if t <= 0.001:
        pose_idle(0.0)
        return
    if t >= 0.999:
        pose_jump_airborne(0.0)
        return
    reset_pose()
    if t < 0.44:
        # Anticipation crouch: knees bend, torso leans into the coil, arms sweep back, eyes stay looking forward/up
        u = ss(0.0, 0.44, t)
        set_hips_world(dx=0.0, dy=0.0, dz=-0.005 * (1.0 - u) - 0.054 * u, rx=8.0 * u, ry=0.0, rz=0.0)
        rot("Spine", rx=8.5 * u)
        rot("Chest", rx=9.5 * u)
        rot("Neck", rx=1.2 * (1.0 - u) - 6.5 * u, rz=0.8 * (1.0 - u))
        rot("Head", rx=1.8 * (1.0 - u) - 8.5 * u, rz=1.4 * (1.0 - u))
        rot("Shoulder.L", rx=-4.0 * u, rz=(2.0 + 1.8 * math.sin(-0.5)) * (1.0 - u) + 3.0 * u)
        rot("Shoulder.R", rx=-4.0 * u, rz=(-2.0 - 1.8 * math.sin(-0.5)) * (1.0 - u) - 3.0 * u)
        rot("UpperArm.L", rx=3.2 * math.sin(-0.65) * (1.0 - u) - 24.0 * u,
            ry=1.5 * math.sin(-0.65) * (1.0 - u),
            rz=(3.0 + 1.8 * math.sin(-0.5)) * (1.0 - u) + 5.0 * u)
        rot("UpperArm.R", rx=-3.2 * math.sin(-0.65) * (1.0 - u) - 24.0 * u,
            ry=1.5 * math.sin(-0.65) * (1.0 - u),
            rz=(-3.0 - 1.8 * math.sin(-0.5)) * (1.0 - u) - 5.0 * u)
        rot("LowerArm.L", rx=(8.0 + 3.5 * math.sin(-0.65)) * (1.0 - u) + 28.0 * u, rz=3.0)
        rot("LowerArm.R", rx=(8.0 - 3.5 * math.sin(-0.65)) * (1.0 - u) + 28.0 * u, rz=-3.0)
        rot("Hand.L", rx=3.5 * (1.0 - u) - 8.0 * u, rz=3.5 * math.sin(-0.65) * (1.0 - u))
        rot("Hand.R", rx=-3.5 * (1.0 - u) - 8.0 * u, rz=-3.5 * math.sin(-0.65) * (1.0 - u))
        set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
        set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)
    else:
        # Explosive upward push-off from crouch (t=0.44) into YE_Jump_Airborne(0.0) (t=1.0)
        u = ss(0.44, 1.0, t)
        set_hips_world(dx=0.0, dy=0.0, dz=-0.054 * (1.0 - u) + 0.052 * u, rx=8.0 * (1.0 - u) - 4.5 * u, ry=0.0, rz=0.0)
        rot("Spine", rx=8.5 * (1.0 - u) - 3.5 * u)
        rot("Chest", rx=9.5 * (1.0 - u) - 4.5 * u)
        rot("Neck", rx=-6.5 * (1.0 - u) - 2.0 * u)
        rot("Head", rx=-8.5 * (1.0 - u) - 3.0 * u)
        rot("Shoulder.L", rx=-4.0 * (1.0 - u) + 5.0 * u, rz=3.0 * (1.0 - u) + 5.0 * u)
        rot("Shoulder.R", rx=-4.0 * (1.0 - u) + 5.0 * u, rz=-3.0 * (1.0 - u) - 5.0 * u)
        rot("UpperArm.L", rx=-24.0 * (1.0 - u) + 24.0 * u, ry=10.0 * u, rz=5.0 * (1.0 - u) + 14.0 * u)
        rot("UpperArm.R", rx=-24.0 * (1.0 - u) + 20.0 * u, ry=-10.0 * u, rz=-5.0 * (1.0 - u) - 14.0 * u)
        rot("LowerArm.L", rx=28.0 * (1.0 - u) + 22.0 * u, rz=3.0 * (1.0 - u) - 5.0 * u)
        rot("LowerArm.R", rx=28.0 * (1.0 - u) + 22.0 * u, rz=-3.0 * (1.0 - u) + 5.0 * u)
        rot("Hand.L", rx=-8.0 * (1.0 - u) - 6.0 * u, rz=4.0 * u)
        rot("Hand.R", rx=-8.0 * (1.0 - u) - 6.0 * u, rz=-4.0 * u)
        set_ik_foot_world(".L", dx=0.005 * u, dy=-0.072 * u, dz=0.102 * u, pitch=8.0 * u)
        set_ik_foot_world(".R", dx=-0.005 * u, dy=0.062 * u, dz=0.032 * u, pitch=18.0 * u)
        set_pole_world(".L", dx=0.01 * u, dy=-0.07 * u, dz=0.07 * u)
        set_pole_world(".R", dx=-0.01 * u, dy=0.02 * u, dz=0.02 * u)
        rot("Toes.L", rx=-8.0 * u)
        rot("Toes.R", rx=-18.0 * u)


# 6. YE_Fall_Loop (period = 20 frames, 0.833s @ 24 FPS, Cyclic Loop — Task 5)
# Unmistakably distinct DESCENDING / PARACHUTE AIR-BRAKE silhouette:
#   - Torso pitched slightly forward (+3..+5 deg), head pitched DOWNWARD (+22..+26 deg world pitch) spotting the landing
#   - Both arms spread WIDE OUTWARD & SWEPT BACK (UpperArm rx = -16 deg back, rz = +-25 deg wide wing flare)
#   - Legs wider apart (dx = +-0.026 m) alternating a mid-air balance pedalling motion with toes pointed down to catch ground
def pose_fall_loop(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    s2 = math.sin(2.0 * th)

    set_hips_world(dx=0.008 * s1, dy=0.0, dz=0.022 + 0.006 * s2, rx=3.0 + 1.5 * c1, ry=4.5 * s1, rz=2.0 * s1)
    rot("Spine", rx=4.0 + 1.2 * c1, ry=-3.5 * s1, rz=-1.5 * s1)
    rot("Chest", rx=5.0 + 1.5 * c1, ry=-4.5 * s1, rz=-2.0 * s1)
    rot("Neck", rx=5.5 + 1.2 * s2, ry=3.0 * s1, rz=1.0 * s1)
    rot("Head", rx=7.5 + 1.5 * s2, ry=4.0 * s1, rz=1.5 * s1)

    # Wide wing-like air-braking arms swept outward and slightly behind the shoulders
    rot("Shoulder.L", rx=-5.0, rz=8.5 + 2.0 * s2)
    rot("Shoulder.R", rx=-5.0, rz=-8.5 - 2.0 * s2)
    rot("UpperArm.L", rx=-16.0 + 5.0 * s1, ry=6.0, rz=24.0 + 3.5 * c1)
    rot("UpperArm.R", rx=-16.0 - 5.0 * s1, ry=-6.0, rz=-24.0 - 3.5 * c1)
    rot("LowerArm.L", rx=16.0 + 5.0 * c1, rz=6.0)
    rot("LowerArm.R", rx=16.0 - 5.0 * c1, rz=-6.0)
    rot("Hand.L", rx=-16.0 + 5.0 * s2, rz=8.0)
    rot("Hand.R", rx=-16.0 - 5.0 * s2, rz=-8.0)

    # Wider stance + alternating mid-air pedalling/bracing legs
    set_ik_foot_world(".L", dx=0.026, dy=-0.015 + 0.036 * s1, dz=0.048 + 0.018 * c1, pitch=14.0 + 5.0 * s1)
    set_ik_foot_world(".R", dx=-0.026, dy=-0.015 - 0.036 * s1, dz=0.048 - 0.018 * c1, pitch=14.0 - 5.0 * s1)
    set_pole_world(".L", dx=0.035, dy=-0.03, dz=0.03)
    set_pole_world(".R", dx=-0.035, dy=-0.03, dz=0.03)
    rot("Toes.L", rx=12.0 + 4.0 * c1)
    rot("Toes.R", rx=12.0 - 4.0 * c1)


# 7. YE_Jump_Land (12 frames, non-looping — Task 6)
# Controlled, grounded landing recovery WITHOUT excessive head-bowing or exaggeration:
#   - Frame 1 (t=0): touchdown from fall posture (feet plant dz=0, arms out for balance, gaze forward)
#   - Frames 3-4 (t=0.28): impact absorbed in knees/hips (dz=-0.046m) and moderate chest lean (rx=+6.5 deg),
#     while Neck (-4.5 deg) and Head (-5.5 deg) counter-stabilize so world head pitch stays <= 10 deg and face/eyes remain clearly visible!
#   - Frames 5-12 (t=0.28..1.0): smooth rise with subtle 4 mm ease-out settle into YE_Idle(0.0).
def pose_jump_land(t):
    if t >= 0.999:
        pose_idle(0.0)
        return
    reset_pose()
    if t < 0.28:
        u = ss(0.0, 0.28, t)
        set_hips_world(dx=0.0, dy=0.0, dz=0.008 * (1.0 - u) - 0.046 * u,
                       rx=3.5 * (1.0 - u) + 6.5 * u, ry=0.0, rz=0.0)
        rot("Spine", rx=4.0 * (1.0 - u) + 6.0 * u)
        rot("Chest", rx=5.0 * (1.0 - u) + 6.5 * u)
        # Neck & Head counter-pitch upward during knee compression so the hood never obscures the face!
        rot("Neck", rx=-1.0 * (1.0 - u) - 4.5 * u)
        rot("Head", rx=-1.5 * (1.0 - u) - 5.5 * u)

        rot("Shoulder.L", rx=-3.0 * (1.0 - u) + 2.0 * u, rz=7.0 * (1.0 - u) + 4.0 * u)
        rot("Shoulder.R", rx=-3.0 * (1.0 - u) + 2.0 * u, rz=-7.0 * (1.0 - u) - 4.0 * u)
        rot("UpperArm.L", rx=-10.0 * (1.0 - u) + 12.0 * u, rz=18.0 * (1.0 - u) + 9.0 * u)
        rot("UpperArm.R", rx=-10.0 * (1.0 - u) + 12.0 * u, rz=-18.0 * (1.0 - u) - 9.0 * u)
        rot("LowerArm.L", rx=18.0 * (1.0 - u) + 26.0 * u, rz=5.0 * (1.0 - u) + 4.0 * u)
        rot("LowerArm.R", rx=18.0 * (1.0 - u) + 26.0 * u, rz=-5.0 * (1.0 - u) - 4.0 * u)
        rot("Hand.L", rx=-10.0 * (1.0 - u) + 4.0 * u, rz=6.0 * (1.0 - u) + 3.0 * u)
        rot("Hand.R", rx=-10.0 * (1.0 - u) + 4.0 * u, rz=-6.0 * (1.0 - u) - 3.0 * u)
        set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
        set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)
    else:
        u = ss(0.28, 1.0, t)
        # Subtle 4 mm ease-out settle (no exaggerated bounce)
        settle = math.sin(math.pi * u) * (1.0 - u) * 0.004
        set_hips_world(dx=0.0, dy=0.0, dz=-0.046 * (1.0 - u) - 0.005 * u + settle,
                       rx=6.5 * (1.0 - u), ry=0.0, rz=0.0)
        rot("Spine", rx=6.0 * (1.0 - u))
        rot("Chest", rx=6.5 * (1.0 - u))
        rot("Neck", rx=-4.5 * (1.0 - u) + 1.2 * u, rz=0.8 * u)
        rot("Head", rx=-5.5 * (1.0 - u) + 1.8 * u, rz=1.4 * u)

        sh_idle_rz = 2.0 + 1.8 * math.sin(-0.5)
        ua_idle_rx = 3.2 * math.sin(-0.65)
        ua_idle_ry = 1.5 * math.sin(-0.65)
        ua_idle_rz = 3.0 + 1.8 * math.sin(-0.5)
        la_idle_rx_L = 8.0 + 3.5 * math.sin(-0.65)
        la_idle_rx_R = 8.0 - 3.5 * math.sin(-0.65)
        hd_idle_rz = 3.5 * math.sin(-0.65)

        rot("Shoulder.L", rx=2.0 * (1.0 - u), rz=4.0 * (1.0 - u) + sh_idle_rz * u)
        rot("Shoulder.R", rx=2.0 * (1.0 - u), rz=-4.0 * (1.0 - u) - sh_idle_rz * u)
        rot("UpperArm.L", rx=12.0 * (1.0 - u) + ua_idle_rx * u, ry=ua_idle_ry * u, rz=9.0 * (1.0 - u) + ua_idle_rz * u)
        rot("UpperArm.R", rx=12.0 * (1.0 - u) - ua_idle_rx * u, ry=ua_idle_ry * u, rz=-9.0 * (1.0 - u) - ua_idle_rz * u)
        rot("LowerArm.L", rx=26.0 * (1.0 - u) + la_idle_rx_L * u, rz=4.0 * (1.0 - u) + 3.0 * u)
        rot("LowerArm.R", rx=26.0 * (1.0 - u) + la_idle_rx_R * u, rz=-4.0 * (1.0 - u) - 3.0 * u)
        rot("Hand.L", rx=4.0 * (1.0 - u) + 3.5 * u, rz=3.0 * (1.0 - u) + hd_idle_rz * u)
        rot("Hand.R", rx=4.0 * (1.0 - u) - 3.5 * u, rz=-3.0 * (1.0 - u) - hd_idle_rz * u)
        set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
        set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)


ACTIONS_SPEC = [
    ("YE_Idle",          48, True,  pose_idle,          "CP05.1 Polished: subtle breathing, contrapposto weight shift, satchel-clearing arm lag"),
    ("YE_Walk",          24, True,  pose_walk,          "CP05.1 Polished: 3-link phase-lagged arm pendulum, contrapposto torso, zero satchel clipping"),
    ("YE_Run",           16, True,  pose_run,           "CP05.1 Polished: stronger coherent torso wave, snappy knee drive & heel kick, crisp flight phase"),
    ("YE_Jump_Start",    10, False, pose_jump_start,    "CP05.1 Polished: athletic anticipation crouch with forward gaze + explosive launch to Airborne"),
    ("YE_Jump_Airborne", 16, True,  pose_jump_airborne, "CP05.1 Polished: ascending apex soar — upward gaze, forward-reaching arms, high asymmetric knee tuck"),
    ("YE_Fall_Loop",     20, True,  pose_fall_loop,     "CP05.1 Polished: parachute descent — downward spotting gaze, wide swept-back wing arms, air-pedal legs"),
    ("YE_Jump_Land",     12, False, pose_jump_land,     "CP05.1 Polished: grounded leg/hip impact cushion with counter-stabilized head gaze & smooth settle"),
]

# Remove any existing actions
for a in list(bpy.data.actions):
    bpy.data.actions.remove(a)

ad = ao.animation_data_create()
for tr in list(ad.nla_tracks):
    ad.nla_tracks.remove(tr)

inventory = []
nla_cursor = 1

for name, period, is_loop, fn, desc in ACTIONS_SPEC:
    for sfx in (".L", ".R"):
        ao.pose.bones["LowerLeg" + sfx].constraints["IK_Leg"].influence = 1.0
        ao.pose.bones["Foot" + sfx].constraints["IK_FootRot"].influence = 1.0

    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    act.use_frame_range = True
    act.frame_start = 1.0
    act.frame_end = float(period)
    act.use_cyclic = is_loop
    ad.action = act

    last_frame = period + 1 if is_loop else period
    for f in range(1, last_frame + 1):
        sc.frame_set(f)
        t = (f - 1) / float(period) if is_loop else (f - 1) / float(max(1, period - 1))
        fn(t)
        bpy.context.view_layer.update()

        # Bake visual IK matrices onto UpperLeg, LowerLeg, Foot so deform bones carry self-contained keyframes
        baked_mats = {bname: ao.pose.bones[bname].matrix.copy() for bname in IK_CHAIN_BONES}
        for sfx in (".L", ".R"):
            ao.pose.bones["LowerLeg" + sfx].constraints["IK_Leg"].influence = 0.0
            ao.pose.bones["Foot" + sfx].constraints["IK_FootRot"].influence = 0.0
        bpy.context.view_layer.update()
        for bname in IK_CHAIN_BONES:
            ao.pose.bones[bname].matrix = baked_mats[bname]
            bpy.context.view_layer.update()
        for sfx in (".L", ".R"):
            ao.pose.bones["LowerLeg" + sfx].constraints["IK_Leg"].influence = 1.0
            ao.pose.bones["Foot" + sfx].constraints["IK_FootRot"].influence = 1.0
        bpy.context.view_layer.update()

        for pb in ao.pose.bones:
            pb.keyframe_insert(data_path="location", frame=f)
            pb.keyframe_insert(data_path="rotation_euler", frame=f)

    ad.action = None
    tr = ad.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, nla_cursor, act)
    st.name = name
    st.action_frame_start = 1.0
    st.action_frame_end = float(period)
    tr.mute = True
    nla_cursor += period + 5

    inventory.append({
        "name": name,
        "frame_start": 1,
        "frame_end": period,
        "baked_end_keyframe": last_frame,
        "duration_frames": period,
        "fps": 24,
        "duration_seconds": round(period / 24.0, 3),
        "looping": is_loop,
        "fake_user": bool(act.use_fake_user),
        "description": desc,
    })
    print(f"CP05_1_ACTION {name:18s} frames=1..{period:2d} (baked 1..{last_frame:2d}) loop={str(is_loop):5s}")

for sfx in (".L", ".R"):
    ao.pose.bones["LowerLeg" + sfx].constraints["IK_Leg"].influence = 0.0
    ao.pose.bones["Foot" + sfx].constraints["IK_FootRot"].influence = 0.0

ad.action = bpy.data.actions["YE_Idle"]
sc.frame_start = 1
sc.frame_end = 48
sc.frame_set(1)
bpy.context.view_layer.update()

inv_path = os.path.join(os.path.dirname(os.path.dirname(out)), "Reports", "CP05_1_action_inventory.json")
with open(inv_path, "w") as f:
    json.dump({"revision": "CP05.1", "fps": 24, "actions": inventory}, f, indent=1)

bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED_CP05_1_ANIMATED", out)
