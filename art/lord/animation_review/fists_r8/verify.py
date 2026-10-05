"""Fresh native-fist restoration audit against immutable R7; never save scenes."""
from pathlib import Path
R8_FILE=Path(__file__).resolve();p=R8_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R8_FILE);HERE=R8_FILE.parent
sys.path.insert(0,str(HERE.parent/'arm_foundation_r7'));import controls
meta=json.loads((HERE/'manifest.json').read_text());setup=json.loads((HERE.parent/'arm_foundation_r7/calibration.json').read_text())['setup']
assert sha(bpy.data.filepath)==meta['candidate_sha256'] and sha(HERE/'build.py')==meta['script_sha256']
assert sha(controls.__file__)==meta['left_arm_controls_sha256']
protected=meta['protected'];assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert {n:material_hash(bpy.data.materials[n]) for n in protected['materials']}==protected['materials']
assert acts()==protected['actions'] and joints()==protected['joints']
controls.validate(rig,setup);profile=controls.profile(rig,setup)
arms=bpy.data.objects['Male_Peasant_Arms'];m=arms.modifiers['Lord R12 hide covered original hands'];assert not m.show_render and not m.show_viewport
co,_=gk.world_mesh(arms);assert len(co)==len(arms.data.vertices)
hand_points={s:co[d['vertices']].copy() for s,d in meta['native_hands'].items()}
for s,d in meta['native_hands'].items():assert digest(hand_points[s].tolist())==d['surface_digest']
world={n:gk.world_mesh(bpy.data.objects[n])[0] for n in protected['meshes'] if n not in ['Male_Peasant_Arms','Lord_Nordwar_Glove_L','Lord_Nordwar_Glove_R']}
weapon=bpy.data.objects['Lord_Drawn_Spathion'];assert [list(row) for row in weapon.matrix_world]==meta['weapon_world_matrix']
shaft=weapon.matrix_world.col[2].to_3d().normalized();wbvh=gk.world_bvh(weapon)
names={g.index:g.name for g in arms.vertex_groups};grips={}
for s in 'lr':
 idx=bindings.forward_height(rig.matrix_world@rig.pose.bones['index_01_'+s].head)
 pnk=bindings.forward_height(rig.matrix_world@rig.pose.bones['pinky_01_'+s].head)
 angle=math.degrees((idx-pnk).normalized().angle(shaft));angle=min(angle,180-angle)
 digits={}
 for digit in ['index','middle','ring','pinky','thumb']:
  ids=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(digit+'_') and names[g.group].endswith('_'+s))>.5]
  assert len(ids)>20
  distances=[]
  for i in ids:
   point=Vector(co[i]);hit=wbvh.find_nearest(point);assert hit[0] is not None
   distances.append((point-hit[0]).dot(hit[1]))
  digits[digit]={'vertices':len(ids),'closest_unsigned_surface_gap_m':min(abs(v) for v in distances),
   'deepest_signed_surface_distance_m':min(distances),'p10_signed_surface_distance_m':float(np.quantile(distances,.1))}
 print('## Native fist contact diagnostic',json.dumps({'side':s,'bone_knuckle_row_angle_deg':angle,'digits':digits}),flush=True)
 if MODE=='probe':continue
 assert angle<10,(s,'haft crosses the knuckle row',angle)
 # A fist displaced away from the mace is not a completed restoration.
 assert all(digits[d]['closest_unsigned_surface_gap_m']<.006 for d in ['index','middle','ring','pinky']),grips
 wrist=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].head)
 grip=weapon.matrix_world@Vector((0,0,.70 if s=='l' else 1.30))
 radial=(wrist-grip)-shaft*(wrist-grip).dot(shaft)
 assert radial.length>.035,(s,'haft through wrist',radial.length)
 grips[s]={'knuckle_row_to_shaft_deg':angle,'wrist_to_shaft_axis_m':radial.length,'digits':digits}
for s,d in meta['cuff_masks'].items():
 obj=bpy.data.objects[d['object']];attr=obj.data.attributes['Lord_R8_Open_Donor_Hand_Hidden']
 assert [p.index for p in obj.data.polygons if attr.data[p.index].value]==d['hidden_open_hand_faces']
 assert len(d['retained_cuff_faces'])>30 and len(gk.world_mesh(obj)[0])>20
 mod=obj.modifiers['Lord R8 retain textured cuff only'];assert mod.show_viewport and mod.show_render
current_cuffs={s:gk.world_mesh(bpy.data.objects[d['object']])[0] for s,d in meta['cuff_masks'].items()}
report={'candidate_sha256':meta['candidate_sha256'],'script_sha256':sha(__file__),
 'original_meshes_uv_weights_preserved':len(protected['meshes']),'original_materials_preserved':len(protected['materials']),
 'all_original_actions_and_joint_transforms_preserved':True,'left_arm_profile':profile,
 'native_fist_vertices':{s:len(p) for s,p in hand_points.items()},'grip_contact_diagnostics':grips,
 'coverage':'static native fist shape/visibility, shaft contacts and wrist clearance; not a general animation or all-surface grip certificate',
 'author_review':'pending','saved_scenes':False,'game_installation':'none'}
SOURCE=HERE.parent/'arm_foundation_r7/Lord_R7_Guarded_Overhand.blend';assert sha(SOURCE)==meta['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));source_arms=bpy.data.objects['Male_Peasant_Arms']
source_arms.modifiers['Lord R12 hide covered original hands'].show_viewport=False
bpy.context.view_layer.update();source_co,_=gk.world_mesh(source_arms)
report['actual_native_fist_shape_error_m']={s:float(np.max(np.abs(p-source_co[meta['native_hands'][s]['vertices']]))) for s,p in hand_points.items()}
assert max(report['actual_native_fist_shape_error_m'].values())<2e-6
report['unchanged_other_evaluated_surface_error_m']={n:float(np.max(np.abs(p-gk.world_mesh(bpy.data.objects[n])[0]))) for n,p in world.items() if len(p)}
assert max(report['unchanged_other_evaluated_surface_error_m'].values())<2e-6
from mathutils.kdtree import KDTree
report['retained_original_cuff_surface_error_m']={}
for s,points in current_cuffs.items():
 source,_=gk.world_mesh(bpy.data.objects['Lord_Nordwar_Glove_'+s.upper()]);tree=KDTree(len(source))
 for i,p in enumerate(source):tree.insert(Vector(p),i)
 tree.balance();err=max(tree.find(Vector(p))[2] for p in points)
 assert err<2e-6;report['retained_original_cuff_surface_error_m'][s]=err
report['status']='diagnostic only; grip gates skipped' if MODE=='probe' else 'visibility and declared grip gates passed; author review pending'
(HERE/('verification_visibility_probe.json' if MODE=='probe' else 'verification.json')).write_text(json.dumps(report,indent=2))
print('## Fresh restored-fist checks',json.dumps(report),flush=True)
