"""Read-only reopened R26 action checks; no scene is saved.

Run on the saved candidate, not the build process's live unsaved pose::

    blender -b out/hoplite_dig_r26.blend --factory-startup -t 2 \
        -P validate_cycle.py -- [--out out/reopened_checks.json]

Checks the complete action at full and half frames. Source p14 asset fingerprints
come from a separate read-only Blender process (no additional scene files). Mesh checks
are scoped to distal arms/forearms and the back shield at recorded phase frames;
they do not certify universal collision freedom or visual quality.
"""

import argparse
from array import array
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
from arm_solver import ArmSolver, _key_pose_matrices, wrist_decomp


def matrix_error(actual, target):
    q = actual.to_quaternion().rotation_difference(target.to_quaternion()).normalized()
    angle = 2.0 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w))
    return ((actual.translation - target.translation).length,
            math.degrees(angle),
            max(abs(actual[r][c] - target[r][c]) for r in range(4) for c in range(4)))


def mesh_fingerprint(obj):
    """Underlying geometry, topology, UVs, group names and all vertex weights."""
    me = obj.data
    digest = hashlib.sha256()

    def put(value):
        digest.update(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                 ensure_ascii=True).encode())

    def floats(collection, field, width):
        values = array('f', [0.0]) * (len(collection) * width)
        collection.foreach_get(field, values)
        digest.update(values.tobytes())

    put({'vertices': len(me.vertices), 'edges': len(me.edges),
         'polygons': len(me.polygons), 'loops': len(me.loops),
         'groups': [(g.index, g.name) for g in obj.vertex_groups],
         'material_slot_count': len(me.materials)})
    floats(me.vertices, 'co', 3)
    put([list(e.vertices) for e in me.edges])
    put([(list(p.vertices), p.material_index, p.use_smooth) for p in me.polygons])
    put([(v.index, [(g.group, g.weight) for g in v.groups]) for v in me.vertices])
    for uv in me.uv_layers:
        put({'uv': uv.name, 'active_render': uv.active_render})
        floats(uv.data, 'uv', 2)
    if me.shape_keys:
        for key in me.shape_keys.key_blocks:
            put({'shape': key.name, 'relative': key.relative_key.name,
                 'interpolation': key.interpolation})
            floats(key.data, 'co', 3)
    return digest.hexdigest()


def rest_fingerprint(rig):
    rows = []
    for bone in rig.data.bones:
        rows.append({'name': bone.name, 'parent': bone.parent.name if bone.parent else None,
                     'matrix': [list(r) for r in bone.matrix_local],
                     'head': list(bone.head_local), 'tail': list(bone.tail_local),
                     'connected': bone.use_connect, 'deform': bone.use_deform,
                     'inherit_scale': bone.inherit_scale})
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def capture_assets(rig_name='Shared_Humanoid_CC0_Rig'):
    """Small, printable source receipt; called in the isolated source process."""
    rig = bpy.data.objects.get(rig_name)
    if rig is None or rig.type != 'ARMATURE':
        raise ValueError('Source armature missing: ' + rig_name)
    return {'meshes': {obj.name: {'sha256': mesh_fingerprint(obj), 'vertices': len(obj.data.vertices)}
                       for obj in bpy.data.objects if obj.type == 'MESH'},
            'rest': rest_fingerprint(rig)}


def source_assets(path, candidate_objects, candidate_rig):
    """A second read-only process avoids unsafe self-library imports in 4.4."""
    expression = ('import sys,json;sys.path.insert(0,' + repr(str(H)) + ');'
                  'import validate_cycle as v;'
                  "print('R26_SOURCE_ASSETS '+json.dumps(v.capture_assets(" + repr(candidate_rig.name) + ')),flush=True)')
    command = [bpy.app.binary_path, '--background', '--factory-startup', str(path),
               '-t', '1', '--python-exit-code', '1', '--python-expr', expression]
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    process = subprocess.run(command, text=True, capture_output=True, timeout=60,
                             creationflags=flags)
    marker = 'R26_SOURCE_ASSETS '
    line = next((line for line in process.stdout.splitlines() if line.startswith(marker)), None)
    if process.returncode or line is None:
        raise ValueError('Isolated source fingerprint failed: ' + (process.stdout + process.stderr)[-3000:])
    source = json.loads(line[len(marker):])
    mesh_rows, missing = [], []
    for name, expected in source['meshes'].items():
        actual = candidate_objects.get(name)
        if actual is None or actual.type != 'MESH':
            missing.append(name)
            continue
        actual_hash = mesh_fingerprint(actual)
        mesh_rows.append({'object': name, 'source_sha256': expected['sha256'],
                          'candidate_sha256': actual_hash,
                          'equal': expected['sha256'] == actual_hash,
                          'vertex_count': expected['vertices']})
    if not mesh_rows:
        missing.append('empty source mesh selection')
    actual_rest = rest_fingerprint(candidate_rig)
    rest_equal = source['rest'] == actual_rest
    return {'mesh_count': len(mesh_rows), 'meshes': mesh_rows, 'missing': missing,
            'rest_rig_equal': rest_equal, 'source_rest_sha256': source['rest'],
            'candidate_rest_sha256': actual_rest,
            'passed': bool(mesh_rows) and not missing and rest_equal
                      and all(r['equal'] for r in mesh_rows),
            'coverage': 'All source MESH underlying coordinates/topology/UVs/weights; all rest bones.',
            'limitations': 'Materials/shaders/modifiers/visibility are not fingerprinted by this check.'}


