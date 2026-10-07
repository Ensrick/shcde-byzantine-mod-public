"""Bounded per-phase local clearance fitting, never a fixed swept envelope."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54';sys.path.insert(0,str(H.parent/'design_r51'));import rigid_partition as rp
name='Cataphract_R7_Hind_Quarter_Armor';data=dict(np.load(D/'native_physics_loop_r54_trial.npz'));q=data[name];original=q.copy();body=np.load(D/'horse_weight_probe.npz')['body'];meta=json.loads((W/'capture_topology.json').read_text());bf=meta['collider_faces']['Horse'];rig=np.load(W/'rigid_partition_r51j.npz')['rigid_R7'];bind=np.load(D/'fit_bindings.npz');weights=np.zeros(len(rig));weights[bind['ids']]=bind['blend']
with bpy.data.libraries.load(str(W/'Native_Physics_Baked_R51_r51j.blend'),link=False) as (src,dst):dst.objects=['R50_Physics_'+name]
af=[list(p.vertices) for p in dst.objects[0].data.polygons];tri,_=rp.triangulate(af)
samples=[(np.array([i]),np.array([1.])) for i in np.where(weights>0)[0]]
for t in tri:
 if weights[t].max()==0:continue
 for bary in ((.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)):
  ii=np.array(t);bw=np.array(bary)
  if bw@weights[ii]>.01:samples.append((ii,bw))
rows=[]
for k in range(32):
 # Fair the supported surface locally to remove spikes inherited from the
 # old skin mapping; the cloth-boundary rows retain their exact paths.
 adjacent=[set() for _ in range(len(rig))]
 for f in af:
  for a,b in zip(f,f[1:]+f[:1]):adjacent[a].add(b);adjacent[b].add(a)
 for _ in range(4):
  mean=np.array([q[k,list(v)].mean(0) if v else q[k,j] for j,v in enumerate(adjacent)])
  q[k]+=.25*weights[:,None]*(mean-q[k])
 smooth_delta=float(np.linalg.norm(q[k]-original[k],axis=1).max()*1000)
 before_contact=q[k].copy()
 bt=BVHTree.FromPolygons(body[k].tolist(),bf)
 for step in range(12):
  worst=0
  for ii,bw in samples:
   x=bw@q[k,ii];loc,n,fi,dd=bt.find_nearest(Vector(x));signed=(Vector(x)-loc).dot(n)
   if dd>.08 or signed>=.007:continue
   need=.007-signed;worst=max(worst,need);w=weights[ii];den=(bw*bw*w).sum()
   q[k,ii]+=np.array(n)[None,:]*((need*bw*w/den)[:,None])
  if worst<.00001:break
 delta=np.linalg.norm(q[k]-before_contact,axis=1);rows.append({'phase':k,'max_local_correction_mm':float(delta.max()*1000),'local_surface_fairing_mm':smooth_delta,'passes':step+1,'last_needed_mm':float(worst*1000)})
 assert delta.max()<.035,'Do not inflate the shell to escape a poor fit'
q[32,rig]=q[0,rig]
np.savez_compressed(D/'native_physics_loop_r54.npz',**data)
(H/'contact_fit.json').write_text(json.dumps({'margin_m':.007,'max_allowed_local_correction_m':.035,'scope':'supported vertices only, pins and free cloth unchanged','samples_per_phase':len(samples),'rows':rows},indent=2)+'\n')
print('## local contact fit',json.dumps(rows),flush=True)
