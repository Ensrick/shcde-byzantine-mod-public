"""Compare the actual saved hand/weapon path and protected body against R30."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *

SOURCE_SHA='7800d7a6e3a2237432783759e25be43da9af3db8d963f4a5882e800abfdb15e7'


def sample(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    for n in SWORD:
        bpy.data.objects[n].hide_set(False)
        bpy.data.objects[n].hide_viewport=False
    rows=[]
    for f in np.arange(121,193.001,.5):
        frame(float(f))
        blade,grip=[fit.evaluated(bpy.data.objects[n])[0] for n in SWORD[:2]]
        axis=(sum(blade,Vector())/len(blade)-sum(grip,Vector())/len(grip)).normalized()
        high=max(v.dot(axis) for v in blade)
        tip_points=[v for v in blade if high-v.dot(axis)<.001]
        tip=sum(tip_points,Vector())/len(tip_points)
        rows.append(dict(frame=float(f),hand=list(fit.position(rig,rig.pose.bones[P+'RightHand'])),
                         blade_axis=list(axis),tip=list(tip),raw=pose(rig)))
    return rows


def metrics(rows):
    core=[r for r in rows if 141<=r['frame']<=165]
    pre=next(r for r in rows if r['frame']==141)
    peak=next(r for r in rows if r['frame']==157)
    return dict(core_frames=[141,165],core_samples=len(core),
                hand_lateral_range=max(r['hand'][0] for r in core)-min(r['hand'][0] for r in core),
                tip_lateral_range=max(r['tip'][0] for r in core)-min(r['tip'][0] for r in core),
                drive_forward_travel=pre['hand'][1]-peak['hand'][1])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    build=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==build['candidate_sha256'] and sha(Path(build['source']))==SOURCE_SHA
    baseline=sample(Path(build['source']))
    actual=sample(a.source)
    old,new=metrics(baseline),metrics(actual)
    maximum_body=maximum_axis=maximum_yz=0.
    rows=[]
    for before,after in zip(baseline,actual):
        assert before['frame']==after['frame']
        f=before['frame']
        for n,old_pose in before['raw'].items():
            now=after['raw'][n]
            if n not in (P+'RightArm',P+'RightForeArm'):
                old_q,new_q=np.array(old_pose['rotation']),np.array(now['rotation'])
                if old_q@new_q<0:
                    new_q=-new_q
                maximum_body=max(maximum_body,float(np.abs(old_q-new_q).max()))
            for field in ('location','scale'):
                maximum_body=max(maximum_body,float(np.abs(np.array(old_pose[field])-now[field]).max()))
        axis_error=(Vector(before['blade_axis'])-Vector(after['blade_axis'])).length
        yz=max(abs(before['hand'][i]-after['hand'][i]) for i in (1,2))
        maximum_axis=max(maximum_axis,axis_error)
        maximum_yz=max(maximum_yz,yz)
        rows.append(dict(frame=f,old_hand=before['hand'],new_hand=after['hand'],
                         old_tip=before['tip'],new_tip=after['tip'],blade_vector_error=axis_error))
    passed=(old['hand_lateral_range']>.5 and new['hand_lateral_range']<2e-5 and
            new['drive_forward_travel']>1 and maximum_body<2e-6 and maximum_axis<2e-5 and maximum_yz<2e-5)
    result=dict(candidate_sha256=build['candidate_sha256'],source_sha256=SOURCE_SHA,
        status='PASS scoped straight hand path' if passed else 'FAIL scoped straight hand path',
        samples=len(rows),baseline=old,candidate=new,maximum_protected_raw_body_difference=maximum_body,
        maximum_blade_vector_difference=maximum_axis,maximum_hand_yz_difference=maximum_yz,rows=rows,
        limitations=['World-X lateral lane and world-negative-Y forward travel for this fixed actor/camera frame.',
            'Hand line does not prove tip line, natural arms, contacts, ready joins, cloth or author approval.',
            'Actual sword-tip drift reported separately, not hidden by the passing hand criterion.'])
    dump(a.out,result)
    assert passed,result
    print(result['status'],old,new,maximum_body,maximum_axis,maximum_yz,flush=True)


if __name__=='__main__':
    main()
