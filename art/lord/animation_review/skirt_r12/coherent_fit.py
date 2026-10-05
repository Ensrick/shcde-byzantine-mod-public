"""Rear-panel clearance with a smooth field that retains the donor trim profile."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;BEFORE=ROOT/'bound';OUT=ROOT/MODE;OUT.mkdir(exist_ok=True)
meta=json.loads((BEFORE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
obj=bpy.data.objects[meta['object']];base,tris=gk.world_mesh(obj);attribute=obj.data.attributes[meta['bind_attribute']]
source=np.load(ROOT/'source_surfaces.npz')['original_carry_skirt'];header=np.flatnonzero(source[:,2]>=1.105).tolist()
field_before=np.array([list(d.vector) for d in attribute.data]);weights=meta['weights']
transforms={n:np.array(rig.matrix_world@rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()@rig.matrix_world.inverted()) for n in ['pelvis','thigh_l','thigh_r']}
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
envelope=smooth((source[:,1]+.025)/.070)*smooth((1.105-source[:,2])/.050)*smooth((source[:,2]-.830)/.065)*np.exp(-(source[:,0]/.16)**4)
envelope[header]=0
def areas(points):return np.linalg.norm(np.cross(points[tris[:,1]]-points[tris[:,0]],points[tris[:,2]]-points[tris[:,0]]),axis=1)/2
srcarea=areas(source);trace=[];tree=gk.world_bvh(bpy.data.objects['Male_Peasant_Legs'])
for distance in [.026,.030,.034,.038,.042]:
 points=base.copy();points[:,1]+=distance*envelope
 for i,point in enumerate(points):
  T=sum((transforms[n]*w for n,w in weights[i].items()),np.zeros((4,4)))
  attribute.data[i].vector=np.linalg.solve(T,np.r_[bindings.inverse_height(Vector(point)),1])[:3]
 bpy.context.view_layer.update();co,_=gk.world_mesh(obj);ratio=areas(co)/srcarea
 crossings=len(gk.world_bvh(obj).overlap(tree));record={'distance_m':distance,'skirt_trouser_pairs':crossings,'minimum_area_ratio':float(ratio.min()),'maximum_area_ratio':float(ratio.max())};trace.append(record)
 print('## Coherent clearance probe',json.dumps(record),flush=True)
 if crossings==0 and ratio.min()>.10:break
assert crossings==0 and ratio.min()>.10,trace
current_world=obj.matrix_world.copy();obj.parent=rig;obj.matrix_parent_inverse=rig.matrix_world.inverted();obj.matrix_world=current_world;bpy.context.view_layer.update()
co,_=gk.world_mesh(obj);movement=np.linalg.norm(co-base,axis=1);assert float(movement[header].max())<2e-6
assert float(movement.max())<.045
contacts={n:len(gk.world_bvh(obj).overlap(gk.world_bvh(bpy.data.objects[n]))) for n in ['Male_Peasant_Legs','Male_Peasant_Body','Lord_Varangian_BootGreave_L','Lord_Varangian_BootGreave_R']}
target=OUT/'Lord_R12_Articulated_Skirt.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
report={**meta,'candidate_sha256':sha(target),'bound_source_sha256':meta['candidate_sha256'],'selected_surface_crossings':contacts,
 'fit':{'method':'smooth rearward displacement; retains thickness instead of projecting trim layers onto the same surface','probes':trace,'maximum_relief_m':float(movement.max()),'vertices_moved':int((movement>1e-6).sum()),'waist_error_m':float(movement[header].max())},
 'scripts_sha256':{**meta['scripts_sha256'],str(F):sha(F)},'rig_parent':rig.name,'parent_setup_surface_error_m':float(np.max(np.abs(co-points))),
 'clearance_anchor_vertices':header,'status':'native skirt bind plus smooth rear-panel clearance; fresh checks and author review pending'}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2));np.savez_compressed(OUT/'fit_delta.npz',before=base,after=co,bind_before=field_before,bind_after=np.array([list(d.vector) for d in attribute.data]))
print('## Coherent fitted skirt',json.dumps({k:report[k] for k in ['candidate_sha256','fit','selected_surface_crossings']}),flush=True)
