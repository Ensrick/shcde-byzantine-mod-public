"""Small offline coupled body/tool feasibility sweep; cannot alter grips or limits."""
import sys, json, itertools, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
import build_cycle as m
results={}
for idx in (3,4):
    k=m.P['knots'][idx]; choices=[]; rejected={}
    for lean,drop,forward,yaw in itertools.product((16,20,24,28),(.22,.25,.28),(-.12,-.09,-.06),(9,12,15)):
        p=dict(k);p.update(lean=lean,drop=drop,forward=forward,yaw=yaw,tip=Vector(k['tip']))
        m.body(p,legs=False);T=m.tool_transform(p);m.solver.clearance=m.clearance_factory()
        rows={}
        try:
            for s in 'lr':
                current=m.W @ m.pb['upperarm_'+s].matrix
                guide=current @ m.base_up[s].inverted() @ m.base_E[s]
                E,a=m.solver.solve(s,T @ m.G[s],guide)
                rows[s]=a
        except Exception as e:
            reason=str(e).split(':')[0]; rejected[reason]=rejected.get(reason,0)+1; continue
        cost=sum(a['cost'] for a in rows.values())+((lean-k['lean'])/12)**2+((drop-k['drop'])/.08)**2+((forward-k['forward'])/.08)**2+((yaw-k['yaw'])/12)**2
        choices.append({'cost':cost,'parameters':{n:p[n] for n in ('lean','drop','forward','yaw')},'arms':rows})
    choices.sort(key=lambda x:x['cost']);results[str(idx)]={'valid_count':len(choices),'rejections':rejected,'best':choices[:8]}
    print('KNOT',idx,json.dumps(results[str(idx)]),flush=True)
(m.OUT/'fit_knots.json').write_text(json.dumps(results,indent=2))
print('FIT_DONE',flush=True)
