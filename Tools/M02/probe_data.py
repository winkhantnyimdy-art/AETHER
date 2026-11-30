import bpy
p = r"C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Forest\AE_FOR_AncientTwistedTree_v001.blend"
bpy.ops.wm.open_mainfile(filepath=p)
obj = bpy.data.objects["AE_FOR_AncientTwistedTree"]
print("type:", obj.type, "| data:", type(obj.data).__name__)
print("data verts:", len(obj.data.vertices), "polys:", len(obj.data.polygons))
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
print("eval name:", ev.name, "| same as orig:", ev == obj)
try:
    me = ev.to_mesh()
    print("to_mesh verts:", len(me.vertices) if me else None)
    ev.to_mesh_clear()
except Exception as e:
    print("to_mesh error:", e)
print("original in depsgraph:", obj.original.name)
print("matrix:", [tuple(r) for r in obj.matrix_world])
# Compare with a working library object type (e.g., island from other file would differ); try second mesh object in same file
for other in bpy.data.objects:
    if other.type == "MESH" and other != obj:
        ev2 = other.evaluated_get(dg)
        m2 = bpy.data.meshes.new_from_object(ev2)
        print("other:", other.name, "verts:", len(m2.vertices))
        bpy.data.meshes.remove(m2)
