"""Saved source equality for protected controls, support targets and guard negatives."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r33'))
from straight import *


def data(path,mapping):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    rows=[]
    for f,s in mapping:
        frame(s)
        feet={side:dict(position=list(fit.position(rig,rig.pose.bones[P+side+'Foot'])),
            rotation=list(fit.world(rig,rig.pose.bones[P+side+'Foot']).to_quaternion())) for side in ('Right','Left')}
        rows.append(dict(frame=f,pose=pose(rig),feet=feet))
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    build=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==build['candidate_sha256'] and sha(SOURCE)==SOURCE_SHA
    mapping=[(float(f),float(np.interp(f,[r['frame'] for r in build['timewarp']],[r['source'] for r in build['timewarp']]))) for f in np.arange(121,193.001,.25)]
    old=data(SOURCE,mapping)
    actual=data(a.source,[(f,f) for f,_ in mapping])
    allowed={P+n for n in build['body_changes']}|{P+'Right'+n for n in ('Arm','ForeArm','Hand')}
    max_raw=max_foot=max_rotation=0.
    for before,after in zip(old,actual):
        for name,raw in before['pose'].items():
            if name not in allowed:
                q,r=np.array(raw['rotation']),np.array(after['pose'][name]['rotation'])
                if q@r<0:
                    r=-r
                max_raw=max(max_raw,float(np.abs(q-r).max()))
            for field in ('location','scale'):
                if field=='location' and name==P+'Hips':
                    continue
                max_raw=max(max_raw,float(np.abs(np.array(raw[field])-after['pose'][name][field]).max()))
        for side in ('Right','Left'):
            old_foot,new_foot=before['feet'][side],after['feet'][side]
            max_foot=max(max_foot,(Vector(old_foot['position'])-Vector(new_foot['position'])).length)
            q,r=np.array(old_foot['rotation'],dtype=np.float64),np.array(new_foot['rotation'],dtype=np.float64)
            q/=np.linalg.norm(q)
            r/=np.linalg.norm(r)
            max_rotation=max(max_rotation,math.degrees(2*math.acos(min(1.,abs(float(q@r))))))
    assert max_raw<2e-6,max_raw
    frame(121)
    rig=bpy.data.objects['Templar']
    guard=WristGuard(rig)
    saved=pose(rig)
    guard.check()
    negatives=[]
    for name in ('finger','hyperextension','disabled native hinge'):
        restore(rig,saved)
        if name=='finger':
            bone=rig.pose.bones[P+'RightHandIndex1']
            bone.rotation_quaternion=bone.rotation_quaternion@Quaternion((1,0,0),math.radians(10))
        elif name=='hyperextension':
            bone=rig.pose.bones[P+'RightForeArm']
            e=bone.rotation_quaternion.to_euler('XYZ')
            e.z=guard.native_profile()['max_z']+math.radians(10)
            bone.rotation_quaternion=e.to_quaternion()
        else:
            rig.pose.bones[P+'RightForeArm'].constraints[native.CONSTRAINT_NAME].mute=True
        fit.update()
        try:
            guard.check()
        except Exception as error:
            negatives.append(dict(fixture=name,rejected=True,reason=str(error)))
        else:
            raise AssertionError(('Guard accepted invalid native state',name))
        rig.pose.bones[P+'RightForeArm'].constraints[native.CONSTRAINT_NAME].mute=False
    restore(rig,saved)
    guard.check()
    assert prior.limits(rig)==build['native_limits']
    result=dict(candidate_sha256=sha(a.source),source_sha256=SOURCE_SHA,
        status='PASS protected controls/native bounds; foot metrics separately reported',samples=len(actual),
        maximum_protected_raw_control_difference=max_raw,maximum_source_foot_position_error=max_foot,
        maximum_source_foot_rotation_error_degrees=max_rotation,foot_position_gate=2e-5,
        foot_support_passed=max_foot<2e-5,allowed_rotation_changes=sorted(allowed),allowed_translation_changes=[P+'Hips'],
        negative_native_fixtures=negatives,native_bounds=guard.limits,
        scope='Actual saved source/candidate controls and world foot targets. Not whole-foot skin contact, motion quality or author approval.')
    dump(a.out,result)
    print(result['status'],max_raw,max_foot,max_rotation,flush=True)


if __name__=='__main__':
    main()
