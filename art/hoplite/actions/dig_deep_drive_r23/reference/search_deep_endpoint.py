"""Read-only R23 deep endpoint search with exact p14 full contacts."""
import bpy,json,math,sys,itertools
from pathlib import Path
from mathutils import Matrix,Vector
REPO=Path(__file__).resolve().parents[5];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import build_cycle as donor
from arm_solver import wrist_decomp
W,pb,solver=donor.W,donor.pb,donor.solver
TM0=W @ pb['spine_02'].matrix;H0={s:(W @ pb['hand_'+s].matrix).translation.copy() for s in 'lr'}
def flex(s,S,H):
    a,b=solver.lengths[s];d=(H-S).length
    if not abs(a-b)+1e-6<d<a+b-1e-6:return None
    return math.degrees(math.acos(max(-1,min(1,(d*d-a*a-b*b)/(2*a*b)))))
def has_anatomy(s,S,Mh):
    Wr=Mh.translation;C,rad,u=solver._circle(s,S,Wr)
    ref=donor.base_E[s]-C;v=(ref-u*ref.dot(u)).normalized();w=u.cross(v).normalized()
    axis=(Mh @ solver.grip_rel_inv[s]).to_3x3().col[2]
    for phi in range(-180,180,5):
        E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        d=wrist_decomp(s,S,E,Wr,Mh.to_3x3(),solver.axes[s],axis)
        if d and all(solver.bounds[s][n][0]<=d[n]<=solver.bounds[s][n][1] for n in ('supination','extension','deviation_radial')):return True
    return False
tested=0;geometric=0;anatomical=0;fits=[];failures=[]
bodygrid=list(itertools.product((20,16,24,28),(.21,.18,.24,.25),(-.02,-.06,.02),(20,10,25),(30,20,35),(0,-15,15,-25,25),(0,10)))
for lean,drop,forward,Lpro,Ldep,Rpro,Rdep in bodygrid:
    b={'lean':lean,'drop':drop,'forward':forward,'shift':0,'turn':0,'shoulder_l':Lpro,'shoulder_r':Rpro,'shoulder_drop_l':Ldep,'shoulder_drop_r':Rdep}
    donor.body(b,legs=False);S={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};TM=W @ pb['spine_02'].matrix
    for pitch,yaw,x,y,z in itertools.product((60,65,55,50),(18,10,25),(.15,.10,.20),(-.86,-.80,-.92),(-.15,-.12,-.18)):
        tested+=1;p={**b,'pitch':pitch,'yaw':yaw,'roll':0,'tip':Vector((x,y,z))};T=donor.tool_transform(p)
        H={s:T @ donor.G[s] for s in 'lr'};F={s:flex(s,S[s],H[s].translation) for s in 'lr'}
        if any(F[s] is None for s in 'lr') or not 65<F['r']<112 or not 10<F['l']<100:continue
        residual={s:(H[s].translation-(TM @ TM0.inverted() @ H0[s])).length for s in 'lr'}
        if residual['r']<.15:continue
        geometric+=1
        if not all(has_anatomy(s,S[s],H[s]) for s in 'lr'):continue
        anatomical+=1;donor.body(b,legs=True);solver.clearance=donor.clearance_factory()
        solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
        try:
            arms={}
            for s in 'lr':
                cur=W @ pb['upperarm_'+s].matrix;guide=cur @ donor.base_up[s].inverted() @ donor.base_E[s]
                if s=='r':guide+=Vector((0,-.13,-.08))
                E,a=solver.solve(s,H[s],guide);solver.apply(s,H[s],E);arms[s]=a
            c={'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'flex':F,'arm_residual_m':residual,'arms':arms}
            fits.append(c);print('DEEP_PASS',json.dumps(c),flush=True)
            out={'scope':'Read-only endpoint fit only, complete p14 grips/fingers invariant, original anatomical/clearance bounds; no continuity, surface or visual certification. No scene saved.','tested':tested,'geometric':geometric,'anatomical':anatomical,'passes':fits,'failures':failures[:20]}
            (HERE/'deep_endpoint_search.json').write_text(json.dumps(out,indent=2))
            if len(fits)>=3:raise SystemExit(0)
        except SystemExit:raise
        except Exception as e:failures.append({'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'error':str(e)})
        # Arm application changes shoulders only in floating point; reset this body.
        donor.body(b,legs=False)
    if (bodygrid.index((lean,drop,forward,Lpro,Ldep,Rpro,Rdep))+1)%30==0:print('DEEP_PROGRESS',tested,geometric,anatomical,len(failures),flush=True)
print('DEEP_NONE',tested,geometric,anatomical,len(failures),flush=True)
(HERE/'deep_endpoint_search.json').write_text(json.dumps({'scope':'No endpoint pass in enumerated bounded grid, not global infeasibility proof.','tested':tested,'geometric':geometric,'anatomical':anatomical,'passes':fits,'failures':failures[:20]},indent=2))
