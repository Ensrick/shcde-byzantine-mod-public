"""Read-only fixed-grasp endpoint search, with explicit rigid shovel roll."""
import bpy,json,math,sys,itertools
from pathlib import Path
from mathutils import Matrix,Vector
REPO=Path(__file__).resolve().parents[5]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'art/hoplite/actions/dig_motion_r21'))
import build_cycle as donor
from arm_solver import wrist_decomp
rig=donor.rig; W=donor.W; pb=donor.pb; solver=donor.solver
def flex(s,S,H):
    a,b=solver.lengths[s];d=(H-S).length
    if not abs(a-b)+1e-6<d<a+b-1e-6:return None
    return math.degrees(math.acos(max(-1,min(1,(d*d-a*a-b*b)/(2*a*b)))))
def has_anatomy(s,S,Mh):
    Wr=Mh.translation;C,rad,u=solver._circle(s,S,Wr)
    reference=donor.base_E[s]-C;v=(reference-u*reference.dot(u)).normalized();w=u.cross(v).normalized()
    axis=(Mh @ solver.grip_rel_inv[s]).to_3x3().col[2]
    for phi in range(-180,180,5):
        E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        row=wrist_decomp(s,S,E,Wr,Mh.to_3x3(),solver.axes[s],axis)
        if row and all(solver.bounds[s][n][0]<=row[n]<=solver.bounds[s][n][1] for n in ('supination','extension','deviation_radial')):return True
    return False
hits=[]; geometric=0;tested=0; first_mode='--all' not in sys.argv
for lean,drop,forward,left_drop,left_protract in itertools.product((12,16,20,22),(.10,.13,.16),(-.02,.02),(10,20),(0,10)):
    body={'lean':lean,'drop':drop,'forward':forward,'shift':0,'turn':0,'shoulder_l':left_protract,'shoulder_r':0,'shoulder_drop_l':left_drop,'shoulder_drop_r':0}
    donor.body(body,legs=False)
    S={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
    for pitch,yaw,roll,tipx,tipy,tipz in itertools.product((55,60,65,70),(-18,0,18),(-15,0,15),(.15,.20,.25),(-.65,-.715,-.78),(.015,-.025)):
        tested+=1;p={**body,'pitch':pitch,'yaw':yaw,'tip':Vector((tipx,tipy,tipz))}
        T=donor.tool_transform(p) @ Matrix.Rotation(math.radians(roll),4,'Z')
        H={s:T @ donor.G[s] for s in 'lr'}; Fs={s:flex(s,S[s],H[s].translation) for s in 'lr'}
        if any(Fs[s] is None for s in 'lr') or not 70<Fs['r']<125 or not 10<Fs['l']<100:continue
        geometric+=1
        if not all(has_anatomy(s,S[s],H[s]) for s in 'lr'):continue
        score=((Fs['r']-105)/25)**2+((pitch-60)/12)**2+(lean/25)**2+(drop/.2)**2+((tipy+.78)/.2)**2+(roll/30)**2
        hits.append({'score':score,'body':body,'pitch':pitch,'yaw':yaw,'roll':roll,'tip':[tipx,tipy,tipz],'flex':Fs})
    if hits and first_mode:
        print('FIRST_ANATOMY_BODY',json.dumps(body),len(hits),flush=True)
        # Find the first real clearance-fit recipe as soon as this body has one.
        for c in sorted(hits,key=lambda r:r['score']):
            donor.body(c['body'],legs=True)
            T=donor.tool_transform({**c['body'],'pitch':c['pitch'],'yaw':c['yaw'],'tip':Vector(c['tip'])}) @ Matrix.Rotation(math.radians(c['roll']),4,'Z')
            solver.clearance=donor.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
            try:
                sol={}
                for s in 'lr':
                    cur=W @ pb['upperarm_'+s].matrix;guide=cur @ donor.base_up[s].inverted() @ donor.base_E[s]
                    if s=='r':guide+=Vector((0,-.07,0))
                    E,row=solver.solve(s,T @ donor.G[s],guide);solver.apply(s,T @ donor.G[s],E);sol[s]=row
                c['solution']=sol
                print('FIRST_PASS',json.dumps(c),flush=True)
                (HERE/'soft_body_first_pass.json').write_text(json.dumps({'tested':tested,'geometric':geometric,'first_pass':c,'scope':'Endpoint only, fixed hand_rel and existing anatomical/clearance bounds, no continuity/render certification.'},indent=2))
                raise SystemExit(0)
            except SystemExit:raise
            except Exception as e:c['error']=str(e)
        hits=[]
if not first_mode:
    print('ALL_GEOMETRY',tested,geometric,len(hits),flush=True)
    passes=[];failures=[]
    for c in sorted(hits,key=lambda r:r['score']):
        donor.body(c['body'],legs=True)
        T=donor.tool_transform({**c['body'],'pitch':c['pitch'],'yaw':c['yaw'],'tip':Vector(c['tip'])}) @ Matrix.Rotation(math.radians(c['roll']),4,'Z')
        solver.clearance=donor.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
        try:
            sol={}
            for s in 'lr':
                cur=W @ pb['upperarm_'+s].matrix;guide=cur @ donor.base_up[s].inverted() @ donor.base_E[s]
                if s=='r':guide+=Vector((0,-.10,-.06))
                E,row=solver.solve(s,T @ donor.G[s],guide);solver.apply(s,T @ donor.G[s],E);sol[s]=row
            c['solution']=sol
            c['right_elbow_height_relative_shoulder_m']=sol['r']['elbow'][2]-sol['r']['shoulder'][2]
            passes.append(c); print('ALL_PASS',json.dumps(c),flush=True)
        except Exception as e:c['error']=str(e);failures.append(c)
        if len(passes)>=15:break
    (HERE/'soft_body_all_passes.json').write_text(json.dumps({'tested':tested,'geometric':geometric,'anatomical':len(hits),'passes':passes,'failures':failures,'all_anatomical_candidates':hits,'scope':'Endpoint only, fixed hand_rel and existing anatomical/clearance bounds; no continuity/render certification.'},indent=2))
else:
    print('NONE',tested,geometric,flush=True)
    (HERE/'soft_body_no_pass.json').write_text(json.dumps({'tested':tested,'geometric':geometric,'scope':'No solution in enumerated targets; not global infeasibility proof.'},indent=2))
