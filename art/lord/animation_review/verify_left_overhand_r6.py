"""Fresh-reopen R6 preservation, palm-face and actual articulation diagnostics."""
from pathlib import Path
p=Path(__file__).with_name('left_overhand_r6.py')
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
meta=json.loads((OUT/'manifest.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256'] and sha(SOURCE)==SOURCE_SHA
assert sha(p)==meta['script_sha256'] and sha(R5_RECIPE)==meta['fitting_helper_sha256']
preserved(meta)
changed={}
for n,record in meta['forearm_skin'].items():
 obj=bpy.data.objects[n];current=skin_weights(obj)
 assert current==[[tuple(pair) for pair in v] for v in record['candidate_weights']],n
 for before,after in zip(record['source_weights'],current):
  original=dict(before);new=dict(after);helper=new.pop(TWIST,0)
  new['lowerarm_l']=new.get('lowerarm_l',0)+helper
  # Zero entries introduced by native weight transfer are harmless.
  keys=set(original)|set(new)
  assert max((abs(original.get(k,0)-new.get(k,0)) for k in keys),default=0)<2e-6,(n,before,after)
  assert abs(sum(new.values())-sum(original.values()))<2e-6,n
 changed[n]=record['changed_vertices']
pb=rig.pose.bones[TWIST];guard=pb.constraints.get('R6 isolated forearm pronation bound')
assert guard and not guard.mute and guard.influence==1 and guard.owner_space=='LOCAL'
assert guard.use_limit_x and guard.use_limit_y and guard.use_limit_z
assert guard.min_x==guard.max_x==guard.min_z==guard.max_z==0
assert abs(guard.min_y+math.pi/2)<1e-6 and abs(guard.max_y-math.pi/2)<1e-6
assert pb.rotation_mode=='XYZ' and abs(pb.rotation_euler.x)<1e-6 and abs(pb.rotation_euler.z)<1e-6
assert abs(math.degrees(pb.rotation_euler.y))<=90
assert rig.data.bones[TWIST].parent.name=='lowerarm_l' and rig.data.bones['hand_l'].parent.name==TWIST
for kind,label,value in [('LIMIT_LOCATION','R6 no helper translation',0),('LIMIT_SCALE','R6 no helper stretch',1)]:
 c=pb.constraints.get(label)
 assert c and c.type==kind and not c.mute and c.influence==1 and c.owner_space=='LOCAL'
 for axis in 'xyz':
  assert getattr(c,'use_min_'+axis) and getattr(c,'use_max_'+axis)
  assert getattr(c,'min_'+axis)==getattr(c,'max_'+axis)==value
entry=meta['left_palm'];upper=rig.pose.bones['upperarm_l'];lower=rig.pose.bones['lowerarm_l'];hand=rig.pose.bones['hand_l']
L=(hand.head-lower.head).normalized();U=(lower.head-upper.head).normalized()
D=(hand.matrix.to_3x3()@Vector(entry['glove_long_axis_hand_local'])).normalized()
W=(hand.matrix.to_3x3()@Vector(entry['glove_width_axis_hand_local'])).normalized()
neutral=(pb.matrix.to_quaternion()@Vector(entry['source_width_axis_lowerarm_local'])).normalized()
neutral-=L*neutral.dot(L);neutral.normalize();cross_width=W-L*W.dot(L);cross_width.normalize()
bend=math.degrees(D.angle(L));wrist_roll=math.degrees(math.atan2(L.dot(neutral.cross(cross_width)),neutral.dot(cross_width)))
assert bend<=8.001 and abs(wrist_roll)<=1e-3,(bend,wrist_roll)
helper_axis=(pb.tail-pb.head).normalized()
assert helper_axis.dot(L)>.9999999,('distal helper must share the actual forearm axis',list(helper_axis),list(L))
assert rig.pose.bones['hand_l'].location.length<2e-6,'No compensating wrist translation'
expected=orient(lower,L,U.cross(L).normalized());difference=lower.matrix.to_quaternion().rotation_difference(expected).angle
difference=min(difference,2*math.pi-difference);assert difference<1e-4
palm=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(entry['palm_bone_local_m']))
error=(palm-Vector(entry['target_palm_world_m'])).length;assert error<1e-4
world_d=bindings.height_direction(palm,rig.matrix_world.to_3x3()@D)
world_w=bindings.height_direction(palm,rig.matrix_world.to_3x3()@W)
normal=world_d.cross(world_w).normalized()
assert normal.z<-.50,('complaint-specific palm facing test',list(normal))
crossings=contacts();assert all(count==0 for side in crossings.values() for count in side.values()),crossings
rest={n:[list(row) for row in b.matrix_local] for n,b in rig.data.bones.items() if n!=TWIST}
unchanged_names=['Lord_Nordwar_Glove_R','Lord_Varangian_Bracer_R','Lord_Drawn_Spathion','Lord_R14_Lamellar_Torso','Lord_R43_Settled_Cape']
visible={n:gk.world_mesh(bpy.data.objects[n])[0] for n in unchanged_names}
report={'candidate_sha256':meta['candidate_sha256'],'left_glove_axis_to_forearm_deg':bend,
        'residual_wrist_axial_rotation_deg':wrist_roll,'distal_forearm_rotation_deg':math.degrees(pb.rotation_euler.y),
        'whole_lowerarm_off_hinge_rotation_deg':math.degrees(difference),'palm_target_error_m':error,
        'left_palm_normal_world':list(normal),'body_surface_crossing_pairs':crossings,
        'raw_coordinates_faces_uv_preserved':len(meta['raw_geometry_uv']),
        'original_material_graphs_preserved':len(meta['protected']['materials']),
        'source_actions_preserved_as_data':len(meta['protected']['actions']),
        'other_local_joints_including_original_fingers_preserved':True,
        'forearm_vertex_weight_changes':changed,'source_weight_totals_and_other_groups_preserved':True,
        'scope':'one static layout and left forearm helper; not a full anatomy/rig/motion or closed-grasp certification',
        'author_review':'pending','runtime_sprites_installation':'none'}
# Read the original source after recording candidate results. This process is
# read-only: it does not save either source or diagnostic changes.
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));source_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
for n,M in rest.items():
 assert max(abs(M[i][j]-source_rig.data.bones[n].matrix_local[i][j]) for i in range(4) for j in range(4))<2e-6,n
report['original_bone_rest_frames_preserved']=len(rest)
report['unchanged_evaluated_mesh_max_error_m']={n:float(np.max(np.abs(points-gk.world_mesh(bpy.data.objects[n])[0]))) for n,points in visible.items()}
assert max(report['unchanged_evaluated_mesh_max_error_m'].values())<2e-6
old_entry=R5['palms']['l'];old_hand=source_rig.pose.bones['hand_l']
old_palm=bindings.forward_height(source_rig.matrix_world@old_hand.matrix@Vector(old_entry['palm_bone_local_m']))
old_d=bindings.height_direction(old_palm,source_rig.matrix_world.to_3x3()@old_hand.matrix.to_3x3()@Vector(old_entry['glove_long_axis_hand_local']))
old_w=bindings.height_direction(old_palm,source_rig.matrix_world.to_3x3()@old_hand.matrix.to_3x3()@Vector(old_entry['glove_width_axis_hand_local']))
old_normal=old_d.cross(old_w).normalized();assert old_normal.z>.5
report['rejected_R5_palm_normal_world']=list(old_normal)
report['complaint_specific_negative_case_R5_rejected']=True
(OUT/'pose_checks.json').write_text(json.dumps(report,indent=2))
print('## Fresh left overhand checks',json.dumps(report),flush=True)
