"""Bounded R32 start fit: nearer spot with small lateral tool accommodation.

Only clavicles/native arms, authorized tool lowering and rigid axial roll vary. R31 body/legs,
the revised constant LH midpoint station, original palm/finger rotations and
the entire RH grasp remain protected. Actual skin+sleeve pairs select clearance.
"""
import bpy,json,sys,time,math,hashlib,itertools
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;REPO=H.parents[3];R31=H.parent/'dig_pose_r31'
sys.path.insert(0,str(H.parent/'dig_arm_push_r26'))
import build_cycle as d
import validate_cycle as checks
from arm_solver import wrist_decomp
SOURCE=H.parent/'dig_r20/out/key/p14.blend';EXPECTED='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=EXPECTED:raise ValueError('Use original p14 calibration')
seedpath=R31/'out/start_probe.json';seedscene=R31/'out/start_probe.blend';seed=json.loads(seedpath.read_text())
if sha(seedscene)!='c107797e35e94d50a381d8f0b09d8fdcae14129a38c1ae29f37b37171c0cff4f':raise ValueError('R31 start changed')
H.joinpath('out').mkdir(exist_ok=True)
if (H/'out/closer_start.blend').exists():raise ValueError('Refuse overwrite successful start')
pb,W,solver=d.pb,d.W,d.solver;START=time.monotonic();counts={};rejects=[];winner=None;mesh_tests=0
DOWN=Vector((0,0,-1));oldT=Matrix(seed['shovel_world']);oldtip=oldT@Vector((0,0,1.3));guide={s:Vector(seed['arms'][s]['elbow']) for s in 'lr'}
def vec(v):return [float(q) for q in v]
def count(n):counts[n]=counts.get(n,0)+1
def reset(clav):
 for n,rows in seed['basis'].items():pb[n].matrix_basis=Matrix(rows)
 d.shield.matrix_world=Matrix(seed['shield_world']);bpy.context.view_layer.update()
 for s,pro,dep in [('l',clav[0],clav[1]),('r',clav[2],clav[3])]:
  d.world_rot('clavicle_'+s,Vector((math.sin(math.radians(20)),math.cos(math.radians(20)),0)),(1 if s=='l' else -1)*(dep-seed['params']['shoulder_drop_'+s]))
  d.world_rot('clavicle_'+s,Vector((0,0,1)),(-1 if s=='l' else 1)*(pro-seed['params']['shoulder_'+s]))
 bpy.context.view_layer.update()
def circle(s,Mh,T):
 S=(W@pb['upperarm_'+s].matrix).translation
 try:C,r,u=solver._circle(s,S,Mh.translation)
 except ValueError:return []
 g=DOWN-u*DOWN.dot(u)
 if g.length<1e-8:return []
 g.normalize();v=u.cross(g).normalized();out=[]
 for phi in range(-180,180):
  E=C+r*(g*math.cos(math.radians(phi))+v*math.sin(math.radians(phi)))
  a=wrist_decomp(s,S,E,Mh.translation,Mh.to_3x3(),solver.axes[s],T.to_3x3().col[2])
  if a is None:continue
  a['elbow_flexion']=180-math.degrees((S-E).angle(Mh.translation-E))
  margin=min(min(a[n]-solver.bounds[s][n][0],solver.bounds[s][n][1]-a[n]) for n in ('supination','extension','deviation_radial','elbow_flexion'))
  if margin<.05:continue
  dp=(E-C).dot(g);out.append(((E-guide[s]).length-margin*.001-max(0,dp)*.05,E,a,margin,dp,phi))
 return sorted(out,key=lambda q:q[0])
def meshes(s):
 arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True)
 return {s+'_'+n:checks.overlap_report(arm,checks.evaluated_triangles([name],d.rig))['narrow_phase'] for n,name in [('cuirass','Byzantine_Quilted_Cuirass'),('shield','Byzantine_Left_Forearm_Shield')]}
