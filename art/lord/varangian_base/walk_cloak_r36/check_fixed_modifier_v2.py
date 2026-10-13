"""Actual Blender fixed modifier consumer check, no native save or solve."""
import bpy,numpy as np,json,sys,hashlib
from pathlib import Path
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
data=np.load(root/'input_bilinear_fixed_v1/input.npz',allow_pickle=False)
mesh=bpy.data.meshes.new('Fixed diagonal consumer');mesh.from_pydata(data['positions'].tolist(),[],data['faces'].tolist());mesh.update()
ob=bpy.data.objects.new('Fixed diagonal consumer',mesh);bpy.context.scene.collection.objects.link(ob)
mod=ob.modifiers.new('Fixed fabric diagonal','TRIANGULATE');mod.quad_method='FIXED';mod.ngon_method='CLIP';mod.keep_custom_normals=False
bpy.context.view_layer.update();ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
t=np.asarray([q.vertices[:] for q in m.loop_triangles],dtype=np.int32)
actual=np.asarray([q.co[:] for q in m.vertices])
def canonical(t):
    q=np.sort(t,axis=1);return q[np.lexsort((q[:,2],q[:,1],q[:,0]))]
result={'status':'PASS','vertices':len(actual),'triangles':len(t),
        'ordered_fixed_triangle_sets_exact':bool(np.array_equal(np.sort(t,axis=1),np.sort(data['triangles'],axis=1))),
        'fixed_triangle_sets_exact':bool(np.array_equal(canonical(t),canonical(data['triangles']))),
        'actual_first_triangles':t[:10].tolist(),'declared_first_triangles':data['triangles'][:10].tolist(),
        'maximum_native_float_position_error_m':float(np.abs(actual-data['positions']).max()),
        'native_saves':0,'native_solves':0,'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
np.savez_compressed(root/'FIXED_MODIFIER_TRIANGLES.npz',triangles=t)
assert result['fixed_triangle_sets_exact'], 'FIXED consumer connectivity differs from declared input'
assert result['maximum_native_float_position_error_m']<1e-7
out=root/'FIXED_MODIFIER_CONSUMER_V2.json';assert not out.exists();out.write_text(json.dumps(result,indent=2))
ev.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(mesh)
print('## R36 fixed modifier consumer',result,flush=True)
