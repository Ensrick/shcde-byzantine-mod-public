"""R26 isolated pose search, original bounds and frozen torso; no core edits."""
import bpy, json, math, sys, time, itertools
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent; ACTION=HERE.parent
sys.path.insert(0,str(ACTION)); import build_cycle as d
from arm_solver import wrist_decomp
W,pb,solver=d.W,d.pb,d.solver
S0={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
E0={s:(W@pb['lowerarm_'+s].matrix).translation.copy() for s in 'lr'}
H0={s:(W@pb['hand_'+s].matrix).translation.copy() for s in 'lr'}
SIDE=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0))
FRONT=Vector((math.sin(math.radians(-20)),-math.cos(math.radians(-20)),0))
START=time.monotonic(); counter={'targets':0,'fixed_reachable':0,'right_gated':0,'right_wrist_safe':0,'left_slide_trials':0,'both_wrist_safe':0}
def metrics(S,E,Wr):
 q=E-S
 return {'side_m':q.dot(SIDE),'front_m':q.dot(FRONT),'down_m':-q.z,'source_elbow_drop_m':E0['r'].z-E.z,'source_wrist_drop_m':H0['r'].z-Wr.z}
def candidates(s,S,M,right=False):
 Wr=M.translation
 try:C,rad,u=solver._circle(s,S,Wr)
 except ValueError:return []
 ref=d.base_E[s]-C; v=(ref-u*ref.dot(u)).normalized(); w=u.cross(v).normalized()
 shaft=(M@solver.grip_rel_inv[s]).to_3x3().col[2]
 out=[]
 for phi in range(-180,180,3):
  E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
  if right:
   m=metrics(S,E,Wr)
   if not(abs(m['side_m'])<=.12 and m['front_m']>=.14 and m['down_m']>=.10 and m['source_elbow_drop_m']>=.20 and m['source_wrist_drop_m']>=.10):continue
   counter['right_gated']+=1
  a=wrist_decomp(s,S,E,Wr,M.to_3x3(),solver.axes[s],shaft)
  if not a:continue
  margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial'))
  flex=180-math.degrees((S-E).angle(Wr-E))
  if margin<1 or not solver.bounds[s]['elbow_flexion'][0]<=flex<=solver.bounds[s]['elbow_flexion'][1]:continue
  score=-margin*.004 if not right else (E-(S+FRONT*.17-SIDE*.06-Vector((0,0,.14)))).length-margin*.002
  out.append((score,E,margin,a))
 return sorted(out,key=lambda q:q[0])
def slide_entry(S,L0,v):
 a,b=solver.lengths['l']; reach=math.sqrt(a*a+b*b+2*a*b*math.cos(math.radians(solver.bounds['l']['elbow_flexion'][0])))
 q=L0-S; proj=q.dot(v); discr=proj*proj-(q.length_squared-reach*reach)
 if discr<0:return None
 lo=max(0,-proj-math.sqrt(discr)); hi=-proj+math.sqrt(discr)
 return (lo,hi) if hi>=lo else None
def trial(p,T,S,sl,rs):
 G=d.G['l'].copy(); G.translation-=Vector((0,0,sl))
 H={'l':T@G,'r':T@d.G['r']}
 lc=candidates('l',S['l'],H['l'])
 if not lc:return None
 counter['both_wrist_safe']+=1
 solver.clearance=d.clearance_factory(); solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075}
 chosen={}
 for s,cs in [('r',rs),('l',lc)]:
  for _,E,margin,a in cs:
   c=solver.clearance(s,S[s],E,H[s].translation)
   if all(c[n]>=solver.minimum_clearance[n] for n in c):chosen[s]=E;break
 if len(chosen)!=2:return None
 d.body(p,legs=True); solver.clearance=d.clearance_factory(); solver.guide_weight=100
 arms={}
 for s in 'lr':
  E,a=solver.solve(s,H[s],chosen[s],previous=chosen[s]);solver.apply(s,H[s],E);arms[s]=a
 R=[Vector(arms['r'][n]) for n in ('shoulder','elbow','wrist')]; m=metrics(*R)
 if not(abs(m['side_m'])<=.12 and m['front_m']>=.14 and m['down_m']>=.10 and m['source_elbow_drop_m']>=.20 and m['source_wrist_drop_m']>=.10):return None
 bpy.context.view_layer.update(); d.shovel.matrix_world=T; d.soil.hide_render=True
 contact={}
 for s in 'lr':
  actual=W@pb['hand_'+s].matrix; error=H[s].inverted()@actual
  contact[s]={'position_m':error.translation.length,'rotation_deg':math.degrees(error.to_quaternion().angle)}
 pjson={n:list(q) if isinstance(q,Vector) else q for n,q in p.items()}; pjson['slide_l']=sl
 row={'params':pjson,'arms':arms,'right_workspace':m,'right_humerus_change_source_deg':math.degrees((E0['r']-S0['r']).angle(R[1]-R[0])),
      'complete_contact_errors':contact,'left_slide_up_shaft_m':sl,'remaining_grip_station_spacing_m':d.G['l'].translation.z-d.G['r'].translation.z-sl}
 path=ACTION/'out'/'stationary_arm_push_endpoint.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
 row['diagnostic_scene']='art/hoplite/actions/dig_arm_push_r26/out/'+path.name
 return row
