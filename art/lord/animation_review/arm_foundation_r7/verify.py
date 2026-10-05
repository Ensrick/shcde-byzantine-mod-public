"""Fresh saved-scene audit and adversarial control edits. No scene is saved.

Uses actual evaluated geometry and a rejected scene, rather than certifying the
same target triangle used by a pose solver. Numbers remain evidence, not approval.
"""
from pathlib import Path
R7_FILE=Path(__file__).resolve();p=R7_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R7_FILE);HERE=R7_FILE.parent;sys.path.insert(0,str(HERE));import controls
meta=json.loads((HERE/'manifest.json').read_text());data=json.loads((HERE/'calibration.json').read_text());setup=data['setup'];names=setup['names']
assert sha(bpy.data.filepath)==meta['candidate_sha256']
for filename,h in meta['scripts_sha256'].items():assert sha(filename)==h
assert sha(HERE/'Lord_R7_Arm_Control_Neutral.blend')==meta['neutral_sha256']
SOURCE=ART/'lord/animation_review/guard_r5_tilted/Lord_Guard_R5_Tilted_Two_Handed.blend'
assert sha(SOURCE)==meta['source_sha256']
controls.validate(rig,setup);profile=controls.profile(rig,setup)
surface=lambda o:digest({'co':[v.co[:] for v in o.data.vertices],
 'faces':[(v.vertices[:],v.material_index) for v in o.data.polygons],
 'uv':[[d.uv[:] for d in l.data] for l in o.data.uv_layers]})
assert all(surface(bpy.data.objects[n])==h for n,h in data['raw_geometry_uv'].items())
assert {n:material_hash(bpy.data.materials[n]) for n in data['protected']['materials']}==data['protected']['materials']
assert {n:acts()[n] for n in data['protected']['actions']}==data['protected']['actions']
assert all(joints()[n]==M for n,M in data['protected']['joints'].items() if n not in ['upperarm_l','lowerarm_l','hand_l'])
weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon_M=weapon.matrix_world.copy()
unchanged=['Lord_Nordwar_Glove_R','Lord_Varangian_Bracer_R','Lord_Drawn_Spathion','Lord_R14_Lamellar_Torso','Lord_R43_Settled_Cape','Male_Peasant_Legs','Lord_Varangian_BootGreave_L','Lord_Varangian_BootGreave_R']
visible={n:gk.world_mesh(bpy.data.objects[n])[0] for n in unchanged}
hand=rig.pose.bones['hand_l'];hand_M=hand.matrix.copy();rig_M=rig.matrix_world.copy()
palm=bindings.forward_height(rig_M@hand_M@Vector(data['palm_hand_local_m']))
D=hand_M.to_3x3()@Vector(data['palm_axes']['long_hand_local'])
W=hand_M.to_3x3()@Vector(data['palm_axes']['width_hand_local'])
worldD=bindings.height_direction(palm,rig_M.to_3x3()@D)
worldW=bindings.height_direction(palm,rig_M.to_3x3()@W)
normal=worldD.cross(worldW).normalized();shaft=Vector(data['shaft_axis_world']).normalized()
error=(palm-Vector(data['desired_palm_world'])).length
angle=math.degrees(worldW.angle(shaft));assert error<1e-4 and angle<.1 and normal.z<-.50
finger_obj=bpy.data.objects['Lord_Nordwar_Glove_L'];idx=finger_obj.vertex_groups['hand_l'].index
finger=[v.index for v in finger_obj.data.vertices if next((g.weight for g in v.groups if g.group==idx),0)>.9999]
finger_surface=gk.world_mesh(finger_obj)[0][finger];assert len(finger)>100
def skin_weights(obj,merge=False):
 groupnames={g.index:g.name for g in obj.vertex_groups};result=[]
 for v in obj.data.vertices:
  values={groupnames[g.group]:g.weight for g in v.groups}
  if merge:values['lowerarm_l']=values.get('lowerarm_l',0)+values.pop(names['TwistSkin'],0)
  result.append({n:v for n,v in values.items() if v>1e-7})
 return result
weights={n:skin_weights(bpy.data.objects[n],True) for n in data['protected']['meshes']}
rest={n:rig.data.bones[n].matrix_local.copy() for n in setup['original_rest']}
baseline={n:rig.pose.bones[n].matrix.copy() for n in ['upperarm_l','lowerarm_l','hand_l',names['TwistSkin']]}
basis={n:rig.pose.bones[n].matrix_basis.copy() for n in names.values()}
def state():return {n:[list(row) for row in rig.pose.bones[n].matrix_basis] for n in names.values()}
def reset():
 for n,M in basis.items():rig.pose.bones[n].matrix_basis=M
 bpy.context.view_layer.update()
def expect_reject(label,fn):
 before=state()
 try:fn()
 except ValueError as e:
  after=state();rollback=max(abs(M[i][j]-after[n][i][j]) for n,M in before.items() for i in range(4) for j in range(4))
  assert rollback<3e-6,('rejection must restore author controls',label,rollback)
  return {'case':label,'rejected':True,'reason':str(e),'max_rollback_matrix_error':rollback}
 raise AssertionError('Invalid author edit accepted: '+label)
