"""Bounded single-pose R28 lockout diagnostic; never edits the source or helpers."""
import bpy,json,math,sys,time,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=HERE.parents[4]
sys.path.insert(0,str(ACTION.parent/'dig_arm_push_r26'))
import build_cycle as d
import validate_cycle as checks
from arm_solver import wrist_decomp
W,pb,solver=d.W,d.pb,d.solver
SOURCE={s:{n:(W@pb[n+'_'+s].matrix).translation.copy() for n in ('upperarm','lowerarm','hand')} for s in 'lr'}
SIDE=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0));FRONT=Vector((math.sin(math.radians(-20)),-math.cos(math.radians(-20)),0));DOWN=Vector((0,0,-1))
START=time.monotonic();counts={};best=[];passrow=None
def vec(v):return [float(x) for x in v]
def reject(n):counts[n]=counts.get(n,0)+1
def angles(s,S,E,H,T):
 a=wrist_decomp(s,S,E,H.translation,H.to_3x3(),solver.axes[s],T.to_3x3().col[2])
 if a is None:return None,-999
 margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial'))
 a['elbow_flexion']=180-math.degrees((S-E).angle(H.translation-E));return a,margin
def circle_candidates(s,S,H,T):
 try:C,r,u=solver._circle(s,S,H.translation)
 except ValueError:return []
 grav=DOWN-u*DOWN.dot(u)
 if grav.length<1e-8:return []
 grav.normalize();w=u.cross(grav).normalized();out=[]
 for deg in range(-180,180,2):
  E=C+r*(grav*math.cos(math.radians(deg))+w*math.sin(math.radians(deg)))
  downpole=(E-C).dot(grav);q=E-S
  if s=='r' and (downpole<.004 or q.dot(FRONT)<.08 or -q.z<.08 or not(-.23<=q.dot(SIDE)<=-.09)):continue
  a,margin=angles(s,S,E,H,T)
  if margin<.15 or not solver.bounds[s]['elbow_flexion'][0]<=a['elbow_flexion']<=solver.bounds[s]['elbow_flexion'][1]:continue
  out.append((-(downpole+margin*.001) if s=='r' else (E-d.base_E[s]).length-margin*.002,E,a,margin,downpole))
 return sorted(out,key=lambda x:x[0])
def slide_interval(S,L,v):
 a,b=solver.lengths['l'];reach=math.sqrt(a*a+b*b+2*a*b*math.cos(math.radians(3)));q=L-S;pr=q.dot(v);disc=pr*pr-(q.length_squared-reach*reach)
 if disc<0:return None
 lo=max(0,-pr-math.sqrt(disc));hi=-pr+math.sqrt(disc)
 return (lo,hi) if hi>lo else None
def skin_ids(s,arm,other):
 o=bpy.data.objects['Male_Peasant_Arms'];eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
 try:
  me.calc_loop_triangles();S=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;axis=(E-S).normalized();length=(E-S).length;world=[eo.matrix_world@v.co for v in me.vertices];groups={g.name:g.index for g in o.vertex_groups};ids={groups[n] for n in ('upperarm_'+s,'lowerarm_'+s,'hand_'+s)};lower={groups[n] for n in ('lowerarm_'+s,'hand_'+s)};keep=set()
  for v,co in zip(me.vertices,world):
   a=sum(g.weight for g in v.groups if g.group in ids);lo=sum(g.weight for g in v.groups if g.group in lower)
   if a>.8 and (lo>.35 or (co-S).dot(axis)>length*.65):keep.add(v.index)
  meta=[q.index for q in me.loop_triangles if all(i in keep for i in q.vertices)]
 finally:eo.to_mesh_clear()
 out=set();pairs=0
 for ia,ib in arm['tree'].overlap(other['tree']):
  if checks.triangle_pair_kind([arm['verts'][i] for i in arm['faces'][ia]],[other['verts'][i] for i in other['faces'][ib]])=='crossing':out.add(meta[ia]);pairs+=1
 return {'crossing_pairs':pairs,'loop_triangle_ids':sorted(out),'new_skin_ids':sorted(out-({8,202,203} if s=='l' else set()))}
