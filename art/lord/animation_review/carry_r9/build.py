"""Lower the accepted fists through complete guarded arm chains; preserve art."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);HERE=F.parent/MODE;R8=F.parent.parent/'fists_r8/aligned';sys.path.insert(0,str(R8))
import left_controls as lc,right_controls as rc
data=json.loads((HERE/'channel_calibration.json').read_text());fits=json.loads((HERE/'fit.json').read_text())
assert sha(bpy.data.filepath)==data['source_sha256']
for p,h in data['scripts_sha256'].items():assert sha(p)==h
protected=snapshot();assert protected==data['protected']
source=np.load(F.parent/'source_arm_surfaces.npz')
original=rig.animation_data.action;original.use_fake_user=True
draft=original.copy();draft.name='Lord_R9_Lower_Carry_'+MODE;draft.use_fake_user=True;ac.play(rig,draft)
allowed=set()
for s,c in data['arms'].items():allowed.update(c['setup']['names'].values());allowed.update(['upperarm_'+s,'lowerarm_'+s,'hand_'+s])
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in allowed):ac.channelbag(draft).fcurves.remove(fc)
weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.matrix_world=Matrix(data['weapon_world_matrix'])
bpy.context.view_layer.update();profiles={};fk={};target_errors={};shape={}
for s,module in [('l',lc),('r',rc)]:
 c=data['arms'][s];fit=fits[s];assert fit['position_error_m']<.002 and fit['shaft_width_angle_deg']<5
 profiles[s]=module.set_pose(rig,c['setup'],**fit['controls'])
 fk[s]=max(max(abs(M[i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n,M in fit['expected_matrices'].items());assert fk[s]<5e-6
 hand=rig.pose.bones['hand_'+s];point=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(c['palm_hand_local_m']))
 target_errors[s]=(point-Vector(c['desired_palm_world'])).length;assert target_errors[s]<.002
 for n in c['setup']['names'].values():
  for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=96)
bpy.context.view_layer.update();arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms)
for s,c in data['arms'].items():
 delta=rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Matrix(data['source_hand_matrices'][s]).inverted()@rig.matrix_world.inverted()
 ids=data['native_hands'][s]['vertices'];expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(source[arms.name][i])))) for i in ids])
 shape[s]=float(np.max(np.abs(co[ids]-expected)));assert shape[s]<2e-5,('fist shape changed',s,shape[s])
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert {n:material_hash(bpy.data.materials[n]) for n in protected['materials']}==protected['materials']
assert all(acts()[n]==h for n,h in protected['actions'].items())
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in allowed)
target=HERE/'Lord_R9_Lowered_Carry.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
meta={'source_sha256':data['source_sha256'],'candidate_sha256':sha(target),'protected':protected,
 'allowed_joints':sorted(allowed),'profiles':profiles,'controls':{s:x['controls'] for s,x in fits.items()},
 'independent_fk_error':fk,'target_palm_error_m':target_errors,'native_fist_shape_error_m':shape,
 'weapon_world_matrix':data['weapon_world_matrix'],'source_weapon_world_matrix':data['source_weapon_world_matrix'],
 'native_hands':data['native_hands'],'original_fingers_preserved':True,'option':MODE,
 'scripts_sha256':{str(p):sha(p) for p in [F,F.parent/'prepare.py',F.parent/'fit.py',R8/'left_controls.py',R8/'right_controls.py',F.parent.parent/'fists_r8/fit_alignment.py']},
 'status':'requires independent reopen/contact and visual review','game_installation':'none','author_review':'pending'}
(HERE/'manifest.json').write_text(json.dumps(meta,indent=2))
print('## Lowered carry saved',json.dumps({k:meta[k] for k in ['option','candidate_sha256','profiles','target_palm_error_m','native_fist_shape_error_m']}),flush=True)
