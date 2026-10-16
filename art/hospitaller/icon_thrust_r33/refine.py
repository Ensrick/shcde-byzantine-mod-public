"""Coordinate the humerus and elbow while preserving a normal world palm path."""
import sys
from pathlib import Path
from mathutils import Euler

sys.path.insert(0,str(Path(__file__).resolve().parent))
from straight import *
from continuous import clock


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--warm',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--tuck',action='store_true')
    p.add_argument('--tuck-outward',type=float)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    build=json.loads(a.warm.with_name('build.json').read_text())
    assert sha(a.warm)==build['candidate_sha256'] and sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(a.warm),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    warm={}
    for f in np.arange(121,153.001,.25):
        frame(float(f))
        warm[float(f)]=dict(pose=pose(rig),hand=fit.world(rig,rig.pose.bones[P+'RightHand']).to_quaternion())
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=NormalThrust(rig,guard)
    start,end=[warm[f]['pose'] for f in (141.,153.)]
    lower0,lower1=[Quaternion(raw[solver.lo.name]['rotation']).to_euler('XYZ') for raw in (start,end)]
    axis=Vector(build['drive_axis'])
    origin=Vector(build['target_chamber'])
    results=[]
    profiles=([(v,0.) for v in (45,55,65,75)] if a.tuck_outward is not None else [(v,0.) for v in range(0,61,5)]) if a.tuck else itertools.product((-.2,-.1,0.,.1,.2,.3),(-.2,-.1,0.,.1,.2,.3))
    for upperlead,forelead in profiles:
        rows=[]
        failure=None
        for f in np.arange(141,153.001,.25):
            restore(rig,warm[float(f)]['pose'])
            t=smooth((float(f)-141)/12)
            u=t+upperlead*math.sin(math.pi*t)**2
            v=t+forelead*math.sin(math.pi*t)**2
            if a.tuck:
                angle=math.radians(upperlead*math.sin(math.pi*t)**2)
                if a.tuck_outward is not None:
                    shoulder=fit.position(rig,solver.up)
                    elbow=fit.position(rig,solver.lo)-shoulder
                    right=(shoulder-fit.position(rig,rig.pose.bones[P+'LeftArm'])).normalized()
                    aa=elbow.dot(right)
                    bb=axis.cross(elbow).dot(right)
                    cc=axis.dot(elbow)*axis.dot(right)
                    radius=math.hypot(aa-cc,bb)
                    angle=0.
                    if aa>a.tuck_outward and radius>1e-8:
                        angle=max(0.,math.atan2(bb,aa-cc)+math.acos(max(-1.,min(1.,(a.tuck_outward-cc)/radius))))
                    angle=min(angle,math.radians(upperlead))
                rotation=Quaternion(axis,angle)
                fit.set_rotation(rig,solver.up,rotation@fit.world(rig,solver.up).to_quaternion())
            else:
                solver.up.rotation_quaternion=Quaternion(start[solver.up.name]['rotation']).slerp(Quaternion(end[solver.up.name]['rotation']),u)
                solver.lo.rotation_quaternion=Euler(tuple((1-v)*x+v*y for x,y in zip(lower0,lower1)),'XYZ').to_quaternion()
                fit.update()
                fit.set_rotation(rig,solver.hand,warm[float(f)]['hand'])
            fit.update()
            try:
                anatomy=guard.check()
            except Exception as error:
                failure=dict(frame=float(f),reason=str(error))
                break
            shoulder=fit.position(rig,solver.up)
            elbow=fit.position(rig,solver.lo)
            hand=fit.position(rig,solver.hand)
            right=(shoulder-fit.position(rig,rig.pose.bones[P+'LeftArm'])).normalized()
            offset=hand-origin
            rows.append(dict(frame=float(f),pose=pose(rig),outward=(elbow-shoulder).dot(right),
                line=(offset-axis*offset.dot(axis)).length,forward=offset.dot(axis),
                elbow_up=elbow.z-shoulder.z,anatomy=anatomy))
        item=dict(shoulder_socket_tuck_degrees=upperlead,tuck_outward_target=a.tuck_outward) if a.tuck else dict(upper_lead=upperlead,forearm_lead=forelead)
        if failure:
            results.append(dict(item,failure=failure))
            continue
        outward=max(r['outward'] for r in rows)
        line=max(r['line'] for r in rows)
        monotonic=min(y['forward']-x['forward'] for x,y in zip(rows,rows[1:]))
        score=-3*outward-2*line-10*max(0,-monotonic)
        results.append(dict(item,score=score,outward=outward,line=line,minimum_progress=monotonic,rows=rows))
        print('REFINE',upperlead,forelead,outward,line,monotonic,flush=True)
    dump(a.out/'search.json',dict(source_sha256=SOURCE_SHA,warm_sha256=sha(a.warm),results=[{k:v for k,v in r.items() if k!='rows'} for r in results]))
    good=[r for r in results if 'rows' in r]
    assert good,'No complete unchanged-bound native timing path'
    best=max(good,key=lambda r:r['score'])
    print('SELECTED',{k:v for k,v in best.items() if k!='rows'},flush=True)
    forward={f:r['pose'] for f,r in warm.items()}
    forward.update({r['frame']:r['pose'] for r in best['rows']})
    keys,previous,records,mapping={},{},[],[]
    for f in [1.,120.5,*np.arange(121,193.001,.25),241.]:
        source=clock(float(f))
        lo,hi=math.floor(source*4)/4,math.ceil(source*4)/4
        weight=(source-lo)*4
        first,last=forward[lo],forward[hi]
        for name,raw in first.items():
            bone=rig.pose.bones[name]
            bone.rotation_quaternion=Quaternion(raw['rotation']).slerp(Quaternion(last[name]['rotation']),weight)
            bone.location=Vector(raw['location']).lerp(Vector(last[name]['location']),weight)
            bone.scale=Vector(raw['scale']).lerp(Vector(last[name]['scale']),weight)
        fit.update()
        records.append(dict(frame=float(f),source=source,anatomy=guard.check()))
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
    action=prior.ac.write_keys('Foot R33 | coordinated normal-grip deep thrust',rig,keys)
    scene.frame_start,scene.frame_end,scene.render.fps=121,193,30
    frame(121)
    assert prior.limits(rig)==build['native_limits']
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    dump(a.out/'build.json',dict(build,candidate=str(target),candidate_sha256=sha(target),
        source=str(SOURCE),source_sha256=SOURCE_SHA,warm_source=str(a.warm),warm_sha256=sha(a.warm),
        action=action.name,ready_pose=pose(rig),timewarp=mapping,samples=records,
        native_path_metrics={k:v for k,v in best.items() if k!='rows'}))
    print('SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
