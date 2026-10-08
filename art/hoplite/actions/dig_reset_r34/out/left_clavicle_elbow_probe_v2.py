"""Source-initialized narrow LH-only pole/clavicle diagnostic; no scene save."""
import bpy,json,math,sys,time
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(H/'reference'))
import guard_upper_body as g
from arm_solver import ArmSolver
import validate_cycle as c
import inspect_initial as inspection
K=json.loads(g.KEY.read_text(encoding='utf-8'));casepath=H/'case.json';case=json.loads(casepath.read_text(encoding='utf-8'));rig=bpy.data.objects[g.RIG_NAME];guard=g.NativeGuard(rig,K);solver=ArmSolver(rig,K,bounds={'l':{'supination':(-65,95)}});sourceContain=inspection.source_forearm_clearance(case)
def crossing_faces(a,b):return {tuple(a['faces'][ia]) for ia,ib in a['tree'].overlap(b['tree']) if c.triangle_pair_kind([a['verts'][i] for i in a['faces'][ia]],[b['verts'][i] for i in b['faces'][ib]])=='crossing'}
sourceFaces=crossing_faces(c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig));sourceClav=rig.pose.bones['clavicle_l'].matrix_basis.to_quaternion().copy()
scene=H/'out/initial_pose_v4.blend';paramspath=H/'out/initial_pose_v4.json';raw=json.loads(paramspath.read_text(encoding='utf-8'));pins={p:g._sha(p) for p in (g.SOURCE,g.KEY,Path(g.__file__),g.HELPERS/'arm_solver.py',Path(inspection.__file__),scene,paramspath,casepath)}
if pins[scene]!='0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e':raise ValueError('Exactv4required')
bpy.ops.wm.open_mainfile(filepath=str(scene));rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy();solver.rig=rig;solver.pb=pb;solver.W=W;BASE={n:p.matrix_basis.copy() for n,p in pb.items()};WORLD={n:W@p.matrix for n,p in pb.items()};Mh=WORLD['hand_l'].copy();T=bpy.data.objects['B3_Shovel'].matrix_world.copy();shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];shieldM=shield.matrix_world.copy();E0=WORLD['lowerarm_l'].translation;S0=WORLD['upperarm_l'].translation;F=Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up']);invF=F.inverted();h0=(invF@(E0-S0)).z
back0=Vector((-math.sin(math.radians(-20+raw['params']['turn'])),math.cos(math.radians(-20+raw['params']['turn'])),0));depressAxis=Matrix.Rotation(math.radians(raw['params']['chest_turn_deg']),3,'Z')@back0
def vv(v):return [float(x) for x in v]
def mm(M):return [vv(r) for r in M]
def reset():
 for n,M in BASE.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update()
