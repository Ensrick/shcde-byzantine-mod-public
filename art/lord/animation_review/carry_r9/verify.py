"""Fresh-reopen lower-carry preservation, native limb profile and prop checks."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;R8=ROOT.parent/'fists_r8/aligned';sys.path.insert(0,str(R8))
import left_controls as lc,right_controls as rc
meta=json.loads((HERE/'manifest.json').read_text());data=json.loads((HERE/'channel_calibration.json').read_text())
assert sha(bpy.data.filepath)==meta['candidate_sha256']
for p,h in meta['scripts_sha256'].items():assert sha(p)==h
protected=meta['protected'];assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert {n:material_hash(bpy.data.materials[n]) for n in protected['materials']}==protected['materials']
assert all(acts()[n]==h for n,h in protected['actions'].items())
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in meta['allowed_joints'])
profiles={}
for s,module in [('l',lc),('r',rc)]:module.validate(rig,data['arms'][s]['setup']);profiles[s]=module.profile(rig,data['arms'][s]['setup'])
arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms);assert len(co)==len(arms.data.vertices)
source=np.load(ROOT/'source_arm_surfaces.npz');shape={}
for s,c in data['arms'].items():
 ids=meta['native_hands'][s]['vertices'];assert len(ids)>700
 delta=rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Matrix(data['source_hand_matrices'][s]).inverted()@rig.matrix_world.inverted()
 expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(source[arms.name][i])))) for i in ids])
 shape[s]=float(np.max(np.abs(co[ids]-expected)));assert shape[s]<2e-5
weapon=bpy.data.objects['Lord_Drawn_Spathion']
weapon_matrix_error=max(abs(weapon.matrix_world[i][j]-meta['weapon_world_matrix'][i][j]) for i in range(4) for j in range(4))
print('## Reopened mace matrix error',weapon_matrix_error,flush=True)
assert weapon_matrix_error<2e-6,('saved mace transform differs from target',weapon_matrix_error)
shaft=weapon.matrix_world.col[2].to_3d().normalized();tree=gk.world_bvh(weapon);names={g.index:g.name for g in arms.vertex_groups};grips={}
for s,c in data['arms'].items():
 point=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']))
 error=(point-Vector(c['desired_palm_world'])).length;assert error<.002
 target=weapon.matrix_world@Vector((0,0,c['shaft_grip_local_z']))
 wrist=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].head);v=wrist-target;clearance=(v-shaft*v.dot(shaft)).length
 assert clearance>.040
 digits={}
 for d in ['index','middle','ring','pinky','thumb']:
  ids=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(d+'_') and names[g.group].endswith('_'+s))>.5]
  assert len(ids)>20;dist=[]
  for i in ids:
   q=Vector(co[i]);hit=tree.find_nearest(q);dist.append((q-hit[0]).dot(hit[1]))
  digits[d]={'nearest_absolute_gap_m':min(abs(x) for x in dist),'deepest_signed_distance_m':min(dist),'p10_signed_distance_m':float(np.quantile(dist,.1))}
 assert all(v['nearest_absolute_gap_m']<.008 for v in digits.values()),(s,'lost original fist/shaft contact',digits)
 grips[s]={'target_error_m':error,'wrist_shaft_clearance_m':clearance,'digits':digits}
fixed_names=['Lord_R14_Lamellar_Torso','Lord_R25_AsImported_Donor_Skirt','Lord_R43_Settled_Cape','Male_Peasant_Legs','Male_Peasant_Feet','Byzantine_Fitted_Helmet']
fixed={n:gk.world_mesh(bpy.data.objects[n])[0] for n in fixed_names}
body_names=['Lord_R14_Lamellar_Torso','Lord_R25_AsImported_Donor_Skirt','Male_Peasant_Body','Male_Peasant_Legs']
def selected_crossings():
 out={}
 for n in body_names:
  b=gk.world_bvh(bpy.data.objects[n]);out[n]={'mace':len(gk.world_bvh(bpy.data.objects['Lord_Drawn_Spathion']).overlap(b))}
  for side in ['L','R']:
   for prefix in ['Lord_Varangian_Bracer_','Lord_Nordwar_Glove_']:
    obj=bpy.data.objects[prefix+side];out[n][obj.name]=len(gk.world_bvh(obj).overlap(b))
 return out
candidate_crossings=selected_crossings()
report={'candidate_sha256':meta['candidate_sha256'],'verification_script_sha256':sha(F),'profiles':profiles,
 'native_fist_shape_error_m':shape,'reopened_weapon_matrix_error':weapon_matrix_error,'grips':grips,'preserved_meshes_uv_weights':len(protected['meshes']),
 'original_materials':len(protected['materials']),'original_actions':len(protected['actions']),
 'candidate_selected_surface_crossings':candidate_crossings,'author_review':'pending','game_installation':'none',
 'coverage':'one static hold: original fist shape/local fingers, body-profile constraints, five-digit proximity, wrist clearance and selected equipment/body crossings; not full containment or motion validation'}
source_path=R8/'Lord_R8_Closed_Fist_Grip.blend';assert sha(source_path)==meta['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source_path));bpy.context.scene.frame_set(96)
report['unchanged_fixed_surface_error_m']={n:float(np.max(np.abs(points-gk.world_mesh(bpy.data.objects[n])[0]))) for n,points in fixed.items()}
assert max(report['unchanged_fixed_surface_error_m'].values())<2e-5
report['source_selected_surface_crossings']=selected_crossings()
assert all(candidate_crossings[n]['mace']==0 for n in body_names),('mace/body crossing',candidate_crossings)
(HERE/'verification.json').write_text(json.dumps(report,indent=2));print('## Fresh lowered carry checks',json.dumps(report),flush=True)