tests=[]
for label,kw in [('negative elbow',{'flex':-10}),('hyperextended elbow',{'flex':180}),
 ('excess forearm rotation',{'forearm':91}),('wrist axial torsion',{'wrist':(0,25,0)}),
 ('excess shoulder',{'shoulder':(80,0,0)}),('nonfinite input',{'forearm':float('nan')}),
 ('angle-legal but visibly bent wrist',{'wrist':(12,0,10)})]:
 tests.append(expect_reject(label,lambda kw=kw:controls.set_pose(rig,setup,**(meta['controls']|kw))))
# Angularly legal inputs must still respect the shoulder/elbow body relationship.
bad_profiles=0
for shoulder in [(40,25,15),(-25,25,-25),(40,-25,-25)]:
 try:
  before=state();controls.set_pose(rig,setup,**(meta['controls']|{'shoulder':shoulder}))
 except ValueError as e:
  after=state();rollback=max(abs(M[i][j]-after[n][i][j]) for n,M in before.items() for i in range(4) for j in range(4))
  assert rollback<3e-6
  tests.append({'case':'body profile '+str(shoulder),'rejected':True,'reason':str(e),'max_rollback_matrix_error':rollback});bad_profiles+=1
 finally:reset()
assert bad_profiles>=1,'No body-relative negative case exercised'
# Fail closed when anyone changes the guard itself, including original bones.
for n,label,attr,newvalue in [(names['Elbow'],controls.ROT,'mute',True),
 (names['Wrist'],controls.ROT,'max_y',.25),('lowerarm_l',controls.ROT,'max_x',.25),
 ('hand_l',controls.LOC,'max_x',.25),(names['Forearm'],controls.SCALE,'max_y',1.2)]:
 c=rig.pose.bones[n].constraints[label];old=getattr(c,attr);setattr(c,attr,newvalue)
 try:tests.append(expect_reject(n+' '+attr,lambda:controls.set_pose(rig,setup,**meta['controls'])))
 finally:setattr(c,attr,old)
for n in [names['Elbow'],'hand_l']:
 pb=rig.pose.bones[n];old=pb.rotation_mode;pb.rotation_mode='QUATERNION'
 try:tests.append(expect_reject(n+' quaternion bypass',lambda:controls.set_pose(rig,setup,**meta['controls'])))
 finally:pb.rotation_mode=old
reset();controls.validate(rig,setup)
# A direct old deform-bone write cannot bend/translate/stretch the arm anymore.
blocked={}
for n in ['upperarm_l','lowerarm_l','hand_l']:
 pb=rig.pose.bones[n];old=pb.matrix_basis.copy()
 pb.location=(.2,-.3,.1);pb.rotation_euler=(2,-1,1.5);pb.scale=(1.6,.4,2)
 bpy.context.view_layer.update()
 e=max(abs(M[i][j]-rig.pose.bones[k].matrix[i][j]) for k,M in baseline.items() for i in range(4) for j in range(4))
 assert e<3e-6,(n,'raw old bone bypassed native control',e);blocked[n]=e
 pb.matrix_basis=old;bpy.context.view_layer.update()
reset()
# Raw controller edits are also constrained by native Blender constraints.
def effective(n):
 pb=rig.pose.bones[n];pr=pb.parent.bone.matrix_local;pp=pb.parent.matrix
 return (pr.inverted()@pb.bone.matrix_local).inverted()@pp.inverted()@pb.matrix
clamps={}
for key,value in [('Elbow',(math.radians(-60),1,1)),('Wrist',(0,1,0)),('Forearm',(1,2,1))]:
 pb=rig.pose.bones[names[key]];pb.rotation_euler=value;pb.location=(.1,.2,.3);pb.scale=(2,.5,3)
 bpy.context.view_layer.update();M=effective(pb.name);rot=M.to_euler('XYZ');scale=M.to_scale()
 assert M.translation.length<3e-6 and max(abs(s-1) for s in scale)<3e-6
 lo,hi=controls.BOUNDS[key]
 if key=='Elbow':lo=(lo[0]-setup['neutral_flex_deg'],0,0);hi=(hi[0]-setup['neutral_flex_deg'],0,0)
 degrees=[math.degrees(v) for v in rot]
 assert all(a-1e-3<=v<=b+1e-3 for a,b,v in zip(lo,hi,degrees)),(key,degrees)
 clamps[key]=degrees;reset()
# A known lower-arm hinge fixture changes only flex; it must never reverse
# direction, wander off-plane, or change either segment length.
fixtures=[];lengths=None
for flex in [25,60,90]:
 controls.set_pose(rig,setup,shoulder=(0,0,0),flex=flex,forearm=0,wrist=(0,0,0))
 S=rig.pose.bones['upperarm_l'].head;E=rig.pose.bones['lowerarm_l'].head;Q=rig.pose.bones['hand_l'].head
 H=rig.pose.bones[names['Elbow']].matrix.col[0].to_3d().normalized();u=E-S;f=Q-E
 signed=math.degrees(math.atan2(H.dot(u.cross(f)),u.dot(f)))
 distances=(u.length,f.length)
 if lengths is None:lengths=distances
 assert max(abs(a-b) for a,b in zip(lengths,distances))<2e-6
 assert abs(signed-flex)<.001 and abs(f.normalized().dot(H))<1e-5
 fixtures.append({'requested_flex_deg':flex,'measured_signed_flex_deg':signed,'segment_lengths_m':distances})
