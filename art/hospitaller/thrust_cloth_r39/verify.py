"""Reopen the candidate and check the displayed garment surfaces and clock."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bake import END, START, audit, coordinates, dump, frame, sha


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder = a.source.parent
    recipe = json.loads((folder/'bake.json').read_text())
    assert sha(a.source) == recipe['candidate_sha256']
    bank = folder/'native_cloth.npz'
    assert sha(bank) == recipe['raw_samples_sha256']
    raw = np.load(bank)
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    assert bpy.data.objects['Templar'].animation_data.action.name == recipe['action']
    assert not any(m.type in ('CLOTH','COLLISION') and (m.show_render or m.show_viewport)
                   for obj in scene.objects for m in obj.modifiers)
    garments = {g['role']: bpy.data.objects[g['display']] for g in recipe['garments']}
    targets = [obj for obj in scene.objects if obj.type == 'MESH'
               and not obj.hide_render and obj not in garments.values()]
    assert len(garments) == 2 and len(targets) == 17
    errors = {}
    for role, obj in garments.items():
        modifiers = [m for m in obj.modifiers if m.show_viewport]
        for m in modifiers:
            m.show_viewport = False
        maximum = {'integer': 0., 'interpolated': 0.}
        for i, phase in enumerate(np.arange(START, END+.01, .5)):
            frame(float(phase))
            index = i//2
            expected = raw[role][index] if i%2 == 0 else (raw[role][index]+raw[role][index+1])*.5
            sample = coordinates(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            key = 'integer' if i%2 == 0 else 'interpolated'
            maximum[key] = max(maximum[key], float(np.max(np.abs(sample-expected))))
        print('SAMPLE ERROR', role, maximum, flush=True)
        errors[role] = maximum
        for m in modifiers:
            m.show_viewport = True
    rows = audit(scene, targets, garments, START, END, .5)
    misses = [row for row in rows if row['layers'] or any(
        row[role]['self_pairs'] or any(row[role]['contacts'].values()) for role in garments)]
    dump(folder/'display_readback.json', dict(candidate_sha256=recipe['candidate_sha256'],
        maximum_sample_errors=errors, frames=len(rows), contacts=rows, affected_phases=len(misses),
        live_physics=False, exact_native_samples=all(v['integer']<2e-6 for v in errors.values()),
        linear_interpolation_passed=all(v['interpolated']<2e-6 for v in errors.values()),
        audit='Triangle surface crossings at half-frame intervals.'))
    print('DISPLAY READBACK', len(rows), len(misses), errors, flush=True)


if __name__ == '__main__':
    main()
