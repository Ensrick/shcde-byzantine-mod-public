"""R27 isolated low-angle shove-end probe; no animation/core/source edits."""
import bpy,json,math,sys,time,itertools,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=HERE.parents[4];DONOR=ACTION.parent/'dig_arm_push_r26'
sys.path.insert(0,str(DONOR));import build_cycle as d
import validate_cycle as checks
from arm_solver import wrist_decomp
W,pb,solver=d.W,d.pb,d.solver
SOURCE={s:{n:(W@pb[n+'_'+s].matrix).translation.copy() for n in ('upperarm','lowerarm','hand')} for s in 'lr'}
TM0=W@pb['spine_02'].matrix;SIDE=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0));FRONT=Vector((math.sin(math.radians(-20)),-math.cos(math.radians(-20)),0))
START=time.monotonic();tested=0;fits=0;trials=[];passes=[];ALLOW={8,202,203}
canonical=d.tool_from_tip({'pitch':math.degrees(d.pitch0),'yaw':0,'roll':0,'tip':d.TIP0})
relative=canonical.to_3x3().inverted()@d.T0.to_3x3();source_roll=math.degrees(math.atan2(relative[1][0],relative[0][0]));print('R27_SOURCE_AXIAL_ROLL_DEG',source_roll,flush=True)
def vector(v):return [float(q) for q in v]
def right_metrics(S,E,H):
 q=E-S
 return {'body_side_m':q.dot(SIDE),'body_front_m':q.dot(FRONT),'below_own_shoulder_m':-q.z,'source_elbow_drop_m':SOURCE['r']['lowerarm'].z-E.z,'source_wrist_drop_m':SOURCE['r']['hand'].z-H.z}
def candidates(s,S,M):
 Wr=M.translation
 try:C,rad,u=solver._circle(s,S,Wr)
 except ValueError:return []
 ref=d.base_E[s]-C;v=(ref-u*ref.dot(u)).normalized();w=u.cross(v).normalized();shaft=(M@solver.grip_rel_inv[s]).to_3x3().col[2];out=[]
 for phi in range(-180,180,2):
  E=C+rad*(v*math.cos(math.radians(phi))+w*math.sin(math.radians(phi)))
  if s=='r':
   r=right_metrics(S,E,Wr)
   if not(abs(r['body_side_m'])<=.15 and r['body_front_m']>=.05 and r['below_own_shoulder_m']>=.15 and r['source_elbow_drop_m']>=.20):continue
  a=wrist_decomp(s,S,E,Wr,M.to_3x3(),solver.axes[s],shaft)
  if not a:continue
  margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial'));flex=180-math.degrees((S-E).angle(Wr-E))
  if margin<.7 or not 3<=flex<=150:continue
  target=S+FRONT*.16-SIDE*.05-Vector((0,0,.16)) if s=='r' else d.base_E[s]
  out.append(((E-target).length-margin*.003,E,margin,a))
 return sorted(out,key=lambda q:q[0])
def slide_interval(S,L,v):
 a,b=solver.lengths['l'];reach=math.sqrt(a*a+b*b+2*a*b*math.cos(math.radians(3)));q=L-S;proj=q.dot(v);disc=proj*proj-(q.length_squared-reach*reach)
 if disc<0:return None
 lo=max(0,-proj-math.sqrt(disc));hi=-proj+math.sqrt(disc)
 return (lo,hi) if hi>lo else None
def skin_ids(s,arm,other):
 o=bpy.data.objects['Male_Peasant_Arms'];eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=eo.to_mesh()
 try:
  me.calc_loop_triangles();S=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;axis=(E-S).normalized();length=(E-S).length;world=[eo.matrix_world@v.co for v in me.vertices]
  groups={g.name:g.index for g in o.vertex_groups};ids={groups[n] for n in ('upperarm_'+s,'lowerarm_'+s,'hand_'+s)};lower={groups[n] for n in ('lowerarm_'+s,'hand_'+s)};keep=set()
  for v,co in zip(me.vertices,world):
   a=sum(g.weight for g in v.groups if g.group in ids);lo=sum(g.weight for g in v.groups if g.group in lower)
   if a>.8 and (lo>.35 or (co-S).dot(axis)>length*.65):keep.add(v.index)
  meta=[q.index for q in me.loop_triangles if all(i in keep for i in q.vertices)]
 finally:eo.to_mesh_clear()
 out=set();pairs=0
 for ia,ib in arm['tree'].overlap(other['tree']):
  aa=[arm['verts'][i] for i in arm['faces'][ia]];bb=[other['verts'][i] for i in other['faces'][ib]]
  if checks.triangle_pair_kind(aa,bb)=='crossing':out.add(meta[ia]);pairs+=1
 return {'crossing_pairs':pairs,'loop_triangle_ids':sorted(out),'new_skin_ids':sorted(out-(ALLOW if s=='l' else set()))}
