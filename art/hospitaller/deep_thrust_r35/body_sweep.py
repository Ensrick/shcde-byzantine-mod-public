"""Bounded whole-body clearance/heading trials at the blocked middle phase."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import deep_controls as ctrl
from deep_controls import *

parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--local',action='store_true')
parser.add_argument('--phase',type=float,default=147.)
parser.add_argument('--yaw-only',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Templar']
frame(121)
guard=WristGuard(rig)
solver=NormalThrust(rig,guard)
initial_heading=ctrl.heading(rig)
controls=ctrl.targets(rig,solver,initial_heading)
controls['blade_pitch']=controls['palm_roll']=0.
rows=[]
for yaw,shift in itertools.product((-20,-10,0,10) if args.yaw_only else ((-10,0,10,20) if args.local else (0,10,20)),(0,) if args.yaw_only else ((-.30,-.25,-.20,-.15,0) if args.local else (0,.15,.30))):
    ctrl.body_pose(rig,args.phase,initial_heading,controls['body_heights'],controls['initial_hip'])
    target,q=ctrl.hand_control(args.phase,controls,rig,solver)
    feet={side:(fit.position(rig,rig.pose.bones[P+side+'Foot']),fit.position(rig,rig.pose.bones[P+side+'Leg']),fit.world(rig,rig.pose.bones[P+side+'Foot']).to_quaternion()) for side in ('Right','Left')}
    torso_yaw(rig,yaw)
    hips=rig.pose.bones[P+'Hips']
    parent=fit.world(rig,hips.parent) if hips.parent else rig.matrix_world
    rest=hips.parent.bone.matrix_local.inverted()@hips.bone.matrix_local if hips.parent else hips.bone.matrix_local
    hips.location+=(parent.to_3x3()@rest.to_3x3()).inverted()@Vector((shift,0,0))
    fit.update()
    for side,values in feet.items():
        leg_pose(rig,side,*values)
    bank=solver.choices(target,q)
    low=[row for row in bank if ctrl.elbow_min_outward(args.phase)<=row['outward']<.3 and row['elbow_z']<fit.position(rig,solver.up).z-ctrl.elbow_min_drop(args.phase)]
    chosen=solver.apply(low[0]) if low else None
    crossings=None
    if chosen:
        mesh=bpy.data.objects['Foot R1 | body']
        mesh.hide_viewport=False
        mesh.hide_set(False)
        fit.update()
        arm=prior.regions.selection(mesh,['RightForeArm'],.55)
        torso=prior.regions.selection(mesh,['Spine'],.55)
        crossings=len(fit.crossings(*arm[:2],*torso[:2]))
    rows.append(dict(yaw=yaw,shift=shift,count=len(low),forearm_torso=crossings,pose=chosen,diagnostic=solver.counts))
    print('BODY SWEEP',yaw,shift,len(low),crossings,flush=True)
dump(args.out/'sweep.json',dict(source_sha256=SOURCE_SHA,phase=args.phase,rows=rows))
