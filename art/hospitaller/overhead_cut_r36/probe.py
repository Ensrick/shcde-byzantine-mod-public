"""Bounded original-guard feasibility before generating a full motion."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *

p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--frames',type=float,nargs='+')
p.add_argument('--recovery-grid',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.out.parent.mkdir(parents=True,exist_ok=True)
rig,guard,solver,controls,initial=setup()
rows=[]
if a.recovery_grid:
    for f in (165.,169.,173.,177.):
        for power in (.4,.6,.8,1.,1.3,1.6,2.):
            body_pose(rig,solver,controls,f)
            point,q,guide=target(f,controls,rig,solver)
            t=smooth((f-HIT)/(END-HIT))**power
            finish=Quaternion((1,0,0),math.radians(35))@controls['flat']
            q=finish.slerp(controls['ready_orientation'],t)
            solver.elbow_drop=-(guide.z-fit.position(rig,solver.up).z)
            bank=solver.choices(point,q)
            rows.append(dict(frame=f,orientation_power=power,candidates=len(bank),counts=solver.counts))
            print('RECOVERY GRID',f,power,len(bank),flush=True)
    dump(a.out,dict(source_sha256=SOURCE_SHA,rows=rows,scope='Bounded recovery orientation probe, original native guards.'))
    raise SystemExit(0)
for f in a.frames or (121.,127.,133.,139.,145.,149.,153.,157.,161.,173.,185.,197.):
    body_pose(rig,solver,controls,f)
    point,q,guide=target(f,controls,rig,solver)
    solver.elbow_drop=-(guide.z-fit.position(rig,solver.up).z)
    bank=solver.choices(point,q)
    chosen=solver.apply(bank[0]) if bank else None
    rows.append(dict(frame=f,target=list(point),shoulder=list(fit.position(rig,solver.up)),candidates=len(bank),pose=chosen,counts=solver.counts))
    print('OVERHEAD PROBE',f,len(bank),None if not chosen else (chosen['flex'],chosen['wrist_bend'],chosen['outward']),flush=True)
dump(a.out,dict(source_sha256=SOURCE_SHA,rows=rows,scope='Native guarded poses only; not complete action or collision proof.'))
