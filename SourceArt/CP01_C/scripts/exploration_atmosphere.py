# New categories and visual corrections; run in the persistent AE_BUILD namespace.
# Rebuild only the four pine sources with overlapping crowns and buried trunk tips.
import inspect
p=ROOT/'scripts'/'forest_natural.py'
src=p.read_text(encoding='utf-8');part=src[src.index('def pine('):src.index("g=Geo()\nfor j,(x,y,z,s)")]
part=part.replace('h*.90','h*.77').replace('.51*k','.43*k').replace('.42-.13*k','.47-.10*k')
for name in ['AE_FOR_Pine_A_Tall','AE_FOR_Pine_B_Wide','AE_FOR_Pine_C_Young','AE_FOR_Sapling']:
    old=bpy.data.objects[name];assets.remove(old);bpy.data.objects.remove(old,do_unlink=True)
exec(part)
# Weathered dimensional timber. All timber is opaque and all joins are closed shells.
def plank(g,c,size,seed=0):
    rng=random.Random(seed);before=len(g.v);g.box(c,size,rng.choice(['Wood','Wood','WoodLight']))
    for i in range(before,len(g.v)):
        x,y,z=g.v[i];g.v[i]=(x+rng.uniform(-.012,.012),y+rng.uniform(-.014,.014),z+rng.uniform(-.008,.008))

g=Geo()
# Bridge deck is Z=0.8, ends X=+-3; end sockets are documented in custom properties.
for j in range(17):
    x=-3+j*.375;z=.75+.16*(abs(x)/3)**2;plank(g,(x,0,z),(.34,2.4,.14),600+j)
for y in [-.90,.90]:g.beam((-3.15,y,.66),(3.15,y,.66),.12,.12,'Bark',6)
for x in [-3,-1,1,3]:
    for y in [-1.27,1.27]:
        g.beam((x,y,.25),(x+.02,y,1.92),.105,.085,'Wood',6)
        g.beam((x,y,1.72),(x,y,1.80),.12,.12,'Iron',6)
for y in [-1.27,1.27]:
    for z in [1.30,1.78]:g.beam((-3,y,z),(3,y,z),.06,.06,'WoodLight',6)
    g.beam((-3,y,1.22),(-1,y,1.76),.043,.043,'Wood',5);g.beam((1,y,1.76),(3,y,1.22),.043,.043,'Wood',5)
bridge=g.object('AE_EXP_WoodenBridge_6m','Exploration',(130,9,0),notes='6m span; 2.4m deck; rail height ~1m above deck; solid planks, no rope simulation')
bridge['connection_sockets_local']='(-3,0,0.91); (3,0,0.91) before final origin grounding'
g=Geo();g.beam((0,0,0),(.03,0,2.5),.11,.085,'Bark',7)
def arrow(g,z,direction):
    start=len(g.v);poly=[(-.80,-.18),(.48,-.18),(.82,0),(.48,.18),(-.80,.18)]
    rings=[[(x*direction,y,z+zz) for x,zz in poly] for y in [-.10,.08]]
    # This ring is in XZ plane; normals are recalculated by object().
    g.rings(rings,'WoodLight')
arrow(g,2.15,1);arrow(g,1.65,-1)
for z in [2.15,1.65]:g.beam((0,-.115,z),(0,-.13,z),.04,.04,'Iron',6)
g.object('AE_EXP_Signpost','Exploration',(137,9,0))
g=Geo()
for x in [-1.5,1.5]:
    g.beam((x,0,0),(x,0,1.35),.10,.08,'Wood',6)
    g.beam((x,0,1.34),(x,0,1.45),.12,.04,'WoodLight',6)
