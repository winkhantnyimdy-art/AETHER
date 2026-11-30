"""CP02-A only. Run in a separate Blender --background --factory-startup process.
Creates new character work; never opens or changes the CP01 libraries or Unity files.
The reference's hidden side/back surfaces are conservative design proposals.
"""
import bpy
import bmesh
import math
import json
from pathlib import Path
from mathutils import Vector

ROOT = Path(r'C:\Users\jpas\Documents\all in one\AETHER')
BASE = ROOT/'SourceArt/CP02_Character/CP02_A'
PROD = BASE/'production'
REVIEW = BASE/'Review'
REF = ROOT/'SourceArt/CP02_Character/References/Young_Explorer_Reference.jpg'
WORK = PROD/'AETHER_CP02_A_Silhouette_working_001.blend'
if WORK.exists():
    raise RuntimeError('Refusing to overwrite an existing character file')
for p in (PROD, REVIEW):
    p.mkdir(parents=True, exist_ok=True)

# Factory scene only. The user's live Blender session is a different process.
if bpy.data.filepath:
    raise RuntimeError('Builder requires an unsaved factory scene')
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for col in list(bpy.data.collections):
    bpy.data.collections.remove(col)
scene = bpy.context.scene
scene.name = 'AETHER_CP02_A_Silhouette_Review'

def enum(owner, prop, wanted):
    items = owner.bl_rna.properties[prop].enum_items
    found = [i.identifier for i in items if i.identifier == wanted or i.name == wanted]
    if not found:
        raise RuntimeError(f'{prop}: {wanted} unavailable; options={[i.identifier for i in items]}')
    return found[0]

scene.unit_settings.system = enum(scene.unit_settings, 'system', 'Metric')
scene.unit_settings.scale_length = 1.0
cols = {}
for name in ['01_Hood', '02_Face_Eyes', '03_Layered_Scarf', '04_Tunic_Sleeves',
             '05_Leather_Straps_Pouch', '06_Trousers_Hands', '07_Chunky_Boots',
             '90_Reference_Viewport_Only', '99_Review_Stage']:
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    cols[name] = c
character = []

def link(obj, collection, is_character=True):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    cols[collection].objects.link(obj)
    if is_character:
        character.append(obj)
    return obj

