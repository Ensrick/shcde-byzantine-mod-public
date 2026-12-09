"""Add an opening recoil around the two existing axe grip sockets."""
from math import degrees, radians
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
sys.path.insert(0, str(REVIEWS / 'danish_straight_legs_r5'))
import controls

calibration = FALL / 'calibration.json'
assert sha(calibration) == '73ead6577627c90d2d670eb4d2741b3393b92f17fac5678ba8c656eb44774a7f'
solver_path = REVIEWS / 'danish_arm_anatomy_r2/fit_pose.py'
solver_header, separator, _ = solver_path.read_text(encoding='utf-8').partition("r= Limb('arm_r')")
assert separator and solver_header.count('HERE=') == 1
solver = {'data': read(calibration)}
exec('\n'.join(line for line in solver_header.splitlines() if not line.startswith('HERE=')), solver)
limbs = {side: solver['Limb']('arm_' + side) for side in 'rl'}
release = read(FALL / 'grip_release.json')['frame']
assert release == 30 and JOIN_FRAME < release
assert sha(SOURCE) == SOURCE_HASH and not CANDIDATE.exists()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
scene = bpy.context.scene
rig = bpy.data.objects[RIG]
axe = bpy.data.objects[AXE]
bpy.data.objects[TURN].rotation_euler.z = 0
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (0, 162, 30)
for limb in limbs.values():
    controls.validate(rig, limb.setup)

# Metres in the unturned scene, then XYZ degrees about the midpoint of the hands.
# The short recoil gives way to a lower, asymmetric sag before the source release.
profile = [
    (0, (0, 0, 0, 0, 0, 0)),
    (2.5, (.022, .008, .016, 6, -6, -3)),
    (6.5, (.035, .019, -.090, 9, -7, -2)),
    (11.5, (.044, .033, -.058, 7, -10, 1)),
    (17, (.044, .047, -.082, 9, -11, 1)),
    (24, (0, 0, 0, 0, 0, 0)),
]


def offset(time):
    for (start, first), (end, last) in zip(profile, profile[1:]):
        if start <= time <= end:
            mix = (time-start)/(end-start)
            mix = mix*mix*(3-2*mix)
            return np.array(first) * (1-mix) + np.array(last) * mix
    raise ValueError(time)


def solve_arm(limb, side, goal):
    names = limb.setup['controls']
    seed = np.zeros(limb.size)
    for role, indices in limb.indices.items():
        for axis, index in indices:
            seed[index] = rig.pose.bones[names[role]].rotation_euler[axis]
    limb.static = {name: np.array(rig.pose.bones[name].matrix) for name in limb.static}
    hand = 'hand_' + side
    fk_source = limb.fk(seed)[hand]
    assert np.abs(fk_source - np.array(rig.pose.bones[hand].matrix)).max() < 1e-5
    position = np.array(goal.translation)
    rotation = np.array(goal.to_quaternion().to_matrix())
    logrot = solver['logrot']

    def residual(values):
        matrix = limb.fk(values)[hand]
        return np.r_[900*(matrix[:3, 3]-position),
                     100*logrot(rotation.T@matrix[:3, :3]), .55*(values-seed)]

    result, _ = solver['fit'](residual, seed, limb.lo, limb.hi, iterations=65)
    error = residual(result)
    return result, float(np.linalg.norm(error[:3])/900), degrees(float(np.linalg.norm(error[3:6])/100))


def update_tracks(action, samples):
    for curve in action.fcurves:
        channel = curve.data_path, curve.array_index
        if channel not in samples:
            continue
        assert len(curve.keyframe_points) == 325
        for time, value in samples[channel].items():
            point = curve.keyframe_points[int(time*2)]
            assert point.co.x == time
            assert point.interpolation == 'LINEAR'
            point.co.y = value
        curve.update()


pose = {}
weapon = {}
report = []
for half in range(1, JOIN_FRAME*2):
    time = half/2
    scene.frame_set(int(time), subframe=time%1)
    bpy.context.view_layer.update()
    rig_world = rig.matrix_world.copy()
    axe_world = axe.matrix_world.copy()
    hands = {side: rig.pose.bones['hand_'+side].matrix.copy() for side in 'rl'}
    pivot = sum((rig_world @ bone.translation for bone in hands.values()), Vector()) / 2
    requested = offset(time)
    for strength in (1, .92, .84, .76, .68, .6, .5, .4, .3, .2, .1):
        values = requested * strength
        rotation = Euler(tuple(radians(angle) for angle in values[3:])).to_matrix().to_4x4()
        delta = Matrix.Translation(pivot + Vector(values[:3])) @ rotation @ Matrix.Translation(-pivot)
        solutions = {side: solve_arm(limb, side, rig_world.inverted() @ delta @ rig_world @ hands[side])
                     for side, limb in limbs.items()}
        if all(miss < .00075 and angle < .25 for _, miss, angle in solutions.values()):
            break
    else:
        raise ValueError(f'No guarded fit at frame {time}: {solutions}')
    details = {'frame': time, 'strength': strength, 'axe_shift_m': list(values[:3]), 'axe_turn_deg': list(values[3:])}
    for side, limb in limbs.items():
        result, miss, angle = solutions[side]
        old_elbow = rig_world @ rig.pose.bones['lowerarm_'+side].head
        controls.set_pose(rig, limb.setup, **limb.values(result))
        bpy.context.view_layer.update()
        hand_actual = rig_world @ rig.pose.bones['hand_'+side].matrix
        goal = delta @ rig_world @ hands[side]
        assert (hand_actual.translation-goal.translation).length < .0015
        details[side] = dict(fk_hand_miss_m=miss, fk_hand_turn_error_deg=angle,
                             elbow_shift_m=((rig_world@rig.pose.bones['lowerarm_'+side].head)-old_elbow).length)
        for role, indices in limb.indices.items():
            path = f'pose.bones["{limb.setup["controls"][role]}"].rotation_euler'
            for axis, index in indices:
                pose.setdefault((path, axis), {})[time] = float(result[index])
    effective_parent = axe_world @ axe.matrix_basis.inverted()
    location, quaternion, scale = (effective_parent.inverted() @ delta @ axe_world).decompose()
    assert (scale-axe.scale).length < 1e-5
    quaternion.make_compatible(axe.rotation_quaternion)
    for path, components in [('location', location), ('rotation_quaternion', quaternion)]:
        for axis, value in enumerate(components):
            weapon.setdefault((path, axis), {})[time] = value
    report.append(details)

for obj, samples, name in ((rig, pose, 'Varangian Danish melee fall R3 held recoil'),
                           (axe, weapon, 'Varangian Danish melee fall R3 axe recoil')):
    action = obj.animation_data.action.copy()
    action.name = name
    update_tracks(action, samples)
    obj.animation_data.action = action

scene.frame_set(0)
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE), compress=True)
write('manifest.json', dict(candidate=str(CANDIDATE), candidate_sha256=sha(CANDIDATE),
      source=str(SOURCE), source_sha256=SOURCE_HASH, calibration_sha256=sha(calibration),
      solver_sha256=sha(solver_path), release_frame=release, join_frame=JOIN_FRAME,
      frames=[0,162], fps=30, profile=profile, fit=report, author_review='pending'))
print('HELD_RECOIL_READY', len(report), min(row['strength'] for row in report), flush=True)
