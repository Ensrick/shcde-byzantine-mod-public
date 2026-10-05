"""Save only the raised overhead preparation with intact fists and current outfit."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;R8=ROOT.parent/'fists_r8/aligned';sys.path.insert(0,str(R8));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls
data=json.loads((HERE/'channel_calibration.json').read_text());fits=json.loads((HERE/'fit.json').read_text());assert sha(bpy.data.filepath)==data['source_sha256']
protected=data['protected'];source=np.load(ROOT/'source_surfaces.npz')
original=rig.animation_data.action;original.use_fake_user=True;draft=original.copy();draft.name='Lord_R13_Overhead_Preparation_'+MODE;draft.use_fake_user=True;ac.play(rig,draft)
allowed=set()
for side,c in data['arms'].items():allowed.update(c['setup']['names'].values());allowed.update([part+'_'+side for part in ['upperarm','lowerarm','hand']])
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{name}"]') for name in allowed):ac.channelbag(draft).fcurves.remove(fc)
weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.matrix_world=Matrix(data['weapon_world_matrix']);bpy.context.view_layer.update()
profiles={};fk={};errors={};shape={};arms=bpy.data.objects['Male_Peasant_Arms']
for side,module in [('l',lc),('r',rc)]:
 c=data['arms'][side];fit=fits[side];controls.configure(module,rig,c['setup'],apply=True)
 profiles[side]=module.set_pose(rig,c['setup'],**fit['controls'])
 fk[side]=max(max(abs(Matrix(M)[i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n,M in fit['expected_matrices'].items());assert fk[side]<5e-6
 point=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+side].matrix@Vector(c['palm_hand_local_m']))
 errors[side]=(point-Vector(c['desired_palm_world'])).length;assert errors[side]<.002
 for name in c['setup']['names'].values():
  for prop in ['location','rotation_euler','scale']:rig.pose.bones[name].keyframe_insert(prop,frame=96)
bpy.context.scene.frame_set(96);bpy.context.view_layer.update();co,_=gk.world_mesh(arms)
for side,c in data['arms'].items():
 delta=rig.matrix_world@rig.pose.bones['hand_'+side].matrix@Matrix(data['source_hand_matrices'][side]).inverted()@rig.matrix_world.inverted()
 ids=data['native_hands'][side]['vertices'];assert len(ids)>700
 expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(source[arms.name][i])))) for i in ids])
 shape[side]=float(np.max(np.abs(co[ids]-expected)));assert shape[side]<2e-5
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in allowed)
target=HERE/'Lord_R13_Overhead_Preparation.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
scripts={str(p):sha(p) for p in [F,ROOT/'controls.py',ROOT/'fit.py',ROOT/'prepare.py',R8/'left_controls.py',R8/'right_controls.py',Path(bindings.__file__),Path(gk.__file__)]}
meta={'source_sha256':data['source_sha256'],'candidate_sha256':sha(target),'protected':protected,'allowed_joints':sorted(allowed),'arm_profiles':profiles,
 'independent_fk_error':fk,'target_palm_error_m':errors,'native_fist_shape_error_m':shape,'native_hands':data['native_hands'],
 'weapon_world_matrix':data['weapon_world_matrix'],'option':data['option'],'scripts_sha256':scripts,'action':draft.name,
 'status':'static overhead preparation; fresh saved checks and author review pending','author_review':'pending','game_installation':'none',
 'scope':'right hand moves 270mm toward left along unchanged shaft; coordinated full arm chains; no transition, strike or recovery'}
(HERE/'manifest.json').write_text(json.dumps(meta,indent=2));print('## Overhead preparation saved',json.dumps({k:meta[k] for k in ['candidate_sha256','arm_profiles','target_palm_error_m','native_fist_shape_error_m']}),flush=True)