def rgb(hex_color):
    cs = [int(hex_color[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in cs)

def material(name, color, rough=.78, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    rgba = (*rgb(color), 1)
    shader.inputs['Base Color'].default_value = rgba
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    m.diffuse_color = rgba
    return m

M = {
 'hood': material('TMP_Ivory_Hood', 'E8D8B8'),
 'tunic': material('TMP_Cream_Tunic', 'DFCB9F'),
 'hem': material('TMP_Cream_Hem_Layer', 'D2B98B'),
 'scarf': material('TMP_Light_Scarf', 'EDDFC0'),
 'scarf_shadow': material('TMP_Scarf_Underfold', 'D9C8A6'),
 'face': material('TMP_Pale_Face_Hands', 'E2CDA5'),
 'inner': material('TMP_Hood_Shadow_Lining', '51473B'),
 'eye': material('TMP_Dark_Round_Eyes', '211A18', .27),
 'eye_rim': material('TMP_Eye_Rim', 'AF936D', .65),
 'glint': material('TMP_Eye_Highlight', 'F8E9C7', .24),
 'leather': material('TMP_Brown_Leather', '82634D'),
 'leather_light': material('TMP_Leather_Edges', 'A08460'),
 'pouch': material('TMP_Hip_Pouch_Brown', '95755E'),
 'metal': material('TMP_Muted_Buckle', 'C2B89D', .55, .18),
 'pants': material('TMP_Dark_Plum_Trousers', '665765'),
 'teal': material('TMP_Boot_Teal', '5B8882'),
 'sole': material('TMP_Heavy_Boot_Soles', '7B6B51'),
 'pink_reserved': material('TMP_Pink_Palette_Reserved_No_Decals', 'C96F78'),
 'ground': material('REVIEW_Dark_Ground', '273139'),
}

def smooth(obj):
    for f in obj.data.polygons:
        f.use_smooth = True
    return obj

def mod(obj, name, kind):
    k = enum(bpy.types.Modifier, 'type', kind)
    return obj.modifiers.new(name, k)

def subdiv(obj, level=1):
    s = mod(obj, 'Editable soft blockout surface', 'SUBSURF')
    s.levels = level
    s.render_levels = level
    return s

def solid(obj, thickness=.006):
    s = mod(obj, 'Editable cloth thickness', 'SOLIDIFY')
    s.thickness = thickness
    s.offset = 0
    return s

def mesh(name, verts, faces, mat, col, soft=True):
    data = bpy.data.meshes.new(name+'_Mesh')
    data.from_pydata(verts, [], faces)
    data.validate()
    data.update()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new(name, data)
    cols[col].objects.link(obj)
    character.append(obj)
    data.materials.append(M[mat])
    if soft:
        smooth(obj)
    return obj

def ellipsoid(name, loc, radii, mat, col, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    for v in obj.data.vertices:
        v.co.x *= radii[0]
        v.co.y *= radii[1]
        v.co.z *= radii[2]
    obj.data.materials.append(M[mat])
    link(obj, col)
    smooth(obj)
    return obj

def box(name, loc, size, mat, col, bevel=.012):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    for v in obj.data.vertices:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    obj.data.materials.append(M[mat])
    link(obj, col)
    if bevel:
        b = mod(obj, 'Rounded blockout edges', 'BEVEL')
        b.width = bevel
        b.segments = 3
    return obj

def catmull(points, steps=4, closed=True):
    out = []
    p = [Vector(x) for x in points]
    count = len(p) if closed else len(p)-1
    for i in range(count):
        p0 = p[(i-1)%len(p)] if closed else p[max(i-1,0)]
        p1 = p[i]
        p2 = p[(i+1)%len(p)]
        p3 = p[(i+2)%len(p)] if closed else p[min(i+2,len(p)-1)]
        for j in range(steps):
            t = j/steps
            out.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
    if not closed:
        out.append(p[-1])
    return out

def loft_axis(name, start, end, profiles, mat, col, n=24, depth_ratio=1.0):
    a, b = Vector(start), Vector(end)
    direction = (b-a).normalized()
    u = Vector((0,1,0))
    v = direction.cross(u).normalized()
    verts = []
    for t, r in profiles:
        center = a.lerp(b,t)
        for j in range(n):
            theta = 2*math.pi*j/n
            co = center + u*(r*depth_ratio*math.cos(theta)) + v*(r*math.sin(theta))
            verts.append(tuple(co))
    faces = []
    for k in range(len(profiles)-1):
        for j in range(n):
            faces.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
    faces += [tuple(reversed(range(n))), tuple((len(profiles)-1)*n+j for j in range(n))]
    return mesh(name, verts, faces, mat, col)

def cloth_panel(name, points, mat='tunic'):
    obj = mesh(name, points, [tuple(range(len(points)))], mat, '04_Tunic_Sleeves', False)
    solid(obj,.008)
    b = mod(obj, 'Soft panel edge', 'BEVEL')
    b.width=.004
    b.segments=2
    return obj

def ribbon(name, points, width, mat='leather'):
    path = catmull(points,6,False)
    verts=[]
    for i,p in enumerate(path):
        tangent=(path[min(i+1,len(path)-1)]-path[max(i-1,0)])
        side=Vector((tangent.z,0,-tangent.x))
        if side.length < .00001:
            side=Vector((1,0,0))
        side.normalize()
        verts.extend([tuple(p-side*width/2),tuple(p+side*width/2)])
    obj=mesh(name, verts, [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(path)-1)],mat,'05_Leather_Straps_Pouch')
    solid(obj,.009)
    b=mod(obj,'Soft leather edge','BEVEL')
    b.width=.003
    b.segments=2
    return obj

# Hood: a real open shell, not a sphere/cone with a face pasted on it.
outer=[(0,1.307),(.04,1.277),(.08,1.213),(.133,1.16),(.169,1.095),(.192,1.02),(.207,.94),(.194,.89),(.11,.872),(0,.88),(-.11,.88),(-.198,.90),(-.20,.94),(-.17,1.03),(-.142,1.115),(-.095,1.18),(-.047,1.235)]
opening=[(0,1.079),(.045,1.074),(.083,1.059),(.119,1.035),(.147,1.00),(.161,.965),(.17,.926),(.142,.901),(.082,.892),(0,.892),(-.082,.892),(-.144,.902),(-.171,.924),(-.15,.969),(-.126,1.008),(-.086,1.05),(-.043,1.073)]
outer=catmull(outer,4)
opening=catmull(opening,4)
n=len(outer)
verts=[]
for t in [0,.035,.15,.35,.58,.8,1.0]:
    for j,(a,b) in enumerate(zip(opening,outer)):
        p=a.lerp(b,t)
        theta=2*math.pi*j/n
        y=-.173+.128*t-.024*math.sin(math.pi*t)
        y+=.006*math.cos(5*theta)*math.sin(math.pi*t)
        y+=.065*t*max(0,(p.y-1.15)/.16)
        verts.append((p.x,y,p.y))
# Rear hood sections retain the pointed silhouette but provide believable depth.
for scale,y in [(.98,.015),(.91,.09),(.74,.16),(.38,.195),(.06,.202)]:
    for p in outer:
        verts.append((p.x*scale,y,1.045+(p.y-1.045)*scale))
levels=len(verts)//n
faces=[]
for k in range(levels-1):
    for j in range(n):
        faces.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
faces.append(tuple((levels-1)*n+j for j in range(n)))
hood=mesh('AE_CH_Hood_Open_Pointed_Shell',verts,faces,'hood','01_Hood')
hood.data.materials.append(M['inner'])
subdiv(hood,1)
th=solid(hood,.009)
th.material_offset=1
th.material_offset_rim=0
hood['design_note']='Single-reference reconstruction; side/back contours are provisional.'
ellipsoid('AE_CH_Hood_Interior_Shadow',(0,.008,1.0),(.175,.118,.151),'inner','01_Hood')

# Recessed simple face and large round eyes.
ellipsoid('AE_CH_Recessed_Face',(0,-.076,.994),(.132,.073,.116),'face','02_Face_Eyes',32,20)
for side,s in [('L',1),('R',-1)]:
    x=s*.063
    ellipsoid('AE_CH_Eye_Rim_'+side,(x,-.143,1.008),(.036,.012,.039),'eye_rim','02_Face_Eyes')
    ellipsoid('AE_CH_Eye_Cream_Edge_'+side,(x,-.152,1.008),(.031,.009,.034),'face','02_Face_Eyes')
    ellipsoid('AE_CH_Large_Dark_Eye_'+side,(x,-.160,1.008),(.026,.009,.029),'eye','02_Face_Eyes')
    ellipsoid('AE_CH_Eye_Glint_'+side,(x-.007,-.169,1.02),(.0055,.002,.0065),'glint','02_Face_Eyes',16,10)

# Scarf bands: vertically flattened cloth sections with overlapping tilted folds.
def scarf_band(name,z,rx,ry,w,tilt,mat):
    verts=[]
    n,m=48,10
    for j in range(n):
        a=2*math.pi*j/n
        center=Vector((rx*math.sin(a),-ry*math.cos(a)-.012,z+tilt*math.sin(a)+.009*math.cos(2*a)))
        radial=Vector((math.sin(a),-math.cos(a),0))
        for k in range(m):
            b=2*math.pi*k/m
            p=center+radial*(.017*math.cos(b))+Vector((0,0,w*.5*math.sin(b)))
            verts.append(tuple(p))
    faces=[]
    for j in range(n):
        for k in range(m):
            faces.append((j*m+k,((j+1)%n)*m+k,((j+1)%n)*m+(k+1)%m,j*m+(k+1)%m))
    obj=mesh(name,verts,faces,mat,'03_Layered_Scarf')
    subdiv(obj,1)
    return obj
scarf_band('AE_CH_Scarf_Upper_Fold',.899,.151,.124,.064,-.026,'scarf')
scarf_band('AE_CH_Scarf_Middle_Cross_Fold',.862,.164,.128,.064,.031,'scarf_shadow')
scarf_band('AE_CH_Scarf_Lower_Fold',.826,.150,.116,.055,-.018,'scarf')

# Loose tunic, with the center front lifted above asymmetric hanging panels.
verts=[]
n=48
profiles=[(.812,.106,.078),(.78,.137,.094),(.70,.153,.100),(.60,.16,.106),(.49,.174,.117),(.405,.187,.126)]
for k,(z,rx,ry) in enumerate(profiles):
    for j in range(n):
        a=2*math.pi*j/n
        fold=1+.018*math.cos(6*a)
        zz=z
        if k==len(profiles)-1:
            zz+=.013*math.sin(3*a+.4)+.045*max(0,math.cos(a))**16
        verts.append((rx*math.sin(a)*fold,-ry*math.cos(a)*fold,zz))
faces=[]
for k in range(len(profiles)-1):
    for j in range(n):
        faces.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
faces.append(tuple(reversed(range(n))))
tunic=mesh('AE_CH_Tunic_Main_Loose_Shell',verts,faces,'tunic','04_Tunic_Sleeves')
subdiv(tunic,1)
solid(tunic,.007)
cloth_panel('AE_CH_Asymmetric_Front_Panel_R', [(-.145,-.115,.62),(-.024,-.126,.60),(-.028,-.137,.401),(-.064,-.134,.369),(-.078,-.127,.326),(-.16,-.10,.35),(-.182,-.09,.407)])
cloth_panel('AE_CH_Asymmetric_Front_Panel_L',[(.016,-.123,.59),(.154,-.104,.61),(.178,-.105,.39),(.148,-.12,.343),(.061,-.134,.375),(.03,-.137,.415)],'hem')
cloth_panel('AE_CH_Left_Long_Hem_Tab',[(.163,-.015,.48),(.188,-.012,.47),(.217,-.025,.322),(.205,-.026,.307)],'tunic')
cloth_panel('AE_CH_Right_Side_Hem_Tab',[(-.17,-.007,.48),(-.192,-.01,.47),(-.218,-.014,.37),(-.206,-.015,.355)],'hem')

# Bell-shaped sleeves, simple leather cuffs, understated mitten blockouts.
for side,s in [('L',1),('R',-1)]:
    start=(s*.128,0,.763)
    end=(s*.282,-.013,.607)
    sleeve=loft_axis('AE_CH_Wide_Sleeve_'+side,start,end,[(0,.067),(.12,.079),(.5,.099),(.9,.099),(1,.094)],'tunic','04_Tunic_Sleeves',28,.86)
    subdiv(sleeve,1)
    d=(Vector(end)-Vector(start)).normalized()
    lo=Vector(end)-d*.018
    hi=Vector(end)+d*.025
    loft_axis('AE_CH_Leather_Cuff_'+side,lo,hi,[(0,.096),(.12,.100),(.88,.100),(1,.094)],'leather','05_Leather_Straps_Pouch',24,.88)
    hand=ellipsoid('AE_CH_Hand_Blockout_'+side,(s*.323,-.018,.539),(.033,.027,.058),'face','06_Trousers_Hands')
    hand.rotation_euler.y=-s*.35
    ellipsoid('AE_CH_Thumb_Blockout_'+side,(s*.293,-.037,.55),(.014,.020,.029),'face','06_Trousers_Hands',20,12)
    cap=box('AE_CH_Shoulder_Leather_'+side,(s*.143,.002,.773),(.087,.158,.047),'leather','05_Leather_Straps_Pouch',.013)
    cap.rotation_euler.y=s*.48

# Short loose trouser legs, with broad knee and ankle volumes, not leggings.
for side,s in [('L',1),('R',-1)]:
    obj=loft_axis('AE_CH_Loose_Trouser_Leg_'+side,(s*.077,.014,.46),(s*.088,.005,.235),[(0,.069),(.12,.077),(.46,.073),(.63,.079),(.82,.066),(1,.049)],'pants','06_Trousers_Hands',28,1.02)
    subdiv(obj,1)

# Major leather shapes only. No stitching, symbols, charms or tiny hardware.
ribbon('AE_CH_Main_Diagonal_Chest_Strap',[(-.121,-.087,.79),(-.085,-.113,.729),(.007,-.128,.65),(.106,-.122,.574),(.174,-.101,.544)],.034)
ribbon('AE_CH_Secondary_Chest_Strap',[(.116,-.087,.792),(.071,-.112,.741),(-.018,-.134,.687),(-.083,-.122,.651)],.027,'leather_light')
ribbon('AE_CH_Main_Strap_Back_Continuation',[(-.121,.075,.79),(-.079,.099,.729),(.025,.113,.65),(.131,.117,.575),(.169,.09,.546)],.034)
# Waist strap: elliptical vertical ribbon.
vs=[]
for j in range(48):
    a=2*math.pi*j/48
    for dz in [-.015,.015]:
        vs.append((.169*math.sin(a),-.116*math.cos(a),.57+dz))
belt=mesh('AE_CH_Waist_Leather_Strap',vs,[(2*j,2*((j+1)%48),2*((j+1)%48)+1,2*j+1) for j in range(48)],'leather','05_Leather_Straps_Pouch')
solid(belt,.008)
# Prominent buckle as a simple four-bar frame.
center=Vector((-.056,-.145,.706))
angle=-.72
u=Vector((math.cos(angle),0,math.sin(angle)))
v=Vector((-math.sin(angle),0,math.cos(angle)))
for label,offset,size,axis in [('Top',v*.024,(.051,.012,.009),u),('Bottom',-v*.024,(.051,.012,.009),u),('Left',-u*.025,(.009,.012,.05),v),('Right',u*.025,(.009,.012,.05),v)]:
    o=box('AE_CH_Chest_Buckle_'+label,center+offset,size,'metal','05_Leather_Straps_Pouch',.003)
    o.rotation_euler.y=-angle
pouch=box('AE_CH_Major_Hip_Pouch_L',(.175,-.104,.493),(.132,.093,.17),'pouch','05_Leather_Straps_Pouch',.025)
pouch.rotation_euler.y=-.12
flap=box('AE_CH_Hip_Pouch_Flap_L',(.173,-.154,.555),(.131,.025,.057),'leather','05_Leather_Straps_Pouch',.014)
flap.rotation_euler.y=-.12

# Chunky layered boots: heavy soles, broad toes, teal body, tan toe cap and straps.
for side,s in [('L',1),('R',-1)]:
    x=s*.091
    box('AE_CH_Boot_Heavy_Sole_'+side,(x,-.042,.019),(.141,.224,.038),'sole','07_Chunky_Boots',.018)
    box('AE_CH_Boot_Teal_Vamp_'+side,(x,-.053,.067),(.133,.205,.094),'teal','07_Chunky_Boots',.031)
    shaft=loft_axis('AE_CH_Boot_Shaft_'+side,(x,.007,.083),(x,.01,.24),[(0,.059),(.18,.06),(.7,.061),(.95,.067),(1,.067)],'leather_light','07_Chunky_Boots',24,1.02)
    box('AE_CH_Boot_Tan_Toe_'+side,(x,-.129,.067),(.131,.063,.067),'leather_light','07_Chunky_Boots',.023)
    for z in [.131,.195]:
        box('AE_CH_Boot_Broad_Strap_'+side+'_'+str(z),(x,-.057,z),(.127,.025,.028),'leather','07_Chunky_Boots',.008)
    box('AE_CH_Boot_Teal_Side_'+side,(x+s*.059,.007,.122),(.014,.081,.101),'teal','07_Chunky_Boots',.007)

# Normalize provisional height, preserving all editable objects and modifiers.
bpy.context.view_layer.update()
def world_bounds(objects):
    dg=bpy.context.evaluated_depsgraph_get()
    points=[]
    for o in objects:
        ev=o.evaluated_get(dg)
        points.extend(ev.matrix_world@Vector(c) for c in ev.bound_box)
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]
lo,hi=world_bounds(character)
scale=1.3/(hi[2]-lo[2])
for o in character:
    o.location.z-=lo[2]
    o.location*=scale
    for v in o.data.vertices:
        v.co*=scale
    for md in o.modifiers:
        if hasattr(md,'thickness'):
            md.thickness*=scale
        if hasattr(md,'width'):
            md.width*=scale
root=bpy.data.objects.new('AE_CH_YoungExplorer_CP02_A_ROOT',None)
scene.collection.objects.link(root)
for o in character:
    o.parent=root
root['checkpoint']='CP02-A silhouette blockout ONLY; awaiting visual approval'
root['provisional_height_m']=1.3
root['front_axis']='-Y; character left = +X'
root['not_included']='No rig, animation, UV textures, fine symbols, charms, Unity integration'
root['reference_sha256']='3ece80afca5b92fd8126ebf848db26ae97e43b16aa7f0b6720fb18286e4068cc'

# Packed viewport reference; it never appears in rendered review views.
img=bpy.data.images.load(str(REF),check_existing=True)
img.pack()
ref=bpy.data.objects.new('REF_Young_Explorer_Original_Packed',None)
cols['90_Reference_Viewport_Only'].objects.link(ref)
ref.empty_display_type=enum(ref,'empty_display_type','Image')
ref.data=img
ref.empty_display_size=1.3
ref.location=(-.9,.2,.65)
ref.rotation_euler.x=math.pi/2
ref.hide_render=True
cols['90_Reference_Viewport_Only'].hide_render=True
cols['90_Reference_Viewport_Only'].hide_viewport=True

# Neutral review stage, separate from all character collections.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
floor=bpy.context.object
floor.name='REVIEW_Ground_Not_Character'
floor.data.materials.append(M['ground'])
link(floor,'99_Review_Stage',False)
world=bpy.data.worlds.new('REVIEW_Neutral_World')
world.use_nodes=True
background=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
background.inputs['Color'].default_value=(.075,.089,.105,1)
background.inputs['Strength'].default_value=.45
scene.world=world

def point_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def area(name,loc,power,size,color):
    light=bpy.data.lights.new(name,enum(bpy.types.Light,'type','Area'))
    light.energy=power
    light.shape=enum(light,'shape','Disk')
    light.size=size
    light.color=color
    o=bpy.data.objects.new(name,light)
    cols['99_Review_Stage'].objects.link(o)
    o.location=loc
    point_at(o,(0,0,.68))
area('REVIEW_Key',(-2.2,-3.0,3.4),260,3.0,(1.0,.91,.8))
area('REVIEW_Fill',(2.5,-1.8,1.8),150,2.5,(.82,.9,1.0))
area('REVIEW_Rim',(1.0,2.0,2.8),250,2.5,(1.0,.96,.86))
views={
 'Front':((0,-4,.65),(0,0,.65)),
 'Back':((0,4,.65),(0,0,.65)),
 'Left':((4,0,.65),(0,0,.65)),
 'Right':((-4,0,.65),(0,0,.65)),
 'ThreeQuarter':((2.5,-4,1.4),(0,0,.65)),
 'ReferenceAngle':((.65,-4,1.03),(0,0,.65)),
}
for label,(pos,target) in views.items():
    cam=bpy.data.cameras.new('REVIEW_'+label+'_Camera')
    cam.type=enum(cam,'type','Orthographic')
    cam.ortho_scale=1.50
    cam.lens=60
    ob=bpy.data.objects.new('REVIEW_'+label+'_Camera',cam)
    cols['99_Review_Stage'].objects.link(ob)
    ob.location=pos
    point_at(ob,target)
scene.render.resolution_x=900
scene.render.resolution_y=1100
scene.render.resolution_percentage=100
scene.render.image_settings.file_format=enum(scene.render.image_settings,'file_format','PNG')
scene.render.film_transparent=False
# Keep factory EEVEE engine; its identifier was inspected before this build.
scene.render.engine=scene.render.engine
scene.render.image_settings.color_mode=enum(scene.render.image_settings,'color_mode','RGBA')
scene.camera=bpy.data.objects['REVIEW_ReferenceAngle_Camera']
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_perspective=enum(a.spaces.active.region_3d,'view_perspective','Camera')
            a.spaces.active.overlay.show_overlays=False
            a.spaces.active.clip_end=1000
for obj in bpy.context.view_layer.objects:
    obj.select_set(False)
bpy.context.view_layer.objects.active=root
root.select_set(True)
text=bpy.data.texts.new('CP02_A_README')
text.write('CP02-A silhouette blockout only. Front is -Y; +X is character left.\n'
           'Height: approximately 1.3 m, provisional. No rig/animation/textures/Unity export.\n'
           'Source image packed in hidden viewport-reference collection.\n'
           'Side/back views are conservative interpretations, not supplied reference views.\n'
           'Review six named cameras. Stage is excluded from character measurements.\n'
           'Stop here and await user visual approval before detailed modeling.\n')
bpy.context.view_layer.update()
lo,hi=world_bounds(character)
summary={'blender_version':bpy.app.version_string,'file':str(WORK),'character_mesh_objects':len(character),
         'height_m':hi[2]-lo[2],'width_m':hi[0]-lo[0],'depth_m':hi[1]-lo[1],
         'base_mesh_vertices':sum(len(o.data.vertices) for o in character),
         'collections':list(cols),'views':list(views),'source_reference':str(REF),
         'rigged':False,'animated':False,'fine_decoration':False,'unity_export':False}
(PROD/'working_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(WORK),compress=True)
print('CP02_BUILD',json.dumps(summary),flush=True)
for view in ['Front','ThreeQuarter']:
    scene.camera=bpy.data.objects['REVIEW_'+view+'_Camera']
    scene.render.filepath=str(REVIEW/('preview_'+view+'.png'))
    bpy.ops.render.render(write_still=True)
print('CP02_PREVIEWS_COMPLETE',flush=True)
