"""Turn the actual sword hand toward the blade face without changing its grasp."""
import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

PREVIOUS = Path(__file__).resolve().parent.parent / 'sword_inspection_idle_r12'
sys.path.insert(0, str(PREVIOUS))
from common import P, SWORD, fit, prior, sha
from build_idle import MotionGuard, envelope, put


def flat_measure(rig, blade, local_normal, focus):
    eye = fit.world(rig, rig.pose.bones[P+'Head']) @ Vector((0, .55, .1))
    point = blade.matrix_world @ focus
    normal = (blade.matrix_world.to_3x3() @ local_normal).normalized()
    axis = (blade.matrix_world.to_3x3() @ Vector((-1, 0, 0))).normalized()
    to_eye = eye-point
    projected = to_eye-axis*to_eye.dot(axis)
    return dict(flat_error_degrees=math.degrees(normal.angle(projected.normalized(), 0)),
                eye=list(eye), blade_point=list(point), blade_axis=list(axis), normal=list(normal))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--probe', action='store_true')
    p.add_argument('--selection', type=Path)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True, exist_ok=False)
    r = json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source) == r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(r['start'])
    guard = MotionGuard(rig)
    for name in guard.fixed:
        s = r['source_pose'][name]
        guard.fixed[name] = (tuple(s['rotation']), tuple(s['location']), tuple(s['scale']))
    hand = rig.pose.bones[P+'RightHand']
    blade = bpy.data.objects[SWORD[0]]
    vertices = np.array([list(v.co) for v in blade.data.vertices])
    ranges = np.ptp(vertices, axis=0)
    thin = int(np.argmin(ranges))
    assert thin != 0 and ranges[thin] < .3*ranges[3-thin], ranges
    normal = Vector(tuple(1 if i == thin else 0 for i in range(3)))
    focus = Vector((vertices[:, 0].max()-.55*ranges[0], 0, 0))
    scene.frame_set(181)
    baseline_q = hand.rotation_quaternion.copy()
    baseline = flat_measure(rig, blade, normal, focus)
    # Both wide faces are valid. Fix the source-facing normal once for this trial.
    if baseline['flat_error_degrees'] > 90:
        normal.negate()
        baseline = flat_measure(rig, blade, normal, focus)
    trials = []
    selection = None
    if a.selection:
        selection_record = json.loads(a.selection.read_text())
        assert selection_record['source_sha256'] == r['candidate_sha256']
        selection = selection_record['selected']
    controls = [(selection['twist'], selection['bend_x'], selection['bend_z'])] if selection else \
        itertools.product(range(0, 66, 5), range(-30, 11, 5), range(-30, 11, 5))
    for twist, bend_x, bend_z in controls:
        hand.rotation_quaternion = baseline_q
        fit.update()
        candidate_q = baseline_q @ Quaternion(Vector((0, 1, 0)), math.radians(twist)) @ \
            Quaternion(Vector((1, 0, 0)), math.radians(bend_x)) @ \
            Quaternion(Vector((0, 0, 1)), math.radians(bend_z))
        try:
            anatomy = guard.attempt(lambda: setattr(hand, 'rotation_quaternion', candidate_q))
            measure = flat_measure(rig, blade, normal, focus)
            if measure['blade_axis'][2] < .55 or measure['blade_axis'][1] > -.1:
                continue
            change = math.degrees(baseline_q.rotation_difference(candidate_q).angle)
            trials.append(dict(twist=twist, bend_x=bend_x, bend_z=bend_z, rotation=list(candidate_q),
                               change_degrees=change, anatomy=anatomy, **measure))
        except ValueError:
            continue
    hand.rotation_quaternion = baseline_q
    fit.update()
    best = min(trials, key=lambda t: t['flat_error_degrees']+.08*t['change_degrees'])
    report = dict(source=str(a.source), source_sha256=sha(a.source), mesh_ranges=ranges.tolist(),
                  blade_flat_local_normal=list(normal),
                  baseline=baseline, trials=trials, selected=best)
    (a.out/'probe.json').write_text(json.dumps(report, indent=2)+'\n')
    print('INWARD ROLL PROBE', json.dumps(dict(baseline=baseline, selected=best, valid_trials=len(trials))), flush=True)
    if a.probe:
        return
    assert baseline['flat_error_degrees'] > 20
    # A broad-face view within40deg exposes at least76.6 percent of its width.
    # This is an action-specific visibility check, not an anatomical limit.
    assert best['flat_error_degrees'] < 40, 'Blade still presents its edge to the eyes'
    action = rig.animation_data.action.copy()
    action.name = 'Foot R13 | inward blade-face inspection and return'
    prior.ac.play(rig, action)
    keys, samples = {}, []
    for frame in range(1, r['end']+1):
        scene.frame_set(frame)
        before = {b.name: tuple(b.rotation_quaternion) for b in rig.pose.bones}
        weight = envelope((frame-r['start'])/r['fps'], 1.2, 2.8, 4.7, 6.7)
        q = hand.rotation_quaternion.copy()
        anatomy = guard.attempt(lambda: setattr(hand, 'rotation_quaternion',
            q.slerp(Quaternion(best['rotation']), weight)))
        assert all(tuple(b.rotation_quaternion) == before[b.name] for b in rig.pose.bones if b != hand)
        put(keys, f'pose.bones["{hand.name}"].rotation_quaternion', hand.rotation_quaternion, frame)
        samples.append(dict(frame=frame, weight=weight, anatomy=anatomy,
                            **flat_measure(rig, blade, normal, focus)))
    prior.ac.replace_keys(action, keys)
    gaze_keys, gaze_samples = {}, []
    for frame in range(1, r['end']+1):
        scene.frame_set(frame)
        weight = envelope((frame-r['start'])/r['fps'], 1.1, 3.1, 4.7, 6.8)
        head, neck = [rig.pose.bones[P+n] for n in ('Head', 'Neck')]
        for bone in (head, neck):
            bone.rotation_quaternion = Quaternion(r['source_pose'][bone.name]['rotation'])
        fit.update()
        eye = fit.world(rig, head) @ Vector((0, .55, .1))
        direction = ((blade.matrix_world @ focus)-eye).normalized()
        forward = fit.world(rig, head).to_quaternion() @ Vector((0, 0, 1))
        yaw = math.atan2(direction.x, -direction.y)-math.atan2(forward.x, -forward.y)
        yaw = math.atan2(math.sin(yaw), math.cos(yaw))
        pitch = math.atan2(direction.z, math.hypot(direction.x, direction.y))-math.asin(forward.z)
        yaw = max(math.radians(-35), min(math.radians(35), yaw))*weight
        pitch = max(math.radians(-25), min(math.radians(25), pitch))*weight
        fit.set_rotation(rig, neck, Quaternion(Vector((0, 0, 1)), yaw/3) @ fit.world(rig, neck).to_quaternion())
        fit.set_rotation(rig, head, Quaternion(Vector((0, 0, 1)), yaw*2/3) @
            Quaternion(Vector((1, 0, 0)), -pitch) @ fit.world(rig, head).to_quaternion())
        guard.check()
        for bone in (neck, head):
            put(gaze_keys, f'pose.bones["{bone.name}"].rotation_quaternion', bone.rotation_quaternion, frame)
        actual_eye = fit.world(rig, head) @ Vector((0, .55, .1))
        actual_direction = ((blade.matrix_world @ focus)-actual_eye).normalized()
        actual_forward = fit.world(rig, head).to_quaternion() @ Vector((0, 0, 1))
        gaze_samples.append(dict(frame=frame, weight=weight,
            look_error_degrees=math.degrees(actual_forward.angle(actual_direction)),
            **flat_measure(rig, blade, normal, focus)))
    prior.ac.replace_keys(action, gaze_keys)
    scene.frame_set(r['start'])
    bpy.context.preferences.filepaths.save_version = 0
    target = a.out/'inspection_precloth.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    r.update(previous_body_sha256=r['candidate_sha256'], candidate=str(target), candidate_sha256=sha(target),
             action=action.name, inward_roll=report, inward_roll_samples=samples,
             gaze_samples=gaze_samples, allowed='R12 body path preserved; native right-hand turn and blade-aware gaze only')
    (a.out/'build.json').write_text(json.dumps(r, indent=2)+'\n')
    print('INWARD ROLL CANDIDATE SAVED', r['candidate_sha256'], best['change_degrees'], flush=True)


if __name__ == '__main__':
    main()
