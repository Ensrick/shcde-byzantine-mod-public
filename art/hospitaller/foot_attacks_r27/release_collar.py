"""Release only the measured infeasible collar anchors, not front fastenings."""
import argparse
import copy
import json
import sys
from pathlib import Path

import bpy
import numpy as np

LOCAL = Path(__file__).resolve().parent
sys.path.insert(0, str(LOCAL))
from prepare_cloth import core, TEMPLATE_SHA
sys.path.insert(0, str(LOCAL.parent / 'run_cloth_r26'))
from geometry import self_clearance
from sewn_contact_trial import audit

EXPECTED = {23, 24, 25, 55, 447, 448, 450, 451, 455, 1113, 1114}
RIGHT = {29, 58, 377, 380, 462, 1145}
LEFT = {27, 28, 56, 57, 85, 86, 115, 144, 173, 454, 456, 457, 459, 460, 461,
        515, 517, 518, 572, 574, 575, 631, 632, 688, 689, 1115, 1116, 1144, 1172, 1200, 1228}


def release(obj):
    cloth = next(m for m in obj.modifiers if m.type == 'CLOTH')
    group = obj.vertex_groups[cloth.settings.vertex_group_mass]
    exclude = obj.vertex_groups[cloth.collision_settings.vertex_group_object_collisions]
    weights = {v.index: {g.group: g.weight for g in v.groups} for v in obj.data.vertices}
    hard = {i for i, values in weights.items() if values.get(group.index, 0.) >= .999}
    assert len(hard) == 123 and EXPECTED <= hard
    assert not EXPECTED & (RIGHT | LEFT), 'Do not release either reviewed front fastening patch'
    assert len(hard - EXPECTED) == 112
    group.remove(sorted(EXPECTED))
    exclude.remove(sorted(EXPECTED))
    after = {v.index: {g.group: g.weight for g in v.groups} for v in obj.data.vertices}
    expected = copy.deepcopy(weights)
    for i in EXPECTED:
        expected[i].pop(group.index)
        expected[i].pop(exclude.index)
    assert after == expected, 'Unexpected change to deformation or other pin weights'
    return hard - EXPECTED


def preserved(before, after, mesh):
    differences = []
    for category, records in before.items():
        for name, expected in records.items():
            actual = after.get(category, {}).get(name)
            if category == 'meshes' and name == mesh:
                assert actual.keys() == expected.keys()
                differences.extend((category, name, field) for field in expected
                                   if field != 'weights' and actual[field] != expected[field])
            elif actual != expected:
                differences.append((category, name))
    assert not differences, differences


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--failed', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    reference = json.loads(args.reference.with_name('reference30.json').read_text())
    failed = json.loads(args.failed.read_text())
    assert core.sha(args.stage) == recipe['candidate_sha256']
    assert core.sha(args.reference) == reference['candidate_sha256']
    assert failed['status'] == 'FAIL hard body/gear targets' and failed['frames'] == 1921
    assert set(failed['implicated_ids']) == EXPECTED
    assert {name for row in failed['rows'] for name, detail in row['fixtures'].items()
            if detail['implicated_ids']} == {'R26 | actual contact Helmet'}
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'release_collar.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.stage), load_ui=False, use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
    before = core.compact_assets()
    obj = bpy.data.objects['R26 | native mantle']
    cloth = next(m for m in obj.modifiers if m.type == 'CLOTH')
    hard = release(obj)
    preserved(before, core.compact_assets(), obj.data.name)
    core.frame(1.)
    quality = self_clearance(*core.fit.evaluated(obj), hard, 2 * cloth.collision_settings.self_distance_min)
    core.dump(args.out / 'initial_self_radius.json', quality)
    assert quality['clear'], 'Newly free initial collar is physically infeasible'
    fixtures = [o for o in cloth.collision_settings.collection.objects
                if not o.name.startswith(('R26 | native ', 'R26 | immutable ', 'R26 | dense immutable '))]
    phases = (1., 721., 753.5, 763., 771., 788.5, 801., 881., 961.)
    bad, measured = audit(obj, fixtures, args.out / 'sparse_hard_targets.json', phases=phases)
    assert not bad and measured == hard
    change = dict(status='INPUT SEWING CANDIDATE; full goals/native output/appearance pending',
        source_stage_sha256=core.sha(args.stage), failed_hard_gate_sha256=core.sha(args.failed),
        released_ids=sorted(EXPECTED), previous_hard=123, retained_hard=112,
        retained_hard_ids=sorted(hard), both_front_fastening_patches_unchanged=True,
        input_geometry_unchanged=True, body_action_grips_unchanged=True,
        mass_wind_contact_radii_accuracy_unchanged=True, raw_output_fitting=False)
    bpy.context.preferences.filepaths.save_version = 0
    scene = args.out / 'inspection_native.blend'
    core.frame(1.)
    bpy.ops.wm.save_as_mainfile(filepath=str(scene), compress=True)
    updated = copy.deepcopy(recipe)
    updated.update(parent_candidate_sha256=core.sha(args.stage), q_template_sha256=TEMPLATE_SHA,
        candidate_sha256=core.sha(scene), input_sewing_release=change,
        status='PREPARED localized collar sewing release; source/goals/native/appearance gates pending')
    updated['garments'][0]['hard_pins'] = 112
    core.dump(args.out / 'prepare.json', updated)
    core.dump(args.out / 'input_sewing_release.json', change)
    reference_out = args.out / 'reference30'
    reference_out.mkdir()
    bpy.ops.wm.open_mainfile(filepath=str(args.reference), load_ui=False, use_scripts=False)
    before = core.compact_assets()
    obj = bpy.data.objects['R26 | native mantle']
    assert release(obj) == hard
    preserved(before, core.compact_assets(), obj.data.name)
    for action in bpy.data.actions:
        action.use_fake_user = True
    core.frame(1.)
    target = reference_out / 'input30.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    new_ref = copy.deepcopy(reference)
    new_ref.update(candidate_sha256=core.sha(target), dense_candidate_sha256=core.sha(scene),
        input_sewing_release=change, source_before_sewing_sha256=core.sha(args.reference))
    core.dump(reference_out / 'reference30.json', new_ref)
    print('R27 LOCAL COLLAR RELEASE PREPARED', updated['candidate_sha256'], flush=True)


if __name__ == '__main__':
    main()
