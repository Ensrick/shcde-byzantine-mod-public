"""Fixed-grip two-link arm fitting for the approved Hoplite p14 checkpoint.

Importing this module neither loads nor saves a scene. The caller supplies the
loaded rig and p14_key.json dictionary, authors the body/tool trajectory, and
keeps every finger basis unchanged. All positions and hand matrices below are
WORLD-space. ``solve`` searches elbow swivel only; it cannot change a grasp.

Typical use::

    solver = ArmSolver(rig, p14_key, clearance=clearance_callback)
    Mh = shovel.matrix_world @ solver.grip_rel[side]
    E, row = solver.solve(side, Mh, elbow_guide, previous=previous_row)
    solver.apply(side, Mh, E)

The optional clearance callback receives (side, shoulder, elbow, wrist) and
returns a signed distance in metres, or a dictionary of named signed distances.
It must reflect the CURRENT posed torso/back shield. These point distances do
not replace final evaluated mesh review. Omitted clearance remains not_checked.
"""

import math

import bpy
from mathutils import Matrix, Quaternion, Vector


class ArmFitError(ValueError):
    """The authored body/tool target has no safe continuous arm solution."""


def hand_axes(rig, side):
    """Original R20 anatomical finger/radial/palm axes in hand-bone space."""
    inv = rig.data.bones['hand_' + side].matrix_local.inverted()
    f = (inv @ rig.data.bones['middle_01_' + side].head_local).normalized()
    r = ((inv @ rig.data.bones['index_01_' + side].head_local)
         - (inv @ rig.data.bones['pinky_01_' + side].head_local))
    r = (r - f * r.dot(f)).normalized()
    return f, r, f.cross(r) if side == 'l' else r.cross(f)


def wrist_decomp(side, S, E, Wr, Rh, axes, shaft_axis=None):
    """R20 geometric wrist measures; rest wrist offsets are not human angles."""
    a = (Wr - E).normalized()
    se = S - E
    fd = se - a * se.dot(a)
    if fd.length < 1e-8:
        return None
    fd.normalize()
    h = se.cross(Wr - E).normalized()
    n0 = -h if side == 'l' else h
    f, r, n = [(Rh @ v).normalized() for v in axes]
    npj = n - a * n.dot(a)
    if npj.length < 1e-8:
        return None
    ps = math.degrees(math.atan2(npj.dot(fd), npj.dot(n0)))
    n1 = n0 * math.cos(math.radians(ps)) + fd * math.sin(math.radians(ps))
    r1 = n1.cross(a) if side == 'l' else a.cross(n1)
    ext = math.degrees(math.asin(max(-1.0, min(1.0, -f.dot(n1)))))
    dev = math.degrees(math.asin(max(-1.0, min(1.0, f.dot(r1)))))
    return {
        'supination': ps,
        'extension': ext,
        'deviation_radial': dev,
        'palm_up': n.z,
        'thumb_to_blade': r.dot(shaft_axis) if shaft_axis is not None else None,
    }


def _angle_difference(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def _quaternion_angle_deg(a, b):
    """Shortest physical angle, independent of quaternion hemisphere."""
    q = (Quaternion(a) @ Quaternion(b).inverted()).normalized()
    return math.degrees(2.0 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))


def _key_pose_matrices(rig, basis):
    """Rest-aware FK of the supplied checkpoint without touching the live pose."""
    result = {}

    def visit(bone):
        if bone.name not in result:
            local = Matrix(basis[bone.name])
            if bone.parent:
                parent = visit(bone.parent)
                result[bone.name] = bone.convert_local_to_pose(
                    local, bone.matrix_local,
                    parent_matrix=parent,
                    parent_matrix_local=bone.parent.matrix_local)
            else:
                result[bone.name] = bone.convert_local_to_pose(local, bone.matrix_local)
        return result[bone.name]

    for bone in rig.data.bones:
        visit(bone)
    return result


