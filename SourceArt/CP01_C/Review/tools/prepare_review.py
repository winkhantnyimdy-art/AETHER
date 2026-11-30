"""Copy existing evidence byte-for-byte. No Blender/Unity content is changed."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / 'Review'
SOURCE = ROOT / 'evidence'
BLEND = ROOT / 'production' / 'AETHER_CP01_C_AssetLibrary_v002.blend'
EXPECTED = '0ddc67122cbea7eec2d9f0634f64764c21bc58ffbc0d17f0788a1011425efcc1'
NAMES = [
    'atmosphere_overview.png', 'exploration_overview.png',
    'forest_detail_overview.png', 'forest_micro_detail.png',
    'forest_overview.png', 'island_side_validation.png',
    'natural_overview.png', 'sunset_composition.png',
    'terrain_modules_overview.png', 'terrain_overview.png',
]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

assert BLEND.is_file() and sha(BLEND) == EXPECTED, 'Saved v002 differs from the verified production file'
assert sorted(p.name for p in SOURCE.glob('*.png')) == sorted(NAMES), 'Evidence set differs from the recorded ten images'
for name in NAMES:
    assert not (REVIEW / name).exists(), f'Refusing to overwrite {name}'
for name in NAMES:
    shutil.copy2(SOURCE / name, REVIEW / name)
    assert sha(SOURCE / name) == sha(REVIEW / name)

manifest = {
    'purpose': 'CP01-C review preparation only; no CP01-D or Unity integration',
    'source_blend': str(BLEND),
    'source_blend_sha256_before': sha(BLEND),
    'source_evidence_directory': str(SOURCE),
    'review_directory': str(REVIEW),
    'copies': [
        {'filename': name, 'source': str(SOURCE / name), 'copy': str(REVIEW / name),
         'sha256': sha(REVIEW / name), 'byte_identical': True}
        for name in NAMES
    ],
}
with (REVIEW / 'review_manifest.json').open('x', encoding='utf-8') as f:
    json.dump(manifest, f, indent=2)
print(json.dumps({'source_blend': str(BLEND), 'source_evidence_directory': str(SOURCE),
                  'copied_images': len(NAMES), 'review_directory': str(REVIEW),
                  'source_sha256': sha(BLEND)}, indent=2))
