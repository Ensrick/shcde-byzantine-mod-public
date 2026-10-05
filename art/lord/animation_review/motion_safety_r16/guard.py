"""Fail-closed Lord authoring guards. No motion generation or medical claim.

Use on the calibrated native controls before keying BOTH arms, then reopen and
check intermediate poses. These guards reject; they never clamp a bad target
into a different grasp or widen constraints to make it fit.
"""
import math
import json
from pathlib import Path


class MotionRejected(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise MotionRejected(reason)


def matrix_values(m):
    return tuple(v for row in m for v in row)


def constraints(pb):
    result = []
    for c in pb.constraints:
        if c.type not in ('LIMIT_ROTATION', 'LIMIT_LOCATION', 'LIMIT_SCALE'):
            continue
        props = ['name', 'type', 'mute', 'influence', 'owner_space', 'use_transform_limit']
        if c.type == 'LIMIT_ROTATION':
            props += ['euler_order'] + [f'use_limit_{a}' for a in 'xyz']
        else:
            props += [f'use_{which}_{a}' for a in 'xyz' for which in ('min', 'max')]
        props += [f'{which}_{a}' for a in 'xyz' for which in ('min', 'max')]
        result.append({p: getattr(c, p) for p in props})
    return result


class NativeGuard:
    # Conservative cadence for this slow authoring trial, not universal ROM.
    degrees_per_frame = 20.0  # 5 degrees at quarter-frame sampling, 30 fps.

    def __init__(self, rig):
        self.rig = rig
        self.names = sorted(p.name for p in rig.pose.bones
                            if p.name.startswith(('LORD_R7_', 'LORD_R8_R_')))
        require(len(self.names) >= 16, 'Native Lord controls missing')
        self.seal = {n: constraints(rig.pose.bones[n]) for n in self.names}
        for n, values in self.seal.items():
            require(len(values) == 3, f'{n}: incomplete native protection')
            require(all(not c['mute'] and c['influence'] == 1 and c['owner_space'] == 'LOCAL'
                        for c in values), f'{n}: inactive or incorrectly aligned protection')
        self.rest = {b.name: matrix_values(b.matrix_local) for b in rig.data.bones}
        self.transforms = {n: (tuple(rig.pose.bones[n].location), tuple(rig.pose.bones[n].scale))
                           for n in self.names}
        self.digits = {p.name: matrix_values(p.matrix_basis) for p in rig.pose.bones
                       if any(t in p.name.lower() for t in ('thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))}
        require(len(self.digits) == 40, 'Original forty finger poses not identified')
        # Fixed source record prevents reinitializing the guard after widening
        # constraints and treating those new values as an approved baseline.
        source = json.loads(Path(__file__).with_name('native_profile.json').read_text())
        require(source['source_sha256'] == 'a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511',
                'Unrecognized native profile authority')
        require(self.seal == source['control_constraints'], 'Initialization refuses altered native limits')
        require({n: list(v) for n,v in self.rest.items()} == source['rest'], 'Initialization refuses altered rest skeleton')
        require({n: [list(a), list(b)] for n,(a,b) in self.transforms.items()} == source['transforms'],
                'Initialization refuses altered controller location/scale')
        require({n: list(v) for n,v in self.digits.items()} == source['digits'],
                'Initialization refuses changed original fists')

    def pose(self):
        return {n: self.rig.pose.bones[n].matrix_basis.to_quaternion().copy() for n in self.names}

    def structural(self, previous=None, delta_frames=None):
        rig = self.rig
        require({b.name: matrix_values(b.matrix_local) for b in rig.data.bones} == self.rest,
                'Rest skeleton altered')
        for n, original in self.digits.items():
            current = matrix_values(rig.pose.bones[n].matrix_basis)
            require(max(abs(a-b) for a, b in zip(current, original)) < 1e-6, f'{n}: original fist changed')
        if previous is not None:
            require(delta_frames is not None and delta_frames > 0, 'Missing positive time interval')
            require(set(previous) == set(self.names), 'Incomplete previous native pose')
        for n in self.names:
            p = rig.pose.bones[n]
            require(constraints(p) == self.seal[n], f'{n}: limits changed, muted or bypassed')
            location, scale = self.transforms[n]
            require(max(abs(a-b) for a, b in zip(p.location, location)) < 1e-6,
                    f'{n}: joint translation/stretch attempted')
            require(max(abs(a-b) for a, b in zip(p.scale, scale)) < 1e-6,
                    f'{n}: joint scale/stretch attempted')
            require(p.rotation_mode == 'XYZ', f'{n}: native rotation mode changed')
            limit = next(c for c in p.constraints if c.type == 'LIMIT_ROTATION')
            for axis, value in zip('xyz', p.rotation_euler):
                require(math.isfinite(value), f'{n}: nonfinite rotation')
                require(getattr(limit, 'use_limit_'+axis), f'{n}: unprotected axis')
                require(getattr(limit, 'min_'+axis)-2e-5 <= value <= getattr(limit, 'max_'+axis)+2e-5,
                        f'{n}: raw rotation outside sealed range; visual clamping is insufficient')
            if previous is not None:
                q = p.matrix_basis.to_quaternion()
                step = math.degrees(previous[n].rotation_difference(q).angle)
                step = min(step, 360-step)
                require(step <= self.degrees_per_frame*delta_frames + .001,
                        f'{n}: abrupt native rotation ({step:.3f} degrees)')
        return self.pose()

    def attempt_pose(self, apply_pose, observe_equipment, previous, delta_frames):
        """Fit a complete pose, authorize BOTH arms before the caller keys it.

        apply_pose must only change pose controls, never constraints, rest data,
        meshes or animation keys. On failure pose transforms are restored. Any
        structural tampering invalidates the disposable scene; do not save it.
        """
        # Restore authored channels exactly. Repeated matrix_basis assignment
        # decomposes float32 matrices and can accumulate scale drift on a joint
        # whose original scale is exactly fixed. A rejected fit must not create
        # a new structural violation merely by rolling its pose back.
        before = {p.name: (p.rotation_mode, p.location.copy(), p.scale.copy(),
                           p.rotation_euler.copy(), p.rotation_quaternion.copy(),
                           tuple(p.rotation_axis_angle)) for p in self.rig.pose.bones}
        try:
            apply_pose()
            accepted = self.structural(previous, delta_frames)
            equipped_observation(observe_equipment())
            return accepted
        except Exception:
            for name, (mode, location, scale, euler, quaternion, axis_angle) in before.items():
                p = self.rig.pose.bones[name]
                p.rotation_mode = mode
                p.location = location
                p.scale = scale
                if mode == 'QUATERNION':
                    p.rotation_quaternion = quaternion
                elif mode == 'AXIS_ANGLE':
                    p.rotation_axis_angle = axis_angle
                else:
                    p.rotation_euler = euler
            raise


def equipped_observation(arms):
    """Require physical measurements, not just raw controller bounds.

    Contact fields must come from visible, evaluated nonempty actual geometry.
    No baseline exemption: an already intersecting source is not a safe pose.
    The caller must also check preservation, source fidelity, feet, body and
    full-action motion. This subset alone never certifies natural human motion.
    """
    require(set(arms) == {'l', 'r'}, 'Both arms must be checked together')
    for side, a in arms.items():
        needed = {'profiles', 'grip_roll_delta_deg', 'palm_error_mm', 'shaft_channel_deg',
                  'source_channel_limit_deg', 'regions'}
        require(needed <= a.keys(), f'{side}: missing physical check')
        m = a['profiles']
        fields = ('signed_elbow_flex_deg', 'elbow_plane_residual', 'actual_glove_to_forearm_deg',
                  'upperarm_from_down_deg', 'elbow_outside_m', 'elbow_forward_m')
        require(all(k in m and math.isfinite(m[k]) for k in fields), f'{side}: missing/nonfinite anatomy')
        require(10-.01 <= m['signed_elbow_flex_deg'] <= 140+.01, f'{side}: elbow hyperextension/fold')
        require(m['elbow_plane_residual'] <= 1e-4, f'{side}: elbow bends out of calibrated hinge')
        require(m['actual_glove_to_forearm_deg'] <= 40+.001, f'{side}: excessive wrist bend')
        require(0 <= m['upperarm_from_down_deg'] < 156, f'{side}: upper-arm elevation exceeds trial envelope')
        require(-.251 <= m['elbow_outside_m'] <= .331 and -.071 <= m['elbow_forward_m'] <= .351,
                f'{side}: elbow leaves measured body-relative trial envelope')
        for k in needed - {'profiles', 'regions'}:
            require(math.isfinite(a[k]), f'{side}: nonfinite {k}')
        require(abs(a['grip_roll_delta_deg']) <= 30, f'{side}: grasp rotation exceeds trial budget')
        require(a['palm_error_mm'] <= 4, f'{side}: lost grasp')
        require(a['shaft_channel_deg'] <= a['source_channel_limit_deg'], f'{side}: shaft crosses fist incorrectly')
        require(set(a['regions']) == {'upper_arm', 'forearm', 'bracer', 'hand'},
                f'{side}: missing actual equipped region')
        for name, region in a['regions'].items():
            require(region['triangles'] > 0 and region['visible_evaluated'] is True,
                    f'{side}/{name}: empty or unevaluated collision selection')
            require(region['surface_pairs'] == 0, f'{side}/{name}: arm intersects torso armor')
            require(region.get('containment_clear') is True,
                    f'{side}/{name}: containment unverified or penetrating')
    return True
