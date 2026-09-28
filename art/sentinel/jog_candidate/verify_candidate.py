"""Prove a repacked jog candidate leaves all other installed frames intact."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--candidate', type=Path,
                    default=REPO / 'runtime/preview/out/sentinel_grounded_candidate/packed/Sentinel/body_archer')
args = parser.parse_args()
receipt = json.loads((REPO / 'runtime/units/installed.json').read_text('utf-8'))
base = Path(receipt['game']) / 'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer'
candidate = args.candidate

def rows(folder):
    with (folder / 'frames.tsv').open(newline='', encoding='utf-8') as stream:
        return {(int(r['slot']), int(r['alt'])): r for r in csv.DictReader(stream, delimiter='\t')}

def crop(pages, row):
    page = pages[int(row['page'])]
    x, y, w, h = (int(row[k]) for k in ('x', 'y', 'w', 'h'))
    top = page.height - y - h
    return page.crop((x, top, x + w, top + h))

old, new = rows(base), rows(candidate)
assert old.keys() == new.keys(), (len(old), len(new), len(old.keys() ^ new.keys()))
run = {(s, a) for s, a in old if 128 <= s <= 255 and a in (0, 1)}
assert len(run) == 256, len(run)
man = json.loads((candidate / 'manifest.json').read_text('utf-8'))
assert man['frames'] == len(old) and man['normal'] == 1623 and man['alternate'] == 256
for page in man['pages']:
    assert hashlib.sha256((candidate / page['name']).read_bytes()).hexdigest().upper() == page['sha256']
    assert hashlib.sha256((candidate / page['mask']).read_bytes()).hexdigest().upper() == page['maskSha256']
assert hashlib.sha256((candidate / 'frames.tsv').read_bytes()).hexdigest().upper() == man['framesSha256']
old_pages = [Image.open(base / 'page0.png').convert('RGBA')]
old_masks = [Image.open(base / 'page0_m.png').convert('RGBA')]
new_pages = [Image.open(candidate / p['name']).convert('RGBA') for p in man['pages']]
new_masks = [Image.open(candidate / p['mask']).convert('RGBA') for p in man['pages']]
changed = []
for key in sorted(old):
    a, b = old[key], new[key]
    assert all(a[k] == b[k] for k in ('w', 'h', 'pivot_x', 'pivot_y', 'ppu')) if key not in run else True
    old_colour, new_colour = crop(old_pages, a), crop(new_pages, b)
    old_mask, new_mask = crop(old_masks, a), crop(new_masks, b)
    same_colour = ImageChops.difference(old_colour, new_colour).getbbox() is None
    same_mask = ImageChops.difference(old_mask, new_mask).getbbox() is None
    assert ImageChops.difference(new_colour.getchannel('A'), new_mask.getchannel('A')).getbbox() is None, key
    if key not in run:
        assert same_colour and same_mask, key
    elif not (same_colour and same_mask):
        changed.append(key)
unchanged_run = run - set(changed)
phase_zero = {(128 + facing, 0) for facing in range(8)}
assert unchanged_run <= phase_zero, sorted(unchanged_run)
assert len(changed) >= 248, (len(changed), sorted(unchanged_run))
print(json.dumps({'base': str(base), 'candidate': str(candidate), 'total': len(old),
                  'run_slots_replaced': len(run), 'run_changed': len(changed),
                  'run_identical_phase_zero': sorted(unchanged_run),
                  'non_run_byte_identical': len(old) - len(run), 'pages': len(new_pages)}, indent=2))
