"""Separate quiet head-turn idle around the approved sword-down stance."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'sword_inspection_idle_r12'))
from common import ART, P, fit, prior, sha
from build_idle import put, MotionGuard

SOURCE = Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-sword-inspection-r13-20261009/body_d/inspection_precloth.blend')
SOURCE_SHA = '4b52820beb88e151fcb905ef0c2d81eafbcd5415c4642fa199c5fe75160575b1'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    assert sha(SOURCE) == SOURCE_SHA
    r = json.loads(SOURCE.with_name('build.json').read_text())
    for field in ('gaze_samples', 'inward_roll', 'inward_roll_samples', 'gaze_method'):
        r.pop(field, None)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(61)
    baseline_actions = prior.actions()
    for action in bpy.data.actions:
        action.use_fake_user = True
    rig.animation_data_clear()
    original = r['source_pose']
    for bone in rig.pose.bones:
        pose = original[bone.name]
        bone.rotation_quaternion = Quaternion(pose['rotation'])
        bone.location = pose['location']
        bone.scale = pose['scale']
    fit.update()
    guard = MotionGuard(rig)
    guard.fixed = {n: v for n, v in guard.fixed.items() if n not in {P+'Head', P+'Neck', P+'Spine2'}}
    guard.check()
    donor_path = ART/'shared_humanoid/assets/UAL2_Standard.glb'
    assert sha(donor_path) == '8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8'
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(donor_path))
    imported = set(bpy.data.objects) - before
    donor = next(o for o in imported if o.type == 'ARMATURE')
    prior.ac.play(donor, bpy.data.actions['Idle_Shield_Loop'])
    scene.frame_set(0)
    ref = donor.pose.bones['spine_03'].rotation_quaternion.copy()
    for obj in imported:
        obj.hide_render = True
    keys, samples = {}, []
    for frame in range(1, 302):
        t = max(0, min(8, (frame-61)/30))
        scene.frame_set((frame-61)%75)
        donor_q = donor.pose.bones['spine_03'].rotation_quaternion.copy()
        for bone in rig.pose.bones:
            pose = original[bone.name]
            bone.rotation_quaternion = Quaternion(pose['rotation'])
            bone.location, bone.scale = pose['location'], pose['scale']
        # The source contributes only a small spine breath, not its shield-arm pose.
        amplitude = .10 * math.sin(math.pi*t/8)**2
        spine = rig.pose.bones[P+'Spine2']
        spine.rotation_quaternion = prior.ac.layered_rotation(Quaternion(original[spine.name]['rotation']), ref, donor_q, amplitude)
        fit.update()
        yaw = math.radians(11)*math.sin(2*math.pi*t/8)**3
        for suffix, fraction in (('Neck', .3), ('Head', .7)):
            bone = rig.pose.bones[P+suffix]
            fit.set_rotation(rig, bone, Quaternion(Vector((0, 0, 1)), yaw*fraction) @ fit.world(rig, bone).to_quaternion())
        measured = guard.check()
        for bone in rig.pose.bones:
            put(keys, f'pose.bones["{bone.name}"].rotation_quaternion', bone.rotation_quaternion, frame)
            put(keys, f'pose.bones["{bone.name}"].location', bone.location, frame)
            put(keys, f'pose.bones["{bone.name}"].scale', bone.scale, frame)
        samples.append(dict(frame=frame, yaw_degrees=math.degrees(yaw), anatomy=measured))
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    action = 'Foot R14 | quiet slow look around and return'
    prior.ac.write_keys(action, rig, keys)
    scene.frame_start, scene.frame_end, scene.render.fps = 61, 301, 30
    scene.frame_set(61)
    assert prior.limits(rig) == r['native_limits']
    result = args.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(result), compress=True)
    r.update(source=str(SOURCE), source_sha256=SOURCE_SHA, candidate=str(result), candidate_sha256=sha(result),
        action=action, start=61, end=301, fps=30, duration=8,
        authored_bones=[P+n for n in ('Head', 'Neck', 'Spine2')],
        allowed='Slow11deg look around and modest donor spine breath; approved limbs/feet/grips stay at rest',
        source_action_hashes=baseline_actions, samples=samples,
        gaze_scope='Look-around idle, not a blade-target gaze test.',
        author_status='PROPOSED quiet idle; fresh cloth and saved review pending')
    (args.out/'build.json').write_text(json.dumps(r, indent=2)+'\n')
    print('QUIET BODY SAVED', r['candidate_sha256'], flush=True)


if __name__ == '__main__':
    main()
