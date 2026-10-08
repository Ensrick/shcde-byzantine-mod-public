"""Bounded static closer-finish fit; source physics remains calibrated from p14.

R31 pelvis/spines/legs/feet and shovel height/rotation/grasps are frozen.
Only ordinary clavicle and complete native arm poses are fitted. Actual distal
skin AND sleeves select clearance; the conservative point hull is diagnostic.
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
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=EXPECTED:raise ValueError('Use unchanged p14')
seedpath=R31/'out/probe_finish_constant.json';seedscene=R31/'out/probe_finish_constant.blend';seed=json.loads(seedpath.read_text())
if sha(seedscene)!='7dc64d478e8ec0e51b8c7fb4e6d98eca7a13f37374705e000cf70342fe442a06':raise ValueError('R31 finish changed')
H.joinpath('out').mkdir(exist_ok=True)
if (H/'out/closer_finish.blend').exists():raise ValueError('Refuse overwrite of existing successful finish')
pb,W,solver=d.pb,d.W,d.solver;START=time.monotonic();counts={};rejections=[];winner=None;mesh_tests=0
DOWN=Vector((0,0,-1));SIDE=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0));FRONT=Vector((math.sin(math.radians(-20)),-math.cos(math.radians(-20)),0))
def vec(v):return [float(q) for q in v]
def reject(k):counts[k]=counts.get(k,0)+1
def reset(lp,ld,rp,rd):
 for n,rows in seed['basis'].items():pb[n].matrix_basis=Matrix(rows)
 d.shield.matrix_world=Matrix(seed['shield_world']);bpy.context.view_layer.update()
 # Exact R31 torso and leg matrices; world rotations affect clavicles only.
 for s,pro,dep in [('l',lp,ld),('r',rp,rd)]:
  d.world_rot('clavicle_'+s,Vector((math.sin(math.radians(20)),math.cos(math.radians(20)),0)),(1 if s=='l' else -1)*(dep-seed['params']['shoulder_drop_'+s]))
  d.world_rot('clavicle_'+s,Vector((0,0,1)),(-1 if s=='l' else 1)*(pro-seed['params']['shoulder_'+s]))
 bpy.context.view_layer.update()
def circles(s,T,Mh,guide):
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
  dp=(E-C).dot(g);score=(E-guide).length-margin*.001-max(0,dp)*.05
  out.append((score,E,a,margin,dp,phi))
 return sorted(out,key=lambda q:q[0])
def meshes():
 torso=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],d.rig);shield=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],d.rig)
 return {s+'_'+n:checks.overlap_report(checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],d.rig,s,distal=True),o)['narrow_phase'] for s in 'lr' for n,o in [('cuirass',torso),('shield',shield)]}
reset(30,25,15,0);oldT=Matrix(seed['shovel_world']);oldtip=oldT@Vector((0,0,1.3));pelvis=(W@pb['pelvis'].matrix).translation.copy();inward=pelvis-oldtip;inward.z=0;inward.normalize()
guide={s:Vector(seed['arms'][s]['elbow']) for s in 'lr'}
frozen={n:pb[n].matrix_basis.copy() for n in d.BASE if n in ('root','pelvis','spine_01','spine_02','spine_03') or n.startswith(('thigh_','calf_','foot_','ball_'))}
finger={n:pb[n].matrix_basis.copy() for n in d.BASE if any(q in n for q in ('thumb','index','middle','ring','pinky'))}
# Nearby shoulder schedules first. No rest translations or hard-cap changes.
girdles=[(30,25,15,0),(30,25,25,0),(30,25,30,0),(25,25,25,0),(20,25,25,0),(15,25,25,0),(30,20,25,0),(25,20,25,0),(20,20,25,0),(30,25,25,-5),(30,25,25,5),(20,20,15,0),(15,15,15,0),(25,20,30,0),(20,15,30,0),(35,25,30,0)]
for distance,clav in itertools.product((.15,.12,.18),girdles):
 if time.monotonic()-START>57 or winner:break
 lp,ld,rp,rd=clav;reset(*clav);T=oldT.copy();T.translation+=inward*distance;M={s:T@d.G[s] for s in 'lr'};Gl=d.G['l'].copy();Gl.translation.z-=.255;M['l']=T@Gl
 cs={s:circles(s,T,M[s],guide[s]) for s in 'lr'}
 if not all(cs.values()):reject('original_wrist:'+','.join(s for s in 'lr' if not cs[s]));continue
 reject('both_original_wrist')
 # Spread selected branches through a small local arc, rather than repeat
 # consecutive nearly identical 1-degree pole samples.
 shortlist={s:[cs[s][i] for i in sorted(set(min(k,len(cs[s])-1) for k in (0,8,20,40)))] for s in 'lr'}
 for lc,rc in itertools.product(shortlist['l'],shortlist['r']):
  if time.monotonic()-START>57 or winner:break
  reset(*clav);solver.previous_applied_twist={};chosen={'l':lc,'r':rc};arms={}
  try:
   for s in 'lr':
    solver.apply(s,M[s],chosen[s][1]);S=(W@pb['upperarm_'+s].matrix).translation;E=(W@pb['lowerarm_'+s].matrix).translation;Ha=W@pb['hand_'+s].matrix
    a=wrist_decomp(s,S,E,Ha.translation,Ha.to_3x3(),solver.axes[s],T.to_3x3().col[2]);a['elbow_flexion']=180-math.degrees((S-E).angle(Ha.translation-E));a.update(shoulder=vec(S),elbow=vec(E),wrist=vec(Ha.translation),wrist_margin_deg=chosen[s][3],down_pole_m=chosen[s][4],phi_deg=chosen[s][5],full_contact_error=checks.matrix_error(Ha,M[s]));arms[s]=a
  except ValueError as ex:reject('native_apply');continue
  d.shovel.matrix_world=T;bpy.context.view_layer.update();mesh=meshes();mesh_tests+=1
  total=sum(q['crossing']+q['coplanar_overlap']+q['touching'] for q in mesh.values())
  row={'inward_m':distance,'clavicles':list(clav),'mesh_contacts':total,'combined_skin_sleeve_pairs':mesh,'arms':arms}
  if total:
   reject('actual_mesh');rejections.append(row);rejections.sort(key=lambda q:q['mesh_contacts']);rejections[:]=rejections[:5];continue
  p={**seed['params'],'shoulder_l':lp,'shoulder_drop_l':ld,'shoulder_r':rp,'shoulder_drop_r':rd,'tip':vec(T@Vector((0,0,1.3)))}
  row.update(params=p,source_scene=seedscene.relative_to(REPO).as_posix(),source_scene_sha256=sha(seedscene),source_seed_sha256=sha(seedpath),protected_reference=SOURCE.relative_to(REPO).as_posix(),protected_reference_sha256=EXPECTED,translation_world_m=vec(inward*distance),original_arm_bounds=solver.bounds,
   frozen_body_leg_basis_max_error=max(abs(pb[n].matrix_basis[i][j]-b[i][j]) for n,b in frozen.items() for i in range(4) for j in range(4)),finger_basis_max_error=max(abs(pb[n].matrix_basis[i][j]-b[i][j]) for n,b in finger.items() for i in range(4) for j in range(4)),
   feet_vs_source={s:checks.matrix_error(W@pb['foot_'+s].matrix,d.foot_M[s]) for s in 'lr'},original_palm_rotations_and_radial_offsets_preserved=True,left_axial_offset_m=.255,left_travel_vs_R31_m=0)
  proxy=d.clearance_factory();row['point_volume_diagnostic']={s:proxy(s,Vector(arms[s]['shoulder']),Vector(arms[s]['elbow']),Vector(arms[s]['wrist'])) for s in 'lr'}
  pose={n:pb[n].matrix_basis.copy() for n in d.BASE}
  for o in (d.rig,d.shovel,d.soil,d.shield):o.animation_data_clear()
  for n,b in pose.items():pb[n].matrix_basis=b
  d.shovel.matrix_world=T;d.soil.hide_render=True;bpy.context.scene.frame_start=bpy.context.scene.frame_end=1;bpy.context.preferences.filepaths.save_version=0
  out=H/'out/closer_finish.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
  row.update(scene=out.relative_to(REPO).as_posix(),sha256=sha(out),basis={n:[vec(q) for q in pb[n].matrix_basis] for n in d.BASE},shovel_world=[vec(q) for q in T],shield_world=[vec(q) for q in d.shield.matrix_world]);winner=row
  (H/'out/closer_finish.json').write_text(json.dumps(row,indent=2)+'\n');print('R32_CLOSER_FINISH_PASS',json.dumps({k:row[k] for k in ('params','inward_m','clavicles','arms','scene','sha256')}),flush=True)
summary={'pass':winner is not None,'elapsed_s':time.monotonic()-START,'counts':counts,'actual_mesh_tests':mesh_tests,'scope':'One static R32 closer finish. R31 body/legs/feet/toolheight/rotation/RH contact/LH constant .255/fingers retained; only clavicle/complete native arms fit. Actual scoped combined skin+sleeve pairs require all4zero. Original physical caps unchanged, no old nearlock style gate. No motion or author approval.','result':None if winner is None else {k:v for k,v in winner.items() if k not in ('basis','shovel_world','shield_world')},'closest_mesh_rejections':rejections}
(H/'out/finish_fit_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('R32_CLOSER_FINISH_DONE',json.dumps({k:summary[k] for k in ('pass','elapsed_s','counts','actual_mesh_tests')}),flush=True)
if sha(SOURCE)!=EXPECTED:raise RuntimeError('Protected source changed')
