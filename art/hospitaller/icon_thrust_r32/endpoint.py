"""Search a checked contact pose with exact blade aim and unchanged physical grip."""
import argparse
import itertools
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r32_endpoint_arm',HERE/'build.py')
arm=importlib.util.module_from_spec(spec)
spec.loader.exec_module(arm)
SOURCE,SOURCE_SHA,ExtendArm,WristGuard=arm.SOURCE,arm.SOURCE_SHA,arm.ExtendArm,arm.WristGuard


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--pitch',type=float,default=0.)
    p.add_argument('--windup',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=ExtendArm(rig,guard)
    frame(141 if a.windup else 153)
    original=pose(rig)
    shoulder=fit.position(rig,solver.up)
    parent=fit.world(rig,solver.up.parent).to_quaternion()
    profile=guard.native_profile()
    goal=Vector((0,-math.cos(math.radians(a.pitch)),-math.sin(math.radians(a.pitch))))
    choices=[]
    print('PHYSICAL blade/hand axis angle',math.degrees(solver.hand_blade.angle(Vector((0,1,0)))),flush=True)
    for flex in ((100,110,120) if a.windup else (28,40,50,60,70,80)):
        reach=math.sqrt(solver.l1**2+solver.l2**2+2*solver.l1*solver.l2*math.cos(math.radians(flex)))
        for dx,dz in itertools.product(((-.1,-.25,-.4) if a.windup else (-.1,)),((-.2,0.,.2,.4) if a.windup else (0.,.2,.4,.6,.8,1.))):
            if dz>=reach:
                continue
            if reach*reach<=dx*dx+dz*dz:
                continue
            target=shoulder+Vector((dx,-math.sqrt(reach*reach-dx*dx-dz*dz),dz))
            for pole in (range(-90,91,15) if a.windup else (-60,-30,0,30,60)):
                elbow=fit.elbow_circle(shoulder,target,solver.l1,solver.l2,shoulder+Vector((-.15,0,-1)))
                elbow=shoulder+Quaternion((target-shoulder).normalized(),math.radians(pole))@(elbow-shoulder)
                u,v=(elbow-shoulder).normalized(),(target-elbow).normalized()
                hinge=u.cross(v).normalized()
                uq=(native.frame(hinge,u)@guard.calibration['upper_calibration']).to_quaternion()
                raw_upper=(parent@solver.up_rest).inverted()@uq
                if abs(math.degrees(raw_upper.to_swing_twist('Y')[1]))>74.8:
                    continue
                lq0=(native.frame(hinge,v)@guard.calibration['lower_calibration']).to_quaternion()
                for turn in (-69.8,-60,-45,-30,-15,0,15,30,45,60,69.8):
                    lq=Quaternion(v,math.radians(turn))@lq0
                    raw_fore=(uq@solver.fore_rest).inverted()@lq
                    e=raw_fore.to_euler('XYZ')
                    if any(not profile['min_'+n]<=x<=profile['max_'+n] for n,x in zip(('x','y','z'),e)):
                        continue
                    h0=lq@solver.hand_rest@solver.old_hand
                    aligned=(h0@solver.hand_blade).rotation_difference(goal)@h0
                    for roll in range(-180,180,10):
                        hq=Quaternion(goal,math.radians(roll))@aligned
                        raw_hand=(lq@solver.hand_rest).inverted()@hq
                        bend=math.degrees(v.angle(hq@Vector((0,1,0))))
                        twist=math.degrees(raw_hand.to_swing_twist('Y')[1])
                        if bend>34.8 or abs(twist)>74.8:
                            continue
                        outward=shoulder.x-elbow.x
                        if a.windup and (not .03<outward<.3 or elbow.z>target.z-.2):
                            continue
                        cost=flex/25+abs(dz)*6+max(0,outward-.25)*12+abs(turn)/200+bend/200
                        choices.append((cost,dict(flex=flex,dz=dz,pole=pole,turn=turn,bend=bend,
                            twist=twist,outward=outward,target=list(target),elbow=list(elbow),
                            rotations={solver.up.name:list(raw_upper),solver.lo.name:list(raw_fore),solver.hand.name:list(raw_hand)})))
    choices.sort(key=lambda item:item[0])
    assert choices,'No exact forward blade inside original bounds'
    tested=[]
    for _,record in choices[:20]:
        restore(rig,original)
        for n,q in record['rotations'].items():
            rig.pose.bones[n].rotation_quaternion=q
        fit.update()
        record['anatomy']=guard.check()
        record['pose']=pose(rig)
        tested.append(record)
    dump(a.out,dict(source_sha256=SOURCE_SHA,pitch=a.pitch,physical_blade_hand_axis_angle=math.degrees(solver.hand_blade.angle(Vector((0,1,0)))),
        feasible_count=len(choices),choices=tested))
    print('EXACT FORWARD',len(choices),[(r['flex'],r['dz'],r['outward'],r['bend']) for r in tested[:5]],flush=True)


if __name__=='__main__':
    main()
