"""R51d: choose the 33-sample loop window (plain Python).

R53 takes cycle 10 (frames 321-353). If that window's raw seam passes the unchanged 60 mm limit for both pieces it is
used as is. Otherwise the earliest later window (cycles 11..N-1 of physics.py keep_cycles=1, identical settings and
inputs) whose front AND hind seams both pass is used, and the choice is recorded as a deviation. The chosen window is
written as native_physics_raw<SUFFIX>.npz (the standard window is kept as native_physics_raw<SUFFIX>_cycle10.npz).
    py -3 art/mameluke/design_r51/select_window.py r51d
"""
import sys, json, shutil
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
SUFFIX = '_' + sys.argv[1]
every = np.load(W / f'native_physics_cycles{SUFFIX}.npz'); names = every.files
frames = every[names[0]].shape[0]; windows = (frames - 1) // 32
rows = []
for k in range(windows):
    seam = {n: float(np.linalg.norm(every[n][32 * k + 32] - every[n][32 * k], axis=1).max() * 1000) for n in names}
    rows.append({'cycle': 10 + k, 'seam_mm': seam, 'passes_60mm': all(v < 60 for v in seam.values())})
choice = next((r for r in rows if r['passes_60mm']), None)
# --best (review evidence only): when no window passes, write the window with the smallest worst seam, UNCLOSED.
BEST = '--best' in sys.argv and choice is None
if BEST: best = min(rows, key=lambda r: max(r['seam_mm'].values()))
std = W / f'native_physics_raw{SUFFIX}.npz'; keep = W / f'native_physics_raw{SUFFIX}_cycle10.npz'
if not keep.exists(): shutil.copyfile(std, keep)
report = {'windows': rows, 'chosen_cycle': choice['cycle'] if choice else None,
          'deviation': None if choice is None or choice['cycle'] == 10 else
          'R53 takes cycle 10; that window fails the 60 mm seam limit, so the earliest later window of the same native run that passes is used'}
if BEST:
    report['best_unclosed_cycle'] = best['cycle']; report['best_unclosed_seam_mm'] = best['seam_mm']
    report['deviation'] = 'No window passes the 60 mm gate; the window with the smallest worst seam is written for UNCLOSED review only'
    k = best['cycle'] - 10
    np.savez_compressed(std, **{n: every[n][32 * k: 32 * k + 33] for n in names})
if choice:
    k = choice['cycle'] - 10
    np.savez_compressed(std, **{n: every[n][32 * k: 32 * k + 33] for n in names})
(H / f'window_selection{SUFFIX}.json').write_text(json.dumps(report, indent=1))
for r in rows: print(r['cycle'], {n.split('_')[1]: round(v, 1) for n, v in r['seam_mm'].items()}, 'PASS' if r['passes_60mm'] else '')
print('chosen', report['chosen_cycle'], 'best unclosed', report.get('best_unclosed_cycle'))
