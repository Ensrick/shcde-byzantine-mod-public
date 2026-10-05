"""Independent saved-pose checks for the current Lord R5 candidate."""
from pathlib import Path
p=Path(__file__).with_name('tilted_guard_r5.py')
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
meta=json.loads((OUT/'manifest.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256'] and sha(SOURCE)==SOURCE_SHA
assert sha(p)==meta['script_sha256']
for file,h in meta['helpers_sha256'].items():assert sha(file)==h
preserve(meta['protected'])
report={}
for s,entry in meta['palms'].items():
 upper=rig.pose.bones['upperarm_'+s];lower=rig.pose.bones['lowerarm_'+s];hand=rig.pose.bones['hand_'+s]
 L=(hand.head-lower.head).normalized();U=(lower.head-upper.head).normalized()
 D=(hand.matrix.to_3x3()@Vector(entry['glove_long_axis_hand_local'])).normalized()
 W=(hand.matrix.to_3x3()@Vector(entry['glove_width_axis_hand_local'])).normalized()
 neutral=(lower.matrix.to_quaternion()@Vector(entry['source_width_axis_lowerarm_local'])).normalized()
 neutral-=L*neutral.dot(L);neutral.normalize();W-=L*W.dot(L);W.normalize()
 bend=math.degrees(D.angle(L));roll=math.degrees(math.atan2(L.dot(neutral.cross(W)),neutral.dot(W)))
 assert bend<=8.001 and abs(roll)<=45.001,(s,bend,roll)
 expected=orient(lower,L,U.cross(L).normalized())
 difference=lower.matrix.to_quaternion().rotation_difference(expected).angle
 difference=min(difference,2*math.pi-difference)
 assert difference<1e-4,(s,'off-hinge lowerarm rotation',difference)
 palm=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(entry['palm_bone_local_m']))
 assert (palm-Vector(entry['target_palm_world_m'])).length<1e-4
 report[s]={'actual_glove_axis_to_forearm_deg':bend,'glove_pronation_deg':roll,
            'lowerarm_off_hinge_rotation_deg':math.degrees(difference),
            'palm_target_error_m':(palm-Vector(entry['target_palm_world_m'])).length,
            'elbow_flexion_deg':math.degrees(U.angle(L)),
            'elbow_outside_shoulder_m':(1 if s=='l' else -1)*(lower.head.x-upper.head.x)}
crossings=contacts();assert all(n==0 for side in crossings.values() for n in side.values())
result={'candidate_sha256':meta['candidate_sha256'],'checks':report,'body_surface_crossing_pairs':crossings,
        'original_failed_left_bracer_body_pairs':meta['source_body_crossing_pairs']['L']['Lord_Varangian_Bracer_L'],
        'raw_meshes_uv_weights_preserved':len(meta['protected']['meshes']),
        'materials_preserved':len(meta['protected']['materials']),'original_actions_preserved':len(meta['protected']['actions']),
        'non_arm_joints_and_original_finger_local_poses_preserved':True,
        'source_axis_calibration':'source glove primary axes align to forearms; hand-bone +Y differs by 6.67/7.25 degrees',
        'limits_scope':'local static art controls, not an anatomical certification or new automatic animator',
        'unverified':'closed glove grasp, all equipment contacts/containment, moving cloth and full motion',
        'author_review':'pending','sprite_export_installation':'none'}
(OUT/'pose_checks.json').write_text(json.dumps(result,indent=2))
print('## Saved tilted guard checks',json.dumps(result),flush=True)