class Metrics:
    def __init__(self):
        self.maxima = {}
        self.minima = {}
        self.failures = []

    def maximum(self, name, value, frame, label=None):
        value = float(value)
        if not math.isfinite(value):
            self.fail(name + ': nonfinite', frame, value, label)
            return
        if name not in self.maxima or value > self.maxima[name]['value']:
            self.maxima[name] = {'value': value, 'frame': frame, 'selection': label}

    def minimum(self, name, value, frame, label=None):
        value = float(value)
        if not math.isfinite(value):
            self.fail(name + ': nonfinite', frame, value, label)
            return
        if name not in self.minima or value < self.minima[name]['value']:
            self.minima[name] = {'value': value, 'frame': frame, 'selection': label}

    def fail(self, name, frame=None, value=None, label=None):
        self.failures.append({'check': name, 'frame': frame, 'value': value, 'selection': label})

    def upper(self, name, value, limit, frame, label=None):
        self.maximum(name, value, frame, label)
        if not math.isfinite(value) or value > limit:
            self.fail(name, frame, {'value': value, 'limit': limit}, label)


def evaluated_triangles(names, rig, side=None, distal=False):
    """Evaluated world triangles, with an explicit proximal clothing exclusion."""
    dg = bpy.context.evaluated_depsgraph_get()
    V, F, selection = [], [], []
    W = rig.matrix_world
    S = (W @ rig.pose.bones['upperarm_' + side].matrix).translation if side else None
    E = (W @ rig.pose.bones['lowerarm_' + side].matrix).translation if side else None
    arm_axis = (E - S).normalized() if side else None
    arm_length = (E - S).length if side else None
    for name in names:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != 'MESH':
            raise ValueError('Missing evaluated mesh selection: ' + name)
        eo = obj.evaluated_get(dg)
        me = eo.to_mesh()
        try:
            me.calc_loop_triangles()
            world = [eo.matrix_world @ v.co for v in me.vertices]
            base = len(V)
            V += world
            keep = None
            if side:
                groups = {g.name: g.index for g in obj.vertex_groups}
                required = ['upperarm_' + side, 'lowerarm_' + side, 'hand_' + side]
                ids = {groups[n] for n in required if n in groups}
                distal_ids = {groups[n] for n in required[1:] if n in groups}
                if not ids:
                    raise ValueError('Empty arm weight selection: ' + name + '/' + side)
                keep = set()
                for vertex, co in zip(me.vertices, world):
                    arm_weight = sum(g.weight for g in vertex.groups if g.group in ids)
                    lower_weight = sum(g.weight for g in vertex.groups if g.group in distal_ids)
                    # The source sleeves intentionally run beneath proximal tunic
                    # and shoulder armor. Omit the proximal 65% of the upper arm;
                    # keep elbow/forearm/hand surfaces with dominant arm weights.
                    distal_vertex = (lower_weight > 0.35
                                     or (co - S).dot(arm_axis) > arm_length * 0.65)
                    if arm_weight > 0.8 and (not distal or distal_vertex):
                        keep.add(vertex.index)
            count = 0
            for tri in me.loop_triangles:
                indices = list(tri.vertices)
                if keep is None or all(i in keep for i in indices):
                    F.append([base + i for i in indices])
                    count += 1
            selection.append({'object': name, 'evaluated_vertices': len(me.vertices),
                              'selected_triangles': count})
        finally:
            eo.to_mesh_clear()
    if not F:
        raise ValueError('Empty evaluated triangle selection: ' + '/'.join(names))
    return {'verts': V, 'faces': F, 'tree': BVHTree.FromPolygons(V, F, all_triangles=True),
            'selection': selection}


