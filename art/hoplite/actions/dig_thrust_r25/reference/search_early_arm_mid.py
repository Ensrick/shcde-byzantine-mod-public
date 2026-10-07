"""Read-only earlier elbow-down R25 intermediate under small torso/hip motion."""
import bpy,json,math,sys,itertools,time
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent
sys.path.insert(0,str(ACTION));import build_cycle as d
from arm_solver import wrist_decomp
W,pb,solver=d.W,d.pb,d.solver
S0={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
E0={s:(W @ pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
H0={s:(W @ pb['hand_'+s].matrix).translation.copy() for s in 'lr'}
TM0=W @ pb['spine_02'].matrix
def circle_candidates(s,S,M,chest):
    Wr=M.translation;C,rad,u=solver._circle(s,S,Wr);ref=d.base_E[s]-C;v=(ref-u*ref.dot(u)).normalized();w=u.cross(v).normalized();axis=(M @ solver.grip_rel_inv[s]).to_3x3().col[2]
    candidates=[]
    for phi in range(-180,180,3):
        E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
        if s=='r' and not(E.z<S.z-.03 and E.y<S.y-.05 and E.y<chest.y-.03 and Wr.z<H0[s].z-.04):continue
        a=wrist_decomp(s,S,E,Wr,M.to_3x3(),solver.axes[s],axis)
        if not a:continue
        margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial'))
        if margin<1:continue
        guide=S+Vector((-.12,-.14,-.07)) if s=='r' else d.base_E[s]
        candidates.append(((E-guide).length-.004*min(margin,12),E,margin))
    return sorted(candidates,key=lambda x:x[0])
body_choices=[(12,.04,30,30,0,-35),(12,.04,30,30,20,-35),(12,.04,30,20,0,-20),(15,.04,35,30,0,-35),
              (10,.03,30,30,20,-30),(12,.03,30,25,15,-30),(15,.03,35,30,20,-35),(10,.04,30,20,0,-35)]
tools=[(*p,roll) for p in [(55,30,.20,-.72,.15),(55,35,.25,-.72,.15),(60,30,.20,-.72,.12),
                         (50,30,.20,-.70,.20),(55,45,.30,-.68,.12),(60,40,.30,-.68,.10),
                         (55,30,.25,-.75,.12),(60,35,.25,-.70,.15)] for roll in (0,10,-10)]
passes=[];failures=[];tested=0;reachable=0;wrist_points=0;started=time.monotonic()
for lean,drop,Lpro,Ldep,Rpro,Rdep in body_choices:
    if time.monotonic()-started>50:break
    b={'lean':lean,'drop':drop,'forward':-.02,'shift':0,'turn':0,'shoulder_l':Lpro,'shoulder_r':Rpro,'shoulder_drop_l':Ldep,'shoulder_drop_r':Rdep}
    d.body(b,legs=False);S={s:(W @ pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'};chest=(W @ pb['spine_02'].matrix).translation
    for pitch,yaw,x,y,z,roll in tools:
        tested+=1;p={**b,'pitch':pitch,'yaw':yaw,'roll':roll,'tip':Vector((x,y,z))};T=d.tool_transform(p);H={s:T @ d.G[s] for s in 'lr'}
        if any(not abs(solver.lengths[s][0]-solver.lengths[s][1])+1e-5<(H[s].translation-S[s]).length<sum(solver.lengths[s])-1e-5 for s in 'lr'):continue
        reachable+=1;cs={s:circle_candidates(s,S[s],H[s],chest) for s in 'lr'}
        if any(not cs[s] for s in 'lr'):continue
        wrist_points+=1;d.body(b,legs=True);solver.clearance=d.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
        chosen={}
        for s in 'lr':
            for _,E,margin in cs[s]:
                c=solver.clearance(s,S[s],E,H[s].translation)
                if all(c[n]>=solver.minimum_clearance[n] for n in c):chosen[s]=E;break
        if len(chosen)!=2:continue
        try:
            arms={}
            for s in 'lr':
                E,a=solver.solve(s,H[s],chosen[s],previous=chosen[s]);solver.apply(s,H[s],E);arms[s]=a
            rs,re,rw=[Vector(arms['r'][n]) for n in ('shoulder','elbow','wrist')]
            if not(re.z<rs.z-.03 and re.y<rs.y-.05 and re.y<chest.y-.03):continue
            TM=W @ pb['spine_02'].matrix;d.shovel.matrix_world=T;d.soil.hide_render=True;d.look_at(p,T);bpy.context.view_layer.update()
            row={'params':{n:list(q) if isinstance(q,Vector) else q for n,q in p.items()},'arms':arms,
                 'right_elbow_relative_S_m':list(re-rs),'right_elbow_relative_chest_m':list(re-chest),
                 'right_elbow_drop_source_m':E0['r'].z-re.z,'right_wrist_drop_source_m':H0['r'].z-rw.z,
                 'right_humerus_direction_change_source_deg':math.degrees((E0['r']-S0['r']).angle(re-rs)),
                 'R_arm_residual_m':(rw-(TM @ TM0.inverted() @ H0['r'])).length}
            path=ACTION/'out'/('early_mid_'+str(len(passes)+1)+'.blend');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
            row['diagnostic_scene']='art/hoplite/actions/dig_thrust_r25/out/'+path.name;passes.append(row);print('EARLY_MID_PASS',json.dumps(row),flush=True)
            if len(passes)>=2:break
        except Exception as ex:failures.append(str(ex))
        d.body(b,legs=False)
    if len(passes)>=2:break
out={'scope':'Static intermediate only, source complete p14 grasps/fingers/lengths and original wrist/elbow bounds. Right elbow below own shoulder and forward of shoulder/chest while torso lean<=15 and hipdrop<=4cm. Centreline clearance is not a mesh/visual or connected-motion approval.',
     'tested':tested,'reachable':reachable,'wrist_points':wrist_points,'seconds':time.monotonic()-started,'targets':passes,'failures':failures[:10]}
(HERE/'early_mid_targets.json').write_text(json.dumps(out,indent=2));print('EARLY_MID_DONE',len(passes),tested,time.monotonic()-started,flush=True)
