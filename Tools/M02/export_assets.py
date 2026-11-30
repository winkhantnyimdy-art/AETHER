"""Export AETHER source assets to FBX for Unity M02 (isolated copies, sources never saved).

Run: blender.exe --background --factory-startup --python Tools/M02/export_assets.py
Outputs:
  Tools/M02/staging/<Asset>.fbx          (one per asset, origin = bbox bottom-center)
  Tools/M02/asset-manifest.json          (per-asset materials/colors/emission + profiles)
  Tools/M02/terrain-heightmap.json       (island top heightmap + walkable normals)
"""
import bpy
import bmesh
import json
import math
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PROJECT = r"C:\Users\jpas\Documents\all in one\AETHER"
STAGING = os.path.join(PROJECT, "Tools", "M02", "staging")
MANIFEST_OUT = os.path.join(PROJECT, "Tools", "M02", "asset-manifest.json")
HEIGHTMAP_OUT = os.path.join(PROJECT, "Tools", "M02", "terrain-heightmap.json")
os.makedirs(STAGING, exist_ok=True)

LIBRARY = "SourceArt/CP01_C/production/AETHER_CP01_C_AssetLibrary_v002.blend"

# (file, object name, export file name, kind)
# kind: terrain | prop | tree | decor(no collider, no profile)
LIBRARY_EXPORT = [
    (LIBRARY, "AE_TRN_Island_Main_45m", "AE_TRN_Island_Main_45m", "terrain"),
    (LIBRARY, "AE_TRN_GrassSection_A", "AE_TRN_GrassSection_A", "prop"),
    (LIBRARY, "AE_TRN_GrassSection_B", "AE_TRN_GrassSection_B", "prop"),
    (LIBRARY, "AE_TRN_Cliff_Buttress_A", "AE_TRN_Cliff_Buttress_A", "prop"),
    (LIBRARY, "AE_TRN_Cliff_Buttress_B", "AE_TRN_Cliff_Buttress_B", "prop"),
    (LIBRARY, "AE_TRN_Cliff_Ridge_C", "AE_TRN_Cliff_Ridge_C", "prop"),
    (LIBRARY, "AE_TRN_RockLedge_A", "AE_TRN_RockLedge_A", "prop"),
    (LIBRARY, "AE_TRN_RockLedge_B", "AE_TRN_RockLedge_B", "prop"),
    (LIBRARY, "AE_TRN_StoneSpire_A", "AE_TRN_StoneSpire_A", "prop"),
    (LIBRARY, "AE_TRN_FloatingRock_Small", "AE_TRN_FloatingRock_Small", "decor"),
    (LIBRARY, "AE_FOR_Pine_A_Tall", "AE_FOR_Pine_A_Tall", "tree"),
    (LIBRARY, "AE_FOR_Pine_B_Wide", "AE_FOR_Pine_B_Wide", "tree"),
    (LIBRARY, "AE_FOR_Pine_C_Young", "AE_FOR_Pine_C_Young", "tree"),
    (LIBRARY, "AE_FOR_Sapling", "AE_FOR_Sapling", "tree"),
    (LIBRARY, "AE_FOR_Bush", "AE_FOR_Bush", "decor"),
    (LIBRARY, "AE_FOR_GrassClump", "AE_FOR_GrassClump", "decor"),
    (LIBRARY, "AE_FOR_Wildflower", "AE_FOR_Wildflower", "decor"),
    (LIBRARY, "AE_FOR_TreeStump", "AE_FOR_TreeStump", "prop"),
    (LIBRARY, "AE_FOR_FallenLog", "AE_FOR_FallenLog", "prop"),
    (LIBRARY, "AE_NAT_Boulder_A", "AE_NAT_Boulder_A", "prop"),
    (LIBRARY, "AE_NAT_Boulder_B", "AE_NAT_Boulder_B", "prop"),
    (LIBRARY, "AE_NAT_Boulder_C", "AE_NAT_Boulder_C", "prop"),
    (LIBRARY, "AE_NAT_MossyRock", "AE_NAT_MossyRock", "prop"),
    (LIBRARY, "AE_NAT_Stones_Cluster", "AE_NAT_Stones_Cluster", "decor"),
    (LIBRARY, "AE_NAT_RootFormation", "AE_NAT_RootFormation", "prop"),
    (LIBRARY, "AE_NAT_GroundDebris", "AE_NAT_GroundDebris", "decor"),
    (LIBRARY, "AE_NAT_BrokenBranch", "AE_NAT_BrokenBranch", "decor"),
    (LIBRARY, "AE_EXP_WoodenBridge_6m", "AE_EXP_WoodenBridge_6m", "prop"),
    (LIBRARY, "AE_EXP_Path_Straight", "AE_EXP_Path_Straight", "decor"),
    (LIBRARY, "AE_EXP_Path_Single", "AE_EXP_Path_Single", "decor"),
    (LIBRARY, "AE_EXP_Path_Curve", "AE_EXP_Path_Curve", "decor"),
    (LIBRARY, "AE_EXP_Bench", "AE_EXP_Bench", "prop"),
    (LIBRARY, "AE_EXP_Fence_3m", "AE_EXP_Fence_3m", "prop"),
    (LIBRARY, "AE_EXP_Lantern", "AE_EXP_Lantern", "prop"),
    (LIBRARY, "AE_EXP_Signpost", "AE_EXP_Signpost", "prop"),
    (LIBRARY, "AE_ATM_DistantIsland", "AE_ATM_DistantIsland", "decor"),
    (LIBRARY, "AE_ATM_Cloud_A", "AE_ATM_Cloud_A", "decor"),
    (LIBRARY, "AE_ATM_Cloud_B", "AE_ATM_Cloud_B", "decor"),
    (LIBRARY, "AE_ATM_SuspendedRockFormation", "AE_ATM_SuspendedRockFormation", "decor"),
]

