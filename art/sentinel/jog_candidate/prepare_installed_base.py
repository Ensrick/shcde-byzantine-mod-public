"""Describe the exact installed Sentinel atlas as a read-only repacking source.

The generated index lets build_preview_assets replace only jog slots while
carrying every other installed crop and pivot forward unchanged.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--raw-manifest', type=Path,
                    default=REPO / 'runtime/preview/out/sentinel_grounded_candidate/raw/run/frames.json')
parser.add_argument('--out', type=Path, default=HERE / 'installed_base_index.json')
args = parser.parse_args()
receipt = json.loads((REPO / 'runtime/units/installed.json').read_text('utf-8'))
game = Path(receipt['game'])
relative = Path('units/Sentinel/body_archer')
installed = game / 'BepInEx/plugins/ByzantineUnits' / relative
prefix = 'units\\Sentinel\\body_archer\\'
listed = {row['path']: row for row in receipt['files'] if row['path'].startswith(prefix)}
assert len(listed) == 4, sorted(listed)
for rel, entry in listed.items():
    source = game / 'BepInEx/plugins/ByzantineUnits' / rel
    assert source.is_file(), source
    assert hashlib.sha256(source.read_bytes()).hexdigest().upper() == entry['sha256'], source
manifest = json.loads((installed / 'manifest.json').read_text('utf-8'))
assert manifest['frames'] == 1879 and len(manifest['pages']) == 1
camera = json.loads(args.raw_manifest.read_text('utf-8'))['camera']
rows = list(csv.DictReader((installed / 'frames.tsv').open(newline='', encoding='utf-8'), delimiter='\t'))
assert len(rows) == manifest['frames']
frames = []
for row in rows:
    assert row['page'] == '0'
    frames.append({
        'name': f"body_archer-{row['slot']}{'x' if row['alt'] == '1' else ''}",
        'rect': {k: int(row[k]) for k in ('x', 'y', 'w', 'h')},
        'pivot': {'x': float(row['pivot_x']), 'y': float(row['pivot_y'])},
        'pixelsPerUnit': float(row['ppu']),
    })
index = {'schema': 'sentinel_installed_index/1', 'camera': camera, 'pixelsPerUnit': 64,
         'frames': frames, 'base': str(installed),
         'receiptSha256': hashlib.sha256((REPO / 'runtime/units/installed.json').read_bytes()).hexdigest().upper()}
out = args.out
out.write_text(json.dumps(index, indent=1), encoding='utf-8')
print(out, len(frames), installed)
