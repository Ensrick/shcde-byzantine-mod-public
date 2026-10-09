"""Scoped rest-pose FK guard, calibrated to the untouched native rest skeleton."""
import math

import bpy
from mathutils import Matrix, Vector

P = 'mixamorig:'
CONSTRAINT_NAME = 'R7 calibrated elbow hinge and pronation'
LIMITS = dict(flex_min=5, flex_max=140, hinge_error_max=8,
              upper_twist_max=75, forearm_twist_max=70, wrist_bend_max=35,
              wrist_twist_max=75)


def frame(normal, axis):
    return Matrix((normal, axis, normal.cross(axis))).transposed()


def rest_calibration(rig):
    upper, lower = [rig.data.bones[P + 'Right' + n] for n in ('Arm', 'ForeArm')]
    u = (upper.tail_local - upper.head_local).normalized()
    v = (lower.tail_local - lower.head_local).normalized()
    normal = u.cross(v).normalized()
    assert normal.length > .99
    return dict(upper_rest=upper.matrix_local.to_3x3().copy(),
        lower_rest=lower.matrix_local.to_3x3().copy(), u=u, v=v, normal=normal,
        rest_flex=math.degrees(u.angle(v)),
        upper_calibration=frame(normal, u).inverted() @ upper.matrix_local.to_3x3(),
        lower_calibration=frame(normal, v).inverted() @ lower.matrix_local.to_3x3(),
        rest_seal={b.name: tuple(tuple(r) for r in b.matrix_local) for b in rig.data.bones})


def observation(rig, calibration):
    upper, lower, hand = [rig.pose.bones[P + 'Right' + n] for n in ('Arm', 'ForeArm', 'Hand')]
    u = (upper.tail - upper.head).normalized()
    v = (lower.tail - lower.head).normalized()
    # The upper bone carries the anatomical hinge; do not infer it from the bad bend.
    hinge_local = calibration['upper_rest'].inverted() @ calibration['normal']
    normal = (upper.matrix.to_3x3() @ hinge_local).normalized()
    signed = math.degrees(math.atan2(normal.dot(u.cross(v)), u.dot(v)))
    axis_error = abs(math.degrees(math.asin(max(-1, min(1, normal.dot(v))))))
    expected_lower = frame(normal, v) @ calibration['lower_calibration']
    error = (expected_lower.to_quaternion().inverted() @ lower.matrix.to_quaternion()).normalized()
    residual_swing, fore_twist = error.to_swing_twist('Y')
    upper_swing, upper_twist = upper.rotation_quaternion.to_swing_twist('Y')
    wrist_swing, wrist_twist = hand.rotation_quaternion.to_swing_twist('Y')
    wrist = math.degrees(v.angle((hand.tail - hand.head).normalized()))
    return dict(signed_flex=signed, hinge_error=axis_error,
        forearm_off_axis_error=math.degrees(residual_swing.angle),
        upper_twist=math.degrees(upper_twist), forearm_twist=math.degrees(fore_twist),
        wrist_bend=wrist, wrist_twist=math.degrees(wrist_twist),
        socket_gap=max((upper.tail-lower.head).length, (lower.tail-hand.head).length))


