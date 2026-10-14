"""Fixed-length native arm with preserved wrist and a rigid weapon-hand frame."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'combat_ready_slash_r17'))
from common_r17 import *


class ArmTarget:
    def __init__(self, rig, guard):
        self.rig = rig
        self.guard = guard
        self.upper, self.fore, self.hand = [rig.pose.bones[P + 'Right' + name] for name in ('Arm', 'ForeArm', 'Hand')]
        a, b, c = [fit.position(rig, bone) for bone in (self.upper, self.fore, self.hand)]
        up, lo = b - a, c - b
        self.lengths = up.length, lo.length
        hinge_local = guard.calibration['upper_rest'].inverted() @ guard.calibration['normal']
        calibrated_normal = (fit.world(rig, self.upper).to_3x3() @ hinge_local).normalized()
        normal = up.cross(lo).normalized()
        assert normal.dot(calibrated_normal) > 1 - 1e-4
        self.upper_calibration = native.frame(normal, up.normalized()).inverted() @ fit.world(rig, self.upper).to_3x3()
        self.fore_axis = fit.world(rig, self.fore).to_quaternion().inverted() @ lo.normalized()
        self.hand_relative = fit.world(rig, self.fore).to_quaternion().inverted() @ fit.world(rig, self.hand).to_quaternion()
        self.upper_rest = (self.upper.parent.bone.matrix_local.inverted() @ self.upper.bone.matrix_local).to_quaternion()
        self.fore_rest = (self.fore.parent.bone.matrix_local.inverted() @ self.fore.bone.matrix_local).to_quaternion()
        self.fixed_hand = tuple(self.hand.rotation_quaternion)
        self.previous = {bone.name: bone.rotation_quaternion.copy() for bone in (self.upper, self.fore)}
        self.previous_up = fit.world(rig, self.upper.parent).to_quaternion().inverted() @ up.normalized()
        self.body = bpy.data.objects['Foot R1 | body']
        self.regions = {}
        for role, terms in (('torso', ['Spine']), ('forearm', ['RightForeArm'])):
            self.regions[role] = prior.regions.selection(self.body, terms, .55)[1]
            assert len(self.regions[role]) > 10

    def solve(self, position, orientation):
        started = time.perf_counter()
        fore_q = orientation @ self.hand_relative.inverted()
        lo = (fore_q @ self.fore_axis).normalized()
        a = fit.position(self.rig, self.upper)
        target_up = Vector(position) - a - lo * self.lengths[1]
        assert target_up.length > 1e-5
        requested_up = target_up.normalized()
        tangent = requested_up - lo * requested_up.dot(lo)
        assert tangent.length > 1e-5
        tangent.normalize()
        flex = math.degrees(requested_up.angle(lo))
        previous_up = fit.world(self.rig, self.upper.parent).to_quaternion() @ self.previous_up
        directions = [requested_up, previous_up, (fit.position(self.rig, self.fore) - a).normalized()]
        for axis in (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))):
            for degrees in (-16., -8., 8., 16.):
                directions.append(Quaternion(axis, math.radians(degrees)) @ previous_up)
        for angle in dict.fromkeys((flex, 55., 80., 105.)):
            if not 5 < angle < 140:
                continue
            for turn in (0., 30., -30., 60., -60., 90., -90., 120., -120., 180.):
                direction = Quaternion(lo, math.radians(turn)) @ tangent
                directions.append(lo * math.cos(math.radians(angle)) + direction * math.sin(math.radians(angle)))
        snapshot = pose(self.rig)
        valid = []
        parent = fit.world(self.rig, self.upper.parent).to_quaternion()
        profile = self.guard.native_profile()
        for up in directions:
            normal = up.cross(lo).normalized()
            if normal.length < .99:
                continue
            upper_q = (native.frame(normal, up) @ self.upper_calibration).to_quaternion()
            local_upper = (parent @ self.upper_rest).inverted() @ upper_q
            local_fore = (upper_q @ self.fore_rest).inverted() @ fore_q
            raw = local_fore.to_euler('XYZ')
            if any(not profile['min_' + axis] <= value <= profile['max_' + axis]
                   for axis, value in zip(('x', 'y', 'z'), raw)):
                continue
            if abs(math.degrees(local_upper.to_swing_twist('Y')[1])) > self.guard.limits['upper_twist_max']:
                continue
            flexion = math.degrees(up.angle(lo))
            if not self.guard.limits['flex_min'] <= flexion <= self.guard.limits['flex_max']:
                continue
            expected_fore = (native.frame(normal, lo) @ self.guard.calibration['lower_calibration']).to_quaternion()
            residual, twist = (expected_fore.inverted() @ fore_q).normalized().to_swing_twist('Y')
            if math.degrees(residual.angle) > self.guard.limits['hinge_error_max'] or abs(math.degrees(twist)) > self.guard.limits['forearm_twist_max']:
                continue
            rotations = {self.upper.name: local_upper, self.fore.name: local_fore}
            changes = [min((angle := self.previous[name].rotation_difference(q).angle), 2 * math.pi - angle)
                       for name, q in rotations.items()]
            if max(changes) > math.radians(12):
                continue
            expected = a + up * self.lengths[0] + lo * self.lengths[1]
            error = (expected - Vector(position)).length
            valid.append((error + .6 * sum(changes), rotations, up.copy()))
        assert valid, 'No arm target within the unchanged native anatomy profile'
        rejected_contacts = 0
        for _, selected, up in sorted(valid, key=lambda value: value[0]):
            self.upper.rotation_quaternion = selected[self.upper.name]
            self.fore.rotation_quaternion = selected[self.fore.name]
            fit.update()
            self.guard.check()
            points, _ = fit.evaluated(self.body)
            if not fit.crossings(points, self.regions['forearm'], points, self.regions['torso']):
                break
            rejected_contacts += 1
        else:
            restore(self.rig, snapshot)
            raise AssertionError('No continuous anatomy-safe target clears the actual forearm/torso surfaces')
        self.previous = {bone.name: bone.rotation_quaternion.copy() for bone in (self.upper, self.fore)}
        self.previous_up = fit.world(self.rig, self.upper.parent).to_quaternion().inverted() @ up
        assert tuple(self.hand.rotation_quaternion) == self.fixed_hand
        actual = fit.world(self.rig, self.hand)
        expected = a + up * self.lengths[0] + lo * self.lengths[1]
        endpoint_error = (actual.translation - expected).length
        orientation_error = math.degrees(actual.to_quaternion().rotation_difference(orientation).angle)
        assert endpoint_error < 2e-5 and min(orientation_error, 360 - orientation_error) < .001
        return dict(requested=list(position), actual=list(actual.translation),
                    projected_position_error=(actual.translation - Vector(position)).length,
                    orientation_error_degrees=min(orientation_error, 360 - orientation_error),
                    endpoint_error=endpoint_error, native_lengths=list(self.lengths),
                    rejected_forearm_contacts=rejected_contacts, proposals=len(directions),
                    proposals_after_prefilter=len(valid), seconds=time.perf_counter() - started)
