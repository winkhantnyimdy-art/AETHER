import bpy
p = r"C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Forest\AE_FOR_AncientTwistedTree_v001.blend"
bpy.ops.wm.open_mainfile(filepath=p)

def walk(lc, depth=0):
    print("  "*depth + f"LC {lc.name}: exclude={lc.exclude} holdout={lc.holdout} indirect={lc.indirect_only} hide_vp={lc.collection.hide_viewport} hide_render={lc.collection.hide_render}")
    for ch in lc.children: walk(ch, depth+1)

walk(bpy.context.view_layer.layer_collection)
obj = bpy.data.objects["AE_FOR_AncientTwistedTree"]
print("users_collection:", [c.name for c in obj.users_collection])

# Fix: enable everything, then evaluate
def enable_all(lc):
    lc.exclude = False
    lc.holdout = False
    lc.indirect_only = False
    lc.collection.hide_viewport = False
    lc.collection.hide_render = False
    for ch in lc.children: enable_all(ch)
enable_all(bpy.context.view_layer.layer_collection)
for o in bpy.data.objects:
    o.hide_viewport = False
    o.hide_render = False
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev = obj.evaluated_get(dg)
m = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True)
print("AFTER ENABLE verts:", len(m.vertices))
