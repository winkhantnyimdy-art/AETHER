"""CP04-07 Master validation aggregator & baseline integrity auditor for all 6 CP04 creatures."""
import json, hashlib
from pathlib import Path

ROOT = Path(r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures')
PROJ = ROOT.parents[1]

VAL_FILES = [
    'CP04-01_MossDeer_Validation.json',
    'CP04-02_Puffling_Validation.json',
    'CP04-03_EmberFox_Validation.json',
    'CP04-04_MossbackTurtle_Validation.json',
    'CP04-05_MoonMoth_Validation.json',
    'CP04-06_SkyJelly_Validation.json',
]

creatures = []
for vf in VAL_FILES:
    p = ROOT / 'Reports' / vf
    creatures.append(json.loads(p.read_text(encoding='utf-8-sig')))

base = json.loads((ROOT / 'Reports' / 'baseline_hashes.json').read_text(encoding='utf-8-sig'))
changed, missing = [], []
for e in base:
    fp = PROJ / e['path']
    if not fp.exists():
        missing.append(e['path'])
        continue
    if hashlib.sha256(fp.read_bytes()).hexdigest().upper() != e['sha256'].upper():
        changed.append(e['path'])

prot = {
    'files_checked': len(base),
    'changed': changed,
    'missing': missing,
    'status': 'PASS' if not changed and not missing else 'BLOCKED',
}

all_pass = all(c['status'] == 'PASS' for c in creatures) and prot['status'] == 'PASS'

summary = {
    'checkpoint': 'CP04-07',
    'status': 'PASS' if all_pass else 'BLOCKED',
    'creature_count': len(creatures),
    'total_mesh_parts': sum(c['mesh_part_count'] for c in creatures),
    'total_base_triangles': sum(c['base_triangles'] for c in creatures),
    'total_evaluated_triangles': sum(c['evaluated_triangles'] for c in creatures),
    'total_evaluated_vertices': sum(c['evaluated_vertices'] for c in creatures),
    'total_materials': sum(c['material_count'] for c in creatures),
    'protected_files': prot,
    'creatures': [
        {
            'checkpoint': c['checkpoint'],
            'asset_name': c['asset_name'],
            'status': c['status'],
            'flying_creature': c['flying_creature'],
            'blend_file': c['blend_file'],
            'blend_sha256': c['blend_sha256'],
            'blend_bytes': c['blend_bytes'],
            'mesh_part_count': c['mesh_part_count'],
            'base_triangles': c['base_triangles'],
            'evaluated_triangles': c['evaluated_triangles'],
            'evaluated_vertices': c['evaluated_vertices'],
            'material_count': c['material_count'],
            'dimensions_m': c['dimensions_m'],
            'min_z_world_m': c['min_z_world_m'],
            'max_z_world_m': c['max_z_world_m'],
            'geometry_issues': c['geometry_issues'],
        }
        for c in creatures
    ],
}

out_path = ROOT / 'Reports' / 'CP04-07_Final_Validation.json'
out_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
print('CP04_07_FINAL_VALIDATION', summary['status'], 'creatures=', len(creatures),
      'parts=', summary['total_mesh_parts'], 'base_tris=', summary['total_base_triangles'],
      'eval_tris=', summary['total_evaluated_triangles'], 'mats=', summary['total_materials'])
