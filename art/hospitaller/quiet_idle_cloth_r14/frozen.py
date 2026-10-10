"""Stored raw samples and actual evaluated driver clock, including final frame."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'sword_inspection_idle_r12'))
from common import sha


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    r = json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source) == r['candidate_sha256']
    raw_path = a.source.with_name('native_cloth.npz')
    assert sha(raw_path) == r['raw_samples_sha256']
    raw = np.load(raw_path)
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    records = {}
    for g in r['garments']:
        obj = bpy.data.objects[g['display']]
        after = [(m,m.show_viewport) for m in obj.modifiers]
        for m,state in after:
            m.show_viewport = False
        keys = obj.data.shape_keys.key_blocks
        assert len(keys) == r['end']+1
        for frame, coords in enumerate(raw[g['role']],1):
            key = keys[f'Native {frame:04d}']
            stored = np.array([list(v.co) for v in key.data],dtype=np.float32)
            assert np.array_equal(stored,coords)
        precision = []
        for frame in np.linspace(r['start'],r['end'],5).astype(int):
            scene.frame_set(int(frame))
            ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = ev.to_mesh()
            actual = np.array([list(v.co) for v in mesh.vertices])
            ev.to_mesh_clear()
            error = float(np.max(np.abs(actual-raw[g['role']][frame-1])))
            actual_time = obj.data.shape_keys.eval_time
            key_time = keys[f'Native {frame:04d}'].frame
            neighbor = frame+1 if actual_time > key_time else frame-1
            gap = abs(keys[f'Native {neighbor:04d}'].frame-key_time)
            adjacent = float(np.max(np.abs(raw[g['role']][neighbor-1]-raw[g['role']][frame-1])))
            bound = adjacent*abs(actual_time-key_time)/gap+2e-6
            assert error <= bound,(g['role'],frame,error,bound)
            precision.append(dict(frame=int(frame),actual_error=error,key_time=key_time,driver_time=actual_time,clock_rounding_bound=bound))
        for m,state in after:
            m.show_viewport = state
        records[g['role']] = dict(raw_stored_keys_exact=r['end'],evaluated_phases=precision)
    enabled = [(o.name,m.name) for o in scene.objects for m in o.modifiers
        if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
    assert not enabled
    a.out.write_text(json.dumps(dict(candidate_sha256=sha(a.source),raw_sha256=sha(raw_path),
        garments=records,enabled_physics=enabled),indent=2)+'\n')
    print('EXACT FROZEN SAMPLE / NATIVE CLOCK CHECK COMPLETE',flush=True)


if __name__ == '__main__':
    main()
