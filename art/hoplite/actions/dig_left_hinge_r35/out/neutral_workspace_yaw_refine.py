"""Focused yaw30/35 neutral spheres with original-limit clavicles; diagnostic fallback."""
import bpy,json,math,sys,time
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;R34=H.parent/'dig_reset_r34'
sys.path[:0]=[str(R34/'reference'),str(H.parent/'dig_arm_push_r26')]
import guard_upper_body as g
from arm_solver import ArmSolver,wrist_decomp
import validate_cycle as c
import inspect_initial as inspection
K=json.loads(g.KEY.read_text(encoding='utf-8'));rig=bpy.data.objects[g.RIG_NAME]
guard=g.NativeGuard(rig,K)
solver=ArmSolver(rig,K,bounds={'l':{'supination':(-65,65),'extension':(-25,25),'deviation_radial':(-12,12)}})
oldcase=json.loads((R34/'case.json').read_text(encoding='utf-8'));sourceContain=inspection.source_forearm_clearance(oldcase)
def crossed(a,b):
 return {tuple(a['faces'][i]) for i,j in a['tree'].overlap(b['tree']) if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],[b['verts'][k] for k in b['faces'][j]])=='crossing'}
sourceSkin=crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig))
foot={s:(rig.matrix_world@rig.pose.bones['foot_'+s].matrix).copy() for s in 'lr'}
import build_cycle as d
scene=R34/'out/initial_pose_v4.blend';pins={p:g._sha(p) for p in (g.SOURCE,g.KEY,Path(g.__file__),g.HELPERS/'arm_solver.py',g.HELPERS/'build_cycle.py',H/'case.json',scene)}
bpy.ops.wm.open_mainfile(filepath=str(scene));rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy();solver.rig,solver.pb,solver.W=rig,pb,W;d.rig,d.pb,d.W,d.foot_M=rig,pb,W,foot
BASE={n:p.matrix_basis.copy() for n,p in pb.items()};WORLD={n:W@p.matrix for n,p in pb.items()};tool=bpy.data.objects['B3_Shovel'].matrix_world.copy()
shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];mount=WORLD['spine_02'].inverted()@shield.matrix_world
Mh={s:WORLD['hand_'+s].copy() for s in 'lr'}
Mh['l']=tool@Matrix.Rotation(math.radians(-45),4,'Z')@tool.inverted()@Mh['l']
S0={s:WORLD['upperarm_'+s].translation.copy() for s in 'lr'}
f0={s:(Mh[s].to_3x3()@solver.axes[s][0]).normalized() for s in 'lr'}
rows=[];families=[];wins=[];t0=time.monotonic();YAW=0;YAW_MATRIX=WORLD['pelvis'].copy();CLAV=None;BEST=None;BEST_SCORE=float('inf')
def vv(v):return [float(x) for x in v]
def mm(M):return [vv(r) for r in M]
def reset():
 for n,M in BASE.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update();pb['pelvis'].matrix=W.inverted()@YAW_MATRIX;bpy.context.view_layer.update()
 if CLAV is not None:
  F=Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up']);up=F.col[2].to_3d();back=F.col[1].to_3d()
  for side,(pro,dep) in zip('lr',CLAV):
   name='clavicle_'+side;pb[name].matrix_basis=Matrix(K['basis'][name]);bpy.context.view_layer.update()
   pivot=(W@pb[name].matrix).translation.copy()
   solver._rotate_world(name,Matrix.Rotation(math.radians(dep),3,back),pivot)
   solver._rotate_world(name,Matrix.Rotation(math.radians(-pro if side=='l' else pro),3,up),pivot)
 shield.matrix_world=W@pb['spine_02'].matrix@mount
