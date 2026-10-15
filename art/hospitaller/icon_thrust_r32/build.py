"""Extend a fixed-length arm with a low elbow; animate wrist, never remount sword."""
import argparse
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import WristGuard

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
SOURCE=ROOT/'body_c/inspection_precloth.blend'
SOURCE_SHA='0246d8caa566e9d775b00688922d5e774255a2b7c24f49387272d5f5038326e5'
START,END=121,193


def amount(f):
    return smooth((f-141)/12)*smooth((177-f)/24)


class ExtendArm:
    def __init__(self,rig,guard):
        self.rig,self.guard=rig,guard
        self.up,self.lo,self.hand=[rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
        a,b,c=[fit.position(rig,x) for x in (self.up,self.lo,self.hand)]
        self.l1,self.l2=(b-a).length,(c-b).length
        self.old_hand=self.hand.rotation_quaternion.copy()
        self.up_rest=(self.up.parent.bone.matrix_local.inverted()@self.up.bone.matrix_local).to_quaternion()
        self.fore_rest=(self.lo.parent.bone.matrix_local.inverted()@self.lo.bone.matrix_local).to_quaternion()
        self.hand_rest=(self.hand.parent.bone.matrix_local.inverted()@self.hand.bone.matrix_local).to_quaternion()
        self.fore_axis=fit.world(rig,self.lo).to_quaternion().inverted()@(c-b).normalized()
        self.wrist_bend_bound=math.radians(34.8)
        blade,grip=[fit.evaluated(bpy.data.objects[n])[0] for n in SWORD[:2]]
        axis=(sum(blade,Vector())/len(blade)-sum(grip,Vector())/len(grip)).normalized()
        self.hand_blade=fit.world(rig,self.hand).to_quaternion().inverted()@axis
        self.previous={b.name:b.rotation_quaternion.copy() for b in (self.up,self.lo,self.hand)}
        self.previous_turn=0.

    def solve(self,target,guide,desired,pole_turn=0.,frame_step=.25,weight=1.):
        source_q={bone.name:bone.rotation_quaternion.copy() for bone in (self.up,self.lo,self.hand)}
        source_turn=native.observation(self.rig,self.guard.calibration)['forearm_twist']
        a=fit.position(self.rig,self.up)
        b=fit.elbow_circle(a,target,self.l1,self.l2,guide)
        b=a+Quaternion((target-a).normalized(),math.radians(pole_turn))@(b-a)
        u,v=(b-a).normalized(),(target-b).normalized()
        hinge=u.cross(v).normalized()
        uq=(native.frame(hinge,u)@self.guard.calibration['upper_calibration']).to_quaternion()
        lq0=(native.frame(hinge,v)@self.guard.calibration['lower_calibration']).to_quaternion()
        parent=fit.world(self.rig,self.up.parent).to_quaternion()
        local_upper=(parent@self.up_rest).inverted()@uq
        assert abs(math.degrees(local_upper.to_swing_twist('Y')[1]))<75
        profile=self.guard.native_profile()
        valid=[]
        max_turn_step=12*frame_step
        turns=sorted(set((-60.,-45.,-30.,-15.,0.,15.,30.,45.,60.,source_turn,
                          max(-69.8,self.previous_turn-max_turn_step),self.previous_turn,min(69.8,self.previous_turn+max_turn_step))))
        for turn in turns:
            if abs(turn-self.previous_turn)>max_turn_step+1e-6:
                continue
            lq=Quaternion(v,math.radians(turn))@lq0
            local_fore=(uq@self.fore_rest).inverted()@lq
            raw_fore=local_fore.to_euler('XYZ')
            if any(not profile['min_'+axis]<=value<=profile['max_'+axis]
                   for axis,value in zip(('x','y','z'),raw_fore)):
                continue
            initial_hand=lq@self.hand_rest@self.old_hand
            blade=initial_hand@self.hand_blade
            align=blade.rotation_difference(desired)
            wanted_world=align@initial_hand
            hand_axis=(wanted_world@Vector((0,1,0))).normalized()
            bend=v.angle(hand_axis)
            if bend>self.wrist_bend_bound:
                bounded_axis=v.slerp(hand_axis,self.wrist_bend_bound/bend).normalized()
                wanted_world=hand_axis.rotation_difference(bounded_axis)@wanted_world
            wanted=(lq@self.hand_rest).inverted()@wanted_world
            swing,twist=wanted.to_swing_twist('Y')
            twist=max(math.radians(-74.8),min(math.radians(74.8),twist))
            local_hand=swing@Quaternion((0,1,0),twist)
            old=self.previous[self.hand.name]
            hand_delta=min((delta:=local_hand.rotation_difference(old).angle),2*math.pi-delta)
            if hand_delta>math.radians(20*frame_step):
                local_hand=old.slerp(local_hand,math.radians(20*frame_step)/hand_delta)
            hq=lq@self.hand_rest@local_hand
            if v.angle(hq@Vector((0,1,0)))>math.radians(35):
                continue
            if abs(local_hand.to_swing_twist('Y')[1])>math.radians(75):
                continue
            blade_error=(hq@self.hand_blade).angle(desired)
            qs={self.up.name:local_upper,self.lo.name:local_fore,self.hand.name:local_hand}
            deltas=[min((delta:=q.rotation_difference(self.previous[n]).angle),2*math.pi-delta)
                    for n,q in qs.items()]
            return_errors=[min((angle:=q.rotation_difference(source_q[n]).angle),2*math.pi-angle)
                           for n,q in qs.items()]
            cost=(12*blade_error**2+sum(delta*delta for delta in deltas)+
                  15*(1-weight)**2*sum(error*error for error in return_errors)+.0001*math.radians(turn)**2)
            valid.append((cost,qs,turn,blade_error))
        assert valid,'No original-bound forearm branch'
        _,qs,turn,blade_error=min(valid,key=lambda x:x[0])
        for n,q in qs.items():
            self.rig.pose.bones[n].rotation_quaternion=q
        fit.update()
        self.previous={n:q.copy() for n,q in qs.items()}
        self.previous_turn=turn
        anatomy=self.guard.check()
        error=(fit.position(self.rig,self.hand)-target).length
        assert error<2e-5
        return dict(anatomy=anatomy,target=list(target),actual=list(fit.position(self.rig,self.hand)),
                    elbow=list(fit.position(self.rig,self.lo)),shoulder=list(a),endpoint_error=error,
                    forearm_turn=turn,blade_goal_error_degrees=math.degrees(blade_error))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--pitch',type=float,default=45.)
    p.add_argument('--pole',type=float,default=0.)
    p.add_argument('--probe',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(SOURCE)==SOURCE_SHA
    original=json.loads(SOURCE.with_name('build.json').read_text())
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(START)
    for n in SWORD:
        bpy.data.objects[n].hide_set(False)
        bpy.data.objects[n].hide_viewport=False
    guard=WristGuard(rig)
    solver=ExtendArm(rig,guard)
    times=list(range(141,166,2)) if args.probe else [1.,120.5,*np.arange(START,END+.001,.25),241.]
    baseline=[]
    for f in times:
        frame(float(f))
        a,b,c=[fit.position(rig,x).copy() for x in (solver.up,solver.lo,solver.hand)]
        d=(fit.world(rig,solver.hand).to_quaternion()@solver.hand_blade).normalized()
        baseline.append((float(f),pose(rig),a,b,c,d))
    pitches=(35.,40.,45.,50.,55.) if args.probe else (args.pitch,)
    reports=[]
    for pitch in pitches:
        frame(START)
        solver.previous={x.name:x.rotation_quaternion.copy() for x in (solver.up,solver.lo,solver.hand)}
        solver.previous_turn=0.
        keys,previous,records={},{},[]
        previous_frame=START-.25
        failed=None
        for f,raw,a,b,c,d in baseline:
            restore(rig,raw)
            w=amount(f)
            if w>1e-8:
                reach=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(28)))
                dx,dz=-.10,.10
                peak=a+Vector((dx,-math.sqrt(reach*reach-dx*dx-dz*dz),dz))
                original_reach=c-a
                peak_reach=peak-a
                direction=original_reach.normalized().lerp(peak_reach.normalized(),w).normalized()
                target=a+direction*(original_reach.length*(1-w)+reach*w)
                original_axis=original_reach.normalized()
                axis=(target-a).normalized()
                source_pole=(b-a)-original_axis*(b-a).dot(original_axis)
                transported=original_axis.rotation_difference(axis)@source_pole.normalized()
                low_pole=Vector((-.35,0,-.55))
                low_pole=(low_pole-axis*low_pole.dot(axis)).normalized()
                pole_angle=math.atan2(axis.dot(transported.cross(low_pole)),transported.dot(low_pole))
                guide=a+Quaternion(axis,w*pole_angle)@transported
                goal=Vector((0,-math.cos(math.radians(pitch)),-math.sin(math.radians(pitch))))
                aim=Quaternion().slerp(d.rotation_difference(goal),w)@d
                try:
                    metric=solver.solve(target,guide,aim.normalized(),args.pole*w,max(.25,f-previous_frame),w)
                except Exception as error:
                    failed=dict(frame=f,error=str(error),target=list(target),pitch=pitch)
                    break
            else:
                anatomy=guard.check()
                metric=dict(anatomy=anatomy,target=list(c),actual=list(c),elbow=list(b),shoulder=list(a),endpoint_error=0.)
                solver.previous={x.name:x.rotation_quaternion.copy() for x in (solver.up,solver.lo,solver.hand)}
            records.append(dict(frame=f,extension_weight=w,source_hand=list(c),source_elbow=list(b),**metric))
            previous_frame=f
            if not args.probe:
                for bone in rig.pose.bones:
                    q=np.asarray(bone.rotation_quaternion,dtype=np.float64)
                    if bone.name in previous and q@previous[bone.name]<0:
                        q=-q
                    previous[bone.name]=q.copy()
                    for path,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                        put(keys,f'pose.bones["{bone.name}"].'+path,value,f)
        report=dict(pitch=pitch,pole=args.pole,failure=failed,samples=records)
        reports.append(report)
        if not args.probe:
            dump(args.out/'fit.json',report)
            assert not failed,failed
            for action in bpy.data.actions:
                action.use_fake_user=True
            action=prior.ac.write_keys('Foot R32 | extended forward thrust | original grasp',rig,keys)
            scene.frame_start,scene.frame_end,scene.render.fps=START,END,30
            frame(START)
            assert prior.limits(rig)==original['native_limits']
            out=args.out/'inspection_precloth.blend'
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
            dump(args.out/'build.json',dict(original,candidate=str(out),candidate_sha256=sha(out),
                source=str(SOURCE),source_sha256=SOURCE_SHA,action=action.name,ready_pose=pose(rig),
                samples=records,wrist_animated=True,grasp_mount_unchanged=True,extension_pitch=pitch,elbow_pole=args.pole,
                author_status='PROPOSED full-arm extension; original grip, wrist animated within original bounds',
                limitations=['Only native RightArm/RightForeArm/RightHand rotations change.',
                    'Wrist motion is not a remount: original fist/fingers and sword-to-hand transform retained.',
                    'Fresh saved equipped/extension/motion/native review required; no cloth/game.']))
    dump(args.out/'report.json',dict(source_sha256=SOURCE_SHA,probe=args.probe,reports=reports))
    print([(r['pitch'],len(r['samples']),r['failure']) for r in reports],flush=True)


if __name__=='__main__':
    main()
