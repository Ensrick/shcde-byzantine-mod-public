"""Plant entry/guard ankles and counterrotate soles, without changing the body."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
from build_r17 import leg_pose


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    build=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==build['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    frame(121)
    initial={s:dict(ankle=fit.position(rig,rig.pose.bones[P+s+'Foot']).copy(),
        q=fit.world(rig,rig.pose.bones[P+s+'Foot']).to_quaternion()) for s in ('Right','Left')}
    old=rig.animation_data.action
    old.use_fake_user=True
    new=old.copy()
    new.name='Foot R17D | planted guard and supported cut'
    bag=prior.ac.channelbag(new,new.slots[0])
    bones=[P+s+n for s in ('Right','Left') for n in ('UpLeg','Leg','Foot')]
    curves={n:sorted([c for c in bag.fcurves if c.data_path==f'pose.bones["{n}"].rotation_quaternion'],
        key=lambda c:c.array_index) for n in bones}
    assert all(len(row)==4 for row in curves.values())
    previous={}
    samples=[]
    for i in range(301):
        f=i+1
        frame(f)
        if f>121:
            for side in ('Right','Left'):
                foot=rig.pose.bones[P+side+'Foot']
                target=fit.position(rig,foot) if 221<f<281 else initial[side]['ankle'].copy()
                guide=fit.position(rig,rig.pose.bones[P+side+'Leg'])
                q=fit.world(rig,foot).to_quaternion()
                _,yaw=(q@initial[side]['q'].inverted()).to_swing_twist('Z')
                foot_q=Quaternion(Vector((0,0,1)),yaw)@initial[side]['q'] if 221<f<281 else initial[side]['q']
                result=leg_pose(rig,side,target,guide,foot_q)
                samples.append(dict(frame=f,side=side,**result))
        if f==161:
            for n in bones:
                build['ready_pose'][n]['rotation']=list(rig.pose.bones[n].rotation_quaternion)
        for n in bones:
            q=rig.pose.bones[n].rotation_quaternion.copy()
            if n in previous:
                q.make_compatible(previous[n])
            previous[n]=q.copy()
            for c,value in zip(curves[n],q):
                key=c.keyframe_points[i]
                assert key.co.x==f and key.interpolation=='LINEAR'
                change=value-key.co.y
                key.co.y=value
                key.handle_left.y+=change
                key.handle_right.y+=change
    for row in curves.values():
        for c in row:
            c.update()
    prior.ac.play(rig,new)
    frame(121)
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    build.update(candidate=str(target),candidate_sha256=sha(target),action=new.name,
        feet_repair=dict(source_sha256=sha(a.source),changed_bones=bones,checks=samples,
            entry_guard_ankles='Original planted world goals',
            cut_ankles='Original source-supported step path',
            sole_orientation='Native rest pitch/roll plus source-relative yaw; ankle counterrotates, not locked in leg space.'))
    dump(a.out/'build.json',build)
    print('PLANTED ANKLES AND LEVEL SOLES SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
