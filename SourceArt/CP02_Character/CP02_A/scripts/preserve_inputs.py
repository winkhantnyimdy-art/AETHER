"""Read-only hash audit of all pre-existing environment, reference and Unity inputs."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(r'C:\Users\jpas\Documents\all in one\AETHER')
OUT = ROOT / 'SourceArt/CP02_Character/CP02_A'
BASELINE = OUT / 'preservation_before.json'

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def snapshot():
    files = set(ROOT.glob('*.blend'))
    for folder in ['Assets', 'Packages', 'ProjectSettings', 'SourceArt']:
        for p in (ROOT / folder).rglob('*'):
            if p.is_file() and not p.is_relative_to(OUT):
                files.add(p)
    return {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in sorted(files)}

mode = sys.argv[1]
if mode == 'record':
    if BASELINE.exists():
        raise RuntimeError('Refusing to overwrite existing preservation baseline')
    data = snapshot()
    BASELINE.write_text(json.dumps(data, indent=2), encoding='utf-8')
    print(json.dumps({'baseline_files':len(data), 'reference_sha256':data['SourceArt/CP02_Character/References/Young_Explorer_Reference.jpg']}))
elif mode == 'verify':
    before = json.loads(BASELINE.read_text(encoding='utf-8'))
    after = snapshot()
    changed = [p for p, h in before.items() if after.get(p) != h]
    added = sorted(set(after) - set(before))
    result = {'protected_files':len(before), 'changed_or_missing':changed, 'added_outside_cp02_a':added, 'all_original_inputs_unchanged':not changed and not added}
    output = OUT/'preservation_after.json'
    if output.exists():
        raise RuntimeError('Refusing to overwrite existing preservation report')
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))
    if changed or added:
        raise SystemExit(1)
else:
    raise ValueError(mode)
