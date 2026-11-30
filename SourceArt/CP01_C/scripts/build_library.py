"""AETHER original asset construction. Run only in the new CP01-C Blender working file.
Geometry is deterministic and built in metres. No external dependencies or assets.
"""
import bpy, math, random, json, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path('C:/Users/jpas/Documents/all in one/AETHER/SourceArt/CP01_C')
OUT=ROOT/'production'
OUT.mkdir(parents=True,exist_ok=True)
EVIDENCE=ROOT/'evidence'
EVIDENCE.mkdir(exist_ok=True)
original=Path(bpy.data.filepath)
assert original.name=='CP01_B_SunsetIsland.blend', 'Start from inspected reference file only'
initial=OUT/'AETHER_CP01_C_working_001.blend'
assert not initial.exists(), 'Never overwrite an existing blend'
reference_hash=hashlib.sha256(original.read_bytes()).hexdigest()
bpy.ops.wm.save_as_mainfile(filepath=str(initial))
assert Path(bpy.data.filepath)==initial
# All subsequent removals affect only the new working copy, not the reference file.
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob,do_unlink=True)
for col in list(bpy.data.collections): bpy.data.collections.remove(col)
scene=bpy.context.scene
scene.name='AETHER_AssetLibrary'
scene.unit_settings.system=next(i.identifier for i in scene.unit_settings.bl_rna.properties['system'].enum_items if i.identifier=='METRIC')
scene.unit_settings.scale_length=1.0
for mat in list(bpy.data.materials):
    if mat.users==0: bpy.data.materials.remove(mat)
C={}
for key,title in [('Terrain','A_TERRAIN'),('Forest','B_FOREST'),('Natural','C_NATURAL_PROPS'),('Exploration','D_EXPLORATION'),('Atmosphere','E_ATMOSPHERIC_GEOMETRY'),('Studio','Z_PRESENTATION')]:
    c=bpy.data.collections.new(title); scene.collection.children.link(c); C[key]=c
# Hex swatches converted from sRGB to linear for physically lit material nodes.
def linear(x): return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def material(name,h,emission=0):
    rgb=tuple(linear(int(h[i:i+2],16)/255) for i in (0,2,4))
    m=bpy.data.materials.new('MAT_AE_'+name);m.use_nodes=True
    n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value=(*rgb,1);n.inputs['Roughness'].default_value=.86
    if emission:
        n.inputs['Emission Color'].default_value=(*rgb,1);n.inputs['Emission Strength'].default_value=emission
    m.diffuse_color=(*rgb,1)
    return m
