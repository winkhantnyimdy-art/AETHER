import bpy
p = r"C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Forest\AE_FOR_AncientTwistedTree_v001.blend"
bpy.ops.wm.open_mainfile(filepath=p)
obj = bpy.data.objects["AE_FOR_AncientTwistedTree"]
print("mods:", [(m.name, m.type, m.show_viewport) for m in obj.modifiers])
print("hide:", obj.hide_viewport, obj.hide_render)
# pattern A: fresh open then immediately evaluate
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
m = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True)
print("A fresh-open verts:", len(m.vertices))
bpy.data.meshes.remove(m)
# pattern B: update then evaluate (what export script does)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
m = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True)
print("B update-then verts:", len(m.vertices))
bpy.data.meshes.remove(m)
# pattern C: simulate prior exports (deselect ops) then evaluate
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
m = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True)
print("C deselect-update verts:", len(m.vertices))
bpy.data.meshes.remove(m)
