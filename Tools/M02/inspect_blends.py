"""Inspect AETHER source .blend files read-only: objects, meshes, materials.

Run: blender.exe --background --factory-startup --python Tools/M02/inspect_blends.py
Writes Logs/M02/blend-inventory.json. Never saves any .blend file.
"""
import bpy
import json
import os
import sys

PROJECT = r"C:\Users\jpas\Documents\all in one\AETHER"
OUT = os.path.join(PROJECT, "Logs", "M02", "blend-inventory.json")

FILES = [
    "SourceArt/CP01_C/production/AETHER_CP01_C_AssetLibrary_v002.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AETHER_CP03_02_ForestPack_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_AncientTwistedTree_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_FallenMossyLog_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_FernBushCluster_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_GiantRootCluster_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_MushroomCluster_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_WildflowerPatch_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AETHER_CP03_03_ExplorationPack_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_ExplorerCampsite_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_RopeBridgeVariant_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_StoneSteps_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_SupplyCrates_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_WoodenLookoutPlatform_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_WoodenSignpost_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AETHER_CP03_04_RuinsPack_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_AncientShrine_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_BrokenStoneArch_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_CarvedStoneMarkers_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_MossyPillars_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_RuinedWallSections_v001.blend",
    "SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_StoneLanterns_v001.blend",
]


def mesh_stats(obj):
    mesh = obj.data
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    return {
        "polys": len(mesh.polygons),
        "tris": tris,
        "verts": len(mesh.vertices),
        "materials": [m.name if m else None for m in obj.material_slots],
    }


def main():
    report = {}
    for rel in FILES:
        path = os.path.join(PROJECT, rel)
        if not os.path.exists(path):
            report[rel] = {"error": "missing"}
            continue
        try:
            bpy.ops.wm.open_mainfile(filepath=path)
        except Exception as exc:  # noqa: BLE001
            report[rel] = {"error": str(exc)}
            continue
        scene = bpy.context.scene
        entry = {
            "unit_scale": scene.unit_settings.scale_length,
            "unit_system": scene.unit_settings.system,
            "collections": [],
            "objects": [],
        }
        for coll in bpy.data.collections:
            if coll.library or coll.users < 1:
                continue
            entry["collections"].append(coll.name)
        for obj in bpy.data.objects:
            info = {
                "name": obj.name,
                "type": obj.type,
                "loc": [round(v, 3) for v in obj.location],
                "rot_deg": [round(v * 57.2958, 1) for v in obj.rotation_euler],
                "scale": [round(v, 3) for v in obj.scale],
                "dims": [round(v, 3) for v in obj.dimensions],
                "visible": not obj.hide_render and obj.visible_get(),
            }
            if obj.type == "MESH":
                info.update(mesh_stats(obj))
            elif obj.type == "EMPTY":
                info["children"] = [c.name for c in obj.children]
            entry["objects"].append(info)
        total_tris = sum(o.get("tris", 0) for o in entry["objects"])
        entry["total_tris"] = total_tris
        entry["object_count"] = len(entry["objects"])
        report[rel] = entry

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1)
    print("WROTE", OUT)


main()
