# Final measured inventory and non-overwriting production save.
import csv, io, datetime
rows=[];failures=[]
for ob in sorted(assets,key=lambda o:(o['asset_category'],o.name)):
    me=ob.data;me.calc_loop_triangles();bm=bmesh.new();bm.from_mesh(me)
    bad=sum(not e.is_manifold for e in bm.edges);loose=sum(not v.link_edges for v in bm.verts);deg=sum(f.calc_area()<1e-9 for f in bm.faces)
    dimensions=[round(float(v),4) for v in ob.dimensions]
    low=round(min(v.co.z for v in me.vertices),5);high=round(max(v.co.z for v in me.vertices),5)
    transform_ok=all(abs(v-1)<1e-6 for v in ob.scale) and all(abs(v)<1e-6 for v in ob.rotation_euler)
    ground_ok=abs(low)<1e-4 if ob['origin_convention'].startswith('ground contact') else True
    mat_ok=all(p.material_index<len(me.materials) for p in me.polygons) and all(me.materials)
    if bad or loose or deg or not transform_ok or not ground_ok or not mat_ok:failures.append(ob.name)
    row={'name':ob.name,'collection':ob.users_collection[0].name,'category':ob['asset_category'],'triangles':len(me.loop_triangles),'vertices':len(me.vertices),'polygons':len(me.polygons),'dimensions_m':dimensions,'local_z_range_m':[low,high],'origin':ob['origin_convention'],'catalog_location_m':[round(v,4) for v in ob.location],'scale':[float(v) for v in ob.scale],'rotation_degrees':[round(math.degrees(v),4) for v in ob.rotation_euler],'materials':[m.name for m in me.materials],'material_slots':len(me.materials),'modifiers':len(ob.modifiers),'non_manifold_edges':bad,'loose_vertices':loose,'zero_area_faces':deg,'signed_shell_volume_m3':round(bm.calc_volume(signed=True),6),'marked_as_asset':ob.asset_data is not None,'notes':ob['design_notes']}
    rows.append(row);bm.free()
assert not failures, 'Final geometry validation failed: '+str(failures)
assert len(rows)==41
assert hashlib.sha256(original.read_bytes()).hexdigest()==reference_hash, 'Original reference changed'
allmats={m.name for o in assets for m in o.data.materials}
category_summary={cat:{'assets':sum(r['category']==cat for r in rows),'triangles':sum(r['triangles'] for r in rows if r['category']==cat)} for cat in ['Terrain','Forest','Natural','Exploration','Atmosphere']}
summary={'blender_version':bpy.app.version_string,'source_asset_count':len(rows),'source_triangles':sum(r['triangles'] for r in rows),'source_vertices':sum(r['vertices'] for r in rows),'shared_source_materials':len(allmats),'material_slots_sum':sum(r['material_slots'] for r in rows),'category_totals':category_summary,'geometry_audit_failures':failures,'source_modifiers':sum(len(o.modifiers) for o in assets),'source_image_texture_nodes':sum(n.type=='TEX_IMAGE' for o in assets for m in o.data.materials for n in m.node_tree.nodes),'reference_file':str(original),'reference_sha256':reference_hash,'reference_unchanged':True,'preview_instance_count':len(instances),'preview_instance_triangles':sum(len(o.data.loop_triangles) for o in instances),'performance_fps_measured':False,'unity_integration_done':False,'notes':['Triangle totals exclude presentation floors, labels, cameras and lights.','Source objects have identity rotation/scale; translation arranges the catalog.','Some assets contain intersecting closed shells. No Boolean union or self-intersection proof was performed.','No LODs, colliders, UV/lightmap unwraps, wind, waterfall animation or Unity material conversion authored.','Blender preview materials and lighting are not a Unity URP performance test.']}
(ROOT/'asset_inventory.json').write_text(json.dumps({'summary':summary,'assets':rows},indent=2),encoding='utf-8')
with (ROOT/'asset_inventory.csv').open('w',encoding='utf-8-sig',newline='') as f:
    fields=['name','collection','triangles','vertices','width_m','depth_m','height_m','material_slots','materials','origin','notes'];writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
    for r in rows:writer.writerow({'name':r['name'],'collection':r['collection'],'triangles':r['triangles'],'vertices':r['vertices'],'width_m':r['dimensions_m'][0],'depth_m':r['dimensions_m'][1],'height_m':r['dimensions_m'][2],'material_slots':r['material_slots'],'materials':'; '.join(r['materials']),'origin':r['origin'],'notes':r['notes']})
