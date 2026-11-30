"""Verify review outputs and write a local review index without touching source content."""
from pathlib import Path
import hashlib
import json
import struct

REVIEW = Path(__file__).resolve().parents[1]
MANIFEST = REVIEW / 'review_manifest.json'
m = json.loads(MANIFEST.read_text(encoding='utf-8'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def png_size(p):
    with p.open('rb') as f:
        header = f.read(24)
    assert header[:8] == b'\x89PNG\r\n\x1a\n', f'Invalid PNG: {p}'
    return list(struct.unpack('>II', header[16:24]))

blend = Path(m['source_blend'])
assert sha(blend) == m['source_blend_sha256_before']
for row in m['copies']:
    assert sha(Path(row['source'])) == row['sha256']
    assert sha(Path(row['copy'])) == row['sha256']
    row['dimensions_px'] = png_size(Path(row['copy']))

rv = json.loads((REVIEW / 'Details' / 'render_verification.json').read_text(encoding='utf-8'))
assert rv['source_models_unchanged'] and not rv['blend_saved']
assert rv['source_blend_sha256_after'] == m['source_blend_sha256_before']
assert len(rv['detail_renders']) == 3
for row in rv['detail_renders']:
    p = Path(row['file'])
    assert p.is_file()
    row['dimensions_px'] = png_size(p)
    row['sha256'] = sha(p)

sheet = REVIEW / 'AETHER_CP01_C_Visual_Review_ContactSheet.png'
assert png_size(sheet) == [3600, 4560]
m.update({
    'contact_sheet': {'path': str(sheet), 'dimensions_px': png_size(sheet),
                      'sha256': sha(sheet), 'image_panels': 13,
                      'note_panel': True},
    'detail_renders': rv['detail_renders'],
    'source_blend_sha256_after': sha(blend),
    'source_blend_unchanged': True,
    'source_evidence_unchanged': True,
    'source_models_unchanged_during_detail_render': True,
    'copied_original_images': 10,
    'new_detail_images': 3,
    'new_models': 0,
    'unity_integration': False,
})
MANIFEST.write_text(json.dumps(m, indent=2), encoding='utf-8')

index = f'''# AETHER CP01-C — Final visual review

Review preparation only. No CP01-D work, model edits, Unity changes or `.blend` saves.

## Start here

[Open the labeled contact sheet](AETHER_CP01_C_Visual_Review_ContactSheet.png)

The sheet is **3600 × 4560 pixels**, with **13 labeled image panels** and a review-notes panel. Open it at full size and zoom to inspect the individual views.

## Exact source locations

- Saved library: `{blend}`
- Original screenshot directory: `{m['source_evidence_directory']}`
- This review package: `{REVIEW}`
- Source v002 SHA-256: `{m['source_blend_sha256_after']}`

## Contact-sheet views

| View | Content | File |
|---|---|---|
| 01 | Cinematic sunset assembly | [sunset_composition.png](sunset_composition.png) |
| 02 | Main island silhouette and underside | [island_side_validation.png](island_side_validation.png) |
| 03 | Terrain collection | [terrain_overview.png](terrain_overview.png) |
| 04 | Forest collection | [forest_overview.png](forest_overview.png) |
| 05 | Natural-prop collection | [natural_overview.png](natural_overview.png) |
| 06 | Exploration collection | [exploration_overview.png](exploration_overview.png) |
| 07 | Atmospheric-geometry collection | [atmosphere_overview.png](atmosphere_overview.png) |
| 08 | Terrain modules | [terrain_modules_overview.png](terrain_modules_overview.png) |
| 09 | Small forest props | [forest_detail_overview.png](forest_detail_overview.png) |
| 10 | New waterfall close-up | [Details/waterfall_closeup.png](Details/waterfall_closeup.png) |
| 11 | New cloud close-up | [Details/clouds_closeup.png](Details/clouds_closeup.png) |
| 12 | New cliff-rim close crop | [Details/cliff_rim_closeup.png](Details/cliff_rim_closeup.png) |
| 13 | Existing grass / flower close-up | [forest_micro_detail.png](forest_micro_detail.png) |

## Areas to judge candidly

- **Waterfall:** static opaque ribbons, without foam, spray, animation or a water shader. This is the weakest asset for close-up use.
- **Clouds:** chunky opaque faceted puffs, intended for distant stylized placement rather than fly-throughs.
- **Main island:** broad open plateau and strongly graphic cliff bands. View 12 intentionally crops into the rim and rib junctions to expose their construction.
- **Grass / flowers:** angular solid geometry; no wind or LOD transitions. View 13 is the existing close-up from the v002 evidence set.

The overview and assembly do not establish traversal, collision, final scene quality or Unity performance. See the existing [quality report](../QUALITY_REPORT.md) for the full limitations.

## Preservation checks

- Ten existing evidence PNGs copied **byte-for-byte**, retaining their filenames.
- Three new detail renders made by a separate background Blender process opened on saved v002. It never saved a `.blend`.
- Source geometry, object transforms and material assignments were digested before and after the detail renders and matched.
- Saved v002 SHA-256 and every original evidence-image hash still match.
- Contact-sheet image panels are scaled to fit, not cropped or retouched. The cliff close-up itself is an explicitly labeled camera crop.
- No model edits, assets created, package installs or Unity integration.

[Verification manifest](review_manifest.json) · [Detail-render verification](Details/render_verification.json)

The `tools/` directory contains local review-preparation scripts, not game content. Image composition used Windows System.Drawing; no imaging dependency was installed.
'''
readme = REVIEW / 'README.md'
assert not readme.exists(), 'Refusing to overwrite an existing review index'
readme.write_text(index, encoding='utf-8')
print(json.dumps({'review_directory': str(REVIEW), 'source_blend': str(blend),
                  'copied_originals': 10, 'detail_renders': 3,
                  'contact_sheet': str(sheet), 'contact_sheet_size_px': png_size(sheet),
                  'source_blend_unchanged': True, 'source_evidence_unchanged': True,
                  'models_unchanged': True, 'index': str(readme)}, indent=2))