for z in [.48,1.0]:g.box((0,0,z),(3,.10,.15),'WoodLight')
g.beam((-1.4,.02,.40),(1.4,.02,1.10),.055,.055,'Wood',5)
g.object('AE_EXP_Fence_3m','Exploration',(142,9,0),notes='Post centers at +/-1.5m; duplicate at 3m increments')
# Lantern: solid emissive inner core, geometric open cage; no alpha/glass cost.
g=Geo();g.box((0,0,.06),(.37,.37,.12),'Iron');g.box((0,0,.37),(.24,.24,.46),'LanternGlow')
for x in [-.16,.16]:
    for y in [-.16,.16]:g.beam((x,y,.10),(x,y,.66),.024,.024,'Iron',5)
g.rings([[(-.23,-.23,.65),(.23,-.23,.65),(.23,.23,.65),(-.23,.23,.65)],[(-.07,-.07,.83),(.07,-.07,.83),(.07,.07,.83),(-.07,.07,.83)]],'Iron')
pts=[(-.14,0,.80),(-.14,0,1.01),(0,0,1.10),(.14,0,1.01),(.14,0,.80)]
for a,b in zip(pts,pts[1:]):g.beam(a,b,.021,.021,'Iron',5)
g.object('AE_EXP_Lantern','Exploration',(147,9,0),notes='Emissive geometry only; does not add a real-time light')
# Three path modules with irregular slabs.
for name,centres,loc in [
 ('Path_Straight',[(-.15,-1),(.12,0),(-.1,1)],(130,0,0)),
 ('Path_Curve',[(-.45,-.9),(-.2,0),(.55,.7)],(135,0,0)),
 ('Path_Single',[(0,0)],(140,0,0))]:
    g=Geo()
    for j,(x,y) in enumerate(centres):g.rock((x,y,0),(.95,.82,.13),650+j,['RockLight','RockWarm'])
    g.object('AE_EXP_'+name,'Exploration',loc)
g=Geo()
for x in [-.85,.85]:
    for y in [-.25,.25]:g.box((x,y,.25),(.13,.13,.5),'Wood')
    g.box((x,.31,.64),(.12,.12,1.05),'Wood')
for j,y in enumerate([-.27,-.05,.17]):plank(g,(0,y,.52),(2.2,.19,.10),680+j)
for j,z in enumerate([.84,1.05]):plank(g,(0,.32,z),(2.2,.10,.17),690+j)
g.beam((-.85,0,.20),(.85,0,.20),.065,.065,'Wood',6)
g.object('AE_EXP_Bench','Exploration',(145,0,0))
g=Geo()
for x in [-1.7,1.7]:
    for y in [-1.7,1.7]:g.beam((x,y,0),(x,y,3.55),.15,.12,'Wood',7)
for j in range(13):plank(g,(-1.8+j*.30,0,2.4),(.27,4,.17),700+j)
for x in [-1.65,1.65]:g.box((x,0,2.16),(.20,4.1,.26),'Bark')
# Rear and side railings, open front entry.
for z in [2.95,3.45]:
    g.beam((-1.7,1.7,z),(1.7,1.7,z),.065,.065,'WoodLight',6)
    for x in [-1.7,1.7]:g.beam((x,-1.7,z),(x,1.7,z),.065,.065,'WoodLight',6)
for x in [-1.7,1.7]:g.beam((x,-1.7,.35),(x,1.7,2.15),.085,.085,'Wood',6)
# Attached ladder, climbability is not implemented in Blender.
for x in [-.45,.45]:g.beam((x,-2.45,0),(x,-1.75,2.45),.065,.065,'Wood',6)
for j in range(7):
    t=(j+.5)/7;g.beam((-.45,-2.45+.70*t,2.45*t),(.45,-2.45+.70*t,2.45*t),.055,.055,'WoodLight',6)
g.object('AE_EXP_LookoutPlatform','Exploration',(153,4,0),notes='4m square deck, 2.4m above ground, guard rails and geometric ladder; no collision/gameplay')

