"""Fresh-process verification and full-resolution review rendering for CP03-01 Young Explorer."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Scripts')
from ae_common import *

BLEND_PATH = ROOT / 'Character' / 'AETHER_CP03_01_YoungExplorer_v001.blend'
REV_DIR = ROOT / 'Review' / 'Character'
REV_DIR.mkdir(parents=True, exist_ok=True)

if Path(bpy.data.filepath).resolve() != BLEND_PATH.resolve():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))

coll = bpy.data.collections.get('AE_CH_YoungExplorer_CP03')
if coll is None:
    raise RuntimeError('Missing collection AE_CH_YoungExplorer_CP03')

meshes = sorted([o for o in coll.objects if o.type == 'MESH'], key=lambda o: o.name)
if not meshes:
    raise RuntimeError('No character mesh objects found')

armatures = [o.name for o in bpy.data.objects if o.type == 'ARMATURE']
actions = [a.name for a in bpy.data.actions]
if armatures or actions:
    raise RuntimeError(f'Character must not be rigged or animated yet: armatures={armatures}, actions={actions}')

audits = [audit_object(o) for o in meshes]
lo, hi, _ = world_bbox(meshes)
dims = [round(hi[k] - lo[k], 4) for k in range(3)]
base_tris = sum(a['base_triangles'] for a in audits)
eval_tris = sum(a['triangles'] for a in audits)
eval_verts = sum(a['vertices'] for a in audits)

used_mats = sorted({m for a in audits for m in a['materials'] if m})
issues = [a['name'] + ':' + ','.join(a['issues']) for a in audits if a['issues']]

# Configure 3D viewport shading for interactive inspection when opened in GUI
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'

s = bpy.context.scene
s.render.resolution_x, s.render.resolution_y = 1000, 1200
s.render.resolution_percentage = 100

views = [
    '01_Front',
    '02_Back',
    '03_Left',
    '04_Right',
    '05_ThreeQuarter',
    '06_ReferenceAngle',
    '07_RearThreeQuarter',
]
renders = []
for v in views:
    cam = bpy.data.objects['CAM_' + v]
    out_png = REV_DIR / f'AE_CH_YoungExplorer_{v}.png'
    h = render_to(out_png, cam)
    renders.append({'view': v, 'file': str(out_png), 'sha256': h, 'bytes': out_png.stat().st_size})
    print('CP03_01_RENDERED', v, flush=True)

prot = protected_check()
status = 'PASS' if (not issues and prot['status'] == 'PASS') else 'BLOCKED'

report = {
    'checkpoint': 'CP03-01',
    'asset_name': 'AE_CH_YoungExplorer_CP03',
    'status': status,
    'blender_version': bpy.app.version_string,
    'blend_file': str(BLEND_PATH),
    'blend_sha256': sha(BLEND_PATH),
    'blend_bytes': BLEND_PATH.stat().st_size,
    'fresh_process_reopened': True,
    'mesh_part_count': len(meshes),
    'base_triangles': base_tris,
    'evaluated_triangles': eval_tris,
    'evaluated_vertices': eval_verts,
    'material_count': len(used_mats),
    'materials': used_mats,
    'character_dimensions_m': dims,
    'min_z_world_m': round(lo.z, 4),
    'max_z_world_m': round(hi.z, 4),
    'armatures': len(armatures),
    'actions': len(actions),
    'geometry_issues': issues,
    'protected_files': prot,
    'renders': renders,
    'parts': audits,
}

out_json = ROOT / 'Reports' / 'CP03-01_Character_Validation.json'
out_json.write_text(json.dumps(report, indent=2), encoding='utf-8')
print('CP03_01_VALIDATED', status, 'parts=', len(meshes), 'base_tris=', base_tris, 'eval_tris=', eval_tris, 'mats=', len(used_mats))
