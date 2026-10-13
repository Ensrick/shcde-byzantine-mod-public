"""Read-only exact starting shell and current equipped-source gate."""
from pathlib import Path
import sys, json, hashlib
import bpy
import numpy as np

OWN=Path(__file__).resolve().parent; REPO=OWN.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(OWN.parent/'walk_cloak_r37/uniform_input_v1')]
import gear_kit as gk, contact_gate_uniform as gate
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
input_path=Path(sys.argv[-2]); output=Path(sys.argv[-1]); assert not output.exists()
source=Path(bpy.data.filepath); before=sha(source); input_sha=sha(input_path)
with np.load(input_path,allow_pickle=False) as a: data={k:a[k].copy() for k in a.files}
positions=data['positions']; faces=data['faces']; triangles=data['triangles']; pins=data['pins']; n=len(positions)
assert positions.shape==data['rest_flat'].shape==(n,3) and np.isfinite(positions).all()
assert len(pins)==8 and len(set(pins.tolist()))==8
assert np.max(np.abs(positions[pins]-data['targets'][0]))<2e-7
assert np.max(np.abs(data['rest_flat'][:,2]-data['rest_flat'][0,2]))<1e-9
bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; T=np.asarray(rig.matrix_world@rig.pose.bones['spine_03'].matrix)
assert np.array_equal(T,data['transforms'][0])
mesh=bpy.data.meshes.new('R38 disposable input gate'); mesh.from_pydata(positions.tolist(),[],faces.tolist()); mesh.update()
ob=bpy.data.objects.new('R38 disposable input gate',mesh); bpy.context.scene.collection.objects.link(ob)
fixed=ob.modifiers.new('R38 fixed input triangles','TRIANGULATE'); fixed.quad_method='FIXED'; fixed.ngon_method='CLIP'; fixed.keep_custom_normals=False
bpy.context.view_layer.update(); mid,mt=gk.world_mesh(ob)
def canonical(t):
    t=np.asarray(t,np.int64); i=np.argmin(t,axis=1); t=t[np.arange(len(t))[:,None],(i[:,None]+np.arange(3))%3]; return t[np.lexsort((t[:,2],t[:,1],t[:,0]))]
assert np.array_equal(canonical(mt),canonical(triangles)) and np.max(np.abs(mid-positions))<2e-7
solid=ob.modifiers.new('R38 complete2mm input shell','SOLIDIFY'); solid.thickness=.002; solid.offset=0
bpy.context.view_layer.update(); v,t=gk.world_mesh(ob); gate.mesh_arrays(v,t,'new complete shell')
records={}; total=0
for name in gate.EXPECTED_SURFACE_NAMES:
    src=bpy.data.objects[name]; assert src.type=='MESH' and not src.hide_render and not src.hide_viewport and not src.hide_get()
    sv,st=gk.world_mesh(src); pairs,broad=gate.bounded_crossings(v[t],sv[st]); total+=len(pairs)
    records[name]={'crossing_pairs':len(pairs),'pairs':[list(p) for p in sorted(pairs)],'world_sha256':gate.array_sha(sv),'triangle_sha256':gate.array_sha(st),'broadphase_tested':broad}
assert len(records)==34 and sha(source)==before and sha(input_path)==input_sha
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps({'status':'PASS' if total==0 else 'REFUSED','source':str(source),'source_sha256':before,'input':str(input_path),'input_sha256':input_sha,'source_phase':240,'vertices':n,'shell_vertices':len(v),'shell_triangles':len(t),'pin_count':8,'targets':records,'total_crossing_pairs':total,'native_saves':0,'native_solves':0,'limits':'Actual integer start shell crossing checks only; no moving/self/containment/coplanar acceptance.'},indent=2))
assert total==0,('Initial pattern shell contacts',total)
print('R38 current-equipped input gate PASS',n,len(t),flush=True)
