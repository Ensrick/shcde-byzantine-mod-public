"""Build a complete straight normal-grip thrust and coordinated withdrawal."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from straight import *


def clock(f):
    if f<=153:
        return float(max(121,min(153,f)))
    if f<=177:
        return 153-(f-153)/2
    return max(121,141-(f-177)*20/16)


def trajectory(f,solver):
    t=smooth((f-141)/12)
    t=t+.17*math.sin(math.pi*t)**2
    target=solver.chamber.lerp(solver.contact,t)
    shoulder=fit.position(solver.rig,solver.up)
    radius=.97*(solver.l1+solver.l2)
    remaining=radius**2-(target.x-shoulder.x)**2-(target.z-shoulder.z)**2
    assert remaining>0,('No physical forward reach',f,remaining)
    target.y=max(target.y,shoulder.y-math.sqrt(remaining))
    return target,solver.flat


def choose_path(banks):
    costs=np.array([r['score']*.002 for r in banks[0]])
    parents=[None]
    old=np.asarray([r['rotations'] for r in banks[0]],dtype=np.float64)
    old/=np.linalg.norm(old,axis=2,keepdims=True)
    for i,bank in enumerate(banks[1:],1):
        current=np.asarray([r['rotations'] for r in bank],dtype=np.float64)
        current/=np.linalg.norm(current,axis=2,keepdims=True)
        dots=np.abs(np.einsum('nkj,mkj->nmk',current,old))
        angles=2*np.arccos(np.clip(dots,0,1))
        transitions=np.sum(angles**2,axis=2)+costs[None,:]
        transitions[np.max(angles,axis=2)>math.radians(7.)]=np.inf
        best=np.argmin(transitions,axis=1)
        costs=transitions[np.arange(len(bank)),best]+np.array([r['score']*.002 for r in bank])
        if not np.isfinite(costs).any():
            raise ValueError(('No continuous native path',121+i*.25,len(bank)))
        parents.append(best)
        old=current
    index=int(np.argmin(costs))
    result=[]
    for i in range(len(banks)-1,-1,-1):
        result.append(banks[i][index])
        if i:
            index=int(parents[i][index])
    return list(reversed(result))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--steady-torso',action='store_true')
    p.add_argument('--shoulder-coordination',action='store_true')
    p.add_argument('--bank-cache',type=Path)
    p.add_argument('--blade-pitch',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(SOURCE)==SOURCE_SHA
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=NormalThrust(rig,guard)
    original=json.loads(SOURCE.with_name('build.json').read_text())
    frame(141)
    solver.chamber=fit.position(rig,solver.hand)-Vector((0,0,.1))
    solver.chamber_hand=fit.world(rig,solver.hand).to_quaternion()
    thorax=rig.pose.bones[P+'Spine2']
    chamber_thorax=fit.world(rig,thorax).to_quaternion()
    frame(153)
    solver.contact=Vector((fit.position(rig,solver.up).x-.2,fit.position(rig,solver.up).y-1.,solver.chamber.z))
    solver.drive_axis=(solver.contact-solver.chamber).normalized()
    source_axis=solver.chamber_hand@solver.hand_blade
    solver.flat=source_axis.rotation_difference(solver.drive_axis)@solver.chamber_hand
    banks,raws=[],[]
    times=np.arange(121,153.001,.25)
    for f in ([] if a.bank_cache else times):
        frame(float(f))
        if a.steady_torso and f>141:
            fit.set_rotation(rig,thorax,chamber_thorax)
            fit.update()
        if f<=141:
            weight=smooth((f-137)/4)
            target=fit.position(rig,solver.hand)-Vector((0,0,.1*weight))
            source_hand=fit.world(rig,solver.hand).to_quaternion()
            correction=(source_hand@solver.hand_blade).rotation_difference(solver.drive_axis)
            orientation=Quaternion().slerp(correction,weight)@source_hand
            raw=pose(rig)
            if f<=137:
                b=fit.position(rig,solver.lo)
                up=fit.position(rig,solver.up)
                bank=[dict(score=0.,target=list(target),elbow=list(b),outward=up.x-b.x,
                    rotations=[raw[bone.name]['rotation'] for bone in solver.chain])]
            else:
                bank=[]
                for roll in sorted(set([0.,*np.arange(-90.,90.001,12.)])):
                    aimed=Quaternion(solver.drive_axis,math.radians(roll*weight))@orientation
                    choices=solver.choices(target,aimed)
                    for row in choices:
                        row['normal_palm_roll']=roll*weight
                        row['score']+=math.radians(roll*weight)**2*.1
                    bank.extend(choices)
        else:
            target,orientation=trajectory(float(f),solver)
            raw=pose(rig)
            bank=[]
            weight=math.sin(math.pi*smooth((f-141)/12))**2
            solver.elbow_drop=.4*weight if a.blade_pitch else 0.
            families=itertools.product((0.,15.,30.),(-30.,-15.,0.,15.,30.)) if a.shoulder_coordination else [(0.,0.)]
            for elevation,protraction in families:
                restore(rig,raw)
                shoulder_delta(rig,elevation*weight,protraction*weight)
                family=[]
                orientations=itertools.product(range(0,31,6),range(-18,19,6)) if a.blade_pitch else [(0,r) for r in (-90.,-60.,-30.,-12.,0.,12.,30.,60.,90.)]
                for pitch,roll in orientations:
                    pitched=Quaternion(solver.drive_axis.cross(Vector((0,0,1))),math.radians(pitch*weight))@orientation
                    aimed=Quaternion(solver.drive_axis,math.radians(roll*weight if a.blade_pitch else roll))@pitched
                    choices=solver.choices(target,aimed,pole_step=3 if a.blade_pitch else 6,turn_step=3 if a.blade_pitch else 6)
                    for row in choices:
                        row['normal_palm_roll']=roll*weight if a.blade_pitch else roll
                        row['blade_pitch']=pitch*weight
                        row['shoulder_elevation']=elevation*weight
                        row['shoulder_protraction']=protraction*weight
                        row['score']+=math.radians(roll)**2*.1+math.radians(pitch*weight)**2+2*(math.radians(elevation*weight)**2+math.radians(protraction*weight)**2)
                    family.extend(choices[:16] if a.blade_pitch else choices)
                bank.extend(family if a.blade_pitch else sorted(family,key=lambda r:r['score'])[:48])
        counts=getattr(solver,'counts',{})
        print('STRAIGHT BANK',float(f),len(bank),counts,flush=True)
        dump(a.out/'progress.json',dict(frame=float(f),candidates=len(bank),counts=counts))
        assert bank,('No normal-grip native pose',float(f),list(target))
        if f<=141 and f>137:
            reference=[Quaternion(raw[b.name]['rotation']) for b in solver.chain]
            def source_distance(row):
                return sum((2*math.acos(min(1.,abs(q.dot(Quaternion(r))))))**2 for q,r in zip(reference,row['rotations']))
            closest=sorted(bank,key=source_distance)[:256]
            bank=closest+sorted(bank,key=lambda r:r['score'])[:256]
        elif not a.blade_pitch:
            bank=sorted(bank,key=lambda r:r['score'])[:512]
        banks.append(bank)
        raws.append(raw)
    if a.bank_cache:
        cache=json.loads(a.bank_cache.read_text())
        assert cache['source_sha256']==SOURCE_SHA
        assert Vector(cache['contact'])==solver.contact
        banks,raws=cache['banks'],cache['raws']
    else:
        dump(a.out/'banks.json',dict(source_sha256=SOURCE_SHA,contact=list(solver.contact),banks=banks,raws=raws))
    path=choose_path(banks)
    forward=[]
    for f,raw,row in zip(times,raws,path):
        restore(rig,raw)
        solver.apply(row)
        forward.append(pose(rig))
    keys,previous,records,mapping={},{},[],[]
    for f in [1.,120.5,*np.arange(121,193.001,.25),241.]:
        source=clock(float(f))
        index=(source-121)*4
        lower,upper=math.floor(index+1e-7),math.ceil(index-1e-7)
        t=index-lower
        first,last=forward[lower],forward[upper]
        for name,values in first.items():
            bone=rig.pose.bones[name]
            bone.rotation_quaternion=Quaternion(values['rotation']).slerp(Quaternion(last[name]['rotation']),t)
            bone.location=Vector(values['location']).lerp(Vector(last[name]['location']),t)
            bone.scale=Vector(values['scale']).lerp(Vector(last[name]['scale']),t)
        fit.update()
        anatomy=guard.check()
        hand=fit.position(rig,solver.hand)
        axis=fit.world(rig,solver.hand).to_quaternion()@solver.hand_blade
        records.append(dict(frame=float(f),source=source,anatomy=anatomy,hand=list(hand),blade=list(axis),
            elbow=list(fit.position(rig,solver.lo)),shoulder=list(fit.position(rig,solver.up))))
        mapping.append(dict(frame=float(f),source=source))
        for bone in rig.pose.bones:
            q=np.asarray(bone.rotation_quaternion,dtype=np.float64)
            if bone.name in previous and q@previous[bone.name]<0:
                q=-q
            previous[bone.name]=q.copy()
            for prop,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+prop,value,f)
    for action in bpy.data.actions:
        action.use_fake_user=True
    action=prior.ac.write_keys('Foot R33 | straight deep normal-grip thrust',rig,keys)
    scene.frame_start,scene.frame_end,scene.render.fps=121,193,30
    frame(121)
    assert prior.limits(rig)==original['native_limits']
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    dump(a.out/'build.json',dict(original,candidate=str(target),candidate_sha256=sha(target),
        source=str(SOURCE),source_sha256=SOURCE_SHA,action=action.name,ready_pose=pose(rig),
        timewarp=mapping,samples=records,normal_hand_world=list(solver.chamber_hand),flat_hand_world=list(solver.flat),
        ready_hand_world=list(solver.original_hand),drive_axis=list(solver.drive_axis),
        maximum_normal_palm_roll=90,
        target_chamber=list(solver.chamber),target_contact=list(solver.contact),
        body_changes=[P+'RightShoulder']+([P+'Spine2'] if a.steady_torso else []),torso_yaw_max=0,
        author_status='PROPOSED normal-grip straight deep thrust; no reverse grip/overhand path',
        limitations=['Fixed physical fist/weapon binding; original fingers/geometry/materials/native limits.',
            'Original low preparation/body retained with final small alignment/lowering; actual flare measured separately from native anatomical limits.',
            'Whole selected preparation/drive reverses for withdrawal; exact recorded source clock.',
            'Fresh saved equipped contacts, native fractional motion and RGB review required; no cloth/export/game.']))
    print('R33 SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
