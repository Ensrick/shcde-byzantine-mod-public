"""Continuous rigid shovel phases with two immutable seed-relative grasps.

Only tool transforms and small body accommodation are authored here. Arms must
be fitted independently through the source-calibrated native solver; this
controller never changes either hand matrix, finger, shaft station or asset.
"""
import math
import copy
from mathutils import Matrix, Vector


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def blend(a, b, x):
    u = smooth(x)
    q = a.to_quaternion().slerp(b.to_quaternion(), u)
    result = q.to_matrix().to_4x4()
    result.translation = a.translation.lerp(b.translation, u)
    return result


class BaseToolCycle:
    def __init__(self, seed_tool, seed_grasps, actual_blade_vertices, recipe):
        self.recipe = recipe
        self.times = recipe['phase_times']
        self.T0 = Matrix(seed_tool)
        self.G = {s: Matrix(seed_grasps[s]) for s in 'lr'}
        self.vertices = [Vector(v) for v in actual_blade_vertices]
        if not self.vertices:
            raise ValueError('Actual original blade vertex selector required')
        self.axis = self.T0.to_3x3().col[2].normalized()
        if self.axis.z >= -.1:
            raise ValueError('Initial shovel axis must point downward')
        self.Tready = self.about(self.T0, self.T0.translation,
                                Matrix.Rotation(math.radians(recipe.get('axial_roll_delta_deg', 0)), 4, self.axis))
        self.pivot0 = self.Tready @ self.G['l'].translation
        # Positive local-X pitch decreases blade descent for this shaft basis.
        # Choose the sign geometrically rather than relying on a world axis name.
        self.pitch_axis = self.axis.cross(Vector((0, 0, 1))).normalized()
        probe = Matrix.Rotation(math.radians(1), 3, self.pitch_axis) @ self.axis
        if probe.z > self.axis.z:
            self.pitch_axis.negate()
        shove_rotation = Matrix.Rotation(math.radians(recipe['shove_pitch_delta_deg']), 4, self.pitch_axis)
        rotated = self.about(self.Tready, self.pivot0, shove_rotation)
        bottom = min((rotated @ v).z for v in self.vertices)
        self.axial_shove_m = max(0.0, (-recipe['actual_blade_burial_m'] - bottom) / self.axis.z)
        initial_bottom = min((self.Tready @ v).z for v in self.vertices)
        self.preparation_axial_m = (min(self.axial_shove_m, max(0.0, -initial_bottom / self.axis.z))
                                    if recipe.get('contact_before_pressure') else 0.0)
        self.Tdrive = rotated.copy()
        self.Tdrive.translation += self.axis * self.axial_shove_m
        self.pivot_drive = self.Tdrive @ self.G['l'].translation
        lever = Matrix.Rotation(math.radians(recipe['lever_pitch_delta_deg']), 4, self.pitch_axis)
        self.Tlever = self.about(self.Tdrive, self.pivot_drive, lever)
        self.Tlever = self.about(self.Tlever, self.pivot_drive,
            Matrix.Rotation(math.radians(recipe.get('lever_axial_roll_delta_deg', 0)), 4,
                            self.Tlever.to_3x3().col[2].normalized()))
        self.Tlift = self.Tlever.copy()
        self.Tlift.translation += Vector(recipe['loaded_lift_world_m'])
        self.pivot_lift = self.Tlift @ self.G['l'].translation
        yaw = Matrix.Rotation(math.radians(recipe['side_toss_yaw_deg']), 4, 'Z')
        self.Ttoss = self.about(self.Tlift, self.pivot_lift, yaw)
        self.Ttoss.translation += Vector(recipe['side_toss_pivot_world_m'])
        self.Ttoss = self.about(self.Ttoss, self.Ttoss @ self.G['l'].translation,
            Matrix.Rotation(math.radians(recipe.get('toss_axial_roll_delta_deg', 0)), 4,
                            self.Ttoss.to_3x3().col[2].normalized()))
        self.Treturn = self.T0.copy()
        self.Treturn.translation += Vector((0, -.025, .025))

    @staticmethod
    def about(tool, pivot, rotation):
        return Matrix.Translation(pivot) @ rotation @ Matrix.Translation(-pivot) @ tool

    def sample(self, t):
        p, r = self.times, self.recipe
        t = max(0.0, min(r['duration'], float(t)))
        if t <= p['ready']:
            u = t / p['ready']
            rotation = Matrix.Rotation(math.radians(r.get('axial_roll_delta_deg', 0) * smooth(u)), 4, self.axis)
            T = self.about(self.T0, self.T0.translation, rotation)
            T.translation += self.axis * (self.preparation_axial_m * smooth(u))
            phase = 'airborne approach into brace' if r.get('contact_before_pressure') else 'tool-held arm preload'
        elif t <= p['shove']:
            u = (t - p['ready']) / (p['shove'] - p['ready'])
            gain = smooth(u)
            rotation = Matrix.Rotation(math.radians(r['shove_pitch_delta_deg'] * gain), 4, self.pitch_axis)
            T = self.about(self.Tready, self.pivot0, rotation)
            distance = self.preparation_axial_m + (self.axial_shove_m - self.preparation_axial_m) * gain
            T.translation += self.axis * distance
            phase = 'arms press blade into soil' if r.get('contact_before_pressure') else 'arm-led shove'
        elif t <= p['lever']:
            u = (t - p['shove']) / (p['lever'] - p['shove'])
            rotation = Matrix.Rotation(math.radians(r['lever_pitch_delta_deg'] * smooth(u)), 4, self.pitch_axis)
            T = self.about(self.Tdrive, self.pivot_drive, rotation)
            T = self.about(T, self.pivot_drive,
                Matrix.Rotation(math.radians(r.get('lever_axial_roll_delta_deg', 0) * smooth(u)), 4,
                                T.to_3x3().col[2].normalized()))
            phase = 'handle down blade up'
        elif t <= p['lift']:
            u = (t - p['lever']) / (p['lift'] - p['lever'])
            T = self.Tlever.copy()
            T.translation += Vector(r['loaded_lift_world_m']) * smooth(u)
            phase = 'loaded lift'
        elif t <= p['toss']:
            u = (t - p['lift']) / (p['toss'] - p['lift'])
            gain = smooth(u)
            rotation = Matrix.Rotation(math.radians(r['side_toss_yaw_deg'] * gain), 4, 'Z')
            T = self.about(self.Tlift, self.pivot_lift, rotation)
            T.translation += Vector(r['side_toss_pivot_world_m']) * gain
            T = self.about(T, T @ self.G['l'].translation,
                Matrix.Rotation(math.radians(r.get('toss_axial_roll_delta_deg', 0) * gain), 4,
                                T.to_3x3().col[2].normalized()))
            phase = 'side toss'
        elif t <= p['return']:
            u = (t - p['toss']) / (p['return'] - p['toss'])
            T, phase = blend(self.Ttoss, self.Treturn, u), 'empty recovery'
        else:
            u = (t - p['return']) / (p['reset'] - p['return'])
            T, phase = blend(self.Treturn, self.T0, u), 'exact initial recovery'
        if r.get('preparation_axial_roll_bump_deg'):
            bump = (smooth(t / r['preparation_roll_bump_peak_s'])
                    * (1 - smooth((t - p['ready']) / (p['shove'] - p['ready']))))
            T = self.about(T, T.translation,
                Matrix.Rotation(math.radians(r['preparation_axial_roll_bump_deg'] * bump), 4,
                                T.to_3x3().col[2].normalized()))
        gain = (smooth(t / p['ready']) if r.get('body_preload_before_shove')
                else smooth((t - p['ready']) / (p['shove'] - p['ready'])))
        recover = 1.0 - smooth((t - p['toss']) / (p['reset'] - p['toss']))
        active = gain * recover
        toss = smooth((t - p['lift']) / (p['toss'] - p['lift'])) * recover
        pressure = smooth((t - p['ready']) / (p['shove'] - p['ready']))
        body_drop = r['maximum_small_body_drop_m'] * active
        if 'body_drop_at_burial_m' in r:
            body_drop -= (r['maximum_small_body_drop_m'] - r['body_drop_at_burial_m']) * pressure * recover
        body_drop += (r.get('lever_body_drop_extra_m', 0.0)
                      * smooth((t - p['shove']) / (p['lever'] - p['shove'])) * recover)
        bank_times = r.get('spine_bank_ramp', {'start': 0.0, 'end': p['shove']})
        bank_gain = smooth((t - bank_times['start']) / (bank_times['end'] - bank_times['start'])) * recover
        body = {'drop': body_drop, 'horizontal_gain': active,
                'spine_bank_deg': r.get('additional_spine_bank_deg', 0) * bank_gain,
                'forward': r['maximum_body_forward_m'] * active,
                'yaw_deg': (r['side_toss_yaw_deg'] if r.get('coherent_body_toss_follow')
                            else r['maximum_body_yaw_deg']) * toss,
                'coherent_toss_gain': toss if r.get('coherent_body_toss_follow') else 0.0,
                'loaded_follow_world_m': list(Vector(r.get('loaded_lift_body_follow_world_m', [0, 0, 0]))
                    * smooth((t - p['lever']) / (p['lift'] - p['lever'])) * recover)}
        return T, {'t': t, 'phase': phase, 'body': body,
                   'actual_blade_minimum_z_m': min((T @ v).z for v in self.vertices)}

    def targets(self, t):
        tool, row = self.sample(t)
        return tool, {s: tool @ self.G[s] for s in 'lr'}, row


