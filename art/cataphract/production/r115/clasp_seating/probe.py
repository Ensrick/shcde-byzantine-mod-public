"""Read-only actual disk geometry and nearby cuirass mounting faces."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
rec=n.read(H.parent/'shoulder_follow/candidate_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
clasp=next(o for o in s.objects if not o.hide_render and o.name.endswith('Cloak_Brooch'));torso=next(o for o in s.objects if not o.hide_render and o.name.endswith('Full_Original_Torso'));q,t=n.gk.world_mesh(torso);cq,ct=n.gk.world_mesh(clasp);center=cq.mean(0);vals,axes=np.linalg.eigh(np.cov(cq.T));axis=axes[:,0]
if np.dot(axis,center-q.mean(0))<0:axis=-axis
names={g.index:g.name for g in torso.vertex_groups};weights=[{names[g.group]:g.weight for g in v.groups} for v in torso.data.vertices]
near=[]
for i,tri in enumerate(t):
 a=q[tri];p=a.mean(0);dist=np.linalg.norm(p-center)
 if dist>.10:continue
 normal=np.cross(a[1]-a[0],a[2]-a[0]);normal/=max(np.linalg.norm(normal),1e-12)
 near.append({'triangle':i,'vertices':tri.tolist(),'distance_m':float(dist),'center':p.tolist(),'normal':normal.tolist(),'weights':[weights[int(j)] for j in tri]})
near.sort(key=lambda x:x['distance_m']);tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True);hit=tree.find_nearest(Vector(center))
record={'source':rec['scene'],'source_sha256':rec['scene_sha256'],'clasp':clasp.name,'torso':torso.name,'clasp_world':n.c.matrix(clasp.matrix_world),'clasp_basis':n.c.matrix(clasp.matrix_basis),'clasp_parent':clasp.parent.name,'clasp_parent_bone':clasp.parent_bone,'clasp_local_bounds':[np.array([v.co[:] for v in clasp.data.vertices]).min(0).tolist(),np.array([v.co[:] for v in clasp.data.vertices]).max(0).tolist()],'world_center':center.tolist(),'world_pca_axis':axis.tolist(),'world_pca_values':vals.tolist(),'nearest_body':{'point':list(hit[0]),'normal':list(hit[1]),'triangle':int(hit[2]),'distance':float(hit[3])},'nearby_faces':near}
(H/'probe.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8');print('## Clasp actual',json.dumps({k:v for k,v in record.items() if k!='nearby_faces'}),flush=True)
print('## Clasp closest faces',json.dumps(near[:8]),flush=True)
