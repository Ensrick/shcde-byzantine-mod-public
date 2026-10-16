"""Normal-palm, level-blade chain fitting. No sword or finger remount."""
import argparse
import itertools
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'icon_thrust_r32'))
from guard import WristGuard
from build_r17 import leg_pose

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-straight-thrust-r33-20261015')
SOURCE=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_c/inspection_precloth.blend')
SOURCE_SHA='0246d8caa566e9d775b00688922d5e774255a2b7c24f49387272d5f5038326e5'


class NormalThrust:
    def __init__(self,rig,guard):
        self.rig,self.guard=rig,guard
        self.up,self.lo,self.hand=[rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
        self.clavicle=self.up.parent
        self.chain=(self.clavicle,self.up,self.lo,self.hand)
        a,b,c=[fit.position(rig,x) for x in (self.up,self.lo,self.hand)]
        self.l1,self.l2=(b-a).length,(c-b).length
        self.start=c.copy()
        self.up_rest=(self.up.parent.bone.matrix_local.inverted()@self.up.bone.matrix_local).to_quaternion()
        self.fore_rest=(self.lo.parent.bone.matrix_local.inverted()@self.lo.bone.matrix_local).to_quaternion()
        self.hand_rest=(self.hand.parent.bone.matrix_local.inverted()@self.hand.bone.matrix_local).to_quaternion()
        points=[fit.evaluated(bpy.data.objects[n])[0] for n in SWORD[:2]]
        axis=(sum(points[0],Vector())/len(points[0])-sum(points[1],Vector())/len(points[1])).normalized()
        self.original_hand=fit.world(rig,self.hand).to_quaternion()
        self.flat=axis.rotation_difference(Vector((0,-1,0)))@self.original_hand
        self.hand_blade=self.original_hand.inverted()@axis
        self.profile=guard.native_profile()

    def choices(self,target,orientation,pole_step=3,turn_step=3):
        a=fit.position(self.rig,self.up)
        body_right=(a-fit.position(self.rig,self.rig.pose.bones[P+'LeftArm'])).normalized()
        distance=(target-a).length
        if not abs(self.l1-self.l2)+1e-4<distance<self.l1+self.l2-1e-4:
            return []
        axis=(target-a).normalized()
        base_elbow=fit.elbow_circle(a,target,self.l1,self.l2,a+Vector((-.2,0,0)))
        shoulder=fit.world(self.rig,self.clavicle).to_quaternion()
        raw_shoulder=self.clavicle.rotation_quaternion.copy()
        records=[]
        counts=dict(poles=0,elbow=0,wrist=0,upper=0,fore=0,hand=0)
        minimum_bend=180.
        for pole in np.arange(-180,180,pole_step):
            counts['poles']+=1
            b=a+Quaternion(axis,math.radians(float(pole)))@(base_elbow-a)
            outward=(b-a).dot(body_right)
            if not -.08<=outward<=.50 or b.z>a.z+.08:
                continue
            counts['elbow']+=1
            u,v=(b-a).normalized(),(target-b).normalized()
            bend=math.degrees(v.angle(orientation@Vector((0,1,0))))
            minimum_bend=min(minimum_bend,bend)
            if bend>34.8:
                continue
            counts['wrist']+=1
            hinge=u.cross(v).normalized()
            uq=(native.frame(hinge,u)@self.guard.calibration['upper_calibration']).to_quaternion()
            shoulder_options=[]
            for clavicle_roll in sorted(range(-30,31,3),key=abs):
                roll=Quaternion((0,1,0),math.radians(clavicle_roll))
                parent=shoulder@roll@self.up_rest
                raw_upper=parent.inverted()@uq
                upper_turn=math.degrees(raw_upper.to_swing_twist('Y')[1])
                if abs(upper_turn)<=74.8:
                    shoulder_options.append((raw_shoulder@roll,raw_upper,upper_turn,clavicle_roll))
                    break
            if not shoulder_options:
                continue
            new_shoulder,raw_upper,upper_turn,clavicle_roll=shoulder_options[0]
            counts['upper']+=1
            lq0=(native.frame(hinge,v)@self.guard.calibration['lower_calibration']).to_quaternion()
            for turn in np.arange(-69,69.001,turn_step):
                lq=Quaternion(v,math.radians(float(turn)))@lq0
                raw_fore=(uq@self.fore_rest).inverted()@lq
                e=raw_fore.to_euler('XYZ')
                if any(not self.profile['min_'+n]<=x<=self.profile['max_'+n] for n,x in zip(('x','y','z'),e)):
                    continue
                counts['fore']+=1
                raw_hand=(lq@self.hand_rest).inverted()@orientation
                twist=math.degrees(raw_hand.to_swing_twist('Y')[1])
                if abs(twist)>74.8:
                    continue
                counts['hand']+=1
                score=(12*(outward-.18)**2+4*max(0,b.z-a.z+.05)**2+
                    math.radians(bend)**2+.1*math.radians(twist)**2+.1*math.radians(turn)**2+
                    2*math.radians(clavicle_roll)**2+8*(b.z-a.z+getattr(self,'elbow_drop',0.))**2)
                records.append(dict(score=score,pole=float(pole),turn=float(turn),wrist_bend=bend,
                    wrist_twist=twist,upper_turn=upper_turn,outward=outward,elbow_z=b.z,
                    flex=math.degrees(u.angle(v)),target=list(target),elbow=list(b),
                    clavicle_roll=clavicle_roll,
                    rotations=[list(q) for q in (new_shoulder,raw_upper,raw_fore,raw_hand)]))
        self.counts=counts
        self.counts['minimum_bend_after_elbow']=minimum_bend
        return sorted(records,key=lambda r:r['score'])

    def apply(self,row):
        for bone,q in zip(self.chain,row['rotations']):
            bone.rotation_quaternion=q
        fit.update()
        anatomy=self.guard.check()
        assert (fit.position(self.rig,self.hand)-Vector(row['target'])).length<2e-5
        actual=fit.world(self.rig,self.hand).to_quaternion()
        row['actual_blade']=list(actual@self.hand_blade)
        row['anatomy']=anatomy
        return row


def torso_yaw(rig,degrees):
    head=fit.world(rig,rig.pose.bones[P+'Head']).to_quaternion()
    for n in ('Spine','Spine1','Spine2'):
        bone=rig.pose.bones[P+n]
        fit.set_rotation(rig,bone,Quaternion((0,0,1),math.radians(degrees/3))@fit.world(rig,bone).to_quaternion())
        fit.update()
    fit.set_rotation(rig,rig.pose.bones[P+'Head'],head)
    fit.update()


def torso_delta(rig,pitch,yaw):
    head=fit.world(rig,rig.pose.bones[P+'Head']).to_quaternion()
    delta=Quaternion((0,0,1),math.radians(yaw/3))@Quaternion((1,0,0),math.radians(pitch/3))
    for n in ('Spine','Spine1','Spine2'):
        bone=rig.pose.bones[P+n]
        fit.set_rotation(rig,bone,delta@fit.world(rig,bone).to_quaternion())
        fit.update()
    fit.set_rotation(rig,rig.pose.bones[P+'Head'],head)
    fit.update()


def raise_body(rig,height):
    feet={side:(fit.position(rig,rig.pose.bones[P+side+'Foot']),
        fit.position(rig,rig.pose.bones[P+side+'Leg']),
        fit.world(rig,rig.pose.bones[P+side+'Foot']).to_quaternion()) for side in ('Right','Left')}
    rig.pose.bones[P+'Hips'].location+=rig.matrix_world.to_3x3().inverted()@Vector((0,0,height))
    fit.update()
    return {side:leg_pose(rig,side,*target) for side,target in feet.items()}


def shoulder_delta(rig,elevation,protraction):
    right=fit.position(rig,rig.pose.bones[P+'RightArm'])-fit.position(rig,rig.pose.bones[P+'LeftArm'])
    right.z=0
    forward=Vector((0,0,1)).cross(right.normalized())
    bone=rig.pose.bones[P+'RightShoulder']
    q=Quaternion((0,0,1),math.radians(protraction))@Quaternion(-forward,math.radians(elevation))
    fit.set_rotation(rig,bone,q@fit.world(rig,bone).to_quaternion())
    fit.update()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--torso',action='store_true')
    p.add_argument('--chamber',action='store_true')
    p.add_argument('--middle',action='store_true')
    p.add_argument('--rise',action='store_true')
    p.add_argument('--shoulder',action='store_true')
    p.add_argument('--timing',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(SOURCE)==SOURCE_SHA
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=NormalThrust(rig,guard)
    baseline=solver.choices(solver.start,solver.original_hand)
    print('BASELINE',guard.check(),len(baseline),solver.counts,flush=True)
    if a.chamber:
        frame(141)
        solver.start=fit.position(rig,solver.hand)
        solver.original_hand=fit.world(rig,solver.hand).to_quaternion()
        axis=solver.original_hand@solver.hand_blade
        solver.flat=axis.rotation_difference(Vector((0,-1,0)))@solver.original_hand
    hand=rig.data.bones[P+'RightHand']
    middle=rig.data.bones[P+'RightHandMiddle1']
    palm=(middle.head_local-hand.head_local).normalized()
    info=dict(start=list(solver.start),normal_orientation=list(solver.original_hand),
        level_orientation=list(solver.flat),normal_alignment_degrees=math.degrees(solver.original_hand.rotation_difference(solver.flat).angle),
        rest_hand_bone_to_middle_metacarpal_degrees=math.degrees(palm.angle((hand.tail_local-hand.head_local).normalized())))
    reports=[]
    if a.timing:
        frame(141)
        chamber=fit.position(rig,solver.hand)-Vector((0,0,.1))
        h=fit.world(rig,solver.hand).to_quaternion()
        normal=(h@solver.hand_blade).rotation_difference(Vector((0,-1,0)))@h
        for f in (144.,146.,147.,148.,149.,150.,152.):
            frame(f)
            raw=pose(rig)
            for fraction in np.arange(.1,1.001,.05):
                restore(rig,raw)
                target=chamber.lerp(Vector((chamber.x,-1.7315594,chamber.z)),float(fraction))
                choices=[]
                for roll in np.arange(-90.,90.001,15.):
                    choices.extend(solver.choices(target,Quaternion((0,-1,0),math.radians(float(roll)))@normal,pole_step=6,turn_step=6))
                if choices:
                    row=min(choices,key=lambda r:r['score'])
                    solver.apply(row)
                    reports.append(dict(frame=f,fraction=float(fraction),candidates=len(choices),best=row))
                    print('TIMING',f,float(fraction),len(choices),row['outward'],row['flex'],flush=True)
        dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,reports=reports))
        return
    if a.shoulder:
        frame(141)
        chamber=fit.position(rig,solver.hand)-Vector((0,0,.1))
        h=fit.world(rig,solver.hand).to_quaternion()
        normal=(h@solver.hand_blade).rotation_difference(Vector((0,-1,0)))@h
        for f in (147.,148.5,150.,153.):
            target=chamber.lerp(Vector((chamber.x,-1.7315594,chamber.z)),smooth((f-141)/12))
            frame(f)
            raw=pose(rig)
            for elevation,protraction in itertools.product((-15,0,15,30),(-30,-15,0,15,30)):
                restore(rig,raw)
                shoulder_delta(rig,elevation,protraction)
                choices=[]
                for roll in (-12,0,12):
                    choices.extend(solver.choices(target,Quaternion((0,-1,0),math.radians(roll))@normal))
                if choices:
                    row=min(choices,key=lambda r:r['score'])
                    solver.apply(row)
                    reports.append(dict(frame=f,elevation=elevation,protraction=protraction,candidates=len(choices),best=row))
                    print('SHOULDER',f,elevation,protraction,len(choices),row['wrist_bend'],row['outward'],row['upper_turn'],flush=True)
        dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,reports=reports))
        return
    if a.rise:
        frame(141)
        chamber=fit.position(rig,solver.hand)-Vector((0,0,.1))
        hand=fit.world(rig,solver.hand).to_quaternion()
        normal=(hand@solver.hand_blade).rotation_difference(Vector((0,-1,0)))@hand
        for f in (146.5,147.25,148.5):
            target=chamber.lerp(Vector((chamber.x,-1.7315594,chamber.z)),smooth((f-141)/12))
            frame(f)
            raw=pose(rig)
            for rise,yaw in itertools.product((.1,.2,.3),(0,10,20)):
                restore(rig,raw)
                try:
                    feet=raise_body(rig,rise)
                    torso_delta(rig,0,yaw)
                except Exception as error:
                    print('RISE REACH FAIL',f,rise,yaw,str(error),flush=True)
                    continue
                choices=[]
                for roll in (-12,0,12):
                    choices.extend(solver.choices(target,Quaternion((0,-1,0),math.radians(roll))@normal))
                if choices:
                    row=min(choices,key=lambda r:r['score'])
                    solver.apply(row)
                    reports.append(dict(frame=f,rise=rise,yaw=yaw,candidates=len(choices),best=row,feet=feet))
                    print('RISE',f,rise,yaw,len(choices),row['wrist_bend'],row['outward'],row['upper_turn'],flush=True)
        dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,reports=reports))
        return
    if a.middle:
        frame(141)
        chamber=fit.position(rig,solver.hand)-Vector((0,0,.1))
        hand=fit.world(rig,solver.hand).to_quaternion()
        axis=(hand@solver.hand_blade).rotation_difference(Vector((0,-1,0)))
        normal=axis@hand
        target=chamber.lerp(Vector((chamber.x,-1.7315594,chamber.z)),smooth((146.5-141)/12))
        frame(146.5)
        raw=pose(rig)
        for pitch,yaw in itertools.product((-20,-10,0,10,20),(-20,-10,0,10,20)):
            restore(rig,raw)
            torso_delta(rig,pitch,yaw)
            choices=[]
            for roll in (-12,0,12):
                choices.extend(solver.choices(target,Quaternion((0,-1,0),math.radians(roll))@normal))
            if choices:
                row=min(choices,key=lambda r:r['score'])
                solver.apply(row)
                reports.append(dict(pitch=pitch,yaw=yaw,candidates=len(choices),best=row))
                print('MIDDLE',pitch,yaw,len(choices),row['wrist_bend'],row['outward'],row['upper_turn'],flush=True)
        dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,reports=reports,target=list(target)))
        return
    if a.torso:
        for f in (141,153):
            frame(f)
            original=pose(rig)
            yaw_set=range(-15,16,15) if a.chamber else range(-45,46,15)
            xs=(solver.start.x,-.75) if a.chamber else (-.6,-.75)
            ys=(solver.start.y,) if a.chamber and f==141 else ((.1,-.1) if f==141 else (-1.73156,))
            for yaw,x,dz,y in itertools.product(yaw_set,xs,((0.,-.1) if a.chamber else (0.,.1)),ys):
                restore(rig,original)
                torso_yaw(rig,yaw)
                target=Vector((x,y,solver.start.z+dz))
                choices=solver.choices(target,solver.flat)
                tested=[]
                for row in choices[:1]:
                    solver.apply(row)
                    tested.append(row)
                reports.append(dict(frame=f,yaw=yaw,x=x,y=y,height=target.z,feasible=len(choices),counts=solver.counts,best=tested))
                if choices:
                    print('TORSO',f,yaw,x,y,round(target.z,3),len(choices),[(round(r['flex'],1),round(r['outward'],3),round(r['upper_turn'],1)) for r in tested],flush=True)
        dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,anatomical_frames=info,reports=reports))
        return
    for f in (141,153):
        frame(f)
        original=pose(rig)
        shoulder=fit.position(rig,solver.up)
        for dz in (0.,.1,.2,.3):
            for forward,x in itertools.product(((.1,.3,.5) if f==141 else (.8,1.,1.1)),(-.6,-.75,-.9)):
                restore(rig,original)
                target=Vector((x,shoulder.y-forward,solver.start.z+dz))
                choices=solver.choices(target,solver.flat)
                tested=[]
                for row in choices[:3]:
                    restore(rig,original)
                    solver.apply(row)
                    tested.append(row)
                reports.append(dict(frame=f,x=x,height=target.z,forward=forward,feasible=len(choices),counts=solver.counts,best=tested))
                print('NORMAL',f,x,round(target.z,3),forward,len(choices),
                    [(round(r['flex'],1),round(r['outward'],3),round(r['wrist_bend'],1)) for r in tested[:1]],flush=True)
    dump(a.out/'probe.json',dict(source_sha256=SOURCE_SHA,anatomical_frames=info,reports=reports))


if __name__=='__main__':
    main()
