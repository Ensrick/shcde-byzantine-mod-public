"""Refit supported tail closure to the corrected visible horse, retaining layout."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54';sys.path.insert(0,str(H.parent/'design_r51'));import rigid_partition as rp
body=np.load(D/'horse_weight_probe.npz')['body'];oldbody=np.load(W/'capture.npz')['collider_Horse'];meta=json.loads((W/'capture_topology.json').read_text());bf=meta['collider_faces']['Horse'];bt,_=rp.triangulate(bf);src=np.load(W.parent/'design_r52/unchanged_r13_positions.npz');result={};rows=[]
with bpy.data.libraries.load(str(W.parent/'design_r42/Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend'),link=False) as (source,dst):dst.objects=list(src.files)
for name,ob in zip(src.files,dst.objects):
 old=src[name];assert len(ob.data.vertices)==old.shape[1],(name,len(ob.data.vertices),old.shape)
 af=[list(p.vertices) for p in ob.data.polygons];tri,_=rp.triangulate(af);ti,bw,p,dd=rp.closest_on_triangles(old[0],oldbody[0],bt);out=[]
 samples=[(np.array([i]),np.array([1.])) for i in range(len(p))]
 for t in tri:
  for b in ((.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)):samples.append((np.array(t),np.array(b)))
 for k in range(32):
  ti,bw,p,dd=rp.closest_on_triangles(old[k],oldbody[k],bt)
  def at(b):
   n0=rp.vertex_normals(b,bt);n=(bw[:,:,None]*n0[bt[ti]]).sum(1);n/=np.linalg.norm(n,axis=1,keepdims=True);p=(bw[:,:,None]*b[bt[ti]]).sum(1);return p,n
  op,on=at(oldbody[k]);np_,nn=at(body[k]);rel=old[k]-op
  # Keep actual local surface relief/tangent shape and align it to new skin.
  own_offset=np.clip((rel*on).sum(1),.014,.032)
  rel-=((rel*on).sum(1)-own_offset)[:,None]*on
  ax=np.cross(on,nn);s=np.linalg.norm(ax,axis=1);c=(on*nn).sum(1);ax/=np.maximum(s,1e-12)[:,None]
  q=np_+rel*c[:,None]+np.cross(ax,rel)*s[:,None]+ax*(ax*rel).sum(1)[:,None]*(1-c)[:,None];initial=q.copy();tree=BVHTree.FromPolygons(body[k].tolist(),bf)
  for step in range(12):
   worst=0
   for ii,b in samples:
    x=b@q[ii];loc,n,fi,dd=tree.find_nearest(Vector(x));signed=(Vector(x)-loc).dot(n)
    if dd>.08 or signed>=.008:continue
    need=.008-signed;worst=max(worst,need);q[ii]+=np.array(n)*(need*b/(b*b).sum())[:,None]
   if worst<.00001:break
  delta=np.linalg.norm(q-initial,axis=1).max();print('## tail local correction',name,k,float(delta*1000),flush=True);assert delta<.025,'Tail piece fit requires redesign, not inflation'
  rows.append({'object':name,'phase':k,'local_correction_mm':float(delta*1000)});out.append(q)
 result[name]=np.concatenate([np.array(out),np.array(out[:1])])
np.savez_compressed(D/'fitted_r13_positions.npz',**result)
(H/'tail_fit.json').write_text(json.dumps({'normal_clearance_range_m':[.014,.032],'max_local_correction_m':.025,'retains_source_topology_material_and_tangent_layout':True,'rows':rows},indent=2)+'\n')
print('## tail panels fitted',[(n,result[n].shape) for n in result],flush=True)
