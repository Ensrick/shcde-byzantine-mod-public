"""Frozen p14-calibrated R34 upper-body refusal guard for ONE initial pose.

Construct NativeGuard(source_rig, p14_key) while protected p14 is open. Reuse
guard.check(candidate_rig) after fitting OR reopening another native scene.
No Blender object references survive construction. No scene is loaded, fitted,
keyed or saved on import or by check. Source approval and candidate restrictions
are separate: strict audit can reject p14's old wrists; the sole historical
exception requires the complete exact source basis, never an expanded range.

Caps below are conservative declared working-hold restrictions, not clinical
ROM or a guarantee of natural motion. Equipment/contact/feet/mesh inspection is
performed separately by the independent saved-pose inspector.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ACTION = HERE.parent
REPO = ACTION.parents[3]
HELPERS = ACTION.parent / 'dig_arm_push_r26'
sys.path.insert(0, str(HELPERS))
from arm_solver import hand_axes, wrist_decomp
from validate_cycle import matrix_error, rest_fingerprint

SOURCE = ACTION.parent / 'dig_r20/out/key/p14.blend'
KEY = REPO / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
REJECTED = ACTION.parent / 'dig_initial_pose_r33/out/initial_pose.blend'
RIG_NAME = 'Shared_Humanoid_CC0_Rig'
PINNED = {
    SOURCE: '98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4',
    KEY: 'ed9d8f1e6946272c1230e3b117bb00da70a01df418c56f7c333e7ed8bb34cac6',
    HELPERS / 'arm_solver.py': '826783e3b46181aa30f2ff2889f18664fd0bb991e863bd4afc1357925d5a0d19',
    HELPERS / 'validate_cycle.py': '1e72de1eda0b4315daa39477a043eacb8fa2ca6c17570691647726052314d30a',
}
SOURCE_REST = 'c3c728585acb16b1faa42f831ada691539066c20c513d2d620d9ecadf5b89f8c'

# This policy has no caller-authored range inputs and is not expanded from p14.
_POLICY_JSON = json.dumps({
    'schema': 'hoplite_r34_initial_upper_body_policy/1',
    'scope': 'ONE new initial working hold; conservative task restrictions, not clinical ROM.',
    'wrist_extension_abs_deg': 25.0,
    'wrist_deviation_abs_deg': 12.0,
    'wrist_ellipse_max': 1.0,
    'forearm_supination_abs_deg': 65.0,
    'native_lowerarm_axial_abs_deg': 40.0,
    'native_hand_axial_abs_deg': 40.0,
    'native_split_twist_sum_abs_deg': 80.0,
    'native_split_twist_difference_abs_deg': 3.0,
    'humerus_elevation_from_torso_down_max_deg': 120.0,
    'humerus_neutral_transported_roll_abs_deg': 75.0,
    'clavicle_elevation_excursion_from_native_rest_abs_deg': 20.0,
    'clavicle_protraction_excursion_from_native_rest_abs_deg': 30.0,
    'clavicle_source_relative_rotation_max_deg': 8.0,
    'elbow_flexion_deg': [3.0, 150.0],
    'native_hinge_plane_error_max_deg': 2.0,
    'arm_length_error_max_m': 0.00002,
    'local_joint_translation_error_max_m': 0.00002,
    'scale_error_max': 0.00002,
    'finger_basis_error_max': 0.000002,
    'rig_world_element_error_max': 0.00002,
    'matrix_orthogonality_error_max': 0.00003,
    'angle_numeric_tolerance_deg': 0.001,
    'ellipse_numeric_tolerance': 0.00001,
}, sort_keys=True, separators=(',', ':'))
_POLICY_SHA = hashlib.sha256(_POLICY_JSON.encode('utf-8')).hexdigest()


class UpperBodyRejected(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__('R34 upper-body refusal: ' + '; '.join(
            (f.get('side', '') + '/' + f['check']) for f in report['failures']))


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _receipt(path):
    return {'path': path.resolve().relative_to(REPO).as_posix(), 'sha256': _sha(path)}


def _vec(v):
    return [float(x) for x in v]


def _mat(m):
    return [_vec(r) for r in m]


def _angle(q):
    q = q.normalized()
    return math.degrees(2.0 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))


def _twist(q, axis):
    q = q.normalized()
    t = 2.0 * math.atan2(Vector((q.x, q.y, q.z)).dot(axis.normalized()), q.w)
    return math.degrees((t + math.pi) % (2.0 * math.pi) - math.pi)


def _signed_angle(a, b, axis):
    return math.degrees(math.atan2(axis.dot(a.cross(b)), a.dot(b)))


def _constraints(rig):
    # The original rig has no active arm constraints; retain all constraint
    # identities/settings so adding/muting a clamp cannot conceal bad channels.
    result = {}
    for p in rig.pose.bones:
        rows = []
        for c in p.constraints:
            names = ('name', 'type', 'mute', 'influence', 'owner_space',
                     'target_space', 'use_transform_limit', 'euler_order',
                     'use_limit_x', 'use_limit_y', 'use_limit_z',
                     'min_x', 'max_x', 'min_y', 'max_y', 'min_z', 'max_z',
                     'use_min_x', 'use_max_x', 'use_min_y', 'use_max_y',
                     'use_min_z', 'use_max_z', 'subtarget', 'chain_count')
            rows.append({n: getattr(c, n) for n in names if hasattr(c, n)})
        result[p.name] = rows
    return result


class NativeGuard:
    """Frozen source calibration reusable across bpy.ops.wm.open_mainfile.

    check(rig) -> JSON-safe report or UpperBodyRejected(report)
    audit(rig) -> the same report without raising on an ordinary pose refusal
    measure(rig) -> anatomical measurements only, no approval
    policy_receipt() -> independent copy of frozen policy/calibration receipt

    Never initialize from a fitted pose. The optional policy argument exists
    only to refuse mismatched externally supplied policy, not to tune caps.
    """
    __slots__ = ('_policy_json', '_calibration_json', '_source_basis', '_rest',
                 '_source_world', '_finger_basis', '_scale', '_locations',
                 '_constraints_seal', '_axes', '_torso_rest', '_anatomical_rest',
                 '_upper_hinge_local', '_twist_axes', '_lengths', '_clav_source_q',
                 '_source_filepath', '_source_rest_sha', '_clav_rest_angles')

    def __init__(self, source_rig, p14_key, *, policy=None):
        if policy is not None and json.dumps(policy, sort_keys=True, separators=(',', ':')) != _POLICY_JSON:
            raise ValueError('R34 guard refuses policy widening or alternate calibration')
        if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
            raise ValueError('Initialize R34 guard only with protected p14 open')
        for p, expected in PINNED.items():
            if _sha(p) != expected:
                raise ValueError('R34 pinned source/helper changed: ' + p.name)
        canonical_key = json.loads(KEY.read_text(encoding='utf-8'))
        if p14_key != canonical_key:
            raise ValueError('R34 calibration must use immutable original p14 key')
        rig = source_rig
        if rig.name != RIG_NAME or rig.type != 'ARMATURE':
            raise ValueError('Protected source armature selection missing')
        bpy.context.view_layer.update()
        if set(rig.pose.bones.keys()) != set(p14_key['basis']):
            raise ValueError('Protected source bone selection incomplete')
        for n, M in p14_key['basis'].items():
            if matrix_error(rig.pose.bones[n].matrix_basis, Matrix(M))[2] > 2e-5:
                raise ValueError('Initialization refuses a trial pose: ' + n)
        rest_sha = rest_fingerprint(rig)
        if rest_sha != SOURCE_REST:
            raise ValueError('Original rest skeleton fingerprint changed')
        self._policy_json = _POLICY_JSON
        self._source_filepath = SOURCE.relative_to(REPO).as_posix()
        self._source_rest_sha = rest_sha
        self._source_basis = {n: Matrix(M).copy() for n, M in p14_key['basis'].items()}
        self._rest = {b.name: {'matrix': b.matrix_local.copy(), 'head': b.head_local.copy(),
                              'tail': b.tail_local.copy()} for b in rig.data.bones}
        self._source_world = rig.matrix_world.copy()
        self._finger_basis = {n: M.copy() for n, M in self._source_basis.items()
                              if n.startswith(('thumb', 'index', 'middle', 'ring', 'pinky'))}
        if len(self._finger_basis) != 40:
            raise ValueError('Original forty fingers missing')
        self._scale = {n: rig.pose.bones[n].scale.copy() for n in self._source_basis}
        arm_names = [n + s for s in 'lr' for n in ('clavicle_', 'upperarm_', 'lowerarm_', 'hand_')]
        self._locations = {n: rig.pose.bones[n].location.copy() for n in arm_names}
        self._constraints_seal = _constraints(rig)
        self._axes = {s: tuple(v.copy() for v in hand_axes(rig, s)) for s in 'lr'}
        bl = rig.data.bones
        up = (bl['spine_03'].head_local - bl['pelvis'].head_local).normalized()
        left = bl['upperarm_l'].head_local - bl['upperarm_r'].head_local
        left = (left - up * left.dot(up)).normalized()
        back = up.cross(left).normalized()
        self._anatomical_rest = Matrix((left, back, up)).transposed()
        self._torso_rest = bl['spine_03'].matrix_local.to_3x3().normalized()
        self._upper_hinge_local = {}
        self._twist_axes = {}
        self._lengths = {}
        self._clav_source_q = {}
        self._clav_rest_angles = {}
        W = self._source_world
        for s in 'lr':
            u, l, h = (n + s for n in ('upperarm_', 'lowerarm_', 'hand_'))
            f = (bl[h].head_local - bl[l].head_local).normalized()
            self._twist_axes[s] = {n: (bl[n].matrix_local.to_3x3().inverted() @ f).normalized()
                                  for n in (l, h)}
            # apply() uses world-rest Z as the calibrated hinge. Convert that
            # very native axis to bone local, independent of trial directions.
            rest_axis = (W @ bl[l].head_local - W @ bl[u].head_local).normalized()
            hinge = Vector((0, 0, 1 if s == 'l' else -1))
            hinge = (hinge - rest_axis * hinge.dot(rest_axis)).normalized()
            self._upper_hinge_local[s] = ((W @ bl[u].matrix_local).to_3x3().inverted() @ hinge).normalized()
            self._lengths[s] = ((W @ bl[l].head_local - W @ bl[u].head_local).length,
                                (W @ bl[h].head_local - W @ bl[l].head_local).length)
            self._clav_source_q[s] = rig.pose.bones['clavicle_' + s].matrix_basis.to_quaternion().copy()
            rest_clav = (self._anatomical_rest.inverted()
                         @ (bl[u].head_local - bl['clavicle_' + s].head_local)).normalized()
            outward = rest_clav.x * (1.0 if s == 'l' else -1.0)
            self._clav_rest_angles[s] = {
                'elevation': math.degrees(math.asin(max(-1.0, min(1.0, rest_clav.z)))),
                'protraction': math.degrees(math.atan2(-rest_clav.y, outward))}
        cal = {'schema': 'hoplite_r34_source_calibration/1', 'source': _receipt(SOURCE),
               'key': _receipt(KEY), 'rest_sha256': rest_sha,
               'hand_anatomical_axes': {s: [_vec(v) for v in self._axes[s]] for s in 'lr'},
               'rest_anatomical_frame_columns_left_back_up': _mat(self._anatomical_rest),
               'protected_arm_lengths_m': {s: list(self._lengths[s]) for s in 'lr'},
               'native_forearm_hand_twist_axes': {s: {n: _vec(a) for n, a in self._twist_axes[s].items()} for s in 'lr'},
               'native_upper_hinge_local': {s: _vec(v) for s, v in self._upper_hinge_local.items()},
               'native_rest_clavicle_angles_in_torso_frame_deg': self._clav_rest_angles,
               'finger_count': 40, 'bone_count': len(self._source_basis),
               'helpers': [_receipt(p) for p in PINNED if p not in (SOURCE, KEY)]}
        self._calibration_json = json.dumps(cal, sort_keys=True, separators=(',', ':'))

    @property
    def policy(self):
        return json.loads(self._policy_json)

    def policy_receipt(self):
        self._verify_policy()
        return {'policy': json.loads(_POLICY_JSON), 'policy_sha256': _POLICY_SHA,
                'source_calibration': json.loads(self._calibration_json),
                'source_calibration_sha256': hashlib.sha256(self._calibration_json.encode('utf-8')).hexdigest(),
                'guard_script': _receipt(Path(__file__).resolve()),
                'definitions': {
                    'wrist': 'Existing original-finger anatomical wrist_decomp axes; candidate ellipse/supination caps do not expand from source.',
                    'native_split_twist': 'Projected matrix_basis quaternion axial component about protected native forearm longitudinal axis in each bone rest frame. Rig intentionally shares turn half in lowerarm and hand; these are not clinical wrist-twist angles.',
                    'torso_frame': 'Protected rest up from pelvis to spine03, left from shoulderline, back=up cross left; follows current spine03 relative to protected rest.',
                    'humeral_roll': 'Torso-down arm with torso-forward elbow is neutral. Transport its +left hinge by minimal rotation from down to current upperarm direction; compare actual protected native hinge about humerus.',
                    'clavicle_source_delta': 'Shortest quaternion difference of source and candidate clavicle matrix_basis in moving-parent joint frame; fixed quiet-hold restriction <=8 degrees.',
                    'clavicle_excursion': 'Actual clavicle direction elevation/protraction in the moving torso frame minus the protected native REST clavicle direction angles. Absolute direction is also reported; arbitrary asymmetric native bind direction is not called pathological movement.',
                    'native_proper_rotation': 'Reported raw shortest matrix_basis quaternion angle only. Native hand bind offsets make this angle unsuitable as a clinical wrist cap; physical ellipse, native projected axial twist and shoulder-relative swing/roll are refusal checks.',
                    'historical_source': 'Optional exception only for exact complete source basis/world/rest/fingers/constraints, labeled historical. It never changes candidate policy.'},
                'limitations': ['ONE static upper-body guard only; no motion/timing or medical guarantee.',
                                'Equipment triangle crossings, full hand-tool contacts, feet/knees, boot/blade direction and asset meshes require independent inspector.',
                                'Shoulder and wrist restrictions are conservative task-specific geometric checks, not universal human joint ROM.'],
                'research': [
                    {'url': 'https://pubmed.ncbi.nlm.nih.gov/15844264/', 'use': 'ISB segment-relative joint coordinates; does not supply these caps.'},
                    {'url': 'https://pubmed.ncbi.nlm.nih.gov/3968403/', 'use': 'Functional wrist movement is task-dependent; not a clinical certification of this guard.'}]}

    def _verify_policy(self):
        if self._policy_json != _POLICY_JSON or hashlib.sha256(self._policy_json.encode('utf-8')).hexdigest() != _POLICY_SHA:
            raise ValueError('R34 frozen policy modified; reinitialization/widening refused')

    def measure(self, candidate_rig):
        self._verify_policy()
        rig = candidate_rig
        if rig.type != 'ARMATURE' or set(rig.pose.bones.keys()) != set(self._source_basis):
            raise ValueError('Candidate original armature/bone selection missing')
        bpy.context.view_layer.update()
        W = rig.matrix_world.copy()
        pb = rig.pose.bones
        torso_rot = (W @ pb['spine_03'].matrix).to_3x3().normalized()
        # Protected rest conversion follows the moving torso, not world Euler.
        source_rest_world = (self._source_world.to_3x3().normalized() @ self._torso_rest)
        anatomical_world = self._source_world.to_3x3().normalized() @ self._anatomical_rest
        body = torso_rot @ source_rest_world.inverted() @ anatomical_world
        inv_body = body.inverted()
        rows = {}
        for s in 'lr':
            u, l, h, c = (n + s for n in ('upperarm_', 'lowerarm_', 'hand_', 'clavicle_'))
            S, E, H = [(W @ pb[n].matrix).translation for n in (u, l, h)]
            direction = (E - S).normalized()
            ub = (inv_body @ direction).normalized()
            down = Vector((0, 0, -1))
            h0 = down.rotation_difference(ub) @ Vector((1, 0, 0))
            native_hinge = ((W @ pb[u].matrix).to_3x3() @ self._upper_hinge_local[s]).normalized()
            native_hinge -= direction * native_hinge.dot(direction)
            if native_hinge.length < 1e-8:
                raise ValueError('Singular native humeral hinge: ' + s)
            native_hinge.normalize()
            hb = (inv_body @ native_hinge).normalized()
            geometric_hinge = (S - E).cross(H - E)
            if min(geometric_hinge.length, (H - E).length, (E - S).length) < 1e-8:
                raise ValueError('Singular elbow/arm: ' + s)
            geometric_hinge.normalize()
            dc = wrist_decomp(s, S, E, H, (W @ pb[h].matrix).to_3x3(), self._axes[s])
            if dc is None:
                raise ValueError('Singular anatomical wrist: ' + s)
            clav = (inv_body @ (S - (W @ pb[c].matrix).translation)).normalized()
            outward = clav.x * (1.0 if s == 'l' else -1.0)
            twists = {n: _twist(pb[n].matrix_basis.to_quaternion(), self._twist_axes[s][n]) for n in (l, h)}
            lower_twist, hand_twist = twists[l], twists[h]
            elevation = math.degrees(math.asin(max(-1.0, min(1.0, clav.z))))
            protraction = math.degrees(math.atan2(-clav.y, outward))
            rows[s] = {
                'S_world_m': _vec(S), 'E_world_m': _vec(E), 'W_world_m': _vec(H),
                'wrist': dc,
                'wrist_ellipse': (dc['extension'] / 25.0) ** 2 + (dc['deviation_radial'] / 12.0) ** 2,
                'elbow_flexion_deg': 180.0 - math.degrees((S - E).angle(H - E)),
                'native_lowerarm_axial_deg': lower_twist,
                'native_hand_axial_deg': hand_twist,
                'native_split_twist_sum_deg': lower_twist + hand_twist,
                'native_split_twist_difference_deg': ((lower_twist - hand_twist + 180.0) % 360.0 - 180.0),
                'humerus_direction_in_torso_frame': _vec(ub),
                'humerus_elevation_from_torso_down_deg': math.degrees(down.angle(ub)),
                'humerus_neutral_transported_roll_deg': _signed_angle(h0, hb, ub),
                'native_hinge_plane_error_deg': math.degrees(native_hinge.angle(geometric_hinge)),
                'clavicle_direction_in_torso_frame': _vec(clav),
                'clavicle_outward_component': outward,
                'clavicle_elevation_deg': elevation,
                'clavicle_protraction_deg': protraction,
                'clavicle_elevation_excursion_from_native_rest_deg': elevation - self._clav_rest_angles[s]['elevation'],
                'clavicle_protraction_excursion_from_native_rest_deg': ((protraction - self._clav_rest_angles[s]['protraction'] + 180.0) % 360.0 - 180.0),
                'clavicle_source_relative_rotation_deg': _angle(self._clav_source_q[s].rotation_difference(pb[c].matrix_basis.to_quaternion())),
                'native_proper_rotation_deg': {n: _angle(pb[n].matrix_basis.to_quaternion()) for n in (u, l, h)},
                'actual_arm_head_lengths_m': [(E - S).length, (H - E).length],
            }
        return {'arms': rows, 'moving_torso_frame_columns_left_back_up': _mat(body)}

    def audit(self, candidate_rig, *, allow_exact_historical_source=False):
        self._verify_policy()
        rig = candidate_rig
        failures = []
        structural = []

        def fail(check, value=None, limit=None, side=None, structural_failure=False):
            row = {'check': check, 'value': value, 'limit': limit}
            if side is not None:
                row['side'] = side
            failures.append(row)
            if structural_failure:
                structural.append(row)

        P = self.policy
        if rig.type != 'ARMATURE' or set(rig.pose.bones.keys()) != set(self._source_basis):
            fail('original_armature_and_nonempty_bone_selection', structural_failure=True)
            return {'passed': False, 'failures': failures, 'arms': {}, 'policy_sha256': _POLICY_SHA}
        bpy.context.view_layer.update()
        current_rest = rest_fingerprint(rig)
        if current_rest != self._source_rest_sha:
            fail('protected_rest_fingerprint', current_rest, self._source_rest_sha, structural_failure=True)
        if _constraints(rig) != self._constraints_seal:
            fail('original_native_constraints_changed', structural_failure=True)
        _, _, world_error = matrix_error(rig.matrix_world, self._source_world)
        if world_error > P['rig_world_element_error_max']:
            fail('source_rig_world', world_error, P['rig_world_element_error_max'], structural_failure=True)
        max_scale = max_finger = max_location = max_ortho = 0.0
        exact_source = True
        for n, source_basis in self._source_basis.items():
            p = rig.pose.bones[n]
            values = [float(v) for row in p.matrix_basis for v in row]
            if not all(math.isfinite(v) for v in values):
                fail('nonfinite_native_pose', n, structural_failure=True)
                continue
            scale_err = max(abs(p.scale[i] - self._scale[n][i]) for i in range(3))
            max_scale = max(max_scale, scale_err)
            if scale_err > P['scale_error_max']:
                fail('protected_native_scale', scale_err, P['scale_error_max'], n, True)
            M = p.matrix_basis.to_3x3()
            cols = [M.col[i].normalized() for i in range(3)]
            orth = max(abs(cols[i].dot(cols[j])) for i in range(3) for j in range(i + 1, 3))
            max_ortho = max(max_ortho, orth)
            if M.determinant() <= 0 or orth > P['matrix_orthogonality_error_max']:
                fail('proper_native_rotation_no_shear', orth, P['matrix_orthogonality_error_max'], n, True)
            _, _, basis_err = matrix_error(p.matrix_basis, source_basis)
            if basis_err > 2e-5:
                exact_source = False
            if n in self._finger_basis:
                max_finger = max(max_finger, basis_err)
                if basis_err > P['finger_basis_error_max']:
                    fail('original_finger_basis', basis_err, P['finger_basis_error_max'], n, True)
            if n in self._locations:
                location_err = (p.location - self._locations[n]).length
                max_location = max(max_location, location_err)
                if location_err > P['local_joint_translation_error_max_m']:
                    fail('native_arm_joint_translation', location_err, P['local_joint_translation_error_max_m'], n, True)
        measured = self.measure(rig)
        numeric = P['angle_numeric_tolerance_deg']
        tests = {
            'wrist_ellipse': ('wrist_ellipse_max', False),
            'native_lowerarm_axial_deg': ('native_lowerarm_axial_abs_deg', True),
            'native_hand_axial_deg': ('native_hand_axial_abs_deg', True),
            'native_split_twist_sum_deg': ('native_split_twist_sum_abs_deg', True),
            'native_split_twist_difference_deg': ('native_split_twist_difference_abs_deg', True),
            'humerus_elevation_from_torso_down_deg': ('humerus_elevation_from_torso_down_max_deg', False),
            'humerus_neutral_transported_roll_deg': ('humerus_neutral_transported_roll_abs_deg', True),
            'native_hinge_plane_error_deg': ('native_hinge_plane_error_max_deg', False),
            'clavicle_elevation_excursion_from_native_rest_deg': ('clavicle_elevation_excursion_from_native_rest_abs_deg', True),
            'clavicle_protraction_excursion_from_native_rest_deg': ('clavicle_protraction_excursion_from_native_rest_abs_deg', True),
            'clavicle_source_relative_rotation_deg': ('clavicle_source_relative_rotation_max_deg', False),
        }
        for s, row in measured['arms'].items():
            row['minimum_margin_deg'] = {}
            for field, (cap_name, absolute) in tests.items():
                value = abs(row[field]) if absolute else row[field]
                cap = P[cap_name]
                tol = P['ellipse_numeric_tolerance'] if field == 'wrist_ellipse' else numeric
                if value > cap + tol:
                    fail(field, row[field], cap, s)
                if field != 'wrist_ellipse':
                    row['minimum_margin_deg'][field] = cap - value
            sup = row['wrist']['supination']
            if abs(sup) > P['forearm_supination_abs_deg'] + numeric:
                fail('physical_forearm_supination', sup, P['forearm_supination_abs_deg'], s)
            row['minimum_margin_deg']['physical_forearm_supination'] = P['forearm_supination_abs_deg'] - abs(sup)
            low, high = P['elbow_flexion_deg']
            if not low - numeric <= row['elbow_flexion_deg'] <= high + numeric:
                fail('original_elbow_physical_outer_cap', row['elbow_flexion_deg'], [low, high], s)
            if row['clavicle_outward_component'] <= 0.0:
                fail('clavicle_crossed_body_direction', row['clavicle_outward_component'], '>0', s)
            for i, (actual, expected) in enumerate(zip(row['actual_arm_head_lengths_m'], self._lengths[s])):
                if abs(actual - expected) > P['arm_length_error_max_m']:
                    fail('protected_arm_joint_head_length_' + str(i), actual - expected, P['arm_length_error_max_m'], s, True)
        strict_failures = list(failures)
        historical = False
        if allow_exact_historical_source:
            if exact_source and not structural and world_error <= P['rig_world_element_error_max']:
                historical = True
                failures = []
            else:
                fail('historical_source_exception_requires_exact_complete_original_pose', exact_source, True)
        return {'schema': 'hoplite_r34_one_pose_upper_body_check/1',
                'scope': 'ONE static native upper body only; not equipped mesh/contact, foot, blade, animation or author approval.',
                'passed': not failures, 'strict_candidate_passed': not strict_failures,
                'historical_exact_source_exception': historical,
                'policy_sha256': _POLICY_SHA,
                'source_calibration_sha256': hashlib.sha256(self._calibration_json.encode('utf-8')).hexdigest(),
                'candidate_rest_sha256': current_rest,
                'arms': measured['arms'], 'moving_torso_frame_columns_left_back_up': measured['moving_torso_frame_columns_left_back_up'],
                'structural_maxima': {'scale_error': max_scale, 'finger_basis_error': max_finger,
                                      'joint_location_error_m': max_location, 'native_orthogonality_error': max_ortho},
                'strict_candidate_failures': strict_failures, 'failures': failures,
                'protected_finger_count': len(self._finger_basis), 'scene_saved': False}

    def check(self, candidate_rig, *, allow_exact_historical_source=False):
        row = self.audit(candidate_rig, allow_exact_historical_source=allow_exact_historical_source)
        if not row['passed']:
            raise UpperBodyRejected(row)
        return row


UpperBodyGuard = NativeGuard


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = Path(args.out).resolve()
    if not output.is_relative_to(ACTION / 'out') or output.exists():
        raise ValueError('Fresh ignored R34 output only')
    expected_rejected = 'e3194cb2bb30b8a9c236e3cb65798406533683e6f580eaaade517c04b220bf4c'
    if _sha(REJECTED) != expected_rejected:
        raise ValueError('Rejected R33 fixture changed')
    pinned = {p: _sha(p) for p in [*PINNED, REJECTED, Path(__file__).resolve()]}
    key = json.loads(KEY.read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    guard = NativeGuard(bpy.data.objects[RIG_NAME], key)
    original = guard.audit(bpy.data.objects[RIG_NAME])
    historical = guard.audit(bpy.data.objects[RIG_NAME], allow_exact_historical_source=True)
    bpy.ops.wm.open_mainfile(filepath=str(REJECTED))
    rejected = guard.audit(bpy.data.objects[RIG_NAME])
    try:
        NativeGuard(bpy.data.objects[RIG_NAME], key)
        trial_init_refused = False
    except ValueError:
        trial_init_refused = True
    try:
        widened = guard.policy
        widened['wrist_deviation_abs_deg'] = 90.0
        NativeGuard(bpy.data.objects[RIG_NAME], key, policy=widened)
        widening_refused = False
    except ValueError:
        widening_refused = True
    for p, digest in pinned.items():
        if _sha(p) != digest:
            raise ValueError('Input/script changed during native regression')
    regression = {'source_default_strict_REFUSED': not original['passed'],
                  'source_only_historical_exception_labeled': historical['passed'] and historical['historical_exact_source_exception'],
                  'rejected_R33_REFUSED': not rejected['passed'],
                  'trial_reinitialization_REFUSED': trial_init_refused,
                  'policy_widening_REFUSED': widening_refused,
                  'reopened_R33_native_left_twist_detected': abs(rejected['arms']['l']['native_lowerarm_axial_deg']) > 80.0,
                  'R33_clav_source_delta_detected': all(rejected['arms'][s]['clavicle_source_relative_rotation_deg'] > 20.0 for s in 'lr')}
    row = {'schema': 'hoplite_r34_original_and_rejected_guard_regression/1',
           'scope': 'p14 and rejected R33 native upper-body audit only. No new pose was generated or approved.',
           'policy_receipt': guard.policy_receipt(), 'source': original,
           'exact_source_historical_exception': historical, 'rejected_R33': rejected,
           'rejected_scene': _receipt(REJECTED), 'regression_checks': regression,
           'regression_passed': all(regression.values()), 'scene_saved': False}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(row, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('R34_UPPER_BODY_GUARD', json.dumps({'out': _receipt(output), 'regression': regression,
          'source_failures': original['failures'], 'R33_failures': rejected['failures']}), flush=True)
    if not row['regression_passed']:
        raise ValueError('Guard negative/initialization regressions failed')


if __name__ == '__main__':
    main()
