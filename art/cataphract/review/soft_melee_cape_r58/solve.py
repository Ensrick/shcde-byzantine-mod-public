"""Isolated R58 cape parameter trials; retain approved R55 code and inputs.

Execute with headless Blender. Args are the existing PBD key=value settings.
Collision fields are cached losslessly against the exact capture + solver hash.
Only this round's D: directory is written.
"""
from pathlib import Path
import hashlib
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SOURCE = REPO / 'art/cataphract/review/mace_swing_r55/cape_pbd.py'
OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')
OUT.mkdir(parents=True, exist_ok=True)
INPUT = OUT.parent / 'mace_swing_r55'
source = SOURCE.read_text(encoding='utf-8')
fingerprint = hashlib.sha256(source.encode() + (INPUT/'capture_meta.json').read_bytes()
                             + (INPUT/'capture.npz').read_bytes()).hexdigest()
cache = OUT / ('fields_' + fingerprint[:20] + '.npz')

def replace_once(code, old, new):
    assert code.count(old) == 1, old
    return code.replace(old, new)

source = replace_once(source, "faces = meta['faces']['cape']; W = IN",
                      "faces = meta['faces']['cape']; W = R58_OUT")
start = source.index('for p in range(P):\n    trees =')
end = source.index("print('## fields built', flush=True)", start)
original = source[start:end]
cached = (
    "if R58_CACHE.exists():\n"
    "    saved_fields = np.load(R58_CACHE)\n"
    "    top, back, side_r, side_l, rear = [saved_fields[n] for n in ['top','back','side_r','side_l','rear']]\n"
    "    print('## using exact captured collision fields', flush=True)\n"
    "else:\n" + ''.join('    ' + line if line.strip() else line for line in original.splitlines(True)) +
    "    np.savez_compressed(R58_CACHE, top=top, back=back, side_r=side_r, side_l=side_l, rear=rear)\n"
)
source = source[:start] + cached + source[end:]
# Equivalent scatter accumulation, checked on a deterministic 285-vertex fixture.
# This only replaces numpy add.at accumulation; constraints/forces stay unchanged.
rng = np.random.default_rng(58)
idx = rng.integers(0, 285, 1200)
vals = rng.normal(size=(1200, 3))
reference = np.zeros((285, 3)); np.add.at(reference, idx, vals)
fast = np.column_stack([np.bincount(idx, weights=vals[:, axis], minlength=285)
                        for axis in range(3)])
assert np.max(np.abs(reference-fast)) < 1e-12
source = replace_once(source,
    "sub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])",
    "def r58_scatter(ids, values):\n"
    "    return np.column_stack([np.bincount(ids, weights=values[:,axis], minlength=285) for axis in range(3)])\n"
    "sub = CONFIG['substeps']; dt = 1 / 40 / sub; g = np.array([0, 0, -9.81])")
source = replace_once(source,
    'np.add.at(avg, nbr_owner, v[nbr_idx]); avg /= nbr_cnt[:, None]',
    'avg = r58_scatter(nbr_owner, v[nbr_idx]); avg /= nbr_cnt[:, None]')
source = replace_once(source,
    "                    np.add.at(dx, a, corr * invm[a][:, None]); np.add.at(dx, b, -corr * invm[b][:, None])\n"
    "                    np.add.at(cnt, a, ok * invm[a]); np.add.at(cnt, b, ok * invm[b])",
    "                    dx += r58_scatter(a, corr * invm[a][:,None]) + r58_scatter(b, -corr * invm[b][:,None])\n"
    "                    cnt += np.bincount(a, weights=ok*invm[a], minlength=285) + np.bincount(b, weights=ok*invm[b], minlength=285)")
source = replace_once(source,
    '    if frame >= frames_total - LOOP: out.append(x.copy())',
    "    if frame % LOOP == 0: print('## settling cycle', frame // LOOP, flush=True)\n"
    '    if frame >= frames_total - LOOP: out.append(x.copy())')
exec(compile(source, str(SOURCE), 'exec'), {
    '__file__': str(SOURCE), '__name__': '__main__',
    'R58_OUT': OUT, 'R58_CACHE': cache,
})