def contactcount(m):return sum(q['crossing']+q['coplanar_overlap']+q['touching'] for q in m.values())
reset((15,15,0,0));pelvis=(W@pb['pelvis'].matrix).translation.copy();oldrad=Vector((oldtip.x-pelvis.x,oldtip.y-pelvis.y,0)).length
inward=pelvis-oldtip;inward.z=0;inward.normalize();radial=inward*.15
frozen={n:pb[n].matrix_basis.copy() for n in d.BASE if n in ('root','pelvis','spine_01','spine_02','spine_03') or n.startswith(('thigh_','calf_','foot_','ball_'))}
fingers={n:pb[n].matrix_basis.copy() for n in d.BASE if any(q in n for q in ('thumb','index','middle','ring','pinky'))}
girdles=[(15,15,0,0),(20,15,0,0),(25,20,0,0),(30,25,0,0),(15,25,0,0),(0,15,0,0),(0,25,0,0),(25,20,15,0),(30,25,15,0),(15,15,15,0),(20,20,15,-5),(20,20,15,5)]
lowered_targets=[(float(radial.x),float(radial.y),z) for z in (-.08,-.12)]
lowered_targets += [(x,y,z) for z in (-.08,-.12) for x,y in ((.07,.18),(.10,.18))]
for delta,roll,clav in itertools.product(lowered_targets,(0,-10),girdles):
 if time.monotonic()-START>37 or winner:break
 p={**seed['params'],'tip':vec(oldtip+Vector(delta)),'roll':roll,'shoulder_l':clav[0],'shoulder_drop_l':clav[1],'shoulder_r':clav[2],'shoulder_drop_r':clav[3]};T=d.tool_from_tip(p);tip=T@Vector((0,0,1.3));rad=Vector((tip.x-pelvis.x,tip.y-pelvis.y,0)).length
 if oldrad-rad<.12:count('insufficient_inward');continue
 reset(clav);M={s:T@d.G[s] for s in 'lr'};Gl=d.G['l'].copy();Gl.translation.z-=.255;M['l']=T@Gl;cs={s:circle(s,M[s],T) for s in 'lr'}
 if not all(cs.values()):count('original_wrist:'+','.join(s for s in 'lr' if not cs[s]));continue
 count('both_original_wrist')
 short={s:[cs[s][i] for i in sorted(set(min(k,len(cs[s])-1) for k in (0,8,20,40,65,90)))] for s in 'lr'}
 # Left equipment is the observed blocker. Test each dispersed LH branch once
 # before pairing it with RH branches; no repeated cross-body failed LH test.
 for lc in short['l']:
  if time.monotonic()-START>37 or winner:break
  reset(clav);solver.previous_applied_twist={}
  try:solver.apply('l',M['l'],lc[1])
  except ValueError:count('left_native');continue
  lm=meshes('l');mesh_tests+=1
  if contactcount(lm):
   count('left_mesh');rejects.append({'params':p,'side':'l','mesh':lm,'elbow':vec(lc[1]),'phi':lc[5]});rejects.sort(key=lambda q:contactcount(q['mesh']));rejects[:]=rejects[:6];continue
  for rc in short['r']:
   if time.monotonic()-START>37 or winner:break
   reset(clav);solver.previous_applied_twist={}
   try:
    solver.apply('l',M['l'],lc[1]);solver.apply('r',M['r'],rc[1])
   except ValueError:count('right_native');continue
   d.shovel.matrix_world=T;bpy.context.view_layer.update();rm=meshes('r');mesh_tests+=1
   if contactcount(rm):count('right_mesh');continue
   mesh={**meshes('l'),**rm}
   if contactcount(mesh):count('combined_mesh');continue
   chosen={'l':lc,'r':rc};arms={}
   for s in 'lr':
    S=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;Ha=W@pb['hand_'+s].matrix
    a=wrist_decomp(s,S,E,Ha.translation,Ha.to_3x3(),solver.axes[s],T.to_3x3().col[2]);a.update(elbow_flexion=180-math.degrees((S-E).angle(Ha.translation-E)),shoulder=vec(S),elbow=vec(E),wrist=vec(Ha.translation),wrist_margin_deg=chosen[s][3],down_pole_m=chosen[s][4],phi_deg=chosen[s][5],full_contact_error=checks.matrix_error(Ha,M[s]));arms[s]=a
   row={'params':p,'translation_world_m':list(delta),'inward_translation_m':oldrad-rad,'hip_tip_distance_before_m':oldrad,'hip_tip_distance_after_m':rad,'actual_tip_m':vec(tip),'source_tip_m':vec(oldtip),'pelvis_world_m':vec(pelvis),'arms':arms,'combined_skin_sleeve_pairs':mesh,'source_scene':seedscene.relative_to(REPO).as_posix(),'source_scene_sha256':sha(seedscene),'source_seed_sha256':sha(seedpath),'protected_reference':SOURCE.relative_to(REPO).as_posix(),'protected_reference_sha256':EXPECTED,'original_arm_bounds':solver.bounds,
    'frozen_body_leg_basis_max_error':max(abs(pb[n].matrix_basis[i][j]-b[i][j]) for n,b in frozen.items() for i in range(4) for j in range(4)),'finger_basis_max_error':max(abs(pb[n].matrix_basis[i][j]-b[i][j]) for n,b in fingers.items() for i in range(4) for j in range(4)),
    'feet_vs_source':{s:checks.matrix_error(W@pb['foot_'+s].matrix,d.foot_M[s]) for s in 'lr'},'left_axial_offset_m':.255,'left_travel_vs_R31_m':0,'tool_pitch_yaw_preserved':True,'authorized_start_lowering_m':-delta[2],'rigid_roll_delta_deg':roll-seed['params']['roll']}
   proxy=d.clearance_factory();row['point_volume_diagnostic']={s:proxy(s,Vector(arms[s]['shoulder']),Vector(arms[s]['elbow']),Vector(arms[s]['wrist'])) for s in 'lr'}
   pose={n:pb[n].matrix_basis.copy() for n in d.BASE}
   for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
   for n,b in pose.items():pb[n].matrix_basis=b
   d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0;out=H/'out/closer_start.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
   row.update(scene=out.relative_to(REPO).as_posix(),sha256=sha(out),basis={n:[vec(q) for q in pb[n].matrix_basis] for n in d.BASE},shovel_world=[vec(q) for q in T],shield_world=[vec(q) for q in d.shield.matrix_world]);winner=row
   (H/'out/closer_start.json').write_text(json.dumps(row,indent=2)+'\n');print('R32_CLOSER_START_PASS',json.dumps({k:row[k] for k in ('params','translation_world_m','inward_translation_m','arms','scene','sha256')}),flush=True)
summary={'pass':winner is not None,'elapsed_s':time.monotonic()-START,'counts':counts,'actual_side_mesh_tests':mesh_tests,'scope':'Bounded static LOWER START only. Original p14 physical caps calibrated unchanged; frozen R31 body/legs/feet/fingers, complete RH grasp and authorized LH midpoint. First exact radial15cm then small lateral XY accommodations; starttip lowers8/12cm under latest authorization. Pitch/yaw fixed, roll0or-10. Four actual distal skin+sleeve pairs requirezero. No motion or quality acceptance.','preserved_failed_trial':'art/hoplite/actions/dig_pose_r32/reference/fit_closer_start_lateral_failed.json','result':None if winner is None else {k:v for k,v in winner.items() if k not in ('basis','shovel_world','shield_world')},'closest_left_mesh_rejections':rejects}
(H/'out/start_fit_final_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('R32_CLOSER_START_DONE',json.dumps({k:summary[k] for k in ('pass','elapsed_s','counts','actual_side_mesh_tests')}),flush=True)
if sha(SOURCE)!=EXPECTED:raise RuntimeError('Source changed')