def attempt(b,p,T,H,S,lo,hi,rs):
 global passrow,best
 for slide in sorted(set([max(.28,lo+.003),lo+.006,.32,.35,.38,.40,.42])):
  if time.monotonic()-START>58:return False
  if slide<lo+.0003 or slide>min(.42,hi-.001):continue
  Gl=d.G['l'].copy();Gl.translation.z-=slide;H['l']=T@Gl;ls=circle_candidates('l',S['l'],H['l'],T)
  if not ls:reject('left_wrist');continue
  d.body(b,legs=False);solver.clearance=d.clearance_factory()
  ls=[c for c in ls if all(solver.clearance('l',S['l'],c[1],H['l'].translation)[n]>=v for n,v in [('torso',.02),('shield',.05)])]
  rsafe=[c for c in rs if all(solver.clearance('r',S['r'],c[1],H['r'].translation)[n]>=v for n,v in [('torso',.02),('shield',.05)])]
  if not ls or not rsafe:reject('point_clearance');continue
  for rc in rsafe[:2]:
   for lc in ls[:1]:
    if time.monotonic()-START>58:return False
    d.body(b,legs=True);solver.previous_applied_twist={};chosen={'l':lc,'r':rc};arms={}
    try:
     for s in 'lr':
      solver.apply(s,H[s],chosen[s][1]);Sa=(W@pb['upperarm_'+s].matrix).translation;Ea=(W@pb['lowerarm_'+s].matrix).translation;Ha=W@pb['hand_'+s].matrix;a,margin=angles(s,Sa,Ea,Ha,T);C,rad,u=solver._circle(s,Sa,Ha.translation);g=(DOWN-u*DOWN.dot(u)).normalized();a.update({'shoulder':vec(Sa),'elbow':vec(Ea),'wrist':vec(Ha.translation),'wrist_margin_deg':margin,'elbow_gravity_projection_m':(Ea-C).dot(g),'elbow_circle_radius_m':rad});arms[s]=a
    except ValueError:reject('apply');continue
    d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.view_layer.update();torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig);skin={};mesh={}
    for s in 'lr':
     arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True);sk=checks.evaluated_triangles(['Male_Peasant_Arms'],d.rig,s,distal=True);mesh[s]={n:checks.overlap_report(arm,o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',shield)]};skin[s]={n:skin_ids(s,sk,o) for n,o in [('cuirass',torso),('shield',shield)]}
    row={'params':{**b,**{n:vec(v) if isinstance(v,Vector) else v for n,v in p.items()},'slide_l':slide},'arms':arms,'geometric_min_left_slide_m':lo,'skin_crossings':skin,'scoped_mesh_pairs':mesh,'full_contact_errors':{s:checks.matrix_error(W@pb['hand_'+s].matrix,H[s]) for s in 'lr'},'original_bounds':solver.bounds}
    E=Vector(arms['r']['elbow']);Sa=Vector(arms['r']['shoulder']);q=E-Sa;row['right_workspace']={'front_m':q.dot(FRONT),'below_shoulder_m':-q.z,'side_m':q.dot(SIDE),'source_elbow_drop_m':SOURCE['r']['lowerarm'].z-E.z,'source_wrist_drop_m':SOURCE['r']['hand'].z-Vector(arms['r']['wrist']).z}
    if any(skin[s][n]['new_skin_ids'] for s in 'lr' for n in ('cuirass','shield')):
     reject('new_skin');best.append(row);best.sort(key=lambda r:sum(r['skin_crossings'][s][n]['crossing_pairs'] for s in 'lr' for n in ('cuirass','shield')));best=best[:6];continue
    pose={n:pb[n].matrix_basis.copy() for n in d.BASE}
    for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
    for n,M in pose.items():pb[n].matrix_basis=M
    bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;d.shovel.matrix_world=T;bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;path=ACTION/'out/probe_lockout.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);row.update({'scene':path.relative_to(REPO).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'basis':{n:[list(r) for r in pb[n].matrix_basis] for n in d.BASE},'shovel_world':[list(r) for r in T],'shield_world':[list(r) for r in d.shield.matrix_world]});passrow=row;(ACTION/'out/probe_lockout.json').write_text(json.dumps(row,indent=2));print('R28_LOCKOUT_PASS',json.dumps({n:row[n] for n in ('params','arms','right_workspace','full_contact_errors','skin_crossings')}),flush=True);return True
 return False
# The initial exact-span seed was preserved in probe_lockout_seed_results.json.
seed_b={'lean':10,'drop':.06,'forward':-.02,'shift':0,'turn':0,'shoulder_l':30,'shoulder_drop_l':25,'shoulder_r':-15,'shoulder_drop_r':-15}
d.body(seed_b,legs=False);seed_S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
for roll,x,y in []:
 p={'pitch':45,'yaw':15,'roll':roll,'tip':Vector((x,y,0))};T=d.tool_from_tip(p);H={'r':T@d.G['r'],'l':T@d.G['l']};iv=slide_interval(seed_S['l'],H['l'].translation,-T.to_3x3().col[2]);rs=circle_candidates('r',seed_S['r'],H['r'],T)
 if rs and iv and attempt(seed_b,p,T,H,seed_S,*iv,rs):break
 reject('seed_right_wrist_or_left_ray' if not rs or not iv else 'seed_native_rejection')
# Place the fixed RH wrist on a native near-lockout sphere, then derive tip XY.
for lean,drop in [(10,.05),(10,.06),(12,.06),(5,.025),(0,0)]:
 if passrow:break
 for rp,rd in [(15,0),(15,-15),(0,0),(0,-15),(-15,0),(-15,-15),(15,15),(0,15)]:
  b={'lean':lean,'drop':drop,'forward':0,'shift':0,'turn':0,'shoulder_l':30,'shoulder_drop_l':25,'shoulder_r':rp,'shoulder_drop_r':rd};d.body(b,legs=False);S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
  for pitch,yaw,roll,z in [(p,y,r,z) for p in (45,40,35) for y in (-15,0,15) for r in (0,10,-10,20,-20,30,-30) for z in (0,-.02,-.04)]:
   if time.monotonic()-START>60:break
   p={'pitch':pitch,'yaw':yaw,'roll':roll,'tip':Vector((0,0,z))};T0=d.tool_from_tip(p);offset=(T0@d.G['r']).translation;vertical=offset.z-S['r'].z
   for flex in (20,12,25):
    la,lb=solver.lengths['r'];span=math.sqrt(la*la+lb*lb+2*la*lb*math.cos(math.radians(flex)));r2=span*span-vertical*vertical
    if r2<=0:continue
    radius=math.sqrt(r2)
    for az in range(-65,16,10):
     Wr=S['r']+Vector((math.sin(math.radians(az))*radius,-math.cos(math.radians(az))*radius,vertical));tip=Vector((Wr.x-offset.x,Wr.y-offset.y,z))
     if not(-.05<=tip.x<=.60 and -1.4<=tip.y<=-.70):continue
     reject('geometric_targets');p['tip']=tip;T=d.tool_from_tip(p);H={'r':T@d.G['r'],'l':T@d.G['l']};interval=slide_interval(S['l'],H['l'].translation,-T.to_3x3().col[2])
     if not interval or interval[0]>.42:reject('left_reach');continue
     rs=circle_candidates('r',S['r'],H['r'],T)
     if not rs:reject('right_down_pole_wrist');continue
     if attempt(b,p,T,H,S,*interval,rs):break
     if time.monotonic()-START>60:break
    if passrow or time.monotonic()-START>60:break
   if passrow or time.monotonic()-START>60:break
  if passrow or time.monotonic()-START>60:break
 if passrow or time.monotonic()-START>60:break
receipt={'scope':'R28 bounded static only; complete RH p14 contact fixed; LH source rotation/fingers fixed with axial slide only; original physical caps and native lengths. Elbow pole must project down from shoulder-wrist line, flex10–25deg. No animation or approval claim.','elapsed_seconds':time.monotonic()-START,'counts':counts,'pass':bool(passrow),'target':None if passrow is None else {n:v for n,v in passrow.items() if n not in ('basis','shovel_world','shield_world')},'best_mesh_rejections':best[:2]}
(ACTION/'out/probe_lockout_results.json').write_text(json.dumps(receipt,indent=2));print('R28_LOCKOUT_DONE',json.dumps({'seconds':receipt['elapsed_seconds'],'counts':counts,'pass':bool(passrow)}),flush=True)
