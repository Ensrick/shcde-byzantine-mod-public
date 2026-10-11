"""Correct whole right-arm carry without changing wrists, gear or body timing."""
import argparse
import copy
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--source-sha',required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--yaw',type=float,default=-60)
    p.add_argument('--pitch',type=float,default=0)
    p.add_argument('--extra-fold',type=float,default=0)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(a.source)==a.source_sha
    build=json.loads(a.source.with_name('build.json').read_text())
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    frame(121)
    assets=compact_assets()
    guard=Guard(rig)
    guard.check()
    for action in bpy.data.actions:
        action.use_fake_user=True
    for material in bpy.data.materials:
        material.use_fake_user=True
    old_action=rig.animation_data.action
    keys,previous,rows={},{},[]
    for f in np.arange(1,build['end']+.01,.5):
        frame(float(f))
        upper=rig.pose.bones[P+'RightArm']
        fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(a.pitch))@Quaternion(Vector((0,0,1)),math.radians(a.yaw))@fit.world(rig,upper).to_quaternion())
        if a.extra_fold:
            fore=rig.pose.bones[P+'RightForeArm']
            fore.rotation_quaternion=fore.rotation_quaternion@Quaternion(Vector((0,0,-1)),math.radians(a.extra_fold))
            fit.update()
        metric=guard.check()
        for bone in rig.pose.bones:
            q=bone.rotation_quaternion.copy()
            if bone.name in (upper.name,P+'RightForeArm') and bone.name in previous:
                q.make_compatible(previous[bone.name])
            previous[bone.name]=q.copy()
            for path,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+path,value,float(f))
        rows.append(dict(frame=float(f),anatomy=metric))
        if f%30==0:
            print('R21 NATIVE CARRY KEYED',f,flush=True)
    rig.animation_data.action=None
    action=prior.ac.write_keys(old_action.name.replace('R20','R21'),rig,keys)
    frame(121)
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    result=copy.deepcopy(build)
    if a.extra_fold:
        result['carry_pose'][P+'RightForeArm']=pose(rig)[P+'RightForeArm']
    result.update(candidate=str(target),candidate_sha256=sha(target),action=action.name,
        rejected_source=str(a.source),rejected_source_sha256=a.source_sha,
        source_asset_hashes=assets,samples=rows,carry_correction=dict(upper_arm_world_yaw_degrees=a.yaw,upper_arm_world_pitch_degrees=a.pitch,extra_native_elbow_fold_degrees=a.extra_fold,
        unchanged=['all other bone channels','native original fists and wrists','attached gear sockets','timing','geometry','materials','limits']))
    dump(a.out/'build.json',result)
    print('R21 CARRY SAVED',sha(target),flush=True)

if __name__=='__main__':
    main()
