"""Drive the humerus direction; fit forearm/wrist within original native limits."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coherent import *


def direction_between(a,b,t):
    return Quaternion().slerp(a.rotation_difference(b),t)@a


def arm_controls(rig,solver,controls,f):
    shoulder=fit.position(rig,solver.up)
    ready=controls['ready_elbow'].normalized()
    high=Vector((-.35,.10,.93)).normalized()
    low=Vector((-.45,.10,-.88)).normalized()
    qhigh=Quaternion((1,0,0),math.radians(-130))@controls['flat']
    qlow=Quaternion((1,0,0),math.radians(35))@controls['flat']
    if f<=HIGH:
        t=smooth((f-START)/(HIGH-START))
        u=direction_between(ready,high,t)
        q=controls['ready_orientation'].slerp(qhigh,t)
    elif f<=HIT:
        t=smooth((f-HIGH)/(HIT-HIGH))
        u=bezier(high,Vector((-.75,-.90,.4)),Vector((-.75,-.90,-.5)),low,t).normalized()
        q=qhigh.slerp(qlow,t)
    else:
        t=smooth((f-HIT)/(END-HIT))
        u=direction_between(low,ready,t)
        q=qlow.slerp(controls['ready_orientation'],t)
    return shoulder,u.normalized(),q


def choices(solver,shoulder,u,orientation):
    palm=(orientation@Vector((0,1,0))).normalized()
    x=(orientation@Vector((1,0,0))).normalized()
    z=palm.cross(x).normalized()
    parent=fit.world(solver.rig,solver.clavicle).to_quaternion()
    raw_clavicle=solver.clavicle.rotation_quaternion.copy()
    records=[]
    counts=dict(cones=0,flex=0,upper=0,fore=0,hand=0)
    for bend in (0.,10.,20.,30.):
        for azimuth in ((0.,) if bend==0 else range(-180,180,15)):
            b,p=math.radians(bend),math.radians(azimuth)
            v=(palm*math.cos(b)+(x*math.cos(p)+z*math.sin(p))*math.sin(b)).normalized()
            counts['cones']+=1
            flex=math.degrees(u.angle(v))
            if not 5.2<=flex<=139.8: continue
            counts['flex']+=1
            hinge=u.cross(v).normalized()
            uq=(native.frame(hinge,u)@solver.guard.calibration['upper_calibration']).to_quaternion()
            base=(parent@solver.up_rest).inverted()@uq
            axial=math.degrees(base.to_swing_twist('Y')[1])
            low,top=max(-30.,axial-72.8),min(30.,axial+72.8)
            if low>top: continue
            roll=min(top,max(low,0.))
            cq=Quaternion((0,1,0),math.radians(roll))
            raw_upper=(parent@cq@solver.up_rest).inverted()@uq
            if abs(math.degrees(raw_upper.to_swing_twist('Y')[1]))>72.81: continue
            counts['upper']+=1
            lq0=(native.frame(hinge,v)@solver.guard.calibration['lower_calibration']).to_quaternion()
            for turn in np.arange(-69.,69.001,6.):
                lq=Quaternion(v,math.radians(float(turn)))@lq0
                raw_fore=(uq@solver.fore_rest).inverted()@lq
                e=raw_fore.to_euler('XYZ')
                if any(not solver.profile['min_'+n]<=value<=solver.profile['max_'+n] for n,value in zip(('x','y','z'),e)): continue
                counts['fore']+=1
                raw_hand=(lq@solver.hand_rest).inverted()@orientation
                twist=math.degrees(raw_hand.to_swing_twist('Y')[1])
                if abs(twist)>72.8: continue
                counts['hand']+=1
                score=(.4*math.radians(bend)**2+.05*math.radians(turn)**2+
                    .05*math.radians(twist)**2+.2*math.radians(roll)**2)
                records.append(dict(score=score,rotations=[list(q) for q in (raw_clavicle@cq,raw_upper,raw_fore,raw_hand)],
                    elbow=list(shoulder+u*solver.l1),target=list(shoulder+u*solver.l1+v*solver.l2),
                    flex=flex,wrist_bend=bend,turn=float(turn),clavicle_roll=roll))
    solver.counts=counts
    return sorted(records,key=lambda row:row['score'])
