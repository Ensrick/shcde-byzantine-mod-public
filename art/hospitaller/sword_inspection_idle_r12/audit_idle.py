"""Reopen actual frozen motion; inspect native joints, mounts and real surfaces."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from build_idle import MotionGuard,AUTHORED


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    r=json.loads(a.source.with_name('bake.json').read_text())
    build=json.loads(Path(r['body_build']).read_text())
    assert sha(a.source)==r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    scene.frame_set(r['start'])
    # Hidden alternatives are excluded from normal depsgraph evaluation. Inspect
    # their actual native mounts without changing production render visibility.
    for name in build['mounts']:
        obj=bpy.data.objects[name]
        obj.hide_viewport=False
        obj.hide_set(False)
    fit.update()
    print('AUDIT source identity and original curves',flush=True)
    assets,limitations=prior.assets()
    for kind,bank in build['source_asset_hashes'].items():
        assert all(assets[kind].get(n)==value for n,value in bank.items()),'Source identity changed: '+kind
    after_actions=prior.actions()
    assert all(after_actions.get(n)==value for n,value in build['source_action_hashes'].items())
    assert prior.limits(rig)==build['native_limits']
    print('AUDIT native half-frame joints and evaluated kit mounts',flush=True)
    guard=MotionGuard(rig)
    for name in guard.fixed:
        s=build['source_pose'][name]
        guard.fixed[name]=(tuple(s['rotation']),tuple(s['location']),tuple(s['scale']))
    observed=[]
    previous=None
    max_step=0
    mount_error=0
    first=None
    for frame in np.arange(r['start'],r['end']+.01,.5):
        scene.frame_set(int(frame),subframe=frame%1)
        measured=guard.check()
        pose={b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
        if previous:
            max_step=max(max_step,max(math.degrees(q.rotation_difference(previous[n]).angle) for n,q in pose.items()))
        previous=pose
        if first is None:
            first=pose
        for name,record in build['mounts'].items():
            hand=rig.pose.bones[P+record['bone']]
            actual=fit.world(rig,hand).inverted()@bpy.data.objects[name].matrix_world
            mount_error=max(mount_error,float(np.max(np.abs(np.array(actual)-np.array(record['matrix'])))))
        observed.append(dict(frame=float(frame),anatomy=measured,
            hand=list(fit.position(rig,rig.pose.bones[P+'RightHand'])),
            blade=list(fit.world(rig,rig.pose.bones[P+'RightHand']).to_quaternion()@Vector(build['r8_sword_axis']))))
    endpoint=max(math.degrees(q.rotation_difference(first[n]).angle) for n,q in pose.items())
    assert max_step<3 and mount_error<3e-5 and endpoint<.01,(max_step,mount_error,endpoint)
    negatives=[]
    scene.frame_set(181)
    hand=rig.pose.bones[P+'RightHand']
    for degrees in (-120,120):
        before=tuple(hand.rotation_quaternion)
        try:
            guard.attempt(lambda:setattr(hand,'rotation_quaternion',hand.rotation_quaternion@
                Quaternion(Vector((0,1,0)),math.radians(degrees))))
            raise AssertionError('Excessive native wrist roll accepted')
        except ValueError as error:
            assert tuple(hand.rotation_quaternion)==before
            negatives.append(dict(degrees=degrees,rejected=True,exact_rollback=True,reason=str(error)))
    geometry=[]
    mantle,cloak=[bpy.data.objects[g['display']] for g in r['garments']]
    body=bpy.data.objects['Foot R1 | body']
    selected_board=bpy.data.objects['R9 board | templar_heater']
    for frame in np.linspace(r['start'],r['end'],25):
        scene.frame_set(int(frame),subframe=frame%1)
        surfaces={name:fit.evaluated(obj) for name,obj in
            [('body',body),('helmet',bpy.data.objects['Helmet']),('mantle',mantle),('cloak',cloak),('shield',selected_board)]}
        actual={}
        glove=prior.regions.selection(body,['RightHand','RightHandThumb','RightHandIndex',
            'RightHandMiddle','RightHandRing','RightHandPinky'],.35)
        assert glove[2]['vertices']>20 and glove[2]['triangles']>20
        glove_metal={}
        for name in SWORD:
            weapon=fit.evaluated(bpy.data.objects[name])
            actual[name]={role:len(fit.crossings(*weapon,*mesh)) for role,mesh in surfaces.items()
                          if not (name.endswith('Hild_low') and role=='body')}
            if not name.endswith('Hild_low'):
                glove_metal[name]=len(fit.crossings(*weapon,*glove[:2]))
        arms={}
        for side in ('Right','Left'):
            selected=prior.regions.selection(body,[side+'Arm',side+'ForeArm'],.35)
            arms[side]=dict(selection=selected[2],mantle_crossings=len(fit.crossings(*surfaces['mantle'],*selected[:2])))
            assert selected[2]['vertices']>50 and selected[2]['triangles']>50
        fore=prior.regions.selection(body,['RightForeArm'],.55)
        torso=prior.regions.selection(body,['Spine'],.55)
        garment_body={role:len(fit.crossings(*surfaces[role],*surfaces['body'])) for role in ('mantle','cloak')}
        row=dict(frame=float(frame),sword=actual,arms=arms,garment_body=garment_body,
            glove_selection=glove[2],glove_metal=glove_metal,
            forearm_torso=len(fit.crossings(*fore[:2],*torso[:2])),
            blade_min_z=min(v.z for v in fit.evaluated(bpy.data.objects[SWORD[0]])[0]))
        geometry.append(row)
        print('ACTUAL GEOMETRY',frame,json.dumps(row),flush=True)
    npz=np.load(a.source.with_name('native_cloth.npz'))
    frozen_errors={}
    frozen_precision={}
    for g in r['garments']:
        obj=bpy.data.objects[g['display']]
        after=[m for m in obj.modifiers if m.type in ('SMOOTH','SUBSURF','SOLIDIFY')]
        for mod in after:
            mod.show_viewport=False
        errors=[]
        precision=[]
        for frame in (61,121,181,241,301):
            scene.frame_set(frame)
            ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh=ev.to_mesh()
            actual=np.array([list(v.co) for v in mesh.vertices])
            ev.to_mesh_clear()
            error=float(np.max(np.abs(actual-npz[g['role']][frame-1])))
            errors.append(error)
            keys=obj.data.shape_keys.key_blocks
            stored=np.array([list(v.co) for v in keys[f'Native {frame:04d}'].data],dtype=np.float32)
            assert np.array_equal(stored,npz[g['role']][frame-1]),'Stored native sample changed'
            actual_time=obj.data.shape_keys.eval_time
            key_time=keys[f'Native {frame:04d}'].frame
            neighbor=frame+1 if actual_time>key_time else frame-1
            gap=abs(keys[f'Native {neighbor:04d}'].frame-key_time)
            clock_fraction=abs(actual_time-key_time)/gap
            adjacent_delta=float(np.max(np.abs(npz[g['role']][neighbor-1]-npz[g['role']][frame-1])))
            bound=adjacent_delta*clock_fraction+2e-6
            assert error<=bound,('Native playback exceeds measured clock-rounding bound',g['role'],frame,error,bound)
            precision.append(dict(frame=frame,key_error=0,evaluated_error=error,
                actual_time=actual_time,key_time=key_time,rounding_bound=bound))
        for mod in after:
            mod.show_viewport=True
        frozen_errors[g['role']]=max(errors)
        frozen_precision[g['role']]=precision
    report=dict(candidate_sha256=r['candidate_sha256'],source_sha256=HASH,
        protected_counts=build['protected_counts'],source_assets_preserved=True,
        source_actions_preserved=len(build['source_action_hashes']),native_limits_preserved=True,
        joint_samples=observed,maximum_half_frame_step_degrees=max_step,maximum_mount_error=mount_error,
        body_loop_endpoint_degrees=endpoint,negative_tests=negatives,geometry_samples=geometry,
        gaze_hold_max_error_degrees=max(g['look_error_degrees'] for g in build['gaze_samples'] if g['weight']>.999),
        frozen_native_error=frozen_errors,raw_cloth_sha256=r['raw_samples_sha256'],
        frozen_native_precision=frozen_precision,
        garment_loop_max_delta={g['role']:g['end_start_max_delta'] for g in r['garments']},
        limits='Self-audit. Native guard is scoped and conservative, not clinical ROM. Geometry checks are sampled triangle crossings, not all containment/finger/strap checks. Cloth loop closure/author naturalness separately reviewed.',
        limitations=limitations,author_status='pending')
    a.out.write_text(json.dumps(report,indent=2)+'\n')
    print('AUDIT COMPLETE',len(observed),'joint phases /',len(geometry),'surface phases',flush=True)


if __name__=='__main__':
    main()
