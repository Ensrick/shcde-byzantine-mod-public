"""Shared rigid-body neutral-forearm workspace; bounded analytic circle only."""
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
grips={s:tool.inverted()@WORLD['hand_'+s] for s in 'lr'}
grips['l']=Matrix.Rotation(math.radians(-45),4,'Z')@grips['l']
Mh={s:tool@grips[s] for s in 'lr'}
S0={s:WORLD['upperarm_'+s].translation.copy() for s in 'lr'}
f0={s:(Mh[s].to_3x3()@solver.axes[s][0]).normalized() for s in 'lr'}
rows=[];families=[];wins=[];closest=None;t0=time.monotonic()
def vv(v):return [float(x) for x in v]
def mm(M):return [vv(r) for r in M]
def reset():
 for n,M in BASE.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update();shield.matrix_world=WORLD['spine_02']@mount
def family(fl,fr,label):
 global closest
 elbows={'l':Mh['l'].translation-fl*solver.lengths['l'][1], 'r':Mh['r'].translation-fr*solver.lengths['r'][1]}
 centers={s:elbows[s]-S0[s] for s in 'lr'};r1,r2=solver.lengths['l'][0],solver.lengths['r'][0]
 dv=centers['r']-centers['l'];dist=dv.length
 fam={'label':label,'centers':{s:vv(v) for s,v in centers.items()},'elbows':{s:vv(v) for s,v in elbows.items()},'radii_m':[r1,r2],'center_distance_m':dist,'intersects':abs(r1-r2)<dist<r1+r2}
 families.append(fam)
 if not fam['intersects']:return
 u=dv/dist;x=(r1*r1-r2*r2+dist*dist)/(2*dist);C=centers['l']+u*x;rho=math.sqrt(r1*r1-x*x)
 anchor=Vector((.06896607577800751,.04957680404186249,-.0508701354265213))
 v=anchor-C;v-=u*v.dot(u);v.normalize();w=u.cross(v)
 deltas=[(angle,C+rho*(v*math.cos(math.radians(angle))+w*math.sin(math.radians(angle)))) for angle in (0,-1,1,-2,2,-3,3)]
 fam.update(circle_center=vv(C),circle_radius_m=rho)
 for angle,delta in deltas:
  if time.monotonic()-t0>55:return
  row={'family':label,'local_circle_offset_deg':angle,'LH_forearm_swing_deg':currentSwing,'delta_world':vv(delta),'elbows':{s:vv(v) for s,v in elbows.items()}}
  # Native refusal checks remain decisive even when outside the preferred XY.
  reset();M=WORLD['pelvis'].copy();M.translation+=delta;pb['pelvis'].matrix=W.inverted()@M;bpy.context.view_layer.update()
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
  contain=inspection.candidate_forearm_clearance(oldcase,sourceContain);row['containment']=contain
  coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);back=c.evaluated_triangles([shield.name],rig);equip={};newskin={}
  for s in 'lr':
   skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True);arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True)
   if not all(x['faces'] for x in (skin,arm,coat,back)):raise ValueError('Empty actual mesh')
   newskin[s]=[list(f) for f in sorted(crossed(skin,coat)-(sourceSkin if s=='l' else set()))]
   equip[s+'_cuirass']=c.overlap_report(arm,coat)['narrow_phase'];equip[s+'_shield']=c.overlap_report(arm,back)['narrow_phase']
  row.update(new_skin_faces=newskin,equipment=equip,feet_errors={s:c.matrix_error(W@pb['foot_'+s].matrix,foot[s]) for s in 'lr'},hand_errors={s:c.matrix_error(W@pb['hand_'+s].matrix,Mh[s]) for s in 'lr'},
   protected_torso_local_errors={n:c.matrix_error(pb[n].matrix_basis,BASE[n])[2] for n in ('spine_01','spine_02','spine_03','neck_01','Head')},
   tool_error=c.matrix_error(bpy.data.objects['B3_Shovel'].matrix_world,tool),
   declared_LH_return_toward_blade_m=currentAxial,
   full_relative_grip_errors={s:c.matrix_error(tool.inverted()@(W@pb['hand_'+s].matrix),Mh[s] if False else tool.inverted()@Mh[s]) for s in 'lr'})
  row['geometry_pass']=contain['passed'] and not any(newskin.values()) and not any(equip[tag][kind] for tag in ('l_shield','r_cuirass','r_shield') for kind in ('crossing','coplanar_overlap','touching','degenerate'))
  score=len(newskin['l'])+4*len(contain['source_identity_comparisons']['l']['new_inside_forearm_skin_vertex_ids'])+len(newskin['r'])+sum(equip[tag][kind] for tag in ('l_shield','r_cuirass','r_shield') for kind in ('crossing','coplanar_overlap','touching','degenerate'))
  row['diagnostic_geometry_score']=score
  if closest is None or score<closest['diagnostic_geometry_score']:
   closest=dict(row);closest['full_basis']={n:mm(p.matrix_basis) for n,p in pb.items()};closest['hands_world']={s:mm(m) for s,m in Mh.items()};closest['tool_world']=mm(tool);closest['shield_world']=mm(shield.matrix_world)
  rows.append(row)
  if row['geometry_pass']:
   row['full_basis']={n:mm(p.matrix_basis) for n,p in pb.items()};row['hands_world']={s:mm(m) for s,m in Mh.items()};row['tool_world']=mm(tool);row['shield_world']=mm(shield.matrix_world);wins.append(row);return
