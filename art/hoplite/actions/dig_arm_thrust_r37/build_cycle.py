"""Isolated R37 fixed-grasp arm stroke; never saves the protected source."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
import traceback
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
sys.path.insert(0, str(H))
sys.path.insert(0, str(H / 'reference'))
from motion_controller import ToolCycle, smooth
from native_both_arm_solver import NativeBothArmSolver


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def vec(v):
    return [float(x) for x in v]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recipe-json', default=str(H / 'cycle.json'))
    parser.add_argument('--out-scene', default=str(H / 'out/hoplite_arm_thrust_r37_a.blend'))
    parser.add_argument('--out-report', default=str(H / 'out/build_a.json'))
    parser.add_argument('--diagnose', action='store_true')
    parser.add_argument('--waypoint-time', type=float)
    parser.add_argument('--checkpoint-times', default='')
    parser.add_argument('--stop-time', type=float, help='Explicit connected prefix diagnostic, not a complete loop')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    recipe_path = Path(args.recipe_json).resolve()
    recipe = json.loads(recipe_path.read_text(encoding='utf-8'))
    substeps = int(recipe.get('native_samples_per_frame', 1))
    if substeps not in (1, 2):
        raise ValueError('Native sampling must be60Hz or declared120Hz half keys')
    report_path = Path(args.out_report).resolve()
    scene_path = Path(args.out_scene).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_frames = {round(float(t) * recipe['fps']) + 1 for t in args.checkpoint_times.split(',') if t.strip()}
    if report_path.exists() or (not args.diagnose and scene_path.exists()):
        raise ValueError('Fresh report/scene paths required; existing evidence is immutable')
    seed_path = ROOT / recipe['seed_scene']
    if sha(seed_path) != recipe['seed_sha256']:
        raise ValueError('Reviewed R36 seed bytes differ')
    for field, name in (('native_helper_sha256', 'native_both_arm_solver.py'),
                        ('native_bind_guard_sha256', 'guard_both_bind_hinge.py'),
                        ('native_motion_helper_sha256', 'native_both_motion_solver.py'),
                        ('native_motion_interior_helper_sha256', 'native_both_motion_interior_solver.py')):
        if field in recipe and sha(H / 'reference' / name) != recipe[field]:
            raise ValueError('Declared source-native implementation bytes differ: ' + field)
    source_path = ROOT / 'art/hoplite/actions/dig_r20/out/key/p14.blend'
    key_path = ROOT / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
    K = json.loads(key_path.read_text())
    bpy.ops.wm.open_mainfile(filepath=str(source_path))
    source_rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    clearance_state = {}
    def native_forearm_clearance(side, S, E, wrist):
        if not clearance_state:
            return {'torso': 9.0, 'shield': 9.0}
        pts = [E.lerp(wrist, i / 32) for i in range(33)]
        def distance(tree, signed):
            values = []
            for point in pts:
                hit = tree.find_nearest(point)
                if hit:
                    co, normal, _, d = hit
                    values.append(-d if signed and (point - co).dot(normal) < 0 else d)
            return min(values, default=9.0)
        return {'torso': distance(clearance_state['torso'], True),
                'shield': distance(clearance_state['shield'], False)}
    solver_class = NativeBothArmSolver
    if recipe.get('native_motion_interior_helper_sha256'):
        solver_class = load_module('_r36_declared_native_interior_solver', H / 'reference/native_both_motion_interior_solver.py').NativeBothMotionInteriorSolver
    elif recipe.get('native_motion_helper_sha256'):
        solver_class = load_module('_r36_declared_native_motion_solver', H / 'reference/native_both_motion_solver.py').NativeBothMotionSolver
    solver = solver_class(source_rig, K,
        clearance=native_forearm_clearance if recipe.get('native_forearm_clearance_projection') else None,
        continuity={'dt': 1.0 / (recipe['fps'] * substeps)},
        minimum_clearance={'torso': 0.0, 'shield': recipe.get('minimum_forearm_shield_centreline_clearance_m', 0.0)},
        preferred_clearance={'torso': .035, 'shield': .05})
    original_feet = {s: (source_rig.matrix_world @ source_rig.pose.bones['foot_' + s].matrix).copy() for s in 'lr'}
    original_knees = {s: (source_rig.matrix_world @ source_rig.pose.bones['calf_' + s].matrix).translation.copy() for s in 'lr'}
    soil_rel = Matrix(K['shovel']).inverted() @ Matrix(K['soil'])
    # Import only after source-native calibration, then bind these native leg
    # functions to the reopened seed. Source fingers/rest are never recalibrated.
    sys.path.insert(0, str(H.parent / 'dig_arm_push_r26'))
    legs = load_module('_r36_native_leg_helpers', H.parent / 'dig_arm_push_r26/build_cycle.py')
    bpy.ops.wm.open_mainfile(filepath=str(seed_path))
    scene = bpy.context.scene
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    pb, W = rig.pose.bones, rig.matrix_world.copy()
    shovel, soil, shield = [bpy.data.objects[n] for n in ('B3_Shovel', 'B3_Soil_Lump', 'Byzantine_Left_Forearm_Shield')]
    seed_basis = {b.name: b.matrix_basis.copy() for b in pb}
    for b in pb:
        b.rotation_mode = 'QUATERNION'
    T0 = shovel.matrix_world.copy()
    G = {s: T0.inverted() @ W @ pb['hand_' + s].matrix for s in 'lr'}
    seed_elbows = {s: (W @ pb['lowerarm_' + s].matrix).translation.copy() for s in 'lr'}
    seed_shoulders = {s: (W @ pb['upperarm_' + s].matrix).translation.copy() for s in 'lr'}
    seed_wrists = {s: (T0 @ G[s]).translation.copy() for s in 'lr'}
    shield_mount = (W @ pb['spine_02'].matrix).inverted() @ shield.matrix_world
    shield.parent = None
    for obj in (rig, shovel, soil, shield):
        obj.animation_data_clear()
    legs.rig, legs.pb, legs.W = rig, pb, W
    legs.foot_M, legs.base_knee = original_feet, original_knees
    solver.bind(rig)
    previous = {s: solver.capture(s, T0 @ G[s], seed_elbows[s], t=0.0) for s in 'lr'}
    if args.waypoint_time is not None:
        if not args.diagnose:
            raise ValueError('A static waypoint may only be diagnosed, never saved as motion')
        solver.reset_motion()
    keyed_quaternions = {}
    torso = (W @ pb['spine_03'].matrix).to_3x3().normalized()
    seed_torso_rotation = torso.copy()
    anatomical = (torso @ (solver.guard._source_world.to_3x3().normalized() @ solver.guard._torso_rest).inverted()
                  @ (solver.guard._source_world.to_3x3().normalized() @ solver.guard._anatomical_rest))
    relief_axis_seed = (anatomical @ Vector((0, 0, -1))).cross(seed_elbows['r'] - seed_shoulders['r']).normalized()
    vertices = [v.co.copy() for v in shovel.data.vertices if v.index >= 32]
    controller = ToolCycle(T0, G, vertices, recipe)
    soil_vertices = [v.co.copy() for v in soil.data.vertices]
    soil.hide_render = True
    head0 = W @ pb['Head'].matrix
    gaze = head0.to_3x3().inverted() @ (T0 @ Vector((0, 0, 1.18)) - head0 @ Vector((0, .09, 0))).normalized()
    report = {'schema': 'hoplite_r37_arm_thrust_native_build/1', 'status': 'IN_DEVELOPMENT',
              'seed': {'path': recipe['seed_scene'], 'sha256': sha(seed_path)},
              'source_sha256': sha(source_path), 'recipe_sha256': sha(recipe_path),
              'helper_sha256': sha(H / 'reference/native_both_arm_solver.py'),
              'bind_guard_sha256': sha(H / 'reference/guard_both_bind_hinge.py'),
              'motion_helper_sha256': (sha(H / 'reference/native_both_motion_solver.py')
                                       if recipe.get('native_motion_helper_sha256') else None),
              'motion_interior_helper_sha256': (sha(H / 'reference/native_both_motion_interior_solver.py')
                                                if recipe.get('native_motion_interior_helper_sha256') else None),
              'source_guard_receipt': solver.guard.policy_receipt(),
              'duration': recipe['duration'], 'fps': recipe['fps'],
              'native_sampling_hz': recipe['fps'] * substeps,
              'fixed_full_seed_grasps': {s: [vec(row) for row in G[s]] for s in 'lr'},
              'source_geometry_red': 'R36 legacy selectors identify nine added LH donor-arm clothing/cuirass faces, 148 combined coat crossings; not accepted as collision-free. Historical face IDs retained.',
              'phases': recipe['phase_times'], 'axial_shove_m': controller.axial_shove_m,
              'rows': [], 'failures': [], 'scene_saved': False}
    fps = recipe['fps']
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1, round(recipe['duration'] * fps) + 1
    scene['hoplite_motion_status'] = 'IN_DEVELOPMENT_AUTHOR_PENDING'
    scene['hoplite_cycle_sha256'] = sha(recipe_path)
    scene['hoplite_seed_sha256'] = sha(seed_path)
    release = recipe['soil_release_time']
    Tr = controller.sample(release)[0] @ soil_rel
    h = 1 / fps
    velocity = ((controller.sample(release + h / 2)[0] @ soil_rel).translation -
                (controller.sample(release - h / 2)[0] @ soil_rel).translation) / h
    floor = -min((Tr.to_3x3() @ v).z for v in soil_vertices)
    height = max(0.0, Tr.translation.z - floor)
    flight = (velocity.z + math.sqrt(velocity.z ** 2 + 19.62 * height)) / 9.81
    report['soil_release'] = {'time': release, 'velocity_m_s': vec(velocity), 'impact_time': release + flight}
    try:
        end_time = recipe['duration'] if args.stop_time is None else min(recipe['duration'], args.stop_time)
        frames = ([args.waypoint_time * fps + 1] if args.waypoint_time is not None
                  else [1 + i / substeps for i in range(round(end_time * fps * substeps) + 1)])
        for frame in frames:
            t = args.waypoint_time if args.waypoint_time is not None else (frame - 1) / fps
            scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
            for n, M in seed_basis.items():
                pb[n].matrix_basis = M
            bpy.context.view_layer.update()
            T, targets, row = controller.targets(t)
            body = row['body']
            pelvis = W @ pb['pelvis'].matrix
            front = (W @ pb['spine_03'].matrix).to_3x3().col[2]
            front.z = 0
            front.normalize()
            shift = Vector(recipe.get('body_horizontal_shift_m', [0, 0, 0]))
            gain = body.get('horizontal_gain', body['drop'] / max(recipe['maximum_small_body_drop_m'], 1e-12))
            pelvis.translation += (front * body['forward'] + Vector((0, 0, -body['drop'])) + shift * gain
                                   + Vector(body.get('loaded_follow_world_m', [0, 0, 0])))
            if recipe.get('coherent_body_toss_follow'):
                yaw = Matrix.Rotation(math.radians(body['yaw_deg']), 3, 'Z')
                pelvis.translation = (controller.pivot_lift + yaw @ (pelvis.translation - controller.pivot_lift)
                    + Vector(recipe['side_toss_pivot_world_m']) * body['coherent_toss_gain'])
            pb['pelvis'].matrix = W.inverted() @ pelvis
            bpy.context.view_layer.update()
            if abs(body.get('spine_bank_deg', 0)) > 1e-10:
                bank_axis = Vector(recipe['spine_bank_axis_world']).normalized()
                for name, fraction in recipe['spine_bank_distribution']:
                    legs.world_rot(name, bank_axis, body['spine_bank_deg'] * fraction)
            if abs(body['yaw_deg']) > 1e-10:
                legs.world_rot('pelvis', Vector((0, 0, 1)), body['yaw_deg'])
            if recipe.get('chest_elevation_relief_deg', 0):
                relief_axis = Vector((0, 0, 1)) if recipe.get('chest_relief_world_yaw') else relief_axis_seed
                relief = recipe['chest_elevation_relief_deg'] * smooth(min(1.0, gain * 3))
                if relief > 1e-10:
                    legs.world_rot('spine_03', relief_axis, relief)
                row['measured_chest_relief_axis_world'] = vec(relief_axis)
                row['chest_relief_deg'] = relief
            if recipe.get('left_clavicle_reach_deg', 0):
                C = (W @ pb['clavicle_l'].matrix).translation
                S = (W @ pb['upperarm_l'].matrix).translation
                axis = (S - C).cross(targets['l'].translation - C).normalized()
                legs.world_rot('clavicle_l', axis, recipe['left_clavicle_reach_deg'] * gain)
                # Project only this native clavicle control into its ORIGINAL
                # source-relative 8-degree sphere; no translation or cap change.
                source_q = solver.guard._clav_source_q['l']
                q = pb['clavicle_l'].rotation_quaternion.copy()
                q.make_compatible(source_q)
                dq = source_q.rotation_difference(q)
                excursion = math.degrees(dq.angle)
                if excursion > 7.995:
                    pb['clavicle_l'].rotation_quaternion = source_q.slerp(q, 7.995 / excursion)
                    bpy.context.view_layer.update()
            if recipe.get('right_clavicle_source_return', 0):
                seed_q = seed_basis['clavicle_r'].to_quaternion()
                source_q = solver.guard._clav_source_q['r']
                source_q.make_compatible(seed_q)
                pb['clavicle_r'].rotation_quaternion = seed_q.slerp(source_q, recipe['right_clavicle_source_return'] * gain)
                bpy.context.view_layer.update()
            knees = {s: legs.plant_leg(s) for s in 'lr'} if 0 < t < recipe['duration'] else {}
            shield.matrix_world = W @ pb['spine_02'].matrix @ shield_mount
            shovel.matrix_world = T
            if recipe.get('native_forearm_clearance_projection'):
                clearance_state['torso'] = legs.torso_envelope()
                clearance_state['shield'] = legs.tree(shield.name)
                if frame == 1:
                    row['seed_forearm_clearance_m'] = {s: native_forearm_clearance(s, seed_shoulders[s], seed_elbows[s], seed_wrists[s]) for s in 'lr'}
                    required = recipe.get('minimum_forearm_shield_centreline_clearance_m', 0.0)
                    if any(d['shield'] < required for d in row['seed_forearm_clearance_m'].values()):
                        raise ValueError('Initial source centreline shield margin refuses declared projection: ' + repr(row['seed_forearm_clearance_m']))
            anchor_gain = smooth((t - recipe['phase_times']['toss']) /
                                 (recipe['duration'] - recipe['phase_times']['toss']))
            if recipe.get('terminal_seed_anchor_weight'):
                # Declared recovery objective, never a calibration or hard-cap
                # change. Both source elbow directions converge continuously.
                solver.guide_weight = 1 + (recipe['terminal_seed_anchor_weight'] - 1) * anchor_gain ** 2
                solver.preferred_clearance = {'torso': .035 * (1 - anchor_gain),
                                               'shield': .05 * (1 - anchor_gain)}
                row['recovery_soft_objective'] = {'seed_anchor_gain': anchor_gain,
                    'guide_weight': solver.guide_weight, 'preferred_clearance_m': solver.preferred_clearance.copy(),
                    'minimum_clearance_m': {'torso': 0.0, 'shield': recipe.get('minimum_forearm_shield_centreline_clearance_m', 0.0)}}
            arm_rows = {}
            if frame == 1:
                arm_rows = previous.copy()
            else:
                for s in 'lr':
                    S = (W @ pb['upperarm_' + s].matrix).translation
                    dw, ds = targets[s].translation - seed_wrists[s], S - seed_shoulders[s]
                    guide = seed_elbows[s] + dw * .70 + ds * .30
                    if s == 'l' and recipe.get('left_preparation_guide_world_delta_m'):
                        # Declared soft route anticipation, not a grasp, pole
                        # reset, clearance exception or physical-policy change.
                        prep = (smooth(t / recipe['left_preparation_guide_peak_s'])
                                * (1 - smooth((t - recipe['phase_times']['ready']) /
                                    (recipe['phase_times']['shove'] - recipe['phase_times']['ready']))))
                        guide += Vector(recipe['left_preparation_guide_world_delta_m']) * prep
                        base_weight = (1 + (recipe['terminal_seed_anchor_weight'] - 1) * anchor_gain ** 2
                                       if recipe.get('terminal_seed_anchor_weight') else 1.0)
                        solver.guide_weight = base_weight + (recipe['left_preparation_guide_weight'] - 1) * prep
                        row['left_preparation_soft_guide'] = {'gain': prep, 'guide_world_m': vec(guide),
                            'guide_weight': solver.guide_weight, 'physical_policy_changed': False}
                    else:
                        solver.guide_weight = (1 + (recipe['terminal_seed_anchor_weight'] - 1) * anchor_gain ** 2
                                               if recipe.get('terminal_seed_anchor_weight') else 1.0)
                    if s == 'r':
                        drive = smooth((t - recipe['phase_times']['ready']) / (recipe['phase_times']['shove'] - recipe['phase_times']['ready']))
                        carry = 1 - smooth((t - recipe['phase_times']['toss']) / (recipe['duration'] - recipe['phase_times']['toss']))
                        guide += front * (.025 * drive * carry) + Vector((0, 0, -.035 * drive * carry))
                        if recipe.get('right_elbow_front_down_guide'):
                            torso = (W @ pb['spine_03'].matrix).to_3x3().normalized()
                            body_frame = (torso @ (solver.guard._source_world.to_3x3().normalized() @ solver.guard._torso_rest).inverted()
                                          @ (solver.guard._source_world.to_3x3().normalized() @ solver.guard._anatomical_rest))
                            direction = (body_frame @ Vector((0, -.16, -.10))).normalized()
                            target_E = S + direction * solver.lengths[s][0]
                            transition = smooth(t / recipe['phase_times']['shove']) * carry
                            guide = (seed_elbows[s] + ds).lerp(target_E, transition)
                        if recipe.get('right_preparation_guide_world_delta_m'):
                            prep = (smooth(t / recipe['right_preparation_guide_peak_s'])
                                    * (1 - smooth((t - recipe['phase_times']['ready']) /
                                        (recipe['phase_times']['shove'] - recipe['phase_times']['ready']))))
                            guide += Vector(recipe['right_preparation_guide_world_delta_m']) * prep
                            base_weight = (1 + (recipe['terminal_seed_anchor_weight'] - 1) * anchor_gain ** 2
                                           if recipe.get('terminal_seed_anchor_weight') else 1.0)
                            solver.guide_weight = base_weight + (recipe['right_preparation_guide_weight'] - 1) * prep
                            row['right_preparation_soft_guide'] = {'gain': prep, 'guide_world_m': vec(guide),
                                'guide_weight': solver.guide_weight, 'physical_policy_changed': False}
                    if recipe.get('terminal_seed_anchor_weight') and anchor_gain > 0:
                        torso_rotation = (W @ pb['spine_03'].matrix).to_3x3().normalized()
                        seed_direction = torso_rotation @ seed_torso_rotation.inverted() @ (seed_elbows[s] - seed_shoulders[s])
                        guide = guide.lerp(S + seed_direction, anchor_gain)
                    if (recipe.get('arm_pressure_end_elbows_world_m')
                            and recipe['arm_pressure_start_s'] < t <= recipe['phase_times']['shove']):
                        pressure_gain = smooth((t - recipe['arm_pressure_start_s']) /
                            (recipe['phase_times']['shove'] - recipe['arm_pressure_start_s']))
                        start_E = Vector(recipe['arm_pressure_start_elbows_world_m'][s])
                        end_E = Vector(recipe['arm_pressure_end_elbows_world_m'][s])
                        guide = start_E.lerp(end_E, pressure_gain)
                        solver.guide_weight = 1 + 19 * pressure_gain
                        row.setdefault('pressure_soft_elbow_guides', {})[s] = vec(guide)
                    if frame == scene.frame_end:
                        # The reviewed starting branch is the exact loop target.
                        # apply still checks its step from the committed prior row.
                        E = seed_elbows[s]
                        solver.apply(s, targets[s], E)
                        fitted = solver._committed_rows[s].copy()
                    else:
                        E, fitted = solver.solve(s, targets[s], guide, previous=None if args.waypoint_time is not None else previous[s])
                        solver.apply(s, targets[s], E)
                    fitted['t'] = t
                    arm_rows[s] = fitted
                previous = arm_rows
            audit = solver.guard.check(rig)
            if not audit['strict_candidate_passed']:
                raise ValueError('Native physical guard refused ' + json.dumps(audit['failures']))
            if 0 < t < recipe['duration']:
                head = W @ pb['Head'].matrix
                eye = head @ Vector((0, .09, 0))
                expected = head.to_3x3().normalized() @ gaze
                target = T @ Vector((0, 0, 1.18)) - eye
                q = expected.rotation_difference(target.normalized())
                angle = min(q.angle, math.radians(recipe['head_tracking_max_deg']))
                legs.rotate('neck_01', Quaternion(q.axis, angle * .45))
                legs.rotate('Head', Quaternion(q.axis, angle * .55))
            current_soil = T @ soil_rel
            loaded = smooth(max(0.0, -row['actual_blade_minimum_z_m']) / max(recipe['actual_blade_burial_m'], 1e-8))
            if t >= recipe['phase_times']['shove']:
                loaded = 1.0
            if t >= release:
                dt = min(t - release, flight)
                current_soil = Tr.copy()
                current_soil.translation += velocity * dt + Vector((0, 0, -4.905 * dt * dt))
            else:
                current_soil = current_soil @ Matrix.Diagonal((max(loaded, 1e-4),) * 3 + (1,))
            soil.matrix_world = current_soil
            soil.hide_render = loaded < .01 or t >= recipe['duration'] - recipe['soil_hide_before_reset_s']
            bpy.context.view_layer.update()
            contacts = {}
            for s in 'lr':
                actual = W @ pb['hand_' + s].matrix
                q = actual.to_quaternion().rotation_difference(targets[s].to_quaternion()).normalized()
                angle = math.degrees(2 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))
                contacts[s] = {'position_error_m': (actual.translation - targets[s].translation).length,
                               'rotation_error_deg': angle}
                if contacts[s]['position_error_m'] > 2e-5 or contacts[s]['rotation_error_deg'] > .005:
                    raise ValueError('Exact full fixed-grasp contact failed ' + s)
            row.update({'frame': frame, 'knees_deg': knees, 'contacts': contacts,
                        'elbows_world_m': {s: vec((W @ pb['lowerarm_' + s].matrix).translation) for s in 'lr'},
                        'shoulders_world_m': {s: vec((W @ pb['upperarm_' + s].matrix).translation) for s in 'lr'},
                        'native_guard_passed': True,
                        'arm_metrics': {s: {k: v for k, v in arm_rows[s].items() if isinstance(v, (int, float, bool))} for s in 'lr'}})
            report['rows'].append(row)
            if not args.diagnose:
                for b in pb:
                    key = ('rig', b.name)
                    if key in keyed_quaternions:
                        b.rotation_quaternion.make_compatible(keyed_quaternions[key])
                    keyed_quaternions[key] = b.rotation_quaternion.copy()
                    for path in ('location', 'rotation_quaternion', 'scale'):
                        b.keyframe_insert(data_path=path, frame=frame, group=b.name)
                for obj in (shovel, soil, shield):
                    obj.rotation_mode = 'QUATERNION'
                    key = ('object', obj.name)
                    if key in keyed_quaternions:
                        obj.rotation_quaternion.make_compatible(keyed_quaternions[key])
                    keyed_quaternions[key] = obj.rotation_quaternion.copy()
                    for path in ('location', 'rotation_quaternion', 'scale'):
                        obj.keyframe_insert(data_path=path, frame=frame)
                soil.keyframe_insert(data_path='hide_render', frame=frame)
            if frame in checkpoint_frames:
                # Save after authoring this key so reopening evaluates the same
                # exact solved pose, rather than extrapolating the prior key.
                checkpoint = report_path.parent / ('diagnostic_valid_f%03d.blend' % frame)
                if checkpoint.exists():
                    raise ValueError('Existing checkpoint cannot be overwritten')
                start, end = scene.frame_start, scene.frame_end
                scene.frame_start = scene.frame_end = int(frame)
                scene['hoplite_motion_status'] = 'DIAGNOSTIC_VALID_STATIC_CHECKPOINT_ONLY'
                bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint))
                scene.frame_start, scene.frame_end = start, end
                scene['hoplite_motion_status'] = 'IN_DEVELOPMENT_AUTHOR_PENDING'
                report.setdefault('diagnostic_checkpoints', []).append({'t': t, 'frame': frame,
                    'path': checkpoint.relative_to(ROOT).as_posix(), 'sha256': sha(checkpoint),
                    'native_guard_and_full_grasps_passed': True, 'motion_or_geometry_approval': False})
            if frame % 30 == 1:
                print('R36_NATIVE_FRAME', frame, row['phase'], flush=True)
        report['native_frames_passed'] = len(report['rows'])
        report['complete_native_guard_and_full_contacts_passed'] = (args.waypoint_time is None and args.stop_time is None)
        if args.stop_time is not None:
            report['connected_prefix_only_passed'] = True
            report['prefix_end_time'] = end_time
        if args.waypoint_time is not None:
            report['static_waypoint_only_passed'] = True
        if not args.diagnose:
            if args.stop_time is not None:
                scene.frame_end = round(end_time * fps) + 1
                scene['hoplite_motion_status'] = 'CONNECTED_ARM_STROKE_PREFIX_DIAGNOSTIC'
            for obj in (rig, shovel, soil, shield):
                if obj.animation_data and obj.animation_data.action:
                    obj.animation_data.action.name = (recipe.get('action_name', 'Hoplite_Complete_Dig_R36_Trial')
                                                      if obj == rig else 'R36_' + obj.name)
                    for curve in obj.animation_data.action.fcurves:
                        for point in curve.keyframe_points:
                            point.interpolation = 'LINEAR'
            scene.frame_set(1)
            scene_path.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(scene_path))
            report['scene_saved'] = True
            report['scene'] = {'path': scene_path.relative_to(ROOT).as_posix(), 'sha256': sha(scene_path)}
    except Exception as exc:
        report['complete_native_guard_and_full_contacts_passed'] = False
        if 'r: no anatomical' in str(exc):
            probes = []
            for degrees in (-2.0, -1.0, 0.0, 1.0, 2.0):
                rotation = Matrix.Rotation(math.radians(degrees), 4, T.to_3x3().col[2].normalized())
                rolled = controller.about(T, T.translation, rotation)
                Mh = rolled @ G['r']
                S = solver._shoulder('r')
                C, radius, axis = solver._circle('r', S, Mh.translation)
                old_E = Vector(previous['r']['elbow'])
                v = old_E - C
                v -= axis * v.dot(axis)
                E = C + v.normalized() * radius
                pred = solver._predict('r', S, E, Mh)
                reasons, metrics = solver._physical('r', S, E, Mh, pred)
                probes.append({'whole_tool_axial_roll_delta_deg': degrees, 'metrics': metrics, 'refusals': reasons})
            report['refused_right_tool_roll_derivative'] = probes
        report['failures'].append({'frame': frame, 't': t, 'phase': row.get('phase'), 'reason': str(exc), 'traceback': traceback.format_exc()})
        print('R36_NATIVE_REFUSED', frame, t, str(exc), flush=True)
    report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('R36_REPORT', report_path, 'SAVED', report['scene_saved'], flush=True)


if __name__ == '__main__':
    main()
