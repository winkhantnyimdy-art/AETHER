# CP05-03 Skinning validator (read-only).
# Verifies every character mesh is skinned via Armature modifier,
# 0 unweighted vertices, <= 4 influences per vertex, normalized weights, and valid modifier stack order.
import bpy, sys, json

report_path = sys.argv[sys.argv.index("--") + 1]
R = {"checks": [], "meshes": {}, "pass": True}

def check(name, ok, detail=""):
    R["checks"].append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        R["pass"] = False
    print(("PASS " if ok else "FAIL ") + name + (" :: " + str(detail) if detail else ""))

ao = bpy.data.objects.get("YE_Armature")
check("armature exists", ao is not None)
deform_set = {b.name for b in ao.data.bones if b.use_deform}

chars = sorted([o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("AE_CH_")], key=lambda x: x.name)
check("character mesh count == 33", len(chars) == 33, len(chars))

detached = []
unweighted_total = 0
over4_total = 0
unnorm_total = 0
non_deform_vg = []
mod_order_bad = []

for o in chars:
    arm_mods = [m for m in o.modifiers if m.type == "ARMATURE" and m.object == ao]
    if not arm_mods or o.parent != ao:
        detached.append(o.name)
        continue
    mtypes = [m.type for m in o.modifiers]
    arm_i = mtypes.index("ARMATURE")
    if ("SUBSURF" in mtypes and arm_i > mtypes.index("SUBSURF")) or \
       ("SOLIDIFY" in mtypes and arm_i < mtypes.index("SOLIDIFY")):
        mod_order_bad.append((o.name, mtypes))
    vgs = {g.index: g.name for g in o.vertex_groups}
    for gname in vgs.values():
        if gname not in deform_set:
            non_deform_vg.append((o.name, gname))
    uw = 0; o4 = 0; un = 0
    for v in o.data.vertices:
        ws = [g.weight for g in v.groups if g.weight > 1e-4]
        if not ws:
            uw += 1
        else:
            if len(ws) > 4:
                o4 += 1
            if abs(sum(ws) - 1.0) > 0.01:
                un += 1
    unweighted_total += uw; over4_total += o4; unnorm_total += un
    R["meshes"][o.name] = {
        "binding": "armature_skinned",
        "verts": len(o.data.vertices),
        "groups": list(vgs.values()),
        "unweighted": uw,
        "over_4_influences": o4,
        "unnormalized": un,
        "modifiers": mtypes,
    }

check("no detached character objects", not detached, detached)
check("modifier stack order valid (SOLIDIFY/BEVEL -> ARMATURE -> SUBSURF)", not mod_order_bad, mod_order_bad)
check("all vertex groups reference deform bones only", not non_deform_vg, non_deform_vg)
check("zero unweighted vertices across all skinned meshes", unweighted_total == 0, unweighted_total)
check("zero vertices with >4 bone influences", over4_total == 0, over4_total)
check("all vertex weights normalized (sum == 1.0 +- 0.01)", unnorm_total == 0, unnorm_total)

with open(report_path, "w") as f:
    json.dump(R, f, indent=1)
print("SKIN_VALIDATION", "PASS" if R["pass"] else "FAIL")