for currentAxial,currentSwing in ((.06,0),(.055,0),(.065,0),(.06,5),(.06,-5),(.06,10),(.06,-10)):
 if wins or time.monotonic()-t0>53:break
 Gl=grips['l'].copy();Gl.translation.z+=currentAxial
 Mh={'l':tool@Gl,'r':tool@grips['r']}
 f0={s:(Mh[s].to_3x3()@solver.axes[s][0]).normalized() for s in 'lr'}
 fl=Matrix.Rotation(math.radians(currentSwing),3,(Mh['l'].to_3x3()@solver.axes['l'][1]).normalized())@f0['l']
 family(fl,f0['r'],'LH_return_blade_'+str(currentAxial)+'_swing_'+str(currentSwing))
for p,digest in pins.items():
 if g._sha(p)!=digest:raise ValueError('Pinned input changed '+p.name)
out=H/'out/blade_return_refined.json'
if out.exists():raise ValueError('Fresh report required')
saved=None
if wins or closest:
 selected=wins[0] if wins else closest
 for n,M in selected['full_basis'].items():pb[n].matrix_basis=Matrix(M)
 bpy.context.view_layer.update();bpy.data.objects['B3_Shovel'].matrix_world=Matrix(selected['tool_world']);shield.matrix_world=Matrix(selected['shield_world']);bpy.context.view_layer.update()
 saved=H/('out/blade_return_refined.blend' if wins else 'out/blade_return_refined_GEOMETRY_FAILED.blend')
 if saved.exists():raise ValueError('Fresh scene required')
 bpy.context.scene['R35_diagnostic_status']='PROPOSED_NOT_APPROVED' if wins else 'DIAGNOSTIC_GEOMETRY_FAILED_NOT_ACCEPTANCE'
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
out.write_text(json.dumps({'scope':'ONE_INITIAL_DIAGNOSTIC_NOT_ACCEPTANCE. Exact neutral forearm targets, analytic intersection of two shoulder-translation spheres. Body locals/head locals preserved; original feet replanted; original rest/fingers/caps retained. Scene saved only after actual guard/geometry pass.',
 'inputs':[g._receipt(p) for p in pins],'script':g._receipt(Path(__file__)),
 'shaft_direction_world_toward_blade':vv(tool.to_3x3().col[2]),
 'protected_source_LH_wrist_axial_z':Matrix(K['hand_rel']['l']).translation.z,
 'v4_LH_wrist_axial_z':grips['l'].translation.z,
 'positive_local_Z_means_toward_blade':tool.to_3x3().col[2].z<0,
 'families':families,'rows':rows,'winners':wins,'closest_full_guard_feet_geometry_failed':closest if not wins else None,
 'elapsed_s':time.monotonic()-t0,'scene_saved':g._receipt(saved) if saved else False},indent=2)+'\n',encoding='utf-8',newline='\n')
print('NEUTRAL_WORKSPACE_DONE',json.dumps({'report':g._receipt(out),'families':families,'rows':len(rows),'winners':len(wins),'scene_saved':g._receipt(saved) if saved else False}),flush=True)
