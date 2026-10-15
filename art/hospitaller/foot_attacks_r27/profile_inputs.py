"""Measure obsolete-scene evaluation without changing any required input surface."""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_cloth import TEMPLATE, TEMPLATE_SHA, core


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert core.sha(TEMPLATE) == TEMPLATE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    for obj in scene.objects:
        for mod in obj.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    fixtures = list(bpy.data.collections['R26 | actual equipped native contacts'].objects)
    sources = [bpy.data.objects[obj.name.removeprefix('R26 | actual contact ')] for obj in fixtures]
    required = list(dict.fromkeys([*fixtures, *sources, bpy.data.objects['R26 | cloak-specific actual body contact'],
                                  bpy.data.objects['R26 | native mantle'], bpy.data.objects['R26 | native cloak']]))
    assert len(fixtures) == len(sources) == 17
    phases = (1., 40.25, 80.5, 120.75, 160., 200.25, 241.)
    reference, timings = {}, {}
    for label in ('baseline', 'required_only'):
        if label == 'required_only':
            hidden = [obj.name for obj in scene.objects if obj.type == 'MESH' and obj not in required and not obj.hide_viewport]
            for name in hidden:
                bpy.data.objects[name].hide_viewport = True
            for obj in required:
                assert not obj.hide_viewport and not obj.hide_get(), obj.name
            core.fit.update()
        rows = []
        for phase in phases:
            started = time.perf_counter()
            core.frame(phase)
            frame_seconds = time.perf_counter() - started
            surfaces = {obj.name: core.fit.evaluated(obj) for obj in required}
            bones = np.asarray([np.array(core.fit.world(rig, bone)) for bone in rig.pose.bones])
            if label == 'baseline':
                reference[phase] = (surfaces, bones)
            else:
                old, old_bones = reference[phase]
                assert np.array_equal(bones, old_bones)
                for name, (points, faces) in surfaces.items():
                    assert faces == old[name][1] and np.array_equal(np.asarray(points), np.asarray(old[name][0])), (phase, name)
            rows.append(dict(phase=phase, frame_seconds=frame_seconds, total_seconds=time.perf_counter() - started))
            print('R27 INPUT PROFILE', label, rows[-1], flush=True)
        timings[label] = rows
    core.dump(args.out, dict(status='PASS actual required inputs exactly unchanged by obsolete-mesh viewport exclusion',
        source_sha256=TEMPLATE_SHA, required=[obj.name for obj in required], hidden_obsolete_meshes=hidden,
        phases=list(phases), timings=timings, no_scene_save=True, no_simulation=True,
        limitation='Seven source poses, not full new-action or full-clock proof. No render visibility or physics settings changed.'))


if __name__ == '__main__':
    main()
