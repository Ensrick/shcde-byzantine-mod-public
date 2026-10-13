"""Exact concave shield collision input and bounded static garment dressing."""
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
sys.path.insert(0, str(HERE.parent / 'run_mantle_r24'))
from surface_body import topology, alias_error
from native_startup import exact_tracks
from static_isolation import dump, fit, frame, sha
from initial_fit import dress

EXPECTED = '4b49381c1e6b20e2c89492d937c2466d3b4387af2979a26e9861b889ff1b2ce9'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.source) == EXPECTED
    args.out.mkdir(parents=True, exist_ok=False)
    recipe = copy.deepcopy(json.loads(args.source.with_name('bake.json').read_text()))
    startup = copy.deepcopy(json.loads(args.source.with_name('startup.json').read_text()))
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
    board = bpy.data.objects['R9 board | templar_heater']
    target = bpy.data.objects['R23 | source-tracked closed heater']
    assert float(np.abs(np.array(target.matrix_world) - np.eye(4)).max()) < 2e-6
    points, faces = fit.evaluated(board)
    assert len(points) == len(board.data.vertices)
    board.data.calc_loop_triangles()
    assert faces == [tuple(triangle.vertices) for triangle in board.data.loop_triangles]
    info = topology(board, points, outward=True, fan_caps=True)
    assert info['after']['caps'] == info['after']['extra_cap_geometry'] == 0
    assert not info['skipped_duplicate_or_degenerate_faces'] and not info['centroid_support']
    target.shape_key_clear()
    mesh = bpy.data.meshes.new('R25 | actual concave heater contact surface')
    mesh.from_pydata([points[index] for index in info['source_indices']], [], info['faces'])
    mesh.update()
    target.data = mesh
    fitted = dress(obj, cloth, list(cloth.collision_settings.collection.objects), args.out / 'initial_fit.json')
    tracks, maximum = [], 0.
    phases = np.arange(1, 481.001, .5)
    for phase in phases:
        frame(float(phase))
        actual = np.array([list(point) for point in fit.evaluated(board)[0]])
        maximum = max(maximum, alias_error(actual, info))
        tracks.append(actual[info['source_indices']])
    assert maximum < 2e-6
    frame(1)
    exact_tracks(target, tracks, phases)
    old = next(item for item in recipe['mantle_correction']['closed_collision_inputs'] if item['object'] == target.name)
    info['topology_faces'] = info.pop('faces')
    info.update(object=target.name, source=board.name, actual_closed_surface=True,
        radial_padding=0., phase_step=.5, phases=phases.tolist(),
        selection_indices=list(range(len(board.data.vertices))), maximum_source_alias_drift=maximum,
        vertices=len(mesh.vertices), faces=len(mesh.polygons), original_skin_tracks=True,
        scope='Exact actual concave board surface, no added caps/padding/convexification; rigid source mesh and placement unchanged.')
    recipe['mantle_correction']['closed_collision_inputs'] = [info if item['object'] == target.name else item
        for item in recipe['mantle_correction']['closed_collision_inputs']]
    frame(1)
    receipt = dict(source_sha256=EXPECTED, helper_sha256=sha(Path(__file__)),
        fitter_sha256=sha(HERE / 'initial_fit.py'), old_shield_input=old, actual_shield_input=info,
        initial_fit=fitted, author_accepted=False,
        scope='Native shield contact input and bounded initial mantle fitting only; source body/equipment/colours/UVs/pin weights/mass/headwind/final action/frozen cape unchanged.')
    cloth.show_viewport = cloth.show_render = True
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / 'inspection_native.blend'), compress=True)
    receipt['candidate_sha256'] = sha(args.out / 'inspection_native.blend')
    recipe['native_actual_contact'] = receipt
    recipe['native_startup']['actual_contact_change'] = receipt
    startup['candidate_sha256'] = receipt['candidate_sha256']
    startup['actual_contact_change'] = receipt
    dump(args.out / 'actual_contact.json', receipt)
    dump(args.out / 'startup.json', startup)
    dump(args.out / 'bake.json', recipe)
    shutil.copy2(args.source.with_name('warmup_check.json'), args.out / 'warmup_check.json')
    print('R25 ACTUAL CONTACT STAGE', receipt['candidate_sha256'], flush=True)


if __name__ == '__main__':
    main()
