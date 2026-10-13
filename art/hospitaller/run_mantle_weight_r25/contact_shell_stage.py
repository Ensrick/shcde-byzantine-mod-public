"""Separate receipted contact-shell trial and bounded moving native pre-roll."""
import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from static_isolation import SOURCE_SHA, dump, fit, frame, sha, solver_properties


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--probe-frames', type=int, default=61)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.source) == SOURCE_SHA
    args.out.mkdir(parents=True, exist_ok=False)
    recipe = copy.deepcopy(json.loads(args.source.with_name('bake.json').read_text()))
    startup = copy.deepcopy(json.loads(args.source.with_name('startup.json').read_text()))
    assert startup['candidate_sha256'] == SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['R23 | native mantle']
    cloth = next(mod for mod in obj.modifiers if mod.type == 'CLOTH')
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cloth.point_cache):
        bpy.ops.ptcache.free_bake()
    frame(1)
    report = dict(source_sha256=SOURCE_SHA, helper_sha256=sha(Path(__file__)),
        mass=cloth.settings.mass, wind_response=cloth.settings.effector_weights.wind,
        cloth_before=cloth.collision_settings.distance_min, after=.003,
        obstacles_before={item.name:item.collision.thickness_outer for item in cloth.collision_settings.collection.objects},
        scope='Only collision shell calibration, not mass, pins, wind, source input geometry, original run or final body/equipment/colour/cape. Same clean initialization.',
        rationale='Static paired/contact-isolation reproducer: combined0.053/0.098 contact shells overlap initial cloth/equipment spacing. Body minimum free gap0.0104803 exceeds new0.006 combined shell, in the same world units. Residual worn-gear proximity remains explicit.')
    cloth.collision_settings.distance_min = .003
    for item in cloth.collision_settings.collection.objects:
        item.collision.thickness_outer = .003
    cloth.show_viewport = cloth.show_render = True
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / 'inspection_native.blend'), compress=True)
    report['candidate_sha256'] = sha(args.out / 'inspection_native.blend')
    startup['candidate_sha256'] = report['candidate_sha256']
    startup['clean_input_sha256'] = SOURCE_SHA
    startup['contact_shell_change'] = report
    recipe['native_contact_shell'] = report
    recipe['native_startup'] = startup
    dump(args.out / 'startup.json', startup)
    dump(args.out / 'contact_shell.json', report)
    dump(args.out / 'bake.json', recipe)
    shutil.copy2(args.source.with_name('warmup_check.json'), args.out / 'warmup_check.json')
    cloth.point_cache.frame_end = args.probe_frames
    rest = np.array([list(vertex.co) for vertex in obj.data.vertices])
    edges = np.array([list(edge.vertices) for edge in obj.data.edges])
    lengths = np.linalg.norm(rest[edges[:, 1]] - rest[edges[:, 0]], axis=1)
    rows, states = [], []
    for phase in range(1, args.probe_frames + 1):
        frame(phase)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        coords = np.array([list(vertex.co) for vertex in evaluated.data.vertices])
        assert coords.shape == rest.shape and np.isfinite(coords).all()
        states.append(coords)
        ratios = np.linalg.norm(coords[edges[:, 1]] - coords[edges[:, 0]], axis=1) / lengths
        rows.append(dict(frame=phase, maximum_edge_ratio=float(ratios.max()),
            stretched_above_double=int((ratios > 2).sum()),
            max_displacement=float(np.linalg.norm(coords - rest, axis=1).max()),
            solver=solver_properties(evaluated.modifiers[cloth.name])))
        dump(args.out / 'moving_probe.json', dict(stage_sha256=report['candidate_sha256'], rows=rows,
            limits='Moving native initial pre-roll with original headwind, not the captured complete run or visual acceptance.'))
        if phase % 10 == 0:
            print('R25 CONTACT MOVING', json.dumps(rows[-1]), flush=True)
    np.savez_compressed(args.out / 'moving_probe.npz', mantle=np.array(states, dtype=np.float32), rest=rest, edges=edges)
    assert max(row['maximum_edge_ratio'] for row in rows) < 3., 'Contact trial still severely strains cloth; do not full-bake'
    print('R25 CONTACT STAGE SHORT PROBE COMPLETE', report['candidate_sha256'], flush=True)


if __name__ == '__main__':
    main()
