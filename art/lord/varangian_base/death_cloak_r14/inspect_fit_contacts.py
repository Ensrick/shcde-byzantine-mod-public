"""Read-only named localization of changed-mantle shell contacts."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text());d=np.load(folder/'sewn_display.npz');nc=int(d['mantle_vertex_count']);N=d['positions'].shape[1]
w=np.load(folder/'mantle_fit.npz')['weights'];changed=set(np.flatnonzero(w>0).tolist());native=json.loads(Path(r['original_r10_report']).read_text());names=[n for n in native['protected_objects'] if n!=r['displayed_mantle']]
ob=bpy.data.objects['Lord_R11_Continuous_Cloak'];rows=[]
for f in [120,250,260,265,270,275,280,290]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(ob)
 patch=[face for face in t if all(int(i)%N<nc for i in face) and any(int(i)%N in changed for i in face)];tree=BVHTree.FromPolygons(v.tolist(),patch,all_triangles=True);hits={}
 for n in names:
  q,_=gk.world_mesh(bpy.data.objects[n])
  if not len(q):continue
  pairs=tree.overlap(gk.world_bvh(bpy.data.objects[n]))
  if pairs:hits[n]=dict(pairs=len(pairs),base_vertices=sorted({int(x)%N for i,j in pairs for x in patch[i]}))
 cape=[face for face in t if all(int(i)%N>=nc for i in face)];pairs=tree.overlap(BVHTree.FromPolygons(v.tolist(),cape,all_triangles=True))
 if pairs:hits['native cape']=dict(pairs=len(pairs),base_vertices=sorted({int(x)%N for i,j in pairs for x in patch[i]}))
 rows.append(dict(frame=f,contacts=hits));print('## Fit contacts',f,json.dumps(hits),flush=True)
(folder/'mantle_contact_diagnosis.json').write_text(json.dumps(rows,indent=2))
