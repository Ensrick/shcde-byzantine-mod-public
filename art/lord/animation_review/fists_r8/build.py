"""Restore intact native fists. No finger, wrist, elbow or mesh-coordinate edit."""
from pathlib import Path
R8_FILE=Path(__file__).resolve();p=R8_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R8_FILE);HERE=R8_FILE.parent
sys.path.insert(0,str(HERE.parent/'arm_foundation_r7'));import controls
SOURCE=HERE.parent/'arm_foundation_r7/Lord_R7_Guarded_Overhand.blend'
assert sha(bpy.data.filepath)=='d4260791213d7fd975484cee255cea68405096a0feea2fc127ddd98d6ba84b2e'
setup=json.loads((SOURCE.parent/'calibration.json').read_text())['setup']
controls.validate(rig,setup);controls.profile(rig,setup)
protected=snapshot();weapon=[list(row) for row in bpy.data.objects['Lord_Drawn_Spathion'].matrix_world]
arms=bpy.data.objects['Male_Peasant_Arms'];hidden=arms.modifiers['Lord R12 hide covered original hands']
assert hidden.type=='NODES';hidden.show_viewport=hidden.show_render=False
bpy.context.view_layer.update();native,_=gk.world_mesh(arms);assert len(native)==len(arms.data.vertices)
groupnames={g.index:g.name for g in arms.vertex_groups};restored={}
for s in 'lr':
 ids=[v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if groupnames[g.group].endswith('_'+s) and groupnames[g.group].startswith(('hand_','thumb_','index_','middle_','ring_','pinky_')))>.90]
 assert len(ids)>100;restored[s]={'vertices':ids,'surface_digest':digest(native[ids].tolist())}
records={}
R5=json.loads((HERE.parent/'guard_r5_tilted/manifest.json').read_text())
R7=json.loads((SOURCE.parent/'calibration.json').read_text())
for s in 'lr':
 obj=bpy.data.objects['Lord_Nordwar_Glove_'+s.upper()];co,_=gk.world_mesh(obj);assert len(co)==len(obj.data.vertices)
 hand=rig.pose.bones['hand_'+s];inv=(rig.matrix_world@hand.matrix).inverted()
 direction=Vector(R7['palm_axes']['long_hand_local'] if s=='l' else R5['palms'][s]['glove_long_axis_hand_local']).normalized()
 axial=np.array([(inv@bindings.inverse_height(Vector(q))).dot(direction) for q in co])
 # Keep the source leather cuff and its separate strap/rivet pieces. Open
 # palm/fingers beyond the wrist are only masked, never curled or reshaped.
 cutoff=.030
 attr=obj.data.attributes.new('Lord_R8_Open_Donor_Hand_Hidden','BOOLEAN','FACE')
 deleted=[];kept=[]
 for poly in obj.data.polygons:
  hide=float(np.mean(axial[list(poly.vertices)]))>cutoff
  attr.data[poly.index].value=hide;(deleted if hide else kept).append(poly.index)
 assert len(deleted)>100 and len(kept)>30,(s,len(deleted),len(kept))
 ng=bpy.data.node_groups.new('Lord R8 native fist replaces open donor hand '+s,'GeometryNodeTree')
 ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 ns=ng.nodes;lk=ng.links;inp=ns.new('NodeGroupInput');out=ns.new('NodeGroupOutput');delete=ns.new('GeometryNodeDeleteGeometry');delete.domain='FACE'
 named=ns.new('GeometryNodeInputNamedAttribute');named.data_type='BOOLEAN';named.inputs['Name'].default_value=attr.name
 lk.new(inp.outputs['Geometry'],delete.inputs['Geometry']);lk.new(named.outputs['Attribute'],delete.inputs['Selection']);lk.new(delete.outputs['Geometry'],out.inputs['Geometry'])
 obj.modifiers.new('Lord R8 retain textured cuff only','NODES').node_group=ng
 records[s]={'object':obj.name,'cutoff_hand_local_m':cutoff,'hidden_open_hand_faces':deleted,'retained_cuff_faces':kept,
 'native_hand_vertices':len(restored[s]['vertices']),'original_raw_donor_unchanged':True}
bpy.context.view_layer.update()
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert {n:material_hash(bpy.data.materials[n]) for n in protected['materials']}==protected['materials']
assert acts()==protected['actions'] and joints()==protected['joints']
controls.validate(rig,setup);body=controls.profile(rig,setup)
target=HERE/'Lord_R8_Restored_Native_Fists.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
manifest={'source_sha256':sha(SOURCE),'candidate_sha256':sha(target),'script_sha256':sha(__file__),
 'left_arm_controls_sha256':sha(Path(controls.__file__)),'protected':protected,'weapon_world_matrix':weapon,
 'native_hands':restored,'cuff_masks':records,'left_arm_profile':body,
 'cause':'R12 open donor glove shells masked intact native Quaternius fists; native fingers were not opened',
 'operation':'unhide intact native fists; nondestructive donor distal masks retain original cuffs',
 'scope':'hand visibility restoration only; all fingers/joints/geometry/materials/mace unchanged',
 'author_review':'pending','game_installation':'none'}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('## Restored native fists',json.dumps({k:v for k,v in manifest.items() if k not in ['protected','native_hands','cuff_masks']}),flush=True)
