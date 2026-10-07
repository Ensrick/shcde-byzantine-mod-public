"""Read-only connected bridge from original p14 through preserved R21 prep."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
REPO=Path(__file__).resolve().parents[5]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'art/hoplite/actions/dig_motion_r21'))
import build_cycle as donor
W,pb,solver=donor.W,donor.pb,donor.solver
base_torso=W @ pb['spine_02'].matrix
base_hand={s:W @ pb['hand_'+s].matrix for s in 'lr'}

recipes=json.loads((HERE/'soft_body_all_passes.json').read_text())['passes']
summaries=[]
for index in (0,2,7,9,14):
    c=recipes[index]
    p1={**c['body'],'pitch':c['pitch'],'yaw':c['yaw'],'roll':c['roll'],'tip':Vector(c['tip'])}
    rows=[];prev=None;failure=None
    try:
        for i in range(21):
            r=donor.pose(.34*i/20,prev,legs=True)
            prev=r;rows.append({'segment':'source_to_prep','u':i/20,'arms':r.get('arms',{})})
        p0=donor.sample(.34);p0['roll']=0
        for i in range(1,61):
            u=i/60;q=u*u*(3-2*u)
            p={n:p0[n]*(1-q)+p1[n]*q for n in p1 if n!='tip'};p['tip']=p0['tip'].lerp(p1['tip'],q)
            donor.body(p,legs=True)
            T=donor.tool_transform(p) @ Matrix.Rotation(math.radians(p['roll']),4,'Z')
            solver.clearance=donor.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
            arms={}
            for s in 'lr':
                cur=W @ pb['upperarm_'+s].matrix;guide=cur @ donor.base_up[s].inverted() @ donor.base_E[s]
                if s=='r':guide+=Vector((0,-.1*q,-.06*q))
                E,a=solver.solve(s,T @ donor.G[s],guide,previous=prev.get('arms',{}).get(s))
                solver.apply(s,T @ donor.G[s],E);arms[s]=a
            torso=W @ pb['spine_02'].matrix
            residual={s:((T @ donor.G[s]).translation-(torso @ base_torso.inverted() @ base_hand[s]).translation).length for s in 'lr'}
            rows.append({'segment':'prep_to_contact','u':u,'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'arms':arms,'arm_residual_m':residual})
            prev={'arms':arms}
    except Exception as e:failure={'error':str(e),'segment':rows[-1]['segment'] if rows else 'source','last_success_u':rows[-1]['u'] if rows else None,'next_u':i/(60 if len(rows)>21 else 20)}
    result={'recipe_index':index,'recipe':{k:v for k,v in c.items() if k!='solution'},'connected_pass':failure is None,'failure':failure,'last_success':rows[-1] if rows else None,'rows':rows}
    summaries.append(result)
    print('BRIDGE_RESULT',json.dumps({k:v for k,v in result.items() if k not in ('rows','last_success')}),flush=True)
    if failure is None:print('BRIDGE_CONTACT',json.dumps(rows[-1]),flush=True)
    (HERE/'prep_bridge_results.json').write_text(json.dumps(summaries,indent=2))
    if failure is None:break
