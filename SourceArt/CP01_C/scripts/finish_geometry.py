# Last edge/framing cleanup, no changes to Unity or existing blend files.
# The appended fracture ribs taper toward offset points rather than broad sawn-off bases.
start=len(main.data.vertices)-len(ribs.v)
for j,(cx,cy,cz) in enumerate([(-16,-6,-11.8),(-9,-12,-13),(3,-12,-12.3),(15,-5,-11.4),(14,7,-11.8),(-16,6,-12.8)]):
    n=random.Random(1100+j).choice([7,8,9])
    for k in range(n):
        v=main.data.vertices[start+k];v.co.x=cx+(v.co.x-cx)*.20+.2*math.sin(j);v.co.y=cy+(v.co.y-cy)*.20
    start+=n*4
assert start==len(main.data.vertices)
main.data.update()
# Guarantee all distant motifs stay within the camera image with comfortable margins.
background=[o for o in instances if o.get('source_asset')=='AE_ATM_DistantIsland']
background[1].location=(25,12,-2)
clouds=[o for o in instances if 'Cloud_' in o.get('source_asset','')]
clouds[0].location=(-26,20,8);clouds[1].location=(21,12,13)
# Reapply final normals and remove unused slots from every source mesh.
for ob in assets:
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    used=sorted({p.material_index for p in ob.data.polygons});old=list(ob.data.materials);mi=[p.material_index for p in ob.data.polygons];mapping={idx:i for i,idx in enumerate(used)}
    ob.data.materials.clear()
    for idx in used:ob.data.materials.append(old[idx])
    for p,idx in zip(ob.data.polygons,mi):p.material_index=mapping[idx]
# Keep new-file save metadata explicit and don't inherit an old scene camera.
scene['library_stage']='final_visual_review'
bpy.context.view_layer.update()
print('Geometry finalized; source assets:',len(assets))
