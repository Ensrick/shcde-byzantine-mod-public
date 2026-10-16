"""Test native continuous joint paths, rather than disconnected endpoint IK banks."""
import sys
from pathlib import Path
from mathutils import Euler

sys.path.insert(0,str(Path(__file__).resolve().parent))
from straight import *


def clock(f):
    if f<=153:
        return float(max(121,min(153,f)))
    if f<=177:
        return 153-(f-153)/2
    return max(121,141-(f-177)*20/16)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--cache',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    cache=json.loads(a.cache.read_text())
    assert cache['source_sha256']==SOURCE_SHA and sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=NormalThrust(rig,guard)
    original=json.loads(SOURCE.with_name('build.json').read_text())
    frame(141)
    chamber=pose(rig)
    normal=fit.world(rig,solver.hand).to_quaternion()
    start=fit.position(rig,solver.hand)
    normal_elbow=solver.lo.rotation_quaternion.to_euler('XYZ')
    native_rows=[]
    for f in np.arange(141,153.001,.25):
        frame(float(f))
        native_rows.append(pose(rig))
    results=[]
    seen=set()
    # The endpoints are genuine fixed-length, native-bound poses from the recorded fit.
    for i,row in enumerate(cache['banks'][-1]):
        signature=tuple(round(v,6) for q in row['rotations'] for v in q)
        if signature in seen:
            continue
        seen.add(signature)
        endpoint=[Quaternion(q) for q in row['rotations']]
        end_elbow=endpoint[2].to_euler('XYZ')
        rows=[]
        fail=None
        for j,f in enumerate(np.arange(141,153.001,.25)):
            restore(rig,native_rows[j])
            t=smooth((float(f)-141)/12)
            for bone,q in zip(solver.chain,endpoint):
                bone.rotation_quaternion=Quaternion(chamber[bone.name]['rotation']).slerp(q,t)
            # Flexion and pronation use the existing native hinge coordinates.
            e=Euler(tuple((1-t)*x+t*y for x,y in zip(normal_elbow,end_elbow)),'XYZ')
            solver.lo.rotation_quaternion=e.to_quaternion()
            fit.update()
            try:
                anatomy=guard.check()
            except Exception as error:
                fail=dict(frame=float(f),reason=str(error))
                break
            hand=fit.position(rig,solver.hand)
            axis=fit.world(rig,solver.hand).to_quaternion()@solver.hand_blade
            shoulder=fit.position(rig,solver.up)
            elbow=fit.position(rig,solver.lo)
            rows.append(dict(frame=float(f),anatomy=anatomy,hand=list(hand),blade=list(axis),
                shoulder=list(shoulder),elbow=list(elbow),pose=pose(rig)))
        if fail:
            results.append(dict(endpoint=i,fail=fail))
            continue
        forward=min(-r['blade'][1] for r in rows)
        monotonic=min(rows[k]['hand'][1]-rows[k+1]['hand'][1] for k in range(len(rows)-1))
        score=forward+monotonic*4-row['score']*.01
        results.append(dict(endpoint=i,score=score,min_forward=forward,minimum_forward_progress=monotonic,rows=rows))
        print('CONTINUOUS',i,forward,monotonic,flush=True)
    dump(a.out/'search.json',dict(source_sha256=SOURCE_SHA,results=[{k:v for k,v in r.items() if k!='rows'} for r in results]))
    good=[r for r in results if 'rows' in r]
    assert good,'No complete native-bound continuous candidate'
    best=max(good,key=lambda r:r['score'])
    print('SELECTED',best['endpoint'],best['min_forward'],best['minimum_forward_progress'],flush=True)
    forward={r['frame']:r['pose'] for r in best['rows']}
    for f in np.arange(121,141,.25):
        frame(float(f))
        forward[float(f)]=pose(rig)
    keys,previous,records,mapping={},{},[],[]
    for f in [1.,120.5,*np.arange(121,193.001,.25),241.]:
        source=clock(float(f))
        lo=math.floor(source*4)/4
        hi=math.ceil(source*4)/4
        weight=(source-lo)*4
        first,last=forward[lo],forward[hi]
        for name,raw in first.items():
            bone=rig.pose.bones[name]
            bone.rotation_quaternion=Quaternion(raw['rotation']).slerp(Quaternion(last[name]['rotation']),weight)
            bone.location=Vector(raw['location']).lerp(Vector(last[name]['location']),weight)
            bone.scale=Vector(raw['scale']).lerp(Vector(last[name]['scale']),weight)
        fit.update()
        anatomy=guard.check()
        records.append(dict(frame=float(f),source=source,anatomy=anatomy))
        mapping.append(dict(frame=float(f),source=source))
        for bone in rig.pose.bones:
            q=np.array(bone.rotation_quaternion,dtype=np.float64)
            if bone.name in previous and q@previous[bone.name]<0:
                q=-q
            previous[bone.name]=q.copy()
            for prop,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+prop,value,f)
    for action in bpy.data.actions:
        action.use_fake_user=True
    action=prior.ac.write_keys('Foot R33 | continuous normal-grip deep thrust',rig,keys)
    scene.frame_start,scene.frame_end,scene.render.fps=121,193,30
    frame(121)
    assert prior.limits(rig)==original['native_limits']
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    final=Vector(best['rows'][-1]['hand'])
    dump(a.out/'build.json',dict(original,candidate=str(target),candidate_sha256=sha(target),
        source=str(SOURCE),source_sha256=SOURCE_SHA,action=action.name,ready_pose=pose(rig),
        timewarp=mapping,samples=records,normal_hand_world=list(normal),
        drive_axis=list((final-start).normalized()),target_chamber=list(start),target_contact=list(final),
        body_changes=[P+'RightShoulder'],selected_endpoint=best['endpoint'],
        native_path_metrics={k:v for k,v in best.items() if k!='rows'},
        author_status='PROPOSED continuous normal-grip straight deep thrust',
        limitations=['Original fingers, physical weapon binding, assets and native bounds unchanged.',
            'Complete native joint path selected before saving, not endpoint-only proof.',
            'Source preparation/body retained; four right shoulder/arm rotations authored.',
            'Actual equipped surfaces and RGB review required; no cloth/export/game.']))
    print('SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