# Clouds use closed convex puffs. They are opaque distant geometry, not volumetrics.
for name,parts,loc,seed in [
 ('Cloud_A', [(-2,0,0,3.2),(0,0,.2,4.5),(2.4,.2,.1,3),(1.1,.2,1.8,2.8)],(185,8,0),800),
 ('Cloud_B', [(-3,0,.1,2.3),(-1,0,0,3.4),(1.3,.2,0,3),(3.1,0,.2,2.2)],(198,8,0),820)]:
    g=Geo()
    for j,(x,y,z,s) in enumerate(parts):g.rock((x,y,z),(s,s*.72,s*.62),seed+j,['Cloud','Cloud','CloudShade'])
    g.object('AE_ATM_'+name,'Atmosphere',loc,origin='lower cloud plane at local Z=0',notes='Opaque faceted silhouette mesh for distant placement; no volumetric shader')
# Low-cost distant island derived from original authored terrain, not duplicated high detail trees.
dist=island('AE_ATM_DistantIsland',13,9,7,(185,-8,0),851)
C['Terrain'].objects.unlink(dist);C['Atmosphere'].objects.link(dist);dist['asset_category']='Atmosphere'
# Bake simplified little spires/foliage directly into the source distant island mesh using mesh union of shells.
g=Geo()
for j,(x,y,h) in enumerate([(-3,1,3.5),(-1,2,4.5),(2,0,2.6)]):
    g.beam((x,y,.15),(x,y,h*.65),.09,.04,'Bark',5);crown(g,x,y,h*.22,h*.26,h*.78,870+j)
base=dist.data;v=[tuple(p.co) for p in base.vertices];f=[tuple(p.vertices) for p in base.polygons];mi=[p.material_index for p in base.polygons];mats=list(base.materials);offset=len(v);v+=g.v
for m in g.mi:
    if M[m] not in mats:mats.append(M[m])
f += [tuple(i+offset for i in face) for face in g.f];mi += [mats.index(M[m]) for m in g.mi]
me=bpy.data.meshes.new('AE_ATM_DistantIsland_Mesh');me.from_pydata(v,[],f)
for m in mats:me.materials.append(m)
for face,m in zip(me.polygons,mi):face.material_index=m
dist.data=me;dist['design_notes']='Compact original low-poly island with three baked tree silhouettes; use at distance'
# Waterfall is solid narrow ribbons: opaque stylization, not fluid simulation or a shader.
g=Geo()
for j in range(5):
    x=(j-2)*.38;rings=[]
    for k in range(7):
        z=-k*1.65;cx=x+.09*math.sin(k*.8+j);y=.06*k*k;w=.36 if j%2 else .42
        rings.append([(cx-w/2,y-.04,z),(cx+w/2,y-.04,z),(cx+w/2,y+.04,z),(cx-w/2,y+.04,z)])
    g.rings(rings,'WaterLight' if j in (0,3) else 'Water')
water=g.object('AE_ATM_Waterfall_Ribbon','Atmosphere',(199,-8,0),origin='top lip at local Z=0; falls toward negative Z',notes='Static opaque waterfall geometry; no animation, foam shader, transparency or fluid simulation')
g=Geo()
for j,(x,y,z,s) in enumerate([(-1,0,-2,2.4),(1,.5,-.5,1.6),(.3,-.2,-4.3,1.1),(-.6,.3,-6,.65)]):g.rock((x,y,z),(s,s*.85,s*1.5),900+j,['RockMid','RockShadow','RockLight'])
g.object('AE_ATM_SuspendedRockFormation','Atmosphere',(208,-8,0),origin='formation anchor at local origin',notes='Four disconnected closed rock shells; intended as one decorative suspended cluster')
bpy.context.view_layer.update()
# Ground-contact normalization preserves identity transforms and consistent placement.
for ob in assets:
    if ob['origin_convention'].startswith('ground contact'):
        low=min(v.co.z for v in ob.data.vertices)
        for v in ob.data.vertices:v.co.z-=low
        ob['grounding_adjustment_m']=round(-low,5)
print('ASSETS:',len(assets))
for cat in ['Terrain','Forest','Natural','Exploration','Atmosphere']:
    print(cat,len([ob for ob in assets if ob['asset_category']==cat]))
scene['library_stage']='all_categories_built'
bpy.context.view_layer.update()