bodies=[(12,.06,30,25,15,0),(12,.06,30,25,30,0),(12,.06,20,25,0,0)]
tools=[(40,-15,x,y,0,roll) for x in (.20,.10) for y in (-1.20,-1.25) for roll in (source_roll,source_roll+10)]+[(40,0,.30,-1.20,0,source_roll),(40,0,.40,-1.20,0,source_roll+10)]
for lean,drop,lp,ld,rp,rd in bodies:
 if time.monotonic()-START>70:break
 b={'lean':lean,'drop':drop,'forward':-.02,'shift':0,'turn':0,'shoulder_l':lp,'shoulder_r':rp,'shoulder_drop_l':ld,'shoulder_drop_r':rd}
 d.body(b,legs=False);S={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
 for pitch,yaw,x,y,z,roll in tools:
  if time.monotonic()-START>70:break
  tested+=1;p={**b,'pitch':pitch,'yaw':yaw,'roll':roll,'tip':Vector((x,y,z))};T=d.tool_from_tip(p);H={'r':T@d.G['r'],'l':T@d.G['l']};rs=candidates('r',S['r'],H['r'])
  interval=slide_interval(S['l'],H['l'].translation,-T.to_3x3().col[2])
  if not rs or not interval:trials.append({'tip':list(p['tip']),'pitch':pitch,'yaw':yaw,'lean':lean,'reason':'no_right_wrist_workspace_or_left_ray'});continue
  lo,hi=interval
  if lo>.32:continue
  d.body(b,legs=False);solver.clearance=d.clearance_factory();rs.sort(key=lambda q:-solver.clearance('r',S['r'],q[1],H['r'].translation)['torso'])
  gate={'params':{n:vector(v) if isinstance(v,Vector) else v for n,v in p.items()},'right_candidate_count':len(rs),'left_slide_entry':lo,'right_best_clearance':solver.clearance('r',S['r'],rs[0][1],H['r'].translation)};trials.append(gate)
  rs=[rc for rc in rs if all(solver.clearance('r',S['r'],rc[1],H['r'].translation)[n]>=lim for n,lim in [('torso',.02),('shield',.05)])]
  if not rs:gate['last_rejection']='right_point_clearance';continue
  for slide in sorted(set([lo+.003,.29,.30,.31,.32])):
   if time.monotonic()-START>70:break
   if slide<lo+.0005:continue
   if slide>min(.32,hi-.003):break
   Gl=d.G['l'].copy();Gl.translation.z-=slide;H['l']=T@Gl;ls=candidates('l',S['l'],H['l'])
   if not ls:continue
   ls=[lc for lc in ls if all(solver.clearance('l',S['l'],lc[1],H['l'].translation)[n]>=lim for n,lim in [('torso',.02),('shield',.05)])]
   if not ls:gate['last_rejection']='left_point_clearance';continue
   for rc in rs[:8]:
    d.body(b,legs=True);solver.clearance=d.clearance_factory();solver.minimum_clearance={'torso':.02,'shield':.05};solver.preferred_clearance={'torso':.035,'shield':.075};solver.guide_weight=100;solver.previous_applied_twist={}
    chosen={}
    for s,cs in [('l',ls),('r',[rc])]:
     for _,E,margin,a in cs:
      c=solver.clearance(s,S[s],E,H[s].translation)
      if all(c[n]>=solver.minimum_clearance[n] for n in c):chosen[s]=E;break
    if len(chosen)!=2:gate['last_rejection']='point_clearance_'+str(sorted(chosen));continue
    try:
     arms={}
     for s in 'lr':
      E=chosen[s];solver.apply(s,H[s],E);Sactual=(W@pb['upperarm_'+s].matrix).translation;Hactual=(W@pb['hand_'+s].matrix).translation
      a=wrist_decomp(s,Sactual,E,Hactual,(W@pb['hand_'+s].matrix).to_3x3(),solver.axes[s],T.to_3x3().col[2]);a.update({'shoulder':vector(Sactual),'elbow':vector(E),'wrist':vector(Hactual),'elbow_flexion':180-math.degrees((Sactual-E).angle(Hactual-E))});arms[s]=a
    except ValueError as ex:gate['last_rejection']=str(ex);continue
    fits+=1;rsn,ren,rwn=[Vector(arms['r'][n]) for n in ('shoulder','elbow','wrist')];rm=right_metrics(rsn,ren,rwn)
    if not(abs(rm['body_side_m'])<=.15 and rm['body_front_m']>=.05 and rm['below_own_shoulder_m']>=.15):continue
    d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.view_layer.update();torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig);mesh={};skin={}
    for s in 'lr':
     arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True);sk=checks.evaluated_triangles(['Male_Peasant_Arms'],d.rig,s,distal=True)
     mesh[s]={n:checks.overlap_report(arm,o)['narrow_phase'] for n,o in [('cuirass',torso),('shield',shield)]};skin[s]={n:skin_ids(s,sk,o) for n,o in [('cuirass',torso),('shield',shield)]}
    if any(skin[s][n]['new_skin_ids'] for s in 'lr' for n in ('cuirass','shield')):gate['last_rejection']='new_skin';gate['skin']=skin;continue
    TM=W@pb['spine_02'].matrix;carried=TM@TM0.inverted()@SOURCE['r']['hand'];armresidual=(rwn-carried).length;carriage=(carried-SOURCE['r']['hand']).length
    if armresidual<=carriage:continue
    pjson={n:vector(v) if isinstance(v,Vector) else v for n,v in p.items()};pjson['slide_l']=slide
    row={'params':pjson,'arms':arms,'right_workspace':rm,'left_geometric_slide_lower_bound_m':lo,'remaining_grip_station_spacing_m':d.G['l'].translation.z-d.G['r'].translation.z-slide,
     'right_humerus_direction_change_source_deg':math.degrees((SOURCE['r']['lowerarm']-SOURCE['r']['upperarm']).angle(ren-rsn)),
     'right_wrist_arm_residual_m':armresidual,'right_wrist_torso_carriage_m':carriage,'right_shoulder_source_world_delta':vector(rsn-SOURCE['r']['upperarm']),
     'full_contact_errors':{s:checks.matrix_error(W@pb['hand_'+s].matrix,H[s]) for s in 'lr'},'skin_crossings':skin,'scoped_mesh_pairs':mesh}
    # Preserve the static fitted native pose while removing inherited animation.
    pose_basis={n:pb[n].matrix_basis.copy() for n in d.BASE}
    for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
    for n,M in pose_basis.items():pb[n].matrix_basis=M
    scene=bpy.context.scene;scene.frame_start=scene.frame_end=1;d.shovel.matrix_world=T;bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
    path=ACTION/'out/probe_endpoint.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);row['scene']=path.relative_to(REPO).as_posix();row['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    (ACTION/'out/probe_endpoint.json').write_text(json.dumps(row,indent=2));passes.append(row);print('R27_LOW_ANGLE_PASS',json.dumps(row),flush=True);break
   if passes:break
  if passes:break
 if passes:break
out={'scope':'Single static end-of-shove pose only, approved p14 source, original source lengths/rest/fingers/wrist and elbow limits; complete RH contact fixed, LH only axial travel with unchanged source orientation/fingers. No animation or motion approval.',
 'tested':tested,'native_fits':fits,'seconds':time.monotonic()-START,'targets':passes,'failed_geometric_cases':trials[:12]}
(ACTION/'out/probe_low_angle_results.json').write_text(json.dumps(out,indent=2));print('R27_LOW_ANGLE_DONE',len(passes),tested,fits,time.monotonic()-START,flush=True)