def triangle_pair_kind(a, b, epsilon=1e-6):
    """Narrow-phase edge/triangle tests; coplanar overlap is recorded separately."""
    na = (a[1] - a[0]).cross(a[2] - a[0])
    nb = (b[1] - b[0]).cross(b[2] - b[0])
    if na.length < 1e-10 or nb.length < 1e-10:
        return 'degenerate'
    na.normalize(); nb.normalize()
    if abs(na.dot(nb)) > 1 - 1e-7 and abs((b[0] - a[0]).dot(na)) < epsilon:
        drop = max(range(3), key=lambda i: abs(na[i]))
        axes = [i for i in range(3) if i != drop]
        aa = [(p[axes[0]], p[axes[1]]) for p in a]
        bb = [(p[axes[0]], p[axes[1]]) for p in b]
        for tri in (aa, bb):
            for i in range(3):
                edge = (tri[(i + 1) % 3][0] - tri[i][0], tri[(i + 1) % 3][1] - tri[i][1])
                normal = (-edge[1], edge[0])
                pa = [p[0] * normal[0] + p[1] * normal[1] for p in aa]
                pb = [p[0] * normal[0] + p[1] * normal[1] for p in bb]
                if max(pa) < min(pb) - epsilon or max(pb) < min(pa) - epsilon:
                    return 'none'
        return 'coplanar_overlap'
    touched = False
    for source, target in ((a, b), (b, a)):
        for i in range(3):
            start, end = source[i], source[(i + 1) % 3]
            direction = end - start
            if direction.length_squared < 1e-16:
                continue
            point = intersect_ray_tri(*target, direction, start, True)
            if point is not None:
                t = (point - start).dot(direction) / direction.length_squared
                if -epsilon <= t <= 1 + epsilon:
                    if epsilon < t < 1 - epsilon:
                        return 'crossing'
                    touched = True
    return 'touching' if touched else 'none'


def overlap_report(a, b):
    pairs = a['tree'].overlap(b['tree'])
    counts = {'crossing': 0, 'coplanar_overlap': 0, 'touching': 0, 'degenerate': 0, 'none': 0}
    examples = []
    for ia, ib in pairs:
        aa = [a['verts'][i] for i in a['faces'][ia]]
        bb = [b['verts'][i] for i in b['faces'][ib]]
        kind = triangle_pair_kind(aa, bb)
        counts[kind] += 1
        if kind == 'crossing' and len(examples) < 8:
            examples.append({'triangles': [ia, ib],
                             'centroid_a': list(sum(aa, Vector()) / 3),
                             'centroid_b': list(sum(bb, Vector()) / 3)})
    return {'bvh_candidate_pairs': len(pairs), 'narrow_phase': counts,
            'crossing_examples': examples}