class ToolCycle(BaseToolCycle):
    """Explicit R37 pressure workspace; whole grasps remain inherited/fixed."""
    def __init__(self, seed_tool, seed_grasps, actual_blade_vertices, recipe):
        self.rejoin_duration = recipe.get('arm_post_burial_rejoin_duration_s', 0.0)
        basis_recipe = copy.deepcopy(recipe)
        if self.rejoin_duration:
            basis_recipe['duration'] -= self.rejoin_duration
            for name in ('lever', 'lift', 'toss', 'return', 'reset'):
                basis_recipe['phase_times'][name] -= self.rejoin_duration
        super().__init__(seed_tool, seed_grasps, actual_blade_vertices, basis_recipe)
        self.ao_drive = self.Tdrive.copy()
        self.pressure_start = recipe.get('arm_pressure_start_s')
        self.pressure_tool = recipe.get('arm_pressure_endpoint_tool_matrix')
        self.windup_offset = recipe.get('arm_windup_translation_world_m')
        if self.windup_offset is not None:
            self.pressure_tool = self.Tdrive.copy()
        if self.pressure_tool is None:
            return
        self.Tcontact, self.contact_row = super().sample(self.pressure_start)
        if self.windup_offset is not None:
            self.Tcontact = Matrix(self.pressure_tool)
            self.Tcontact.translation += Vector(self.windup_offset)
        self.pressure_end = Matrix(self.pressure_tool)
        if self.rejoin_duration:
            return
        self.Tdrive = Matrix(self.pressure_tool)
        self.pivot_drive = self.Tdrive @ self.G['l'].translation
        lever = Matrix.Rotation(math.radians(recipe['lever_pitch_delta_deg']), 4, self.pitch_axis)
        self.Tlever = self.about(self.Tdrive, self.pivot_drive, lever)
        self.Tlever = self.about(self.Tlever, self.pivot_drive,
            Matrix.Rotation(math.radians(recipe.get('lever_axial_roll_delta_deg', 0)), 4,
                            self.Tlever.to_3x3().col[2].normalized()))
        self.Tlift = self.Tlever.copy()
        self.Tlift.translation += Vector(recipe['loaded_lift_world_m'])
        self.pivot_lift = self.Tlift @ self.G['l'].translation
        self.Ttoss = self.about(self.Tlift, self.pivot_lift,
            Matrix.Rotation(math.radians(recipe['side_toss_yaw_deg']), 4, 'Z'))
        self.Ttoss.translation += Vector(recipe['side_toss_pivot_world_m'])

    def sample(self, t):
        shove = self.times['shove']
        base_t = (t if t <= shove else
                  max(shove, t - self.rejoin_duration) if self.rejoin_duration else t)
        T, row = super().sample(base_t)
        row['t'] = t
        if self.pressure_tool is None:
            return T, row
        if t <= self.pressure_start:
            if self.windup_offset is not None:
                T = blend(self.T0, self.Tcontact, t / self.pressure_start)
                row['phase'] = 'body prepares braced arm windup'
                row['actual_blade_minimum_z_m'] = min((T @ v).z for v in self.vertices)
            return T, row
        if t <= self.times['shove']:
            u = (t - self.pressure_start) / (self.times['shove'] - self.pressure_start)
            T = blend(self.Tcontact, self.pressure_end, u)
            row['phase'] = 'R37 fixed-chest arm thrust into soil'
            row['body'] = self.contact_row['body'].copy()
            row['pressure_chest_and_shoulders_held'] = True
        elif self.rejoin_duration and t <= shove + self.rejoin_duration:
            u = smooth((t - shove) / self.rejoin_duration)
            T = blend(self.pressure_end, self.ao_drive, (t - shove) / self.rejoin_duration)
            row['phase'] = 'post-burial rejoin to proven AO lever workspace'
            for k, value in self.contact_row['body'].items():
                if isinstance(value, (int, float)):
                    row['body'][k] = value + (row['body'][k] - value) * u
                elif isinstance(value, list):
                    row['body'][k] = list(Vector(value).lerp(Vector(row['body'][k]), u))
        elif not self.rejoin_duration and t <= self.times['lever']:
            # Body accommodation resumes only after the blade is buried.
            u = smooth((t - self.times['shove']) / (self.times['lever'] - self.times['shove']))
            for k, value in self.contact_row['body'].items():
                if isinstance(value, (int, float)):
                    row['body'][k] = value + (row['body'][k] - value) * u
                elif isinstance(value, list):
                    row['body'][k] = list(Vector(value).lerp(Vector(row['body'][k]), u))
        row['actual_blade_minimum_z_m'] = min((T @ v).z for v in self.vertices)
        return T, row
