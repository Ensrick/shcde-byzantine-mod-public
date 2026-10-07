"""Read-only source/prep/contact/deep connected R23 branch; no scene saves."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
REPO=Path(__file__).resolve().parents[5];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import build_cycle as donor
W,pb,solver=donor.W,donor.pb,donor.solver
def knot(t,phase,tip,pitch,yaw=0,**body):
    p={n:0 for n in ('lean','drop','forward','shift','turn','shoulder_l','shoulder_r','shoulder_drop_l','shoulder_drop_r','roll')}
    p.update(body);p.update({'t':t,'phase':phase,'tip':tip,'pitch':pitch,'yaw':yaw});return p
# Use the requested chain explicitly in memory: the root's cycle file may still
# be under construction when this independent read-only worker starts.
donor.P={**donor.P,'duration':2.7,'fps':60,'knots':[
    knot(0,'primed',donor.K['tip'],47.0099),
    knot(.24,'ready arms',donor.K['tip'],47.0099,shoulder_l=14),
    knot(.82,'contact',[.15,-.78,.025],60,18,lean=16,drop=.13,forward=-.02,shoulder_l=10,shoulder_drop_l=20),
    knot(1.15,'deep press',[.20,-.80,-.12],60,25,lean=20,drop=.21,forward=-.02,shoulder_l=20,shoulder_drop_l=30),
    knot(1.95,'empty lift',[.265,-.85,.29],46,7,lean=10,drop=.065,forward=.025,shift=-.012,turn=-1,shoulder_l=4,shoulder_r=1,shoulder_drop_l=8),
    knot(2.7,'primed',donor.K['tip'],47.0099)]}
TM0=W @ pb['spine_02'].matrix;H0={s:(W @ pb['hand_'+s].matrix).translation.copy() for s in 'lr'}
rows=[];previous=None;failure=None
times=sorted(set([round(i/60,10) for i in range(70)]+[.24,.82,1.15]))
for t in times:
    if t>1.15+1e-9:continue
    try:
        row=donor.pose(t,previous,legs=True);previous=row
        TM=W @ pb['spine_02'].matrix
        compact={'t':t,'phase':row['phase'],'tip':row['tip'],'arms':{}}
        for s in 'lr':
            H=(W @ pb['hand_'+s].matrix).translation
            a=row.get('arms',{}).get(s,{})
            compact['arms'][s]={k:a.get(k) for k in ('elbow_flexion','supination','extension','deviation_radial','upperarm_rotation_step_deg','elbow_step_m','clearance_m')}
            compact['arms'][s]['arm_residual_m']=(H-(TM @ TM0.inverted() @ H0[s])).length
            compact['arms'][s]['wrist_world_m']=list(H)
        rows.append(compact)
        if any(abs(t-x)<1e-8 for x in (.24,.82,1.15)):print('BRIDGE_EVENT',json.dumps(compact),flush=True)
    except Exception as e:
        failure={'t':t,'error':str(e),'last_success':rows[-1] if rows else None}
        print('BRIDGE_FAIL',json.dumps(failure),flush=True);break
out={'scope':'Read-only in-memory connected native-cadence source→left-clavicle prep→contact→deep; exact p14 contacts and original anatomical/clearance bounds. No scene save, reopened or evaluated surface/visual certificate.',
    'params':donor.P,'samples':len(rows),'passes':failure is None,'failure':failure,'events':[r for r in rows if any(abs(r['t']-x)<1e-8 for x in (.24,.82,1.15))],
    'maximum_native_upperarm_step_deg':{s:max((r['arms'][s]['upperarm_rotation_step_deg'] or 0) for r in rows) for s in 'lr'},'rows':rows}
(HERE/'deep_bridge_check.json').write_text(json.dumps(out,indent=2))
print('BRIDGE_DONE',json.dumps({k:v for k,v in out.items() if k not in ('params','rows','events')}),flush=True)
