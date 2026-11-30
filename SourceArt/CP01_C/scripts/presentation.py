# Source gallery plus linked-data assembly scene. These are Blender previews only.
# Exact island width after sculpted corrections.
lo=min(v.co.x for v in main.data.vertices);hi=max(v.co.x for v in main.data.vertices)
for v in main.data.vertices:v.co.x=(v.co.x-(lo+hi)/2)*45/(hi-lo)
# Correct normals on directly combined terrain data and mark each reusable object as a Blender asset.
import bmesh
for ob in assets:
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    ob.asset_mark();ob.asset_data.description=ob['design_notes'] or 'Original AETHER low-poly '+ob['asset_category']+' asset; metres; identity scale and rotation'
    ob.asset_data.author='AETHER'
    ob.asset_data.tags.new(ob['asset_category']);ob.asset_data.tags.new('low-poly');ob.asset_data.tags.new('original')
# Shared presentation-only floor material; not used by source assets.
floor_mat=material('StudioFloor','293C43')
# Add text labels and staging floors. These are explicitly outside the asset inventory.
floors={};labels={}
for cat,center,size in [('Terrain',(20,0,-14.5),(103,61,.15)),('Forest',(101,4,-.12),(32,23,.15)),('Natural',(99,-18,-.12),(26,17,.15)),('Exploration',(142,5,-.12),(35,24,.15))]:
    g=Geo();g.box(center,size,'RockShadow');mesh=bpy.data.meshes.new('STUDIO_'+cat);mesh.from_pydata(g.v,[],g.f);mesh.materials.append(floor_mat)
    floor=bpy.data.objects.new('STUDIO_Floor_'+cat,mesh);C['Studio'].objects.link(floor);floors[cat]=floor
for ob in assets:
    cat=ob['asset_category']
    if cat not in ('Forest','Natural','Exploration'):continue
    txt=bpy.data.curves.new('LABEL_'+ob.name,type=next(i.identifier for i in bpy.data.curves.bl_rna.functions['new'].parameters['type'].enum_items if i.identifier=='FONT'))
    txt.body=ob.name.split('_',2)[2].replace('_',' ');txt.size=.25 if cat=='Forest' else .23;txt.align_x=next(i.identifier for i in txt.bl_rna.properties['align_x'].enum_items if i.identifier=='CENTER');txt.extrude=0
    txt.materials.append(M[I['WoodEnd']]);lab=bpy.data.objects.new('LABEL_'+ob.name,txt);C['Studio'].objects.link(lab)
    lab.location=(ob.location.x,ob.location.y-ob.dimensions.y*.5-.6,.012);labels[ob.name]=lab
scene.eevee.taa_render_samples=32
scene.render.resolution_x=1600;scene.render.resolution_y=1050
# Fill light to keep underside and shaded faces legible. Low-cost preview lighting only.
fill_d=bpy.data.lights.new('AE_StudioFill',type=next(i.identifier for i in bpy.types.Light.bl_rna.properties['type'].enum_items if i.identifier=='SUN'))
fill=bpy.data.objects.new('AE_StudioFill',fill_d);C['Studio'].objects.link(fill);fill.rotation_euler=(1.8,.4,2.4);fill_d.energy=.8;fill_d.color=(.61,.75,1)
# Catalog framing specified in metres; no geometry temporarily scaled for screenshots.
shots={
 'Terrain':((67,-86,58),(20,0,-2),98),
 'Forest':((101,-30,20),(101,4,3.3),29),
 'Natural':((100,-43,17),(99,-18,1.1),24),
 'Exploration':((159,-35,25),(142,5,1.1),34),
 'Atmosphere':((218,-50,28),(194,0,-1),40),
 'Forest_Detail':((101,-17,11),(100,-.2,.4),23),
 'Terrain_Modules':((54,-42,24),(44,-2,2),38)
}
def render_gallery(key):
    cat=key.split('_')[0]
    for ob in assets:ob.hide_render=(ob['asset_category']!=cat or (key=='Forest_Detail' and ob.location.y>4) or (key=='Terrain_Modules' and ob==main))
    for catkey,floor in floors.items():floor.hide_render=catkey!=cat or key=='Terrain_Modules'
    for name,lab in labels.items():lab.hide_render=bpy.data.objects[name].hide_render
    eye,target,scale=shots[key];point_camera(eye,target,scale)
    scene.render.filepath=str(EVIDENCE/(key.lower()+'_overview.png'))
    bpy.ops.render.render(write_still=True)
    print('Saved evidence:',scene.render.filepath)