class ArmSolver:
    """A fixed-contact elbow solver with explicit anatomical/continuity gates.

    Bounds are frozen at construction, independent of fitted trial poses. The
    defaults retain R20's tucked-left-arm ranges and the right 35-degree ulnar
    allowance used to create p14. A supplied narrower bound admits only the
    approved baseline plus ``baseline_tolerance_deg``; no later trial expands it.
    """

    DEFAULT_BOUNDS = {
        'l': {'supination': (30.0, 95.0), 'extension': (0.0, 55.0),
              'deviation_radial': (-35.0, 20.0), 'elbow_flexion': (3.0, 150.0)},
        'r': {'supination': (-80.0, 95.0), 'extension': (-55.0, 65.0),
              'deviation_radial': (-35.0, 20.0), 'elbow_flexion': (3.0, 150.0)},
    }

    def __init__(self, rig, p14_key, clearance=None, *, bounds=None,
                 baseline_tolerance_deg=0.5, minimum_clearance=0.0,
                 preferred_clearance=0.035, max_swivel_jump_deg=90.0,
                 max_elbow_step_m=0.12):
        self.rig = rig
        self.pb = rig.pose.bones
        self.W = rig.matrix_world.copy()
        scales = self.W.to_scale()
        if min(scales) <= 0.0 or max(scales) - min(scales) > 1e-5:
            raise ArmFitError('ArmSolver requires a positive uniform rig scale')
        self.axes = {s: hand_axes(rig, s) for s in 'lr'}
        self.grip_rel = {s: Matrix(p14_key['hand_rel'][s]) for s in 'lr'}
        self.grip_rel_inv = {s: m.inverted() for s, m in self.grip_rel.items()}
        self.clearance = clearance
        self.guide_weight = 1.0
        # Unwrap the projected total twist before sharing it with the forearm.
        # A +/-pi crossing must not flip the half-twist bone by 180 degrees.
        self.previous_applied_twist = {}
        self.minimum_clearance = minimum_clearance
        # A preferred distance is a soft anticipation cost, never a replacement
        # for the independent hard minimum. The caller may update named targets
        # along its path without changing the frozen anatomical bounds.
        self.preferred_clearance = (dict(preferred_clearance)
                                    if isinstance(preferred_clearance, dict)
                                    else float(preferred_clearance))
        self.max_swivel_jump_deg = float(max_swivel_jump_deg)
        self.max_elbow_step_m = float(max_elbow_step_m)
        self.lengths = {}
        self.baseline = {}
        self.baseline_elbow = {}
        self.bounds = {}
        self.upper_rest_frame_inv = {}
        self.baseline_upper_quaternion = {}
        source_pose = _key_pose_matrices(rig, p14_key['basis'])
        for side in 'lr':
            up, lo, en = ('upperarm_' + side, 'lowerarm_' + side, 'hand_' + side)
            bl = rig.data.bones
            La = (self.W @ bl[lo].head_local - self.W @ bl[up].head_local).length
            Lb = (self.W @ bl[en].head_local - self.W @ bl[lo].head_local).length
            self.lengths[side] = (La, Lb)
            rest_rotation = (self.W @ bl[up].matrix_local).to_3x3().normalized()
            rest_axis = (rest_rotation.inverted()
                         @ (self.W @ bl[lo].head_local - self.W @ bl[up].head_local)).normalized()
            rest_hinge = rest_rotation.inverted() @ Vector((0, 0, 1 if side == 'l' else -1))
            rest_hinge = (rest_hinge - rest_axis * rest_hinge.dot(rest_axis)).normalized()
            # apply() aligns upper-arm direction and this calibrated native hinge
            # plane. This frame reconstructs that complete orientation directly,
            # without applying any trial bone pose or choosing another hand roll.
            # The inverse of the orthonormal column frame is its row frame.
            self.upper_rest_frame_inv[side] = Matrix(
                (rest_axis, rest_hinge, rest_axis.cross(rest_hinge)))
            S, E, Wr = [(self.W @ source_pose[n]).translation for n in (up, lo, en)]
            self.baseline_upper_quaternion[side] = self.upper_quaternion(side, S, E, Wr)
            Mh = Matrix(p14_key['shovel']) @ self.grip_rel[side]
            shaft = Matrix(p14_key['shovel']).to_3x3() @ Vector((0, 0, 1))
            dc = wrist_decomp(side, S, E, Wr, Mh.to_3x3(), self.axes[side], shaft)
            if dc is None:
                raise ArmFitError('Singular approved baseline arm: ' + side)
            dc['elbow_flexion'] = 180.0 - math.degrees((S - E).angle(Wr - E))
            self.baseline[side] = dc
            self.baseline_elbow[side] = E.copy()
            supplied = (bounds or {}).get(side, {})
            self.bounds[side] = {}
            for name, default in self.DEFAULT_BOUNDS[side].items():
                low, high = map(float, supplied.get(name, default))
                if not all(math.isfinite(v) for v in (low, high)) or low > high:
                    raise ValueError('Invalid arm bound: ' + side + '/' + name)
                # The sole exception comes from the preserved p14, never a fit.
                value = dc[name]
                if value < low:
                    low = value - baseline_tolerance_deg
                if value > high:
                    high = value + baseline_tolerance_deg
                self.bounds[side][name] = (low, high)

    def _shoulder(self, side):
        bpy.context.view_layer.update()
        return (self.W @ self.pb['upperarm_' + side].matrix).translation.copy()

    def upper_quaternion(self, side, S, E, Wr):
        """Predict apply()'s complete upper-arm WORLD rotation analytically.

        The upper arm follows both its shoulder/elbow direction and the physical
        elbow hinge plane. Elbow translation alone misses a sudden hinge twist.
        """
        direction = (Vector(E) - Vector(S)).normalized()
        hinge = (Vector(S) - Vector(E)).cross(Vector(Wr) - Vector(E))
        if hinge.length < 1e-9:
            raise ArmFitError('Singular native upper-arm hinge: ' + side)
        hinge.normalize()
        frame = Matrix((direction, hinge, direction.cross(hinge))).transposed()
        return (frame @ self.upper_rest_frame_inv[side]).to_quaternion().normalized()

    def _circle(self, side, S, Wr):
        La, Lb = self.lengths[side]
        delta = Wr - S
        d = delta.length
        if not abs(La - Lb) + 1e-6 < d < La + Lb - 1e-6:
            raise ArmFitError('%s arm target unreachable: %.6f m, lengths %.6f + %.6f'
                              % (side, d, La, Lb))
        u = delta / d
        x = (La * La + d * d - Lb * Lb) / (2.0 * d)
        radius2 = La * La - x * x
        if radius2 <= 0.0:
            raise ArmFitError('Degenerate elbow circle: ' + side)
        return S + u * x, math.sqrt(radius2), u

    def _clearance_row(self, side, S, E, Wr):
        if self.clearance is None:
            return {}, 0.0, None
        raw = self.clearance(side, S, E, Wr)
        distances = raw if isinstance(raw, dict) else {'arm': raw}
        if not distances:
            return {}, 0.0, 'empty_clearance'
        distances = {str(n): float(v) for n, v in distances.items()}
        if not all(math.isfinite(v) for v in distances.values()):
            return distances, 0.0, 'nonfinite_clearance'
        penalty = 0.0
        for name, value in distances.items():
            minimum = (self.minimum_clearance.get(name, 0.0)
                       if isinstance(self.minimum_clearance, dict)
                       else self.minimum_clearance)
            if value < minimum:
                return distances, 0.0, 'clearance_' + name
            preferred = (float(self.preferred_clearance.get(name, minimum))
                         if isinstance(self.preferred_clearance, dict)
                         else float(self.preferred_clearance))
            if not math.isfinite(preferred):
                return distances, 0.0, 'nonfinite_preferred_clearance'
            penalty += (max(0.0, preferred - value) / 0.025) ** 2
        return distances, 0.2 * penalty, None

    def solve(self, side, Mh, Eguide, previous=None):
        """Return (world elbow, diagnostic row), or reject the authored target.

        ``previous`` may be the prior diagnostic row, a world elbow Vector, or
        None. The row carries prior anatomical measurements for extra temporal
        scoring. The solver never applies trial poses or alters ``Mh``.
        """
        if side not in 'lr' or len(side) != 1:
            raise ValueError('side must be l or r')
        Mh = Matrix(Mh)
        Eguide = Vector(Eguide)
        S = self._shoulder(side)
        Wr = Mh.translation.copy()
        C, radius, u = self._circle(side, S, Wr)
        previous_row = previous if isinstance(previous, dict) else None
        previous_E = (Vector(previous['elbow']) if previous_row is not None
                      else Vector(previous) if previous is not None else None)
        previous_upper = None
        previous_delta = None
        if previous_row is not None:
            if 'upperarm_quaternion' in previous_row:
                previous_upper = Quaternion(previous_row['upperarm_quaternion']).normalized()
            elif all(name in previous_row for name in ('shoulder', 'elbow', 'wrist')):
                # Existing caller receipts remain usable across this extension.
                previous_upper = self.upper_quaternion(
                    side, previous_row['shoulder'], previous_row['elbow'], previous_row['wrist'])
            if previous_row.get('upperarm_rotation_delta_quaternion') is not None:
                previous_delta = Quaternion(previous_row['upperarm_rotation_delta_quaternion']).normalized()
        elif previous is None:
            previous_upper = self.baseline_upper_quaternion[side].copy()
        predicted_upper = (previous_delta @ previous_upper
                           if previous_delta is not None and previous_upper is not None
                           else previous_upper)
        reference = previous_E if previous_E is not None else Eguide
        v = reference - C
        v -= u * v.dot(u)
        if v.length < 1e-8:
            v = Eguide - C
            v -= u * v.dot(u)
        if v.length < 1e-8:
            axis = min((Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))),
                       key=lambda a: abs(a.dot(u)))
            v = axis - u * axis.dot(u)
        v.normalize()
        w = u.cross(v).normalized()
        tool = Mh @ self.grip_rel_inv[side]
        shaft = (tool.to_3x3() @ Vector((0, 0, 1))).normalized()
        flex = 180.0 - math.degrees(math.acos(max(-1.0, min(1.0,
            (self.lengths[side][0] ** 2 + self.lengths[side][1] ** 2 - (Wr - S).length_squared)
            / (2.0 * self.lengths[side][0] * self.lengths[side][1])))))
        low, high = self.bounds[side]['elbow_flexion']
        if not low <= flex <= high:
            raise ArmFitError('%s elbow flexion %.3f outside [%.3f, %.3f]'
                              % (side, flex, low, high))
        rejected = {}
        seen = set()
        best = None
        tested = 0

        def candidate(phi):
            nonlocal best, tested
            phi = _angle_difference(float(phi), 0.0)
            rounded = round(phi, 6)
            if rounded in seen:
                return
            seen.add(rounded)
            tested += 1
            E = C + radius * (v * math.cos(math.radians(phi))
                              + w * math.sin(math.radians(phi)))
            reason = None
            if previous_E is not None and abs(phi) > self.max_swivel_jump_deg:
                reason = 'swivel_jump'
            elif previous_E is not None and (E - previous_E).length > self.max_elbow_step_m:
                reason = 'elbow_step'
            dc = wrist_decomp(side, S, E, Wr, Mh.to_3x3(), self.axes[side], shaft)
            if dc is None:
                reason = reason or 'singular_wrist'
            if dc is not None:
                for name in ('supination', 'extension', 'deviation_radial'):
                    low_, high_ = self.bounds[side][name]
                    if not math.isfinite(dc[name]) or not low_ <= dc[name] <= high_:
                        reason = reason or name
                # Radial/thumb direction is fixed by the source transform. A
                # negative result indicates a bad caller transform, not permission
                # for this solver to roll/reverse the grip.
                if dc['thumb_to_blade'] < 0.2:
                    reason = reason or 'thumb_direction'
            if reason:
                rejected[reason] = rejected.get(reason, 0) + 1
                return
            distances, clearance_cost, reason = self._clearance_row(side, S, E, Wr)
            if reason:
                rejected[reason] = rejected.get(reason, 0) + 1
                return
            guide_cost = self.guide_weight * ((E - Eguide).length / 0.10) ** 2
            continuity_cost = 0.0
            if previous_E is not None:
                continuity_cost += ((E - previous_E).length / 0.045) ** 2
            for name, scale in (('supination', 15.0), ('extension', 15.0), ('deviation_radial', 10.0)):
                continuity_cost += 0.15 * (_angle_difference(dc[name], self.baseline[side][name]) / scale) ** 2
                if previous_row is not None and name in previous_row:
                    continuity_cost += 0.25 * (_angle_difference(dc[name], previous_row[name]) / 12.0) ** 2
            upper_q = self.upper_quaternion(side, S, E, Wr)
            rotation_cost = 0.0
            rotation_step = None
            rotation_prediction_error = None
            if previous_upper is not None:
                upper_q.make_compatible(previous_upper)
                rotation_step = _quaternion_angle_deg(upper_q, previous_upper)
                rotation_cost += 0.85 * (rotation_step / 5.0) ** 2
                if previous_delta is not None:
                    rotation_prediction_error = _quaternion_angle_deg(upper_q, predicted_upper)
                    rotation_cost += 0.5 * (rotation_prediction_error / 3.0) ** 2
            # Prefer a small interpolation margin inside unchanged hard bounds.
            # This affects elbow swivel selection only; it never changes a hand,
            # source neutral, wrist range or native limb length.
            boundary_cost = 0.0
            for name in ('supination', 'extension', 'deviation_radial'):
                low_, high_ = self.bounds[side][name]
                margin = min(dc[name] - low_, high_ - dc[name])
                boundary_cost += 0.75 * (max(0.0, 2.0 - margin) / 2.0) ** 2
            cost = guide_cost + continuity_cost + clearance_cost + rotation_cost + boundary_cost
            if best is None or cost < best[0]:
                best = (cost, E, dc, phi, distances,
                        {'guide': guide_cost, 'continuity': continuity_cost,
                         'clearance': clearance_cost, 'upper_rotation': rotation_cost,
                         'wrist_boundary_margin': boundary_cost},
                        upper_q, rotation_step, rotation_prediction_error)

        # Transport the previous elbow onto the new circle: zero means no swivel
        # change. Also test the exact guide direction before coarse refinement.
        g = Eguide - C
        g -= u * g.dot(u)
        guide_phi = math.degrees(math.atan2(g.dot(w), g.dot(v))) if g.length > 1e-8 else 0.0
        candidate(0.0)
        candidate(guide_phi)
        for phi in range(-60, 61, 5):
            candidate(phi)
        fallback = best is None
        if fallback:
            for phi in range(-180, 180, 5):
                candidate(phi)
        if best is None:
            raise ArmFitError('%s: no anatomical continuous elbow; rejected %r' % (side, rejected))
        center_phi = best[3]
        for offset in range(-5, 6):
            candidate(center_phi + offset)
        center_phi = best[3]
        for offset in range(-4, 5):
            candidate(center_phi + offset * 0.25)
        # Resolve the local minimum below the old quarter-degree swivel grid.
        # Every probe still passes the exact reach/anatomy/contact clearances;
        # there is no post-fit pose blending that could detach either hand.
        for radius_deg in (0.25, 0.05, 0.01):
            center_phi = best[3]
            for offset in range(-4, 5):
                candidate(center_phi + offset * radius_deg / 4.0)
        cost, E, dc, phi, distances, components, upper_q, rotation_step, prediction_error = best
        delta_q = (upper_q @ previous_upper.inverted()).normalized() if previous_upper is not None else None
        if delta_q is not None and delta_q.w < 0:
            delta_q.negate()
        row = dict(dc)
        row.update({
            'side': side, 'elbow': list(E), 'shoulder': list(S), 'wrist': list(Wr),
            'elbow_flexion': flex, 'swivel_delta_deg': phi, 'cost': cost,
            'upperarm_quaternion': list(upper_q),
            'upperarm_rotation_delta_quaternion': list(delta_q) if delta_q is not None else None,
            'upperarm_rotation_step_deg': rotation_step,
            'upperarm_rotation_prediction_error_deg': prediction_error,
            'cost_components': components, 'candidate_count': tested,
            'full_circle_fallback': fallback, 'rejections': rejected,
            'clearance_m': distances,
            'clearance_status': 'checked' if self.clearance is not None else 'not_checked',
            'reach_error_m': 0.0,
            'elbow_step_m': (E - previous_E).length if previous_E is not None else None,
        })
        return E, row

    def _heads(self, names):
        bpy.context.view_layer.update()
        return {n: (self.W @ self.pb[n].matrix).translation.copy() for n in names}

    def _rotate_world(self, name, R, pivot):
        M = self.W @ self.pb[name].matrix
        self.pb[name].matrix = self.W.inverted() @ (
            Matrix.Translation(pivot) @ R.to_4x4() @ Matrix.Translation(-pivot) @ M)
        bpy.context.view_layer.update()

    def apply(self, side, Mh, E):
        """Apply the approved R20 arm construction with fixed half-twist sharing.

        Only the three arm bone poses change; fingers, geometry, weights, rest
        bones and equipment are untouched. The caller controls the shovel.
        """
        names = ('upperarm_' + side, 'lowerarm_' + side, 'hand_' + side)
        saved = {n: self.pb[n].matrix_basis.copy() for n in names}
        try:
            return self._apply_pose(side, Mh, E)
        except Exception:
            for name in names:
                self.pb[name].matrix_basis = saved[name]
            bpy.context.view_layer.update()
            raise

    def _apply_pose(self, side, Mh, E):
        up, lo, en = 'upperarm_' + side, 'lowerarm_' + side, 'hand_' + side
        Mh, E = Matrix(Mh), Vector(E)
        S = self._shoulder(side)
        self._circle(side, S, Mh.translation)  # strict reach; no clamping
        La, Lb = self.lengths[side]
        if abs((E - S).length - La) > 2e-5 or abs((Mh.translation - E).length - Lb) > 2e-5:
            raise ArmFitError('Elbow is not on the fixed-length arm circle: ' + side)
        shaft = ((Mh @ self.grip_rel_inv[side]).to_3x3() @ Vector((0, 0, 1))).normalized()
        anatomy = wrist_decomp(side, S, E, Mh.translation, Mh.to_3x3(), self.axes[side], shaft)
        if anatomy is None:
            raise ArmFitError('Singular arm cannot be applied: ' + side)
        anatomy['elbow_flexion'] = 180.0 - math.degrees((S - E).angle(Mh.translation - E))
        for name, (low, high) in self.bounds[side].items():
            if not low <= anatomy[name] <= high:
                raise ArmFitError('%s %s cannot be applied: %.6f outside [%.6f, %.6f]'
                                  % (side, name, anatomy[name], low, high))
        for name in (up, lo, en):
            self.pb[name].matrix_basis = Matrix()
        h0 = self._heads([up, lo, en])
        S, E0 = h0[up], h0[lo]
        Wr = Mh.translation
        self._rotate_world(up, (E0 - S).rotation_difference(E - S).to_matrix(), S)
        Rrest = (self.W @ self.rig.data.bones[up].matrix_local).to_3x3().normalized()
        hcur = ((self.W @ self.pb[up].matrix).to_3x3().normalized()
                @ (Rrest.inverted() @ Vector((0, 0, 1 if side == 'l' else -1))))
        hwant = (S - E).cross(Wr - E).normalized()
        ax = (E - S).normalized()
        c1 = (hcur - ax * hcur.dot(ax)).normalized()
        c2 = (hwant - ax * hwant.dot(ax)).normalized()
        ang = math.atan2(c1.cross(c2).dot(ax), c1.dot(c2))
        self._rotate_world(up, Matrix.Rotation(ang, 3, ax), S)
        h = self._heads([lo, en])
        self._rotate_world(lo, (h[en] - h[lo]).rotation_difference(Wr - h[lo]).to_matrix(), h[lo])
        h = self._heads([lo, en])
        fa = (h[en] - h[lo]).normalized()
        q = (Mh.to_3x3() @ (self.W @ self.pb[en].matrix).to_3x3().inverted()).to_quaternion()
        # Signed projected quaternion gives the shortest twist directly. The
        # q and -q representations result in the same wrapped signed angle.
        projection = Vector((q.x, q.y, q.z)).dot(fa)
        if abs(q.w) + abs(projection) > 1e-10:
            twist = 2.0 * math.atan2(projection, q.w)
            twist = (twist + math.pi) % (2.0 * math.pi) - math.pi
            if side in self.previous_applied_twist:
                previous_twist = self.previous_applied_twist[side]
                twist += 2.0 * math.pi * round((previous_twist - twist) / (2.0 * math.pi))
            self.previous_applied_twist[side] = twist
            self._rotate_world(lo, Matrix.Rotation(twist * 0.5, 3, fa), h[lo])
        M = self.W @ self.pb[en].matrix
        newM = Mh.to_3x3().to_4x4()
        newM.translation = M.translation
        self.pb[en].matrix = self.W.inverted() @ newM
        bpy.context.view_layer.update()
        actual = self.W @ self.pb[en].matrix
        position_error = (actual.translation - Mh.translation).length
        q_error = actual.to_quaternion().rotation_difference(Mh.to_quaternion()).normalized()
        # atan2 of the quaternion vector remains accurate near zero, where
        # acos(q.w) exaggerates single-precision rounding into a false error.
        angle_error = 2.0 * math.atan2(Vector((q_error.x, q_error.y, q_error.z)).length,
                                     abs(q_error.w))
        if position_error > 3e-5 or angle_error > 3e-5:
            raise ArmFitError('%s hand did not preserve full target: %.8f m / %.8f rad'
                              % (side, position_error, angle_error))
        return {'hand_position_error_m': position_error,
                'hand_rotation_error_deg': math.degrees(angle_error)}