reset()
# Distal rotation must move actual glove/bracer surfaces, not merely a label.
movement={};base_surface={n:gk.world_mesh(bpy.data.objects[n])[0] for n in ['Lord_Nordwar_Glove_L','Lord_Varangian_Bracer_L']}
for delta in [-5,5]:
 controls.set_pose(rig,setup,**(meta['controls']|{'forearm':meta['controls']['forearm']+delta}))
 movement[str(delta)]={n:float(np.max(np.abs(gk.world_mesh(bpy.data.objects[n])[0]-co))) for n,co in base_surface.items()}
 assert all(v>.001 for v in movement[str(delta)].values())
reset();controls.validate(rig,setup);controls.profile(rig,setup)
crossings=contacts();assert all(c==0 for s in crossings.values() for c in s.values())
report={'candidate_sha256':meta['candidate_sha256'],'verification_script_sha256':sha(__file__),
 'body_profile':profile,'palm_target_error_m':error,'shaft_width_angle_deg':angle,'palm_normal_world':list(normal),
 'raw_geometry_uv_preserved':len(data['raw_geometry_uv']),'material_graphs_preserved':len(data['protected']['materials']),
 'prior_actions_preserved_as_key_data':len(data['protected']['actions']),'original_finger_local_transforms_preserved':True,
 'api_rejections':tests,'raw_original_bone_writes_blocked_max_matrix_error':blocked,
 'native_control_clamping':clamps,'pure_hinge_fixtures':fixtures,'actual_distal_surface_response_m':movement,
 'body_surface_crossing_pairs':crossings,'scenes_saved_by_audit':False,'author_review':'pending',
 'scope':'one static left-arm candidate; other limbs, old-action migration and closed grasp remain outside this verification'}
# Independently reopen neutral to check the actual rigid glove region.
bpy.ops.wm.open_mainfile(filepath=str(HERE/'Lord_R7_Arm_Control_Neutral.blend'))
neutral=gk.world_mesh(bpy.data.objects['Lord_Nordwar_Glove_L'])[0][finger]
delta=rig_M@hand_M@Matrix(setup['neutral_matrices']['hand_l']).inverted()@rig_M.inverted()
expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(v)))) for v in neutral])
report['rigid_palm_finger_region_vertices']=len(finger)
report['fresh_neutral_rigid_shape_error_m']=float(np.max(np.abs(expected-finger_surface)))
assert report['fresh_neutral_rigid_shape_error_m']<2e-5
# Fresh immutable R5 comparison, rather than trusting stored preservation flags.
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));source_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for n,M in rest.items():assert max(abs(M[i][j]-source_rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-6,n
report['original_bind_frames_preserved']=len(rest)
report['unchanged_evaluated_surface_error_m']={n:float(np.max(np.abs(co-gk.world_mesh(bpy.data.objects[n])[0]))) for n,co in visible.items()}
assert max(report['unchanged_evaluated_surface_error_m'].values())<3e-6
assert max(abs(weapon_M[i][j]-bpy.data.objects['Lord_Drawn_Spathion'].matrix_world[i][j]) for i in range(4) for j in range(4))<2e-6
weight_error=0
for n,candidate in weights.items():
 source=skin_weights(bpy.data.objects[n]);assert len(candidate)==len(source)
 for a,b in zip(candidate,source):
  e=max((abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b)),default=0);weight_error=max(weight_error,e)
  assert e<2e-6,(n,e,'original forearm weights were not conserved')
report['original_weight_conservation_max_error']=weight_error
# The author's known R6 failure must fail the new body-relative profile.
negative=ART/'lord/animation_review/guard_r6_left_overhand/Lord_Guard_R6_Left_Overhand.blend'
bpy.ops.wm.open_mainfile(filepath=str(negative));r6=bpy.data.objects['Shared_Humanoid_CC0_Rig']
S=r6.pose.bones['upperarm_l'].head;E=r6.pose.bones['lowerarm_l'].head
up=(r6.pose.bones['Head'].head-r6.pose.bones['pelvis'].head).normalized()
below=(S-E).dot(up);elevation=math.degrees((E-S).normalized().angle(-up))
assert below<setup['guard_profile']['elbow_below_shoulder_m'] and elevation>setup['guard_profile']['upperarm_from_down_deg']
report['author_rejected_R6_negative_case']={'sha256':sha(negative),'elbow_below_shoulder_m':below,
 'upper_arm_from_down_deg':elevation,'new_profile_rejects':True}
(HERE/'verification.json').write_text(json.dumps(report,indent=2))
print('## R7 fresh verification',json.dumps(report),flush=True)
