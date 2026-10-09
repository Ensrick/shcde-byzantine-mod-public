"""Fresh-open preservation, source RED, four static selections and contacts."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]/'tools'))
import anim_cookbook as ac
from probe import SOURCE, HASH, fit, module
from fit_mantle import contacts, sha
from shields import select

preserve = module('preservation_r9', HERE.parents[1]/'reference_workflow/checks/compare_preservation.py')
cache_path = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-rest-wrist-r8-20261009/preservation_f/audit.json')


def actions():
    records = {}
    for action in bpy.data.actions:
        rows = []
        for slot in action.slots:
            bag = ac.channelbag(action, slot)
            if bag:
                for c in bag.fcurves:
                    rows.append([slot.identifier, c.data_path, c.array_index, c.extrapolation,
                        [[list(k.co), list(k.handle_left), list(k.handle_right), k.handle_left_type,
                          k.handle_right_type, k.interpolation, k.easing] for k in c.keyframe_points]])
        records[action.name] = preserve.digest(rows)
    return records


def pose():
    return {b.name:np.array(b.matrix).copy() for b in bpy.data.objects['Templar'].pose.bones}


def main():
    parser = argparse.ArgumentParser()
    for name in ('candidate', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.candidate.parent/'fit.json').read_text())
    assert sha(SOURCE) == HASH and sha(args.candidate) == receipt['candidate_sha256']
    cache = json.loads(cache_path.read_text())
    # R8 actually checked equality of these source assets in this exact candidate.
    assert cache['candidate_sha256'] == HASH
    hashes = cache['protected_asset_hashes']
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(270)
    assert set(hashes['meshes']) == {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert set(hashes['materials']) == {m.name for m in bpy.data.materials}
    assert set(hashes['images']) == {i.name for i in bpy.data.images}
    rig = bpy.data.objects['Templar']
    rest = {b.name:(b.parent.name if b.parent else None, np.array(b.matrix_local).tolist(), b.length) for b in rig.data.bones}
    original_actions = actions()
    print('SOURCE ACTIONS', len(original_actions), flush=True)
    original_matrices = {o.name:np.array(o.matrix_world).copy() for o in bpy.data.objects if o.type == 'MESH'}
    source_poses = {}
    for frame in (1, 60.5, 135, 269.5, 270):
        scene.frame_set(int(frame), subframe=frame%1)
        source_poses[frame] = pose()
    scene.frame_set(270)
    red = contacts(bpy.data.objects['R6 | fitted static mantle'])
    assert red['Right']['crossings'] > 0 and red['Left']['crossings'] > 0
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(270)
    candidate, limitations = preserve.snapshot('Templar')
    print('CANDIDATE ASSET SNAPSHOT', flush=True)
    changed = {}
    for category, protected in hashes.items():
        changed[category] = [n for n,h in protected.items() if preserve.digest(candidate[category][n]) != h]
    assert not any(changed.values()), changed
    candidate_actions = actions()
    assert all(candidate_actions[n] == h for n,h in original_actions.items())
    print('ORIGINAL ASSETS AND ACTIONS PRESERVED', flush=True)
    rig = bpy.data.objects['Templar']
    assert {b.name:(b.parent.name if b.parent else None, np.array(b.matrix_local).tolist(), b.length) for b in rig.data.bones} == rest
    assert all(np.max(np.abs(np.array(bpy.data.objects[n].matrix_world)-m)) < 1e-5 for n,m in original_matrices.items())
    shapes = json.loads(scene['r9_shields'])
    checked = []
    for frame, before in source_poses.items():
        scene.frame_set(int(frame), subframe=frame%1)
        after = pose()
        delta = max(float(np.max(np.abs(after[n]-m))) for n,m in before.items())
        assert delta < 1e-6, (frame, delta)
        mantle = contacts(bpy.data.objects['R9 | posed static mantle'])
        assert mantle['Right']['crossings'] == mantle['Left']['crossings'] == 0
        assert mantle['Foot R1 | body'] == mantle['Helmet'] == 0
        for choice, record in shapes.items():
            select(scene, choice)
            membership = {o.name for o in scene.objects if o.name.startswith(('R9 board |', 'R9 support |')) and not o.hide_render}
            assert membership == set(record['objects']), (choice, membership)
            board = fit.evaluated(bpy.data.objects[record['board']])
            counts = {n:len(fit.crossings(*board, *fit.evaluated(bpy.data.objects[n]))) for n in
                      ('Foot R1 | body', 'Helmet', 'R9 | posed static mantle', 'R6 | fitted static cloak')}
            assert not any(counts.values()), (choice, counts)
            checked.append(dict(frame=frame, choice=choice, pose_delta=delta, contacts=counts))
        print('CHECKED STATIC FRAME', frame, flush=True)
    selection_before = scene['r9_shield_selection']
    visible_before = {o.name:o.hide_render for o in scene.objects}
    try:
        select(scene, 'missing')
        raise AssertionError('Invalid choice accepted')
    except ValueError:
        pass
    assert selection_before == scene['r9_shield_selection']
    assert visible_before == {o.name:o.hide_render for o in scene.objects}
    result = dict(source_sha256=HASH, candidate_sha256=sha(args.candidate), inherited_asset_receipt_sha256=sha(cache_path),
        protected_counts={k:len(v) for k,v in hashes.items()}, preserved_original_action_sets=len(original_actions),
        protected_bones=len(rest), changed_original_assets=changed, unchanged_original_object_matrices=True,
        source_RED=red, candidate_mantle=mantle, static_samples=checked, invalid_choice_refused_without_mutation=True,
        coverage_limitations=limitations, full_motion_checked=False,
        open_contacts='Inherited cloak/body contacts, garment-layer seam and complete motion fits are separate pending work.')
    (args.out/'audit.json').write_text(json.dumps(result, indent=2)+'\n')
    print('PASS', len(checked), 'saved selections; protected assets', result['protected_counts'], 'original actions', len(original_actions), flush=True)


if __name__ == '__main__':
    main()
