"""Apply only the bounded native controls; reject bad fitting or real skin loss."""
from pathlib import Path
R7_FILE=Path(__file__).resolve();p=R7_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R7_FILE);HERE=R7_FILE.parent;sys.path.insert(0,str(HERE));import controls
data=json.loads((HERE/'calibration.json').read_text());setup=data['setup']
assert sha(bpy.data.filepath)==data['neutral_sha256']
for name,h in data['scripts_sha256'].items():assert sha(name)==h
fit=json.loads((HERE/'fit.json').read_text())
assert fit['position_error_m']<.001 and fit['shaft_width_angle_deg']<5
neutral={n:gk.world_mesh(bpy.data.objects[n])[0] for n in ['Lord_Nordwar_Glove_L','Lord_Varangian_Bracer_L','Male_Peasant_Arms','Lord_Guard_R3_Bound_Sleeve_L']}
np.savez_compressed(HERE/'neutral_arm_surfaces.npz',**neutral)
body=controls.set_pose(rig,setup,**fit['controls'])
matrix_error=max(max(abs(M[i][j]-rig.pose.bones[n].matrix[i][j]) for i in range(4) for j in range(4)) for n,M in fit['expected_matrices'].items())
assert matrix_error<4e-6,('independent NumPy FK versus actual native Blender',matrix_error)
hand=rig.pose.bones['hand_l'];point=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(data['palm_hand_local_m']))
assert (point-Vector(data['desired_palm_world'])).length<1e-4
obj=bpy.data.objects['Lord_Nordwar_Glove_L'];co,_=gk.world_mesh(obj)
index=obj.vertex_groups['hand_l'].index;finger=[v.index for v in obj.data.vertices if next((g.weight for g in v.groups if g.group==index),0)>.9999]
assert len(finger)>100
source_hand=Matrix(setup['neutral_matrices']['hand_l']);delta=rig.matrix_world@hand.matrix@source_hand.inverted()@rig.matrix_world.inverted()
expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(neutral[obj.name][i])))) for i in finger])
finger_error=float(np.max(np.abs(co[finger]-expected)));assert finger_error<2e-5,('actual rigid finger/palm shape loss',finger_error)
crossings=contacts();assert all(c==0 for side in crossings.values() for c in side.values()),crossings
for n in setup['names'].values():
 pb=rig.pose.bones[n]
 for prop in ['location','rotation_euler','scale']:pb.keyframe_insert(prop,frame=96)
controls.validate(rig,setup);body=controls.profile(rig,setup)
target=HERE/'Lord_R7_Guarded_Overhand.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
record={'source_sha256':data['source_sha256'],'neutral_sha256':data['neutral_sha256'],'candidate_sha256':sha(target),
 'scripts_sha256':{str(q):sha(q) for q in [Path(__file__),Path(controls.__file__),HERE/'fit.py',HERE/'prepare.py']},
 'controls':fit['controls'],'body_profile':body,'independent_fk_matrix_error':matrix_error,
 'palm_target_error_m':(point-Vector(data['desired_palm_world'])).length,
 'original_rigid_glove_region_vertices':len(finger),'rigid_palm_finger_error_m':finger_error,
 'body_surface_crossing_pairs':crossings,'scope':'left-arm static guarded FK correction; full motion and other limb migration not certified',
 'original_fingers':'local bone transforms and actual rigid palm/finger geometry preserved; source gloves remain open',
 'author_review':'pending','runtime_export_installation':'none'}
(HERE/'manifest.json').write_text(json.dumps(record,indent=2))
print('## R7 guarded overhand built',json.dumps(record),flush=True)