class RestGuard:
    def __init__(self, rig):
        self.rig = rig
        self.calibration = rest_calibration(rig)
        self.limits = dict(LIMITS)
        self.fingers = {b.name: tuple(b.rotation_quaternion) for b in rig.pose.bones
                        if 'Hand' in b.name and not b.name.endswith('Hand')}
        self.fixed = {b.name: (tuple(b.rotation_quaternion), tuple(b.location), tuple(b.scale))
                      for b in rig.pose.bones if b.name not in {P+'Right'+n for n in ('Arm','ForeArm','Hand')}}
        self.locations = {b.name: tuple(b.location) for b in rig.pose.bones}
        self.enforce_native = bool(rig.pose.bones[P+'RightForeArm'].constraints.get(CONSTRAINT_NAME))

    def native_profile(self):
        axis = self.calibration['lower_rest'].inverted() @ self.calibration['normal']
        assert (axis-Vector((0,0,-1))).length < .01, 'Native hinge is not near local -Z'
        rest = self.calibration['rest_flex']
        return dict(type='LIMIT_ROTATION', mute=False, influence=1.0, owner_space='LOCAL',
            euler_order='XYZ', use_transform_limit=True,
            use_limit_x=True, min_x=math.radians(-8), max_x=math.radians(8),
            use_limit_y=True, min_y=math.radians(-70), max_y=math.radians(70),
            use_limit_z=True, min_z=math.radians(rest-140), max_z=math.radians(rest-5))

    def install_native(self):
        bone = self.rig.pose.bones[P+'RightForeArm']
        assert not bone.constraints.get(CONSTRAINT_NAME), 'Already installed'
        constraint = bone.constraints.new('LIMIT_ROTATION')
        constraint.name = CONSTRAINT_NAME
        for key, value in self.native_profile().items():
            if key != 'type':
                setattr(constraint,key,value)
        bone.lock_ik_x = True
        for axis in ('y','z'):
            setattr(bone,'use_ik_limit_'+axis,True)
            setattr(bone,'ik_min_'+axis,self.native_profile()['min_'+axis])
            setattr(bone,'ik_max_'+axis,self.native_profile()['max_'+axis])
        self.enforce_native = True
        bpy.context.view_layer.update()

    def check_native(self):
        bone = self.rig.pose.bones[P+'RightForeArm']
        constraint = bone.constraints.get(CONSTRAINT_NAME)
        assert constraint, 'Missing native hinge limit'
        for key,value in self.native_profile().items():
            actual = getattr(constraint,key)
            assert abs(actual-value) < 1e-6 if isinstance(value,float) else actual == value, 'Weakened native limit: '+key
        assert bone.lock_ik_x, 'IK hinge lock disabled'
        for axis in ('y','z'):
            assert getattr(bone,'use_ik_limit_'+axis)
            assert abs(getattr(bone,'ik_min_'+axis)-self.native_profile()['min_'+axis]) < 1e-6
            assert abs(getattr(bone,'ik_max_'+axis)-self.native_profile()['max_'+axis]) < 1e-6
        raw = bone.rotation_quaternion.to_euler('XYZ')
        for axis,value in zip(('x','y','z'),raw):
            assert self.native_profile()['min_'+axis]-1e-6 <= value <= self.native_profile()['max_'+axis]+1e-6, 'Raw FK exceeds native limit'

    def check(self):
        assert self.limits == LIMITS, 'Guard limits changed'
        assert self.calibration['rest_seal'] == {b.name: tuple(tuple(r) for r in b.matrix_local) for b in self.rig.data.bones}, 'Rest skeleton changed'
        for bone in self.rig.pose.bones:
            assert bone.rotation_mode == 'QUATERNION'
            assert all(abs(s-1) < 1e-6 for s in bone.scale), 'Bone stretching'
            assert tuple(bone.location) == self.locations[bone.name], 'FK bone translation'
            if bone.name in self.fixed:
                assert (tuple(bone.rotation_quaternion),tuple(bone.location),tuple(bone.scale)) == self.fixed[bone.name], 'Protected pose changed: '+bone.name
        if self.enforce_native:
            self.check_native()
        m = observation(self.rig, self.calibration)
        failures = []
        if not self.limits['flex_min'] <= m['signed_flex'] <= self.limits['flex_max']:
            failures.append('reversed/excessive elbow flexion')
        if max(m['hinge_error'], m['forearm_off_axis_error']) > self.limits['hinge_error_max']:
            failures.append('off-hinge elbow rotation')
        if abs(m['upper_twist']) > self.limits['upper_twist_max']:
            failures.append('upper-arm axial twist')
        if abs(m['forearm_twist']) > self.limits['forearm_twist_max']:
            failures.append('forearm axial twist')
        if m['wrist_bend'] > self.limits['wrist_bend_max']:
            failures.append('wrist bend')
        if abs(m['wrist_twist']) > self.limits['wrist_twist_max']:
            failures.append('wrist axial twist')
        if m['socket_gap'] > 2e-5:
            failures.append('disconnected limb')
        if failures:
            raise ValueError('; '.join(failures) + ': ' + str(m))
        return m

    def attempt(self, apply):
        snapshot = {b.name: (b.rotation_quaternion.copy(), b.location.copy(), b.scale.copy()) for b in self.rig.pose.bones}
        try:
            apply()
            bpy.context.view_layer.update()
            return self.check()
        except Exception:
            for name, (q, location, scale) in snapshot.items():
                b = self.rig.pose.bones[name]
                b.rotation_quaternion, b.location, b.scale = q, location, scale
            bpy.context.view_layer.update()
            raise
