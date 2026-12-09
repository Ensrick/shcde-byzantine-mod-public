"""Soften the two released arms on the frozen Danish fall using its native controls."""
import math
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
sys.path.insert(0, str(REVIEWS / 'danish_straight_legs_r5'))
import controls

calibration_path = FALL / 'calibration.json'
calibration = read(calibration_path)
release = read(FALL / 'grip_release.json')['frame']
assert release == 30
assert sha(SOURCE) == SOURCE_HASH
bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
scene = bpy.context.scene
rig = bpy.data.objects[RIG]
bpy.data.objects[TURN].rotation_euler.z = 0
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (0, 162, 30)
action = rig.animation_data.action

times = np.arange(325) / 2
roles = ('Proximal', 'Hinge', 'Twist', 'End')
arms = {side: calibration['native']['arm_' + side]['setup'] for side in 'rl'}
tracks = {}
for side, setup in arms.items():
    controls.validate(rig, setup)
    paths = [f'pose.bones["{setup["controls"][role]}"].rotation_euler' for role in roles]
    original = [[next(fc for fc in action.fcurves if fc.data_path == path and fc.array_index == axis)
                 for axis in range(3)] for path in paths]
    tracks[side] = np.array([[[curve.evaluate(float(time)) for curve in group] for group in original] for time in times])
    try:
        controls.set_pose(rig, setup, proximal=(999, 0, 0))
    except ValueError as error:
        assert 'Unsafe Proximal' in str(error)
    else:
        raise AssertionError('Native control admitted out-of-bounds shoulder')


def ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def envelope(points):
    values = np.zeros(len(times))
    for (start, lower), (end, upper) in zip(points, points[1:]):
        selected = (times >= start) & (times <= end)
        values[selected] = lower + (upper-lower)*ease((times[selected]-start)/(end-start))
    return values


def filtered(values, sigma):
    offsets = np.arange(-int(sigma * 6), int(sigma * 6)+1)
    weights = np.exp(-.5 * (offsets / (sigma*2))**2)
    weights /= weights.sum()
    return np.convolve(np.pad(values, (len(offsets)//2,)*2, mode='edge'), weights, mode='valid')


profiles = {
    'r': [(31.5,0),(33,8),(36,24),(38.5,28),(41.5,0),(162,0)],
    'l': [(31.5,0),(33,9),(36,19),(39,10),(40,0),(69,0),(74,11),(79,12),(90,0),(162,0)],
}
report = {}
output = action.copy()
output.name = 'Varangian Danish melee fall R2 relaxed arms'
rig.animation_data.action = output
for side, setup in arms.items():
    original = tracks[side]
    result = original.copy()
    if side == 'r':
        active = ease((times-31.5)/4)*ease((41.5-times)/3)
    else:
        active = (ease((times-31.5)/4)*ease((40-times)/4) +
                  .65*ease((times-69)/5)*ease((90-times)/6))
    # Add a soft bend while the source is close to straight. Taper the offset
    # when the source is already folding at the elbow, especially on landing.
    flex = np.degrees(original[:,1,0]) + setup['rest_flex_deg']
    bend = envelope(profiles[side]) * (1-ease((flex-20)/38))
    smooth_flex = filtered(flex, 1.25)
    result[:,1,0] += np.radians(bend + .34*active*(smooth_flex-flex))
    # Stagger the forearms. Ease wrist motion toward the preceding trajectory
    # and away from the source's rapid flexion/side-bend spikes.
    for axis in (0, 2):
        source = original[:,3,axis]
        delayed = np.interp(times-(1.0 if side == 'r' else 1.8), times, source)
        relaxed = .72*filtered(delayed, 1.7)
        result[:,3,axis] += .62*active*(relaxed-source)
    twist = original[:,2,1]
    result[:,2,1] += .2*active*(.78*filtered(twist,1.5)-twist)

    # A slight asymmetric shoulder follow-through keeps the upper arms from
    # reading as brackets in the roll. Work in the existing calibrated axes.
    result[:,0,0] += np.radians(active * (4 if side == 'r' else -2))
    assert np.array_equal(result[times <= release],original[times <= release])
    for column, role in enumerate(roles):
        lower, upper = np.radians(setup['limits_deg'][role])
        values = result[:,column,:]
        if np.any(values < lower-2e-6) or np.any(values > upper+2e-6):
            raise ValueError(f'{side} {role} correction would exceed the source guard')
        for axis in range(3):
            if np.max(np.abs(values[:,axis]-original[:,column,axis])) < 1e-8:
                continue
            path = f'pose.bones["{setup["controls"][role]}"].rotation_euler'
            channel = next(fc for fc in output.fcurves if fc.data_path == path and fc.array_index == axis)
            assert len(channel.keyframe_points) == len(times)
            for key, time, value in zip(channel.keyframe_points,times,values[:,axis]):
                assert abs(key.co.x-time) < 1e-6
                if time > release:
                    key.co.y = float(value)
            channel.update()
    report[side] = dict(bend_min_33_to_43_before=float(flex[(times>=33)&(times<=43)].min()),
                        bend_min_33_to_43_after=float((np.degrees(result[:,1,0])+setup['rest_flex_deg'])[(times>=33)&(times<=43)].min()),
                        max_added_bend_deg=float(bend.max()), control_bones=setup['controls'],
                        deform_chain=setup['originals'])

scene.frame_set(0)
bpy.context.view_layer.update()
assert not CANDIDATE.exists()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE), compress=True)
write('manifest.json', dict(candidate=str(CANDIDATE), candidate_sha256=sha(CANDIDATE), source=str(SOURCE),
      source_sha256=SOURCE_HASH, calibration_sha256=sha(calibration_path), original_action=action.name,
      active_action=output.name, release_frame=release, frames=[0,162], fps=30,
      arms=report, author_review='pending'))
print('SOFT_ARMS_READY',report,flush=True)
