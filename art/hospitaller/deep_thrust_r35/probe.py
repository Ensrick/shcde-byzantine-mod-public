"""Test whole-chain feasibility and actual draw-back before a full native bake."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import deep_controls as ctrl
from deep_controls import *


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--flex',type=float,default=110.)
    parser.add_argument('--grid-phase',type=float)
    parser.add_argument('--fine',action='store_true')
    parser.add_argument('--pitch',type=float,default=0.)
    parser.add_argument('--roll',type=float,default=0.)
    parser.add_argument('--flat-roll',action='store_true')
    parser.add_argument('--phase',type=float)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    assert sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    solver=NormalThrust(rig,guard)
    initial_heading=ctrl.heading(rig)
    controls=ctrl.targets(rig,solver,initial_heading,chamber_flex=args.flex)
    controls['blade_pitch'],controls['palm_roll']=args.pitch,args.roll
    rows=[]
    if args.grid_phase is not None:
        f=args.grid_phase
        body=ctrl.body_pose(rig,f,initial_heading,controls['body_heights'],controls['initial_hip'])
        target,orientation=ctrl.hand_control(f,controls,rig,solver)
        raw=pose(rig)
        pitches,rolls=((-6,-3,0,3,6),(-12,-6,0,6,12)) if args.fine else ((-20,-10,0,10,20),(-60,-45,-30,-15,0,15,30,45,60))
        if args.flat_roll:
            pitches,rolls=(0,),(-60,-45,-30,-15,0,15,30,45,60)
        for pitch,roll in itertools.product(pitches,rolls):
            restore(rig,raw)
            q=Quaternion((0,-1,0),math.radians(roll))@Quaternion((-1,0,0),math.radians(pitch))@orientation
            solver.elbow_drop=.5
            bank=solver.choices(target,q)
            low=[row for row in bank if ctrl.elbow_min_outward(f)<=row['outward']<.30 and row['elbow_z']<fit.position(rig,solver.up).z-ctrl.elbow_min_drop(f)]
            if low:
                chosen=solver.apply(low[0])
                rows.append(dict(frame=f,pitch=pitch,roll=roll,count=len(low),pose=chosen,hand=list(q)))
                print('DEEP ORIENTATION',f,pitch,roll,len(low),chosen['outward'],chosen['wrist_bend'],flush=True)
        dump(args.out/'probe.json',dict(source_sha256=SOURCE_SHA,frame=f,target=list(target),rows=rows))
        return
    for f in ((args.phase,) if args.phase is not None else (121.,126.,131.,136.,141.,144.,147.,150.,153.)):
        body=ctrl.body_pose(rig,f,initial_heading,controls['body_heights'],controls['initial_hip'])
        target,orientation=ctrl.hand_control(f,controls,rig,solver)
        solver.elbow_drop=.5
        bank=solver.choices(target,orientation)
        low=[row for row in bank if ctrl.elbow_min_outward(f)<=row['outward']<.30 and row['elbow_z']<fit.position(rig,solver.up).z-ctrl.elbow_min_drop(f)]
        chosen=solver.apply(low[0]) if low else None
        crossings=None
        guard_body=None
        if chosen:
            mesh=bpy.data.objects['Foot R1 | body']
            mesh.hide_viewport=False
            mesh.hide_set(False)
            fit.update()
            arm=prior.regions.selection(mesh,['RightForeArm'],.55)
            torso=prior.regions.selection(mesh,['Spine'],.55)
            crossings=len(fit.crossings(*arm[:2],*torso[:2]))
            guard_obj=bpy.data.objects['Foot R6 | Guard_low']
            guard_obj.hide_viewport=False
            guard_obj.hide_set(False)
            fit.update()
            guard_body=len(fit.crossings(*fit.evaluated(guard_obj),*fit.evaluated(mesh)))
        bounds=None if not bank else dict(outward=[min(row['outward'] for row in bank),max(row['outward'] for row in bank)],elbow_z=[min(row['elbow_z'] for row in bank),max(row['elbow_z'] for row in bank)])
        rows.append(dict(frame=f,body=body,target=list(target),shoulder=list(fit.position(rig,solver.up)),count=len(low),pose=chosen,forearm_torso=crossings,guard_body=guard_body,diagnostic=solver.counts,native_bounds=bounds))
        print('DEEP PROBE',f,len(low),None if chosen is None else (chosen['flex'],chosen['outward'],chosen['wrist_bend']),flush=True)
    dump(args.out/'probe.json',dict(source_sha256=SOURCE_SHA,controls={k:list(v) if isinstance(v,(Vector,Quaternion)) else v for k,v in controls.items()},rows=rows))


if __name__=='__main__':
    main()
