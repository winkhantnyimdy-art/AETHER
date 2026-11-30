"""Fresh-process verification, individual asset .blend export, and preview rendering for CP03-05 Atmospheric Asset Pack."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils import Vector

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Scripts')
from ae_common import *

OUT_DIR = ROOT / 'Atmosphere'
PACK_BLEND = OUT_DIR / 'AETHER_CP03_05_AtmospherePack_v001.blend'
REV_DIR = ROOT / 'Review' / 'Atmosphere'
REV_DIR.mkdir(parents=True, exist_ok=True)

if Path(bpy.data.filepath).resolve() != PACK_BLEND.resolve():
    bpy.ops.wm.open_mainfile(filepath=str(PACK_BLEND))

EXPECTED = [
    'AE_ATM_SunsetCloudBank',
    'AE_ATM_GlowingFloraCluster',
    'AE_ATM_FireflyPollenSwarm',
    'AE_ATM_AutumnLeafDrift',
    'AE_ATM_MistRibbonCards',
    'AE_ATM_AncientCrystalCluster',
]

coll = bpy.data.collections.get('AE_CP03_Atmosphere_Assets')
if coll is None:
    raise RuntimeError('Missing collection AE_CP03_Atmosphere_Assets')

found = {o.name: o for o in coll.objects if o.type == 'MESH'}
missing = [nm for nm in EXPECTED if nm not in found]
if missing:
    raise RuntimeError(f'Missing expected atmosphere assets: {missing}')

audits = []
renders = []

for nm in EXPECTED:
    ob = found[nm]
    audits.append(audit_object(ob))
    for other_nm, other_ob in found.items():
        other_ob.hide_render = (other_nm != nm)
    cam = bpy.data.objects['CAM_' + nm]
    frame(cam, [ob], (-0.62, -1.0, 0.42), 0.84)
    out_png = REV_DIR / f'{nm}.png'
    h = render_to(out_png, cam)
    renders.append({'asset': nm, 'file': str(out_png), 'sha256': h, 'bytes': out_png.stat().st_size})
    print('CP03_05_RENDERED', nm, flush=True)

for ob in found.values():
    ob.hide_render = False
cam_all = bpy.data.objects['CAM_Atmosphere_Ensemble']
ens_png = REV_DIR / 'AE_ATM_00_Ensemble_Overview.png'
h_ens = render_to(ens_png, cam_all)
renders.append({'asset': 'Ensemble_Overview', 'file': str(ens_png), 'sha256': h_ens, 'bytes': ens_png.stat().st_size})
print('CP03_05_RENDERED Ensemble_Overview', flush=True)

individual_blends = []
for nm in EXPECTED:
    bpy.ops.wm.open_mainfile(filepath=str(PACK_BLEND))
    c_coll = bpy.data.collections.get('AE_CP03_Atmosphere_Assets')
    for o in list(c_coll.objects):
        if o.name != nm:
            bpy.data.objects.remove(o, do_unlink=True)
    target_ob = bpy.data.objects[nm]
    target_ob.location = Vector((0.0, 0.0, 0.0))
    for o in list(bpy.data.collections['PREVIEW_Staging'].objects):
        if o.type == 'CAMERA' and o.name != 'CAM_' + nm:
            bpy.data.objects.remove(o, do_unlink=True)
    cam = bpy.data.objects['CAM_' + nm]
    frame(cam, [target_ob], (-0.62, -1.0, 0.42), 0.84)
    bpy.context.scene.camera = cam
    indiv_path = OUT_DIR / f'{nm}_v001.blend'
    if indiv_path.exists():
        indiv_path.unlink()
    h_ind = save_new(indiv_path)
    individual_blends.append({'asset': nm, 'file': str(indiv_path), 'sha256': h_ind, 'bytes': indiv_path.stat().st_size})

total_tris = sum(a['triangles'] for a in audits)
total_verts = sum(a['vertices'] for a in audits)
used_mats = sorted({m for a in audits for m in a['materials'] if m})
issues = [a['name'] + ':' + ','.join(a['issues']) for a in audits if a['issues']]
prot = protected_check()

# Also verify extended CP01-CP04 snapshot
ext_snap_path = ROOT / 'Reports' / 'cp03_05_protected_hashes.json'
ext_changed, ext_missing = [], []
if ext_snap_path.exists():
    ext_base = json.loads(ext_snap_path.read_text(encoding='utf-8-sig'))
    proj = ROOT.parents[1]
    for e in ext_base:
        p = proj / e['path']
        if not p.exists():
            ext_missing.append(e['path'])
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest().upper() != e['sha256'].upper():
            ext_changed.append(e['path'])
ext_prot = {
    'files_checked': len(ext_base) if ext_snap_path.exists() else 0,
    'changed': ext_changed,
    'missing': ext_missing,
    'status': 'PASS' if not ext_changed and not ext_missing else 'BLOCKED',
}

status = 'PASS' if (not issues and prot['status'] == 'PASS' and ext_prot['status'] == 'PASS') else 'BLOCKED'

report = {
    'checkpoint': 'CP03-05',
    'pack_name': 'Atmospheric Asset Pack',
    'status': status,
    'blender_version': bpy.app.version_string,
    'pack_blend_file': str(PACK_BLEND),
    'pack_blend_sha256': sha(PACK_BLEND),
    'pack_blend_bytes': PACK_BLEND.stat().st_size,
    'individual_blend_files': individual_blends,
    'fresh_process_reopened': True,
    'asset_count': len(audits),
    'total_triangles': total_tris,
    'total_vertices': total_verts,
    'shared_material_count': len(used_mats),
    'materials': used_mats,
    'geometry_issues': issues,
    'protected_files': prot,
    'extended_protected_files': ext_prot,
    'renders': renders,
    'assets': audits,
}

out_json = ROOT / 'Reports' / 'CP03-05_Atmosphere_Validation.json'
out_json.write_text(json.dumps(report, indent=2), encoding='utf-8')
print('CP03_05_VALIDATED', status, 'assets=', len(audits), 'tris=', total_tris, 'mats=', len(used_mats))
