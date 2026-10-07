"""Small bounded read-only R24 low-hip arm-shove endpoint search."""
import bpy,json,math,sys,itertools,time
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
    Wr=Mh.translation;C,rad,u=solver._circle(s,S,Wr);ref=donor.base_E[s]-C
    v=(ref-u*ref.dot(u)).normalized();w=u.cross(v).normalized();axis=(Mh @ solver.grip_rel_inv[s]).to_3x3().col[2]
    for phi in range(-180,180,5):
        E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        d=wrist_decomp(s,S,E,Wr,Mh.to_3x3(),solver.axes[s],axis)
        if d and all(solver.bounds[s][n][0]<=d[n]<=solver.bounds[s][n][1] for n in ('supination','extension','deviation_radial')):return True
    return False
started=time.monotonic();tested=0;geometric=0;anatomical=0;passes=[];failures=[];min_geometry=None
for lean,drop,Lpro,Ldep,Rpro,Rdep in itertools.product((12,6),(.08,.04),(35,20,50),(45,30,60),(0,20,-20),(0,15,30)):
    if time.monotonic()-started>100:break
    b={'lean':lean,'drop':drop,'forward':-.02,'shift':0,'turn':0,'shoulder_l':Lpro,'shoulder_r':Rpro,'shoulder_drop_l':Ldep,'shoulder_drop_r':Rdep}
    donor.body(b,legs=False);S={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};TM=W @ pb['spine_02'].matrix
    for pitch,yaw,x,y,z in itertools.product((65,70,75,60),(15,30,0,-15),(.25,.15,.35),(-.90,-.78,-1.02),(.02,-.03,.08)):
        tested+=1;p={**b,'pitch':pitch,'yaw':yaw,'roll':0,'tip':Vector((x,y,z))};T=donor.tool_transform(p)
        H={s:T @ donor.G[s] for s in 'lr'};F={s:flex(s,S[s],H[s].translation) for s in 'lr'}
        if any(F[s] is None for s in 'lr') or not 25<F['r']<85 or not 10<F['l']<115:continue
        residual={s:(H[s].translation-(TM @ TM0.inverted() @ H0[s])).length for s in 'lr'}
        if residual['r']<.23:continue
        geometric+=1
        if not all(has_anatomy(s,S[s],H[s]) for s in 'lr'):continue
        anatomical+=1;donor.body(b,legs=True);solver.clearance=donor.clearance_factory()
        solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
        try:
            arms={}
            for s in 'lr':
                cur=W @ pb['upperarm_'+s].matrix;guide=cur @ donor.base_up[s].inverted() @ donor.base_E[s]
                if s=='r':guide+=Vector((0,-.18,-.08))
                E,a=solver.solve(s,H[s],guide);solver.apply(s,H[s],E);arms[s]=a
            c={'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'flex':F,'arm_residual_m':residual,
               'world_wrist_displacement_m':{s:list(H[s].translation-H0[s]) for s in 'lr'},'arms':arms}
            passes.append(c);print('SHOVE_PASS',json.dumps(c),flush=True)
            (HERE/'arm_shove_endpoints.json').write_text(json.dumps({'scope':'Endpoint only, low-hip bounded arm-first search; exact p14 contacts and old wrist/elbow bounds; no scene saved, continuity/appearance unverified.','tested':tested,'geometric':geometric,'anatomical':anatomical,'passes':passes,'failures':failures[:10]},indent=2))
            if len(passes)>=2:raise SystemExit(0)
        except SystemExit:raise
        except Exception as e:failures.append({'params':{k:list(v) if isinstance(v,Vector) else v for k,v in p.items()},'error':str(e)})
        donor.body(b,legs=False)
    if tested%12960==0:print('SHOVE_PROGRESS',tested,geometric,anatomical,len(failures),flush=True)
print('SHOVE_DONE',tested,geometric,anatomical,len(passes),flush=True)
(HERE/'arm_shove_endpoints.json').write_text(json.dumps({'scope':'Bounded endpoint search, no global infeasibility claim.','tested':tested,'geometric':geometric,'anatomical':anatomical,'passes':passes,'failures':failures[:10]},indent=2))
