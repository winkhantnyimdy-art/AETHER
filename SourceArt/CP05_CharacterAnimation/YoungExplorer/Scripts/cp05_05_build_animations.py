# CP05-05 & CP05-06 Build all 7 locomotion & jump Actions, bake deform bones,
# organize NLA strips, and save Production/AETHER_CP05_YoungExplorer_v003_Animated.blend.
import bpy, sys, os, math, json
from mathutils import Vector, Euler, Matrix

out = sys.argv[sys.argv.index("--") + 1]
if os.path.exists(out):
    os.remove(out)

ao = bpy.data.objects["YE_Armature"]
sc = bpy.context.scene
sc.render.fps = 24

# Ensure all pose bones use XYZ Euler so F-curves are clean and readable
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
    # Hips local: lx = +X (world X), ly = +Z (world Z), lz = -Y (world -Y)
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

def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)

# ---- Pose Evaluators (t in [0, 1]) -------------------------------------------------
# 1. YE_Idle (period = 48 frames, 2.0s @ 24 FPS)
def pose_idle(t):
     reset_pose()
     th = 2.0 * math.pi * t
     s1 = math.sin(th)
     c1 = math.cos(th)
     s2 = math.sin(2.0 * th)
     # Subtle weight shift + breathing
     set_hips_world(dx=0.010 * s1, dy=0.0, dz=-0.004 + 0.005 * s2, rx=1.2 * s2, ry=2.0 * s1, rz=-1.6 * s1)
     rot("Spine", rx=1.8 * s2, ry=-1.5 * s1, rz=1.2 * s1)
     rot("Chest", rx=2.4 * s2, ry=-2.0 * s1, rz=1.4 * s1)
     rot("Neck", rx=-1.0 * s2 + 1.5 * c1, ry=3.5 * s1, rz=-1.0 * c1)
     rot("Head", rx=-1.5 * s2 + 2.0 * c1, ry=5.0 * s1, rz=-2.0 * c1)
     # Breathing shoulder & arm follow-through (phase-lagged by 0.6 rad)
     lag = math.sin(th - 0.6)
     rot("Shoulder.L", rz=2.2 * s2)
     rot("Shoulder.R", rz=-2.2 * s2)
     rot("UpperArm.L", rx=3.0 * lag, rz=2.5 * s2)
     rot("UpperArm.R", rx=-3.0 * lag, rz=-2.5 * s2)
     rot("LowerArm.L", rx=6.0 + 3.5 * lag, rz=-3.0)
     rot("LowerArm.R", rx=6.0 - 3.5 * lag, rz=3.0)
     rot("Hand.L", rx=3.0 * c1, rz=4.0 * lag)
     rot("Hand.R", rx=-3.0 * c1, rz=-4.0 * lag)
     set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
     set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)

# Helper for foot gait trajectory over phase u in [0, 1):
# u in [0, 0.5] is stance (foot planted on ground dz=0, moving from forward -stride to rear +stride)
# u in [0.5, 1.0] is swing (lifting to max_h and swinging from +stride back to -stride)
def foot_cycle(u, stride, max_h, contact_pitch, push_pitch, swing_pitch):
    u = u % 1.0
    th = 2.0 * math.pi * u
    dy = -stride * math.cos(th) - 0.12 * stride * math.sin(2.0 * th)
    swing = max(0.0, -math.sin(th))
    # Foot pitch: heel strike at u=0 (-contact_pitch = toe up), push-off at u=0.25..0.5 (+push_pitch = toe down)
    pitch = -contact_pitch * math.cos(th) + push_pitch * math.sin(th) + swing_pitch * (swing ** 2)
    # Pivot around ball of foot when pitching toe-down (pitch > 0) so ball/sole never penetrates z < 0
    pivot_lift = max(0.0, 0.105 * math.sin(math.radians(pitch)))
    dz = max_h * (swing ** 1.6) + pivot_lift
    toe_rx = 16.0 * max(0.0, math.sin(th))
    return dy, dz, pitch, toe_rx

