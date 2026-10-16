"""Probe a low elbow guide and near-straight native extension as a whole chain."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r33'))
from straight import *
sys.path.insert(0,str(Path(__file__).resolve().parent))


def body_turn(rig,yaw,pitch):
    head=rig.pose.bones[P+'Head']
    old=fit.world(rig,head).to_quaternion()
    for name in ('Spine','Spine1','Spine2'):
        bone=rig.pose.bones[P+name]
        delta=Quaternion((0,0,1),math.radians(yaw/3))@Quaternion((1,0,0),math.radians(pitch/3))
        fit.set_rotation(rig,bone,delta@fit.world(rig,bone).to_quaternion())
        fit.update()
    delta=Quaternion((0,0,1),math.radians(yaw*.3))@Quaternion((1,0,0),math.radians(pitch*.3))
    fit.set_rotation(rig,head,delta@old)
    fit.update()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--coupled',action='store_true')
    p.add_argument('--middle',action='store_true')
    p.add_argument('--pitch',type=float)
    p.add_argument('--roll',type=float)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    assert sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=NormalThrust(rig,guard)
    if a.coupled:
        from controls import heading,body_pose,targets,hand_control
        initial_heading=heading(rig)
        controls=targets(rig,solver,initial_heading)
        if a.pitch is not None:
            controls['blade_pitch']=a.pitch
        if a.roll is not None:
            controls['palm_roll']=a.roll
        rows=[]
        for f in ((147.,) if a.middle else (121.,126.,131.,136.,141.,144.,147.,150.,153.)):
            frame(f)
            body=body_pose(rig,f,initial_heading,controls['body_heights'],controls['initial_hip'])
            target,orientation=hand_control(f,controls,rig,solver)
            solver.elbow_drop=.5
            bank=[]
            for pitch,roll in (itertools.product((0,6,12),(-45,-30,-15,0,15,30,45)) if a.middle else [(0,0)]):
                hand=Quaternion((0,-1,0),math.radians(roll))@Quaternion((-1,0,0),math.radians(pitch))@orientation
                for item in solver.choices(target,hand):
                    item['palm_roll']=roll
                    item['blade_pitch']=pitch
                    bank.append(item)
            low=[r for r in bank if r['outward']<.30 and r['elbow_z']<fit.position(rig,solver.up).z-.2]
            low.sort(key=lambda r:r['score']+math.radians(r['palm_roll'])**2+math.radians(r['blade_pitch'])**2)
            row=solver.apply(low[0]) if low else None
            rows.append(dict(frame=f,body=body,target=list(target),count=len(low),pose=row,diagnostic=solver.counts))
            print('COUPLED',f,len(low),None if row is None else (row['flex'],row['outward'],row['elbow_z'],row['wrist_bend'],row['wrist_twist'],row['palm_roll'],row['blade_pitch']),flush=True)
        dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,controls={k:list(v) if isinstance(v,(Vector,Quaternion)) else v for k,v in controls.items()},rows=rows))
        return
    start=fit.position(rig,solver.hand)
    initial=fit.world(rig,solver.hand).to_quaternion()
    frame(141)
    q=fit.world(rig,solver.hand).to_quaternion()
    normal=(q@solver.hand_blade).rotation_difference(Vector((0,-1,0)))@q
    chamber=Vector((fit.position(rig,solver.up).x-.15,fit.position(rig,solver.up).y-.1,2.25))
    frame(153)
    shoulder=fit.position(rig,solver.up)
    reach=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(8)))
    contact=Vector((shoulder.x-.1,shoulder.y-math.sqrt(reach**2-(shoulder.z-2.25)**2-.1**2),2.25))
    rows=[]
    for f in (121.,126.,131.,136.,141.,144.,147.,150.,153.):
        frame(f)
        raw=pose(rig)
        if f<=141:
            t=smooth((f-121)/20)
            target=start.lerp(chamber,t)
            orientation=initial.slerp(normal,t)
        else:
            t=smooth((f-141)/12)
            target=chamber.lerp(contact,t)
            orientation=normal
        cases=[]
        for yaw,pitch in itertools.product((-20,-10,0,10,20),(0,10)):
            restore(rig,raw)
            body_turn(rig,yaw,pitch)
            solver.elbow_drop=.4
            bank=solver.choices(target,orientation)
            low=[r for r in bank if r['outward']<.30 and r['elbow_z']<fit.position(rig,solver.up).z-.2]
            if low:
                row=min(low,key=lambda r:r['score'])
                solver.apply(row)
                cases.append(dict(yaw=yaw,pitch=pitch,candidates=len(low),pose=row))
        rows.append(dict(frame=f,target=list(target),cases=cases))
        print('LOW GUIDE',f,len(cases),[(c['yaw'],c['pitch'],round(c['pose']['flex'],2),round(c['pose']['outward'],3),round(c['pose']['wrist_bend'],2)) for c in cases],flush=True)
    dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,hand_blade_axis=list(solver.hand_blade),
        chamber=list(chamber),contact=list(contact),reach=reach,l1=solver.l1,l2=solver.l2,rows=rows))


if __name__=='__main__':
    main()
