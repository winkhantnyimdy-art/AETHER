"""Finalize the inspected CP02-A blockout into a new file and render its review cameras."""
import bpy
import json
import hashlib
from pathlib import Path
from mathutils import Vector

BASE=Path(r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\CP02_A')
FINAL=BASE/'production/AETHER_CP02_A_YoungExplorer_Silhouette_v001.blend'
REVIEW=BASE/'Review'
if FINAL.exists():
    raise RuntimeError('Refusing to overwrite final character file')
if Path(bpy.data.filepath).name != 'AETHER_CP02_A_Silhouette_working_002.blend':
    raise RuntimeError('Only the isolated CP02-A working file may be finalized')
# Final broad-volume correction: fill unintended air gaps between scarf folds.
collar=bpy.data.objects['AE_CH_Scarf_Underlying_Collar_Volume']
for v in collar.data.vertices:
    v.co.x*=.153/.142
    v.co.y*=.134/.108
    v.co.z*=.080/.064
collar.location.y=-.034
collar.location.z=.865
# Strengthen the visible asymmetry without adding fine fringe/decorations.
hem=bpy.data.objects['AE_CH_Asymmetric_Front_Panel_R']
for v in hem.data.vertices:
    if v.co.z<.40:
        v.co.z-=.018*max(0,1-abs(v.co.x+.105)/.09)*(1-(v.co.z-.33)/.07)
scene=bpy.context.scene
root=bpy.data.objects['AE_CH_YoungExplorer_CP02_A_ROOT']
objects=[o for o in root.children if o.type=='MESH']
if any(o.type=='ARMATURE' for o in scene.objects) or len(bpy.data.actions):
    raise RuntimeError('CP02-A must contain no rig or animation')

def enum(owner,prop,wanted):
    for i in owner.bl_rna.properties[prop].enum_items:
        if i.identifier==wanted or i.name==wanted:
            return i.identifier
    raise RuntimeError((prop,wanted))

# Make the saved workspace usable without requiring shader compilation.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.color_type=enum(area.spaces.active.shading,'color_type','Material')
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.region_3d.view_perspective=enum(area.spaces.active.region_3d,'view_perspective','Camera')
scene.render.resolution_x=1000
scene.render.resolution_y=1200
scene.render.resolution_percentage=100
views=['Front','Back','Left','Right','ThreeQuarter','ReferenceAngle']
scene.camera=bpy.data.objects['REVIEW_ReferenceAngle_Camera']
scene.render.filepath='//../Review/06_ReferenceAngle.png'
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
points=[]
base_triangles=0
evaluated_triangles=0
for o in objects:
    o.data.calc_loop_triangles()
    base_triangles+=len(o.data.loop_triangles)
    ev=o.evaluated_get(dg)
    points.extend(ev.matrix_world@Vector(c) for c in ev.bound_box)
    me=ev.to_mesh()
    me.calc_loop_triangles()
    evaluated_triangles+=len(me.loop_triangles)
    ev.to_mesh_clear()
lo=[min(p[k] for p in points) for k in range(3)]
hi=[max(p[k] for p in points) for k in range(3)]
info={'checkpoint':'CP02-A silhouette blockout only; awaiting user visual approval',
      'blender_version':bpy.app.version_string,'file':str(FINAL),
      'reference_sha256':'3ece80afca5b92fd8126ebf848db26ae97e43b16aa7f0b6720fb18286e4068cc',
      'reference_packed':any(i.packed_file for i in bpy.data.images if i.source=='FILE'),
      'character_mesh_objects':len(objects),'character_dimensions_m':[hi[k]-lo[k] for k in range(3)],
      'ground_min_z_m':lo[2],'base_triangles':base_triangles,'evaluated_triangles':evaluated_triangles,
      'editable_modifiers':sum(len(o.modifiers) for o in objects),
      'armatures':sum(o.type=='ARMATURE' for o in scene.objects),'actions':len(bpy.data.actions),
      'fine_costume_details':False,'unity_export':False,
      'side_back_status':'Conservative reconstruction from one near-frontal reference; requires approval',
      'review_images':[]}
bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True)
info['blend_bytes']=FINAL.stat().st_size
info['blend_sha256']=hashlib.sha256(FINAL.read_bytes()).hexdigest()
for idx,label in enumerate(views,1):
    path=REVIEW/f'{idx:02}_{label}.png'
    if path.exists():
        raise RuntimeError('Refusing to overwrite review '+str(path))
    scene.camera=bpy.data.objects['REVIEW_'+label+'_Camera']
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    info['review_images'].append({'view':label,'file':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    print('CP02_REVIEW_CAPTURED',label,flush=True)
(BASE/'blockout_manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
print('CP02_FINAL',json.dumps(info),flush=True)