CP03_EXPORT = [
    ("SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_AncientTwistedTree_v001.blend",
     "AE_FOR_AncientTwistedTree", "tree"),
    ("SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_FallenMossyLog_v001.blend",
     "AE_FOR_FallenMossyLog", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_FernBushCluster_v001.blend",
     "AE_FOR_FernBushCluster", "decor"),
    ("SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_GiantRootCluster_v001.blend",
     "AE_FOR_GiantRootCluster", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_MushroomCluster_v001.blend",
     "AE_FOR_MushroomCluster", "decor"),
    ("SourceArt/CP03_Opus_Expansion/Forest/AE_FOR_WildflowerPatch_v001.blend",
     "AE_FOR_WildflowerPatch", "decor"),
    ("SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_ExplorerCampsite_v001.blend",
     "AE_EXP_ExplorerCampsite", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_RopeBridgeVariant_v001.blend",
     "AE_EXP_RopeBridgeVariant", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_StoneSteps_v001.blend",
     "AE_EXP_StoneSteps", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_SupplyCrates_v001.blend",
     "AE_EXP_SupplyCrates", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_WoodenLookoutPlatform_v001.blend",
     "AE_EXP_WoodenLookoutPlatform", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Exploration/AE_EXP_WoodenSignpost_v001.blend",
     "AE_EXP_WoodenSignpost", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_AncientShrine_v001.blend",
     "AE_RUIN_AncientShrine", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_BrokenStoneArch_v001.blend",
     "AE_RUIN_BrokenStoneArch", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_CarvedStoneMarkers_v001.blend",
     "AE_RUIN_CarvedStoneMarkers", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_MossyPillars_v001.blend",
     "AE_RUIN_MossyPillars", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_RuinedWallSections_v001.blend",
     "AE_RUIN_RuinedWallSections", "prop"),
    ("SourceArt/CP03_Opus_Expansion/Ruins/AE_RUIN_StoneLanterns_v001.blend",
     "AE_RUIN_StoneLanterns", "prop"),
]


