"""Reopened full action, protected assets, actual gear and frozen native samples."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'sword_inspection_idle_r12'))
from common import P, SWORD, fit, prior, sha
from build_idle import MotionGuard


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--quiet', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    bake = json.loads(a.source.with_name('bake.json').read_text())
    build = json.loads(Path(bake['body_build']).read_text())
    assert sha(a.source) == bake['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(build['start'])
    for name in build['mounts']:
        obj = bpy.data.objects[name]
        obj.hide_viewport = False
        obj.hide_set(False)
    fit.update()
    guard = MotionGuard(rig)
    for name in guard.fixed:
        s = build['source_pose'][name]
        guard.fixed[name] = (tuple(s['rotation']),tuple(s['location']),tuple(s['scale']))
    previous, first = None, None
    steps, mount_error, idle_limb_error = 0, 0, 0
    samples = []
    for frame in np.arange(bake['start'], bake['end']+.01, .5):
        scene.frame_set(int(frame), subframe=frame%1)
        measured = guard.check()
        pose = {b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
        if previous:
            steps = max(steps,max(math.degrees(q.rotation_difference(previous[n]).angle) for n,q in pose.items()))
        if first is None:
            first = pose
        previous = pose
        for name, record in build['mounts'].items():
            actual = fit.world(rig,rig.pose.bones[P+record['bone']]).inverted() @ bpy.data.objects[name].matrix_world
            mount_error = max(mount_error,float(np.max(np.abs(np.array(actual)-np.array(record['matrix'])))))
        if a.quiet:
            for n,q in pose.items():
                if n not in {P+'Head',P+'Neck',P+'Spine2'}:
                    idle_limb_error = max(idle_limb_error,math.degrees(q.rotation_difference(Quaternion(build['source_pose'][n]['rotation'])).angle))
        samples.append(dict(frame=float(frame),anatomy=measured))
    endpoint = max(math.degrees(q.rotation_difference(first[n]).angle) for n,q in pose.items())
    assert steps < 3 and mount_error < 3e-5 and endpoint < .01
    assert idle_limb_error < .01
    negatives = []
    scene.frame_set(181)
    hand = rig.pose.bones[P+'RightHand']
    for degrees in (-120,120):
        original = tuple(hand.rotation_quaternion)
        try:
            guard.attempt(lambda:setattr(hand,'rotation_quaternion',hand.rotation_quaternion @ Quaternion(Vector((0,1,0)),math.radians(degrees))))
            raise AssertionError('Excessive wrist twist accepted')
        except ValueError as e:
            assert tuple(hand.rotation_quaternion) == original
            negatives.append(dict(degrees=degrees,rejected=True,rollback_exact=True,reason=str(e)))
    print('FULL NATIVE JOINT/MOUNT CHECK', len(samples), steps, mount_error, flush=True)
    geometry = []
    body = bpy.data.objects['Foot R1 | body']
    for frame in np.linspace(bake['start'],bake['end'],25):
        scene.frame_set(int(frame),subframe=frame%1)
        garments = {g['role']:fit.evaluated(bpy.data.objects[g['display']]) for g in bake['garments']}
        glove = prior.regions.selection(body,['RightHand','RightHandThumb','RightHandIndex','RightHandMiddle','RightHandRing','RightHandPinky'],.35)
        assert glove[2]['vertices'] > 20 and glove[2]['triangles'] > 20
        row = dict(frame=float(frame),glove_selection=glove[2],garments={})
        helmet = fit.evaluated(bpy.data.objects['Helmet'])
        shield = fit.evaluated(bpy.data.objects['R9 board | templar_heater'])
        row['shield_helmet'] = len(fit.crossings(*shield,*helmet))
        row['sword_glove_metal'] = {name:len(fit.crossings(*fit.evaluated(bpy.data.objects[name]),*glove[:2]))
            for name in SWORD if not name.endswith('Hild_low')}
        assert row['shield_helmet'] == 0 and not any(row['sword_glove_metal'].values())
        for role,surface in garments.items():
            contacts = {name:len(fit.crossings(*surface,*fit.evaluated(bpy.data.objects[name])))
                for name in SWORD+['Foot R1 | short sheath']}
            contacts['right glove'] = len(fit.crossings(*surface,*glove[:2]))
            contacts['body'] = len(fit.crossings(*surface,*fit.evaluated(body)))
            row['garments'][role] = contacts
        fore = prior.regions.selection(body,['RightForeArm'],.55)
        torso = prior.regions.selection(body,['Spine'],.55)
        row['forearm_torso'] = len(fit.crossings(*fore[:2],*torso[:2]))
        assert row['forearm_torso'] == 0
        geometry.append(row)
        print('ACTUAL GARMENT CONTACTS', frame, row['garments'], flush=True)
    raw = np.load(a.source.with_name('native_cloth.npz'))
    for g in bake['garments']:
        obj = bpy.data.objects[g['display']]
        assert len(obj.data.shape_keys.key_blocks) == len(raw[g['role']])+1
        for frame in np.linspace(bake['start'],bake['end'],5).astype(int):
            key = obj.data.shape_keys.key_blocks[f'Native {frame:04d}']
            stored = np.array([list(v.co) for v in key.data],dtype=np.float32)
            assert np.array_equal(stored,raw[g['role']][frame-1])
    enabled = [(o.name,m.name) for o in scene.objects for m in o.modifiers
        if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
    assert not enabled
    print('AUDIT protected asset/action identity',flush=True)
    assets, limits = prior.assets()
    for kind,bank in build['source_asset_hashes'].items():
        assert all(assets[kind].get(n)==value for n,value in bank.items()),kind
    actions = prior.actions()
    assert all(actions.get(n)==value for n,value in build['source_action_hashes'].items())
    assert prior.limits(rig) == build['native_limits']
    record = dict(candidate_sha256=sha(a.source),body_build=build['candidate_sha256'],
        quiet=a.quiet,joint_phases=len(samples),geometry_phases=len(geometry),samples=samples,
        max_half_frame_step=steps,max_mount_error=mount_error,body_loop_endpoint_degrees=endpoint,
        quiet_fixed_limbs_degrees=idle_limb_error,negative_tests=negatives,
        geometry=geometry,protected_counts=build['protected_counts'],
        source_actions_preserved=len(build['source_action_hashes']),raw_keys_exact=True,
        final_live_physics=enabled,source_assets_preserved=True,native_limits_preserved=True,
        cloth_loop_local={g['role']:g['end_start_max_delta'] for g in bake['garments']},
        limits='Self-audit. Sampled triangle crossings, not full containment; scoped native guard, not clinical ROM. Author review pending.')
    a.out.write_text(json.dumps(record,indent=2)+'\n')
    print('SAVED-FILE AUDIT COMPLETE',a.out,flush=True)


if __name__ == '__main__':
    main()
