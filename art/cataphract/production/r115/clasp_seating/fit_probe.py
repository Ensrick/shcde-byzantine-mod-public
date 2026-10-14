"""Compare actual local mounting planes for the unchanged rigid64mm clasp."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[4];sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
p=n.read(H/'probe.json');path=R/p['source'];assert n.sha(path)==p['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();ob=bpy.data.objects[p['clasp']];torso=bpy.data.objects[p['torso']];q,t=n.gk.world_mesh(torso);tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
old=np.array(p['world_center']);oldx=np.array(ob.matrix_world)[:3,0];radius=.032;disk=[np.array([0.,0.])]
for rr in [.5,.95]:
 for angle in np.linspace(0,2*np.pi,24,endpoint=False):disk.append(radius*rr*np.array([np.cos(angle),np.sin(angle)]))
disk=np.array(disk);rows=[]
def sample(point,normal):
 u=oldx-normal*np.dot(oldx,normal);u/=np.linalg.norm(u);v=np.cross(normal,u);basis=np.column_stack([u,v,normal]);hits=[]
 for xy in disk:
  start=point+basis[:,:2]@xy+normal*.12;hit=tree.ray_cast(Vector(start),Vector(-normal),.24)
  if hit[0] is None:return None
  hits.append(np.array(hit[0]))
 return np.array(hits),basis
for dx in [0,.012,.024,.036]:
 for dz in [0,-.012,-.024]:
  query=old+np.array([dx,-.006,dz]);hit=tree.find_nearest(Vector(query));point=np.array(hit[0]);normal=np.array(hit[1]);normal*=1 if np.dot(normal,np.array(p['world_pca_axis']))>0 else -1
  valid=True
  for _ in range(3):
   result=sample(point,normal)
   if result is None:valid=False;break
   hits,basis=result;_,_,vh=np.linalg.svd(hits-hits.mean(0));newnormal=vh[-1];newnormal*=1 if np.dot(newnormal,normal)>0 else -1
   if np.dot(newnormal,normal)<.65:valid=False;break
   normal=newnormal
  if not valid:continue
  hits,basis=sample(point,normal);heights=(hits-point)@normal;back=point+normal*(heights.max()+.0015);center=back+normal*.006;gaps=(back-hits)@normal;move=np.linalg.norm(center-old)
  if move>.065:continue
  rows.append({'query_offset':[dx,-.006,dz],'point':point.tolist(),'normal':normal.tolist(),'basis':basis.tolist(),'center':center.tolist(),'gap_max_m':float(gaps.max()),'gap_rms_m':float(np.sqrt(np.mean(gaps*gaps))),'movement_m':float(move),'score':float(np.sqrt(np.mean(gaps*gaps))+.12*move),'support_triangle':int(hit[2]),'samples':len(disk)})
rows.sort(key=lambda r:r['score']);assert rows
out={'source_sha256':p['source_sha256'],'disk_radius_m':radius,'back_clearance_m':.0015,'candidates':rows,'scope':'Static actual surface49-ray plane fit; not whole-action contact or author approval'};(H/'fit_probe.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('## Clasp fitted planes',json.dumps(rows[:3]),flush=True)
