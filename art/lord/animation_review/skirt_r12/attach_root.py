"""Native root parenting: an Armature modifier alone is not root attachment."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;BEFORE=ROOT/'fitted2';OUT=ROOT/MODE;OUT.mkdir(exist_ok=True)
meta=json.loads((BEFORE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
obj=bpy.data.objects[meta['object']];co,_=gk.world_mesh(obj);W=obj.matrix_world.copy()
obj.parent=rig;obj.matrix_parent_inverse=rig.matrix_world.inverted();obj.matrix_world=W;bpy.context.view_layer.update()
error=float(np.max(np.abs(gk.world_mesh(obj)[0]-co)));assert error<2e-6
target=OUT/'Lord_R12_Articulated_Skirt.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
report={**meta,'candidate_sha256':sha(target),'fit_source_sha256':meta['candidate_sha256'],'rig_parent':rig.name,
 'parent_setup_surface_error_m':error,'scripts_sha256':{**meta['scripts_sha256'],str(F):sha(F)},
 'status':'native rig parent plus pelvis/thigh skinning; fresh saved dependency checks pending'}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2));(OUT/'fit_delta.npz').write_bytes((BEFORE/'fit_delta.npz').read_bytes())
print('## Native root attachment',json.dumps({'candidate_sha256':report['candidate_sha256'],'surface_error_m':error,'parent':rig.name}),flush=True)
