"""CP09/CP10: batch-export the six CP04 wildlife creatures to base-mesh FBX.

Run:
  blender.exe --background --factory-startup --python Tools/export_cp04_creatures.py

For each creature it opens the CP04 .blend read-only, selects the CRE root empty plus its
mesh descendants (PREVIEW staging objects are excluded), disables subdivision evaluation
(base mesh, no subdivided inflation) and writes <name>.fbx into the Unity project:

  Assets/AETHER/M03/Creatures/Models/AE_CRE_SkyJelly.fbx
  Assets/AETHER/M03/Creatures/Models/AE_CRE_MoonMoth.fbx
  Assets/AETHER/M03/Creatures/Models/AE_CRE_EmberFox.fbx
  Assets/AETHER/M03/Creatures/Models/AE_CRE_MossDeer.fbx        (CP10)
  Assets/AETHER/M03/Creatures/Models/AE_CRE_Puffling.fbx        (CP10)
  Assets/AETHER/M03/Creatures/Models/AE_CRE_MossbackTurtle.fbx  (CP10)

Settings match the task: -Z Forward, Y Up, Apply Unit / Scale 1.0, Apply Transform.
Source .blend files are opened but never saved. The JSON report is merged, so
re-running the export never drops earlier creatures' rows.
"""
import bpy
import json
import os
import struct

PROJECT = r"C:\Users\jpas\Documents\all in one\AETHER"
SRC = os.path.join(PROJECT, "SourceArt", "CP04_Creatures", "Production")
OUT_DIR = os.path.join(PROJECT, "Assets", "AETHER", "M03", "Creatures", "Models")
REPORT = os.path.join(PROJECT, "Tools", "cp04_export_report.json")

CREATURES = [
    ("AE_CRE_SkyJelly", "AE_CRE_SkyJelly_v001.blend", "AE_CRE_SkyJelly.fbx"),
    ("AE_CRE_MoonMoth", "AE_CRE_MoonMoth_v001.blend", "AE_CRE_MoonMoth.fbx"),
    ("AE_CRE_EmberFox", "AE_CRE_EmberFox_v001.blend", "AE_CRE_EmberFox.fbx"),
    # CP10 second wave
    ("AE_CRE_MossDeer", "AE_CRE_MossDeer_v001.blend", "AE_CRE_MossDeer.fbx"),
    ("AE_CRE_Puffling", "AE_CRE_Puffling_v001.blend", "AE_CRE_Puffling.fbx"),
    ("AE_CRE_MossbackTurtle", "AE_CRE_MossbackTurtle_v001.blend", "AE_CRE_MossbackTurtle.fbx"),
]


def mesh_stats(obj):
    mesh = obj.data
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    return len(mesh.vertices), len(mesh.polygons), tris


def hide_modifiers(objects):
    """Disable evaluated modifiers on the exported copies so FBX carries the base cage."""
    disabled = []
    for obj in objects:
        for modifier in obj.modifiers:
            if modifier.show_viewport or modifier.show_render:
                modifier.show_viewport = False
                modifier.show_render = False
                disabled.append((obj.name, modifier.name))
    return disabled


def export_one(name, blend_name, fbx_name):
    path = os.path.join(SRC, blend_name)
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
    scene = bpy.context.scene
    root = bpy.data.objects.get(name + "_ROOT")
    if root is None:
        raise RuntimeError("Missing root empty " + name + "_ROOT in " + blend_name)

    parts = [o for o in root.children_recursive if o.type == "MESH"]
    if not parts:
        raise RuntimeError("Root has no mesh children in " + blend_name)

    disabled = hide_modifiers(parts)

    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root

    out_path = os.path.join(OUT_DIR, fbx_name)
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        check_existing=False,
        use_selection=True,
        use_visible=False,
        use_active_collection=False,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        use_space_transform=True,
        bake_space_transform=True,   # "Apply Transform"
        object_types={"EMPTY", "MESH"},
        use_mesh_modifiers=False,    # base mesh only (no subdivision)
        mesh_smooth_type="FACE",
        colors_type="SRGB",
        prioritize_active_color=False,
        use_subsurf=False,
        use_mesh_edges=False,
        use_tspace=True,
        use_triangles=False,
        use_custom_props=False,
        add_leaf_bones=False,
        bake_anim=False,
        path_mode="AUTO",
        embed_textures=False,
        batch_mode="OFF",
        axis_forward="-Z",
        axis_up="Y",
    )

    total_v = total_p = total_t = 0
    part_rows = []
    for obj in parts:
        v, p, t = mesh_stats(obj)
        total_v += v
        total_p += p
        total_t += t
        part_rows.append({
            "name": obj.name,
            "vertices": v,
            "polygons": p,
            "base_triangles": t,
            "location": list(obj.location),
            "materials": [s.material.name if s.material else None for s in obj.material_slots],
        })

    row = {
        "creature": name,
        "blend": os.path.join("SourceArt", "CP04_Creatures", "Production", blend_name),
        "fbx": os.path.relpath(out_path, PROJECT).replace("\\", "/"),
        "fbx_bytes": os.path.getsize(out_path),
        "part_count": len(parts),
        "vertices_base": total_v,
        "polygons_base": total_p,
        "triangles_base": total_t,
        "modifiers_disabled": disabled,
        "parts": part_rows,
        "settings": {
            "axis_forward": "-Z",
            "axis_up": "Y",
            "global_scale": 1.0,
            "apply_unit_scale": True,
            "apply_scale_options": "FBX_SCALE_ALL",
            "bake_space_transform": True,
            "use_mesh_modifiers": False,
        },
    }
    print("EXPORTED", name, out_path, row["fbx_bytes"], "bytes; parts", len(parts),
          "tris", total_t, "modifiers disabled", len(disabled))
    return row


def main():
    # Merge with the existing report so re-runs never drop earlier creatures' rows.
    existing = {}
    if os.path.exists(REPORT):
        try:
            with open(REPORT, encoding="utf-8") as handle:
                for row in json.load(handle).get("creatures", []):
                    existing[row["creature"]] = row
        except (ValueError, KeyError, TypeError):
            existing = {}
    for name, blend_name, fbx_name in CREATURES:
        existing[name] = export_one(name, blend_name, fbx_name)
    known = {name for name, _, _ in CREATURES}
    rows = [existing[name] for name, _, _ in CREATURES]
    rows += [row for key, row in existing.items() if key not in known]
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump({"creatures": rows}, handle, indent=1)
    print("WROTE", REPORT)


main()