# 2. YE_Walk (period = 24 frames, 1.0s @ 24 FPS)
def pose_walk(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    s2 = math.sin(2.0 * th)
    c2 = math.cos(2.0 * th)
    # Left leg at phase t, Right leg at phase (t + 0.5)
    ly, lz, lpitch, ltoe = foot_cycle(t, stride=0.105, max_h=0.055, contact_pitch=10.0, push_pitch=14.0, swing_pitch=10.0)
    ry, rz, rpitch, rtoe = foot_cycle(t + 0.5, stride=0.105, max_h=0.055, contact_pitch=10.0, push_pitch=14.0, swing_pitch=10.0)
    set_ik_foot_world(".L", dx=0.0, dy=ly, dz=lz, pitch=lpitch)
    set_ik_foot_world(".R", dx=0.0, dy=ry, dz=rz, pitch=rpitch)
    set_pole_world(".L", dx=0.0, dy=ly * 0.5, dz=0.0)
    set_pole_world(".R", dx=0.0, dy=ry * 0.5, dz=0.0)
    rot("Toes.L", rx=ltoe)
    rot("Toes.R", rx=rtoe)
    # Hips bounce twice per cycle (lowest right after contact at t=0.12 and 0.62, highest at passing t=0.35 and 0.85)
    hip_z = -0.012 - 0.014 * math.sin(2.0 * th + 0.3)
    hip_x = 0.014 * math.sin(th + 0.4)
    set_hips_world(dx=hip_x, dy=0.0, dz=hip_z, rx=3.5 + 1.5 * c2, ry=-6.5 * c1, rz=-3.2 * s1)
    rot("Spine", rx=3.5 - 1.2 * c2, ry=4.5 * c1, rz=2.0 * s1)
    rot("Chest", rx=4.0 - 1.5 * c2, ry=6.5 * c1, rz=2.5 * s1)
    rot("Neck", rx=-2.5 + 1.0 * c2, ry=-3.0 * c1, rz=-1.2 * s1)
    rot("Head", rx=-3.0 + 1.5 * c2, ry=-4.0 * c1, rz=-1.5 * s1)
    # Opposite arm swing: when Left leg is forward (t=0, c1=+1), Right arm is forward (+rx) and Left arm is back (-rx)
    arm_c = math.cos(th - 0.18)
    fore_c = math.cos(th - 0.42)
    rot("Shoulder.L", rx=-4.0 * arm_c, rz=-2.0)
    rot("Shoulder.R", rx=4.0 * arm_c, rz=2.0)
    rot("UpperArm.L", rx=-22.0 * arm_c, ry=4.0 * arm_c, rz=-6.0 + 3.0 * abs(arm_c))
    rot("UpperArm.R", rx=22.0 * arm_c, ry=4.0 * arm_c, rz=6.0 - 3.0 * abs(arm_c))
    rot("LowerArm.L", rx=18.0 + 14.0 * max(0.0, -fore_c), rz=-8.0)
    rot("LowerArm.R", rx=18.0 + 14.0 * max(0.0, fore_c), rz=8.0)
    rot("Hand.L", rx=-8.0 * fore_c, rz=4.0)
    rot("Hand.R", rx=8.0 * fore_c, rz=-4.0)

# 3. YE_Run (period = 16 frames, 0.667s @ 24 FPS)
def pose_run(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    s2 = math.sin(2.0 * th)
    c2 = math.cos(2.0 * th)
    ly, lz, lpitch, ltoe = foot_cycle(t, stride=0.145, max_h=0.095, contact_pitch=12.0, push_pitch=22.0, swing_pitch=24.0)
    ry, rz, rpitch, rtoe = foot_cycle(t + 0.5, stride=0.145, max_h=0.095, contact_pitch=12.0, push_pitch=22.0, swing_pitch=24.0)
    # Add brief airborne lift during flight phases (around u=0.25 and 0.75)
    flight = max(0.0, -c2) * 0.015
    set_ik_foot_world(".L", dx=0.0, dy=ly, dz=lz + flight, pitch=lpitch)
    set_ik_foot_world(".R", dx=0.0, dy=ry, dz=rz + flight, pitch=rpitch)
    set_pole_world(".L", dx=0.0, dy=ly * 0.6, dz=0.03)
    set_pole_world(".R", dx=0.0, dy=ry * 0.6, dz=0.03)
    rot("Toes.L", rx=ltoe * 1.2)
    rot("Toes.R", rx=rtoe * 1.2)
    hip_z = -0.010 - 0.026 * c2
    hip_x = 0.012 * s1
    set_hips_world(dx=hip_x, dy=0.0, dz=hip_z, rx=7.0 + 3.0 * s2, ry=-10.0 * c1, rz=-4.5 * s1)
    rot("Spine", rx=8.0 - 2.0 * s2, ry=7.0 * c1, rz=3.0 * s1)
    rot("Chest", rx=10.0 - 2.5 * s2, ry=10.0 * c1, rz=3.5 * s1)
    rot("Neck", rx=-6.0 + 1.5 * s2, ry=-4.5 * c1, rz=-1.5 * s1)
    rot("Head", rx=-8.0 + 2.0 * s2, ry=-6.0 * c1, rz=-2.0 * s1)
    arm_c = math.cos(th - 0.15)
    fore_c = math.cos(th - 0.35)
    rot("Shoulder.L", rx=-7.0 * arm_c, rz=-3.0)
    rot("Shoulder.R", rx=7.0 * arm_c, rz=3.0)
    rot("UpperArm.L", rx=-32.0 * arm_c, ry=6.0 * arm_c, rz=-4.0 + 5.0 * abs(arm_c))
    rot("UpperArm.R", rx=32.0 * arm_c, ry=6.0 * arm_c, rz=4.0 - 5.0 * abs(arm_c))
    rot("LowerArm.L", rx=38.0 + 18.0 * max(0.0, -fore_c), rz=-12.0)
    rot("LowerArm.R", rx=38.0 + 18.0 * max(0.0, fore_c), rz=12.0)
    rot("Hand.L", rx=-10.0 * fore_c, rz=6.0)
    rot("Hand.R", rx=10.0 * fore_c, rz=-6.0)

# Shared takeoff apex pose (used at end of YE_Jump_Start t=1.0 AND start of YE_Jump_Airborne t=0.0)
def pose_jump_airborne(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    # At t=0: s1=0, c1=1 -> exact takeoff handoff pose
    set_hips_world(dx=0.0, dy=0.0, dz=0.045 + 0.008 * s1, rx=-4.0 + 2.0 * s1, ry=2.0 * s1, rz=0.0)
    rot("Spine", rx=-3.0 + 2.0 * s1, ry=0.0, rz=0.0)
    rot("Chest", rx=-4.0 + 2.5 * s1, ry=-2.0 * s1, rz=0.0)
    rot("Neck", rx=3.0 - 1.5 * s1, ry=0.0, rz=0.0)
    rot("Head", rx=4.0 - 2.0 * s1, ry=3.0 * s1, rz=0.0)
    rot("Shoulder.L", rz=5.0 + 2.0 * s1)
    rot("Shoulder.R", rz=-5.0 - 2.0 * s1)
    rot("UpperArm.L", rx=20.0 - 4.0 * s1, rz=14.0 + 3.0 * s1)
    rot("UpperArm.R", rx=16.0 + 4.0 * s1, rz=-14.0 - 3.0 * s1)
    rot("LowerArm.L", rx=26.0 + 5.0 * s1, rz=-8.0)
    rot("LowerArm.R", rx=26.0 - 5.0 * s1, rz=8.0)
    rot("Hand.L", rx=-8.0 + 4.0 * s1, rz=5.0)
    rot("Hand.R", rx=-8.0 - 4.0 * s1, rz=-5.0)
    # Asymmetric charming jump tuck: Left knee higher forward, Right foot trailing slightly
    set_ik_foot_world(".L", dx=0.0, dy=-0.055, dz=0.080 + 0.008 * s1, pitch=10.0 + 4.0 * s1)
    set_ik_foot_world(".R", dx=0.0, dy=0.050, dz=0.055 - 0.006 * s1, pitch=14.0 - 4.0 * s1)
    set_pole_world(".L", dx=0.0, dy=-0.06, dz=0.06)
    set_pole_world(".R", dx=0.0, dy=0.02, dz=0.03)
    rot("Toes.L", rx=-10.0)
    rot("Toes.R", rx=-15.0)

# 4. YE_Jump_Start (10 frames, non-looping: t=0 matches Idle, t=0.45 is deep squat, t=1.0 matches YE_Jump_Airborne(0))
def pose_jump_start(t):
    if t <= 0.001:
        pose_idle(0.0)
        return
    if t >= 0.999:
        pose_jump_airborne(0.0)
        return
    reset_pose()
    # Two-segment smooth interpolation: [0..0.45] anticipation squat, [0.45..1.0] explosive launch to airborne(0)
    if t < 0.45:
        u = ss(0.0, 0.45, t)
        set_hips_world(dx=0.0, dy=0.0, dz=-0.004 * (1 - u) - 0.062 * u, rx=10.0 * u, ry=2.0 * (1 - u), rz=-1.6 * (1 - u))
        rot("Spine", rx=11.0 * u)
        rot("Chest", rx=13.0 * u)
        rot("Neck", rx=-6.0 * u)
        rot("Head", rx=-8.0 * u)
        rot("Shoulder.L", rz=-4.0 * u)
        rot("Shoulder.R", rz=4.0 * u)
        rot("UpperArm.L", rx=-26.0 * u, rz=-8.0 * u)
        rot("UpperArm.R", rx=-26.0 * u, rz=8.0 * u)
        rot("LowerArm.L", rx=6.0 + 26.0 * u, rz=-6.0)
        rot("LowerArm.R", rx=6.0 + 26.0 * u, rz=6.0)
        set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
        set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)
    else:
        u = ss(0.45, 1.0, t)
        set_hips_world(dx=0.0, dy=0.0, dz=-0.062 * (1 - u) + 0.045 * u, rx=10.0 * (1 - u) - 4.0 * u, ry=0.0, rz=0.0)
        rot("Spine", rx=11.0 * (1 - u) - 3.0 * u)
        rot("Chest", rx=13.0 * (1 - u) - 4.0 * u)
        rot("Neck", rx=-6.0 * (1 - u) + 3.0 * u)
        rot("Head", rx=-8.0 * (1 - u) + 4.0 * u)
        rot("Shoulder.L", rz=-4.0 * (1 - u) + 5.0 * u)
        rot("Shoulder.R", rz=4.0 * (1 - u) - 5.0 * u)
        rot("UpperArm.L", rx=-26.0 * (1 - u) + 20.0 * u, rz=-8.0 * (1 - u) + 14.0 * u)
        rot("UpperArm.R", rx=-26.0 * (1 - u) + 16.0 * u, rz=8.0 * (1 - u) - 14.0 * u)
        rot("LowerArm.L", rx=32.0 * (1 - u) + 26.0 * u, rz=-6.0 * (1 - u) - 8.0 * u)
        rot("LowerArm.R", rx=32.0 * (1 - u) + 26.0 * u, rz=6.0 * (1 - u) + 8.0 * u)
        rot("Hand.L", rx=-8.0 * u, rz=5.0 * u)
        rot("Hand.R", rx=-8.0 * u, rz=-5.0 * u)
        set_ik_foot_world(".L", dx=0.0, dy=-0.055 * u, dz=0.080 * u, pitch=10.0 * u)
        set_ik_foot_world(".R", dx=0.0, dy=0.050 * u, dz=0.055 * u, pitch=14.0 * u)
        set_pole_world(".L", dx=0.0, dy=-0.06 * u, dz=0.06 * u)
        set_pole_world(".R", dx=0.0, dy=0.02 * u, dz=0.03 * u)
        rot("Toes.L", rx=-10.0 * u)
        rot("Toes.R", rx=-15.0 * u)

# 6. YE_Fall_Loop (period = 20 frames, 0.833s @ 24 FPS, Cyclic Loop)
def pose_fall_loop(t):
    reset_pose()
    th = 2.0 * math.pi * t
    s1 = math.sin(th)
    c1 = math.cos(th)
    s2 = math.sin(2.0 * th)
    # Falling posture: torso slightly arched back, head looking down toward landing, arms flared high for balance, legs pedalling
    set_hips_world(dx=0.008 * s1, dy=0.0, dz=0.025 + 0.008 * s2, rx=-5.0 + 2.0 * c1, ry=4.0 * s1, rz=-2.5 * s1)
    rot("Spine", rx=-4.0 + 1.5 * c1, ry=-3.0 * s1, rz=2.0 * s1)
    rot("Chest", rx=-5.0 + 2.0 * c1, ry=-4.0 * s1, rz=2.5 * s1)
    rot("Neck", rx=8.0 + 1.5 * s2, ry=3.0 * s1, rz=-1.5 * s1)
    rot("Head", rx=11.0 + 2.0 * s2, ry=4.0 * s1, rz=-2.0 * s1)
    rot("Shoulder.L", rz=7.0 + 2.0 * s2)
    rot("Shoulder.R", rz=-7.0 - 2.0 * s2)
    rot("UpperArm.L", rx=-6.0 + 6.0 * s1, rz=18.0 + 4.0 * c1)
    rot("UpperArm.R", rx=-6.0 - 6.0 * s1, rz=-18.0 - 4.0 * c1)
    rot("LowerArm.L", rx=22.0 + 6.0 * c1, rz=-10.0)
    rot("LowerArm.R", rx=22.0 - 6.0 * c1, rz=10.0)
    rot("Hand.L", rx=-12.0 + 5.0 * s2, rz=8.0)
    rot("Hand.R", rx=-12.0 - 5.0 * s2, rz=-8.0)
    set_ik_foot_world(".L", dx=0.0, dy=-0.025 + 0.025 * s1, dz=0.050 + 0.018 * c1, pitch=12.0 + 5.0 * s1)
    set_ik_foot_world(".R", dx=0.0, dy=0.025 - 0.025 * s1, dz=0.050 - 0.018 * c1, pitch=12.0 - 5.0 * s1)
    set_pole_world(".L", dx=0.0, dy=-0.03, dz=0.03)
    set_pole_world(".R", dx=0.0, dy=0.03, dz=0.03)
    rot("Toes.L", rx=-16.0)
    rot("Toes.R", rx=-16.0)

# 7. YE_Jump_Land (12 frames, non-looping: impact absorption -> overshoot -> Idle(0) recovery)
def pose_jump_land(t):
    if t >= 0.999:
        pose_idle(0.0)
        return
    reset_pose()
    if t < 0.30:
        # Touchdown into deep impact squat
        u = ss(0.0, 0.30, t)
        set_hips_world(dx=0.0, dy=0.0, dz=0.015 * (1 - u) - 0.068 * u, rx=12.0 * u, ry=0.0, rz=0.0)
        rot("Spine", rx=12.0 * u)
        rot("Chest", rx=14.0 * u)
        rot("Neck", rx=6.0 * (1 - u) + 8.0 * u)
        rot("Head", rx=8.0 * (1 - u) + 10.0 * u)
        rot("Shoulder.L", rz=10.0 * (1 - u) - 5.0 * u)
        rot("Shoulder.R", rz=-10.0 * (1 - u) + 5.0 * u)
        rot("UpperArm.L", rx=18.0 * u, rz=26.0 * (1 - u) + 16.0 * u)
        rot("UpperArm.R", rx=18.0 * u, rz=-26.0 * (1 - u) - 16.0 * u)
        rot("LowerArm.L", rx=26.0 + 10.0 * u, rz=-10.0)
        rot("LowerArm.R", rx=26.0 + 10.0 * u, rz=10.0)
        set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
        set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)
    else:
        # Spring recovery from impact squat to Idle(0) with slight upward overshoot around t=0.72
        u = ss(0.30, 1.0, t)
        overshoot = math.sin(math.pi * u) * (1.0 - u) * 0.018
        set_hips_world(dx=0.0, dy=0.0, dz=-0.068 * (1 - u) - 0.004 * u + overshoot,
                       rx=12.0 * (1 - u), ry=2.0 * u, rz=-1.6 * u)
        rot("Spine", rx=12.0 * (1 - u))
        rot("Chest", rx=14.0 * (1 - u))
        rot("Neck", rx=8.0 * (1 - u) + 1.5 * u)
        rot("Head", rx=10.0 * (1 - u) + 2.0 * u, rz=-2.0 * u)
        rot("Shoulder.L", rz=-5.0 * (1 - u))
        rot("Shoulder.R", rz=5.0 * (1 - u))
        rot("UpperArm.L", rx=18.0 * (1 - u) + 3.0 * math.sin(-0.6) * u, rz=16.0 * (1 - u))
        rot("UpperArm.R", rx=18.0 * (1 - u) - 3.0 * math.sin(-0.6) * u, rz=-16.0 * (1 - u))
        rot("LowerArm.L", rx=36.0 * (1 - u) + (6.0 + 3.5 * math.sin(-0.6)) * u, rz=-10.0 * (1 - u) - 3.0 * u)
        rot("LowerArm.R", rx=36.0 * (1 - u) + (6.0 - 3.5 * math.sin(-0.6)) * u, rz=10.0 * (1 - u) + 3.0 * u)
        rot("Hand.L", rx=3.0 * u, rz=4.0 * math.sin(-0.6) * u)
        rot("Hand.R", rx=-3.0 * u, rz=-4.0 * math.sin(-0.6) * u)
        set_ik_foot_world(".L", 0, 0, 0, 0, 0, 0)
        set_ik_foot_world(".R", 0, 0, 0, 0, 0, 0)

ACTIONS_SPEC = [
    ("YE_Idle",          48, True,  pose_idle,          "Subtle breathing, hip weight shift, head curiosity, arm lag"),
    ("YE_Walk",          24, True,  pose_walk,          "In-place 24f walk cycle: heel strike, passing lift, arm swing"),
    ("YE_Run",           16, True,  pose_run,           "In-place 16f run cycle: forward lean, flight phase, strong stride"),
    ("YE_Jump_Start",    10, False, pose_jump_start,    "Non-looping anticipation squat + explosive launch into airborne"),
    ("YE_Jump_Airborne", 16, True,  pose_jump_airborne, "Cyclic airborne hover with asymmetric knee tuck and breeze motion"),
    ("YE_Fall_Loop",     20, True,  pose_fall_loop,     "Cyclic descent loop: downward gaze, balance arms, bracing legs"),
    ("YE_Jump_Land",     12, False, pose_jump_land,     "Non-looping touchdown impact squash + overshoot recovery to Idle"),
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
    # Ensure IK constraints are enabled while evaluating and baking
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

    # For looping actions, keyframe frames 1..period+1 where frame period+1 == frame 1 (t=1.0),
    # and set export/playback range to 1..period so boundary poses and tangents match identically.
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

        # Insert keyframes on all bones
        for pb in ao.pose.bones:
            pb.keyframe_insert(data_path="location", frame=f)
            pb.keyframe_insert(data_path="rotation_euler", frame=f)

    slot = ad.action_slot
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
    print(f"ACTION {name:18s} frames=1..{period:2d} (baked 1..{last_frame:2d}) loop={str(is_loop):5s} fake_user={act.use_fake_user}")

# Leave deform bones completely driven by their baked F-curves (IK constraints muted for clean deform playback,
# preserved on the rig for future re-authoring), and set YE_Idle active on frame 1.
for sfx in (".L", ".R"):
    ao.pose.bones["LowerLeg" + sfx].constraints["IK_Leg"].influence = 0.0
    ao.pose.bones["Foot" + sfx].constraints["IK_FootRot"].influence = 0.0

ad.action = bpy.data.actions["YE_Idle"]
sc.frame_start = 1
sc.frame_end = 48
sc.frame_set(1)
bpy.context.view_layer.update()

inv_path = os.path.join(os.path.dirname(os.path.dirname(out)), "Reports", "CP05-05_action_inventory.json")
with open(inv_path, "w") as f:
    json.dump({"fps": 24, "actions": inventory}, f, indent=1)

bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
