"""Copy the native action; adjust only supporting upper arm for thigh clearance."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    build=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==build['candidate_sha256']
    trials=json.loads((ROOT/'shield_support_dense_trials.json').read_text())
    chosen=next(r for r in trials if r['maximum']==0)
    assert chosen['degrees_outward']==8
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    old=rig.animation_data.action
    old.use_fake_user=True
    new=old.copy()
    new.name='Foot R17C | supported shield guard, cut and recovery'
    bag=prior.ac.channelbag(new,new.slots[0])
    bone=P+'LeftArm'
    curves=sorted([c for c in bag.fcurves if c.data_path==f'pose.bones["{bone}"].rotation_quaternion'],key=lambda c:c.array_index)
    assert len(curves)==4
    original=Quaternion(build['source_pose'][bone]['rotation'])
    ready=Quaternion(chosen['local'])
    previous=None
    for i in range(len(curves[0].keyframe_points)):
        points=[c.keyframe_points[i] for c in curves]
        f=points[0].co.x
        q=original.copy() if f<=121 else original.slerp(ready,smooth((f-121)/40))
        if previous is not None:
            q.make_compatible(previous)
        previous=q.copy()
        for k,value in zip(points,q):
            assert k.interpolation=='LINEAR'
            delta_y=value-k.co.y
            k.co.y=value
            k.handle_left.y+=delta_y
            k.handle_right.y+=delta_y
    for c in curves:
        c.update()
    prior.ac.play(rig,new)
    frame(121)
    bpy.context.preferences.filepaths.save_version=0
    target=a.out/'inspection_precloth.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    build['ready_pose'][bone]['rotation']=list(ready)
    build.update(candidate=str(target),candidate_sha256=sha(target),action=new.name,
        support_repair=dict(source_sha256=sha(a.source),degrees_outward=chosen['degrees_outward'],
            changed_bones=[bone],grasp_and_socket_unchanged=True,trials_sha256=sha(ROOT/'shield_support_dense_trials.json')))
    dump(a.out/'build.json',build)
    print('DENSE-PASS SUPPORT REPAIR SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
