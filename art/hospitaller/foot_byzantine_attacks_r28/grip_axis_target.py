"""Native fixed-length arm fit with a rigid blade axis and free bounded shaft roll."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'foot_attacks_r27'))
from arm_target import ArmTarget
from common_r17 import *


class GripAxisTarget(ArmTarget):
    def __init__(self, rig, guard, blade_axis_local):
        super().__init__(rig, guard)
        self.blade_axis_local = Vector(blade_axis_local).normalized()

    def solve(self, position, orientation):
        a = fit.position(self.rig, self.upper)
        d = Vector(position) - a
        axis = (orientation @ self.blade_axis_local).normalized()
        f0 = (orientation @ self.hand_relative.inverted()) @ self.fore_axis
        along = axis * f0.dot(axis)
        tangent = f0 - along
        cross = axis.cross(tangent)
        k = (d.length_squared + self.lengths[1]**2 - self.lengths[0]**2)/(2*self.lengths[1])
        x, y, z = d.dot(tangent), d.dot(cross), k-d.dot(along)
        radius = math.hypot(x, y)
        turns = [math.radians(t) for t in range(-180, 181, 5)]
        if radius > 1e-8 and abs(z) <= radius:
            angle, spread = math.atan2(y, x), math.acos(z/radius)
            turns += [angle-spread, angle+spread]
        parent = fit.world(self.rig, self.upper.parent).to_quaternion()
        profile = self.guard.native_profile()
        candidates = []
        for turn in turns:
            hand_q = Quaternion(axis, turn) @ orientation
            fore_q = hand_q @ self.hand_relative.inverted()
            lo = (fore_q @ self.fore_axis).normalized()
            request = d - lo*self.lengths[1]
            if request.length < 1e-7:
                continue
            up = request.normalized()
            normal = up.cross(lo).normalized()
            if normal.length < .99:
                continue
            upper_q = (native.frame(normal, up) @ self.upper_calibration).to_quaternion()
            local_upper = (parent @ self.upper_rest).inverted() @ upper_q
            local_fore = (upper_q @ self.fore_rest).inverted() @ fore_q
            raw = local_fore.to_euler('XYZ')
            if any(not profile['min_'+n] <= value <= profile['max_'+n]
                   for n, value in zip(('x','y','z'), raw)):
                continue
            if abs(math.degrees(local_upper.to_swing_twist('Y')[1])) > self.guard.limits['upper_twist_max']:
                continue
            flexion = math.degrees(up.angle(lo))
            if not self.guard.limits['flex_min'] <= flexion <= self.guard.limits['flex_max']:
                continue
            expected_fore = (native.frame(normal, lo) @ self.guard.calibration['lower_calibration']).to_quaternion()
            swing, twist = (expected_fore.inverted() @ fore_q).normalized().to_swing_twist('Y')
            if math.degrees(swing.angle) > self.guard.limits['hinge_error_max'] or abs(math.degrees(twist)) > self.guard.limits['forearm_twist_max']:
                continue
            rotations = {self.upper.name: local_upper, self.fore.name: local_fore}
            steps = [min((angle := self.previous[n].rotation_difference(q).angle), 2*math.pi-angle)
                     for n, q in rotations.items()]
            if max(steps) > math.radians(12):
                continue
            actual = a + up*self.lengths[0] + lo*self.lengths[1]
            error = (actual-Vector(position)).length
            wrapped_turn = math.atan2(math.sin(turn), math.cos(turn))
            cost = 10*error + .08*sum(steps) + .002*abs(wrapped_turn)
            candidates.append((cost, rotations, up, actual, hand_q, wrapped_turn, error))
        assert candidates, 'No blade-axis candidate within unchanged native joint profile'
        snapshot = pose(self.rig)
        rejected = 0
        for _, selected, up, expected, hand_q, turn, error in sorted(candidates, key=lambda x:x[0]):
            self.upper.rotation_quaternion = selected[self.upper.name]
            self.fore.rotation_quaternion = selected[self.fore.name]
            fit.update()
            self.guard.check()
            points, _ = fit.evaluated(self.body)
            if not fit.crossings(points, self.regions['forearm'], points, self.regions['torso']):
                break
            rejected += 1
        else:
            restore(self.rig, snapshot)
            raise AssertionError('Every native blade-axis candidate crosses actual forearm/torso')
        self.previous = {b.name:b.rotation_quaternion.copy() for b in (self.upper,self.fore)}
        self.previous_up = parent.inverted() @ up
        assert tuple(self.hand.rotation_quaternion) == self.fixed_hand
        actual = fit.world(self.rig, self.hand)
        endpoint = (actual.translation-expected).length
        blade_error = ((actual.to_quaternion() @ self.blade_axis_local)-axis).length
        assert endpoint < 2e-5 and blade_error < 2e-5
        return dict(requested=list(position),actual=list(actual.translation),projected_position_error=error,
            orientation_error_degrees=math.degrees(actual.to_quaternion().rotation_difference(hand_q).angle),
            endpoint_error=endpoint,blade_axis_error=blade_error,shaft_roll_degrees=math.degrees(turn),
            rejected_forearm_contacts=rejected,proposals_after_prefilter=len(candidates))