def angle(q):return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))
cameraReceipt=H/'out/waist_compensated_review_cpu/render_manifest.json';cameraRaw=json.loads(cameraReceipt.read_text(encoding='utf-8'));cameraUp=Matrix(cameraRaw['cameras']['front34']['matrix_world']).to_3x3().col[1].normalized();pins[cameraReceipt]=g._sha(cameraReceipt);pixelScale=cameraRaw['size_px']/cameraRaw['cameras']['front34']['ortho_scale']
clock=time.monotonic();rows=[];winners=[];attempts=0;guardpasses=0;actualmesh=0
def trial(pro,dep,delta,phase):
 global attempts,guardpasses,actualmesh
 attempts+=1;reset();M=WORLD['clavicle_l'];pivot=M.translation;R=Matrix.Rotation(math.radians(dep),4,depressAxis)@Matrix.Rotation(math.radians(7.5-pro),4,'Z');pb['clavicle_l'].matrix=W.inverted()@(Matrix.Translation(pivot)@R@Matrix.Translation(-pivot)@M);bpy.context.view_layer.update();clavDelta=angle(sourceClav.rotation_difference(pb['clavicle_l'].matrix_basis.to_quaternion()));q={'phase':phase,'target_LH_protraction_label_deg':pro,'additional_depression_deg':dep,'circle_offset_from_projected_v4_deg':delta,'source_relative_clavicle_deg':clavDelta}
 if clavDelta>8.001:q['rejected']='clavicle_source_rotation';return q
 S=(W@pb['upperarm_l'].matrix).translation;C,r,u=solver._circle('l',S,Mh.translation);v=E0-C;v-=u*v.dot(u);v.normalize();w=u.cross(v);E=C+r*(v*math.cos(math.radians(delta))+w*math.sin(math.radians(delta)));q.update(E_world=vv(E),S_world=vv(S),world_elbow_down_m=E0.z-E.z,torso_elbow_up_m=(invF@(E-S)).z,torso_lowering_from_v4_m=h0-(invF@(E-S)).z,front34_projected_elbow_down_pixels=-(E-E0).dot(cameraUp)*pixelScale)
 solver.previous_applied_twist={}
 try:solver.apply('l',Mh,E)
 except ValueError as ex:q['rejected']='native_task_apply';q['failure']=str(ex);return q
 audit=guard.audit(rig);q.update(full_NativeGuard_pass=audit['passed'],guard_failures=audit['failures'],LH_wrist=audit['arms']['l']['wrist'],LH_ellipse=audit['arms']['l']['wrist_ellipse'],LH_humerus_roll=audit['arms']['l']['humerus_neutral_transported_roll_deg'])
 if not audit['passed']:return q
 guardpasses+=1
 # First three fixed-clavicle probes always get actual checks. Clavicle search
 # uses actualworld-down to order meaningful author correction, not torso-up alone.
 if phase!='unchanged_clavicle' and (q['torso_lowering_from_v4_m']<.02 or q['world_elbow_down_m']<-.002):return q
 actualmesh+=1;currentContain=inspection.candidate_forearm_clearance(case,sourceContain);coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True);faces=crossing_faces(skin,coat);arms=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L'],rig,'l',distal=True);coatPairs=c.overlap_report(arms,coat)['narrow_phase'];shieldPairs=c.overlap_report(arms,c.evaluated_triangles([shield.name],rig))['narrow_phase'];q.update(new_LH_skin_faces=[list(f) for f in sorted(faces-sourceFaces)],source_inherited_LH_skin_faces=[list(f) for f in sorted(faces&sourceFaces)],forearm_containment_pass=currentContain['passed'],new_LH_inside_skin_ids=currentContain['source_identity_comparisons']['l']['new_inside_forearm_skin_vertex_ids'],new_LH_inside_center_ids=currentContain['source_identity_comparisons']['l']['new_inside_centerline_sample_ids'],LH_combined_cuirass=coatPairs,LH_combined_shield=shieldPairs,full_hand_error=c.matrix_error(W@pb['hand_l'].matrix,Mh))
 frozenMax=max(c.matrix_error(W@pb[n].matrix,WORLD[n])[2] for n in pb.keys() if n not in ('clavicle_l','upperarm_l','lowerarm_l','hand_l') and not n.startswith(('index','middle','pinky','ring','thumb')));q['frozen_other_bone_world_max_element_error']=frozenMax;q['tool_matrix_error']=c.matrix_error(bpy.data.objects['B3_Shovel'].matrix_world,T);q['shield_matrix_error']=c.matrix_error(shield.matrix_world,shieldM)
 q['actual_geometry_pass']=not(faces-sourceFaces) and currentContain['passed'] and not sum(shieldPairs[n] for n in ('crossing','coplanar_overlap','touching','degenerate'))
 if q['actual_geometry_pass']:
  q['full_basis']={n:mm(p.matrix_basis) for n,p in pb.items()};q['full_world_hands']={s:mm(W@pb['hand_'+s].matrix) for s in 'lr'};winners.append(q)
 return q
for delta in (8,12,16):
 q=trial(7.5,0,delta,'unchanged_clavicle');rows.append(q);print('LH_FIXED_CLAV',json.dumps(q),flush=True)
if not any(q.get('actual_geometry_pass') for q in rows):
 for dep,pro,delta in ((dep,pro,delta) for dep in (2,4,6,8,0) for pro in (5,2.5,0,6,7.5) for delta in (12,16,20,24,8,4,28)):
  if attempts>=500 or time.monotonic()-clock>43:break
  try:q=trial(pro,dep,delta,'small_clavicle_grid')
  except ValueError as ex:q={'phase':'small_clavicle_grid','pro':pro,'dep':dep,'delta':delta,'rejected':str(ex)}
  rows.append(q)
  if q.get('actual_geometry_pass'):print('LH_SAFE_LOCAL',json.dumps({k:v for k,v in q.items() if k not in ('full_basis','full_world_hands')}),flush=True)
  if winners and max(q['world_elbow_down_m'] for q in winners)>=.02:break
for p,digest in pins.items():
 if g._sha(p)!=digest:raise ValueError('Pinnedinput changed '+p.name)
winners.sort(key=lambda q:(-q['front34_projected_elbow_down_pixels'],-q['world_elbow_down_m'],-q['torso_lowering_from_v4_m'],q['LH_ellipse']));winners=winners[:2];out=H/'out/left_clavicle_elbow_probe_v2.json'
if out.exists():raise ValueError('Freshreport only')
out.write_text(json.dumps({'scope':'BOUNDED_DISPOSABLE_LH_ONLY_DIAGNOSTIC_NOT_ACCEPTANCE. Source initialized native guard/circle/forearm IDs/skin intersections. FullLHhand/tool fixed; RH/body/feet/shield fixed. Only source-limited LHclavicle and original-length elbow circle; no limits/fingers/rest/helper/authority edits or scene save.','inputs':[g._receipt(p) for p in pins],'script':g._receipt(Path(__file__)),'attempts':attempts,'guardpasses':guardpasses,'actualmesh_trials':actualmesh,'elapsed_s':time.monotonic()-clock,'v4_elbow_world':vv(E0),'v4_torso_elbow_up_m':h0,'winners':winners,'rows':rows,'scene_saved':False},indent=2)+'\n',encoding='utf-8',newline='\n');print('LH_PROBE_DONE',json.dumps({'report':g._receipt(out),'attempts':attempts,'guardpasses':guardpasses,'meshtrials':actualmesh,'winners':len(winners),'best':{k:v for k,v in winners[0].items() if k not in ('full_basis','full_world_hands')} if winners else None}),flush=True)
