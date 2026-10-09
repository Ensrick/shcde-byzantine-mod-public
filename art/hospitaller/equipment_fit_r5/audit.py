"""Fresh-open preservation, rigid mounting and actual hand/shield-surface checks."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


prior = module('r5_prior_audit', HERE.parent / 'equipment_options_r4/audit.py')
orientation = module('r5_orientation_audit', HERE / 'orientation.py')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    receipt = json.loads((args.root / 'fit.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    source_meshes = {o.name: prior.signature(o) for o in bpy.data.objects if o.type == 'MESH'}
    actions = set(bpy.data.actions.keys())
    rig = bpy.data.objects['Templar']
    action = rig.animation_data.action.name
    bpy.context.scene.frame_set(270)
    source_evaluated = {}
    for old_name in receipt['copied_source_objects'].values():
        obj = bpy.data.objects[old_name]
        vertices, _ = prior.probe.contact.evaluated(obj)
        source_evaluated[old_name] = [obj.matrix_world.inverted() @ p for p in vertices]
    reference = []
    for i in range(151):
        frame = 270 + i / 2
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        reference.append(prior.poses(rig))
    bpy.ops.wm.open_mainfile(filepath=str(args.root / 'foot_equipment_r5.blend'), load_ui=False, use_scripts=False)
    changed = [name for name, sig in source_meshes.items() if prior.signature(bpy.data.objects[name]) != sig]
    lost_actions = sorted(actions - set(bpy.data.actions.keys()))
    changed_copies = [name for name, old in receipt['copied_source_objects'].items()
                      if prior.signature(bpy.data.objects[name]) != source_meshes[old]]
    rig, body = bpy.data.objects['Templar'], bpy.data.objects['Foot R1 | body']
    axis = Vector(receipt['sword_axis_in_hand'])
    max_pose = max_mount = 0
    min_guard = min_pommel = float('inf')
    contacts = []
    for i in range(151):
        frame = 270 + i / 2
        bpy.context.scene.frame_set(int(frame), subframe=frame % 1)
        max_pose = max(max_pose, float(np.max(np.abs(reference[i] - prior.poses(rig)))))
        for gear in receipt['gear']:
            expected = rig.matrix_world @ rig.pose.bones['mixamorig:' + gear['bone']].matrix @ Matrix(gear['mount'])
            actual = bpy.data.objects[gear['object']].matrix_world
            max_mount = max(max_mount, float(np.max(np.abs(np.array(expected) - np.array(actual)))))
        if i % 10:
            continue
        right = rig.matrix_world @ rig.pose.bones['mixamorig:RightHand'].matrix
        inverse = right.inverted()
        hp, hf, chosen = prior.probe.hand_surface(body)
        hand_max = max((inverse @ hp[j]).dot(axis) for j in chosen)
        hand_min = min((inverse @ hp[j]).dot(axis) for j in chosen)
        crossing = {}
        for name in receipt['sword_objects']:
            if name.endswith('Hild_low'):
                continue
            pp, pf = prior.probe.contact.evaluated(bpy.data.objects[name])
            crossing[name] = len(prior.probe.contact.crossings(pp, pf, hp, hf))
            if name.endswith('Guard_low'):
                min_guard = min(min_guard, min((inverse @ v).dot(axis) for v in pp) - hand_max)
            if 'octagonal pommel' in name:
                min_pommel = min(min_pommel, hand_min - max((inverse @ v).dot(axis) for v in pp))
        shield = bpy.data.objects[receipt['shield_objects'][0]]
        sp, sf = prior.probe.contact.evaluated(shield)
        bp, bf = prior.probe.contact.evaluated(body)
        # The actual board must not pass through body/hand; hardware grip contact is separate.
        shield_body = len(prior.probe.contact.crossings(sp, sf, bp, bf))
        contacts.append(dict(frame=frame, hand_vertices=len(chosen), hand_faces=len(hf),
                             metal_hand_crossings=crossing, shield_body_crossings=shield_body,
                             orientation=orientation.shield_frame(receipt)))
    ratios = {}
    evaluated_surface_errors = {}
    for name, old in receipt['copied_source_objects'].items():
        obj = bpy.data.objects[name]
        actual, _ = prior.probe.contact.evaluated(obj)
        expected = [obj.matrix_world @ p for p in source_evaluated[old]]
        assert len(actual) == len(expected), 'Evaluated topology changed: ' + name
        evaluated_surface_errors[name] = max((a-b).length for a, b in zip(actual, expected))
    for gear in receipt['gear']:
        if gear['bone'] != 'RightHand':
            continue
        old = next(g for g in json.loads((args.source.parent / 'fit.json').read_text())['gear']
                   if g['object'] == receipt['copied_source_objects'][gear['object']])
        ratios[gear['object']] = [a / b for a, b in zip(Matrix(gear['mount']).to_scale(), Matrix(old['mount']).to_scale())]
    report = dict(status='PROPOSED; author review and full actions remain open',
                  source_mesh_count=len(source_meshes), original_meshes_changed=changed,
                  copied_meshes_changed=changed_copies, lost_source_actions=lost_actions,
                  rig_action_unchanged=rig.animation_data.action.name == action,
                  half_frame_pose_and_mount_samples=151, actual_contact_phases=len(contacts), contacts=contacts,
                  max_rig_basis_error=max_pose, max_physical_mount_error=max_mount,
                  minimum_guard_plane_gap=min_guard, minimum_pommel_plane_gap=min_pommel,
                  maximum_metal_hand_crossings=max(max(c['metal_hand_crossings'].values()) for c in contacts),
                  maximum_shield_body_crossings=max(c['shield_body_crossings'] for c in contacts),
                  entire_sword_scale_ratios=ratios,
                  evaluated_surface_max_errors=evaluated_surface_errors,
                  minimum_outward_dot=min(c['orientation']['outward_dot'] for c in contacts),
                  minimum_character_forward_dot=min(c['orientation']['character_forward_dot'] for c in contacts),
                  maximum_front_to_handle_dot=max(c['orientation']['front_to_handle_dot'] for c in contacts),
                  limits=['Ready idle only, not complete attacks.', 'No fresh cloth bake or alternate shield fits.',
                          'Grasp skin/leather compression and strap fit need visual review.'])
    passed = (not changed and not changed_copies and not lost_actions and report['rig_action_unchanged']
              and max_pose < 1e-7 and max_mount < 1e-4 and min_guard > .006 and min_pommel > .006
              and report['maximum_metal_hand_crossings'] == 0 and report['maximum_shield_body_crossings'] == 0
              and report['minimum_outward_dot'] > .2 and report['minimum_character_forward_dot'] > .5
              and report['maximum_front_to_handle_dot'] < -.05
              and max(evaluated_surface_errors.values()) < 1e-4
              and all(abs(v - receipt['entire_sword_factor']) < 1e-5 for values in ratios.values() for v in values))
    report['bounded_equipment_gate'] = 'PASS' if passed else 'FAIL'
    (args.root / 'audit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'contacts'}), flush=True)
    assert passed, 'Preserve failed candidate and inspect the actual offending surface'


if __name__ == '__main__':
    main()
