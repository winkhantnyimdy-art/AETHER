# Continue in AE_BUILD namespace, after the first terrain inspection.
# Improve the island's contour rhythm and remove color pinwheeling on the usable cap.
ob=main; mesh=ob.data
for v in mesh.vertices:
    x,y,z=v.co;t=math.atan2(y/17,x/22.5)
    if z<-.5:
        fac=min(1,max(0,(-z-.5)/2))*min(1,max(0,(z+13.6)/2))
        v.co.z+=fac*(.80*math.sin(3*t+.6)+.42*math.sin(5*t-1.3))
        v.co.x+=fac*.45*math.sin(t*4+z*.65)
for p in mesh.polygons:
    if p.center.z>-.2:pass
# The last 52 faces form the near-level central plateau.
grass_slot=next(i for i,m in enumerate(mesh.materials) if m==M[I['Grass']])
for p in list(mesh.polygons)[-52:]:p.material_index=grass_slot
# Add an integrated offset high rear-left rock mass, not a concentric layer.
g=Geo()
for center,size,seed in [((-13,8,-4),(8,6.5,8.5),111),((-8.5,11,-3),(6.5,5.5,6.8),113),((-16,3,-7),(5,5,8),119)]:g.rock(center,size,seed,['RockMid','RockLight','RockWarm'])
butt=g.object('TEMP_Buttresses','Terrain')
# Join data directly to the island, with explicit slot remapping, avoiding context-dependent operators.
verts=[tuple(v.co) for v in mesh.vertices];faces=[tuple(p.vertices) for p in mesh.polygons];mats=list(mesh.materials);inds=[p.material_index for p in mesh.polygons]
offset=len(verts);verts+=g.v
for i in g.mi:
    if M[i] not in mats:mats.append(M[i])
faces += [tuple(v+offset for v in f) for f in g.f];inds += [mats.index(M[i]) for i in g.mi]
new=bpy.data.meshes.new('AE_TRN_Island_Main_45m_Mesh_Refined');new.from_pydata(verts,[],faces)
for m in mats:new.materials.append(m)
for p,mi in zip(new.polygons,inds):p.material_index=mi
ob.data=new;assets.remove(butt);bpy.data.objects.remove(butt,do_unlink=True)
# Cliff modules gain interrupted ledges rather than using plain boulder contours.
for idx,(name,sx,sy,h,seed) in enumerate([('AE_TRN_Cliff_Buttress_A',6.5,4,8,151),('AE_TRN_Cliff_Buttress_B',5,4.8,6,157),('AE_TRN_Cliff_Ridge_C',10,4,5,161)]):
    old=bpy.data.objects[name];loc=tuple(old.location);assets.remove(old);bpy.data.objects.remove(old,do_unlink=True)
    g=Geo();rng=random.Random(seed);n=10;rad=[rng.uniform(.80,1.12) for _ in range(n)];rings=[]
    for k,(f,z) in enumerate([(.70,0),(.88,.20),(1,.27),(.80,.52),(.98,.62),(.60,1)]):
        rings.append([(sx*.5*f*rad[j]*math.cos(2*math.pi*j/n)+.12*k,sy*.5*f*rad[j]*math.sin(2*math.pi*j/n),h*z+(rng.uniform(-.32,.32) if k not in (0,5) else 0)) for j in range(n)])
    g.rings(rings,['RockMid','RockLight','RockWarm'],tri=True,seed=seed);g.object(name,'Terrain',loc)

# Foliage lobes: polygonal sculpted crowns with undulating lower edges and bent tops.
def crown(g,cx,cy,z,r,h,seed):
    rng=random.Random(seed);n=11;rad=[rng.uniform(.84,1.14) for _ in range(n)];rings=[]
    for k,(f,dz) in enumerate([(.30,.13),(1,0),(.73,.34),(.28,.77),(.035,1)]):
        rings.append([(cx+f*r*rad[j]*math.cos(2*math.pi*j/n)+h*.07*dz,cy+f*r*rad[j]*math.sin(2*math.pi*j/n)-h*.035*dz,z+h*dz+(rng.uniform(-.12,.12)*h if k==1 else 0)) for j in range(n)])
    g.rings(rings,['PineDark','Pine','Pine','PineLight'],seed=seed)

def pine(name,h,r,tiers,loc,seed):
    g=Geo();rng=random.Random(seed)
    g.beam((0,0,0),(.12,0,h*.90),h*.035,h*.009,'Bark',7)
    # Root flare keeps an obvious ground-contact origin.
    for j in range(5):
        a=j*2*math.pi/5;g.beam((0,0,.35),(math.cos(a)*h*.07,math.sin(a)*h*.07,.035),h*.028,.025,'Bark',5)
    for k in range(tiers):
        z=h*(.20+.51*k/max(1,tiers-1));rr=r*(1-.68*k/max(1,tiers-1));hh=h*(.42-.13*k/max(1,tiers-1))
        crown(g,.09*k,-.035*k,z,rr,hh,seed+k*13)
        if k<tiers-1:
            for j in range(3):
                a=j*2*math.pi/3+k;g.beam((0,0,z+.24),(rr*.65*math.cos(a),rr*.65*math.sin(a),z+.12),.07,.025,'Bark',5)
    return g.object(name,'Forest',loc,notes='Solid faceted foliage; no alpha cards; distinct reusable pine silhouette')
