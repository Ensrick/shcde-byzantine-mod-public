"""Bounded native high-guard and coherent full-arm downstroke feasibility."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coherent import *

p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
rig,guard,solver,controls,initial=setup()
rows=[]
high_q=Quaternion((1,0,0),math.radians(-130))@controls['flat']
for direction in ((-.35,.10,.93),(-.45,.1,.89),(-.35,-.1,.93),(-.50,.2,.84)):
    body_pose(rig,solver,controls,HIGH)
    shoulder=fit.position(rig,solver.up)
    u=Vector(direction).normalized()
    point=shoulder+u*solver.l1+(high_q@Vector((0,1,0)))*solver.l2
    desired=shoulder+u*solver.l1
    solver.elbow_drop=-u.z*solver.l1
    choices=solver.choices(point,high_q,pole_step=3,turn_step=6)
    ranked=[]
    for row in choices:
        difference=(Vector(row['elbow'])-desired).length
        ranked.append((difference,row['score'],row))
    ranked.sort(key=lambda value:value[:2])
    print('HIGH GEOMETRY',direction,len(choices),None if not ranked else ranked[0][0],flush=True)
    good=[]
    failures=[]
    for _,_,row in ranked[:40]:
        body_pose(rig,solver,controls,HIGH)
        try:
            solver.apply(row)
            high=capture(rig,solver)
            high['clavicle_roll']=row['clavicle_roll']
            samples=[]
            for f in np.arange(HIGH,HIT+.001,.5):
                m=cut_pose(rig,solver,controls,high,float(f))
                samples.append(dict(frame=float(f),anatomy=m))
        except Exception as error:
            failures.append(str(error))
        else:
            good.append(dict(high=high,row=row,samples=samples))
            break
    result=dict(direction=list(direction),target=list(point),desired_elbow=list(desired),candidates=len(choices),
        coherent_passes=good,failed=failures)
    rows.append(result)
    print('WHOLE ARM',direction,len(good),None if good else failures[:1],flush=True)
dump(a.out,dict(source_sha256=SOURCE_SHA,rows=rows,scope='Original native guards, coherent cut only; no contacts/complete recovery proof.'))
