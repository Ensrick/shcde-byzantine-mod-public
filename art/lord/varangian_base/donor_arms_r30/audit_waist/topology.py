"""Read-only component/edge diagnostics for seams and rigid fittings."""
import bpy,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
from evidence import write_evidence
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
src=Path(bpy.data.filepath);assert hashlib.sha256(src.read_bytes()).hexdigest() in {'d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d','08a62ea7e0556faf000d8fa1d13697985acb49eb8840e9d75efdb46b83ef1cd0'}
names=['Lord_R14_Belt','Lord_R14_Waist_Cushion','Lord_R14_Lamellar_Torso','Lord_R12_Articulated_Lamellar_Skirt']
report=dict(source=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),objects={},edge_deformation=[])
edges={};raw={};adj={}
for n in names:
 o=bpy.data.objects[n];q=np.array([v.co[:] for v in o.data.vertices]);raw[n]=q
 e=np.array([ed.vertices[:] for ed in o.data.edges]);edges[n]=e
 a={i:set() for i in range(len(q))}
 for u,v in e:a[u].add(v);a[v].add(u)
 seen=set();comps=[]
 for i in range(len(q)):
  if i in seen:continue
  stack=[i];c=[]
  while stack:
   j=stack.pop()
   if j in seen:continue
   seen.add(j);c.append(j);stack.extend(a[j]-seen)
  p=q[c];comps.append(dict(vertices=len(c),ids=c,bounds=[p.min(0).tolist(),p.max(0).tolist()],materials=sorted({o.data.materials[f.material_index].name for f in o.data.polygons if any(v in c for v in f.vertices)})))
 report['objects'][n]=dict(components=comps,edges=len(e))
s=bpy.context.scene
for f in range(240,361,5):
 s.frame_set(f);bpy.context.view_layer.update();r=dict(frame=f,objects={})
 for n in names:
  o=bpy.data.objects[n];q=raw[n];e=edges[n];v=np.array(gk.world_mesh(o)[0]);length0=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1);length=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1);ratio=length/(length0+1e-14)
  rows=[]
  for lo,hi in [(.73,.80),(.80,.87),(.87,.945),(.945,1.025)]:
   mask=(q[e,2].mean(1)>=lo)&(q[e,2].mean(1)<hi)&(length0>1e-4)
   ids=np.where(mask)[0]
   if not len(ids):continue
   maxid=ids[np.argmax(ratio[ids])];minid=ids[np.argmin(ratio[ids])]
   rows.append(dict(z=[lo,hi],edges=len(ids),max_stretch_ratio=float(ratio[maxid]),max_edge=int(maxid),max_vertices=e[maxid].tolist(),min_stretch_ratio=float(ratio[minid]),min_edge=int(minid)))
  r['objects'][n]=rows
 report['edge_deformation'].append(r)
write_evidence(out/'topology.json',report)
for n,e in report['objects'].items():print('## topology',n,len(e['components']),[(c['vertices'],c['bounds'],c['materials']) for c in e['components']],flush=True)
print('## topology diagnostic saved',flush=True)
