# CP05.1 Task 14 — Render Actual Animation Preview Videos (.mp4 H.264 @ 24 FPS)
# Renders all 146 unique frames across the 7 polished Actions in EEVEE (512x512) with HUD stamp,
# then encodes looped individual .mp4 preview videos, a chained full jump sequence .mp4,
# and a master all-animations showcase .mp4 via Blender 5.2 Video Sequencer (FFMPEG/MPEG4/H264).
import bpy, sys, os, json

args = sys.argv[sys.argv.index("--") + 1:]
out_dir, report_path = args[0], args[1]
frames_dir = os.path.join(out_dir, "_frames")
os.makedirs(frames_dir, exist_ok=True)

ao = bpy.data.objects["YE_Armature"]
sc = bpy.context.scene
ad = ao.animation_data
for tr in ad.nla_tracks:
    tr.mute = True

# Configure EEVEE 512x512 PNG frame rendering with clean HUD stamp
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 512
sc.render.resolution_y = 512
sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.render.image_settings.media_type = "IMAGE"
sc.render.image_settings.file_format = "PNG"
try:
    sc.eevee.taa_render_samples = 12
except Exception:
    pass

sc.render.use_stamp = True
sc.render.use_stamp_date = False
sc.render.use_stamp_time = False
sc.render.use_stamp_render_time = False
sc.render.use_stamp_frame = True
sc.render.use_stamp_frame_range = False
sc.render.use_stamp_memory = False
sc.render.use_stamp_hostname = False
sc.render.use_stamp_camera = False
sc.render.use_stamp_lens = False
sc.render.use_stamp_scene = False
sc.render.use_stamp_marker = False
sc.render.use_stamp_filename = False
sc.render.use_stamp_note = True
sc.render.stamp_font_size = 15
sc.render.stamp_background = (0.06, 0.07, 0.10, 0.82)
sc.render.stamp_foreground = (0.94, 0.96, 0.98, 1.0)

CLIPS = [
    ("YE_Idle",          48, True,  "CAM_01_Front",        "CP05.1 | YE_Idle (Loop 48f @ 24fps)"),
    ("YE_Walk",          24, True,  "CAM_05_ThreeQuarter", "CP05.1 | YE_Walk (Loop 24f @ 24fps)"),
    ("YE_Run",           16, True,  "CAM_03_Left",         "CP05.1 | YE_Run (Loop 16f @ 24fps)"),
    ("YE_Jump_Start",    10, False, "CAM_05_ThreeQuarter", "CP05.1 | YE_Jump_Start (Once 10f)"),
    ("YE_Jump_Airborne", 16, True,  "CAM_05_ThreeQuarter", "CP05.1 | YE_Jump_Airborne (Ascend/Apex 16f)"),
    ("YE_Fall_Loop",     20, True,  "CAM_05_ThreeQuarter", "CP05.1 | YE_Fall_Loop (Descent/Brake 20f)"),
    ("YE_Jump_Land",     12, False, "CAM_05_ThreeQuarter", "CP05.1 | YE_Jump_Land (Recovery 12f)"),
]

# Also render 24 frames of YE_Idle from CAM_05_ThreeQuarter for seamless camera continuity in the chained Jump Sequence video
rendered_map = {}

