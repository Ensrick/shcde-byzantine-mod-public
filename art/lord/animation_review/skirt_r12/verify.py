"""Saved native-skirt binding, source preservation and dependency behavior."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;sys.path.insert(0,str(ROOT));import motion_checks as motion
meta=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
for path,h in meta['scripts_sha256'].items():assert sha(path)==h
protected=meta['protected'];assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items());assert acts()==protected['actions'] and joints()==protected['joints']
other=np.load(ROOT/'source_surfaces.npz');original=bpy.data.objects[meta['original_object']]
assert len(original.modifiers)==0 and original.parent is None
assert original.hide_viewport and original.hide_render
# A viewport-disabled checkpoint is absent from the fresh dependency graph;
# its unevaluated matrix_world initially reads identity. Evaluate it briefly,
# retain its real static transform, then restore its hidden status.
original.hide_viewport=False;bpy.context.view_layer.update();frozen_matrix=original.matrix_world.copy()
original.hide_viewport=True;bpy.context.view_layer.update()
expected_frozen=Matrix(json.loads((ROOT/'inspection.json').read_text())['current_world_matrix'])
assert max(abs(frozen_matrix[i][j]-expected_frozen[i][j]) for i in range(4) for j in range(4))<2e-6
def frozen_world():return np.array([list(frozen_matrix@v.co) for v in original.data.vertices])
surface_errors={n:float(np.max(np.abs((frozen_world() if n==original.name else gk.world_mesh(bpy.data.objects[n])[0])-other[n]))) for n in other.files if n!='original_carry_skirt'}
print('## Surface preservation diagnostic',sorted(surface_errors.items(),key=lambda x:-x[1])[:8],flush=True)
assert max(surface_errors.values())<2e-6
obj=bpy.data.objects[meta['object']];original=bpy.data.objects[meta['original_object']]
assert original.hide_render and original.hide_viewport and not obj.hide_render
assert obj.parent==rig and meta['rig_parent']==rig.name
def mesh_payload(o):return {'co':[list(v.co) for v in o.data.vertices],'faces':[(list(p.vertices),p.material_index) for p in o.data.polygons],'uv':[[list(d.uv) for d in l.data] for l in o.data.uv_layers]}
assert mesh_payload(obj)==mesh_payload(original);assert [m.name for m in obj.data.materials]==[m.name for m in original.data.materials]
assert geo(obj)==meta['display_hash'];assert len(obj.modifiers)==3
assert [m.type for m in obj.modifiers]==['NODES','ARMATURE','NODES'] and all(m.show_render and m.show_viewport for m in obj.modifiers)
assert obj.modifiers[1].object==rig and not obj.modifiers[1].use_deform_preserve_volume
counts={g.name:sum(any(x.group==g.index and x.weight>.001 for x in v.groups) for v in obj.data.vertices) for g in obj.vertex_groups};assert all(counts[n]>100 for n in ['pelvis','thigh_l','thigh_r'])
assert all(abs(sum(g.weight for g in v.groups)-1)<1e-6 for v in obj.data.vertices)
base,tris=gk.world_mesh(obj);raw_pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones};world=rig.matrix_world.copy();pelvis=rig.pose.bones['pelvis'].matrix.copy();header=meta['waist_vertices'];assert len(header)>100
def restore():
 rig.matrix_world=world
 for n,M in raw_pose.items():rig.pose.bones[n].matrix_basis=M
 bpy.context.view_layer.update()
def contacts():
 co,t=gk.world_mesh(obj);pairs=gk.world_bvh(obj).overlap(gk.world_bvh(bpy.data.objects['Male_Peasant_Legs']))
 ids=sorted(set(a for a,b in pairs));center=co[t[ids]].mean(1) if ids else np.zeros((0,3))
 # The original carry surface identifies hanging panels separately from the
 # upper rear waist, which overlaps the hidden trouser/torso seat in the source.
 source=other['original_carry_skirt'];lower=np.mean(source[t],axis=1)[:,2]<.98
 return {'all_skirt_trouser_pairs':len(pairs),'hanging_panel_pairs':sum(bool(lower[a]) for a,b in pairs),
  'crossing_centroid_bounds':[center.min(0).tolist(),center.max(0).tolist()] if len(center) else None}
initial=contacts();assert initial['all_skirt_trouser_pairs']==0
fit_anchor_error=None
if 'fit' in meta:
 fit_data=np.load(HERE/'fit_delta.npz');assert float(np.max(np.abs(base-fit_data['after'])))<2e-6
 pins=meta['clearance_anchor_vertices'];assert len(pins)>40
 fit_anchor_error=float(np.max(np.abs(base[pins]-fit_data['before'][pins])));assert fit_anchor_error<2e-6
# Reconstruct the immutable original carry leg/pelvis pose: binding must not
# silently alter its fitted donor shape or rely on a Python frame handler.
anatomy=json.loads((ROOT.parent/'combat_r10/source_inspection.json').read_text())
for n in ['pelvis']+[b+'_'+s for s in 'lr' for b in ['thigh','calf','foot']]:
 rig.pose.bones[n].matrix=Matrix(anatomy['bones'][n]['pose']);bpy.context.view_layer.update()
reference,_=gk.world_mesh(obj);reference_error=float(np.max(np.abs(reference-other['original_carry_skirt'])))
source_transforms={n:rig.matrix_world@Matrix(anatomy['bones'][n]['pose'])@rig.data.bones[n].matrix_local.inverted()@rig.matrix_world.inverted() for n in ['pelvis','thigh_l','thigh_r']}
expected=[]
for i,d in enumerate(obj.data.attributes[meta['bind_attribute']].data):
 T=sum((np.array(source_transforms[n])*w for n,w in meta['weights'][i].items()),np.zeros((4,4)))
 expected.append(list(bindings.forward_height(Vector((T@np.r_[d.vector,1])[:3]))))
reference_fk_error=float(np.max(np.abs(reference-np.array(expected))));assert reference_fk_error<2e-6
if 'fit' not in meta:assert reference_error<2e-6
else:
 # The smooth rear-panel correction deliberately allows up to 45 mm of
 # clearance. The earlier pointwise 30 mm projection flattened trim layers
 # and remains a rejected diagnostic, rather than a reference shape to keep.
 reference_limit=.045 if meta['fit'].get('method','').startswith('smooth rearward') else .030
 assert reference_error<reference_limit,('source carry relief exceeded its recipe bound',reference_error,reference_limit)
restore()
# Root translation + facing: an unparented frozen mesh is the negative fixture.
delta=Matrix.Translation(Vector((.035,-.020,0)))@Matrix.Rotation(math.radians(20),4,'Z');rig.matrix_world=delta@world;bpy.context.view_layer.update()
root,_=gk.world_mesh(obj);expected=np.array([list(delta@Vector(p)) for p in base]);root_error=float(np.max(np.abs(root-expected)));assert root_error<2e-6
frozen=frozen_world();negative_error=float(np.max(np.abs(frozen-np.array([list(delta@Vector(p)) for p in other[original.name]]))));assert negative_error>.030;restore()
# Pelvis turn: the actual waist vertices must follow the actual posed joint.
M=pelvis.copy();M=Matrix.LocRotScale(M.translation,Quaternion((0,0,1),math.radians(6))@M.to_quaternion(),M.to_scale());rig.pose.bones['pelvis'].matrix=M;bpy.context.view_layer.update()
turn,_=gk.world_mesh(obj);delta=rig.matrix_world@M@pelvis.inverted()@rig.matrix_world.inverted();expected=np.array([list(bindings.forward_height(delta@bindings.inverse_height(Vector(base[i])))) for i in header])
waist_error=float(np.max(np.abs(turn[header]-expected)));assert waist_error<2e-6;restore()
cal,feet,anchors=motion.setup(rig);samples=[]
for amount in np.linspace(-1,1,13):
 flex=motion.pose(rig,cal,feet,anchors,float(amount),choose_elbow,axes,gk,bindings);co,_=gk.world_mesh(obj);record=contacts();record.update({'amount':float(amount),'knees_deg':flex,'skirt_max_travel_m':float(np.max(np.linalg.norm(co-base,axis=1)))})
 assert record['all_skirt_trouser_pairs']==0,('moving skirt crosses trousers',record)
 samples.append(record)
restore();assert max(s['skirt_max_travel_m'] for s in samples)>.004
# Test poses are never saved. Matrix decomposition during probe restoration
# can round local channels; reopen the immutable candidate for an exact final
# source/action comparison rather than treating a probe state as production.
bpy.ops.wm.open_mainfile(filepath=str(HERE/'Lord_R12_Articulated_Skirt.blend'))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];obj=bpy.data.objects[meta['object']];bpy.context.scene.frame_set(96);bpy.context.view_layer.update()
assert joints()==protected['joints'] and acts()==protected['actions'];assert float(np.max(np.abs(gk.world_mesh(obj)[0]-base)))<2e-6
# Noncollapsed actual triangles and stretch relative to the human-authored
# donor surface fitted at the original carry pose; report rather than certify.
source=other['original_carry_skirt'];src_cross=np.cross(source[tris[:,1]]-source[tris[:,0]],source[tris[:,2]]-source[tris[:,0]]);dst_cross=np.cross(base[tris[:,1]]-base[tris[:,0]],base[tris[:,2]]-base[tris[:,0]])
area=np.linalg.norm(dst_cross,axis=1)/np.maximum(np.linalg.norm(src_cross,axis=1),1e-12);assert area.min()>.10
material_area={str(index):[float(area[[p.material_index==index for p in obj.data.polygons]].min()),float(area[[p.material_index==index for p in obj.data.polygons]].max())] for index in range(len(obj.data.materials))}
report={'candidate_sha256':meta['candidate_sha256'],'script_sha256':sha(F),'motion_helper_sha256':sha(ROOT/'motion_checks.py'),
 'protected_meshes':len(protected['meshes']),'protected_materials':len(protected['materials']),'protected_actions':len(protected['actions']),
 'other_surface_max_error_m':max(surface_errors.values()),'source_carry_shape_change_m':reference_error,'source_carry_native_fk_error_m':reference_fk_error,'clearance_anchor_error_m':fit_anchor_error,'root_follow_error_m':root_error,
 'unbound_original_negative_fixture_error_m':negative_error,'pelvis_waist_follow_error_m':waist_error,'waist_vertices':len(header),'weight_counts':counts,
 'initial_contacts':initial,'leg_probe_samples':samples,'triangle_area_ratio':[float(area.min()),float(area.max())],'material_triangle_area_ratio':material_area,
 'author_review':'pending','coverage':'saved native bind and small complete-leg/hip/root probes; no production walk/attack or cloth simulation certificate'}
(HERE/'verification.json').write_text(json.dumps(report,indent=2));print('## Saved skirt attachment checks',json.dumps({k:report[k] for k in ['source_carry_shape_change_m','source_carry_native_fk_error_m','root_follow_error_m','pelvis_waist_follow_error_m','initial_contacts','triangle_area_ratio']}),flush=True)
