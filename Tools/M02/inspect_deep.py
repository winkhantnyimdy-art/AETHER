"""Deep inspect: material colors, textures, world bboxes, island top surface.

Run: blender.exe --background --factory-startup --python Tools/M02/inspect_deep.py
Read-only. Writes Logs/M02/inspect-deep.json.
"""
import bpy
import json
import os
from mathutils import Vector

PROJECT = r"C:\Users\jpas\Documents\all in one\AETHER"
OUT = os.path.join(PROJECT, "Logs", "M02", "inspect-deep.json")

LIBRARY = "SourceArt/CP01_C/production/AETHER_CP01_C_AssetLibrary_v002.blend"
CP03 = [
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_AncientTwistedTree_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_FallenMossyLog_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_FernBushCluster_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_GiantRootCluster_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_MushroomCluster_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_WildflowerPatch_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_ExplorerCampsite_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_RopeBridgeVariant_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_StoneSteps_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_SupplyCrates_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_WoodenLookoutPlatform_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_WoodenSignpost_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_AncientShrine_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_BrokenStoneArch_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_CarvedStoneMarkers_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_MossyPillars_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_RuinedWallSections_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_StoneLanterns_v001.blend",
]

# CP01 library objects we intend to export (skip PREVIEW_* copies).
LIBRARY_EXPORT = [
    "AE_TRN_Island_Main_45m", "AE_TRN_GrassSection_A", "AE_TRN_GrassSection_B",
    "AE_TRN_Cliff_Buttress_A", "AE_TRN_Cliff_Buttress_B", "AE_TRN_Cliff_Ridge_C",
    "AE_TRN_RockLedge_A", "AE_TRN_RockLedge_B", "AE_TRN_StoneSpire_A",
    "AE_TRN_FloatingRock_Small",
    "AE_FOR_Pine_A_Tall", "AE_FOR_Pine_B_Wide", "AE_FOR_Pine_C_Young",
    "AE_FOR_Sapling", "AE_FOR_Bush", "AE_FOR_GrassClump", "AE_FOR_Wildflower",
    "AE_FOR_TreeStump", "AE_FOR_FallenLog",
    "AE_NAT_Boulder_A", "AE_NAT_Boulder_B", "AE_NAT_Boulder_C",
    "AE_NAT_MossyRock", "AE_NAT_Stones_Cluster", "AE_NAT_RootFormation",
    "AE_NAT_GroundDebris", "AE_NAT_BrokenBranch",
    "AE_EXP_WoodenBridge_6m", "AE_EXP_Path_Straight", "AE_EXP_Path_Single",
    "AE_EXP_Path_Curve", "AE_EXP_Bench", "AE_EXP_Fence_3m", "AE_EXP_Lantern",
    "AE_EXP_Signpost",
    "AE_ATM_DistantIsland", "AE_ATM_Cloud_A", "AE_ATM_Cloud_B",
    "AE_ATM_SuspendedRockFormation",
]


def world_bbox(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    corners = [evaluated.matrix_world @ Vector(c) for c in evaluated.bound_box]
    lo = [min(c[i] for c in corners) for i in range(3)]
    hi = [max(c[i] for c in corners) for i in range(3)]
    return lo, hi


def top_surface_bbox(obj, band=0.6):
    """BBox of vertices within `band` of the mesh's highest point (walkable top)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    pts = [evaluated.matrix_world @ v.co for v in mesh.vertices]
    evaluated.to_mesh_clear()
    if not pts:
        return None
    zmax = max(p.z for p in pts)
    top = [p for p in pts if p.z >= zmax - band]
    return {
        "zmax": round(zmax, 3),
        "min": [round(min(p[i] for p in top), 2) for i in range(3)],
        "max": [round(max(p[i] for p in top), 2) for i in range(3)],
    }


def material_info(mat):
    if mat is None:
        return None
    info = {"name": mat.name}
    base = (1.0, 1.0, 1.0)
    textured = False
    emission = None
    emission_strength = 0.0
    alpha = 1.0
    if mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type != "BSDF_PRINCIPLED" or not node.inputs:
                continue
            base_input = node.inputs["Base Color"]
            if base_input.is_linked:
                textured = True
            else:
                c = base_input.default_value
                base = (round(c[0], 4), round(c[1], 4), round(c[2], 4))
            alpha = round(node.inputs["Alpha"].default_value, 3)
            em = node.inputs.get("Emission Color")
            if em is None and "Emission" in node.inputs:
                em = node.inputs["Emission"]
            if em is not None:
                c = em.default_value
                emission = (round(c[0], 4), round(c[1], 4), round(c[2], 4))
                strength_in = node.inputs.get("Emission Strength")
                emission_strength = round(strength_in.default_value, 3) if strength_in else 1.0
            break
    info["base_color"] = base
    info["textured"] = textured
    info["alpha"] = alpha
    info["emission"] = emission
    info["emission_strength"] = emission_strength
    return info


def scene_report(only_names=None):
    out = {"materials": {}, "objects": {}, "images": [i.name for i in bpy.data.images if i.source == "FILE"]}
    for mat in bpy.data.materials:
        info = material_info(mat)
        if info:
            out["materials"][info.pop("name")] = info
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if only_names is not None and obj.name not in only_names:
            continue
        lo, hi = world_bbox(obj)
        entry = {
            "loc": [round(v, 3) for v in obj.location],
            "rot_deg": [round(v * 57.2958, 2) for v in obj.rotation_euler],
            "scale": [round(v, 4) for v in obj.scale],
            "bbox_min": [round(v, 3) for v in lo],
            "bbox_max": [round(v, 3) for v in hi],
            "size": [round(hi[i] - lo[i], 3) for i in range(3)],
            "materials": [m.name if m else None for m in obj.material_slots],
        }
        if obj.name.startswith("AE_TRN_Island"):
            entry["top_surface"] = top_surface_bbox(obj)
        out["objects"][obj.name] = entry
    return out


def main():
    report = {}

    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJECT, LIBRARY))
    report[LIBRARY] = scene_report(only_names=set(LIBRARY_EXPORT))
    # Also dump the preview assembly layout (intended kit composition).
    asm = {}
    for obj in bpy.data.objects:
        if obj.name.startswith("PREVIEW_") or obj.name.startswith("STUDIO_"):
            asm[obj.name] = {
                "loc": [round(v, 2) for v in obj.location],
                "rot_deg": [round(v * 57.2958, 1) for v in obj.rotation_euler],
                "scale": [round(v, 3) for v in obj.scale],
                "coll": obj.users_collection[0].name if obj.users_collection else "?",
            }
    report[LIBRARY]["preview_assembly"] = asm

    for rel in CP03:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJECT, rel))
        report[rel] = scene_report(
            only_names={n.name for n in bpy.data.objects if not n.name.startswith("PREVIEW_")})

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1)
    print("WROTE", OUT)


main()