for name, period, is_loop, cam, note in CLIPS:
    act = bpy.data.actions[name]
    ad.action = act
    slots = [s for s in act.slots]
    if slots:
        ad.action_slot = slots[0]
    sc.camera = bpy.data.objects[cam]
    sc.render.stamp_note_text = note
    flist = []
    for f in range(1, period + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        fn = f"{name}_f{f:03d}.png"
        fp = os.path.join(frames_dir, fn)
        sc.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        flist.append(fn)
    rendered_map[name] = flist
    print(f"RENDERED_FRAMES {name:18s} count={len(flist)}")

# Render 24 frames of YE_Idle from CAM_05_ThreeQuarter for the chained Jump Sequence bookends
act_idle = bpy.data.actions["YE_Idle"]
ad.action = act_idle
if act_idle.slots:
    ad.action_slot = act_idle.slots[0]
sc.camera = bpy.data.objects["CAM_05_ThreeQuarter"]
sc.render.stamp_note_text = "CP05.1 | YE_Idle -> Jump Sequence (24fps)"
idle_3q = []
for f in range(1, 25):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    fn = f"YE_Idle_3Q_f{f:03d}.png"
    fp = os.path.join(frames_dir, fn)
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    idle_3q.append(fn)
rendered_map["YE_Idle_3Q"] = idle_3q
print("RENDERED_FRAMES YE_Idle_3Q         count=", len(idle_3q))

# ---- Encode .mp4 H.264 Videos in Clean VSE Scene -----------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x = 512
sc.render.resolution_y = 512
sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.render.use_sequencer = True
sc.render.use_stamp = False
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.media_type = "VIDEO"
sc.render.image_settings.file_format = "FFMPEG"
sc.render.ffmpeg.format = "MPEG4"
sc.render.ffmpeg.codec = "H264"
sc.render.ffmpeg.constant_rate_factor = "HIGH"
sc.render.ffmpeg.ffmpeg_preset = "GOOD"
sc.sequence_editor_create()
se = sc.sequence_editor

def encode_mp4(video_filename, frame_filenames, desc):
    for s in list(se.strips):
        se.strips.remove(s)
    first_path = os.path.join(frames_dir, frame_filenames[0])
    st = se.strips.new_image("clip", first_path, 1, 1)
    for fn in frame_filenames[1:]:
        st.elements.append(fn)
    sc.frame_start = 1
    sc.frame_end = len(frame_filenames)
    out_mp4 = os.path.join(out_dir, video_filename)
    if os.path.exists(out_mp4):
        os.remove(out_mp4)
    sc.render.filepath = out_mp4
    bpy.ops.render.render(animation=True)
    sz = os.path.getsize(out_mp4) if os.path.exists(out_mp4) else 0
    print(f"ENCODED_VIDEO {video_filename:44s} frames={len(frame_filenames):3d} size={sz} bytes")
    return {
        "video": video_filename,
        "path": out_mp4,
        "frames": len(frame_filenames),
        "duration_seconds": round(len(frame_filenames) / 24.0, 2),
        "fps": 24,
        "resolution": "512x512",
        "codec": "H.264 (MP4)",
        "size_bytes": sz,
        "exists": os.path.exists(out_mp4) and sz > 1000,
        "description": desc,
    }

jump_chain_once = (
    rendered_map["YE_Idle_3Q"][:12] +
    rendered_map["YE_Jump_Start"] +
    rendered_map["YE_Jump_Airborne"] +
    rendered_map["YE_Fall_Loop"] +
    rendered_map["YE_Jump_Land"] +
    rendered_map["YE_Idle_3Q"][:20]
)

VIDEOS_SPEC = [
    ("YE_01_Idle_Preview.mp4",
     rendered_map["YE_Idle"] * 2,
     "YE_Idle looped 2x (96 frames, 4.0s @ 24 FPS) — Front view breathing & contrapposto weight shift"),
    ("YE_02_Walk_Preview.mp4",
     rendered_map["YE_Walk"] * 4,
     "YE_Walk looped 4x (96 frames, 4.0s @ 24 FPS) — Three-quarter view refined arm swing & satchel clearance"),
    ("YE_03_Run_Preview.mp4",
     rendered_map["YE_Run"] * 5,
     "YE_Run looped 5x (80 frames, 3.33s @ 24 FPS) — Side view energetic torso wave, knee drive & flight phase"),
    ("YE_04_Jump_Airborne_Preview.mp4",
     rendered_map["YE_Jump_Airborne"] * 4,
     "YE_Jump_Airborne looped 4x (64 frames, 2.67s @ 24 FPS) — Ascending/apex soar posture with upward gaze"),
    ("YE_05_Fall_Loop_Preview.mp4",
     rendered_map["YE_Fall_Loop"] * 4,
     "YE_Fall_Loop looped 4x (80 frames, 3.33s @ 24 FPS) — Parachute descent posture with wide wing arms & downward gaze"),
    ("YE_06_Jump_Full_Sequence_Preview.mp4",
     jump_chain_once * 2,
     "Continuous chained Jump Sequence (Idle -> Jump_Start -> Airborne -> Fall_Loop -> Jump_Land -> Idle) looped 2x (180 frames, 7.5s)"),
    ("AETHER_CP05_1_AllAnimations_Showcase.mp4",
     (rendered_map["YE_Idle"] * 2 +
      rendered_map["YE_Walk"] * 3 +
      rendered_map["YE_Run"] * 4 +
      jump_chain_once * 2),
     "Complete CP05.1 Showcase Reel combining Idle, Walk, Run, and Full Jump Sequence (412 frames, 17.17s @ 24 FPS)"),
]

video_manifest = []
for vname, fns, desc in VIDEOS_SPEC:
    info = encode_mp4(vname, fns, desc)
    video_manifest.append(info)

all_ok = all(v["exists"] for v in video_manifest)
with open(report_path, "w") as f:
    json.dump({"revision": "CP05.1", "pass": all_ok, "videos": video_manifest}, f, indent=1)
print("CP05_1_VIDEO_RENDER", "PASS" if all_ok else "FAIL", "count=", len(video_manifest))
