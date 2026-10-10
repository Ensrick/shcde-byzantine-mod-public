"""Complete slow inspection with native hinge and unchanged physical grasp."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ac=prior.ac
START, END, FPS = 61, 301, 30
ACTION='Foot R12 | slow sword inspection and return'
AUTHORED={P+n for n in ('RightArm','RightForeArm','Spine2','Neck','Head')}


class MotionGuard(native.RestGuard):
    """Same anatomy/native limits; this action additionally permits gaze/breathing."""
    def __init__(self,rig):
        super().__init__(rig)
        self.fixed={n:values for n,values in self.fixed.items() if n not in AUTHORED}


def smooth(value):
    value=max(0,min(1,value))
    return value**3*(10+value*(-15+6*value))


def envelope(t,a,b,c,d):
    return smooth((t-a)/(b-a)) if t<b else 1 if t<c else 1-smooth((t-c)/(d-c))


def put(keys,path,values,frame):
    for index,value in enumerate(values):
        keys.setdefault((path,index),[]).extend((frame,value))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    scene,rig=open_source()
    receipt=json.loads(SOURCE.with_name('fit.json').read_text())
    baseline_assets,limitations=prior.assets()
    baseline_actions=prior.actions()
    native_limits=prior.limits(rig)
    for action in bpy.data.actions:
        action.use_fake_user=True
    rig.animation_data_clear()
    original={b.name:(b.rotation_quaternion.copy(),b.location.copy(),b.scale.copy()) for b in rig.pose.bones}
    guard=MotionGuard(rig)
    guard.check()
    original_world={n:fit.world(rig,rig.pose.bones[P+n]).to_quaternion() for n in ('RightArm','Neck','Head')}
    mounts={}
    gear=SWORD+[n for shape in json.loads(scene['r9_shields']).values() for n in shape['objects']]
    gear+=['R6 shield | templar_heater | Handle','R6 shield | templar_heater | Strap']
    gear=list(dict.fromkeys(gear))
    for name in gear:
        bone='RightHand' if name in SWORD else 'LeftHand'
        obj=bpy.data.objects[name]
        mounts[name]=(bone,fit.world(rig,rig.pose.bones[P+bone]).inverted()@obj.matrix_world)
        obj.animation_data_clear()
    donor_path=ART/'shared_humanoid/assets/UAL2_Standard.glb'
    assert sha(donor_path)=='8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8'
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(donor_path))
    imported=set(bpy.data.objects)-before
    donor=next(o for o in imported if o.type=='ARMATURE')
    ac.play(donor,bpy.data.actions['Idle_Shield_Loop'])
    scene.frame_set(0)
    donor_ref=donor.pose.bones['spine_03'].rotation_quaternion.copy()
    for obj in imported:
        obj.hide_render=True
    keys,prop_keys={}, {n:{} for n in gear}
    sampled=[]
    for frame in range(1,END+1):
        t=(frame-START)/FPS
        scene.frame_set((frame-START)%75)
        donor_q=donor.pose.bones['spine_03'].rotation_quaternion.copy()
        for name,(q,loc,scale) in original.items():
            bone=rig.pose.bones[name]
            bone.rotation_quaternion=q
            bone.location=loc
            bone.scale=scale
        fit.update()
        lift=envelope(t,.6,2.8,4.7,7.4)
        gaze=envelope(t,1.1,3.1,4.7,6.8)
        breath=math.sin(math.pi*max(0,min(1,t/8)))**2*.3
        rig.pose.bones[P+'Spine2'].rotation_quaternion=ac.layered_rotation(original[P+'Spine2'][0],donor_ref,donor_q,breath)
        fit.update()
        upper,lower,hand=[rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
        current=fit.world(rig,upper).to_quaternion()
        fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(-16*lift))@current)
        lower.rotation_quaternion=original[lower.name][0]@Quaternion(Vector((0,0,-1)),math.radians(90*lift))
        fit.update()
        neck=rig.pose.bones[P+'Neck']
        fit.set_rotation(rig,neck,Quaternion(Vector((0,0,1)),math.radians(-8*gaze))@fit.world(rig,neck).to_quaternion())
        head=rig.pose.bones[P+'Head']
        fit.set_rotation(rig,head,Quaternion(Vector((0,0,1)),math.radians(-15*gaze))@
            Quaternion(Vector((1,0,0)),math.radians(8*gaze))@fit.world(rig,head).to_quaternion())
        measured=guard.check()
        for name,(bone,mount) in mounts.items():
            obj=bpy.data.objects[name]
            obj.matrix_world=fit.world(rig,rig.pose.bones[P+bone])@mount
            q=obj.rotation_quaternion.copy() if obj.rotation_mode=='QUATERNION' else obj.matrix_basis.to_quaternion()
            obj.rotation_mode='QUATERNION'
            obj.rotation_quaternion=q
            put(prop_keys[name],'location',obj.location,frame)
            put(prop_keys[name],'rotation_quaternion',q,frame)
            put(prop_keys[name],'scale',obj.scale,frame)
        for bone in rig.pose.bones:
            put(keys,f'pose.bones["{bone.name}"].rotation_quaternion',bone.rotation_quaternion,frame)
            put(keys,f'pose.bones["{bone.name}"].location',bone.location,frame)
            put(keys,f'pose.bones["{bone.name}"].scale',bone.scale,frame)
        sampled.append(dict(frame=frame,lift=lift,gaze=gaze,anatomy=measured,
            hand=list(fit.position(rig,hand)),blade=list(fit.world(rig,hand).to_quaternion()@Vector(receipt['r8_sword_axis']))))
        if frame%60==0:
            print('KEYED CONNECTED MOTION',frame,flush=True)
    ac.write_keys(ACTION,rig,keys)
    for name,bank in prop_keys.items():
        ac.write_keys('Foot R12 | follow preserved hand | '+name,bpy.data.objects[name],bank)
    for obj in imported:
        bpy.data.objects.remove(obj,do_unlink=True)
    scene.frame_start,scene.frame_end=START,END
    scene.render.fps=FPS
    scene.frame_set(START)
    assert prior.limits(rig)==native_limits
    after_assets,_=prior.assets()
    changed=[(k,n) for k,bank in baseline_assets.items() for n,value in bank.items() if after_assets[k].get(n)!=value]
    added={k:sorted(set(after_assets[k])-set(bank)) for k,bank in baseline_assets.items()}
    (args.out/'preservation_pre_save.json').write_text(json.dumps(dict(changed=changed,added=added),indent=2)+'\n')
    assert not changed,'Original asset identity changed: '+str(changed)
    after_actions=prior.actions()
    assert all(after_actions.get(n)==value for n,value in baseline_actions.items())
    output=args.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    report=dict(source=str(SOURCE),source_sha256=HASH,candidate=str(output),candidate_sha256=sha(output),
        action=ACTION,start=START,end=END,fps=FPS,duration=8,authored_bones=sorted(AUTHORED),
        allowed='Right upper arm/elbow lift, subtle donor spine breath, neck/head look; native fingers/wrist held',
        source_asset_hashes=baseline_assets,source_action_hashes=baseline_actions,native_limits=native_limits,
        protected_counts={k:len(v) for k,v in baseline_assets.items()},limitations=limitations,
        mounts={n:dict(bone=b,matrix=[list(row) for row in m]) for n,(b,m) in mounts.items()},
        source_pose={n:dict(rotation=list(q),location=list(loc),scale=list(scale)) for n,(q,loc,scale) in original.items()},
        r8_sword_axis=receipt['r8_sword_axis'],samples=sampled,
        donor=dict(path=str(donor_path),sha256=sha(donor_path),action='Idle_Shield_Loop',
            contribution='Small spine-only relative motion around protected stance; arms/gaze are newly authored, not copied from donor'),
        author_status='PROPOSED complete inspection; cloth and saved-file audit pending')
    (args.out/'build.json').write_text(json.dumps(report,indent=2)+'\n')
    print('COMPLETE BODY READY',output,report['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()
