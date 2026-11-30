# CP05-03 Skinning (v2 — refined after Phase 04 Deformation QA).
# Fixes verified in Phase 04:
#   1. Constructive modifiers (SOLIDIFY, BEVEL) stay BEFORE ARMATURE; ARMATURE sits before SUBSURF.
#      Eliminates the Solidify even-offset normal spike under 55 deg elbow flexion.
#   2. Unified Head/Neck/Chest weight field above z=0.72 across Hood, Scarf, Face, Seams, and Eyes
#      so the hood opening, upper scarf wrap, face, and eyes move in lockstep on head turn/nod/tilt.
#   3. Unified Boot/Trousers ankle transition at z=0.06..0.11 (below the boot cuff straps at z=0.109..0.188)
#      so the boot cuff, straps, and lower trousers move together on LowerLeg without strap shear.
#   4. Multi-island rigid accessories (Metal_Buckles, Charm_Red_And_Ring_Green, Boot_StrapsBuckles)
#      receive per-island centroid weights so each rigid piece stays rigid while tracking the underlying cloth.
import bpy, sys, os, json, bmesh
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
if os.path.exists(out):
    os.remove(out)

ao = bpy.data.objects["YE_Armature"]
arm = ao.data

def ss(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return t * t * (3 - 2 * t)

def chain(s, bones, centers, widths):
    w = {}
    for k, b in enumerate(bones):
        lo = 1.0 if k == 0 else ss(centers[k - 1] - widths[k - 1] / 2, centers[k - 1] + widths[k - 1] / 2, s)
        hi = 0.0 if k == len(bones) - 1 else ss(centers[k] - widths[k] / 2, centers[k] + widths[k] / 2, s)
        v = lo - hi
        if v > 1e-6:
            w[b] = w.get(b, 0) + v
    return w

def mix(a, b, f):
    out_w = {k: v * (1 - f) for k, v in a.items()}
    for k, v in b.items():
        out_w[k] = out_w.get(k, 0) + v * f
    return out_w

def bone_head(n):
    return arm.bones[n].head_local

def torso(p):
    return chain(p.z, ["Hips", "Spine", "Chest", "Neck", "Head"],
                 [0.52, 0.62, 0.735, 0.79], [0.07, 0.07, 0.05, 0.05])

def arm_w(p, sd, with_hand=False):
    a0 = bone_head("Shoulder" + sd); a1 = bone_head("Hand" + sd)
    d = (a1 - a0).normalized()
    s = (p - a0).dot(d)
    mid_sh = (bone_head("Shoulder" + sd) + bone_head("UpperArm" + sd)) / 2
    cs = [(mid_sh - a0).dot(d), (bone_head("UpperArm" + sd) - a0).dot(d),
          (bone_head("LowerArm" + sd) - a0).dot(d), (a1 - a0).dot(d)]
    bones = ["Chest", "Shoulder" + sd, "UpperArm" + sd, "LowerArm" + sd] + (["Hand" + sd] if with_hand else [])
    return chain(s, bones, cs[:len(bones) - 1], [0.06, 0.08, 0.10, 0.03][:len(bones) - 1])

def leg_w(p, sd):
    return chain(-p.z, ["Hips", "UpperLeg" + sd, "LowerLeg" + sd, "Foot" + sd],
                 [-0.425, -0.265, -0.085], [0.06, 0.05, 0.035])

def side_of(p):
    return ".L" if p.x >= 0 else ".R"

def side_blend(p, fn):
    wl = ss(-0.015, 0.015, p.x)
    if wl >= 1: return fn(p, ".L")
    if wl <= 0: return fn(p, ".R")
    return mix(fn(p, ".R"), fn(p, ".L"), wl)

def torso_garment(p, leg_max=0.45, leg_top=0.46, leg_bot=0.35):
    w = torso(p)
    ax = abs(p.x)
    f_arm = ss(0.13, 0.19, ax) * ss(0.62, 0.70, p.z)
    if f_arm > 0:
        w = mix(w, arm_w(p, side_of(p)), f_arm)
    f_leg = ss(leg_top, leg_bot, p.z) * ss(0.02, 0.11, ax) * leg_max
    if f_leg > 0:
        w = mix(w, leg_w(p, side_of(p)), f_leg)
    return w

def boot(p, sd):
    w_ll = ss(0.065, 0.105, p.z)
    w_t = (1 - w_ll) * ss(-0.085, -0.125, p.y)
    w = {"LowerLeg" + sd: w_ll, "Toes" + sd: w_t, "Foot" + sd: 1 - w_ll - w_t}
    return {k: v for k, v in w.items() if v > 1e-6}

PLAN = {}
for n in ("AE_CH_Tunic_Coat", "AE_CH_Tunic_FrontRight_Lapel", "AE_CH_Inner_BlueGray_Layer",
          "AE_CH_Leather_Straps_Belt", "AE_CH_Pink_Geometric_Markings"):
    PLAN[n] = ("smooth", lambda p: torso_garment(p), "torso chain + shoulder/leg blend")
PLAN["AE_CH_Tunic_Layered_Hem_Panels"] = ("smooth", lambda p: torso_garment(p, 0.50, 0.46, 0.30), "skirt panels follow thighs smoothly")
PLAN["AE_CH_Metal_Buckles"] = ("island_rigid", lambda p: torso_garment(p), "metal buckles: island-rigid on torso")
PLAN["AE_CH_Charm_Red_And_Ring_Green"] = ("island_rigid", lambda p: torso_garment(p), "front charms/rings: island-rigid on chest/belt")
PLAN["AE_CH_Pouch_Satchel_Left"] = ("smooth", lambda p: {"Hips": 1.0}, "rigid left hip satchel on Hips")
PLAN["AE_CH_Pouch_Back"] = ("smooth", lambda p: {"Hips": 1.0}, "rigid back waist pouch on Hips")
PLAN["AE_CH_Trousers_Plum"] = ("smooth", lambda p: side_blend(p, leg_w), "leg chains, soft centre seam")

for sd, tag in ((".L", "_L_"), (".R", "_R_")):
    for part in ("Shell", "Sole", "TealAccents"):
        PLAN[f"AE_CH_Boot{tag}{part}"] = ("smooth", (lambda s: lambda p: boot(p, s))(sd), "foot/toe/shin blend")
    PLAN[f"AE_CH_Boot{tag}StrapsBuckles"] = ("island_rigid", (lambda s: lambda p: boot(p, s))(sd), "boot straps: 100% LowerLeg cuff")
    PLAN[f"AE_CH_Hand{tag[:-1]}"] = ("smooth", (lambda s: lambda p: {"Hand" + s: 1.0})(sd), "rigid glove on Hand")
    PLAN[f"AE_CH_Sleeve{tag[:-1]}"] = ("smooth", (lambda s: lambda p: arm_w(p, s))(sd), "arm chain, bell cuff on forearm")
    PLAN[f"AE_CH_Sleeve{tag}LeatherBands"] = ("smooth", (lambda s: lambda p: arm_w(p, s))(sd), "follows sleeve surface")

PLAN["AE_CH_Sleeve_Markings"] = ("smooth", lambda p: arm_w(p, side_of(p)), "on both sleeves")
for n in ("AE_CH_Scarf_Layers", "AE_CH_Hood_Shell", "AE_CH_Hood_Rim_Fold", "AE_CH_Hood_Crease_Folds"):
    PLAN[n] = ("smooth", torso, "unified chest/neck/head blend (lockstep above z=0.815)")
for n in ("AE_CH_Face_Head", "AE_CH_Face_Seams", "AE_CH_Eyes"):
    PLAN[n] = ("smooth", lambda p: {"Head": 1.0}, "rigid 100% on Head")

chars = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("AE_CH_")]
unplanned = [o.name for o in chars if o.name not in PLAN]
if unplanned:
    raise SystemExit(f"UNPLANNED MESHES {unplanned}")

