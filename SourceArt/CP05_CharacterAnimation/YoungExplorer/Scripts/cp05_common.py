# Shared helpers for CP05 scripts (imported via sys.path).
import bpy, os

CAMS = {
    "Front": "CAM_01_Front",
    "Back": "CAM_02_Back",
    "Left": "CAM_03_Left",
    "ThreeQuarter": "CAM_05_ThreeQuarter",
    "RearThreeQuarter": "CAM_07_RearThreeQuarter",
}


def setup_render(res=640, samples=16):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    return sc


def render_cam(cam_name, path):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[cam_name]
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return os.path.exists(path)


def render_views(out_dir, prefix, views=None, frame=None):
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(frame)
    done = []
    for label, cam in (views or CAMS).items():
        p = os.path.join(out_dir, f"{prefix}_{label}.png")
        if render_cam(cam, p):
            done.append(p)
    return done
