"""Small constant input-pattern fit; no pin, physics, actor or output fitting."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LOCAL = Path(__file__).resolve().parent
sys.path.insert(0, str(LOCAL))
from prepare_cloth import action_sha, core, TEMPLATE_SHA
sys.path.insert(0, str(LOCAL.parent / 'run_cloth_r26'))
from feedback import self_pairs, surface_defects


def coords(values):
    result = np.empty(len(values) * 3, dtype=np.float32)
    values.foreach_get('co', result)
    return result.reshape(-1, 3)


def raw(obj):
    return dict(mesh=coords(obj.data.vertices), keys={key.name: coords(key.data) for key in obj.data.shape_keys.key_blocks})


def put_pattern(obj, original, delta):
    obj.data.vertices.foreach_set('co', np.asarray(original['mesh'] + delta, dtype=np.float32).ravel())
    for key in obj.data.shape_keys.key_blocks:
        key.data.foreach_set('co', np.asarray(original['keys'][key.name] + delta, dtype=np.float32).ravel())
    obj.data.update()
    actual = raw(obj)
    assert np.array_equal(actual['mesh'], np.asarray(original['mesh'] + delta, dtype=np.float32))
    assert all(np.array_equal(actual['keys'][name], np.asarray(values + delta, dtype=np.float32))
               for name, values in original['keys'].items())


def preserve(snapshot, authority, mesh_name, action_digests):
    failures = []
    for category, records in authority.items():
        for name, expected in records.items():
            current = snapshot.get(category, {}).get(name)
            if category == 'meshes' and name == mesh_name:
                assert current.keys() == expected.keys()
                assert all(current[field] == value for field, value in expected.items() if field not in ('co', 'keys'))
                assert [key[:3] for key in current['keys']] == [key[:3] for key in expected['keys']]
            elif current != expected:
                failures.append((category, name))
    failures += [('actions', name) for name, value in action_digests.items() if snapshot['actions'].get(name) != value]
    assert not failures, failures
    return failures


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--source-inputs', type=Path, required=True)
    parser.add_argument('--diagnostic', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    reference = json.loads(args.reference.with_name('reference30.json').read_text())
    source = json.loads(args.source_inputs.read_text())
    assert core.sha(args.stage) == recipe['candidate_sha256']
    assert core.sha(args.reference) == reference['candidate_sha256']
    assert source['status'].startswith('PASS') and source['count'] == 1921
    assert source['source_sha256'] == core.sha(args.reference)
    assert reference['template_sha256'] == recipe['parent_candidate_sha256'] == TEMPLATE_SHA
    failed = [json.loads(path.read_text()) for path in args.diagnostic.glob('fixture_*.json')]
    assert len(failed) == 17
    failed = [record for record in failed if record['status'] == 'FAIL']
    assert len(failed) == 1 and failed[0]['label'] == 'R26 | cloak-specific actual body contact'
    problem = failed[0]
    assert problem['conflicting_positive_ids'] == [0, 1]
    assert problem['edge_crossings'] == problem['contained_positive_vertices'] == problem['ambiguous_positive_vertices'] == 0
    worst = min(problem['vertex_examples'], key=lambda row: row['gap'])
    assert worst['vertex'] == 0 and worst['hard']
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'fit_collar.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.stage), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['R26 | native cloak']
    assert obj.data.users == obj.data.shape_keys.users == 1
    flags = [(mod.show_viewport, mod.show_render) for mod in obj.modifiers]
    for mod in obj.modifiers:
        mod.show_viewport = mod.show_render = False
    core.frame(worst['phase'])
    points, faces = core.fit.evaluated(obj)
    target = core.fit.evaluated(bpy.data.objects[problem['label']])
    hit = BVHTree.FromPolygons(*target, all_triangles=True).find_nearest(points[0])
    assert abs(hit[3] - worst['gap']) < 1e-6
    direction = (points[0] - hit[0]).normalized()
    displacement = direction * (problem['required_vertex_gap'] + .002 - hit[3])
    assert 0 < displacement.length < .025
    local = obj.matrix_world.to_3x3().inverted() @ displacement
    distances = np.linalg.norm(np.asarray(points) - np.array(points[0]), axis=1)
    weight = np.clip(1 - distances / .18, 0., 1.)
    weight = weight * weight * (3 - 2 * weight)
    delta = np.asarray(weight[:, None] * np.array(local), dtype=np.float32)
    original = raw(obj)
    mesh_name = obj.data.name
    actions = {bpy.data.objects['Templar'].animation_data.action.name:
               action_sha(bpy.data.objects['Templar'].animation_data.action),
               obj.data.shape_keys.animation_data.action.name: action_sha(obj.data.shape_keys.animation_data.action)}
    put_pattern(obj, original, delta)
    core.fit.update()
    after_points, _ = core.fit.evaluated(obj)
    measured = float(np.abs(np.array(after_points) - np.array(points)).max())
    assert max((a - b).length for a, b in zip(after_points, points)) < .025
    post_gap = BVHTree.FromPolygons(*target, all_triangles=True).find_nearest(after_points[0])[3]
    assert post_gap >= problem['required_vertex_gap'] - 1e-5
    raw_quality = {}
    for name, values in original['keys'].items():
        old_points = [obj.matrix_world @ Vector(value) for value in values]
        new_points = [obj.matrix_world @ Vector(value) for value in np.asarray(values + delta, dtype=np.float32)]
        old_defects, new_defects = [surface_defects(p, faces, []) for p in (old_points, new_points)]
        old_pairs, new_pairs = [set(map(tuple, self_pairs(p, faces))) for p in (old_points, new_points)]
        assert not new_pairs - old_pairs
        assert all(new_defects[field] <= old_defects[field] for field in ('zero_edges', 'degenerate_triangles'))
        raw_quality[name] = dict(before=old_defects, after=new_defects, added_self_pairs=len(new_pairs - old_pairs),
                                 previous_self_pairs=len(old_pairs), current_self_pairs=len(new_pairs))
    for mod, state in zip(obj.modifiers, flags):
        mod.show_viewport, mod.show_render = state
    core.frame(1.)
    snapshot = core.compact_assets()
    deficits = preserve(snapshot, source['assets'], mesh_name, actions)
    np.savez_compressed(args.out / 'input_pattern_delta.npz', local=delta)
    fit = dict(status='INPUT PATTERN CANDIDATE; full clock/goal/bake/appearance pending',
        source_stage_sha256=core.sha(args.stage), source_reference30_sha256=core.sha(args.reference),
        source_inputs_receipt_sha256=core.sha(args.source_inputs), mesh=mesh_name,
        affected_vertices=np.flatnonzero(weight).tolist(), source_phase=worst['phase'],
        source_vertex_gap=hit[3], required_gap=problem['required_vertex_gap'],
        candidate_vertex_gap_at_source_worst_phase=post_gap, raw_input_shape_quality=raw_quality,
        world_direction=list(direction), maximum_world_shift=displacement.length,
        measured_maximum_world_component_shift=measured, unchanged_fit_guard=.025,
        feather_radius=.18, delta_sha256=core.sha(args.out / 'input_pattern_delta.npz'),
        method='Same constant local displacement per vertex in mesh and every raw input key; smooth spatial feather. No time-dependent fit.',
        original_asset_deficits=deficits, physics_changes=[], pin_weight_changes=[], actor_changes=[])
    target_scene = args.out / 'inspection_native.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target_scene), compress=True)
    new_recipe = copy.deepcopy(recipe)
    new_recipe.update(parent_candidate_sha256=core.sha(args.stage), q_template_sha256=TEMPLATE_SHA,
        candidate_sha256=core.sha(target_scene), input_pattern_fit=fit,
        status='PREPARED small input collar fit; new source/goal/native/appearance gates pending')
    core.dump(args.out / 'prepare.json', new_recipe)
    core.dump(args.out / 'input_pattern_fit.json', fit)
    ref_out = args.out / 'reference30'
    ref_out.mkdir()
    bpy.ops.wm.open_mainfile(filepath=str(args.reference), load_ui=False, use_scripts=False)
    obj = bpy.data.objects['R26 | native cloak']
    before = raw(obj)
    assert np.array_equal(before['mesh'], original['mesh'])
    assert all(np.array_equal(before['keys'][name], values) for name, values in original['keys'].items())
    put_pattern(obj, before, delta)
    for action in bpy.data.actions:
        action.use_fake_user = True
    core.frame(1)
    preserve(core.compact_assets(), source['assets'], mesh_name, {})
    ref_scene = ref_out / 'input30.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(ref_scene), compress=True)
    ref_record = copy.deepcopy(reference)
    ref_record.update(candidate_sha256=core.sha(ref_scene), dense_candidate_sha256=core.sha(target_scene),
        input_pattern_fit=fit, source_before_fit_sha256=core.sha(args.reference))
    core.dump(ref_out / 'reference30.json', ref_record)
    print('R27 CONSTANT INPUT COLLAR FIT SAVED', fit, flush=True)


if __name__ == '__main__':
    main()
