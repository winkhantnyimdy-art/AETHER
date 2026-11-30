# Measured optimization pass: avoid spending more geometry on flowers than the island.
def octa(g,c,size,mat,yaw=0):
    cx,cy,cz=c;rx,ry,rz=[v*.5 for v in size];co,si=math.cos(yaw),math.sin(yaw);start=len(g.v)
    def p(x,y,z):return(cx+x*co-y*si,cy+x*si+y*co,cz+z)
    g.v += [p(rx,0,0),p(0,ry,0),p(-rx,0,0),p(0,-ry,0),p(0,0,rz),p(0,0,-rz)]
    for j in range(4):g.face((start+j,start+(j+1)%4,start+4),mat);g.face((start+(j+1)%4,start+j,start+5),mat)
def replace_mesh(name,g):
    target=bpy.data.objects[name];temp=g.object('TMP_Optimized',target['asset_category']);target.data=temp.data
    assets.remove(temp);bpy.data.objects.remove(temp,do_unlink=True)
    if target['origin_convention'].startswith('ground contact'):
        low=min(v.co.z for v in target.data.vertices)
        for v in target.data.vertices:v.co.z-=low
    for inst in instances:
        if inst.get('source_asset')==name:inst.data=target.data

g=Geo()
for k in range(3):
    x=(k-1)*.18;y=.12*(k%2);h=.50+k*.09
    g.beam((x,y,0),(x+.04,y,h),.015,.01,'GrassShade',5)
    octa(g,(x+.04,y,h+.015),(.12,.12,.05),'FlowerHeart')
    for j in range(5):
        a=j*2*math.pi/5;octa(g,(x+.04+math.cos(a)*.09,y+math.sin(a)*.09,h),(.18,.105,.035),'Petal',a)
    blade(g,(x,y,.12),.24,.09,k*2,.18,'Grass')
replace_mesh('AE_FOR_Wildflower',g)
bpy.data.objects['AE_FOR_Wildflower']['design_notes']='Three opaque five-petal flowers; 8-triangle petals; optimized from 1124 to 204 triangles'
g=Geo();rng=random.Random(490)
for j in range(7):
    x,y=rng.uniform(-.65,.65),rng.uniform(-.55,.55)
    if j%2:octa(g,(x,y,.035),(.22,.17,.07),'WoodLight',j)
    else:g.beam((x,y,.035),(x+.35,y+.18,.05),.035,.02,'Bark',5)
replace_mesh('AE_NAT_GroundDebris',g)
bpy.data.objects['AE_NAT_GroundDebris']['design_notes']='Four twig fragments and three leaf/wood chips; 88 triangles'
# Reduce distant-island material submeshes from twelve to six.
ob=bpy.data.objects['AE_ATM_DistantIsland'];remaps={'RockShadow':'RockMid','RockWarm':'RockLight','Soil':'RockMid','GrassLight':'Grass','GrassShade':'Grass','PineDark':'Pine'}
old=list(ob.data.materials);targets=[]
for p in ob.data.polygons:
    key=old[p.material_index].name.replace('MAT_AE_','');targets.append(M[I[remaps.get(key,key)]])
used=[]
for m in targets:
    if m not in used:used.append(m)
ob.data.materials.clear()
for m in used:ob.data.materials.append(m)
for p,m in zip(ob.data.polygons,targets):p.material_index=used.index(m)
ob['design_notes']='Original distant island with three baked tree silhouettes; six shared material slots, reduced from twelve'
# Refresh the metadata of source meshes after replacement.
for name in ['AE_FOR_Wildflower','AE_NAT_GroundDebris','AE_ATM_DistantIsland']:
    ob=bpy.data.objects[name];ob.asset_data.description=ob['design_notes'];ob.data.calc_loop_triangles()
    print(name,'triangles:',len(ob.data.loop_triangles),'materials:',len(ob.data.materials))
bpy.context.window.scene=scene
bpy.context.view_layer.update()
