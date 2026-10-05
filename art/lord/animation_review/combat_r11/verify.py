"""Fresh saved combat-stance checks; numbers do not grant visual approval."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;R8=ROOT.parent/'fists_r8/aligned';sys.path.insert(0,str(R8))
import left_controls as lc,right_controls as rc
meta=json.loads((HERE/'manifest.json').read_text());data=json.loads((HERE/'channel_calibration.json').read_text());body=json.loads((ROOT/'body_manifest.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256']
for p,h in meta['scripts_sha256'].items():assert sha(p)==h
protected=meta['protected'];assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in meta['allowed_joints'])
profiles={};shape={};grips={};arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms);source=np.load(ROOT/'source_surfaces.npz')
for s,module in [('l',lc),('r',rc)]:
 c=data['arms'][s];module.validate(rig,c['setup']);profiles[s]=module.profile(rig,c['setup'])
 hand=rig.pose.bones['hand_'+s];point=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(c['palm_hand_local_m']))
 error=(point-Vector(c['desired_palm_world'])).length;assert error<.002
 delta=rig.matrix_world@hand.matrix@Matrix(data['source_hand_matrices'][s]).inverted()@rig.matrix_world.inverted()
 ids=meta['native_hands'][s]['vertices'];assert len(ids)>700
 expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(source[arms.name][i])))) for i in ids])
 shape[s]=float(np.max(np.abs(co[ids]-expected)));assert shape[s]<2e-5
 width=bindings.height_direction(point,rig.matrix_world.to_3x3()@hand.matrix.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
 axis_error=math.degrees(width.angle(Vector(c['desired_channel_world'])));assert axis_error<5
 grips[s]={'palm_target_error_m':error,'native_fist_vertices':len(ids),'shaft_channel_angle_deg':axis_error}
weapon=bpy.data.objects['Lord_Drawn_Spathion'];W=weapon.matrix_world
matrix_error=max(abs(W[i][j]-meta['weapon_world_matrix'][i][j]) for i in range(4) for j in range(4));assert matrix_error<2e-6
tree=gk.world_bvh(weapon);shaft=W.col[2].to_3d().normalized();names={g.index:g.name for g in arms.vertex_groups}
for s,c in data['arms'].items():
 center=W@Vector((0,0,c['shaft_grip_local_z']));wrist=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].head)
 vector=wrist-center;clearance=(vector-shaft*vector.dot(shaft)).length;assert clearance>.040
 grips[s]['wrist_to_shaft_axis_m']=clearance;digits={}
 for d in ['index','middle','ring','pinky','thumb']:
  ids=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(d+'_') and names[g.group].endswith('_'+s))>.5];assert len(ids)>20
  distances=[]
  for i in ids:
   q=Vector(co[i]);hit=tree.find_nearest(q);distances.append((q-hit[0]).dot(hit[1]))
  digits[d]={'nearest_absolute_gap_m':min(abs(v) for v in distances),'deepest_signed_distance_m':min(distances)}
 assert all(v['nearest_absolute_gap_m']<.008 for v in digits.values()),('lost finger/haft proximity',s,digits)
 grips[s]['digits']=digits
body_checks={}
for key,n in [('pelvis','pelvis'),('chest','spine_03')]:
 expected=Matrix(meta['body_turn'][key+'_after']);actual=rig.pose.bones[n].matrix
 error=max(abs(actual[i][j]-expected[i][j]) for i in range(4) for j in range(4));assert error<2e-6
 before=Matrix(meta['body_turn'][key+'_before']);q=actual.to_quaternion()@before.to_quaternion().inverted()
 angle=math.degrees(q.angle);angle=min(angle,360-angle)
 body_checks[key]={'recorded_matrix_error':error,'world_rotation_change_deg':angle}
inspection=json.loads((ROOT.parent/'combat_r10/source_inspection.json').read_text());assert inspection['source_sha256']==meta['source_sha256']
old_head=Matrix(inspection['bones']['Head']['pose']).to_quaternion();new_head=rig.pose.bones['Head'].matrix.to_quaternion()
head_error=math.degrees(old_head.rotation_difference(new_head).angle);head_error=min(head_error,360-head_error);assert head_error<.01
body_checks['head_world_rotation_error_deg']=head_error
legs={}
for s in 'lr':
 up=rig.pose.bones['thigh_'+s];low=rig.pose.bones['calf_'+s];foot=rig.pose.bones['foot_'+s]
 ankle_error=(foot.head-Vector(body['legs'][s]['ankle'])).length;assert ankle_error<2e-6
 U=(low.head-up.head).normalized();L=(foot.head-low.head).normalized()
 rb=rig.data.bones;ru=(rb['calf_'+s].head_local-rb['thigh_'+s].head_local).normalized();rl=(rb['foot_'+s].head_local-rb['calf_'+s].head_local).normalized()
 rest_h=ru.cross(rl).normalized();H=(up.matrix.to_quaternion()@rb[up.name].matrix_local.to_quaternion().inverted())@rest_h
 flex=math.atan2(H.dot(U.cross(L)),U.dot(L));assert math.radians(5)<flex<math.radians(40)
 expected=Quaternion(H,flex-ru.angle(rl))@up.matrix.to_quaternion()@rb[up.name].matrix_local.to_quaternion().inverted()@rb[low.name].matrix_local.to_quaternion()
 hinge_error=math.degrees(expected.rotation_difference(low.matrix.to_quaternion()).angle);hinge_error=min(hinge_error,360-hinge_error);assert hinge_error<.01
 upper_error=abs((low.head-up.head).length-body['legs'][s]['upper_length_m']);lower_error=abs((foot.head-low.head).length-body['legs'][s]['lower_length_m']);assert max(upper_error,lower_error)<2e-6
 boot=bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()];points,tris=gk.world_mesh(boot)
 min_z=float(points[:,2].min());assert abs(min_z-bindings.FLOOR)<.001
 centers=points[tris].mean(1);normals=np.cross(points[tris[:,1]]-points[tris[:,0]],points[tris[:,2]]-points[tris[:,0]])
 lengths=np.linalg.norm(normals,axis=1);normals/=np.maximum(lengths[:,None],1e-12)
 sole=(centers[:,2]<.065)&(normals[:,2]<-.60);assert sole.sum()>3
 # Heel support and lateral slope are separate from the single lowest point.
 heel=sole&(centers[:,1]>np.quantile(centers[sole,1],.55));assert heel.sum()>3
 p=centers[heel];weights=lengths[heel];plane=np.linalg.lstsq(np.c_[p[:,:2],np.ones(len(p))]*weights[:,None]**.5,p[:,2]*weights**.5,rcond=None)[0]
 sole_ids=np.unique(tris[sole]);heel_ids=np.unique(tris[heel]);heel_z=float(points[heel_ids,2].min())
 assert heel_z-bindings.FLOOR<.012,('heel support gap',s,heel_z)
 assert abs(math.degrees(math.atan(float(plane[0]))))<3,('heel roll',s,plane)
 legs[s]={'ankle_target_error_m':ankle_error,'knee_flex_deg':math.degrees(flex),'pure_hinge_orientation_error_deg':hinge_error,'bone_length_errors_m':[upper_error,lower_error],
 'sole_min_z_m':min_z,'sole_triangles':int(sole.sum()),'heel_triangles':int(heel.sum()),'heel_min_z_m':heel_z,'heel_lateral_slope_deg':math.degrees(math.atan(float(plane[0])))}
def contacts():
 out={}
 for target in ['Lord_R14_Lamellar_Torso','Lord_R25_AsImported_Donor_Skirt','Male_Peasant_Body','Male_Peasant_Legs','Lord_R43_Settled_Cape']:
  b=gk.world_bvh(bpy.data.objects[target]);out[target]={}
  for n in ['Lord_Drawn_Spathion','Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R','Lord_Nordwar_Glove_L','Lord_Nordwar_Glove_R','Lord_Guard_R3_Bound_Sleeve_L','Lord_Guard_R3_Bound_Sleeve_R']:
   out[target][n]=len(gk.world_bvh(bpy.data.objects[n]).overlap(b))
 return out
candidate_contacts=contacts()
assert all(candidate_contacts[n]['Lord_Drawn_Spathion']==0 for n in candidate_contacts),('mace/body or cloak crossing',candidate_contacts)
for n,record in meta['dependent_static_objects'].items():
 assert max(abs(bpy.data.objects[n].matrix_world[i][j]-record['candidate_world'][i][j]) for i in range(4) for j in range(4))<2e-6
report={'candidate_sha256':meta['candidate_sha256'],'verification_script_sha256':sha(F),'profiles':profiles,
 'native_fist_shape_error_m':shape,'grips':grips,'legs':legs,'body_turn_checks':body_checks,'weapon_roundtrip_matrix_error':matrix_error,
 'original_meshes_uv_weights':len(protected['meshes']),'original_materials':len(protected['materials']),'original_actions':len(protected['actions']),
 'candidate_selected_surface_crossings':candidate_contacts,'author_review':'pending','game_installation':'none',
 'coverage':'one static equipped stance: preserved original asset/action/finger data, actual arm profiles/fists, digit proximity, wrist clearance, positive pure knee hinges/lengths, nonempty heel/sole support and selected surface contacts; no motion/cloth/continuous collision certificate'}
source_path=ROOT.parent/'carry_r9/translation/Lord_R9_Lowered_Carry.blend';assert sha(source_path)==meta['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source_path));bpy.context.scene.frame_set(96);report['source_selected_surface_crossings']=contacts()
(HERE/'verification.json').write_text(json.dumps(report,indent=2))
print('## Fresh combat stance checks',json.dumps({k:report[k] for k in ['candidate_sha256','native_fist_shape_error_m','legs','candidate_selected_surface_crossings']}),flush=True)