def mix_color(mat):
    """Extract an approximate flat base color. Principled defaults, else Mix A/B midpoint."""
    if not mat.node_tree:
        return None
    for node in mat.node_tree.nodes:
        if node.type != "BSDF_PRINCIPLED":
            continue
        inp = node.inputs["Base Color"]
        if not inp.is_linked:
            c = inp.default_value
            return (round(c[0], 4), round(c[1], 4), round(c[2], 4))
        src = inp.links[0].from_node
        if src.type == "MIX" and "A" in src.inputs and "B" in src.inputs:
            a, b = src.inputs["A"].default_value, src.inputs["B"].default_value
            if not src.inputs["A"].is_linked and not src.inputs["B"].is_linked:
                return (round((a[0] + b[0]) / 2, 4), round((a[1] + b[1]) / 2, 4),
                        round((a[2] + b[2]) / 2, 4))
        if src.type == "RGB":
            c = src.outputs[0].default_value
            return (round(c[0], 4), round(c[1], 4), round(c[2], 4))
        return (0.72, 0.7, 0.68)  # linked to something unresolvable: neutral fallback
    return None


def emission_color(mat):
    if not mat.node_tree:
        return None
    for node in mat.node_tree.nodes:
        if node.type != "BSDF_PRINCIPLED":
            continue
        strength = 0.0
        s_in = node.inputs.get("Emission Strength")
        if s_in is not None:
            strength = s_in.default_value
        em = node.inputs.get("Emission Color") or node.inputs.get("Emission")
        if em is not None and not em.is_linked and strength > 0:
            c = em.default_value
            return {"color": (round(c[0], 4), round(c[1], 4), round(c[2], 4)),
                    "strength": round(strength, 3)}
        return None
    return None


def material_data(mat):
    if mat is None:
        return None
    return {"base_color": mix_color(mat), "emission": emission_color(mat)}


def profile_asset(mesh, step=0.45):
    """Raycast a top-down grid over the mesh; returns heights and surface normals."""
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    bvh = BVHTree.FromPolygons([tuple(v.co) for v in mesh.vertices],
                               [tuple(i for i in p.vertices) for p in mesh.polygons])
    samples = {}
    x = math.floor(min(xs) / step) * step
    while x <= max(xs):
        y = math.floor(min(ys) / step) * step
        while y <= max(ys):
            hit_loc, hit_norm, _, _ = bvh.ray_cast(Vector((x, y, max(zs) + 2.0)), Vector((0, 0, -1)))
            if hit_loc is not None:
                samples[f"{round(x, 2)},{round(y, 2)}"] = [
                    round(hit_loc.z, 3),
                    round(hit_norm.x, 2), round(hit_norm.y, 2), round(hit_norm.z, 2)]
            y += step
        x += step
    return samples


def trunk_radius(obj):
    """Horizontal raycast at trunk height toward center; returns min distance hit."""
    matrix = obj.matrix_world
    zmax = max((matrix @ Vector(c)).z for c in obj.bound_box)
    zmin = min((matrix @ Vector(c)).z for c in obj.bound_box)
    z = zmin + 1.2
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True)
    mesh.transform(matrix)
    bvh = BVHTree.FromPolygons([tuple(v.co) for v in mesh.vertices],
                               [tuple(i for i in p.vertices) for p in mesh.polygons])
    center = (0.0, 0.0)
    best = None
    for angle in range(0, 360, 15):
        dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        origin = Vector((center[0] + dx * 3.0, center[1] + dy * 3.0, z))
        hit_loc, _, _, _ = bvh.ray_cast(origin, Vector((-dx, -dy, 0)), 6.0)
        if hit_loc is not None:
            d = (Vector(center) - Vector((hit_loc.x, hit_loc.y))).length
            best = d if best is None else min(best, d)
    return round(best, 3) if best is not None else None


def export_fbx(temp_obj, out_path):
    bpy.ops.object.select_all(action="DESELECT")
    temp_obj.select_set(True)
    bpy.context.view_layer.objects.active = temp_obj
    bpy.ops.export_scene.fbx(
        filepath=out_path, use_selection=True, global_scale=1.0,
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z", axis_up="Y", object_types={"MESH"},
        use_mesh_modifiers=False, mesh_smooth_type="FACE",
        add_leaf_bones=False, bake_anim=False,
        path_mode="AUTO", embed_textures=False)


