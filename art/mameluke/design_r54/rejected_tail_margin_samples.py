"""Refit supported tail closure to the corrected visible horse, retaining layout."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54';sys.path.insert(0,str(H.parent/'design_r51'));import rigid_partition as rp
body=np.load(D/'horse_weight_probe.npz')['body'];oldbody=np.load(W/'capture.npz')['collider_Horse'];meta=json.loads((W/'capture_topology.json').read_text());bf=meta['collider_faces']['Horse'];bt,_=rp.triangulate(bf);src=np.load(W.parent/'design_r52/unchanged_r13_positions.npz');result={};rows=[]
native=json.loads((H/'native_tail_topology.json').read_text())
for name in src.files:
 old=src[name];assert native[name]['vertices']==old.shape[1]
 me=bpy.data.meshes.new(name);me.from_pydata(old[0].tolist(),[],native[name]['faces']);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);out=[]
 for k in range(32):
  tree=BVHTree.FromPolygons(body[k].tolist(),bf)
  q=old[k].copy();initial=q.copy()
  for step in range(12):
   ob.data.vertices.foreach_set('co',q.ravel());ob.data.update();ob.data.calc_loop_triangles()
   samples=[(np.array([i]),np.array([1.])) for i in range(len(q))]
   for tr in ob.data.loop_triangles:
    for b in ((.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)):samples.append((np.array(tr.vertices),np.array(b)))
   worst=0
   for ii,b in samples:
    x=b@q[ii];loc,n,fi,dd=tree.find_nearest(Vector(x));signed=(Vector(x)-loc).dot(n)
    if dd>.035 or signed>=.008:continue
    votes=0
    if signed<0:
     for direction in ((1,0,0),(0,1,0),(0,0,1)):
      hits=0;origin=Vector(x);dv=Vector(direction)
      for _ in range(64):
       hit=tree.ray_cast(origin,dv)
       if hit[0] is None:break
       hits+=1;origin=hit[0]+dv*1e-5
      votes+=hits%2
    if signed<0 and votes<2:
     if dd>=.008:continue
     normal=np.array(x-np.array(loc))/max(dd,1e-12);need=.008-dd
    else:normal=np.array(n);need=.008-signed
    worst=max(worst,need);q[ii]+=normal*(need*b/(b*b).sum())[:,None]
   if worst<.00001:break
  delta=np.linalg.norm(q-initial,axis=1).max();print('## tail local correction',name,k,float(delta*1000),flush=True);assert delta<.025,'Tail piece fit requires redesign, not inflation'
  rows.append({'object':name,'phase':k,'local_correction_mm':float(delta*1000)});out.append(q)
 result[name]=np.concatenate([np.array(out),np.array(out[:1])])
np.savez_compressed(D/'fitted_r13_positions.npz',**result)
(H/'tail_fit.json').write_text(json.dumps({'contact_margin_m':.008,'method':'preserve original fitted tail pieces; bounded local clearance correction against actual revised horse only where needed','max_local_correction_m':.025,'retains_source_topology_material_and_tangent_layout':True,'rows':rows},indent=2)+'\n')
print('## tail panels fitted',[(n,result[n].shape) for n in result],flush=True)
