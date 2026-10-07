"""Read-only R24 buried shove and fixed lower-contact lever endpoints."""
import bpy,json,math,sys,itertools,time
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import build_cycle as d
from arm_solver import wrist_decomp
W,pb,solver=d.W,d.pb,d.solver
TM0=W @ pb['spine_02'].matrix
H0={s:(W @ pb['hand_'+s].matrix).translation.copy() for s in 'lr'}
base={'lean':12,'drop':.08,'forward':-.02,'shift':0,'turn':0,'shoulder_l':35,'shoulder_r':0,'shoulder_drop_l':45,'shoulder_drop_r':0}
def flex(s,S,H):
    a,b=solver.lengths[s];r=(H-S).length
    if not abs(a-b)+1e-5<r<a+b-1e-5:return None
    return math.degrees(math.acos(max(-1,min(1,(r*r-a*a-b*b)/(2*a*b)))))
def anatomy(s,S,M):
    Wr=M.translation;C,rad,u=solver._circle(s,S,Wr);ref=d.base_E[s]-C
    v=(ref-u*ref.dot(u)).normalized();w=u.cross(v).normalized();axis=(M @ solver.grip_rel_inv[s]).to_3x3().col[2]
    for phi in range(-180,180,5):
        E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        r=wrist_decomp(s,S,E,Wr,M.to_3x3(),solver.axes[s],axis)
        if r and all(solver.bounds[s][n][0]<=r[n]<=solver.bounds[s][n][1] for n in ('supination','extension','deviation_radial')):return True
    return False
def fit(b,T,stage):
    d.body(b,legs=False);S={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
    H={s:T @ d.G[s] for s in 'lr'};F={s:flex(s,S[s],H[s].translation) for s in 'lr'}
    if any(F[s] is None for s in 'lr'):return None
    if not all(anatomy(s,S[s],H[s]) for s in 'lr'):return None
    d.body(b,legs=True);solver.clearance=d.clearance_factory()
    solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
    try:
        arms={}
        for s in 'lr':
            cur=W @ pb['upperarm_'+s].matrix;guide=cur @ d.base_up[s].inverted() @ d.base_E[s]
            if s=='r':guide+=Vector((0,-.18,-.08))
            E,a=solver.solve(s,H[s],guide);solver.apply(s,H[s],E);arms[s]=a
        TM=W @ pb['spine_02'].matrix
        return {'stage':stage,'body':b,'tip':list(T @ Vector((0,0,1.3))),'matrix':[list(r) for r in T],
                'flex':F,'wrist':{s:list(H[s].translation) for s in 'lr'},'arms':arms,
                'arm_residual_m':{s:(H[s].translation-(TM @ TM0.inverted() @ H0[s])).length for s in 'lr'}}
    except Exception:return None
start=time.monotonic();rows=[];tested=0;shove=None;shoveT=None
for pitch,yaw,x,y,Lpro,Ldep,Rpro in itertools.product((70,65,68,72),(30,25,35,40),(.25,.20,.30),(-.78,-.81,-.85,-.75,-.72),(35,40,30),(45,50,40),(0,-15,15)):
    if time.monotonic()-start>45:break
    b={**base,'shoulder_l':Lpro,'shoulder_drop_l':Ldep,'shoulder_r':Rpro};T=d.tool_transform({'pitch':pitch,'yaw':yaw,'roll':0,'tip':Vector((x,y,-.04))})
    tested+=1;r=fit(b,T,'buried_shove')
    if r and 25<r['flex']['r']<85:
        r['orientation']={'pitch':pitch,'yaw':yaw,'roll':0};rows.append(r);shove=r;shoveT=T;print('BURIED_PASS',json.dumps(r),flush=True);break
if shove:
    L=Vector(shove['wrist']['l']);R=Vector(shove['wrist']['r']);tip=Vector(shove['tip']);b=shove['body']
    for pitch,carryZ,carryY,Rpro in itertools.product((40,45,50,35),(0,.03,.06,.08),(0,.03,.06),(b['shoulder_r'],15,30,-15)):
        T=d.tool_transform({'pitch':pitch,'yaw':shove['orientation']['yaw'],'roll':0,'tip':Vector((0,0,0))})
        pivot=L+Vector((0,carryY,carryZ));T.translation=pivot-T.to_3x3() @ d.G['l'].translation
        bb={**b,'shoulder_r':Rpro};r=fit(bb,T,'lever')
        if r:
            r['orientation']={'pitch':pitch,'yaw':shove['orientation']['yaw'],'roll':0};r['lower_wrist_carry_m']=list(pivot-L)
            r['right_wrist_delta_from_shove_m']=list(Vector(r['wrist']['r'])-R);r['tip_delta_from_shove_m']=list(Vector(r['tip'])-tip)
            rows.append(r);print('LEVER_PASS',json.dumps(r),flush=True)
            break
    if len(rows)>1:
        lever=rows[-1];LL=Vector(lever['wrist']['l'])
        for turn,yaw,pitch,carryX,carryY,carryZ in itertools.product((15,25,-15),(60,75,90,45), (40,45,35),(.04,.10,0),(.02,.06,0),(.03,.06,0)):
            if time.monotonic()-start>90:break
            T=d.tool_transform({'pitch':pitch,'yaw':yaw,'roll':0,'tip':Vector((0,0,0))});pivot=LL+Vector((carryX,carryY,carryZ));T.translation=pivot-T.to_3x3() @ d.G['l'].translation
            bb={**lever['body'],'turn':turn};r=fit(bb,T,'side_deposit')
            if r:
                r['orientation']={'pitch':pitch,'yaw':yaw,'roll':0};r['lower_wrist_delta_from_lever_m']=list(pivot-LL)
                rows.append(r);print('SIDE_PASS',json.dumps(r),flush=True);break
(HERE/'lever_targets.json').write_text(json.dumps({'scope':'Isolated endpoint solver feasibility only. Exact complete source hand/tool matrices and fingers unchanged; no scene saved. Centerline torso/shield checks are not evaluated mesh or visual approval.','tested_shove':tested,'seconds':time.monotonic()-start,'targets':rows},indent=2))
print('TARGETS_DONE',len(rows),time.monotonic()-start,flush=True)
