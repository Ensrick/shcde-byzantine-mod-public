import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_common import *
p, c, comp = setup(320)
records = {}
for view in ['game', 'quarter', 'side']:
    folder = O / 'frames' / view
    folder.mkdir(parents=True, exist_ok=False)
    camera(view, c)
    for f in range(163):
        shot(comp, folder / f'{f:03}.png', f)
        print('AXE_ARROW_NATIVE_RENDER', view, f, flush=True)
    records[view] = {'candidate_sha256': p['candidate_sha256'],
                     'frames': {f.name: sha(f) for f in sorted(folder.glob('*.png'))},
                     'frame_count': 163, 'fps': 30, 'resolution': [320, 320],
                     'camera': c['framing'][view]}
    write('render_receipt.json', records)
print('COMPLETE_ARROW_NATIVE_VIEWS', 489, flush=True)
