import bpy
p = r"C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Forest\AE_FOR_AncientTwistedTree_v001.blend"
bpy.ops.wm.open_mainfile(filepath=p)
seen = set()
for mat in bpy.data.materials:
    if mat.name in seen: continue
    seen.add(mat.name)
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            inp = node.inputs["Base Color"]
            if not inp.is_linked:
                continue
            src = inp.links[0].from_node
            print("MAT", mat.name, "| src:", src.type)
            for i in src.inputs:
                if i.is_linked:
                    print("   ", i.name, "<-", i.links[0].from_node.type, i.links[0].from_node.name)
                else:
                    try:
                        v = i.default_value
                        print("   ", i.name, tuple(round(x,3) for x in v) if hasattr(v, "__len__") else round(v,3))
                    except Exception:
                        print("   ", i.name, "?")
            break
