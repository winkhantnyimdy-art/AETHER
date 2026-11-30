"""Reference-driven CP02-A volume corrections only. Never changes the original working save."""
import bpy
import bmesh
import math
from pathlib import Path
from mathutils import Vector
BASE=Path(r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\CP02_A')
TARGET=BASE/'production/AETHER_CP02_A_Silhouette_working_002.blend'
if TARGET.exists():
    raise RuntimeError('Refusing to overwrite a character version')
if Path(bpy.data.filepath).name!='AETHER_CP02_A_Silhouette_working_001.blend':
    raise RuntimeError('Unexpected input')
root=bpy.data.objects['AE_CH_YoungExplorer_CP02_A_ROOT']
def enum(owner,prop,wanted):
    for i in owner.bl_rna.properties[prop].enum_items:
        if i.identifier==wanted or i.name==wanted:
            return i.identifier
    raise RuntimeError((prop,wanted))

def new_mesh(name,verts,faces,mat):
    data=bpy.data.meshes.new(name+'_Mesh')
    data.from_pydata(verts,[],faces)
    data.validate()
    data.update()
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    ob=bpy.data.objects.new(name,data)
    bpy.data.collections['04_Tunic_Sleeves'].objects.link(ob)
    data.materials.append(bpy.data.materials[mat])
    for p in data.polygons:
        p.use_smooth=True
    ob.parent=root
    return ob

# The front scarf must overlap the hood lip rather than sit behind it.
for name,dz in [('AE_CH_Scarf_Upper_Fold',.018),('AE_CH_Scarf_Middle_Cross_Fold',.014),('AE_CH_Scarf_Lower_Fold',.009)]:
    o=bpy.data.objects[name]
    o.location.y-=.04
    for v in o.data.vertices:
        # Preserve rear collar height while lifting the visible front folds.
        front=max(0,min(1,(-v.co.y+.025)/.13))
        v.co.z+=dz*front
# Blend the rear/side scarf layers with one simple underlying cloth volume.
bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1,location=(0,-.01,.87))
collar=bpy.context.object
collar.name='AE_CH_Scarf_Underlying_Collar_Volume'
for c in list(collar.users_collection):
    c.objects.unlink(collar)
bpy.data.collections['03_Layered_Scarf'].objects.link(collar)
for v in collar.data.vertices:
    v.co.x*=.142
    v.co.y*=.108
    v.co.z*=.064
for p in collar.data.polygons:
    p.use_smooth=True
collar.data.materials.append(bpy.data.materials['TMP_Scarf_Underfold'])
collar.parent=root

# Curved, tapering cloth panels replace the initially planar apron-like masses.
for name in ['AE_CH_Asymmetric_Front_Panel_R','AE_CH_Asymmetric_Front_Panel_L']:
    old=bpy.data.objects[name]
    bpy.data.objects.remove(old,do_unlink=True)

def panel(name,x0,x1,hem,mat):
    verts=[]
    rows,cols=8,9
    for j in range(rows):
        t=j/(rows-1)
        for i in range(cols):
            u=i/(cols-1)
            x=(x0*(1-u)+x1*u)*(.8+.2*t)
            f=u*(len(hem)-1)
            k=min(int(f),len(hem)-2)
            low=hem[k]*(1-(f-k))+hem[k+1]*(f-k)
            z=.665*(1-t)+low*t
            s=max(0,min(1,(.70-z)/.295))
            rx=.153+(.187-.153)*s
            ry=.10+(.126-.10)*s
            y=-ry*math.sqrt(max(.03,1-(x/rx)**2))
            y+=.009*(1-t)-.006*t
            y-=.004*math.sin(math.pi*u)*math.sin(math.pi*t)
            verts.append((x,y,z))
    faces=[]
    for j in range(rows-1):
        for i in range(cols-1):
            a=j*cols+i
            faces.append((a,a+1,a+1+cols,a+cols))
    ob=new_mesh(name,verts,faces,mat)
    sub=ob.modifiers.new('Editable cloth curvature',enum(bpy.types.Modifier,'type','SUBSURF'))
    sub.levels=1
    sub.render_levels=1
    thick=ob.modifiers.new('Editable hem thickness',enum(bpy.types.Modifier,'type','SOLIDIFY'))
    thick.thickness=.007
    thick.offset=0
    return ob
panel('AE_CH_Asymmetric_Front_Panel_R',-.174,-.026,[.369,.351,.337,.343,.376,.401],'TMP_Cream_Tunic')
panel('AE_CH_Asymmetric_Front_Panel_L',.028,.175,[.415,.382,.365,.353,.374,.397],'TMP_Cream_Hem_Layer')

# Teal accents, not teal shoes. Retain broad chunky toe/sole shapes.
for side,s in [('L',1),('R',-1)]:
    vamp=bpy.data.objects['AE_CH_Boot_Teal_Vamp_'+side]
    vamp.data.materials[0]=bpy.data.materials['TMP_Leather_Edges']
    vamp.name='AE_CH_Boot_Leather_Vamp_'+side
    accent=bpy.data.objects['AE_CH_Boot_Teal_Side_'+side]
    for v in accent.data.vertices:
        v.co.y*=1.85
        v.co.z*=.70
    accent.location.y=-.041
    accent.location.z=.086
    # Make the large temporary rounded boot and pouch blocks read as volumes.
for o in root.children:
    if o.type=='MESH' and any(m.type=='BEVEL' for m in o.modifiers):
        for p in o.data.polygons:
            p.use_smooth=True
        normals=o.modifiers.new('Blockout weighted surface normals',enum(bpy.types.Modifier,'type','WEIGHTED_NORMAL'))
        normals.keep_sharp=True

# A broad, subtle fold breaks the perfectly smooth cone reading of the hood.
hood=bpy.data.objects['AE_CH_Hood_Open_Pointed_Shell']
for v in hood.data.vertices:
    x,y,z=v.co
    if y < .025 and z > 1.09:
        influence=math.exp(-((x+.077)/.027)**2)*max(0,1-abs(z-1.16)/.12)
        v.co.y-=.012*influence
hood['blockout_adjustment']='Soft main fold only; no fine wrinkles or decorations'
bpy.context.view_layer.update()
bpy.context.scene.camera=bpy.data.objects['REVIEW_ReferenceAngle_Camera']
bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
for view in ['Front','ThreeQuarter']:
    bpy.context.scene.camera=bpy.data.objects['REVIEW_'+view+'_Camera']
    bpy.context.scene.render.filepath=str(BASE/'Review'/('refined_'+view+'.png'))
    bpy.ops.render.render(write_still=True)
print('CP02_REFINEMENT_COMPLETE',str(TARGET),flush=True)
