"""Pose-pure fixed-contact solver with the ORIGINAL left bent bind hinge.

Initialize on untouched p14 BEFORE importing any builder. Then bind a reopened
candidate. solve()/apply() accept complete WORLD hand matrices; this module has
no contact controller, scene loads/saves, keying, geometry or finger edits.

    solver = NativeLeftArmSolver(p14_rig, p14_key)
    solver.bind(candidate_rig)
    last_row = solver.capture('l', fixed_world_hand, reviewed_elbow, t=0.0)
    E, row = solver.solve('l', fixed_world_hand, guide, previous=last_row)
    solver.apply('l', fixed_world_hand, E)
    # After BOTH sides are applied, caller must check the complete body:
    solver.guard.check(candidate_rig)

All static caps are the sealed R35 LeftBindHingeGuard physical policy. The
default 4-degree/60-Hz rotation step is a MOTION REVIEW target, not a clinical
cap or source calibration. Equipment surface/containment, knees, saved half
frames and actual production pixels remain independent mandatory checks.
"""
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


_ACTIONS = Path(__file__).resolve().parents[2]


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


legacy = _module('_r36_original_arm_solver', _ACTIONS / 'dig_arm_push_r26/arm_solver.py')
corrected = _module('_r36_original_left_guard', _ACTIONS / 'dig_left_hinge_r35/guard_left_bind_hinge.py')
ArmFitError = legacy.ArmFitError
wrist_decomp = legacy.wrist_decomp


def _qangle(a, b):
    return legacy._quaternion_angle_deg(a, b)


def _twist(q, axis):
    q = q.normalized()
    angle = 2.0 * math.atan2(Vector((q.x, q.y, q.z)).dot(axis.normalized()), q.w)
    return math.degrees((angle + math.pi) % (2.0 * math.pi) - math.pi)


