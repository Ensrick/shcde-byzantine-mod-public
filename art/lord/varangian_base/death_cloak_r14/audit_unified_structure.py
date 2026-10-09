"""Connected garment topology, UV/material inheritance and seam areas."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
ob=bpy.data.objects['Lord_R14_Unified_Cloth_Replay'];original=bpy.data.objects['Lord_R11_Continuous_Cloak']
faces=[list(p.vertices) for p in ob.data.polygons];assert faces==[list(p.vertices) for p in original.data.polygons]
assert [p.material_index for p in ob.data.polygons]==[p.material_index for p in original.data.polygons]
assert [m.name for m in ob.data.materials]==[m.name for m in original.data.materials]
assert [tuple(p.uv) for p in ob.data.uv_layers.active.data]==[tuple(p.uv) for p in original.data.uv_layers.active.data]
edges=defaultdict(list)
for face in faces:
 for a,b in zip(face,face[1:]+face[:1]):edges[tuple(sorted((a,b)))].append((a,b))
nonmanifold=[list(e) for e,v in edges.items() if len(v)>2];orientation=[list(e) for e,v in edges.items() if len(v)==2 and v[0]==v[1]]
data=np.load(Path(r['source']).parent/'sewn_display.npz');bridge=data['bridge'];nc=int(data['mantle_vertex_count'])
paths=[data['hem'].tolist(),list(range(nc,nc+33))];unsewn=[list(e) for path in paths for e in [tuple(sorted((a,b))) for a,b in zip(path,path[1:])] if len(edges[e])!=2]
assert not nonmanifold and not orientation and not unsewn
solid=next(m for m in ob.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False;lo,hi=r['review_frames'];minimum=1e9;worst=None
for step in range((hi-lo)*2+1):
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();v,t=gk.world_mesh(ob);q=v[bridge]
 area=float((np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)/2).min())
 if area<minimum:minimum=area;worst=f
result=dict(candidate_sha256=r['candidate_sha256'],samples=(hi-lo)*2+1,vertices=len(ob.data.vertices),seam_faces=len(bridge),unsewn_shared_edges=unsewn,nonmanifold_edges=nonmanifold,inconsistent_orientation_edges=orientation,minimum_seam_area_m2=minimum,worst_frame=worst,uv_material_face_layout_unchanged=True,pass_structure=minimum>1e-10,
 scope='Actual complete unified-replay connected topology, exact source face/UV/material layout, all65 physical seam triangles at649 sample times. No universal cloth self-contact, continuous collision or author naturalness claim.')
(folder/'structure_audit.json').write_text(json.dumps(result,indent=2));assert result['pass_structure'];print('## Unified structure passed',minimum,flush=True)
