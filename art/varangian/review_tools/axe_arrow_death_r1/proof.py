import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_common import *
p, c, comp = setup(480)
folder = O / 'proof'
folder.mkdir(exist_ok=False)
for view, frames in [('game', [2, 31, 54, 162]), ('quarter', [2, 31]), ('side', [2, 54])]:
    camera(view, c)
    for f in frames:
        shot(comp, folder / f'{view}_{f:03}.png', f)
write('proof_receipt.json', {'candidate_sha256': p['candidate_sha256'],
                             'images': {f.name: sha(f) for f in folder.glob('*.png')}})