def main():
    from contact_path import contact_matrix,scalar_at
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default=str(H / 'out' / 'reopened_checks.json'))
    args = parser.parse_args(argv)
    params = json.loads((H / 'cycle.json').read_text())
    key_path = (H / params['baseline_dump']).resolve()
    source_path = (H / params['baseline']).resolve()
    key = json.loads(key_path.read_text())
    scene = bpy.context.scene
    rig = bpy.data.objects.get('Shared_Humanoid_CC0_Rig')
    required_objects = ('B3_Shovel', 'Byzantine_Left_Forearm_Shield')
    if rig is None or rig.type != 'ARMATURE' or any(bpy.data.objects.get(n) is None for n in required_objects):
        raise ValueError('Required rig/shovel/shield selection missing')
    if not rig.animation_data or not rig.animation_data.action:
        raise ValueError('Candidate has no rig action')
    action = rig.animation_data.action
    start, end = int(scene.frame_start), int(scene.frame_end)
    if end <= start:
        raise ValueError('Candidate does not contain a complete nonempty action')
    W = rig.matrix_world.copy()
    pb = rig.pose.bones
    shovel, shield = [bpy.data.objects[n] for n in required_objects]
    scene.frame_set(start)
    bpy.context.view_layer.update()
    solver = ArmSolver(rig, key)
    source_fk = _key_pose_matrices(rig, key['basis'])
    source_world = {n: W @ M for n, M in source_fk.items()}
    fingerprints = source_assets(source_path, dict(bpy.data.objects.items()), rig)
    metrics = Metrics()
    if not fingerprints['passed']:
        metrics.fail('protected_assets', value=fingerprints)
    fingers = [n for n in key['basis'] if n.startswith(('thumb', 'index', 'middle', 'ring', 'pinky'))]
    for side in 'lr':
        if not [n for n in fingers if n.endswith('_' + side)]:
            raise ValueError('Empty source finger selection: ' + side)
    missing_bones = sorted(set(key['basis']) - set(pb.keys()))
    if missing_bones:
        raise ValueError('Missing source bone selection: ' + repr(missing_bones))
    feet = {s: source_world['foot_' + s] for s in 'lr'}
    # Mount is the R13 fixed fixture inherited by p14/R20/R26, not refitted
    # from whichever candidate frame currently happens to be open.
    mount_path = H.parent / 'dig_complete_r13' / 'out' / 'cycle_checks.json'
    mount = Matrix(json.loads(mount_path.read_text())['equipment']['shield_mount'])
    knee_normal = {}
    for side in 'lr':
        H0, K0, F0 = [source_world[n + side].translation for n in ('thigh_', 'calf_', 'foot_')]
        normal = (K0 - H0).cross(F0 - K0)
        if normal.length < 1e-8:
            raise ValueError('Singular source knee-forward plane: ' + side)
        knee_normal[side] = normal.normalized()
    limbs = {s: {kind: ((source_world[n[1]].translation - source_world[n[0]].translation).length,
                       (source_world[n[2]].translation - source_world[n[1]].translation).length)
                 for kind, n in (('arm', ['upperarm_' + s, 'lowerarm_' + s, 'hand_' + s]),
                                 ('leg', ['thigh_' + s, 'calf_' + s, 'foot_' + s]))}
             for s in 'lr'}
    times = [start + i * .5 for i in range((end - start) * 2 + 1)]
    fps = scene.render.fps / scene.render.fps_base
    sample_rows = []
    previous_poses, previous_velocities = {}, {}
    mesh_rows = []
    mesh_frames = sorted({start, end} | {min(end, max(start, start + round(k['t'] * fps)))
                                          for k in params['knots']})
    half_count = full_count = 0
    for frame in times:
        scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
        bpy.context.view_layer.update()
        full = frame == int(frame)
        full_count += int(full); half_count += int(not full)
        category = 'full' if full else 'half'
        pos_limit = 2e-5 if full else 5e-4
        rot_limit = .02 if full else .1
        row = {'frame': frame, 'time_seconds': (frame - start) / fps, 'arms': {}, 'knees': {}}
        slide=scalar_at(params['knots'],row['time_seconds'],'slide_l')
        row['left_slide_m']=slide
        for side in 'lr':
            actual_hand = W @ pb['hand_' + side].matrix
            actual_relative = shovel.matrix_world.inverted() @ actual_hand
            expected_contact=contact_matrix(solver.grip_rel[side],side,slide)
            pos, rotation, mat = matrix_error(actual_relative, expected_contact)
            metrics.upper(category + '_hand_position_error_m', pos, pos_limit, frame, side)
            metrics.upper(category + '_hand_rotation_error_deg', rotation, rot_limit, frame, side)
            metrics.maximum(category + '_hand_matrix_error', mat, frame, side)
            S, E, Wr = [(W @ pb[n + side].matrix).translation for n in ('upperarm_', 'lowerarm_', 'hand_')]
            axis = (shovel.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
            anatomy = wrist_decomp(side, S, E, Wr, actual_hand.to_3x3(), solver.axes[side], axis)
            if anatomy is None:
                metrics.fail('singular_wrist', frame, label=side)
                anatomy = {}
            else:
                anatomy['elbow_flexion'] = 180 - math.degrees((S - E).angle(Wr - E))
                for name, (low, high) in solver.bounds[side].items():
                    value = anatomy[name]
                    metrics.maximum(side + '_' + name, value, frame)
                    metrics.minimum(side + '_' + name, value, frame)
                    if not low - .001 <= value <= high + .001:
                        metrics.fail('source_anatomy_' + name, frame,
                                     {'value': value, 'bounds': [low, high]}, side)
                if anatomy['thumb_to_blade'] < .2:
                    metrics.fail('thumb_direction', frame, anatomy['thumb_to_blade'], side)
            row['arms'][side] = anatomy | {'hand_position_error_m': pos,
                                          'hand_rotation_error_deg': rotation}
            foot = W @ pb['foot_' + side].matrix
            pos, rotation, _ = matrix_error(foot, feet[side])
            metrics.upper(category + '_ankle_position_error_m', pos, pos_limit, frame, side)
            metrics.upper(category + '_ankle_rotation_error_deg', rotation, rot_limit, frame, side)
            H1, K1, F1 = [(W @ pb[n + side].matrix).translation for n in ('thigh_', 'calf_', 'foot_')]
            a, b = K1 - H1, F1 - K1
            cross = a.cross(b)
            if cross.length < 1e-8:
                metrics.fail('singular_knee', frame, label=side)
            else:
                bend = math.degrees(a.angle(b))
                alignment = knee_normal[side].dot(cross.normalized())
                signed_bend = math.copysign(bend, alignment)
                metrics.minimum('signed_knee_flexion_deg', signed_bend, frame, side)
                metrics.maximum('signed_knee_flexion_deg', signed_bend, frame, side)
                metrics.minimum('knee_forward_plane_alignment', alignment, frame, side)
                if not 3.9 <= signed_bend <= 135.1 or alignment <= 0:
                    metrics.fail('knee_direction_or_range', frame,
                                 {'signed_flexion_deg': signed_bend, 'plane_alignment': alignment}, side)
                row['knees'][side] = {'signed_flexion_deg': signed_bend, 'plane_alignment': alignment}
            for kind, names in (('arm', ('upperarm_', 'lowerarm_', 'hand_')),
                                ('leg', ('thigh_', 'calf_', 'foot_'))):
                points = [(W @ pb[n + side].matrix).translation for n in names]
                for segment in (0, 1):
                    error = abs((points[segment + 1] - points[segment]).length - limbs[side][kind][segment])
                    metrics.upper('joint_head_length_error_m', error, 2e-5, frame,
                                  '%s/%s/%d' % (side, kind, segment))
        for name in fingers:
            _, _, err = matrix_error(pb[name].matrix_basis, Matrix(key['basis'][name]))
            metrics.upper('finger_local_basis_error', err, 2e-6, frame, name)
        for name, basis in key['basis'].items():
            source_scale = Matrix(basis).to_scale()
            scale_error = max(abs(pb[name].scale[i] - source_scale[i]) for i in range(3))
            metrics.upper('pose_scale_error', scale_error, 2e-5, frame, name)
        if params.get('body_locked_cycle') or (params.get('body_locked_entry') and row['time_seconds']<=params['drive_time']):
            for name in ('pelvis','spine_01','spine_02','spine_03'):
                _,_,err=matrix_error(pb[name].matrix_basis,Matrix(key['basis'][name]))
                metrics.upper('locked_entry_body_basis_error',err,2e-5,frame,name)
        wanted_shield = W @ pb['spine_02'].matrix @ mount
        pos, rotation, _ = matrix_error(shield.matrix_world, wanted_shield)
        metrics.upper(category + '_shield_mount_position_error_m', pos, pos_limit, frame)
        metrics.upper(category + '_shield_mount_rotation_error_deg', rotation, rot_limit, frame)
        if frame in (start, end):
            for name, basis in key['basis'].items():
                _, _, error = matrix_error(pb[name].matrix_basis, Matrix(basis))
                metrics.upper('endpoint_basis_matrix_error', error, 2e-5, frame, name)
            _, _, error = matrix_error(shovel.matrix_world, Matrix(key['shovel']))
            metrics.upper('endpoint_shovel_matrix_error', error, 2e-5, frame)
        # Diagnostics only: no speed/acceleration ceiling is inferred from a fit.
        current_poses = {name: W @ pb[name].matrix for name in key['basis']}
        current_poses.update({'object:' + obj.name: obj.matrix_world.copy() for obj in (shovel, shield)})
        dt = .5 / fps
        velocities = {}
        for name, M in current_poses.items():
            if name not in previous_poses:
                continue
            old = previous_poses[name]
            velocity = (M.translation - old.translation) / dt
            q = (M.to_quaternion() @ old.to_quaternion().inverted()).normalized()
            if q.w < 0:
                q.negate()
            vector = Vector((q.x, q.y, q.z))
            angle = 2 * math.atan2(vector.length, q.w)
            omega = vector.normalized() * angle / dt if vector.length > 1e-10 else Vector()
            velocities[name] = (velocity, omega)
            metrics.maximum('world_linear_speed_m_s', velocity.length, frame, name)
            metrics.maximum('world_angular_speed_deg_s', math.degrees(omega.length), frame, name)
            if name in previous_velocities:
                old_v, old_o = previous_velocities[name]
                metrics.maximum('world_linear_accel_m_s2', ((velocity - old_v) / dt).length, frame, name)
                metrics.maximum('world_angular_accel_deg_s2', math.degrees(((omega - old_o) / dt).length), frame, name)
        previous_poses, previous_velocities = current_poses, velocities
        sample_rows.append(row)
        if full and int(frame) in mesh_frames:
            torso = evaluated_triangles(['Byzantine_Quilted_Cuirass'], rig)
            shield_tree = evaluated_triangles([shield.name], rig)
            mesh_row = {'frame': frame, 'time_seconds': (frame - start) / fps, 'arms': {}}
            for side in 'lr':
                arm = evaluated_triangles(['Male_Peasant_Arms', 'Byzantine_Padded_Sleeve_' + side.upper()],
                                          rig, side, distal=True)
                mesh_row['arms'][side] = {'selection': arm['selection'],
                                          'vs_cuirass': overlap_report(arm, torso),
                                          'vs_shield': overlap_report(arm, shield_tree)}
            mesh_rows.append(mesh_row)
    if len(sample_rows) != (end - start) * 2 + 1 or not mesh_rows:
        metrics.fail('empty_or_incomplete_sample_coverage')
    crossing_count = sum(arm[pair]['narrow_phase']['crossing']
                         for row in mesh_rows for arm in row['arms'].values()
                         for pair in ('vs_cuirass', 'vs_shield'))
    report = {
        'schema': 'hoplite_reopened_motion_checks/1',
        'candidate': bpy.data.filepath,
        'candidate_sha256': hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        'source': str(source_path),
        'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
        'source_key_sha256': hashlib.sha256(key_path.read_bytes()).hexdigest(),
        'action': action.name, 'frame_start': start, 'frame_end': end, 'fps': fps,
        'sample_count': len(sample_rows), 'full_frame_samples': full_count, 'half_frame_samples': half_count,
        'bounds': solver.bounds, 'baseline_anatomy': solver.baseline,
        'protected_assets': fingerprints, 'maxima': metrics.maxima, 'minima': metrics.minima,
        'failures': metrics.failures,
        'mechanical_checks_passed': not metrics.failures,
        'mesh_review_status': 'needs_review' if crossing_count else 'no_crossings_in_scoped_samples',
        'mesh_sample_count': len(mesh_rows), 'mesh_triangle_crossing_pairs': crossing_count,
        'mesh_samples': mesh_rows, 'samples': sample_rows,
        'tolerances': {'full_contact_m': 2e-5, 'full_contact_deg': .02,
                       'half_interpolation_contact_m': 5e-4, 'half_interpolation_contact_deg': .1,
                       'limb_length_m': 2e-5, 'finger_basis': 2e-6,
                       'endpoint_matrix': 2e-5},
        'limitations': [
            'Half-frame tolerances explicitly measure interpolation approximation; integer keys have stricter tolerances.',
            'Velocity/acceleration values are diagnostics without a newly inferred or widened speed safety cap.',
            'Knee sign uses each source p14 knee-forward plane; this is not a universal knee/hip anatomy test.',
            'Distal mesh checks omit the proximal 65 percent of upper-arm surfaces and intended shoulder/tunic/sleeve joins.',
            'BVH candidate pairs receive triangle edge narrow-phase tests; coplanar overlap/touching are separate observations.',
            'Surface crossings do not measure penetration depth or detect a completely nested closed object.',
            'Perphase mesh samples do not certify unobserved intersample collisions or appearance/cloth quality.',
            'Visual author approval, sprite export and game installation are not covered.',
        ],
        'author_approved': False, 'installed': False,
    }
    output = Path(args.out)
    if not output.is_absolute():
        output = H / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2))
    scene.frame_set(start)
    print('REOPENED_CHECKS', json.dumps({'path': str(output), 'samples': len(sample_rows),
                                       'mechanical_checks_passed': not metrics.failures,
                                       'failure_count': len(metrics.failures),
                                       'mesh_triangle_crossing_pairs': crossing_count}), flush=True)
    if metrics.failures:
        raise RuntimeError('Reopened motion checks failed; inspect ' + str(output))


if __name__ == '__main__':
    main()
