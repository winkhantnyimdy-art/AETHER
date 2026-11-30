"""Read back the delivered .blend without saving it; audit saved objects and evidence hashes."""
import bpy
import json
import hashlib
import struct
from pathlib import Path
from mathutils import Vector
BASE=Path(r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\CP02_A')
manifest=json.loads((BASE/'blockout_manifest.json').read_text(encoding='utf-8'))
path=Path(bpy.data.filepath)
if path!=Path(manifest['file']):
    raise RuntimeError('Incorrect read-back file')
root=bpy.data.objects['AE_CH_YoungExplorer_CP02_A_ROOT']
objects=[o for o in root.children if o.type=='MESH']
dg=bpy.context.evaluated_depsgraph_get()
points=[]
for o in objects:
    ev=o.evaluated_get(dg)
    points.extend(ev.matrix_world@Vector(c) for c in ev.bound_box)
height=max(p.z for p in points)-min(p.z for p in points)
images=[]
for record in manifest['review_images']:
    p=Path(record['file'])
    data=p.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if digest!=record['sha256']:
        raise RuntimeError('Review image hash mismatch: '+str(p))
    width,height_px=struct.unpack('>II',data[16:24])
    images.append({'view':record['view'],'width_px':width,'height_px':height_px,'hash_verified':True})
packed=[i for i in bpy.data.images if i.packed_file]
packed_hashes=[hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in packed]
assert manifest['reference_sha256'] in packed_hashes, 'Packed reference bytes differ'
assert len(objects)==56 and abs(height-1.3)<.00001
assert not any(o.type=='ARMATURE' for o in bpy.data.objects)
assert len(bpy.data.actions)==0
assert len(bpy.data.scenes)==1
assert len([o for o in bpy.data.objects if o.type=='CAMERA'])==6
assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['blend_sha256']
result={'saved_file_readback':'PASS','file':str(path),'sha256':manifest['blend_sha256'],
        'height_m':height,'character_mesh_objects':len(objects),'scenes':len(bpy.data.scenes),
        'review_cameras':6,'packed_reference_byte_identical':True,'rigs':0,'actions':0,
        'material_image_texture_nodes':sum(n.type=='TEX_IMAGE' for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes),
        'review_images_verified':images,'review_sheets':[]}
for name in ['AETHER_CP02_A_Silhouette_ContactSheet.png','AETHER_CP02_A_Reference_Comparison.png']:
    data=(BASE/'Review'/name).read_bytes()
    result['review_sheets'].append({'file':name,'dimensions_px':struct.unpack('>II',data[16:24]),'sha256':hashlib.sha256(data).hexdigest()})
output=BASE/'saved_file_verification.json'
if output.exists():
    raise RuntimeError('Refusing to overwrite verification record')
output.write_text(json.dumps(result,indent=2),encoding='utf-8')
print('CP02_SAVED_FILE_VERIFIED',json.dumps(result),flush=True)
