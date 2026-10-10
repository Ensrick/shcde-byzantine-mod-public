"""Fit gaze to the actual moving blade, not an assumed left/right angle."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Quaternion,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from build_idle import MotionGuard,envelope,put
ac=prior.ac


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    r=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    scene.frame_set(r['start'])
    guard=MotionGuard(rig)
    # Keep the real grasp exact between keys too, not only at integer pose samples.
    for name,record in r['mounts'].items():
        obj=bpy.data.objects[name]
        desired=fit.world(rig,rig.pose.bones[P+record['bone']])@Matrix(record['matrix'])
        if obj.animation_data and obj.animation_data.action:
            obj.animation_data.action.use_fake_user=True
        obj.animation_data_clear()
        obj.matrix_world=desired
        constraint=obj.constraints.new('CHILD_OF')
        constraint.name='R12 | exact inherited physical grasp'
        constraint.target,constraint.subtarget=rig,P+record['bone']
        constraint.inverse_matrix=fit.world(rig,rig.pose.bones[P+record['bone']]).inverted()
    fit.update()
    blade=bpy.data.objects[SWORD[0]]
    lo,hi=min(v.co.x for v in blade.data.vertices),max(v.co.x for v in blade.data.vertices)
    target_local=Vector((hi-.55*(hi-lo),0,0))
    action=rig.animation_data.action.copy()
    action.name='Foot R12 | slow sword inspection with blade-aware gaze'
    ac.play(rig,action)
    keys={}
    measured=[]
    for frame in range(1,r['end']+1):
        scene.frame_set(frame)
        t=(frame-r['start'])/r['fps']
        weight=envelope(t,1.1,3.1,4.7,6.8)
        for suffix in ('Neck','Head'):
            bone=rig.pose.bones[P+suffix]
            bone.rotation_quaternion=Quaternion(r['source_pose'][bone.name]['rotation'])
        fit.update()
        head,neck=rig.pose.bones[P+'Head'],rig.pose.bones[P+'Neck']
        eye=fit.world(rig,head)@Vector((0,.55,.1))
        target=blade.matrix_world@target_local
        direction=(target-eye).normalized()
        forward=fit.world(rig,head).to_quaternion()@Vector((0,0,1))
        yaw=math.atan2(direction.x,-direction.y)-math.atan2(forward.x,-forward.y)
        yaw=math.atan2(math.sin(yaw),math.cos(yaw))
        pitch=math.atan2(direction.z,math.hypot(direction.x,direction.y))-math.asin(forward.z)
        yaw=max(math.radians(-35),min(math.radians(35),yaw))*weight
        pitch=max(math.radians(-25),min(math.radians(25),pitch))*weight
        fit.set_rotation(rig,neck,Quaternion(Vector((0,0,1)),yaw/3)@fit.world(rig,neck).to_quaternion())
        fit.set_rotation(rig,head,Quaternion(Vector((0,0,1)),yaw*2/3)@
            Quaternion(Vector((1,0,0)),-pitch)@fit.world(rig,head).to_quaternion())
        guard.check()
        for bone in (neck,head):
            put(keys,f'pose.bones["{bone.name}"].rotation_quaternion',bone.rotation_quaternion,frame)
        actual=fit.world(rig,head).to_quaternion()@Vector((0,0,1))
        measured.append(dict(frame=frame,weight=weight,yaw=math.degrees(yaw),pitch=math.degrees(pitch),
            target=list(target),eye=list(eye),look_error_degrees=math.degrees(actual.angle(direction))))
    ac.replace_keys(action,keys)
    scene.frame_set(r['start'])
    bpy.context.preferences.filepaths.save_version=0
    target=a.out/'inspection_precloth.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    r.update(previous_body_sha256=r['candidate_sha256'],candidate=str(target),candidate_sha256=sha(target),
        action=action.name,gaze_samples=measured,gaze_method='Original eyes/head-forward local frame, actual 55-percent blade point, bounded neck/head turn and pitch',
        gear_motion='Direct native CHILD_OF dependency preserves exact physical fist-relative mount at fractional frames; earlier dense prop-key audition retained inactive')
    (a.out/'build.json').write_text(json.dumps(r,indent=2)+'\n')
    print('BLADE-AWARE GAZE SAVED',r['candidate_sha256'],
        max(m['look_error_degrees'] for m in measured if m['weight']>.999),flush=True)


if __name__=='__main__':
    main()
