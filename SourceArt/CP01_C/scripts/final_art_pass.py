# Final silhouette / presentation corrections based on inspected PNGs.
# Give the underside more hanging depth and vertical fracture ribs, breaking the continuous shelf bands.
for v in main.data.vertices:
    if v.co.z < -7:v.co.z=-7+(v.co.z+7)*1.38
ribs=Geo()
for j,(center,size) in enumerate([
 ((-16,-6,-11.8),(5.8,5.2,10.2)),((-9,-12,-13),(6.8,4.8,11.6)),((3,-12,-12.3),(6,4.2,10.5)),
 ((15,-5,-11.4),(5.8,5,9.5)),((14,7,-11.8),(5,5.2,9.5)),((-16,6,-12.8),(5,5,10.4))]):
    ribs.rock(center,size,1100+j,['RockMid','RockMid','RockLight','RockShadow'])
base=main.data;vs=[tuple(v.co) for v in base.vertices];fs=[tuple(p.vertices) for p in base.polygons];mis=[p.material_index for p in base.polygons];mats=list(base.materials);offset=len(vs);vs+=ribs.v
for idx in ribs.mi:
    if M[idx] not in mats:mats.append(M[idx])
fs += [tuple(i+offset for i in f) for f in ribs.f];mis += [mats.index(M[i]) for i in ribs.mi]
new=bpy.data.meshes.new('AE_TRN_Island_Main_45m_FinalMesh');new.from_pydata(vs,[],fs)
for m in mats:new.materials.append(m)
for p,idx in zip(new.polygons,mis):p.material_index=idx
main.data=new
bm=bmesh.new();bm.from_mesh(new);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(new);bm.free()
main['design_notes']='45m irregular grass-topped island; stepped cliff bands interrupted by six fracture ribs; tapered hanging underside; multi-shell editable mesh, not Boolean-unified'
for inst in instances:
    if inst.get('source_asset')==main.name:inst.data=main.data
# More sky margin and less distracting background-island scale.
background=[o for o in instances if o.get('source_asset')=='AE_ATM_DistantIsland']
for ob,loc,s in zip(background,[(-38,14,2),(35,28,-1)],[.65,.7]):ob.location=loc;ob.scale=(s,)*3
clouds=[o for o in instances if 'Cloud_' in o.get('source_asset','')]
for ob,loc,s in zip(clouds,[(-26,20,15),(24,27,12)],[.85,1.0]):ob.location=loc;ob.scale=(s,)*3
hcam.location=(60,-92,38);hcam.rotation_euler=(Vector((0,2,-2))-hcam.location).to_track_quat('-Z','Y').to_euler();hcam.data.ortho_scale=75
bg=next(n for n in hero.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.65,.39,.28,1);bg.inputs['Strength'].default_value=.9
# Reference the same corrected lighting used in catalog images.
fill.rotation_euler=Vector((.2,1,.35)).to_track_quat('-Z','Y').to_euler();fill.data.energy=1.1;fill.data.use_shadow=False
# Keep the plateau's cap areas consistent across source island variants.
for name in ['AE_TRN_FloatingRock_Small']:
    ob=bpy.data.objects[name];slot=next(i for i,m in enumerate(ob.data.materials) if m==M[I['Grass']])
    for p in list(ob.data.polygons)[-52:]:p.material_index=slot
# Make the moss patch readable as a surface treatment.
ob=bpy.data.objects['AE_NAT_MossyRock'];ob.data.update();slot=next(i for i,m in enumerate(ob.data.materials) if m==M[I['GrassShade']])
for p in ob.data.polygons:
    if p.center.z>.88 and p.normal.z>.2:p.material_index=slot
shots['Terrain_Modules']=((54,-42,24),(44,-2,1),43)
# A side evidence shot isolates the main island's underside.
def render_side():
    for ob in assets:ob.hide_render=(ob!=main)
    for floor in floors.values():floor.hide_render=True
    for lab in labels.values():lab.hide_render=True
    point_camera((1,-80,6),(0,0,-5),55)
    scene.render.filepath=str(EVIDENCE/'island_side_validation.png');bpy.ops.render.render(write_still=True)
    print('Saved evidence:',scene.render.filepath)
bpy.context.view_layer.update()
print('Final art pass complete. Main island dimensions:',tuple(round(v,3) for v in main.dimensions))
