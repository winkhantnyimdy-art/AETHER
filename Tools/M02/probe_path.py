import bpy
p = r"C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP01_C\production\AETHER_CP01_C_AssetLibrary_v002.blend"
bpy.ops.wm.open_mainfile(filepath=p)
for name in ["AE_EXP_Path_Straight", "AE_EXP_Path_Single", "AE_EXP_Path_Curve", "AE_EXP_WoodenBridge_6m"]:
    obj = bpy.data.objects[name]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    m = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True)
    print(f"{name}: hide_v={obj.hide_viewport} hide_r={obj.hide_render} verts={len(m.vertices) if m else None} mods={[mo.name+':'+mo.type for mo in obj.modifiers]}")
    if m: bpy.data.meshes.remove(m)
    # also try without preserve flag
    m2 = bpy.data.meshes.new_from_object(ev)
    print(f"   nopreserve: verts={len(m2.vertices) if m2 else None}")
    if m2: bpy.data.meshes.remove(m2)
