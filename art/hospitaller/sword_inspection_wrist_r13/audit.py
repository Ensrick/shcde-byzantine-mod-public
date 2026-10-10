"""Actual saved face visibility and unchanged R12 body motion, plus native audit."""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

PREVIOUS = Path(__file__).resolve().parent.parent/'sword_inspection_idle_r12'
sys.path.insert(0, str(PREVIOUS))
from common import P, SWORD, fit, prior, sha
sys.path.insert(0, str(Path(__file__).resolve().parent))
from revise import flat_measure


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--native-report', type=Path)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    spec = importlib.util.spec_from_file_location('r13_native_audit', PREVIOUS/'audit_idle.py')
    previous = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(previous)
    if a.native_report:
        assert not a.out.exists()
        report = json.loads(a.native_report.read_text())
        assert report['candidate_sha256'] == sha(a.source)
        bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
        report['completed_native_audit_reused'] = dict(path=str(a.native_report), sha256=sha(a.native_report))
    else:
        previous.main()
        report = json.loads(a.out.read_text())
    bake = json.loads(a.source.with_name('bake.json').read_text())
    build = json.loads(Path(bake['body_build']).read_text())
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    action = rig.animation_data.action
    baseline_source = Path(build['inward_roll']['source'])
    assert sha(baseline_source) == build['previous_body_sha256']
    with bpy.data.libraries.load(str(baseline_source), link=False) as (available, imported):
        name = 'Foot R12 | slow sword inspection with blade-aware gaze'
        assert name in available.actions
        imported.actions = [name]
    original = imported.actions[0]
    assert original is not None
    frames = np.arange(bake['start'], bake['end']+.01, .5)
    # The original complete action lives in its sealed separate R12 source.
    prior.ac.play(rig, original)
    baseline = []
    for frame in frames:
        scene.frame_set(int(frame), subframe=frame%1)
        baseline.append({b.name: b.rotation_quaternion.copy() for b in rig.pose.bones})
    prior.ac.play(rig, action)
    blade = bpy.data.objects[SWORD[0]]
    vertices = np.array([list(v.co) for v in blade.data.vertices])
    focus = Vector((vertices[:, 0].max()-.55*np.ptp(vertices[:, 0]), 0, 0))
    normal = Vector(build['inward_roll']['blade_flat_local_normal'])
    protected = set(rig.pose.bones.keys())-{P+n for n in ('RightHand', 'Neck', 'Head')}
    body_error = 0
    held = []
    for i, frame in enumerate(frames):
        scene.frame_set(int(frame), subframe=frame%1)
        body_error = max(body_error, max(math.degrees(baseline[i][n].rotation_difference(
            rig.pose.bones[n].rotation_quaternion).angle) for n in protected))
        if 154 <= frame <= 202:
            measured = flat_measure(rig, blade, normal, focus)
            direction = (Vector(measured['blade_point'])-Vector(measured['eye'])).normalized()
            forward = fit.world(rig, rig.pose.bones[P+'Head']).to_quaternion() @ Vector((0, 0, 1))
            held.append(dict(frame=float(frame), look_error_degrees=math.degrees(direction.angle(forward)), **measured))
    assert body_error < .001, ('Unrequested R12 body motion changed', body_error)
    assert len(held) == 97
    face_error = max(s['flat_error_degrees'] for s in held)
    assert face_error < 40, ('Inspection still exposes mostly blade edge', face_error)
    assert build['inward_roll']['baseline']['flat_error_degrees'] > 40, 'Missing RED baseline'
    assert min(s['blade_axis'][2] for s in held) > .55
    assert max(s['blade_axis'][1] for s in held) < -.1
    report.update(r13_saved_face_samples=held, r13_held_face_max_error_degrees=face_error,
        r13_width_fraction_minimum=math.cos(math.radians(face_error)),
        r13_saved_gaze_max_error_degrees=max(s['look_error_degrees'] for s in held),
        r13_protected_body_bones=len(protected), r13_original_motion_max_error_degrees=body_error,
        r13_face_regression=dict(baseline_error_degrees=build['inward_roll']['baseline']['flat_error_degrees'],
            criterion_degrees=40, baseline_rejected=True, candidate_passed=True),
        r13_source_body_sha256=build['previous_body_sha256'],
        r13_comparison_source='Exact sealed R12 action appended into disposable audit only; candidate file unchanged')
    a.out.write_text(json.dumps(report, indent=2)+'\n')
    print('R13 SAVED FACE AUDIT', face_error, 'body error', body_error, flush=True)


if __name__ == '__main__':
    main()