pine('AE_FOR_Pine_A_Tall',9.2,2.1,5,(90,8,0),200)
pine('AE_FOR_Pine_B_Wide',7.1,2.9,4,(98,8,0),240)
pine('AE_FOR_Pine_C_Young',4.9,1.45,3,(106,8,0),270)
pine('AE_FOR_Sapling',2.2,.64,2,(112,8,0),290)
g=Geo()
for j,(x,y,z,s) in enumerate([(-.48,0,.06,1),(0,.12,.22,1.3),(.55,-.1,0,.8)]):g.rock((x,y,z),(s,s,s*.85),301+j,['Pine','PineLight','GrassShade'])
g.object('AE_FOR_Bush','Forest',(90,0,0))
# Thickness-backed, bent leaf blades, not transparency-heavy foliage cards.
def blade(g,base,height,width,angle,bend,mat):
    x,y,z=base;dx,dy=math.cos(angle),math.sin(angle);px,py=-dy,dx
    start=len(g.v)
    g.v += [(x+px*width/2,y+py*width/2,z),(x-px*width/2,y-py*width/2,z),(x+dx*bend*.45,y+dy*bend*.45,z+height*.60),(x+dx*bend,y+dy*bend,z+height)]
    # Small tetrahedral wedge gives every blade a closed volume.
    g.face((start,start+1,start+2),mat);g.face((start,start+2,start+3),mat);g.face((start+1,start+3,start+2),mat);g.face((start,start+3,start+1),mat)
g=Geo();rng=random.Random(330)
for j in range(11):blade(g,(rng.uniform(-.25,.25),rng.uniform(-.22,.22),0),rng.uniform(.38,.78),.09,j*2.4,.25,['Grass','GrassLight','GrassShade'][j%3])
g.object('AE_FOR_GrassClump','Forest',(94,0,0))
g=Geo()
for k in range(3):
    x=(k-1)*.18;y=.12*(k%2);h=.50+k*.09
    g.beam((x,y,0),(x+.04,y,h),.015,.01,'GrassShade',5)
    g.rock((x+.04,y,h),(.13,.13,.06),350+k,['FlowerHeart'])
    for j in range(5):
        a=j*2*math.pi/5;g.rock((x+.04+math.cos(a)*.095,y+math.sin(a)*.095,h-.01),(.17,.12,.045),360+j,['Petal'])
    blade(g,(x,y,.12),.24,.09,k*2,.18,'Grass')
g.object('AE_FOR_Wildflower','Forest',(97,0,0),notes='Three-flower cluster; opaque petals and stems')
# Fallen log with bark shell and polygonal cut ends.
g=Geo();g.beam((-1.8,0,.38),(1.8,.12,.42),.36,.29,'Bark',9)
g.beam((-1.82,0,.38),(-1.84,0,.38),.29,.29,'WoodEnd',9)
g.beam((1.82,.12,.42),(1.84,.12,.42),.23,.23,'WoodEnd',9)
g.beam((-.15,0,.60),(.25,.43,1.02),.12,.055,'Bark',6)
g.object('AE_FOR_FallenLog','Forest',(102,0,0))
g=Geo();g.beam((0,0,0),(.05,0,.85),.57,.41,'Bark',9);g.beam((.05,0,.85),(.05,0,.87),.35,.35,'WoodEnd',9)
for j in range(6):
    a=j*2*math.pi/6;g.beam((0,0,.38),(.87*math.cos(a),.87*math.sin(a),.07),.19,.045,'Bark',5)
g.object('AE_FOR_TreeStump','Forest',(108,0,0))

for j,(name,size,pos) in enumerate([('Boulder_A',(3,2.6,2.3),(90,-15,0)),('Boulder_B',(2,3.2,1.5),(96,-15,0)),('Boulder_C',(2.4,2,3.5),(102,-15,0))]):
    g=Geo();g.rock((0,0,0),size,401+j*9);g.object('AE_NAT_'+name,'Natural',pos)
g=Geo()
for j,(x,y,s) in enumerate([(-.38,0,.55),(.18,.15,.40),(.35,-.25,.3)]):g.rock((x,y,0),(s,s*.8,s*.5),450+j)
g.object('AE_NAT_Stones_Cluster','Natural',(108,-15,0))
g=Geo();g.rock((0,0,0),(2.2,1.8,1.45),470)
# Moss is small solid caps, no decals/transparency.
for j,(x,y,z,s) in enumerate([(-.35,0,1.16,.75),(.25,.15,1.26,.7),(.2,-.35,1,.48)]):g.rock((x,y,z),(s,s*.8,.19),472+j,['GrassShade','Grass'])
g.object('AE_NAT_MossyRock','Natural',(90,-22,0))
g=Geo();g.beam((-1,0,.12),(.95,.10,.15),.11,.05,'Bark',6);g.beam((0,.05,.13),(.45,.65,.24),.065,.025,'Bark',5)
g.object('AE_NAT_BrokenBranch','Natural',(96,-22,0))
g=Geo()
for j in range(4):
    a=j*1.4;mid=(math.cos(a)*.7,math.sin(a)*.7,.22);end=(math.cos(a+.4)*1.7,math.sin(a+.4)*1.7,.035)
    g.beam((0,0,.5),mid,.23,.13,'Bark',6);g.beam(mid,end,.13,.02,'Bark',5)
g.object('AE_NAT_RootFormation','Natural',(102,-22,0))
g=Geo();rng=random.Random(490)
for j in range(7):
    x,y=rng.uniform(-.65,.65),rng.uniform(-.55,.55)
    if j%2:g.rock((x,y,0),(.22,.17,.07),500+j,['Wood','WoodLight'])
    else:g.beam((x,y,.035),(x+.35,y+.18,.05),.035,.02,'Bark',5)
g.object('AE_NAT_GroundDebris','Natural',(108,-22,0))
bpy.context.view_layer.update()
print('Terrain:',sum(o['asset_category']=='Terrain' for o in assets),'Forest:',sum(o['asset_category']=='Forest' for o in assets),'Natural:',sum(o['asset_category']=='Natural' for o in assets))
