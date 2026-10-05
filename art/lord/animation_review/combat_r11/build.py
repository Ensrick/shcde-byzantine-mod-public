"""Equip the planted combat stance through intact, bounded native arm chains."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;R8=ROOT.parent/'fists_r8/aligned';sys.path.insert(0,str(R8))
import left_controls as lc,right_controls as rc
data=json.loads((HERE/'channel_calibration.json').read_text());fits=json.loads((HERE/'fit.json').read_text());body=json.loads((ROOT/'body_manifest.json').read_text())
assert sha(bpy.data.filepath)==data['body_sha256']==body['body_sha256']
for p,h in data['scripts_sha256'].items():assert sha(p)==h
protected=body['protected'];source=np.load(ROOT/'source_surfaces.npz')
original=rig.animation_data.action;original.use_fake_user=True;draft=original.copy();draft.name='Lord_R11_Combat_Stance_'+MODE;draft.use_fake_user=True;ac.play(rig,draft)
allowed=set(body['allowed_body_joints']);arm_names=set()
for s,c in data['arms'].items():arm_names.update(c['setup']['names'].values());arm_names.update(['upperarm_'+s,'lowerarm_'+s,'hand_'+s])
allowed.update(arm_names)
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in arm_names):ac.channelbag(draft).fcurves.remove(fc)
weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.matrix_world=Matrix(data['weapon_world_matrix']);bpy.context.view_layer.update()
profiles={};fk={};errors={};shape={}
for s,module in [('l',lc),('r',rc)]:
 c=data['arms'][s];fit=fits[s];assert fit['position_error_m']<.002 and fit['shaft_width_angle_deg']<5
 profiles[s]=module.set_pose(rig,c['setup'],**fit['controls'])
 fk[s]=max(max(abs(M[i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n,M in fit['expected_matrices'].items());assert fk[s]<5e-6
 point=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']))
 errors[s]=(point-Vector(c['desired_palm_world'])).length;assert errors[s]<.002
 for n in c['setup']['names'].values():
  for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=96)
bpy.context.view_layer.update();arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms)
for s,c in data['arms'].items():
 delta=rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Matrix(data['source_hand_matrices'][s]).inverted()@rig.matrix_world.inverted()
 ids=data['native_hands'][s]['vertices'];assert len(ids)>700
 expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(source[arms.name][i])))) for i in ids])
 shape[s]=float(np.max(np.abs(co[ids]-expected)));assert shape[s]<2e-5
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in allowed)
target=HERE/'Lord_R11_Combat_Stance.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
scripts={**data['scripts_sha256'],**{str(p):sha(p) for p in [F,ROOT/'fit.py',ROOT.parent/'tilted_guard_r5.py',ROOT.parent/'build_guard_r3.py',Path(bindings.__file__),Path(gk.__file__),Path(ac.__file__)]}}
meta={'source_sha256':data['source_sha256'],'body_sha256':data['body_sha256'],'candidate_sha256':sha(target),
 'protected':protected,'allowed_joints':sorted(allowed),'arm_profiles':profiles,'independent_fk_error':fk,
 'target_palm_error_m':errors,'native_fist_shape_error_m':shape,'native_hands':data['native_hands'],
 'weapon_world_matrix':data['weapon_world_matrix'],'original_fingers_preserved':True,'legs':body['legs'],'body_turn':body['body_turn'],'previous_r10_sha256':body['previous_r10_sha256'],
 'dependent_static_objects':body['dependent_static_objects'],'option':data['option'],'scripts_sha256':scripts,
 'status':'single static combat stance; fresh saved checks and author review pending','author_review':'pending','game_installation':'none'}
(HERE/'manifest.json').write_text(json.dumps(meta,indent=2))
print('## Combat stance saved',json.dumps({k:meta[k] for k in ['candidate_sha256','arm_profiles','target_palm_error_m','native_fist_shape_error_m','option']}),flush=True)
