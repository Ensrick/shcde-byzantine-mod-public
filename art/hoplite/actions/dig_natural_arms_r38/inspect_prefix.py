"""Read-only R38 connected prefix: original native guard and complete contacts.

No builder/IK/reset, source-first posture equality, surface sweep, loop or save.
Initialize immutable p14 before opening the new author-requested high-hip pose.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Matrix

H = Path(__file__).resolve().parent
REPO = H.parents[3]
BASE = H.parent / 'dig_complete_r36_motion/inspect_saved_motion.py'
BASE_SHA = '6ae58f4e93bdb55e57c8b356be235a7eca28edfc8af9a4c6bdf508553e0e8eb7'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(path):
    return {'path': path.resolve().relative_to(REPO).as_posix(),
            'sha256': sha(path), 'bytes': path.stat().st_size}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--candidate-sha256', required=True)
    parser.add_argument('--recipe', type=Path, required=True)
    parser.add_argument('--recipe-sha256', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    candidate, recipe_path, output = args.candidate.resolve(), args.recipe.resolve(), args.out.resolve()
    if output.exists() or not output.is_relative_to(H / 'out'):
        raise ValueError('Fresh owned R38 output required')
    if sha(BASE) != BASE_SHA or sha(candidate) != args.candidate_sha256 or sha(recipe_path) != args.recipe_sha256:
        raise ValueError('Exact source inspector/candidate/recipe pin mismatch')
    recipe = json.loads(recipe_path.read_bytes())
    if recipe['motion_scope'] != 'prefix':
        raise ValueError('This narrow inspector checks prefixes only')
    spec = importlib.util.spec_from_file_location('_r38_frozen_readonly_measurement_helpers', BASE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    paths = [BASE, m.g.SOURCE, m.g.KEY, m._both_guard_path,
             m.R34 / 'reference/guard_upper_body.py', m.R34 / 'reference/inspect_initial.py',
             m.A / 'dig_arm_push_r26/arm_solver.py', m.A / 'dig_arm_push_r26/validate_cycle.py',
             m.A / 'dig_arm_push_r26/contact_path.py', m.A / 'dig_pose_r31/reference/inspect_static_pair.py',
             m.A / 'dig_initial_pose_r33/reference/inspect_initial_pose.py',
             m.A / 'dig_initial_pose_r33/reference/initial_workspace_audit.py',
             m.A / 'dig_thrust_r30/reference/inspect_motion.py', candidate, recipe_path, Path(__file__)]
    before = {p.resolve(): sha(p) for p in paths}
    key = json.loads(m.g.KEY.read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(m.g.SOURCE))
    rig = bpy.data.objects[m.g.RIG_NAME]
    guard = m.BothBindHingeGuard(rig, key)
    source_assets = m.c.capture_assets()
    source_bindings = m.inspection.deformation_bindings()
    W, pb = rig.matrix_world.copy(), rig.pose.bones
    source_tool = bpy.data.objects[m.TOOL].matrix_world.copy()
    source_G = {s: source_tool.inverted() @ (W @ pb['hand_' + s].matrix) for s in 'lr'}
    source_mount = (W @ pb['spine_02'].matrix).inverted() @ bpy.data.objects[m.SHIELD].matrix_world
    source_feet = {s: (W @ pb['foot_' + s].matrix).copy() for s in 'lr'}
    source_knees, source_lengths = {}, {}
    for s in 'lr':
        hip, knee, ankle = [(W @ pb[n + '_' + s].matrix).translation for n in ('thigh', 'calf', 'foot')]
        source_knees[s] = (knee - hip).cross(ankle - knee).normalized()
        source_lengths[s] = [(knee - hip).length, (ankle - knee).length]
    source_pelvis = (W @ pb['pelvis'].matrix).translation.copy()
    source_tool_gram = source_tool.to_3x3().transposed() @ source_tool.to_3x3()
    source_tool_det = source_tool.to_3x3().determinant()
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    rig, scene = bpy.data.objects[m.g.RIG_NAME], bpy.context.scene
    failure_frames, first_failures, maxima = defaultdict(set), {}, {}

    def fail(name, frame, detail):
        if name not in first_failures:
            print('R38_INDEPENDENT_FIRST_REFUSAL', json.dumps({'check': name, 'frame': frame, 'detail': detail}), flush=True)
        failure_frames[name].add(frame)
        first_failures.setdefault(name, {'frame': frame, 'detail': detail})

    def maximum(name, value, frame):
        if not math.isfinite(value):
            fail('Nonfinite ' + name, frame, value)
        if name not in maxima or value > maxima[name]['value']:
            maxima[name] = {'value': value, 'frame': frame}

    candidate_assets = m.c.capture_assets()
    if candidate_assets != source_assets:
        fail('Original asset/weight/UV/rest fingerprint differs', None,
             {'changed_meshes': [n for n, r in source_assets['meshes'].items() if candidate_assets['meshes'].get(n) != r],
              'rest_equal': candidate_assets['rest'] == source_assets['rest']})
    bindings = m.inspection.compare_bindings(source_bindings)
    if not bindings['passed']:
        fail('Original deformation bindings differ', None, bindings)
    fps = scene.render.fps / scene.render.fps_base
    expected_end = round(recipe['duration'] * recipe['fps']) + 1
    complete_prefix = scene.frame_start == 1 and scene.frame_end == expected_end and abs(fps - recipe['fps']) <= 1e-6
    if not complete_prefix:
        fail('Saved prefix timing differs from recipe', None, [scene.frame_start, scene.frame_end, fps, expected_end])
    if scene.get('hoplite_motion_recipe_sha256') != sha(recipe_path) or scene.get('hoplite_motion_scope') != 'prefix':
        fail('Saved prefix recipe binding differs', None, dict(scene.items()))
    rows, previous, first_mount = [], None, None
    tracked = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head',
               'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r',
               'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r')
    for j in range(2 * (scene.frame_end - scene.frame_start) + 1):
        frame = scene.frame_start + j * .5
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        W, pb = rig.matrix_world.copy(), rig.pose.bones
        audit = guard.audit(rig)
        for f in audit['failures']:
            fail('Native guard/' + f.get('side', '') + '/' + f['check'], frame, f)
        tool = bpy.data.objects[m.TOOL].matrix_world.copy()
        gram = tool.to_3x3().transposed() @ tool.to_3x3()
        gram_error = max(abs(gram[r][c] - source_tool_gram[r][c]) for r in range(3) for c in range(3))
        maximum('rigid_tool_gram_error', gram_error, frame)
        if gram_error > 2e-5 or tool.to_3x3().determinant() * source_tool_det <= 0:
            fail('Shovel stretch/shear/reflection', frame, gram_error)
        grips = {}
        feet, knees = {}, {}
        torso = Matrix(audit['moving_torso_frame_columns_left_back_up'])
        arms = {}
        for s in 'lr':
            G = tool.inverted() @ (W @ pb['hand_' + s].matrix)
            grips[s] = m.c.matrix_error(G, source_G[s])
            maximum('original_p14_complete_' + s + '_grasp_matrix_error', grips[s][2], frame)
            if grips[s][2] > 2e-5:
                fail('Original p14 complete tool-relative grip differs ' + s, frame, grips[s])
            feet[s] = m.c.matrix_error(W @ pb['foot_' + s].matrix, source_feet[s])
            maximum('original_' + s + '_foot_matrix_error', feet[s][2], frame)
            if feet[s][2] > 2e-5:
                fail('Original planted foot differs ' + s, frame, feet[s])
            hip, knee, ankle = [(W @ pb[n + '_' + s].matrix).translation for n in ('thigh', 'calf', 'foot')]
            cross = (knee - hip).cross(ankle - knee)
            flex = math.degrees((knee - hip).angle(ankle - knee))
            align = source_knees[s].dot(cross.normalized()) if cross.length > 1e-8 else -1
            error = max(abs(v - e) for v, e in zip([(knee - hip).length, (ankle - knee).length], source_lengths[s]))
            knees[s] = {'flexion_deg': flex, 'source_signed_plane_alignment': align, 'length_error_m': error}
            if not 4 <= flex <= 135 or align <= 0 or error > 2e-5:
                fail('Source signed knee/leg length ' + s, frame, knees[s])
            arms[s] = m.compact_arm(audit['arms'][s])
            S, E, Wr = [(W @ pb[n + '_' + s].matrix).translation for n in ('upperarm', 'lowerarm', 'hand')]
            arms[s]['elbow_relative_shoulder_world_m'] = m.vec(E - S)
            arms[s]['wrist_relative_shoulder_world_m'] = m.vec(Wr - S)
            arms[s]['elbow_relative_shoulder_moving_torso_m'] = m.vec(torso.inverted() @ (E - S))
            arms[s]['wrist_relative_shoulder_moving_torso_m'] = m.vec(torso.inverted() @ (Wr - S))
        shield = bpy.data.objects[m.SHIELD].matrix_world.copy()
        mount = (W @ pb['spine_02'].matrix).inverted() @ shield
        if first_mount is None:
            first_mount = mount.copy()
        source_mount_error = m.c.matrix_error(mount, source_mount)
        invariance_error = m.c.matrix_error(mount, first_mount)
        maximum('original_p14_shield_mount_matrix_error', source_mount_error[2], frame)
        maximum('prefix_shield_mount_invariance_error', invariance_error[2], frame)
        if source_mount_error[2] > 2e-5:
            fail('Original shield spine02 mount differs', frame, source_mount_error)
        if invariance_error[2] > 2e-5:
            fail('Shield spine02 mount changes within prefix', frame, invariance_error)
        quats = {n: pb[n].matrix_basis.to_quaternion().copy() for n in tracked}
        if previous is not None:
            dt = .5 / fps
            for n in tracked:
                speed = m.qangle(previous[n], quats[n]) / dt
                maximum('native_rotation_speed_deg_s/' + n, speed, frame)
                if speed > 240.001:
                    fail('Native rotation continuity exceeds original review target/' + n, frame, speed)
        previous = quats
        blade = m.inspection.blade_surface()
        row = {'frame': frame, 't': (frame - 1) / fps, 'native_guard_passed': audit['passed'],
               'grasp_errors_vs_original_p14': grips, 'feet_errors': feet, 'knees': knees, 'arms': arms,
               'pelvis_world_m': m.vec((W @ pb['pelvis'].matrix).translation),
               'chest_world_m': m.vec((W @ pb['spine_03'].matrix).translation),
               'actual_blade_minimum_z_m': min(v.z for v in blade['verts']),
               'actual_blade_edge_world_m': blade['cutting_edge']['midpoint_world_m'],
               'actual_handle_top_world_m': m.vec(tool.translation),
               'source_shield_mount_error': source_mount_error, 'shield_mount_invariance_error': invariance_error,
               'shield_spine02_relative_matrix': [m.vec(r) for r in mount],
               'soil_visible': not bpy.data.objects[m.SOIL].hide_render}
        rows.append(row)
    first, last = rows[0], rows[-1]
    delta = lambda key: [last[key][i] - first[key][i] for i in range(3)]
    metrics = {'pelvis_world_delta_m': delta('pelvis_world_m'), 'chest_world_delta_m': delta('chest_world_m'),
               'source_pelvis_z_m': source_pelvis.z, 'prefix_pelvis_z_range_m': [min(r['pelvis_world_m'][2] for r in rows), max(r['pelvis_world_m'][2] for r in rows)],
               'actual_blade_edge_delta_m': delta('actual_blade_edge_world_m'),
               'actual_blade_minimum_z_start_end_m': [first['actual_blade_minimum_z_m'], last['actual_blade_minimum_z_m']],
               'arms': {}}
    for s in 'lr':
        a, b = first['arms'][s], last['arms'][s]
        fields = ('S_world_m', 'E_world_m', 'W_world_m', 'elbow_relative_shoulder_world_m',
                  'wrist_relative_shoulder_world_m', 'elbow_relative_shoulder_moving_torso_m', 'wrist_relative_shoulder_moving_torso_m')
        metrics['arms'][s] = {k + '_delta': [b[k][i] - a[k][i] for i in range(3)] for k in fields}
        metrics['arms'][s]['elbow_flexion_start_end_deg'] = [a['elbow_flexion_deg'], b['elbow_flexion_deg']]
    failures = [{'check': n, 'frames': sorted(f for f in frames if f is not None),
                 'frame_count': len(frames), 'first': first_failures[n]} for n, frames in failure_frames.items()]
    result = {'schema': 'hoplite_r38_original_source_native_prefix_inspection/1', 'motion_scope': 'prefix',
              'prefix_mechanical_passed': complete_prefix and not failures, 'complete_prefix_coverage': complete_prefix,
              'mechanical_passed': False, 'complete_motion_coverage': False, 'passed': False,
              'candidate': receipt(candidate), 'recipe': receipt(recipe_path), 'script': receipt(Path(__file__)),
              'inputs': [receipt(p) for p in paths], 'source_guard': guard.policy_receipt(),
              'source_assets_preserved': candidate_assets == source_assets, 'deformation_bindings': bindings,
              'native_full_half_sample_count': len(rows), 'saved_frame_range': [scene.frame_start, scene.frame_end],
              'source_p14_full_grasps': {s: [m.vec(r) for r in source_G[s]] for s in 'lr'},
              'original_p14_shield_spine02_mount': [m.vec(r) for r in source_mount],
              'maxima': maxima, 'failures': failures, 'prefix_metrics': metrics, 'native_samples': rows,
              'initial_basis_equality_requirement': 'Not applied: author requested high hips and a new waist hinge.',
              'explicit_unchecked_phases': ['lever', 'loaded_lift', 'toss', 'released_soil', 'recovery', 'loop'],
              'dynamic_equipment_surfaces_checked': False, 'author_approved': False, 'installed': False,
              'limitations': ['Original physical guard is a conservative task policy, not clinical certification.',
                              'No actual surface clearance, naturalness, force or complete-animation claim.']}
    if any(sha(p) != expected for p, expected in before.items()):
        raise ValueError('Inputs changed during read-only prefix inspection')
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print('R38_INDEPENDENT_PREFIX_DONE', json.dumps({'out': receipt(output), 'prefix_passed': result['prefix_mechanical_passed'],
                                                   'sample_count': len(rows), 'failure_classes': [f['check'] for f in failures]}), flush=True)


if __name__ == '__main__':
    main()
