"""Verify shoulder clearance and preservation after reopening the saved scene."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bake import END, START, coordinates, dump, fit, frame, sha
from shoulder_fit import SOURCE, arm_faces, assess, emblem_faces


def snapshot(path, times):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['Templar']
    mantle = bpy.data.objects['R39 | mantle']
    cloak = bpy.data.objects['R39 | cloak']
    body = bpy.data.objects['Foot R1 | body']
    mounts = [obj for obj in scene.objects if obj.type == 'MESH' and not obj.hide_render]
    assert len(mounts) == 19
    assert not any(m.type in ('CLOTH','COLLISION') and (m.show_render or m.show_viewport)
                   for obj in scene.objects for m in obj.modifiers)
    _, triangles = fit.evaluated(body)
    arm, glyph = arm_faces(body, triangles), emblem_faces(mantle)
    protected = hashlib.sha256()
    for layer in mantle.data.uv_layers:
        uv = np.array([list(v.uv) for v in layer.data])
        protected.update(layer.name.encode())
        protected.update(uv.tobytes())
    protected.update(mantle.data.materials[0].name.encode())
    protected.update(repr([tuple(p.vertices) for p in mantle.data.polygons]).encode())
    rows, matrices, cape = [], [], []
    for phase in times:
        frame(float(phase))
        skin, _ = fit.evaluated(body)
        rows.append(assess(mantle, arm, skin, glyph, check_context=True))
        matrices.append([np.asarray(rig.matrix_world @ bone.matrix) for bone in rig.pose.bones] +
                        [np.asarray(obj.matrix_world) for obj in mounts])
        cape.append(coordinates(cloak.evaluated_get(bpy.context.evaluated_depsgraph_get())))
    phases = (START, START+1, END-1, END)
    ends = []
    for phase in phases:
        frame(phase)
        ends.append(coordinates(mantle.evaluated_get(bpy.context.evaluated_depsgraph_get())))
    return (rows, np.asarray(matrices), np.asarray(cape), np.asarray(ends),
            protected.hexdigest(), rig.animation_data.action.name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(a.source)==SOURCE
    bake = json.loads(a.candidate.with_name('bake.json').read_text())
    assert sha(a.candidate)==bake['candidate_sha256']
    times = np.arange(START,END+.01,.5)
    before = snapshot(a.source, times)
    # Release the source's packed texture bank before loading the candidate.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    after = snapshot(a.candidate, times)
    assert before[4:] == after[4:]
    errors = dict(body_and_equipment=float(np.abs(before[1]-after[1]).max()),
                  cape=float(np.abs(before[2]-after[2]).max()),
                  mantle_join=float(np.abs(after[3][0]-after[3][-1]).max()),
                  mantle_join_step_change=float(np.abs((before[3][1]-before[3][0])
                    -(after[3][1]-after[3][0])).max()))
    assert errors['body_and_equipment'] == errors['cape'] == 0
    assert errors['mantle_join'] < 2e-6
    baseline = max(row['emblem_arm'] for row in before[0])
    candidate = max(row['emblem_arm'] for row in after[0])
    assert baseline>0
    record = dict(source_sha256=SOURCE, candidate_sha256=bake['candidate_sha256'],
                  half_frame_samples=len(times), preserved_errors=errors,
                  baseline_emblem_peak=baseline, corrected_emblem_peak=candidate,
                  before=before[0], after=after[0])
    dump(a.candidate.with_name('shoulder_readback.json'), record)
    print('REOPENED EMBLEM', baseline, candidate, errors, flush=True)
    assert candidate==0


if __name__ == '__main__':
    main()
