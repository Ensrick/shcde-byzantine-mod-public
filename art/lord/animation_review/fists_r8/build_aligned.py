"""Restore native closed fists and apply bounded, full arm-chain grip alignment."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);HERE=F.parent/'aligned';sys.path.insert(0,str(HERE))
import left_controls as lc,right_controls as rc
data=json.loads((HERE/'channel_calibration.json').read_text())
fits=json.loads((HERE/'fit_channel_probe.json').read_text())['arms'] if MODE=='probe' else json.loads((HERE/'fit.json').read_text())
assert sha(bpy.data.filepath)==data['neutral_sha256']
protected=snapshot();source_weapon=[list(r) for r in bpy.data.objects['Lord_Drawn_Spathion'].matrix_world]
bpy.data.objects['Lord_Drawn_Spathion'].location+=Vector(data['weapon_translation_world_m']);bpy.context.view_layer.update()
weapon=[list(r) for r in bpy.data.objects['Lord_Drawn_Spathion'].matrix_world]
original=json.loads((F.parent/'manifest.json').read_text())
arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms)
groupnames={g.index:g.name for g in arms.vertex_groups};rigid_hands={}
for s,d in original['native_hands'].items():
 ids=[i for i in d['vertices'] if sum(g.weight for g in arms.data.vertices[i].groups if groupnames[g.group].endswith('_'+s) and groupnames[g.group].startswith(('hand_','thumb_','index_','middle_','ring_','pinky_')))>.9999]
 assert len(ids)>700
 rigid_hands[s]={'vertices':ids,'wrist_transition_vertices_excluded':len(d['vertices'])-len(ids)}
neutral={s:co[d['vertices']].copy() for s,d in rigid_hands.items()}
np.savez_compressed(HERE/'native_neutral_fist_surfaces.npz',**neutral)
# The right calibration uses a different local source frame. Its actual body
# profile remains identical to the left; update only this controller's box.
pb=rig.pose.bones[data['arms']['r']['setup']['names']['Shoulder']]
c=pb.constraints[rc.ROT]
for axis,a,b in zip('xyz',*rc.BOUNDS['Shoulder']):setattr(c,'min_'+axis,math.radians(a));setattr(c,'max_'+axis,math.radians(b))
pb.lock_rotation=tuple(a==b for a,b in zip(*rc.BOUNDS['Shoulder']))
profiles={};fk_errors={};shape={};targets={}
for s,module in [('l',lc),('r',rc)]:
 cal=data['arms'][s];fit=fits[s]
 assert fit['position_error_m']<(.006 if MODE=='probe' else .002) and fit['shaft_width_angle_deg']<5
 profiles[s]=module.set_pose(rig,cal['setup'],**fit['controls'])
 fk_errors[s]=max(max(abs(M[i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n,M in fit['expected_matrices'].items())
 assert fk_errors[s]<5e-6,('independent full-chain FK mismatch',s,fk_errors[s])
 hand=rig.pose.bones['hand_'+s]
 point=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(cal['palm_hand_local_m']))
 targets[s]=(point-Vector(cal['desired_palm_world'])).length;assert targets[s]<(.006 if MODE=='probe' else .002)
 for n in cal['setup']['names'].values():
  pb=rig.pose.bones[n]
  for prop in ['location','rotation_euler','scale']:pb.keyframe_insert(prop,frame=96)
bpy.context.view_layer.update();co,_=gk.world_mesh(arms)
for s,cal in data['arms'].items():
 hand=rig.pose.bones['hand_'+s]
 delta=rig.matrix_world@hand.matrix@Matrix(cal['setup']['neutral_matrices']['hand_'+s]).inverted()@rig.matrix_world.inverted()
 expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(v)))) for v in neutral[s]])
 actual=co[rigid_hands[s]['vertices']]
 shape[s]=float(np.max(np.abs(actual-expected)));assert shape[s]<2e-5,('native fist deformation',s,shape[s])
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert {n:material_hash(bpy.data.materials[n]) for n in protected['materials']}==protected['materials']
assert [list(r) for r in bpy.data.objects['Lord_Drawn_Spathion'].matrix_world]==weapon
original_actions=original['protected']['actions'];assert all(acts()[n]==h for n,h in original_actions.items())
allowed=set()
for s,c in data['arms'].items():allowed.update(c['setup']['names'].values());allowed.update(['upperarm_'+s,'lowerarm_'+s,'hand_'+s])
assert all(joints()[n]==h for n,h in protected['joints'].items() if n not in allowed)
target=HERE/('Lord_R8_Fist_Alignment_Probe.blend' if MODE=='probe' else 'Lord_R8_Closed_Fist_Grip.blend');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
record={'candidate_sha256':sha(target),'neutral_sha256':data['neutral_sha256'],
 'scripts_sha256':{str(p):sha(p) for p in [F,HERE/'left_controls.py',HERE/'right_controls.py',F.parent/'fit_alignment.py',F.parent/'calibrate_channel.py']},
 'protected':protected,'original_actions':original_actions,'original_joint_exceptions':sorted(allowed),
 'weapon_world_matrix':weapon,'source_weapon_world_matrix':source_weapon,'weapon_translation_world_m':data['weapon_translation_world_m'],
 'controls':{s:f['controls'] for s,f in fits.items()},'profiles':profiles,
 'independent_fk_error':fk_errors,'native_fist_shape_error_m':shape,'palm_target_error_m':targets,
 'native_hands':rigid_hands,'cuff_masks':original['cuff_masks'],
 'cause':original['cause'],'finger_pose_and_geometry':'original native curled fists preserved without finger edits',
 'status':'requires fresh grip contact and multi-angle visual review','author_review':'pending','game_installation':'none'}
(HERE/('manifest_probe.json' if MODE=='probe' else 'manifest.json')).write_text(json.dumps(record,indent=2))
print('## Closed native fist alignment saved',json.dumps({k:record[k] for k in ['candidate_sha256','profiles','independent_fk_error','native_fist_shape_error_m','palm_target_error_m']}),flush=True)