lines=['# AETHER CP01-C asset inventory','','Measured from Blender source meshes. Units: metres. Triangle counts use Blender loop triangulation.','','| Object | Triangles | Dimensions X x Y x Z (m) | Materials |','|---|---:|---|---:|']
for r in rows:lines.append(f"| {r['name']} | {r['triangles']} | {' x '.join(str(v) for v in r['dimensions_m'])} | {r['material_slots']} |")
lines+=['',f"**Total: {summary['source_asset_count']} source assets; {summary['source_triangles']:,} triangles; {summary['shared_source_materials']} shared materials.**",'','Detailed origin conventions, material names, transforms and audit data are in `asset_inventory.json`.']
(ROOT/'asset_inventory.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
# Restore all source objects after shot-specific visibility isolation.
for ob in assets:ob.hide_render=False;ob.hide_viewport=False;ob.hide_set(False)
for floor in floors.values():floor.hide_render=True;floor.hide_viewport=True
for lab in labels.values():lab.hide_render=True;lab.hide_viewport=True
point_camera((67,-86,58),(20,0,-2),98)
# Drop orphan mesh data from iterative authoring; preserve every used asset and original file on disk.
for mesh in list(bpy.data.meshes):
    if mesh.users==0:bpy.data.meshes.remove(mesh)
# Store editable authoring scripts and measured inventory inside the .blend as text blocks.
for path in sorted((ROOT/'scripts').glob('*.py')):
    txt=bpy.data.texts.get('SOURCE_'+path.name) or bpy.data.texts.new('SOURCE_'+path.name);txt.clear();txt.write(path.read_text(encoding='utf-8'))
txt=bpy.data.texts.get('ASSET_INVENTORY.json') or bpy.data.texts.new('ASSET_INVENTORY.json');txt.clear();txt.write(json.dumps({'summary':summary,'assets':rows},indent=2))
scene['library_stage']='complete_for_visual_review';hero['review_status']='awaiting user visual approval; no Unity integration'
final=OUT/'AETHER_CP01_C_AssetLibrary_v002.blend'
assert not final.exists(), 'Refuse to overwrite an existing .blend'
# Open on the composed preview; source scene remains accessible via Blender scene selector.
bpy.context.window.scene=hero
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            region=area.spaces.active.region_3d
            region.view_perspective=next(i.identifier for i in region.bl_rna.properties['view_perspective'].enum_items if i.identifier=='CAMERA')
            area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(final))
# Verify the saved file can be inspected by Blender's own library reader, without reopening or changing the live scene.
import tempfile
with tempfile.TemporaryDirectory(prefix='CP01_verify_') as td:
    probe=Path(td)/'verification_copy.blend';probe.write_bytes(final.read_bytes())
    with bpy.data.libraries.load(str(probe),link=False) as (saved,dest):
        saved_names=set(saved.objects);saved_scenes=list(saved.scenes)
assert all(r['name'] in saved_names for r in rows)
verification={'file':str(final),'bytes':final.stat().st_size,'sha256':hashlib.sha256(final.read_bytes()).hexdigest(),'saved_scenes':saved_scenes,'all_41_source_objects_found_in_saved_file':True,'reference_still_unchanged':hashlib.sha256(original.read_bytes()).hexdigest()==reference_hash,'evidence_files':[p.name for p in sorted(EVIDENCE.glob('*.png'))]}
(ROOT/'save_verification.json').write_text(json.dumps(verification,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2));print(json.dumps(verification,indent=2))