spec=[('RockShadow','57586B'),('RockMid','827D8B'),('RockLight','B0A0A0'),('RockWarm','C5AA9A'),('Soil','6F665C'),('Grass','88A678'),('GrassLight','ADC08B'),('GrassShade','647E64'),('PineDark','264F49'),('Pine','3C7160'),('PineLight','68957A'),('Bark','685248'),('Wood','A7815D'),('WoodLight','C8A675'),('WoodEnd','D7BC8B'),('Iron','384650'),('Petal','EBC0AE'),('FlowerHeart','EDC46D'),('Cloud','E8D9D0'),('CloudShade','B3B5C6'),('Water','8AC3CC'),('WaterLight','C3E5DF')]
M=[material(n,h) for n,h in spec]+[material('LanternGlow','FFD58E',2.0)]
I={n:i for i,(n,_) in enumerate(spec)};I['LanternGlow']=len(M)-1
assets=[]
class Geo:
    def __init__(self): self.v=[];self.f=[];self.mi=[]
    def face(self,inds,mat): self.f.append(tuple(inds));self.mi.append(I[mat] if isinstance(mat,str) else mat)
    def rings(self,rings,mat,cap=True,tri=False,seed=0):
        start=len(self.v); n=len(rings[0]); rng=random.Random(seed)
        for ring in rings:self.v.extend(ring)
        choices=mat if isinstance(mat,list) else [mat]
        if cap:self.face([start+j for j in reversed(range(n))],choices[0])
        for k in range(len(rings)-1):
            for j in range(n):
                a=start+k*n+j;b=start+k*n+(j+1)%n;c=b+n;d=a+n
                m=rng.choice(choices)
                if tri and rng.random()<.72:
                    self.face((a,b,c),m);self.face((a,c,d),rng.choice(choices))
                else:self.face((a,b,c,d),m)
        if cap:self.face([start+(len(rings)-1)*n+j for j in range(n)],choices[-1])
    def beam(self,a,b,r1,r2=None,mat='Bark',sides=7,phase=0):
        a,b=Vector(a),Vector(b);z=(b-a).normalized(); ref=Vector((0,0,1)) if abs(z.z)<.95 else Vector((1,0,0)); x=z.cross(ref).normalized();y=z.cross(x).normalized()
        r2=r1 if r2 is None else r2
        rings=[[tuple(p+r*(math.cos(2*math.pi*j/sides+phase)*x+math.sin(2*math.pi*j/sides+phase)*y)) for j in range(sides)] for p,r in [(a,r1),(b,r2)]]
        self.rings(rings,mat)
    def box(self,center,size,mat='Wood',yaw=0):
        cx,cy,cz=center;sx,sy,sz=[s/2 for s in size];co,si=math.cos(yaw),math.sin(yaw)
        def p(x,y,z):return(cx+x*co-y*si,cy+x*si+y*co,cz+z)
        self.rings([[p(x,y,z) for x,y in [(-sx,-sy),(sx,-sy),(sx,sy),(-sx,sy)]] for z in [-sz,sz]],mat)
    def rock(self,center,size,seed=0,colors=None):
        rng=random.Random(seed);cx,cy,cz=center;sx,sy,sz=size;n=rng.choice([7,8,9]);r=[rng.uniform(.78,1.12) for _ in range(n)];rings=[]
        for k,(z,f) in enumerate([(0,.67),(.20,1),(.64,.91),(1,.39)]):
            rings.append([(cx+sx*.5*f*r[j]*math.cos(j*2*math.pi/n+.12*k)+.08*sx*z,cy+sy*.5*f*r[j]*math.sin(j*2*math.pi/n+.12*k),cz+sz*(z+rng.uniform(-.065,.065) if k in (1,2) else z)) for j in range(n)])
        self.rings(rings,colors or ['RockMid','RockLight','RockWarm'],tri=True,seed=seed)
    def object(self,name,category,loc=(0,0,0),origin='ground contact at local Z=0',notes=''):
        mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(self.v,[],self.f);mesh.update()
        # Keep only used material slots. Recalculate normals explicitly.
        used=sorted(set(self.mi)); remap={m:i for i,m in enumerate(used)}
        for m in used:mesh.materials.append(M[m])
        for p,m in zip(mesh.polygons,self.mi):p.material_index=remap[m];p.use_smooth=False
        import bmesh
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        ob=bpy.data.objects.new(name,mesh);C[category].objects.link(ob);ob.location=loc
        ob['asset_category']=category;ob['origin_convention']=origin;ob['design_notes']=notes;ob['unit']='metre';ob['source']='Original procedural construction in Blender; editable mesh'
        assets.append(ob);return ob

def island(name,width,depth,drop,loc,seed=10):
    rng=random.Random(seed);g=Geo();n=26; a=[j*2*math.pi/n for j in range(n)]
    outline=[1+.105*math.sin(t*3+.8)+.075*math.cos(t*5-.6)+rng.uniform(-.04,.04) for t in a]
    # Order bottom -> top. Abrupt radius changes create eroded shelves, not uniform nested boxes.
    profiles=[(-drop,.07,2.1,-1.1),(-drop*.88,.28,1.6,-.6),(-drop*.66,.51,.5,.1),(-drop*.49,.73,-.5,.2),(-drop*.44,.87,-.4,.1),(-drop*.27,.88,.1,0),(-drop*.23,1,.1,0),(-.70,.94,0,0),(.12,.84,0,0)]
    rings=[]
    for k,(z,f,ox,oy) in enumerate(profiles):
        rings.append([(width*.5*f*outline[j]*math.cos(t)+ox,depth*.5*f*outline[j]*math.sin(t)+oy,z+(rng.uniform(-.35,.35) if k not in (0,8) else rng.uniform(-.10,.10))) for j,t in enumerate(a)])
    g.v.extend(rings[0]);g.face(list(reversed(range(n))),'RockShadow')
    for k in range(1,len(rings)):
        old=len(g.v)-n;new=len(g.v);g.v.extend(rings[k])
        for j in range(n):
            q=(old+j,old+(j+1)%n,new+(j+1)%n,new+j)
            palette=['RockShadow','RockMid'] if k<3 else ['RockMid','RockLight','RockWarm'] if k<7 else ['Soil','RockWarm'] if k==7 else ['Grass','GrassLight','GrassShade']
            if k in (3,5,7):g.face(q,rng.choice(palette))
            else:g.face(q[:3],rng.choice(palette));g.face((q[0],q[2],q[3]),rng.choice(palette))
    outer=len(g.v)-n;inner=len(g.v)
    for j,t in enumerate(a):g.v.append((width*.5*.40*outline[j]*math.cos(t),depth*.5*.40*outline[j]*math.sin(t),.18+.12*math.sin(2*t)))
    for j in range(n):g.face((outer+j,outer+(j+1)%n,inner+(j+1)%n,inner+j),rng.choice(['Grass','Grass','GrassLight']))
    center=len(g.v);g.v.append((0,0,.25))
    for j in range(n):g.face((inner+j,inner+(j+1)%n,center),rng.choice(['Grass','Grass','GrassLight']))
    # Normalize exact overall X width, keeping intentional asymmetry.
    lo=min(v[0] for v in g.v);hi=max(v[0] for v in g.v)
    g.v=[((x-(hi+lo)/2)*width/(hi-lo),y,z) for x,y,z in g.v]
    return g.object(name,'Terrain',loc,origin='plateau centre; local Z=0 is the nominal walking datum',notes='Closed layered shell with tapered offset underside and broad near-level interior; no collision/LOD authored')