def process_asset(src_path, obj_name, export_name, kind):
    result = {"file": export_name + ".fbx", "kind": kind}
    bpy.context.view_layer.update()  # FBX export invalidates evaluated data for the next read
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        result["error"] = "object not found"
        return result
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    src_mesh = evaluated.to_mesh()          # reliable across object states (new_from_object is not)
    mesh = src_mesh.copy()                  # independent copy: verts, normals, mat indices, smooth flags
    evaluated.to_mesh_clear()
    mesh.name = "M02_TMP_MESH"
    if len(mesh.materials) == 0 and len(obj.material_slots) > 0:
        for slot in obj.material_slots:
            mesh.materials.append(slot.material)

    # Bake world transform into the mesh data (isolated copy; source never saved).
    baked = obj.matrix_world.copy()
    mesh.transform(baked)

    # Normalize origin: bottom-center of the world bbox.
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    cx, cy, zmin = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)
    shift = Vector((-cx, -cy, -zmin))
    mesh.transform(__import__("mathutils").Matrix.Translation(shift))
    mesh.update()

    temp = bpy.data.objects.new("M02_EXPORT_TMP", mesh)
    bpy.context.scene.collection.objects.link(temp)

    result["size"] = [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)]
    result["tris"] = len(mesh.loop_triangles)
    result["materials"] = {slot.material.name: material_data(slot.material)
                           for slot in obj.material_slots if slot.material}
    if kind == "tree":
        result["trunk_radius"] = trunk_radius(obj)
    else:
        result["profile"] = profile_asset(mesh)

    export_fbx(temp, os.path.join(STAGING, result["file"]))

    bpy.context.scene.collection.objects.unlink(temp)
    bpy.data.objects.remove(temp)
    bpy.data.meshes.remove(mesh)
    result["exported"] = os.path.exists(os.path.join(STAGING, result["file"]))
    return result


def island_heightmap(obj, step=0.5):
    """Heightmap + slope walkability of the island top surface (Blender world coords)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    src_mesh = evaluated.to_mesh()
    top_mesh = src_mesh.copy()
    evaluated.to_mesh_clear()
    top_mesh.transform(obj.matrix_world)
    bvh = BVHTree.FromPolygons([tuple(v.co) for v in top_mesh.vertices],
                               [tuple(i for i in p.vertices) for p in top_mesh.polygons])
    xs = [v.co.x for v in top_mesh.vertices]
    ys = [v.co.y for v in top_mesh.vertices]
    zs = [v.co.z for v in top_mesh.vertices]
    heights, walkable = [], []
    cols = 0
    y = math.floor(min(ys) / step) * step
    while y <= max(ys):
        row, wrow = [], []
        x = math.floor(min(xs) / step) * step
        while x <= max(xs):
            hit_loc, hit_norm, _, _ = bvh.ray_cast(Vector((x, y, max(zs) + 2.0)), Vector((0, 0, -1)))
            if hit_loc is not None:
                row.append(round(hit_loc.z, 3))
                wrow.append(1 if hit_norm.z >= 0.6 else 0)
            else:
                row.append(None)
                wrow.append(0)
            x += step
        heights.append(row)
        walkable.append(wrow)
        cols = max(cols, len(row))
        y += step
    bpy.data.meshes.remove(top_mesh)
    return {
        "step": step,
        "origin": [round(math.floor(min(xs) / step) * step, 3),
                   round(math.floor(min(ys) / step) * step, 3)],
        "cols": cols, "rows": len(heights),
        "heights": heights, "walkable": walkable,
    }


def main():
    manifest = {}
    done = set()
    heightmap = None

    tasks = list(LIBRARY_EXPORT) + [(src, name, name, kind) for src, name, kind in CP03_EXPORT]
    for src, name, export, kind in tasks:
        if src not in done:
            bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJECT, src))
            done.add(src)
        manifest[export] = process_asset(src, name, export, kind)
        if kind == "terrain":
            obj = bpy.data.objects.get(name)
            heightmap = island_heightmap(obj)
        print("EXPORTED", export, manifest[export].get("error", ""))

    with open(MANIFEST_OUT, "w") as fh:
        json.dump(manifest, fh)
    if heightmap:
        with open(HEIGHTMAP_OUT, "w") as fh:
            json.dump(heightmap, fh)
    print("WROTE", MANIFEST_OUT, "assets:", len(manifest))
    print("WROTE", HEIGHTMAP_OUT)


main()
