"""Bake coupled body, reach and torso-relative elbow-guide curves to native FK."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r33'))
from straight import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
import controls as ctrl


def source_clock(f):
    if f<=153:
        return float(max(121,min(153,f)))
    if f<=177:
        return 153-(f-153)/2
    return max(121,141-(f-177)*20/16)


def body_axes(rig):
    right=fit.position(rig,rig.pose.bones[P+'RightArm'])-fit.position(rig,rig.pose.bones[P+'LeftArm'])
    right.z=0
    right.normalize()
    return right,Vector((0,0,1)).cross(right),Vector((0,0,1))


def path(banks):
    cost=np.array([r['score']*.002 for r in banks[0]])
    parents=[None]
    old=np.array([r['rotations'] for r in banks[0]],dtype=np.float64)
    old/=np.linalg.norm(old,axis=2,keepdims=True)
    for i,bank in enumerate(banks[1:],1):
        current=np.array([r['rotations'] for r in bank],dtype=np.float64)
        current/=np.linalg.norm(current,axis=2,keepdims=True)
        dots=np.abs(np.einsum('nkj,mkj->nmk',current,old))
        angles=2*np.arccos(np.clip(dots,0,1))
        total=np.sum(angles**2,axis=2)+cost[None,:]
        total[np.max(angles,axis=2)>math.radians(7.45)]=np.inf
        parent=np.argmin(total,axis=1)
        cost=total[np.arange(len(bank)),parent]+np.array([r['score']*.002 for r in bank])
        assert np.isfinite(cost).any(),('No continuous guided path',121+i*.25,len(bank))
        parents.append(parent)
        old=current
        if i%16==0:
            print('GUIDED PATH',121+i*.25,len(bank),flush=True)
    result=[]
    index=int(np.argmin(cost))
    for i in range(len(banks)-1,-1,-1):
        result.append(banks[i][index])
        if i:
            index=int(parents[i][index])
    return result[::-1]


def trace_objects(samples):
    names=('R34 | Wrist target (baked input)','R34 | Elbow guide (baked input)','R34 | Body heading (baked input)')
    objects=[]
    for name in names:
        obj=bpy.data.objects.new(name,None)
        bpy.context.scene.collection.objects.link(obj)
        obj.empty_display_type='PLAIN_AXES'
        obj.empty_display_size=.12
        obj.hide_render=True
        obj.rotation_mode='QUATERNION'
        obj['scope']='Baked controller input trace; regenerate FK with the R34 builder after editing parameters.'
        objects.append(obj)
    tables=[{} for _ in objects]
    for entry in samples:
        f=entry['frame']
        for index,field in enumerate(('target','guide','shoulder')):
            put(tables[index],'location',entry[field],f)
        q=Quaternion(entry['orientation'])
        put(tables[0],'rotation_quaternion',q,f)
        yaw=entry['body']['heading']
        put(tables[2],'rotation_quaternion',Quaternion((0,0,1),math.radians(yaw)),f)
    for obj,keys in zip(objects,tables):
        prior.ac.write_keys(obj.name,obj,keys)
    return names


def replay(rig,solver,phase,controls,initial_heading,initial_pole,low_pole,selected):
    frame(phase)
    body=ctrl.body_pose(rig,phase,initial_heading,controls['body_heights'],controls['initial_hip'])
    target,orientation=ctrl.hand_control(phase,controls,rig,solver)
    value=(phase-121)*4
    lo,hi=math.floor(value+1e-7),math.ceil(value-1e-7)
    t=value-lo
    parameters={key:(1-t)*selected[lo].get(key,0.)+t*selected[hi].get(key,0.)
        for key in ('pole_deviation_degrees','clavicle_roll','turn')}
    solver.clavicle.rotation_quaternion=solver.clavicle.rotation_quaternion@Quaternion((0,1,0),math.radians(parameters['clavicle_roll']))
    fit.update()
    shoulder=fit.position(rig,solver.up)
    local=initial_pole.lerp(low_pole,smooth((phase-121)/20))
    guide=shoulder+sum((axis*value for axis,value in zip(body_axes(rig),local)),Vector())
    elbow=fit.elbow_circle(shoulder,target,solver.l1,solver.l2,guide)
    axis=(target-shoulder).normalized()
    elbow=shoulder+Quaternion(axis,math.radians(parameters['pole_deviation_degrees']))@(elbow-shoulder)
    u,v=(elbow-shoulder).normalized(),(target-elbow).normalized()
    hinge=u.cross(v).normalized()
    uq=(native.frame(hinge,u)@solver.guard.calibration['upper_calibration']).to_quaternion()
    lq=(native.frame(hinge,v)@solver.guard.calibration['lower_calibration']).to_quaternion()
    lq=Quaternion(v,math.radians(parameters['turn']))@lq
    for bone,q in ((solver.up,uq),(solver.lo,lq),(solver.hand,orientation)):
        fit.set_rotation(rig,bone,q)
    error=(fit.position(rig,solver.hand)-target).length
    assert error<2e-5,('Native controller target drift',phase,error)
    return dict(body=body,target=list(target),orientation=list(orientation),guide=list(guide),shoulder=list(shoulder),target_error=error)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--pitch',type=float,default=0.)
    p.add_argument('--roll',type=float,default=0.)
    p.add_argument('--chamber-flex',type=float,default=68.)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    assert sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=NormalThrust(rig,guard)
    original=json.loads(SOURCE.with_name('build.json').read_text())
    initial_heading=ctrl.heading(rig)
    shoulder=fit.position(rig,solver.up)
    elbow=fit.position(rig,solver.lo)-shoulder
    initial_pole=Vector(tuple(elbow.dot(axis) for axis in body_axes(rig)))
    low_pole=Vector((.18,-.25,-.6))
    controls=ctrl.targets(rig,solver,initial_heading,chamber_flex=a.chamber_flex)
    controls['blade_pitch'],controls['palm_roll']=a.pitch,a.roll
    times=list(np.arange(121,153.001,.25))
    banks,raws,inputs=[],[],[]
    for f in times:
        frame(float(f))
        body=ctrl.body_pose(rig,float(f),initial_heading,controls['body_heights'],controls['initial_hip'])
        target,orientation=ctrl.hand_control(float(f),controls,rig,solver)
        shoulder=fit.position(rig,solver.up)
        local=initial_pole.lerp(low_pole,smooth((f-121)/20))
        axes=body_axes(rig)
        guide=shoulder+sum((axis*value for axis,value in zip(axes,local)),Vector())
        desired=fit.elbow_circle(shoulder,target,solver.l1,solver.l2,guide)
        direction=(target-shoulder).normalized()
        distance=(target-shoulder).length
        center=shoulder+direction*((solver.l1**2-solver.l2**2+distance**2)/(2*distance))
        radial=(desired-center).normalized()
        raw=pose(rig)
        solver.elbow_drop=.5
        choices=solver.choices(target,orientation)
        bank=[]
        low_count=0
        minimum_pole=180.
        for row in choices:
            if row['outward']>.30 or row['elbow_z']>shoulder.z-.2:
                continue
            low_count+=1
            r=(Vector(row['elbow'])-center).normalized()
            phi=math.atan2(direction.dot(radial.cross(r)),radial.dot(r))
            minimum_pole=min(minimum_pole,abs(math.degrees(phi)))
            if abs(phi)>math.radians(80):
                continue
            row['pole_deviation_degrees']=math.degrees(phi)
            row['score']+=10*phi**2+math.radians(row['wrist_twist'])**2
            bank.append(row)
        if f==121:
            bank=[dict(score=0.,target=list(target),rotations=[raw[b.name]['rotation'] for b in solver.chain],pole_deviation_degrees=0.,clavicle_roll=0.,turn=0.)]
        print('GUIDED BANK',float(f),len(bank),flush=True)
        dump(a.out/'progress.json',dict(frame=float(f),candidates=len(bank),low_candidates=low_count,minimum_guide_angle=minimum_pole,diagnostic=solver.counts))
        assert bank,('No low guided native pose',float(f),list(target))
        banks.append(bank)
        raws.append(raw)
        inputs.append(dict(frame=float(f),body=body,target=list(target),orientation=list(orientation),guide=list(guide),shoulder=list(shoulder)))
    dump(a.out/'banks.json',dict(source_sha256=SOURCE_SHA,banks=banks,raws=raws,inputs=inputs))
    selected=path(banks)
    forward=[]
    for raw,row in zip(raws,selected):
        restore(rig,raw)
        solver.apply(row)
        forward.append(pose(rig))
    keys,previous,mapping,observations,trace_inputs={},{},[],[],[]
    for f in [1.,120.5,*np.arange(121,193.001,.125),241.]:
        phase=source_clock(float(f))
        trace=replay(rig,solver,phase,controls,initial_heading,initial_pole,low_pole,selected)
        observations.append(dict(frame=float(f),source=phase,anatomy=guard.check()))
        mapping.append(dict(frame=float(f),source=phase))
        trace_inputs.append(dict(trace,frame=float(f),source=phase))
        for bone in rig.pose.bones:
            q=np.array(bone.rotation_quaternion,dtype=np.float64)
            if bone.name in previous and q@previous[bone.name]<0:
                q=-q
            previous[bone.name]=q.copy()
            for prop,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+prop,value,f)
        if abs(float(f)/4-round(float(f)/4))<1e-7:
            print('GUIDED BAKE',float(f),phase,flush=True)
    for action in bpy.data.actions:
        action.use_fake_user=True
    action=prior.ac.write_keys('Foot R34 | body-guided straight thrust and near-lock extension',rig,keys)
    traces=trace_objects(trace_inputs)
    scene['r34_controller']=json.dumps({k:list(v) if isinstance(v,(Vector,Quaternion)) else v for k,v in controls.items()})
    scene.frame_start,scene.frame_end,scene.render.fps=121,193,30
    frame(121)
    assert prior.limits(rig)==original['native_limits']
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    changed=['Hips','Spine','Spine1','Spine2','Head','RightShoulder']+[side+name for side in ('Right','Left') for name in ('UpLeg','Leg','Foot')]
    dump(a.out/'build.json',dict(original,candidate=str(target),candidate_sha256=sha(target),source=str(SOURCE),
        source_sha256=SOURCE_SHA,action=action.name,ready_pose=pose(rig),timewarp=mapping,samples=observations,
        body_changes=changed,body_location_changes=['Hips'],controls=json.loads(scene['r34_controller']),control_inputs=inputs,baked_inputs=trace_inputs,bake_step=.125,
        selected_poles=[r['pole_deviation_degrees'] for r in selected],controller_objects=traces,
        drive_axis=[0,-1,0],normal_hand_world=list(controls['normal']),initial_body_heading=initial_heading,
        maximum_local_pole_deviation=80,native_step_limit_quarter=7.45,
        author_status='PROPOSED whole-body, low-elbow, near-straight native thrust; no author approval',
        limitations=['Original physical grasp/fingers/assets/rest/native limits retained.',
            'Coupled heading/height/reach controls; planted source feet refit under pelvis turn.',
            'Pole stays in one guide hemisphere; complete native path checked before keying.',
            'Analytic controller replay at every bake phase; no off-manifold body/arm quaternion blend on recovery.',
            'Baked input traces are diagnostic authoring curves, not enabled live IK constraints.',
            'Fresh saved equipped contacts/RGB/foot review required; no cloth/export/game.']))
    print('R34 SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
