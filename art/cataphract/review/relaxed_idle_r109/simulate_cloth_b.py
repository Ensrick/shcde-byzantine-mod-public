"""Bounded native settling; retain every completed cycle and diagnostics."""
from pathlib import Path
import bpy, sys, json, numpy as np, time
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native import *

mode = 'head_turn'; rec = read(H / 'head_turn_setup_receipt_B.json')
p = R / rec['setup']; assert sha(p) == rec['setup_sha256']
dest = W / f'{mode}_native_cloth_raw_B.npz'; assert not dest.exists()
bpy.ops.wm.open_mainfile(filepath=str(p))
s = bpy.context.scene; ob = bpy.data.objects['R109_Current_Idle_Cloth']
rows, series, stable = [], [], 0
started = time.monotonic()
for f in range(1, 1442):
    s.frame_set(f); bpy.context.view_layer.update()
    q = gk.world_mesh(ob)[0]
    assert q.shape == (285, 3) and np.isfinite(q).all(), f
    series.append(q)
    if f % 36 == 1:
        print('## R109 native cloth phase', f, 'elapsed_seconds', round(time.monotonic()-started, 1), flush=True)
    if f > 1 and (f - 1) % 144 == 0:
        gap = float(np.linalg.norm(series[-1] - series[-145], axis=1).max())
        cycle = (f - 1) // 144
        stable = stable + 1 if gap < .004 else 0
        rows.append({'cycle': cycle, 'raw_endpoint_difference_m': gap})
        a = np.array(series)
        checkpoint = W / f'{mode}_native_cloth_B_cycle_{cycle:02d}.npz'
        np.savez_compressed(checkpoint, raw=a, last_cycle=a[-145:])
        report = {'cycles': rows, 'actual_frames': len(a), 'two_converged_cycles': stable >= 2,
                  'last_seam_m': gap, 'elapsed_seconds': time.monotonic()-started,
                  'cache_version': 'B', 'solver': rec['cloth_solver'],
                  'output': 'Unmodified raw native samples; no fitting, smoothing or frame blending.'}
        (H / f'{mode}_cloth_settle_B.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
        print('## R109 native idle cloth cycle B', cycle, gap, flush=True)
        if cycle >= 3 and stable >= 2:
            np.savez_compressed(dest, raw=a, last_cycle=a[-145:])
            break
assert stable >= 2, 'Native cloak unconverged; completed cycles retained'
print('## R109 raw native cloth B converged', flush=True)