main=island('AE_TRN_Island_Main_45m',45,34,13.5,(0,0,0))
# Modules: all dimensions in metres; intentionally nonmatching contours are dressed with ledges.
for name,size,pos,seed in [
 ('Cliff_Buttress_A',(7,4,8),(35,8,0),31),('Cliff_Buttress_B',(5,4.8,6),(44,8,0),37),('Cliff_Ridge_C',(10,4,5),(54,8,0),41),
 ('RockLedge_A',(6,3.5,1.4),(35,-2,0),51),('RockLedge_B',(4,2.2,1),(44,-2,0),56),
 ('StoneSpire_A',(3.7,3.3,7.5),(54,-2,0),63)]:
    g=Geo();g.rock((0,0,0),size,seed);g.object('AE_TRN_'+name,'Terrain',pos,notes='Irregular faceted module; overlaps designed to conceal joins')
# Grass sections: complete shallow natural slabs with a separately colored faceted cap.
for name,sx,sy,pos,seed in [('GrassSection_A',7,5,(34,-11,0),74),('GrassSection_B',5,4,(44,-11,0),77)]:
    g=Geo();r=random.Random(seed);n=10;radius=[r.uniform(.85,1.1) for _ in range(n)]
    rings=[]
    for z,f in [(0,.82),(.5,1),(.72,.94)]:rings.append([(sx*.5*f*radius[j]*math.cos(j*2*math.pi/n),sy*.5*f*radius[j]*math.sin(j*2*math.pi/n),z) for j in range(n)])
    g.rings(rings,['Soil','RockWarm']);g.mi[-1]=I['Grass'];g.object('AE_TRN_'+name,'Terrain',pos)
small=island('AE_TRN_FloatingRock_Small',9,7,5,(55,-13,0),87)
# Presentation only. One camera reused for collection images; another scene will host composition.
world=bpy.data.worlds.new('AE_StudioWorld');world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.30,.34,.40,1);bg.inputs['Strength'].default_value=.55;scene.world=world
camd=bpy.data.cameras.new('AE_PreviewCamera');cam=bpy.data.objects.new('AE_PreviewCamera',camd);C['Studio'].objects.link(cam);scene.camera=cam
camd.lens=48;camd.clip_end=1000
sun_d=bpy.data.lights.new('AE_SunsetKey',type=next(i.identifier for i in bpy.types.Light.bl_rna.properties['type'].enum_items if i.identifier=='SUN'))
sun=bpy.data.objects.new('AE_SunsetKey',sun_d);C['Studio'].objects.link(sun);sun.rotation_euler=(.48,-.68,-.55);sun_d.energy=2.5;sun_d.angle=.14;sun_d.color=(1,.79,.62)
scene.render.resolution_x=1600;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
# Retain the already verified EEVEE engine instead of guessing an identifier.
scene.render.image_settings.file_format=next(i.identifier for i in scene.render.image_settings.bl_rna.properties['file_format'].enum_items if i.identifier=='PNG')
print('Retained color-management transform:',scene.view_settings.view_transform)
scene['reference_file']=str(original);scene['reference_sha256']=reference_hash
scene['library_stage']='terrain';scene['real_world_units']='metres'
def point_camera(eye,target,ortho=None):
    cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    if ortho:
        camd.type=next(i.identifier for i in camd.bl_rna.properties['type'].enum_items if i.identifier=='ORTHO');camd.ortho_scale=ortho
    else:camd.type=next(i.identifier for i in camd.bl_rna.properties['type'].enum_items if i.identifier=='PERSP')
    scene.camera=cam
point_camera((62,-82,45),(4,0,-3),70)
# A clean, readable material-colored viewport for Blender MCP evidence.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sh=area.spaces.active.shading
            sh.color_type=next(i.identifier for i in sh.bl_rna.properties['color_type'].enum_items if i.identifier=='MATERIAL')
            sh.show_shadows=True;sh.show_cavity=True
            area.spaces.active.overlay.show_overlays=False
print('Created terrain assets:',len(assets))
for ob in assets:print(ob.name,tuple(round(v,2) for v in ob.dimensions))
print('Reference remains unchanged:',hashlib.sha256(original.read_bytes()).hexdigest()==reference_hash)
