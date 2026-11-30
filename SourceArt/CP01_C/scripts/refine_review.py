# Corrections from inspected rendered collection evidence.
# Replace angular rock-derived clouds with closed, softly faceted overlapping puffs.
for name,parts in [
 ('AE_ATM_Cloud_A',[(-3,0,.1,2.8),(-1.2,0,.35,4.2),(.9,0,.35,4.8),(2.9,.1,.0,3.1),(.5,.1,1.9,3.2)]),
 ('AE_ATM_Cloud_B',[(-3.4,0,.0,2.5),(-1.7,0,.2,3.8),(.4,0,.1,4.0),(2.5,.1,.0,3.2),(3.7,.1,-.1,1.8)])]:
    g=Geo()
    for idx,(cx,cy,cz,s) in enumerate(parts):
        rings=[];n=10
        for k,(z,r) in enumerate([(-1,.08),(-.78,.62),(-.32,.96),(.28,.97),(.76,.65),(1,.08)]):
            rings.append([(cx+s*.5*r*math.cos(2*math.pi*j/n),cy+s*.37*r*math.sin(2*math.pi*j/n),cz+s*.32*z) for j in range(n)])
        g.rings(rings,'Cloud')
    low=min(v[2] for v in g.v);g.v=[(x,y,z-low) for x,y,z in g.v]
    temp=g.object('TMP_Cloud','Atmosphere');ob=bpy.data.objects[name];ob.data=temp.data
    assets.remove(temp);bpy.data.objects.remove(temp,do_unlink=True)
    for inst in instances:
        if inst.get('source_asset')==name:inst.data=ob.data
# Uniform distant grassy cap, retaining geometric faceting instead of random color wedges.
distant=bpy.data.objects['AE_ATM_DistantIsland'];slot=next(i for i,m in enumerate(distant.data.materials) if m==M[I['Grass']])
for p in distant.data.polygons:
    if min(p.vertices)>=208 and max(p.vertices)<261:p.material_index=slot
# Ensure linked instances show the final refined island and normalized source materials.
for inst in instances:
    if inst.get('source_asset') in bpy.data.objects:inst.data=bpy.data.objects[inst['source_asset']].data
# Apply the inspected fill-light correction to the composition's separate light copy.
for lamp in hero.objects:
    if lamp.type=='LIGHT' and lamp.name.startswith('AE_StudioFill'):
        lamp.rotation_euler=fill.rotation_euler;lamp.data.energy=fill.data.energy;lamp.data.use_shadow=False
# Documentation of precise bridge connection heights after grounding.
bridge=bpy.data.objects['AE_EXP_WoodenBridge_6m']
bridge['connection_sockets_local']=f"(-3,0,{.91+bridge.get('grounding_adjustment_m',0):.4f}); (3,0,{.91+bridge.get('grounding_adjustment_m',0):.4f})"
# The catalog source ground assets keep zero local lower Z, all are flat shaded.
for ob in assets:
    for p in ob.data.polygons:p.use_smooth=False
scene['library_stage']='visual_review_refined'
bpy.context.view_layer.update()
def render_hero():
    hero.render.filepath=str(EVIDENCE/'sunset_composition.png')
    bpy.ops.render.render(write_still=True,scene=hero.name)
    print('Saved evidence:',hero.render.filepath)
# Close-up of the smallest forest assets at their actual scale.
def render_micro():
    visible=['AE_FOR_GrassClump','AE_FOR_Wildflower']
    for ob in assets:ob.hide_render=ob.name not in visible
    for cat,f in floors.items():f.hide_render=cat!='Forest'
    for name,lab in labels.items():lab.hide_render=name not in visible
    point_camera((95.5,-6,3.6),(95.5,0,.3),5.3)
    scene.render.filepath=str(EVIDENCE/'forest_micro_detail.png');bpy.ops.render.render(write_still=True)
    print('Saved evidence:',scene.render.filepath)
print('Cloud silhouette revisions applied; sources and linked assembly synchronized.')
