"""Fresh saved overhead-pose checks; no motion or clinical-anatomy certification."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;sys.path.insert(0,str(ROOT.parent/'fists_r8/aligned'));sys.path.insert(0,str(ROOT))
import left_controls as lc,right_controls as rc,controls
meta=json.loads((HERE/'manifest.json').read_text());data=json.loads((HERE/'channel_calibration.json').read_text());source=np.load(ROOT/'source_surfaces.npz')
assert sha(bpy.data.filepath)==meta['candidate_sha256']
for path,h in meta['scripts_sha256'].items():assert sha(path)==h
protected=meta['protected'];assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
assert all(joints()[n]==M for n,M in protected['joints'].items() if n not in meta['allowed_joints'])
profiles={};shape={};grips={};arms=bpy.data.objects['Male_Peasant_Arms'];co,_=gk.world_mesh(arms)
weapon=bpy.data.objects['Lord_Drawn_Spathion'];W=weapon.matrix_world;shaft=W.col[2].to_3d().normalized();tree=gk.world_bvh(weapon)
assert max(abs(W[i][j]-meta['weapon_world_matrix'][i][j]) for i in range(4) for j in range(4))<2e-6
names={g.index:g.name for g in arms.vertex_groups}
for side,module in [('l',lc),('r',rc)]:
 c=data['arms'][side];controls.configure(module,rig,c['setup']);profiles[side]=module.profile(rig,c['setup'])
 hand=rig.pose.bones['hand_'+side];palm=bindings.forward_height(rig.matrix_world@hand.matrix@Vector(c['palm_hand_local_m']))
 error=(palm-Vector(c['desired_palm_world'])).length;assert error<.002
 width=bindings.height_direction(palm,rig.matrix_world.to_3x3()@hand.matrix.to_3x3()@Vector(c['palm_axes']['width_hand_local']))
 angle=math.degrees(width.angle(Vector(c['desired_channel_world'])));assert angle<5
 delta=rig.matrix_world@hand.matrix@Matrix(data['source_hand_matrices'][side]).inverted()@rig.matrix_world.inverted()
 ids=meta['native_hands'][side]['vertices'];assert len(ids)>700
 expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(source[arms.name][i])))) for i in ids])
 shape[side]=float(np.max(np.abs(co[ids]-expected)));assert shape[side]<2e-5
 center=W@Vector((0,0,c['shaft_grip_local_z']));wrist=bindings.forward_height(rig.matrix_world@hand.head);offset=wrist-center
 wrist_distance=(offset-shaft*offset.dot(shaft)).length;assert wrist_distance>.040
 digits={}
 for digit in ['index','middle','ring','pinky','thumb']:
  selection=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(digit+'_') and names[g.group].endswith('_'+side))>.5];assert len(selection)>20
  distances=[]
  for i in selection:
   point=Vector(co[i]);hit=tree.find_nearest(point);distances.append((point-hit[0]).dot(hit[1]))
  digits[digit]={'vertices':len(selection),'nearest_absolute_gap_m':min(abs(d) for d in distances),'deepest_signed_distance_m':min(distances)}
 assert all(d['nearest_absolute_gap_m']<.008 for d in digits.values()),('lost original digit/haft proximity',side,digits)
 grips[side]={'target_error_m':error,'shaft_channel_error_deg':angle,'wrist_to_shaft_axis_m':wrist_distance,'fist_vertices':len(ids),'digits':digits,'palm_world':list(palm)}
spacing=(Vector(grips['l']['palm_world'])-Vector(grips['r']['palm_world'])).length;assert .20<spacing<.26
lower_fixed={}
for name in ['Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Legs','Lord_Varangian_BootGreave_L','Lord_Varangian_BootGreave_R','Lord_R43_Settled_Cape','Lord_R14_Lamellar_Torso']:
 current,_=gk.world_mesh(bpy.data.objects[name]);error=float(np.max(np.abs(current-source[name])));lower_fixed[name]=error;assert error<2e-6
skirt=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];trousers=len(gk.world_bvh(skirt).overlap(gk.world_bvh(bpy.data.objects['Male_Peasant_Legs'])));assert trousers==0
targets=['Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Body','Male_Peasant_Legs','Lord_R43_Settled_Cape']
targets+=[o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name.startswith('Lord_') and any(s in o.name for s in ['Helmet','Circlet'])]
contacts={n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in targets};assert all(v==0 for v in contacts.values()),('raised mace intersects outfit',contacts)
helmets=[n for n in targets if 'Helmet' in n or 'Circlet' in n]
arm_contacts={name:{target:len(gk.world_bvh(bpy.data.objects[name]).overlap(gk.world_bvh(bpy.data.objects[target]))) for target in ['Lord_R14_Lamellar_Torso','Lord_R43_Settled_Cape']+helmets} for name in ['Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R','Lord_Nordwar_Glove_L','Lord_Nordwar_Glove_R','Lord_Guard_R3_Bound_Sleeve_L','Lord_Guard_R3_Bound_Sleeve_R']}
report={'candidate_sha256':meta['candidate_sha256'],'script_sha256':sha(F),'protected_meshes':len(protected['meshes']),'protected_materials':len(protected['materials']),'protected_actions':len(protected['actions']),
 'profiles':profiles,'fist_transport_error_m':shape,'grips':grips,'palm_spacing_m':spacing,'fixed_equipped_surface_errors_m':lower_fixed,'skirt_trouser_pairs':trousers,'mace_contacts':contacts,'arm_contacts':arm_contacts,
 'author_review':'pending','coverage':'one saved overhead preparation; original fists, calibrated hinges, grip/weapon contacts and preserved equipped stance; no transition, strike, recovery or cape simulation certification'}
(HERE/'verification.json').write_text(json.dumps(report,indent=2));print('## Overhead pose checks',json.dumps({k:report[k] for k in ['candidate_sha256','fist_transport_error_m','palm_spacing_m','mace_contacts','arm_contacts']}),flush=True)