def family(fl,fr,label):
 global BEST,BEST_SCORE
 elbows={'l':Mh['l'].translation-fl*solver.lengths['l'][1], 'r':Mh['r'].translation-fr*solver.lengths['r'][1]}
 centers={s:elbows[s]-S0[s] for s in 'lr'};r1,r2=solver.lengths['l'][0],solver.lengths['r'][0]
 dv=centers['r']-centers['l'];dist=dv.length
 fam={'label':label,'pelvis_world_yaw_deg':YAW,'source_clavicle_pro_dep_deg':CLAV,'centers':{s:vv(v) for s,v in centers.items()},'elbows':{s:vv(v) for s,v in elbows.items()},'radii_m':[r1,r2],'center_distance_m':dist,'intersects':abs(r1-r2)<dist<r1+r2}
 families.append(fam)
 if not fam['intersects']:return
 u=dv/dist;x=(r1*r1-r2*r2+dist*dist)/(2*dist);C=centers['l']+u*x;rho=math.sqrt(r1*r1-x*x)
 v=Vector((-1,0,0));v-=u*v.dot(u);v.normalize();w=u.cross(v)
 deltas=[C+rho*(v*math.cos(i*math.tau/24)+w*math.sin(i*math.tau/24)) for i in range(24)]
 deltas.sort(key=lambda q:(q-Vector((-.110157,.080536,-.112448))).length);deltas=deltas[:4]
 fam.update(circle_center=vv(C),circle_radius_m=rho)
 for delta in deltas:
  if time.monotonic()-t0>84:return
  row={'family':label,'pelvis_world_yaw_deg':YAW,'source_clavicle_pro_dep_deg':CLAV,'delta_world':vv(delta),'elbows':{s:vv(v) for s,v in elbows.items()}}
  # Native refusal checks remain decisive even when outside the preferred XY.
  reset();M=(W@pb['pelvis'].matrix).copy();M.translation+=delta;pb['pelvis'].matrix=W.inverted()@M;bpy.context.view_layer.update()
  try:
   row['knees']={s:d.plant_leg(s) for s in 'lr'}
   shield.matrix_world=W@pb['spine_02'].matrix@mount;bpy.context.view_layer.update()
  except ValueError as ex:row['refusal']='native_planted_leg';row['reason']=str(ex);rows.append(row);continue
  solver.previous_applied_twist.clear()
  try:
   for s in 'lr':solver.apply(s,Mh[s],elbows[s])
  except ValueError as ex:row['refusal']='native_arm';row['reason']=str(ex);rows.append(row);continue
  audit=guard.audit(rig);row['guard']=audit
  if not audit['passed']:row['refusal']='native_guard';rows.append(row);continue
  LHdown=WORLD['lowerarm_l'].translation.z-elbows['l'].z
  bodyF=Matrix(audit['moving_torso_frame_columns_left_back_up']);LHS=(W@pb['upperarm_l'].matrix).translation
  row['LH_world_down_m']=LHdown;row['LH_torso_outward_from_shoulder_m']=(bodyF.inverted()@(elbows['l']-LHS)).x
  if LHdown<.05:row['refusal']='requested_elbow_not_lowered';rows.append(row);continue
  contain=inspection.candidate_forearm_clearance(oldcase,sourceContain)
  counts={s:{'centres':len(a['new_inside_centerline_sample_ids']),'skin':len(a['new_inside_forearm_skin_vertex_ids'])} for s,a in contain['source_identity_comparisons'].items()}
  row['forearm_containment_counts']=counts;row['forearm_containment_passed']=contain['passed']
  score=sum(a['skin']+10*a['centres'] for a in counts.values())
  if score<BEST_SCORE:
   BEST_SCORE=score;BEST={**row,'DIAGNOSTIC_GEOMETRY_FAILED':True,'full_basis':{n:mm(p.matrix_basis) for n,p in pb.items()},'hands_world':{s:mm(m) for s,m in Mh.items()},'tool_world':mm(tool),'shield_world':mm(shield.matrix_world),'forearm_containment':contain}
  if not contain['passed']:
   row['refusal']='forearm_containment';rows.append(row);continue
  coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);back=c.evaluated_triangles([shield.name],rig);equip={};newskin={}
  for s in 'lr':
   skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True);arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True)
   if not all(x['faces'] for x in (skin,arm,coat,back)):raise ValueError('Empty actual mesh')
   newskin[s]=[list(f) for f in sorted(crossed(skin,coat)-(sourceSkin if s=='l' else set()))]
   equip[s+'_cuirass']=c.overlap_report(arm,coat)['narrow_phase'];equip[s+'_shield']=c.overlap_report(arm,back)['narrow_phase']
  row.update(new_skin_faces=newskin,equipment=equip,feet_errors={s:c.matrix_error(W@pb['foot_'+s].matrix,foot[s]) for s in 'lr'},hand_errors={s:c.matrix_error(W@pb['hand_'+s].matrix,Mh[s]) for s in 'lr'},
   protected_torso_local_errors={n:c.matrix_error(pb[n].matrix_basis,BASE[n])[2] for n in ('spine_01','spine_02','spine_03','neck_01','Head')},
   tool_error=c.matrix_error(bpy.data.objects['B3_Shovel'].matrix_world,tool))
  row['geometry_pass']=contain['passed'] and not any(newskin.values()) and not any(equip[tag][kind] for tag in ('l_shield','r_cuirass','r_shield') for kind in ('crossing','coplanar_overlap','touching','degenerate'))
  rows.append(row)
  if row['geometry_pass']:
   row['full_basis']={n:mm(p.matrix_basis) for n,p in pb.items()};row['hands_world']={s:mm(m) for s,m in Mh.items()};row['tool_world']=mm(tool);row['shield_world']=mm(shield.matrix_world);wins.append(row);return
