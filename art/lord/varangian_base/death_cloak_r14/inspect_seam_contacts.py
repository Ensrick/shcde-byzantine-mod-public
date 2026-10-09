"""Read-only localization of displayed join/body contacts, no scene saves."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
data=np.load(folder/'sewn_display.npz');base_count=data['positions'].shape[1];bridge={frozenset(map(int,f)) for f in data['bridge']}
base=json.loads(Path(r['original_r10_report']).read_text());names=[n for n in base['protected_objects'] if n!=r['displayed_mantle']]
ob=bpy.data.objects['Lord_R11_Continuous_Cloak'];rows=[]
for f in [240,250,260,265,270,275,280,290]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();v,t=gk.world_mesh(ob)
 tri=[face for face in t if frozenset(int(i)%base_count for i in face) in bridge];tree=BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True);hits={}
 for n in names:
  q,qt=gk.world_mesh(bpy.data.objects[n])
  if not len(q):continue
  pairs=tree.overlap(gk.world_bvh(bpy.data.objects[n]))
  if not pairs:continue
  ids=sorted({int(x) for i,j in pairs for x in tri[i]});body_ids=sorted({int(x) for i,j in pairs for x in qt[j]})
  hits[n]=dict(pairs=len(pairs),bridge_vertices=ids,base_vertices=sorted({i%base_count for i in ids}),bounds=[v[ids].min(0).tolist(),v[ids].max(0).tolist()],body_bounds=[q[body_ids].min(0).tolist(),q[body_ids].max(0).tolist()])
 rows.append(dict(frame=f,contacts=hits))
 print('## Join contacts',f,json.dumps(hits),flush=True)
(folder/'join_contact_diagnosis.json').write_text(json.dumps(dict(candidate_sha256=r['candidate_sha256'],samples=rows,scope='Sparse diagnosis only; no acceptance or saved changes'),indent=2))
