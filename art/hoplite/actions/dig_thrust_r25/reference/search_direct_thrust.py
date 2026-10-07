"""Narrow read-only R25 endpoint search targeting actual right elbow-down drive.

Only new R25 reference receipts and disposable out/ diagnostic scenes are saved.
The complete p14 hand/tool matrices, fingers, lengths and old arm bounds are fixed.
"""
import bpy,json,math,sys,itertools,time
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent
sys.path.insert(0,str(ACTION))
import build_cycle as d
from arm_solver import wrist_decomp
W,pb,solver=d.W,d.pb,d.solver
S0={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
E0={s:(W @ pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
H0={s:(W @ pb['hand_'+s].matrix).translation.copy() for s in 'lr'}
TM0=W @ pb['spine_02'].matrix
base={'lean':20,'drop':.08,'forward':-.02,'shift':0,'turn':0,'shoulder_l':30,'shoulder_r':0,'shoulder_drop_l':60,'shoulder_drop_r':0}
def flex(s,S,H):
    a,b=solver.lengths[s];r=(H-S).length
    if not abs(a-b)+1e-5<r<a+b-1e-5:return None
    return math.degrees(math.acos(max(-1,min(1,(r*r-a*a-b*b)/(2*a*b)))))
def point_candidates(s,S,M,chest):
    Wr=M.translation;C,rad,u=solver._circle(s,S,Wr);ref=d.base_E[s]-C
    v=(ref-u*ref.dot(u)).normalized();w=u.cross(v).normalized();axis=(M @ solver.grip_rel_inv[s]).to_3x3().col[2]
    ans=[]
    for phi in range(-180,180,3):
        E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        if s=='r' and not (E.z<E0[s].z-.25 and E.z<S.z-.07 and E.y<min(S.y-.10,chest.y-.06) and Wr.z<H0[s].z-.20):continue
        a=wrist_decomp(s,S,E,Wr,M.to_3x3(),solver.axes[s],axis)
        if not a:continue
        margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial'))
        if margin<.1:continue
        guide=S+Vector((-.06,-.18,-.15)) if s=='r' else d.base_E[s]
        score=(E-guide).length-.005*min(margin,10)
        ans.append((score,E,margin,a))
    return sorted(ans,key=lambda a:a[0])
start=time.monotonic();tested=0;reach_count=0;wrists_count=0;passes=[];fails=[]
body_choices=[(16,50,70,20,-35),(22,50,65,25,-25),(20,50,65,25,-35),(22,40,60,20,-25)]+list(itertools.product((12,16,20,22),(40,50),(60,70),(20,),(-25,-35)))
tools=[(*p,roll) for p in [(65,45,.25,-.80,-.12),(70,45,.25,-.75,-.12),(65,40,.25,-.70,-.12),
                         (60,45,.25,-.70,-.12),(55,45,.25,-.65,-.12),(70,40,.20,-.70,-.12),
                         (65,55,.25,-.75,-.12),(70,55,.25,-.75,-.12),(65,45,.25,-.75,-.08),
                         (60,45,.25,-.70,-.08),(55,45,.25,-.65,-.08),(70,40,.25,-.70,-.08)] for roll in (10,20,30,-10,-20,-30)]
clearance_failures=[]
for lean,Lpro,Ldep,Rpro,Rdep in body_choices:
    if time.monotonic()-start>55:break
    b={**base,'lean':lean,'shoulder_l':Lpro,'shoulder_drop_l':Ldep,'shoulder_r':Rpro,'shoulder_drop_r':Rdep};d.body(b,legs=False)
    S={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};chest=(W @ pb['spine_02'].matrix).translation
    for pitch,yaw,x,y,z,roll in tools:
        tested+=1;p={**b,'pitch':pitch,'yaw':yaw,'roll':roll,'tip':Vector((x,y,z))};T=d.tool_transform(p);H={s:T @ d.G[s] for s in 'lr'}
        F={s:flex(s,S[s],H[s].translation) for s in 'lr'}
        if any(F[s] is None for s in 'lr'):continue
        reach_count+=1;cs={s:point_candidates(s,S[s],H[s],chest) for s in 'lr'}
        if any(not cs[s] for s in 'lr'):
            fails.append({'body':[lean,Lpro,Ldep,Rpro],'tool':[pitch,yaw,x,y,z,roll],'reason':'no wrist/elbow-position circle point','circle_pass_counts':{s:len(cs[s]) for s in 'lr'}});continue
        wrists_count+=1;d.body(b,legs=True);solver.clearance=d.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
        chosen={}
        for s in 'lr':
            for _,E,margin,a in cs[s]:
                c=solver.clearance(s,S[s],E,H[s].translation)
                if all(c[n]>=solver.minimum_clearance[n] for n in c):chosen[s]=E;break
        if len(chosen)!=2:
            best={}
            for s in 'lr':
                choices=[]
                for _,E,margin,a in cs[s]:
                    c=solver.clearance(s,S[s],E,H[s].translation);choices.append((min(c[n]-solver.minimum_clearance[n] for n in c),E,c))
                q=max(choices,key=lambda q:q[0]);best[s]={'clearance_margin_m':q[0],'E':list(q[1]),'clearance':q[2]}
            clearance_failures.append({'params':{k:list(val) if isinstance(val,Vector) else val for k,val in p.items()},'best':best});continue
        try:
            arms={}
            for s in 'lr':
                E,a=solver.solve(s,H[s],chosen[s],previous=chosen[s]);solver.apply(s,H[s],E);arms[s]=a
            E=Vector(arms['r']['elbow']);R_S=Vector(arms['r']['shoulder']);R_W=Vector(arms['r']['wrist'])
            if not (E.z<E0['r'].z-.25 and E.z<R_S.z-.07 and E.y<min(R_S.y-.10,chest.y-.06) and R_W.z<H0['r'].z-.20):continue
            TM=W @ pb['spine_02'].matrix;d.shovel.matrix_world=T;d.soil.hide_render=True;d.look_at(p,T);bpy.context.view_layer.update()
            row={'params':{k:list(val) if isinstance(val,Vector) else val for k,val in p.items()},'flex':F,
                 'right_elbow_drop_from_source_m':E0['r'].z-E.z,'right_elbow_relative_shoulder_m':list(E-R_S),'right_wrist_relative_shoulder_m':list(R_W-R_S),
                 'right_elbow_relative_chest_m':list(E-chest),'right_forearm_wrist_minus_elbow_z_m':R_W.z-E.z,
                 'humerus_direction_change_source_deg':math.degrees((E0['r']-S0['r']).angle(E-R_S)),
                 'arm_residual_m':{s:(H[s].translation-(TM @ TM0.inverted() @ H0[s])).length for s in 'lr'},'arms':arms}
            path=ACTION/'out'/('endpoint_'+str(len(passes)+1)+'.blend');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
            row['diagnostic_scene']='art/hoplite/actions/dig_thrust_r25/out/'+path.name;passes.append(row)
            print('DIRECT_THRUST_PASS',json.dumps(row),flush=True)
            if len(passes)>=2:break
        except Exception as ex:fails.append({'body':[lean,Lpro,Ldep,Rpro],'tool':[pitch,yaw,x,y,z,roll],'reason':str(ex)})
        d.body(b,legs=False)
    if len(passes)>=2:break
out={'scope':'Isolated static endpoint feasibility only. Exact complete approved p14 grasps, fingers, old arm bounds and lengths fixed. Body hipdrop8cm; right elbow position explicitly gated. No connected-branch or evaluated-mesh/appearance approval. No historical sources saved.',
     'source_right_S':list(S0['r']),'source_right_E':list(E0['r']),'source_right_W':list(H0['r']),'tested':tested,'reachable':reach_count,'wrist_and_elbow_position_passes':wrists_count,'seconds':time.monotonic()-start,'targets':passes,'failures':fails[:25],'clearance_failures':clearance_failures[:15]}
(HERE/'direct_thrust_targets.json').write_text(json.dumps(out,indent=2));print('DIRECT_THRUST_DONE',len(passes),tested,time.monotonic()-start,flush=True)