passes=[]; geometric=[]; errors=[]
# Body is exactly source root/spine, only ordinary clavicle poses vary.
bodies=list(itertools.product((30,15,35),(25,15),(0,15,25),(-20,-30,0)))
# Most useful low-yaw, ground-contact placements first; pitch60 saves slide length.
tools=list(itertools.product((60,55,50,65),(0,15,-15,30),(.20,.10,.30),(-.95,-1.05,-.85),(0,10,-10,20,-20)))
for lp,ld,rp,rd in bodies:
 if time.monotonic()-START>55:break
 b={'lean':0,'drop':0,'forward':0,'shift':0,'turn':0,'shoulder_l':lp,'shoulder_r':rp,'shoulder_drop_l':ld,'shoulder_drop_r':rd}
 d.body(b,legs=False); S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
 for pitch,yaw,x,y,roll in tools:
  if time.monotonic()-START>55:break
  counter['targets']+=1;p={**b,'pitch':pitch,'yaw':yaw,'roll':roll,'tip':Vector((x,y,0))};T=d.tool_from_tip(p);H={s:T@d.G[s] for s in 'lr'}
  if all(abs(solver.lengths[s][0]-solver.lengths[s][1])+1e-5<(H[s].translation-S[s]).length<sum(solver.lengths[s])-1e-5 for s in 'lr'):counter['fixed_reachable']+=1
  rs=candidates('r',S['r'],H['r'],True)
  if not rs:continue
  counter['right_wrist_safe']+=1
  interval=slide_entry(S['l'],H['l'].translation,-T.to_3x3().col[2])
  if not interval:continue
  lo,hi=interval
  geometric.append({'params':{n:list(q) if isinstance(q,Vector) else q for n,q in p.items()},'left_geometric_slide_lower_bound_m':lo,'right_candidate':metrics(S['r'],rs[0][1],H['r'].translation)})
  if lo>.40:continue
  for q in range(0,18):
   sl=lo+.003+q*.005
   if sl>min(.42,hi-.002):break
   counter['left_slide_trials']+=1
   try:row=trial(p,T,S,sl,rs)
   except Exception as ex:errors.append(str(ex));row=None
   if row:
    row['left_geometric_slide_lower_bound_m']=lo;passes.append(row);print('STATIONARY_ENDPOINT_PASS',json.dumps(row),flush=True);break
   d.body(b,legs=False)
  if passes:break
 if passes:break
out={'scope':'Isolated pose; exact source root/spine and original arm lengths/bounds. Right complete grasp remains p14; left conditional shaft translation only, orientation/fingers unchanged. Original centerline guards are not mesh or connected-path approval.',
 'counter':counter,'seconds':time.monotonic()-START,'targets':passes,'best_geometric_trials':sorted(geometric,key=lambda r:r['left_geometric_slide_lower_bound_m'])[:6],'errors':errors[:6]}
(HERE/'stationary_arm_push_targets.json').write_text(json.dumps(out,indent=2));print('STATIONARY_SEARCH_DONE',json.dumps(counter),len(passes),time.monotonic()-START,flush=True)
