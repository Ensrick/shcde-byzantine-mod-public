"""Skirt-only bound-surface relief from the actual trouser collision field."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;BEFORE=ROOT/'bound';OUT=ROOT/MODE;OUT.mkdir(exist_ok=True)
meta=json.loads((BEFORE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
obj=bpy.data.objects[meta['object']];base,_=gk.world_mesh(obj);attribute=obj.data.attributes[meta['bind_attribute']]
original_points=np.load(ROOT/'source_surfaces.npz')['original_carry_skirt'];header=set(np.flatnonzero(original_points[:,2]>=1.105).tolist());assert len(header)>40
leg=bpy.data.objects['Male_Peasant_Legs'];tree=gk.world_bvh(leg)
M={n:np.array(rig.matrix_world@rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()@rig.matrix_world.inverted()) for n in ['pelvis','thigh_l','thigh_r']}
weights=meta['weights'];field_before=np.array([list(d.vector) for d in attribute.data]);trace=[]
for iteration in range(18):
 co,_=gk.world_mesh(obj);moved=0;maximum=0
 for i,point in enumerate(co):
  if i in header:continue
  p=Vector(point);nearest=tree.find_nearest(p);assert nearest[0] is not None
  gap=(p-nearest[0]).dot(nearest[1]);needed=.008-gap
  if needed<=.00001:continue
  # Preserve the waist seat; relief fades away at its pelvis-only header.
  influence=float(np.clip((1.105-original_points[i,2])/.018,0,1))
  shift=nearest[1]*min(needed,.035)*influence
  newpoint=p+shift;T=sum((M[n]*w for n,w in weights[i].items()),np.zeros((4,4)))
  attribute.data[i].vector=np.linalg.solve(T,np.r_[bindings.inverse_height(newpoint),1])[:3]
  moved+=1;maximum=max(maximum,shift.length)
 bpy.context.view_layer.update();crossings=len(gk.world_bvh(obj).overlap(tree));trace.append({'iteration':iteration,'moved':moved,'max_step_m':maximum,'skirt_trouser_pairs':crossings})
 print('## Skirt relief iteration',json.dumps(trace[-1]),flush=True)
 if crossings==0:break
co,_=gk.world_mesh(obj);movement=np.linalg.norm(co-base,axis=1);header_error=float(movement[list(header)].max());assert header_error<2e-6
assert float(movement.max())<.080,('excessive skirt distortion',float(movement.max()))
contacts={n:len(gk.world_bvh(obj).overlap(gk.world_bvh(bpy.data.objects[n]))) for n in ['Male_Peasant_Legs','Male_Peasant_Body','Lord_Varangian_BootGreave_L','Lord_Varangian_BootGreave_R']}
target=OUT/'Lord_R12_Articulated_Skirt.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
report={**meta,'candidate_sha256':sha(target),'bound_source_sha256':meta['candidate_sha256'],'selected_surface_crossings':contacts,
 'fit':{'iterations':trace,'maximum_relief_m':float(movement.max()),'vertices_moved':int((movement>1e-6).sum()),'waist_error_m':header_error,'gap_m':.008},
 'scripts_sha256':{**meta['scripts_sha256'],str(F):sha(F)},'clearance_anchor_vertices':sorted(header),'status':'native skirt binding with local leg relief; fresh saved checks and review pending'}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2));np.savez_compressed(OUT/'fit_delta.npz',before=base,after=co,bind_before=field_before,bind_after=np.array([list(d.vector) for d in attribute.data]))
print('## Fitted skirt',json.dumps({k:report[k] for k in ['candidate_sha256','fit','selected_surface_crossings']}),flush=True)
