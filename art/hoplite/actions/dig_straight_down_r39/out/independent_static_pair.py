"""Read-only R39 source-body/locked-grip static pair validation.

Only the supplied saved START and END are inspected. No fitting, interpolation,
driver resets, source recalibration or scene save occurs in this process.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parents[1]
A = H.parent
REPO = A.parents[2]
CHECKER = A / 'dig_natural_arms_r38/inspect_motion_stow_reference.py'
spec = importlib.util.spec_from_file_location('_r39_frozen_surface_helpers', CHECKER)
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
c, g, inspection = helpers.c, helpers.g, helpers.inspection
RIG = g.RIG_NAME
TOOL, SHIELD = helpers.TOOL, helpers.SHIELD
SEED = A / 'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
SEED_SHA = 'a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b'
KINDS = ('crossing', 'coplanar_overlap', 'touching', 'degenerate')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receipt(path):
    return {'path': path.resolve().relative_to(REPO).as_posix(), 'sha256': sha(path),
            'bytes': path.stat().st_size}


def matrix(m):
    return [[float(v) for v in row] for row in m]


def vector(v):
    return [float(x) for x in v]


def max_element(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def material_bindings():
    return {o.name: [m.name if m else None for m in o.data.materials]
            for o in bpy.data.objects if o.type == 'MESH'}


def actual_fist_surface(rig, tool, side, station):
    """Actual saved mesh observations, not a fabricated solid hand/shaft contact gate."""
    obj = bpy.data.objects['Male_Peasant_Arms']
    names = {n for n in rig.pose.bones.keys() if n.endswith('_' + side) and
             (n == 'hand_' + side or n.startswith(('thumb_', 'index_', 'middle_', 'ring_', 'pinky_')))}
    indices = {group.index for group in obj.vertex_groups if group.name in names}
    selected = [v.index for v in obj.data.vertices if sum(group.weight for group in v.groups if group.group in indices) > .8]
    if not selected:
        raise ValueError('Nonempty actual hand/finger mesh selection required: ' + side)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        inverse = tool.inverted()
        points = [inverse @ evaluated.matrix_world @ mesh.vertices[i].co for i in selected]
    finally:
        evaluated.to_mesh_clear()
    radii = [math.hypot(p.x, p.y) for p in points]
    return {'object': obj.name, 'selected_hand_finger_vertices': len(points),
            'required_native_groups': sorted(names), 'weight_threshold_exclusive': .8,
            'actual_tool_local_shaft_z_range_m': [min(p.z for p in points), max(p.z for p in points)],
            'declared_hand_station_z_m': station,
            'actual_tool_axis_radial_distance_range_m': [min(radii), max(radii)],
            'scope': 'Actual evaluated hand/finger surface location relative to shaft axis. No watertight fist/shaft occupancy or all-digit penetration certificate; closed original finger basis and mesh topology are checked separately, and images establish visible grip preference.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--start', required=True, type=Path)
    parser.add_argument('--start-sha256', required=True)
    parser.add_argument('--end', required=True, type=Path)
    parser.add_argument('--end-sha256', required=True)
    parser.add_argument('--tool-delta-m', nargs=3, type=float)
    parser.add_argument('--target-receipt', type=Path)
    parser.add_argument('--target-receipt-sha256')
    parser.add_argument('--left-axial-delta-m', default=0.0, type=float)
    parser.add_argument('--left-tool-z-turn-deg', default=0.0, type=float)
    parser.add_argument('--grip-reference', choices=('literal-p14', 'corrected-both'), required=True)
    parser.add_argument('--body-reference', choices=('literal-p14', 'corrected-both'), required=True)
    parser.add_argument('--tool-reference', choices=('literal-p14', 'corrected-both'), required=True)
    parser.add_argument('--source-frame', default=16, type=int)
    parser.add_argument('--candidate-frame', default=1, type=int)
    parser.add_argument('--clavicles-may-move', action='store_true')
    parser.add_argument('--shield-stow-reference', type=Path)
    parser.add_argument('--shield-stow-sha256')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.out.exists() or bool(args.target_receipt) == bool(args.tool_delta_m):
        raise ValueError('Fresh output and exactly one declared target receipt or endpoint vector are required.')
    if args.tool_delta_m and (args.tool_delta_m[2] >= 0 or not all(math.isfinite(v) for v in args.tool_delta_m)):
        raise ValueError('Finite explicitly declared downward endpoint vector required.')
    if not math.isfinite(args.left_axial_delta_m) or args.left_axial_delta_m > 0:
        raise ValueError('Declared LH slide must be finite and toward the handle along local shaft −Z.')
    if args.left_axial_delta_m and not args.target_receipt:
        raise ValueError('A station change requires its exact pinned target receipt.')
    if not math.isfinite(args.left_tool_z_turn_deg) or (args.left_tool_z_turn_deg and not args.target_receipt):
        raise ValueError('A LH whole-grasp tool-local orbit requires a finite explicitly pinned proposal.')
    if args.source_frame != 16:
        raise ValueError('This scoped review pins literal original p14 frame16 body and tool.')
    sources = [g.SOURCE, g.KEY, SEED, CHECKER, Path(__file__), helpers._both_guard_path,
               A / 'dig_reset_r34/reference/guard_upper_body.py',
               A / 'dig_reset_r34/reference/inspect_initial.py',
               A / 'dig_arm_push_r26/validate_cycle.py', A / 'dig_arm_push_r26/arm_solver.py']
    if sha(g.SOURCE) != helpers.ORIGINAL_SOURCE_SHA or sha(g.KEY) != helpers.ORIGINAL_KEY_SHA:
        raise ValueError('Literal p14 source/key changed.')
    if sha(SEED) != SEED_SHA or sha(helpers._both_guard_path) != helpers.BOTH_GUARD_SHA:
        raise ValueError('Corrected seed or original BOTH-bind guard changed.')
    for path, expected in ((args.start, args.start_sha256), (args.end, args.end_sha256)):
        if sha(path) != expected:
            raise ValueError('Saved candidate pin mismatch: ' + str(path))
    frozen = {p.resolve(): sha(p) for p in sources + [args.start, args.end]}
    target_doc = None
    if args.target_receipt:
        if not args.target_receipt_sha256 or sha(args.target_receipt) != args.target_receipt_sha256:
            raise ValueError('Exact target declaration pin required.')
        target_doc = json.loads(args.target_receipt.read_bytes())
        frozen[args.target_receipt.resolve()] = args.target_receipt_sha256

    # Initialize strictly on the immutable original, before loading either fitted pose.
    bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
    scene = bpy.context.scene
    scene.frame_set(args.source_frame)
    bpy.context.view_layer.update()
    rig = bpy.data.objects[RIG]
    guard = helpers.BothBindHingeGuard(rig, json.loads(g.KEY.read_bytes()))
    policy = guard.policy_receipt()
    if policy['policy_sha256'] != helpers.ORIGINAL_POLICY_SHA:
        raise ValueError('Original anatomical task policy changed.')
    original_audit = guard.audit(rig)
    source_basis = {p.name: p.matrix_basis.copy() for p in rig.pose.bones}
    source_world = rig.matrix_world.copy()
    source_tool = bpy.data.objects[TOOL].matrix_world.copy()
    source_assets = c.capture_assets()
    source_bindings = inspection.deformation_bindings()
    source_material_bindings = material_bindings()
    original_hand_axes = {s: tuple(v.copy() for v in g.hand_axes(rig, s)) for s in 'lr'}
    source_feet = {s: (source_world @ rig.pose.bones['foot_' + s].matrix).copy() for s in 'lr'}
    original_pelvis = (source_world @ rig.pose.bones['pelvis'].matrix).translation.copy()
    original_chest = (source_world @ rig.pose.bones['spine_03'].matrix).translation.copy()
    literal_G = {s: source_tool.inverted() @ (source_world @ rig.pose.bones['hand_' + s].matrix) for s in 'lr'}
    source_spine = source_world @ rig.pose.bones['spine_02'].matrix
    original_mount = source_spine.inverted() @ bpy.data.objects[SHIELD].matrix_world
    declared_mount = original_mount.copy()
    stow_receipt = None
    stow_validation = None
    if args.shield_stow_reference:
        if not args.shield_stow_sha256 or sha(args.shield_stow_reference) != args.shield_stow_sha256:
            raise ValueError('Explicit shield-stow pin required.')
        doc = json.loads(args.shield_stow_reference.read_bytes())
        declared_mount, stow_validation = helpers.validate_stow_mount(doc, original_mount, source_spine)
        stow_receipt = receipt(args.shield_stow_reference)
        frozen[args.shield_stow_reference.resolve()] = args.shield_stow_sha256
    source_skin = {s: helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'], rig, s, distal=True),
                                   c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)) for s in 'lr'}
    source_geometry = helpers.geometry(rig, source_skin)
    source_full_arm_coat_faces = {}
    coat = c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
    for s in 'lr':
        arm = c.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + s.upper()], rig, s, distal=False)
        source_full_arm_coat_faces[s] = helpers.crossed(arm, coat)

    bpy.ops.wm.open_mainfile(filepath=str(SEED))
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    rig = bpy.data.objects[RIG]
    tool = bpy.data.objects[TOOL].matrix_world.copy()
    seed_basis = {p.name: p.matrix_basis.copy() for p in rig.pose.bones}
    seed_world = rig.matrix_world.copy()
    reference_basis = source_basis if args.body_reference == 'literal-p14' else seed_basis
    reference_world = source_world if args.body_reference == 'literal-p14' else seed_world
    reference_tool = source_tool if args.tool_reference == 'literal-p14' else tool.copy()
    corrected_seed_G = {s: tool.inverted() @ (rig.matrix_world @ rig.pose.bones['hand_' + s].matrix) for s in 'lr'}
    locked_G = literal_G if args.grip_reference == 'literal-p14' else corrected_seed_G
    seed_asset_unchanged = source_assets == c.capture_assets()
    if not seed_asset_unchanged:
        raise ValueError('Locked grip seed must preserve literal original source assets.')
    seed_skin = {s: helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'], rig, s, distal=True),
                                  c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)) for s in 'lr'}

    end_G = {s: locked_G[s].copy() for s in 'lr'}
    end_G['l'] = Matrix.Rotation(math.radians(args.left_tool_z_turn_deg), 4, 'Z') @ end_G['l']
    end_G['l'].translation.z += args.left_axial_delta_m
    declared_target_tool = reference_tool.copy()
    target_validation = None
    if target_doc is None:
        declared_target_tool.translation += Vector(args.tool_delta_m)
    else:
        for field, value in (('body_reference', args.body_reference), ('tool_reference', args.tool_reference), ('grip_reference', args.grip_reference)):
            if target_doc.get(field) != value:
                raise ValueError('Target receipt reference contradicts declared ' + field)
        if max_element(Matrix(target_doc['tool_initial_matrix']), reference_tool) > 2e-5:
            raise ValueError('Target initial matrix does not match the immutable declared tool reference.')
        for s in 'lr':
            if max_element(Matrix(target_doc['full_G'][s]), locked_G[s]) > 2e-5:
                raise ValueError('Target start G contradicts the declared source: ' + s)
            if max_element(Matrix(target_doc['declared_end_G'][s]), end_G[s]) > 2e-5:
                raise ValueError('Declared end G is not solely the explicit LH axial station change: ' + s)
        slide = target_doc.get('declared_LH_slide')
        orbit = target_doc.get('proposed_LH_difference')
        if args.left_tool_z_turn_deg:
            if target_doc.get('grip_proposal_status') != 'UNAPPROVED_PROPOSED_LEFT_GRIP_RESTORATION' or orbit is None:
                raise ValueError('Whole-grasp orbit is an unapproved proposal, not a protected fixed grip.')
            if abs(orbit['seed_local_shaft_orbit_deg'] - args.left_tool_z_turn_deg) > 1e-8 or abs(orbit['seed_station_delta_m'] - args.left_axial_delta_m) > 1e-8:
                raise ValueError('Pinned source-relative LH orbit/station proposal mismatch.')
            if slide is not None:
                raise ValueError('Contradictory slide-only and orientation-change declarations.')
        elif slide is None or abs(slide['source_local_shaft_delta_m'] - args.left_axial_delta_m) > 1e-8 or not slide['complete_orientation_and_radial_XY_unchanged'] or not slide['right_full_G_unchanged']:
            raise ValueError('Pinned LH slide declaration mismatch.')
        rotation = target_doc['declared_tool_rotation']
        axis = reference_tool.col[2].xyz.normalized().cross(Vector((0, 0, 1))).normalized()
        if (axis - Vector(rotation['pitch_world_axis'])).length > 2e-5:
            raise ValueError('Declared pitch axis is not source-shaft cross world-up.')
        desired = (Matrix.Rotation(math.radians(rotation['world_yaw_deg']), 4, 'Z') @
                   Matrix.Rotation(math.radians(rotation['shallower_pitch_deg']), 4, axis) @ reference_tool)
        right_position = (reference_tool @ locked_G['r']).translation + Vector(rotation['RH_wrist_delta_m'])
        desired.translation = right_position - desired.to_3x3() @ end_G['r'].translation
        declared_target_tool = Matrix(target_doc['tool_target_matrix'])
        target_error = max_element(desired, declared_target_tool)
        if target_error > 2e-5:
            raise ValueError('Target tool matrix does not reconstruct from declared whole-tool rotations and source RH wrist endpoint.')
        target_validation = {'reference': receipt(args.target_receipt), 'independent_reconstruction_maximum_matrix_error': target_error,
                             'declared_whole_tool_rotation': rotation, 'declared_LH_slide': slide,
                             'unapproved_LH_orbit_proposal': orbit,
                             'source_full_LH_G_preserved': args.left_axial_delta_m == 0 and args.left_tool_z_turn_deg == 0,
                             'source_LH_orientation_and_radial_XY_preserved': args.left_tool_z_turn_deg == 0,
                             'source_full_RH_G_preserved': True}

    allowed = {part + s for s in 'lr' for part in ('upperarm_', 'lowerarm_', 'hand_')}
    if args.clavicles_may_move:
        allowed.update('clavicle_' + s for s in 'lr')
    rows = []
    for role, path in (('START', args.start), ('END', args.end)):
        bpy.ops.wm.open_mainfile(filepath=str(path))
        bpy.context.scene.frame_set(args.candidate_frame)
        bpy.context.view_layer.update()
        rig = bpy.data.objects[RIG]
        tool = bpy.data.objects[TOOL].matrix_world.copy()
        expected_tool = reference_tool.copy() if role == 'START' else declared_target_tool.copy()
        expected_G = locked_G if role == 'START' else end_G
        audit = guard.audit(rig)
        failures = []
        def require(check, passed, detail=None):
            if not passed:
                failures.append({'check': check, 'detail': detail})
        require('original_native_joint_caps', audit['passed'], audit['failures'])
        body_errors = {p.name: max_element(p.matrix_basis, reference_basis[p.name])
                       for p in rig.pose.bones if p.name not in allowed}
        require('declared_' + args.body_reference + '_nonarm_basis_frozen', max(body_errors.values()) <= 2e-5,
                {name: value for name, value in body_errors.items() if value > 2e-5})
        require('declared_reference_rig_world_frozen', max_element(rig.matrix_world, reference_world) <= 2e-5)
        require('declared_' + args.tool_reference + '_tool_pose_plus_fixed_world_vector', max_element(tool, expected_tool) <= 2e-5,
                c.matrix_error(tool, expected_tool))
        assets = c.capture_assets()
        require('original_mesh_rest_uv_weight_assets', assets == source_assets)
        bindings = inspection.compare_bindings(source_bindings)
        require('original_deformation_bindings', bindings['passed'])
        require('original_material_slot_bindings', material_bindings() == source_material_bindings)
        hand_errors = {}
        baseline_hand_errors = {}
        hand_roles = {}
        actual_G = {}
        feet = {}
        positions = {}
        for s in 'lr':
            actual_G[s] = tool.inverted() @ (rig.matrix_world @ rig.pose.bones['hand_' + s].matrix)
            hand_errors[s] = c.matrix_error(actual_G[s], expected_G[s])
            baseline_hand_errors[s] = c.matrix_error(actual_G[s], locked_G[s])
            grasp_check = ('unapproved_declared_complete_LH_G_orbit_proposal' if role == 'END' and s == 'l' and args.left_tool_z_turn_deg
                           else 'declared_complete_LH_G_after_axial_slide' if role == 'END' and s == 'l' and args.left_axial_delta_m
                           else 'fixed_complete_declared_' + args.grip_reference + '_G_' + s)
            require(grasp_check, hand_errors[s][2] <= 2e-5, hand_errors[s])
            hand_rotation = (rig.matrix_world @ rig.pose.bones['hand_' + s].matrix).to_3x3()
            finger, radial, palm = [(hand_rotation @ v).normalized() for v in original_hand_axes[s]]
            shaft = tool.col[2].xyz.normalized()
            hand_roles[s] = {'source_anatomical_finger_world': vector(finger), 'source_anatomical_radial_world': vector(radial),
                             'source_anatomical_palm_world': vector(palm), 'palm_world_z_DIAGNOSTIC': palm.z,
                             'thumb_radial_dot_blade_axis': radial.dot(shaft),
                             'actual_G_literal_p14_orientation_max_error': max(abs(actual_G[s][i][j] - literal_G[s][i][j]) for i in range(3) for j in range(3)),
                             'actual_G_literal_p14_radial_XY_max_error': max(abs(actual_G[s][i][3] - literal_G[s][i][3]) for i in range(2)),
                             'actual_G_literal_p14_shaft_station_delta_m': actual_G[s].translation.z - literal_G[s].translation.z,
                             'scope': 'Original rest finger/radial/palm axes transported by actual saved hand, with all actual original finger bases protected. World palm signs are diagnostic; actual shaft/fist surface and visual human grip preference are separate.'}
            hand_roles[s]['actual_evaluated_fist_surface'] = actual_fist_surface(rig, tool, s, expected_G[s].translation.z)
            feet[s] = c.matrix_error(rig.matrix_world @ rig.pose.bones['foot_' + s].matrix, source_feet[s])
            require('original_planted_foot_' + s, feet[s][2] <= 2e-5, feet[s])
            positions[s] = {part: vector((rig.matrix_world @ rig.pose.bones[bone + s].matrix).translation)
                            for part, bone in (('shoulder', 'upperarm_'), ('elbow', 'lowerarm_'), ('wrist', 'hand_'))}
        shield_mount = (rig.matrix_world @ rig.pose.bones['spine_02'].matrix).inverted() @ bpy.data.objects[SHIELD].matrix_world
        shield_error = c.matrix_error(shield_mount, declared_mount)
        require('declared_shield_spine02_mount', shield_error[2] <= 2e-5, shield_error)
        geometry = helpers.geometry(rig, source_skin, seed_skin)
        geometry_failures = []
        for kind in KINDS:
            if geometry['shield_cuirass']['narrow_phase'][kind]:
                geometry_failures.append({'check': 'actual_shield_cuirass_' + kind,
                                          'count': geometry['shield_cuirass']['narrow_phase'][kind]})
        for s in 'lr':
            if geometry[s]['new_skin_faces_vs_original']:
                geometry_failures.append({'check': 'actual_arm_mesh_cuirass_source_new_' + s,
                                          'triangle_identity_count': len(geometry[s]['new_skin_faces_vs_original'])})
            for kind in KINDS:
                if geometry[s]['full_arm_shield'][kind]:
                    geometry_failures.append({'check': 'actual_full_arm_sleeve_shield_' + s + '_' + kind,
                                              'count': geometry[s]['full_arm_shield'][kind]})
        fullcoat = {}
        coat = c.evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
        for s in 'lr':
            arm = c.evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + s.upper()], rig, s, distal=False)
            current = helpers.crossed(arm, coat)
            fullcoat[s] = {'narrow_phase': c.overlap_report(arm, coat)['narrow_phase'],
                           'crossing_face_count': len(current), 'original_source_crossing_face_count': len(source_full_arm_coat_faces[s]),
                           'source_new_crossing_faces': [list(f) for f in sorted(current - source_full_arm_coat_faces[s])],
                           'scope': 'FULL side-dominant arm/sleeve selection includes proximal intentional garment joins; source-new contacts are retained as geometry evidence, not proof of a joint violation.'}
        rows.append({'role': role, 'candidate': receipt(path), 'frame': args.candidate_frame,
                     'mechanical_passed': not failures, 'failures': failures, 'native_guard': audit,
                     'geometry_passed': not geometry_failures, 'geometry_failures': geometry_failures,
                     'body_nonarm_basis_max_error': max(body_errors.values()),
                     'literal_p14_nonarm_basis_deviation_DIAGNOSTIC': max(max_element(p.matrix_basis, source_basis[p.name]) for p in rig.pose.bones if p.name not in allowed),
                     'allowed_arm_basis_names': sorted(allowed), 'tool_matrix': matrix(tool),
                     'expected_declared_reference_tool_matrix_plus_vector': matrix(expected_tool),
                     'tool_matrix_error': c.matrix_error(tool, expected_tool), 'full_G_errors': hand_errors,
                     'full_G_primary_expected_matrices': {s: matrix(expected_G[s]) for s in 'lr'},
                     'unmodified_source_full_G_deviation_DIAGNOSTIC': baseline_hand_errors,
                     'hand_role_measurements': hand_roles,
                     'literal_p14_tool_matrix_deviation_DIAGNOSTIC': c.matrix_error(tool, source_tool),
                     'full_G_matrices': {s: matrix(actual_G[s]) for s in 'lr'}, 'original_foot_errors': feet,
                     'arm_world_positions_m': positions, 'pelvis_world_m': vector((rig.matrix_world @ rig.pose.bones['pelvis'].matrix).translation),
                     'chest_world_m': vector((rig.matrix_world @ rig.pose.bones['spine_03'].matrix).translation),
                     'literal_p14_pelvis_world_deviation_m_DIAGNOSTIC': vector((rig.matrix_world @ rig.pose.bones['pelvis'].matrix).translation - original_pelvis),
                     'literal_p14_chest_world_deviation_m_DIAGNOSTIC': vector((rig.matrix_world @ rig.pose.bones['spine_03'].matrix).translation - original_chest),
                     'declared_shield_mount_error': shield_error,
                     'original_p14_shield_mount_deviation_DIAGNOSTIC': c.matrix_error(shield_mount, original_mount),
                     'deformation_bindings_passed': bindings['passed'], 'original_assets_passed': assets == source_assets,
                     'actual_equipped_geometry': geometry, 'full_arm_cuirass_geometry': fullcoat,
                     'actual_blade_minimum_z_m': min((tool @ Vector(bpy.data.objects[TOOL].data.vertices[i].co)).z for i in range(32,44))})
    first, last = rows
    deltas = {}
    for s in 'lr':
        delta = {part: Vector(last['arm_world_positions_m'][s][part]) - Vector(first['arm_world_positions_m'][s][part])
                 for part in ('shoulder', 'elbow', 'wrist')}
        wrist_down = -delta['wrist'].z
        deltas[s] = {'world_delta_m': {part: vector(value) for part, value in delta.items()},
                     'shoulder_relative_elbow_delta_m': vector(delta['elbow'] - delta['shoulder']),
                     'shoulder_relative_wrist_delta_m': vector(delta['wrist'] - delta['shoulder']),
                     'arm_share_of_world_vertical_wrist_descent': -(delta['wrist'] - delta['shoulder']).z / wrist_down if wrist_down > 1e-7 else None,
                     'world_elbow_horizontal_motion_m': math.hypot(delta['elbow'].x, delta['elbow'].y),
                     'world_shoulder_horizontal_motion_m': math.hypot(delta['shoulder'].x, delta['shoulder'].y),
                     'elbow_flexion_start_end_deg': [row['native_guard']['arms'][s]['elbow_flexion_deg'] for row in rows]}
    for path, expected in frozen.items():
        if sha(path) != expected:
            raise ValueError('A frozen input changed during the read-only inspection: ' + str(path))
    result = {'schema': 'hoplite_r39_independent_saved_static_pair/1',
              'scope': 'Two saved static endpoints only; no intermediate poses, motion, recovery, loop, physics or author acceptance.',
              'mechanical_passed': all(r['mechanical_passed'] for r in rows), 'complete_motion_coverage': False,
              'geometry_passed': all(r['geometry_passed'] for r in rows),
              'passed': all(r['mechanical_passed'] and r['geometry_passed'] for r in rows),
              'source_guard': policy, 'literal_original_source_guard_audit': original_audit,
              'references': {'original_anatomical_calibration_assets_rest_fingers_feet': receipt(g.SOURCE), 'literal_p14_frame': args.source_frame,
                             'frozen_body': receipt(g.SOURCE if args.body_reference == 'literal-p14' else SEED),
                             'body_reference': args.body_reference,
                             'rigid_tool_start': receipt(g.SOURCE if args.tool_reference == 'literal-p14' else SEED),
                             'tool_reference': args.tool_reference,
                             'full_tool_relative_grips': receipt(g.SOURCE if args.grip_reference == 'literal-p14' else SEED),
                             'grip_reference': args.grip_reference,
                             'start_is_not_labeled_literal_p14_arm_identity': True},
              'locked_G_literal_p14_discrepancy': {s: c.matrix_error(locked_G[s], literal_G[s]) for s in 'lr'},
              'locked_G_corrected_both_seed_discrepancy_DIAGNOSTIC': {s: c.matrix_error(locked_G[s], corrected_seed_G[s]) for s in 'lr'},
              'declared_world_tool_delta_m': args.tool_delta_m,
              'declared_drop_m': -args.tool_delta_m[2] if args.tool_delta_m else None,
              'target_receipt_independent_validation': target_validation,
              'declared_LH_shaft_station_delta_m': args.left_axial_delta_m,
              'declared_LH_tool_local_orbit_deg': args.left_tool_z_turn_deg,
              'grip_proposal_status': target_doc.get('grip_proposal_status') if target_doc else None,
              'full_source_LH_G_preserved': all(r['unmodified_source_full_G_deviation_DIAGNOSTIC']['l'][2] <= 2e-5 for r in rows),
              'LH_orientation_and_radial_XY_preserved': all(max(
                  [abs(r['full_G_matrices']['l'][i][j] - locked_G['l'][i][j]) for i in range(3) for j in range(3)] +
                  [abs(r['full_G_matrices']['l'][i][3] - locked_G['l'][i][3]) for i in range(2)]) <= 2e-5 for r in rows),
              'full_RH_source_G_preserved': all(r['unmodified_source_full_G_deviation_DIAGNOSTIC']['r'][2] <= 2e-5 for r in rows),
              'allowed_arm_basis_names': sorted(allowed),
              'shield_stow_reference': stow_receipt, 'shield_stow_source_validation': stow_validation,
              'inputs': [receipt(p) for p in frozen], 'rows': rows, 'arm_start_to_end': deltas,
              'pelvis_start_to_end_m': vector(Vector(last['pelvis_world_m']) - Vector(first['pelvis_world_m'])),
              'chest_start_to_end_m': vector(Vector(last['chest_world_m']) - Vector(first['chest_world_m'])),
              'author_approved': False, 'installed': False, 'scene_modified_or_saved': False,
              'geometry_scope': 'Nonempty FULL side-dominant upper/lower arms, hand and padded sleeve against shield and cuirass at two endpoints; all triangle vertices require arm weights >0.8. Mixed torso boundaries and continuous clearance are excluded. Garment joins remain separate from anatomy.'}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print('INDEPENDENT_STATIC_PAIR', json.dumps({'mechanical_passed': result['mechanical_passed'],
          'geometry_passed': result['geometry_passed'],
          'failures': {r['role']: [f['check'] for f in r['failures']] for r in rows},
          'arm_start_to_end': deltas, 'receipt': receipt(args.out)}), flush=True)


if __name__ == '__main__':
    main()
