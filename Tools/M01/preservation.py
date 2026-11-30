"""Read-only project audit; records/verifies pre-M01 files without restoring them."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=('capture', 'verify'))
parser.add_argument('project', type=Path)
args = parser.parse_args()
root = args.project.resolve()
report = root / 'Logs' / 'M01'
report.mkdir(parents=True, exist_ok=True)
baseline = report / 'preservation-before.json'

def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()

if args.mode == 'capture':
    if baseline.exists():
        raise SystemExit('Refusing to overwrite the existing baseline.')
    files = []
    for folder in ('Assets', 'Packages', 'ProjectSettings', 'SourceArt'):
        files.extend(p for p in (root / folder).rglob('*') if p.is_file())
    files.extend(root.glob('*.blend'))
    hashes = {p.relative_to(root).as_posix(): digest(p) for p in sorted(files)}
    baseline.write_text(json.dumps({'utc': datetime.now(timezone.utc).isoformat(),
                                    'sha256': hashes}, indent=2), encoding='utf-8')
    print(f'Captured {len(hashes)} pre-existing files: {baseline}')
else:
    hashes = json.loads(baseline.read_text(encoding='utf-8'))['sha256']
    changed = [name for name, old in hashes.items()
               if not (root / name).is_file() or digest(root / name) != old]
    result = {'checked': len(hashes), 'changed_or_missing': changed,
              'utc': datetime.now(timezone.utc).isoformat()}
    (report / 'preservation-after.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(changed))
