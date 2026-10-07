"""Small A contact neighbourhood, additionally reserving 3 degrees L supination."""
import bpy,json,math,sys,itertools
from pathlib import Path
from mathutils import Matrix,Vector
REPO=Path(__file__).resolve().parents[5]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'art/hoplite/actions/dig_motion_r21'))
import build_cycle as donor
from arm_solver import ArmSolver
W,pb=donor.W,donor.pb
solver=ArmSolver(donor.rig,donor.K,bounds={'l':{'supination':(30,92)}},minimum_clearance={'torso':.02,'shield':.05},preferred_clearance={'torso':.035,'shield':.075})
hits=[];fails=[]
for pitch,yaw,lpro,ltilt,tipx,tipz in itertools.product((58,60,62),(14,18,22),(6,10,14),(16,20,24),(.13,.15,.17),(.015,.075)):
    body={'lean':16,'drop':.13,'forward':-.02,'shift':0,'turn':0,'shoulder_l':lpro,'shoulder_r':0,'shoulder_drop_l':ltilt,'shoulder_drop_r':0}
    p={**body,'pitch':pitch,'yaw':yaw,'roll':0,'tip':Vector((tipx,-.78,tipz))}
    donor.body(p,legs=True);T=donor.tool_transform(p);solver.clearance=donor.clearance_factory()
    try:
        arms={}
        for s in 'lr':
            cur=W @ pb['upperarm_'+s].matrix;guide=cur @ donor.base_up[s].inverted() @ donor.base_E[s]
            if s=='r':guide+=Vector((0,-.1,-.06))
            E,a=solver.solve(s,T @ donor.G[s],guide);solver.apply(s,T @ donor.G[s],E);arms[s]=a
        score=abs(pitch-60)+abs(yaw-18)*.3+abs(lpro-10)*.3+abs(ltilt-20)*.3+abs(tipx-.15)*10+abs(tipz-.015)*10
        hits.append({'score':score,'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'arms':arms})
        print('MARGIN_PASS',json.dumps({'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'Lsup':arms['l']['supination'],'Lflex':arms['l']['elbow_flexion'],'Rflex':arms['r']['elbow_flexion'],'Rdev':arms['r']['deviation_radial'],'Rext':arms['r']['extension']}),flush=True)
    except Exception as e:fails.append({'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'error':str(e)})
    if len(hits)>=12:break
hits.sort(key=lambda c:c['score'])
(HERE/'a_margin_neighbours.json').write_text(json.dumps({'scope':'Endpoint only. Frozen full contacts and old anatomical bounds, additionally narrowed L supination to 92°. No blending, source saves, or continuity certification.','passes':hits,'failures':fails},indent=2))
print('MARGIN_SUMMARY',len(hits),len(fails),flush=True)
