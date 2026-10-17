"""Whole-arm shoulder sweep; native elbow/wrist relationships stay coupled."""
import sys
from pathlib import Path
LOCAL=Path(__file__).resolve().parent
sys.path.insert(0,str(LOCAL.parent/'overhead_cut_r36'))
from motion import *

PROJECT=Path('D:/CodexArtProjects/hospitaller-whole-arm-r37')


def capture(rig,solver):
    return dict(raw={bone.name:list(bone.rotation_quaternion) for bone in solver.chain},
        world={bone.name:list(fit.world(rig,bone).to_quaternion()) for bone in solver.chain})


def cut_pose(rig,solver,controls,high,f):
    body_pose(rig,solver,controls,f)
    t=smooth((f-HIGH)/(HIT-HIGH))
    delta=Quaternion((1,0,0),math.radians(165*t))
    upper=delta@Quaternion(high['world'][solver.up.name])
    raw=(fit.world(rig,solver.clavicle).to_quaternion()@solver.up_rest).inverted()@upper
    axial=math.degrees(raw.to_swing_twist('Y')[1])
    low,top=max(-30.,axial-72.8),min(30.,axial+72.8)
    assert low<=top,('No bounded shoulder-girdle support',f,axial)
    roll=min(top,max(low,high.get('clavicle_roll',0.)))
    solver.clavicle.rotation_quaternion=solver.clavicle.rotation_quaternion@Quaternion((0,1,0),math.radians(roll))
    fit.update()
    for bone in (solver.up,solver.lo,solver.hand):
        fit.set_rotation(rig,bone,delta@Quaternion(high['world'][bone.name]))
    fit.update()
    return solver.guard.check()