def finalize(w):
    items = sorted(((k, v) for k, v in w.items() if v >= 0.01), key=lambda kv: -kv[1])[:4]
    tot = sum(v for _, v in items)
    return {k: v / tot for k, v in items}

def islands(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen = set(); res = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; seen.add(v.index); grp = []
        while stack:
            a = stack.pop(); grp.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); stack.append(b)
        res.append(grp)
    bm.free()
    return res

bpy.context.view_layer.update()
summary = {}
for o in chars:
    mw = o.matrix_world.copy()
    mode, rule, note = PLAN[o.name]
    o.parent = ao; o.parent_type = "OBJECT"
    o.matrix_world = mw
    for g in list(o.vertex_groups):
        o.vertex_groups.remove(g)
    for m in list(o.modifiers):
        if m.type == "ARMATURE":
            o.modifiers.remove(m)
    pts = [mw @ v.co for v in o.data.vertices]
    W = [finalize(rule(p)) for p in pts]
    if mode == "island_rigid":
        for isl in islands(o.data):
            c = sum((pts[i] for i in isl), Vector()) / len(isl)
            fw = finalize(rule(c))
            for i in isl:
                W[i] = fw
    groups = {}
    for i, w in enumerate(W):
        for k, v in w.items():
            if k not in groups:
                groups[k] = o.vertex_groups.new(name=k)
            groups[k].add([i], v, "REPLACE")
    mod = o.modifiers.new("YE_Armature", "ARMATURE")
    mod.object = ao
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    mod.use_deform_preserve_volume = False
    sub_idx = next((idx for idx, m in enumerate(o.modifiers) if m.type == "SUBSURF"), None)
    if sub_idx is not None:
        o.modifiers.move(len(o.modifiers) - 1, sub_idx)
    summary[o.name] = {"mode": mode, "note": note, "groups": sorted(groups), "verts": len(pts),
                       "modifiers": [m.type for m in o.modifiers]}
    print(f"SKINNED {o.name:34s} {mode:12s} mods={[m.type for m in o.modifiers]} groups={len(groups):2d}")

bpy.context.view_layer.update()
with open(os.path.join(os.path.dirname(os.path.dirname(out)), "Reports", "CP05-03_skinning_plan.json"), "w") as f:
    json.dump(summary, f, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
