"""Read-only R22 endpoint feasibility; saves JSON only, never Blender data."""
import bpy, json, math, sys, itertools
from pathlib import Path
from mathutils import Matrix, Vector
REPO=Path(__file__).resolve().parents[5]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'art/hoplite/actions/dig_motion_r21'))
import build_cycle as donor

rig=donor.rig; W=donor.W; pb=donor.pb; solver=donor.solver
solver.guide_weight=1

def flex(s,S,H):
    a,b=solver.lengths[s]; d=(H-S).length
    if not abs(a-b)+1e-6<d<a+b-1e-6: return None
    return math.degrees(math.acos(max(-1,min(1,(d*d-a*a-b*b)/(2*a*b)))))

hits=[]; tested=0
for lean,drop,forward,left_drop,left_protract in itertools.product((6,10,12),(.06,.08,.10),(-.015,.015),(0,10,20),(0,8)):
    body={'lean':lean,'drop':drop,'forward':forward,'shift':0,'turn':0,'shoulder_l':left_protract,'shoulder_r':0,'shoulder_drop_l':left_drop,'shoulder_drop_r':0}
    donor.body(body,legs=False)
    shoulders={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
    for pitch,yaw,tipx,tipy,tipz in itertools.product((60,65,70,75,80),(-10,0,10),(.15,.20,.25,.30),(-.60,-.675,-.75,-.825),(.015,-.025)):
        tested+=1
        p={**body,'pitch':pitch,'yaw':yaw,'tip':Vector((tipx,tipy,tipz))}
        T=donor.tool_transform(p)
        Fs={s:flex(s,shoulders[s],(T @ donor.G[s]).translation) for s in 'lr'}
        if any(Fs[s] is None for s in 'lr') or not 65<Fs['r']<110 or not 10<Fs['l']<100: continue
        # Prefer source-lane, ample elbow movement, modest accommodation.
        score=((Fs['r']-90)/20)**2+((Fs['l']-45)/40)**2+((tipx-.1955)/.2)**2+((tipy+.8253)/.2)**2+((pitch-68)/20)**2+drop*2+lean*.02
        hits.append({'score':score,'body':body,'pitch':pitch,'yaw':yaw,'tip':[tipx,tipy,tipz],'flex':Fs})
hits.sort(key=lambda r:r['score'])
passed=[]; failed=[]
for c in hits[:100]:
    donor.body(c['body'],legs=True)
    T=donor.tool_transform({**c['body'],'pitch':c['pitch'],'yaw':c['yaw'],'tip':Vector(c['tip'])})
    solver.clearance=donor.clearance_factory()
    solver.minimum_clearance={'torso':.02,'shield':.05}
    solver.preferred_clearance={'torso':.035,'shield':.075}
    result={}
    try:
        for s in 'lr':
            current=W @ pb['upperarm_'+s].matrix
            guide=current @ donor.base_up[s].inverted() @ donor.base_E[s]
            if s=='r':guide+=Vector((0,-.07,0))
            E,row=solver.solve(s,T @ donor.G[s],guide)
            solver.apply(s,T @ donor.G[s],E)
            result[s]=row
        c['solution']=result; passed.append(c)
    except Exception as e:
        c['error']=str(e); failed.append(c)
    if len(passed)>=12:break
out={'scope':'p14 exact frozen sockets, source anatomy bounds, rigid tool/body in memory, no blend saved. Endpoint feasibility only; no continuity or appearance certification.',
     'tested_geometric_targets':tested,'geometric_hits':len(hits),'solver_passes':passed,'solver_failures':failed,'top_geometric':hits[:20]}
(HERE/'fixed_contact_endpoint_feasibility.json').write_text(json.dumps(out,indent=2))
print('SCAN_TOTAL',tested,len(hits),len(passed),len(failed))
for c in passed:
    print('PASS',json.dumps({k:v for k,v in c.items() if k!='solution'}))
    print('ARMS',json.dumps(c['solution']))
for c in failed[:5]:print('FAIL',json.dumps({k:v for k,v in c.items() if k!='solution'}))