def _jsonseal(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _pose(R, position):
    M = R.to_4x4()
    M.translation = position
    return M


class NativeLeftArmSolver(legacy.ArmSolver):
    """Same-grasp elbow-circle search; true native LEFT apply, frozen checks.

    ``continuity`` keys: dt (seconds per solve; default 1/60),
    max_rotation_step_deg (4 degrees at 1/60, scaled by dt),
    max_elbow_step_m (.04 at 1/60), max_wrist_step_deg (6 at 1/60),
    max_twist_step_deg (6 at 1/60). These review targets are independent of
    immutable physical policy. Set them before fitting; do not widen a failed
    trajectory. previous=None denotes a separately reviewed INITIAL pose, not
    permission for a mid-motion branch reset. Caller records row['t'].
    """
    def __init__(self, source_rig, p14_key, clearance=None, *, guard=None,
                 continuity=None, minimum_clearance=0.0, preferred_clearance=.035):
        # The guard refuses construction on a fitted pose even if its numbers pass.
        source_guard = corrected.LeftBindHingeGuard(source_rig, p14_key)
        if guard is not None:
            a, b = guard.policy_receipt(), source_guard.policy_receipt()
            if (a['policy_sha256'], a['source_calibration_sha256']) != (
                    b['policy_sha256'], b['source_calibration_sha256']):
                raise ArmFitError('Supplied guard differs from original p14 left-bind calibration')
            self.guard = guard
        else:
            self.guard = source_guard
        P = self.guard.policy
        bounds = {s: {'supination': (-P['forearm_supination_abs_deg'], P['forearm_supination_abs_deg']),
                      'extension': (-25.0, 25.0), 'deviation_radial': (-12.0, 12.0),
                      'elbow_flexion': tuple(P['elbow_flexion_deg'])} for s in 'lr'}
        super().__init__(source_rig, p14_key, clearance, bounds=bounds,
                         baseline_tolerance_deg=0.0, minimum_clearance=minimum_clearance,
                         preferred_clearance=preferred_clearance)
        # Parent legacy class expands to historical p14. New candidate caps must
        # NOT inherit p14's nonneutral radial wrist as an exception.
        self.bounds = copy.deepcopy(bounds)
        self._bounds_seal = _jsonseal(self.bounds)
        self.continuity = {'dt': 1.0 / 60.0, 'max_rotation_step_deg': 4.0,
                           'max_elbow_step_m': .04, 'max_wrist_step_deg': 6.0,
                           'max_twist_step_deg': 6.0}
        self.continuity.update(continuity or {})
        if set(self.continuity) != {'dt', 'max_rotation_step_deg', 'max_elbow_step_m',
                                   'max_wrist_step_deg', 'max_twist_step_deg'}:
            raise ValueError('Unknown continuity review key')
        if not all(math.isfinite(float(v)) and float(v) > 0 for v in self.continuity.values()):
            raise ValueError('Finite positive continuity targets required')
        self._continuity_seal = _jsonseal(self.continuity)
        bl, W = source_rig.data.bones, self.W
        self._rest_world = {n + s: (W @ bl[n + s].matrix_local).copy()
                            for s in 'lr' for n in ('upperarm_', 'lowerarm_', 'hand_')}
        self._rest_segments = {}
        for s in 'lr':
            U, L, H = [self._rest_world[n + s] for n in ('upperarm_', 'lowerarm_', 'hand_')]
            S, E, Wr = [M.translation for M in (U, L, H)]
            u, a = (E - S).normalized(), (Wr - E).normalized()
            h = (S - E).cross(Wr - E).normalized()
            self._rest_segments[s] = (u, a, h, Matrix((u, h, u.cross(h))).transposed())
        # Predictor and apply now agree on the true LEFT rest hinge. RIGHT keeps
        # exactly the historical construction and source-calibrated axis.
        ur, ar, hr, _ = self._rest_segments['l']
        Ru = self._rest_world['upperarm_l'].to_3x3().normalized()
        ul, hl = Ru.inverted() @ ur, Ru.inverted() @ hr
        self.upper_rest_frame_inv['l'] = Matrix((ul, hl, ul.cross(hl)))
        source_pose = legacy._key_pose_matrices(source_rig, p14_key['basis'])
        S, E, Wr = [(W @ source_pose[n]).translation for n in ('upperarm_l', 'lowerarm_l', 'hand_l')]
        self.baseline_upper_quaternion['l'] = self.upper_quaternion('l', S, E, Wr)
        self._active_target = None
        self._committed_rows = {}
        self._source_key_sha = _jsonseal(p14_key)

    def _verify(self):
        self.guard._verify_policy()
        if _jsonseal(self.bounds) != self._bounds_seal:
            raise ArmFitError('Frozen candidate wrist/elbow intervals modified')
        if _jsonseal(self.continuity) != self._continuity_seal:
            raise ArmFitError('Continuity review targets changed after fitting initialized')

    def bind(self, rig):
        """Rebind after reopen; retain pure original source calibration/state."""
        self._verify()
        report = self.guard.audit(rig)
        structural = [f for f in report['failures'] if 'side' not in f]
        if structural:
            raise ArmFitError('Candidate structural protections refused: ' + repr(structural))
        self.rig, self.pb, self.W = rig, rig.pose.bones, rig.matrix_world.copy()
        return self

    def reset_motion(self):
        """Only at a NEW separately reviewed take, never to bypass a frame."""
        self._verify()
        self.previous_applied_twist.clear()
        self._committed_rows.clear()

    def _predict(self, side, S, E, Mh):
        """Analytic original-rest world rotations and native bases; no mutation."""
        S, E, Mh = Vector(S), Vector(E), Matrix(Mh)
        Wr = Mh.translation.copy()
        u, a = (E - S).normalized(), (Wr - E).normalized()
        h = (S - E).cross(Wr - E).normalized()
        ur, ar, hr, Fr = self._rest_segments[side]
        Ru = self._rest_world['upperarm_' + side].to_3x3().normalized()
        U = self.upper_quaternion(side, S, E, Wr).to_matrix()
        D = U @ Ru.inverted()
        if side == 'l':
            delta = math.atan2(h.dot((D @ ar).cross(a)), (D @ ar).dot(a))
            B = Matrix.Rotation(delta, 3, h)
        else:
            B = (D @ ar).rotation_difference(a).to_matrix()
        L0 = B @ D @ self._rest_world['lowerarm_' + side].to_3x3().normalized()
        H0 = B @ D @ self._rest_world['hand_' + side].to_3x3().normalized()
        q = (Mh.to_3x3().normalized() @ H0.inverted()).to_quaternion().normalized()
        projection = Vector((q.x, q.y, q.z)).dot(a)
        if abs(q.w) + abs(projection) <= 1e-10:
            raise ArmFitError('Singular projected full-hand residual twist')
        total = 2.0 * math.atan2(projection, q.w)
        total = (total + math.pi) % (2.0 * math.pi) - math.pi
        prior = self.previous_applied_twist.get(side)
        if prior is not None:
            total += math.tau * round((prior - total) / math.tau)
        L = Matrix.Rotation(total * .5, 3, a) @ L0
        world = {'upperarm_' + side: _pose(U, S),
                 'lowerarm_' + side: _pose(L, E), 'hand_' + side: Mh.copy()}
        bases = {}
        for n, M in world.items():
            bone = self.rig.data.bones[n]
            parent = (self.W.inverted() @ world[bone.parent.name]
                      if bone.parent.name in world else self.pb[bone.parent.name].matrix.copy())
            bases[n] = bone.convert_local_to_pose(self.W.inverted() @ M, bone.matrix_local,
                                                  parent_matrix=parent,
                                                  parent_matrix_local=bone.parent.matrix_local,
                                                  invert=True)
        return {'world': world, 'basis': bases, 'total_twist_rad': total,
                'hinge': h, 'direction': u}

    def _physical(self, side, S, E, Mh, predicted):
        """Same source guard definitions/caps for one analytic candidate side."""
        P = self.guard.policy
        Wr = Mh.translation
        dc = wrist_decomp(side, S, E, Wr, Mh.to_3x3(), self.axes[side])
        if dc is None:
            return ['singular_wrist'], {}
        lo, en = 'lowerarm_' + side, 'hand_' + side
        lower = _twist(predicted['basis'][lo].to_quaternion(), self.guard._twist_axes[side][lo])
        hand = _twist(predicted['basis'][en].to_quaternion(), self.guard._twist_axes[side][en])
        torso = (self.W @ self.pb['spine_03'].matrix).to_3x3().normalized()
        body = (torso @ (self.guard._source_world.to_3x3().normalized() @ self.guard._torso_rest).inverted()
                @ (self.guard._source_world.to_3x3().normalized() @ self.guard._anatomical_rest))
        inv = body.inverted()
        ub = (inv @ predicted['direction']).normalized()
        hb = (inv @ predicted['hinge']).normalized()
        down = Vector((0, 0, -1))
        h0 = down.rotation_difference(ub) @ Vector((1, 0, 0))
        roll = math.degrees(math.atan2(ub.dot(h0.cross(hb)), h0.dot(hb)))
        clavname = 'clavicle_' + side
        clav = (inv @ (S - (self.W @ self.pb[clavname].matrix).translation)).normalized()
        outward = clav.x * (1 if side == 'l' else -1)
        elev = math.degrees(math.asin(max(-1, min(1, clav.z))))
        pro = math.degrees(math.atan2(-clav.y, outward))
        rests = self.guard._clav_rest_angles[side]
        metrics = {'supination': dc['supination'], 'extension': dc['extension'],
                   'deviation_radial': dc['deviation_radial'],
                   'wrist_ellipse': (dc['extension'] / 25) ** 2 + (dc['deviation_radial'] / 12) ** 2,
                   'native_lowerarm_axial_deg': lower, 'native_hand_axial_deg': hand,
                   'native_split_twist_sum_deg': lower + hand,
                   'native_split_twist_difference_deg': legacy._angle_difference(lower, hand),
                   'humerus_elevation_from_torso_down_deg': math.degrees(down.angle(ub)),
                   'humerus_neutral_transported_roll_deg': roll,
                   'clavicle_elevation_excursion_from_native_rest_deg': elev - rests['elevation'],
                   'clavicle_protraction_excursion_from_native_rest_deg': legacy._angle_difference(pro, rests['protraction']),
                   'clavicle_source_relative_rotation_deg': _qangle(self.guard._clav_source_q[side], self.pb[clavname].matrix_basis.to_quaternion())}
        caps = [('supination', 'forearm_supination_abs_deg', True),
                ('wrist_ellipse', 'wrist_ellipse_max', False),
                ('native_lowerarm_axial_deg', 'native_lowerarm_axial_abs_deg', True),
                ('native_hand_axial_deg', 'native_hand_axial_abs_deg', True),
                ('native_split_twist_sum_deg', 'native_split_twist_sum_abs_deg', True),
                ('native_split_twist_difference_deg', 'native_split_twist_difference_abs_deg', True),
                ('humerus_elevation_from_torso_down_deg', 'humerus_elevation_from_torso_down_max_deg', False),
                ('humerus_neutral_transported_roll_deg', 'humerus_neutral_transported_roll_abs_deg', True),
                ('clavicle_elevation_excursion_from_native_rest_deg', 'clavicle_elevation_excursion_from_native_rest_abs_deg', True),
                ('clavicle_protraction_excursion_from_native_rest_deg', 'clavicle_protraction_excursion_from_native_rest_abs_deg', True),
                ('clavicle_source_relative_rotation_deg', 'clavicle_source_relative_rotation_max_deg', False)]
        reasons = [n for n, cap, absolute in caps if (abs(metrics[n]) if absolute else metrics[n]) > P[cap] + (P['ellipse_numeric_tolerance'] if n == 'wrist_ellipse' else P['angle_numeric_tolerance_deg'])]
        if outward <= 0:
            reasons.append('clavicle_crossed_body_direction')
        return reasons, metrics

    def _motion(self, side, S, E, Mh, predicted, metrics, previous):
        if previous is None:
            return [], 0.0, {}
        dt = float(self.continuity['dt'])
        scale = dt * 60.0
        reasons, values, cost = [], {}, 0.0
        for n, M in predicted['world'].items():
            old = previous.get('world_quaternions', {}).get(n)
            if old is None:
                raise ArmFitError('Continuous motion requires complete previous native/world quaternion row')
            step = _qangle(M.to_quaternion(), Quaternion(old))
            values[n + '_rotation_step_deg'] = step
            if step > self.continuity['max_rotation_step_deg'] * scale + .001:
                reasons.append(n + '_rotation_step')
            if n.startswith(('lowerarm_', 'hand_')):
                cost += .35 * (step / (3.0 * scale)) ** 2
            old_delta = previous.get('rotation_delta_quaternions', {}).get(n)
            if old_delta is not None:
                forecast = Quaternion(old_delta) @ Quaternion(old)
                cost += .35 * (_qangle(M.to_quaternion(), forecast) / (2.0 * scale)) ** 2
        for n in ('supination', 'extension', 'deviation_radial'):
            step = abs(legacy._angle_difference(metrics[n], previous[n]))
            values[n + '_step_deg'] = step
            if step > self.continuity['max_wrist_step_deg'] * scale + .001:
                reasons.append(n + '_step')
        step = (E - Vector(previous['elbow'])).length
        if step > self.continuity['max_elbow_step_m'] * scale + 1e-6:
            reasons.append('elbow_position_step')
        values['total_twist_step_deg'] = abs(math.degrees(predicted['total_twist_rad']) - previous['unwrapped_total_twist_deg'])
        if values['total_twist_step_deg'] > self.continuity['max_twist_step_deg'] * scale + .001:
            reasons.append('unwrapped_total_twist_step')
        return reasons, cost, values

    def _clearance_row(self, side, S, E, Wr):
        distances, cost, reason = super()._clearance_row(side, S, E, Wr)
        if reason:
            return distances, cost, reason
        if self._active_target is None:
            raise ArmFitError('Native physical candidate filter requires solve context')
        Mh, previous = self._active_target
        pred = self._predict(side, S, E, Mh)
        reasons, metrics = self._physical(side, S, E, Mh, pred)
        if reasons:
            return distances, cost, 'native_' + reasons[0]
        reasons, extra, _ = self._motion(side, S, E, Mh, pred, metrics, previous)
        return distances, cost + extra, ('continuity_' + reasons[0]) if reasons else None

    def _record(self, side, Mh, E, previous=None, base=None):
        S = self._shoulder(side)
        pred = self._predict(side, S, E, Mh)
        reasons, metrics = self._physical(side, S, E, Mh, pred)
        if reasons:
            raise ArmFitError('Native record refused: ' + repr(reasons))
        reasons, _, motion = self._motion(side, S, E, Mh, pred, metrics, previous)
        if reasons:
            raise ArmFitError('Continuous native record refused: ' + repr(reasons))
        row = dict(base or {})
        row.update({n: metrics[n] for n in ('supination', 'extension', 'deviation_radial')})
        row.update(side=side, shoulder=list(S), elbow=list(E), wrist=list(Mh.translation),
                   target_hand_matrix=[list(r) for r in Mh], native_physical=metrics,
                   motion_review=motion,
                   elbow_flexion=180.0 - math.degrees((S - E).angle(Mh.translation - E)),
                   unwrapped_total_twist_deg=math.degrees(pred['total_twist_rad']),
                   world_quaternions={n: list(M.to_quaternion().normalized()) for n, M in pred['world'].items()},
                   native_basis_quaternions={n: list(M.to_quaternion().normalized()) for n, M in pred['basis'].items()},
                   rotation_delta_quaternions={})
        for n, q in row['world_quaternions'].items():
            if previous is not None:
                Q, old = Quaternion(q), Quaternion(previous['world_quaternions'][n])
                Q.make_compatible(old)
                row['world_quaternions'][n] = list(Q)
                row['rotation_delta_quaternions'][n] = list((Q @ old.inverted()).normalized())
        row['upperarm_quaternion'] = row['world_quaternions']['upperarm_' + side]
        row['upperarm_rotation_delta_quaternion'] = row['rotation_delta_quaternions'].get('upperarm_' + side)
        row['source_hinge'] = 'original_bent_LEFT_rest_plane' if side == 'l' else 'unchanged_original_RIGHT_axis'
        row['guard_policy_sha256'] = self.guard.policy_receipt()['policy_sha256']
        return row

    def capture(self, side, Mh, E=None, *, t=None):
        """Seed a NEW take from the exact reviewed live arm, without refitting.

        Fails if live native rotations do not match the original-rest apply
        construction. Thus a guard-passing arbitrary trial is not a seed-neutral
        calibration or permission to silently reset continuity mid-take.
        """
        self._verify()
        if side in self._committed_rows:
            raise ArmFitError('Motion side already seeded; explicit new take required')
        Mh = Matrix(Mh)
        E = Vector(E) if E is not None else (self.W @ self.pb['lowerarm_' + side].matrix).translation.copy()
        row = self._record(side, Mh, E)
        pred = self._predict(side, Vector(row['shoulder']), E, Mh)
        report = self.guard.audit(self.rig)
        failures = [f for f in report['failures'] if f.get('side') == side or 'side' not in f]
        if failures:
            raise ArmFitError('Seed side/structure refused: ' + repr(failures))
        for n, M in pred['world'].items():
            actual = self.W @ self.pb[n].matrix
            if (actual.translation - M.translation).length > 3e-5 or _qangle(actual.to_quaternion(), M.to_quaternion()) > .002:
                raise ArmFitError('Seed differs from true native arm construction: ' + n)
        row['held_exact_reviewed_pose'] = True
        if t is not None:
            row['t'] = float(t)
        self.previous_applied_twist[side] = pred['total_twist_rad']
        self._committed_rows[side] = copy.deepcopy(row)
        return row

    def _connected_rescue(self, side, Mh, Eguide, previous, coarse_refusal):
        """Bounded fine sampling when legacy +/-5-degree grid is EMPTY.

        This fixes a search-resolution gap, not an anatomical exception. Test
        only quarter-degree poles within +/-5 degrees of the transported prior
        pole and guide (at most82 samples). Every original reach, wrist, thumb,
        source-native, point-clearance and temporal refusal still applies.
        """
        S, Wr = self._shoulder(side), Mh.translation.copy()
        C, radius, axis = self._circle(side, S, Wr)
        old_E = Vector(previous['elbow'])
        v = old_E - C
        v -= axis * v.dot(axis)
        if v.length < 1e-8:
            raise ArmFitError('Singular prior elbow circle; connected rescue refused')
        v.normalize()
        w = axis.cross(v).normalized()
        g = Eguide - C
        g -= axis * g.dot(axis)
        guide_phi = math.degrees(math.atan2(g.dot(w), g.dot(v))) if g.length > 1e-8 else 0.0
        shaft = ((Mh @ self.grip_rel_inv[side]).to_3x3() @ Vector((0, 0, 1))).normalized()
        flex = 180.0 - math.degrees((S - old_E).angle(Wr - old_E))
        # Compute flex from the NEW fixed-length triangle, not previous E.
        La, Lb = self.lengths[side]
        cosine = (La * La + Lb * Lb - (Wr - S).length_squared) / (2 * La * Lb)
        flex = 180.0 - math.degrees(math.acos(max(-1.0, min(1.0, cosine))))
        low, high = self.bounds[side]['elbow_flexion']
        if not low <= flex <= high:
            raise ArmFitError('Connected rescue elbow flexion outside unchanged bounds')
        seen, rejected, best = set(), {}, None
        prior_Q = Quaternion(previous['upperarm_quaternion']).normalized()
        old_delta = previous.get('upperarm_rotation_delta_quaternion')
        forecast = Quaternion(old_delta) @ prior_Q if old_delta is not None else prior_Q
        for center in (0.0, guide_phi):
            for i in range(-20, 21):
                phi = legacy._angle_difference(center + i * .25, 0.0)
                if round(phi, 6) in seen:
                    continue
                seen.add(round(phi, 6))
                E = C + radius * (v * math.cos(math.radians(phi)) + w * math.sin(math.radians(phi)))
                reason = None
                if abs(phi) > self.max_swivel_jump_deg:
                    reason = 'swivel_jump'
                elif (E - old_E).length > self.max_elbow_step_m:
                    reason = 'elbow_step'
                dc = wrist_decomp(side, S, E, Wr, Mh.to_3x3(), self.axes[side], shaft)
                if dc is None:
                    reason = reason or 'singular_wrist'
                else:
                    for name in ('supination', 'extension', 'deviation_radial'):
                        lo, hi = self.bounds[side][name]
                        margin = float(getattr(self, 'selection_interior_margin_deg', 0.0))
                        if not math.isfinite(dc[name]) or not lo + margin <= dc[name] <= hi - margin:
                            reason = reason or name
                    if dc['thumb_to_blade'] < .2:
                        reason = reason or 'thumb_direction'
                if not reason:
                    distances, extra_cost, reason = self._clearance_row(side, S, E, Wr)
                if reason:
                    rejected[reason] = rejected.get(reason, 0) + 1
                    continue
                Q = self.upper_quaternion(side, S, E, Wr)
                Q.make_compatible(prior_Q)
                step = _qangle(Q, prior_Q)
                prediction = _qangle(Q, forecast)
                cost = self.guide_weight * ((E - Eguide).length / .10) ** 2
                cost += ((E - old_E).length / .045) ** 2 + extra_cost
                cost += .85 * (step / 5) ** 2 + (.5 * (prediction / 3) ** 2 if old_delta is not None else 0)
                for name, scale in (('supination', 15), ('extension', 15), ('deviation_radial', 10)):
                    cost += .15 * (legacy._angle_difference(dc[name], self.baseline[side][name]) / scale) ** 2
                    cost += .25 * (legacy._angle_difference(dc[name], previous[name]) / 12) ** 2
                    lo, hi = self.bounds[side][name]
                    interior = min(dc[name] - lo, hi - dc[name])
                    cost += .75 * (max(0, 2 - interior) / 2) ** 2
                if best is None or cost < best[0]:
                    best = (cost, E, dc, phi, distances, Q, step, prediction)
        if best is None:
            raise ArmFitError(str(coarse_refusal) + '; bounded connected .25-degree rescue also refused ' + repr(rejected))
        cost, E, dc, phi, distances, Q, step, prediction = best
        row = dict(dc)
        row.update(side=side, elbow=list(E), shoulder=list(S), wrist=list(Wr),
                   elbow_flexion=flex, swivel_delta_deg=phi, cost=cost,
                   upperarm_quaternion=list(Q), upperarm_rotation_step_deg=step,
                   upperarm_rotation_prediction_error_deg=prediction,
                   upperarm_rotation_delta_quaternion=list((Q @ prior_Q.inverted()).normalized()),
                   candidate_count=len(seen), full_circle_fallback=False,
                   bounded_connected_fine_rescue=True, fine_rescue_step_deg=.25,
                   fine_rescue_half_width_deg=5.0, coarse_refusal=str(coarse_refusal),
                   rejections=rejected, clearance_m=distances,
                   clearance_status='checked' if self.clearance is not None else 'not_checked',
                   reach_error_m=0.0, elbow_step_m=(E - old_E).length)
        return E, row

    def solve(self, side, Mh, Eguide, previous=None):
        self._verify()
        if previous is None and side in self._committed_rows:
            raise ArmFitError('Missing prior row for an already seeded motion side')
        if previous is not None and not isinstance(previous, dict):
            raise ArmFitError('Complete previous row required; elbow-only history cannot protect wrist twist')
        self._active_target = (Matrix(Mh), previous)
        try:
            # Repeated identical targets must not drift toward a task preference.
            # Recheck CURRENT side/torso/equipment point gates before reuse.
            Mh, Eguide = Matrix(Mh), Vector(Eguide)
            if previous is not None and previous.get('target_hand_matrix') is not None:
                old_target = Matrix(previous['target_hand_matrix'])
                target_error = max(abs(Mh[i][j] - old_target[i][j]) for i in range(4) for j in range(4))
                S, old_E = self._shoulder(side), Vector(previous['elbow'])
                if target_error < 1e-7 and (S - Vector(previous['shoulder'])).length < 1e-7:
                    if (Eguide - Vector(previous.get('elbow_guide', previous['elbow']))).length < 1e-7:
                        _, _, refusal = self._clearance_row(side, S, old_E, Mh.translation)
                        if refusal is None:
                            row = self._record(side, Mh, old_E, previous, previous)
                            row['held_exact_reviewed_pose'] = True
                            row['elbow_guide'] = list(Eguide)
                            return old_E, row
            try:
                E, row = super().solve(side, Mh, Eguide, previous)
            except ArmFitError as refusal:
                if previous is None or 'no anatomical continuous elbow' not in str(refusal):
                    raise
                E, row = self._connected_rescue(side, Mh, Eguide, previous, refusal)
            row = self._record(side, Mh, E, previous, row)
            row['elbow_guide'] = list(Eguide)
            return E, row
        finally:
            self._active_target = None

    def apply(self, side, Mh, E):
        """Transactional true native LEFT / unchanged RIGHT, full target fixed."""
        self._verify()
        names = tuple(n + side for n in ('upperarm_', 'lowerarm_', 'hand_'))
        # Preserve native channels, not just a matrix that Blender decomposes
        # again on rollback. Even a refusal before mutation must not round-trip
        # the previous quaternion/Euler controls and introduce float drift.
        saved = {n: {'location': self.pb[n].location.copy(),
                     'rotation_mode': self.pb[n].rotation_mode,
                     'quaternion': self.pb[n].rotation_quaternion.copy(),
                     'euler': self.pb[n].rotation_euler.copy(),
                     'axis_angle': tuple(self.pb[n].rotation_axis_angle),
                     'scale': self.pb[n].scale.copy()} for n in names}
        twist_state = dict(self.previous_applied_twist)
        mutated = False
        try:
            Mh, E = Matrix(Mh), Vector(E)
            S = self._shoulder(side)
            self._circle(side, S, Mh.translation)
            for actual, length in zip(((E - S).length, (Mh.translation - E).length), self.lengths[side]):
                if abs(actual - length) > 2e-5:
                    raise ArmFitError('Elbow off original fixed-length circle')
            pred = self._predict(side, S, E, Mh)
            reasons, _ = self._physical(side, S, E, Mh, pred)
            if reasons:
                raise ArmFitError('Native physical refusal: ' + repr(reasons))
            record = self._record(side, Mh, E, self._committed_rows.get(side))
            for n in names:
                mutated = True
                self.pb[n].matrix = self.W.inverted() @ pred['world'][n]
                bpy.context.view_layer.update()
            report = self.guard.audit(self.rig)
            failures = [f for f in report['failures'] if f.get('side') == side or 'side' not in f]
            if failures:
                raise ArmFitError('Actual native side/structure refusal: ' + repr(failures))
            actual = self.W @ self.pb['hand_' + side].matrix
            error, angle = (actual.translation - Mh.translation).length, _qangle(actual.to_quaternion(), Mh.to_quaternion())
            if error > 3e-5 or math.radians(angle) > 3e-5:
                raise ArmFitError('Full immutable hand target detached')
            for n in names:
                if _qangle((self.W @ self.pb[n].matrix).to_quaternion(), pred['world'][n].to_quaternion()) > .002:
                    raise ArmFitError('Analytic/native orientation mismatch: ' + n)
            self.previous_applied_twist[side] = pred['total_twist_rad']
            self._committed_rows[side] = record
            return {'hand_position_error_m': error, 'hand_rotation_error_deg': angle,
                    'native_side_guard_passed': True, 'other_side_not_checked': True,
                    'policy_sha256': report['policy_sha256']}
        except Exception:
            if mutated:
                for n, values in saved.items():
                    p = self.pb[n]
                    p.rotation_mode = values['rotation_mode']
                    p.location = values['location']
                    p.rotation_quaternion = values['quaternion']
                    p.rotation_euler = values['euler']
                    p.rotation_axis_angle = values['axis_angle']
                    p.scale = values['scale']
            self.previous_applied_twist.clear()
            self.previous_applied_twist.update(twist_state)
            bpy.context.view_layer.update()
            raise

    def receipt(self):
        self._verify()
        return {'schema': 'hoplite_r36_native_left_solver/1', 'source_key_content_sha256': self._source_key_sha,
                'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'physical_policy': self.guard.policy_receipt(), 'continuity_review_targets': dict(self.continuity),
                'source_only_initialization': True, 'scene_load_or_save': False,
                'finger_or_contact_controller': False,
                'limitations': ['Solver point clearance is not actual mesh clearance.',
                                'No saved half-frame or final motion review performed by this module.',
                                'Caller must audit both sides, feet, shield, assets and equipped geometry before key/save.']}
