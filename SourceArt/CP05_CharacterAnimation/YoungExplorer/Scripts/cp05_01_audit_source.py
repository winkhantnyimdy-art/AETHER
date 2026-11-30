# CP05-01 read-only audit of the CP03 Young Explorer source.
# Usage: blender <src.blend> --background --python cp05_01_audit_source.py -- <out.json>
import bpy, sys, json, bmesh
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
dg = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene
data = {
    "blender": bpy.app.version_string,
    "file": bpy.data.filepath,
    "scene": scene.name,
    "fps": scene.render.fps,
    "unit_scale": scene.unit_settings.scale_length,
    "collections": {c.name: [o.name for o in c.objects] for c in bpy.data.collections},
    "objects": [],
    "materials": [m.name for m in bpy.data.materials],
    "actions": [a.name for a in bpy.data.actions],
    "armatures": [a.name for a in bpy.data.armatures],
    "images": [(i.name, i.filepath, bool(i.packed_file)) for i in bpy.data.images],
}
gmin = Vector((1e9,) * 3); gmax = Vector((-1e9,) * 3)
tot_base = tot_eval = 0
for o in bpy.data.objects:
    rec = {
        "name": o.name, "type": o.type,
        "parent": o.parent.name if o.parent else None,
        "parent_type": o.parent_type,
        "location": list(o.location), "rotation": list(o.rotation_euler), "scale": list(o.scale),
        "hide_render": o.hide_render, "hide_viewport": o.hide_viewport,
        "collections": [c.name for c in o.users_collection],
        "modifiers": [(m.name, m.type) for m in o.modifiers],
    }
    if o.type == "MESH":
        me = o.data
        me.calc_loop_triangles()
        rec["verts"] = len(me.vertices); rec["base_tris"] = len(me.loop_triangles)
        ev = o.evaluated_get(dg); em = ev.to_mesh(); em.calc_loop_triangles()
        rec["eval_tris"] = len(em.loop_triangles); ev.to_mesh_clear()
        rec["materials"] = [s.material.name if s.material else None for s in o.material_slots]
        rec["uv_layers"] = [u.name for u in me.uv_layers]
        rec["vertex_groups"] = [g.name for g in o.vertex_groups]
        bm = bmesh.new(); bm.from_mesh(me)
        rec["non_manifold_edges"] = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = Vector([min(v[i] for v in ws) for i in range(3)])
        mx = Vector([max(v[i] for v in ws) for i in range(3)])
        rec["world_bbox"] = [list(mn), list(mx)]
        if not o.hide_render:
            gmin = Vector([min(gmin[i], mn[i]) for i in range(3)])
            gmax = Vector([max(gmax[i], mx[i]) for i in range(3)])
            tot_base += rec["base_tris"]; tot_eval += rec["eval_tris"]
    data["objects"].append(rec)
data["render_mesh_bbox"] = [list(gmin), list(gmax)]
data["render_mesh_dims"] = list(gmax - gmin)
data["total_base_tris"] = tot_base; data["total_eval_tris"] = tot_eval
data["counts"] = {t: sum(1 for o in bpy.data.objects if o.type == t) for t in {o.type for o in bpy.data.objects}}
with open(out, "w") as f:
    json.dump(data, f, indent=1)
print("AUDIT_WRITTEN", out, data["counts"], "dims", data["render_mesh_dims"], "tris", tot_base, tot_eval)