# Separate linked-data composition preview, with no destructive edits to sources.
hero=bpy.data.scenes.new('AETHER_Sunset_Composition')
hero.render.engine=scene.render.engine;hero.world=world.copy();hero.world.name='AE_PeachWorld'
bg=next(n for n in hero.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.42,.25,.20,1);bg.inputs['Strength'].default_value=.65
hero.unit_settings.system=scene.unit_settings.system;hero.unit_settings.scale_length=1
hero.render.resolution_x=1600;hero.render.resolution_y=1100;hero.render.resolution_percentage=100;hero.eevee.taa_render_samples=32
hero.view_settings.view_transform=scene.view_settings.view_transform
hc=bpy.data.collections.new('PREVIEW_LinkedAssembly');hero.collection.children.link(hc)
instances=[]
def instance(source,loc,rot=0,scale=1,name=None):
    src=bpy.data.objects[source] if isinstance(source,str) else source
    ob=bpy.data.objects.new(name or 'PREVIEW_'+src.name+'_'+str(len(instances)),src.data);hc.objects.link(ob);ob.location=loc;ob.rotation_euler.z=rot;ob.scale=(scale,)*3;ob['source_asset']=src.name;instances.append(ob);return ob
instance(main,(0,0,0),name='PREVIEW_MainIsland')
# Place all grounded pieces using an actual vertical surface ray, not guessed height.
def height(x,y):
    ok,p,normal,idx=main.ray_cast(Vector((x,y,25)),Vector((0,0,-1)))
    return p.z if ok else None
coords=[(-12,6,0,1),(-8,7,1,.92),(-4,9,0,.90),(1,10,1,.88),(7,8,0,.92),(11,5,2,1),(-13,0,1,.93),(-10,-4,2,1.1),(10,-2,0,.9),(13,1,2,1.0),(-5,5,2,.95),(6,3,1,.82)]
tree_names=['AE_FOR_Pine_A_Tall','AE_FOR_Pine_B_Wide','AE_FOR_Pine_C_Young']
for j,(x,y,kind,s) in enumerate(coords):
    z=height(x,y)
    if z is not None:instance(tree_names[kind],(x,y,z),j*.81,s)
# Keep broad front-centre and the walking route open.
for j,(x,y) in enumerate([(-7,-8),(-5,-5),(-3,-2),(-1,1)]):instance('AE_EXP_Path_Straight',(x,y,height(x,y)+.02),-.52)
instance('AE_EXP_LookoutPlatform',(12,-6,height(12,-6)),.4,.78)
instance('AE_EXP_Bench',(-1,-6,height(-1,-6)),.15)
instance('AE_EXP_Signpost',(-6,-7,height(-6,-7)),.2)
instance('AE_EXP_Lantern',(-2,-6,height(-2,-6)+.01))
for j,(x,y) in enumerate([(-9,-7),(6,-6),(8,1),(-3,7)]):instance('AE_NAT_MossyRock',(x,y,height(x,y)),j, .65 if j%2 else .85)
for j,(x,y) in enumerate([(-9,3),(8,5),(-10,-5),(6,-4),(-3,4)]):instance('AE_FOR_Bush',(x,y,height(x,y)),j)
for j,(x,y) in enumerate([(-6,-8),(-4,-6),(2,-5),(7,-4),(-8,1),(4,6)]):instance('AE_FOR_GrassClump',(x,y,height(x,y)),j*1.8,1.5)
instance('AE_ATM_DistantIsland',(-36,40,-2),.7,1.5)
instance('AE_ATM_DistantIsland',(35,46,-9),-.7,.9)
instance('AE_ATM_Cloud_A',(-29,24,13),.1,1.4)
instance('AE_ATM_Cloud_B',(29,30,8),.3,1.3)
instance('AE_ATM_SuspendedRockFormation',(-19,-2,-9),.8)
# Presentation camera and lights are copied as objects, not source assets.
for lamp in [sun,fill]:
    ob=lamp.copy();ob.data=lamp.data.copy();hero.collection.objects.link(ob)
hcam=bpy.data.objects.new('AE_HeroCamera',camd.copy());hero.collection.objects.link(hcam);hero.camera=hcam
hcam.data.type=next(i.identifier for i in hcam.data.bl_rna.properties['type'].enum_items if i.identifier=='ORTHO');hcam.data.ortho_scale=69
hcam.location=(60,-92,49);hcam.rotation_euler=(Vector((0,2,-.8))-hcam.location).to_track_quat('-Z','Y').to_euler()
hero['purpose']='Linked-data visual review scene; not a Unity scene or playable environment'
print('Composition instances:',len(instances))
bpy.context.view_layer.update()
