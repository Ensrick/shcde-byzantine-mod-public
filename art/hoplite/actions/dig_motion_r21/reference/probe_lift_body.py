"""Bounded R21 lift-body probe. Grips, limbs, geometry and limits never change."""
import argparse, itertools, json, math, sys, copy, hashlib
from pathlib import Path
from mathutils import Vector

HERE=Path(__file__).resolve().parent
H=HERE.parent
sys.path.insert(0,str(H))
import build_cycle as b

def digest(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def solve(t,previous):
    p=b.sample(t)
    knees=b.body(p,legs=True); T=b.tool_transform(p); b.shovel.matrix_world=T
    b.solver.clearance=b.clearance_factory()
    iw=math.exp(-((t-1.10)/.35)**2); lw=math.exp(-((t-1.80)/.45)**2)
    b.solver.minimum_clearance={'torso':.02,'shield':.05+.035*(iw+lw)}
    arms={}
    for s in 'lr':
        b.solver.minimum_clearance['torso']=.02+(.025*lw if s=='l' else 0)
        current=b.W @ b.pb['upperarm_'+s].matrix
        guide=current @ b.base_up[s].inverted() @ b.base_E[s]
        guide+=Vector((0,-.04*lw,0)) if s=='l' else Vector((0,-.075*(iw+math.exp(-((t-1.80)/.42)**2)),0))
        prev=previous.get('arms',{}).get(s) if previous else None
        E,row=b.solver.solve(s,T @ b.G[s],guide,previous=prev)
        b.solver.apply(s,T @ b.G[s],E)
        actual=b.W @ b.pb['hand_'+s].matrix
        row['grip_position_error']=(actual.translation-(T @ b.G[s]).translation).length
        row['grip_orientation_error_deg']=math.degrees(actual.to_quaternion().rotation_difference((T @ b.G[s]).to_quaternion()).angle)
        arms[s]=row
    return {'t':t,'arms':arms,'knees':knees}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--time',type=float,default=1.6)
    p.add_argument('--winner',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    baseline=copy.deepcopy(b.P)
    report=json.loads((b.OUT/'failed_report.json').read_text())
    previous=next((r for r in reversed(report) if r.get('arms') and 0<a.time-r['t']<=1/b.P['fps']+1e-5),None)
    if a.winner:
        for knot in b.P['knots']:
            if knot['phase'] in ('lift','loaded'): knot['forward']+=.06
        rows=[b.pose(a.time,previous),b.pose(1.8,None),b.pose(2.06,None)]
        receipt={'source_cycle_sha256':digest(H/'cycle.json'),'arm_solver_sha256':digest(H/'arm_solver.py'),
                 'offset':{'forward':.06},'builder':'current pose including dynamic preferred clearances','rows':rows}
        (HERE/'lift_body_winner_recheck.json').write_text(json.dumps(receipt,indent=2))
        print('WINNER_RECHECK',json.dumps({'Ltorso':[r['arms']['l']['clearance_m']['torso'] for r in rows],
                                          'knees':[r['knees'] for r in rows]}),flush=True)
        return
    offsets=[(0,0,0)]
    offsets += [(sh,dep,fwd) for sh,dep,fwd in itertools.product((0,4,8,12,-4),(0,-4,-8,4),(0,.02,.04,.06,-.02)) if (sh,dep,fwd)!=(0,0,0)]
    found=[]; failures={}
    for index,(sh,dep,fwd) in enumerate(offsets):
        b.P=copy.deepcopy(baseline)
        for knot in b.P['knots']:
            if knot['phase'] in ('lift','loaded'):
                knot['shoulder_l']+=sh
                knot['shoulder_drop_l']=max(0,knot['shoulder_drop_l']+dep)
                knot['forward']+=fwd
        try:
            rows=[solve(a.time,previous),solve(1.8,None),solve(2.06,None)]
            cost=(sh/8)**2+(dep/8)**2+(fwd/.04)**2
            result={'index':index,'cost':cost,'offset':{'shoulder_l':sh,'shoulder_drop_l':dep,'forward':fwd},'rows':rows,
                    'knots':[k for k in b.P['knots'] if k['phase'] in ('lift','loaded')]}
            found.append(result)
            print('LIFT_FEASIBLE',json.dumps({'index':index,'cost':cost,'offset':result['offset'],'Ltorso':[r['arms']['l']['clearance_m']['torso'] for r in rows]}),flush=True)
            if len(found)>=12: break
        except Exception as e:
            reason=str(e); failures[reason]=failures.get(reason,0)+1
    found.sort(key=lambda r:r['cost'])
    receipt={'source_cycle_sha256':digest(H/'cycle.json'),'arm_solver_sha256':digest(H/'arm_solver.py'),
             'time':a.time,'history_t':previous['t'] if previous else None,'trials':index+1,'valid':len(found),'best':found[:8],'failures':failures}
    (HERE/'lift_body_probe.json').write_text(json.dumps(receipt,indent=2))
    print('LIFT_PROBE_DONE',json.dumps({'trials':index+1,'valid':len(found),'best_offsets':[r['offset'] for r in found[:3]],'failure_classes':len(failures)}),flush=True)

if __name__=='__main__':main()