pairs=((5,-5),(10,-10),(15,-15),(-5,5),(-10,10),(-15,15),(5,5),(10,10),(15,15),(5,-10),(10,-5))
for YAW in (30,35):
 pivot=WORLD['pelvis'].translation.copy()
 YAW_MATRIX=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(YAW),4,'Z')@Matrix.Translation(-pivot)@WORLD['pelvis']
 for CLAV in (None,((4,6),(4,-6)),((4,-6),(4,6))):
  reset();S0={s:(W@pb['upperarm_'+s].matrix).translation.copy() for s in 'lr'}
  for degL,degR in pairs:
   fl=Matrix.Rotation(math.radians(degL),3,(Mh['l'].to_3x3()@solver.axes['l'][1]).normalized())@f0['l']
   fr=Matrix.Rotation(math.radians(degR),3,(Mh['r'].to_3x3()@solver.axes['r'][1]).normalized())@f0['r']
   family(fl,fr,'yaw_'+str(YAW)+'_L'+str(degL)+'_R'+str(degR)+'_clav'+str(CLAV))
   if wins or time.monotonic()-t0>84:break
  if wins or time.monotonic()-t0>84:break
 if wins or time.monotonic()-t0>84:break
for p,digest in pins.items():
 if g._sha(p)!=digest:raise ValueError('Pinned input changed '+p.name)
out=H/'out/neutral_workspace_yaw_refine.json'
if out.exists():raise ValueError('Fresh report required')
saved=None
if wins:
 saved=H/'out/neutral_workspace_yaw_refine.blend'
 if saved.exists():raise ValueError('Fresh scene required')
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
diagnostic=None
if not wins and BEST is not None:
 for n,M in BEST['full_basis'].items():pb[n].matrix_basis=Matrix(M)
 bpy.context.view_layer.update();bpy.data.objects['B3_Shovel'].matrix_world=Matrix(BEST['tool_world']);shield.matrix_world=Matrix(BEST['shield_world']);bpy.context.view_layer.update()
 audit=guard.audit(rig)
 if not audit['passed']:raise ValueError('Closest diagnostic failed guard on restore')
 coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);back=c.evaluated_triangles([shield.name],rig);equip={};newskin={}
 for side in 'lr':
  skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,side,distal=True);arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+side.upper()],rig,side,distal=True)
  newskin[side]=[list(f) for f in sorted(crossed(skin,coat)-(sourceSkin if side=='l' else set()))]
  equip[side+'_cuirass']=c.overlap_report(arm,coat)['narrow_phase'];equip[side+'_shield']=c.overlap_report(arm,back)['narrow_phase']
 BEST.update(guard=audit,new_skin_faces=newskin,equipment=equip,geometry_pass=False,author_approved=False,installed=False,independently_reopened=False)
 diagnostic=H/'out/DIAGNOSTIC_GEOMETRY_FAILED_yaw35_left.blend'
 if diagnostic.exists():raise ValueError('Fresh diagnostic scene only')
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(diagnostic),compress=True)
 BEST['diagnostic_scene']=g._receipt(diagnostic)
 receipt=H/'out/DIAGNOSTIC_GEOMETRY_FAILED_yaw35_left.json'
 if receipt.exists():raise ValueError('Fresh diagnostic receipt only')
 receipt.write_text(json.dumps(BEST,indent=2)+'\n',encoding='utf-8',newline='\n')
out.write_text(json.dumps({'scope':'FOCUSED_NEUTRAL_WORKSPACE_NOT_ACCEPTANCE. Original physical guard, rest, contact/fingers and source-planted feet. Explicit geometry-failed fallback is not a candidate.',
 'inputs':[g._receipt(p) for p in pins],'script':g._receipt(Path(__file__)), 'families':families,'rows':rows,'winners':wins,
 'elapsed_s':time.monotonic()-t0,'scene_saved':g._receipt(saved) if saved else False,'failed_diagnostic':g._receipt(diagnostic) if diagnostic else False,'closest_failed':BEST},indent=2)+'\n',encoding='utf-8',newline='\n')
print('NEUTRAL_WORKSPACE_YAW_REFINE_DONE',json.dumps({'report':g._receipt(out),'rows':len(rows),'winners':len(wins),'elapsed_s':time.monotonic()-t0,'scene_saved':g._receipt(saved) if saved else False,'failed_diagnostic':g._receipt(diagnostic) if diagnostic else False}),flush=True)
