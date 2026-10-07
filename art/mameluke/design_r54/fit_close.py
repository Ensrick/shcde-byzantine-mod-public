"""Conforming upper armor trial. No union-of-stride support envelope."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54';sys.path.insert(0,str(H.parent/'design_r51'));import rigid_partition as rp
source=np.load(W/'native_physics_loop_r51j.npz');oldbody=np.load(W/'capture.npz')['collider_Horse'];body=np.load(D/'horse_weight_probe.npz')['body'];meta=json.loads((W/'capture_topology.json').read_text());bf=meta['collider_faces']['Horse'];tris,_=rp.triangulate(bf)
name='Cataphract_R7_Hind_Quarter_Armor';old=source[name];rig=np.load(W/'rigid_partition_r51j.npz')['rigid_R7'];ids=np.where(rig)[0];af=meta['topology'][name]
boundary={i for f in af if any(not rig[v] for v in f) for i in f if rig[i]}
adj=[set() for _ in range(len(rig))]
for f in af:
 for a,b in zip(f,f[1:]+f[:1]):adj[a].add(b);adj[b].add(a)
dist=np.full(len(rig),999);dist[list(boundary)]=0;front=set(boundary)
for step in range(1,40):
 front={b for a in front for b in adj[a] if rig[b] and dist[b]>step};dist[list(front)]=step
 if not front:break
# Cloth boundary stays exact; the supported panel rapidly blends into close
# surface tracking a few edge rings above it.
u=np.clip(dist[ids]/5,0,1);weight=u*u*(3-2*u)
# Bind the armor to reference-phase native horse triangles, so its attachment
# cannot jump between nearby limbs across a stride.
ti,bw,p,dd=rp.closest_on_triangles(old[0,ids],oldbody[0],tris)
n0=rp.vertex_normals(oldbody[0],tris);n=(bw[:,:,None]*n0[tris[ti]]).sum(1);n/=np.linalg.norm(n,axis=1,keepdims=True)
out={n:source[n].copy() for n in source.files};q=out[name];rows=[]
for k in range(32):
 nk0=rp.vertex_normals(body[k],tris);nk=(bw[:,:,None]*nk0[tris[ti]]).sum(1);nk/=np.linalg.norm(nk,axis=1,keepdims=True)
 pk=(bw[:,:,None]*body[k][tris[ti]]).sum(1)
 oldn0=rp.vertex_normals(oldbody[k],tris);on=(bw[:,:,None]*oldn0[tris[ti]]).sum(1);on/=np.linalg.norm(on,axis=1,keepdims=True)
 op=(bw[:,:,None]*oldbody[k][tris[ti]]).sum(1);rel=old[k,ids]-op
 # Keep the source panel's unique tangential layout rather than collapsing
 # adjacent corners to the same closest body edge.
 rel-=((rel*on).sum(1)-.010)[:,None]*on
 ax=np.cross(on,nk);s=np.linalg.norm(ax,axis=1);c=(on*nk).sum(1);ax/=np.maximum(s,1e-12)[:,None]
 rel=rel*c[:,None]+np.cross(ax,rel)*s[:,None]+ax*(ax*rel).sum(1)[:,None]*(1-c)[:,None]
 target=pk+rel
 q[k,ids]=(1-weight[:,None])*old[k,ids]+weight[:,None]*target
 tree=BVHTree.FromPolygons(body[k].tolist(),bf)
 gap=[tree.find_nearest(Vector(x))[3] for x in q[k,ids][weight==1]]
 rows.append({'phase':k,'core_max_gap_mm':float(max(gap)*1000),'core_mean_gap_mm':float(np.mean(gap)*1000),'core_min_gap_mm':float(min(gap)*1000)})
q[32,ids]=q[0,ids]
assert np.array_equal(q[:,~rig],old[:,~rig]) and np.array_equal(q[:,list(boundary)],old[:,list(boundary)])
np.savez_compressed(D/'native_physics_loop_r54_trial.npz',**out)
np.savez_compressed(D/'fit_bindings.npz',ids=ids,tri=ti,bary=bw,blend=weight)
(H/'fit_close.json').write_text(json.dumps({'supported_vertices':len(ids),'full_fit_vertices':int((weight==1).sum()),'preserved_cloth_pins':len(boundary),'clearance_m':.010,'retained_original_tangential_layout':True,'rows':rows,'method':'fixed native triangle attachments with close per-phase skin tracking; no static swept envelope','status':'intermediate shape trial, local clearance correction still required'},indent=2)+'\n')
print('## close-fit trial',json.dumps(rows),flush=True)
