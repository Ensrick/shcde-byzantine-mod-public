"""R51 DIAGNOSTIC ONLY (not a deliverable, not the approved settling): does the front barding become periodic with
more settling cycles, or does it stay non-periodic?

The approved-settings bake (physics.py: 10 settling cycles) leaves a 175.7 mm front seam, over the unchanged 60 mm
closure limit. This reopens the saved setup (Native_Physics_Setup_R51.blend, identical cloth settings), runs CYCLES
gallop cycles and records the cycle-to-cycle drift of the phase-0 state for both armour pieces. Output:
settle_diagnostic.json next to this file; D:/.../native_physics_raw_settleNN_DIAGNOSTIC.npz (last 33 samples).
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script <this> -Tag claude_mameluke_r51_settle_diag -TimeoutSec 7200 [-ScriptArgs "cycles=20"]
"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
import bpy
import numpy as np
H = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
CYCLES = int(ARGS.get('cycles', '20')); PERIOD = 32; END = 1 + (CYCLES + 1) * PERIOD
bpy.ops.wm.open_mainfile(filepath=str(W / 'Native_Physics_Setup_R51.blend'))
scene = bpy.context.scene; scene.frame_start = 1; scene.frame_end = END
settings = json.loads((H / 'physics_settings.json').read_text())
objects = {}
for name in settings['garments']:
    ob = bpy.data.objects['R50_Physics_' + name]; objects[name] = ob
    cloth = next(x for x in ob.modifiers if x.type == 'CLOTH')
    cloth.point_cache.frame_start = 1; cloth.point_cache.frame_end = END
phase0 = {n: [] for n in objects}; last = {n: [] for n in objects}
for frame in range(1, END + 1):
    scene.frame_set(frame); bpy.context.view_layer.update()
    for name, ob in objects.items():
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear(); assert np.isfinite(q).all()
        if (frame - 1) % PERIOD == 0: phase0[name].append(q)
        if frame >= 1 + CYCLES * PERIOD: last[name].append(q)
    if (frame - 1) % PERIOD == 0: print('## settle diagnostic', frame, 'of', END, flush=True)
report = {'status': 'DIAGNOSTIC ONLY; not the approved 10-cycle settling; not for review or closure',
          'cycles': CYCLES, 'end_frame': END, 'cycle_to_cycle_phase0_drift_mm': {}}
for name in objects:
    s = np.array(phase0[name])
    report['cycle_to_cycle_phase0_drift_mm'][name] = (np.linalg.norm(np.diff(s, axis=0), axis=2).max(1) * 1000).round(1).tolist()
    report.setdefault('final_seam_mm', {})[name] = float(np.linalg.norm(last[name][-1] - last[name][0], axis=1).max() * 1000)
np.savez_compressed(W / f'native_physics_raw_settle{CYCLES}_DIAGNOSTIC.npz', **{n: np.array(v) for n, v in last.items()})
(H / 'settle_diagnostic.json').write_text(json.dumps(report, indent=1))
print('## settle diagnostic', json.dumps(report['final_seam_mm']), flush=True)
