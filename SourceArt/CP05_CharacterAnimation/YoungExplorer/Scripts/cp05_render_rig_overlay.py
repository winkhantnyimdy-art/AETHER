# CP05 X-ray skeleton overlay renders (Workbench). Builds TEMPORARY bone proxy meshes; never saves.
# Usage: blender <file.blend> --background --python cp05_render_rig_overlay.py -- <out_dir> <prefix>
import bpy, sys, os, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(__file__))
import cp05_common as C

out_dir, prefix = sys.argv[sys.argv.index("--") + 1:][:2]
ao = bpy.data.objects["YE_Armature"]
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()

def octa(name, head, tail, color, radius_scale=0.12):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    axis = tail - head
    L = axis.length
    y = axis.normalized()
    x = y.orthogonal().normalized()
    z = y.cross(x)
    r = L * radius_scale
    mid = head + y * (L * 0.2)
    vs = [bm.verts.new(head), bm.verts.new(tail)]
    ring = [bm.verts.new(mid + (x * a + z * b) * r) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    for i in range(4):
        bm.faces.new((vs[0], ring[i], ring[(i + 1) % 4]))
        bm.faces.new((vs[1], ring[(i + 1) % 4], ring[i]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.color = color
    sc.collection.objects.link(ob)
    return ob

for pb in ao.pose.bones:
    h = ao.matrix_world @ pb.head; t = ao.matrix_world @ pb.tail
    if pb.bone.use_deform:
        col = (0.1, 0.35, 1.0, 1) if pb.name.endswith(".L") else (1.0, 0.15, 0.1, 1) if pb.name.endswith(".R") else (1.0, 0.85, 0.1, 1)
    else:
        col = (0.1, 0.9, 0.3, 1)
    octa("TMP_" + pb.name, h, t, col)

for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith(("AE_CH_", "PREVIEW_")):
        o.color = (0.8, 0.8, 0.8, 1)
    if o.name == "PREVIEW_Ground":
        o.hide_render = True

sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "OBJECT"
sh.show_xray = True
sh.xray_alpha = 0.35
sc.render.resolution_x = sc.render.resolution_y = 640
sc.render.image_settings.file_format = "PNG"
files = C.render_views(out_dir, prefix, {"Front": "CAM_01_Front", "Left": "CAM_03_Left", "ThreeQuarter": "CAM_05_ThreeQuarter"})
print("OVERLAY_RENDERS", len(files))
