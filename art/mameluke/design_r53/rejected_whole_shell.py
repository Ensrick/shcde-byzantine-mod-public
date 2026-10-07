"""Constant croup shell: fit spine motion, keep top shape, clear whole stride."""
from pathlib import Path
import bpy,numpy as np,json,sys,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r53';D.mkdir(exist_ok=True)
sys.path.insert(0,str(H.parent/'design_r51'));import rigid_partition as rp
cap=np.load(W/'capture.npz');part=dict(np.load(W/'rigid_partition_r51j.npz'));hw=np.load(W/'horse_weights.npz');body=cap['collider_Horse'];loop=np.load(W/'native_physics_loop_r51j.npz');name='Cataphract_R7_Hind_Quarter_Armor';old=loop[name];rig=part['rigid_R7'];ids=np.where(rig)[0];B0=body[0]
meta=json.loads((W/'capture_topology.json').read_text());bf=meta['collider_faces']['Horse'];faces=meta['topology'][name]
spine=(np.abs(B0[:,0])<.075)&(B0[:,1]>.05)&(B0[:,1]<.65)&(B0[:,2]>1.25)&(hw['upper_leg']<.1)&(hw['lower_leg']<.1)
assert spine.sum()==118
frames=[];localbody=[];rms=[]
for b in body:
 A=B0[spine];B=b[spine];ca=A.mean(0);cb=B.mean(0);U,S,Vt=np.linalg.svd((A-ca).T@(B-cb));R=Vt.T@np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))])@U.T;t=cb-R@ca
 frames.append((R,t));localbody.append((b-t)@R);rms.append(float(np.sqrt(np.mean(np.sum((A@R.T+t-B)**2,axis=1)))*1000))
trees=[BVHTree.FromPolygons(b.tolist(),bf) for b in localbody]
ref=old[0].copy();X=ref[ids].copy();original=X.copy();tri,_=rp.triangulate(faces);normals=rp.vertex_normals(ref,tri)[ids]
# Fix normal orientation using reference body. No phase-dependent reshaping.
for j,x in enumerate(X):
 loc,n,fi,dist=trees[0].find_nearest(Vector(x))
 if normals[j]@np.array(n)<0:normals[j]*=-1
adj=[set() for _ in ids];remap={int(v):j for j,v in enumerate(ids)}
for f in faces:
 for a,b in zip(f,f[1:]+f[:1]):
  if a in remap and b in remap:adj[remap[a]].add(remap[b]);adj[remap[b]].add(remap[a])
# A static, locally smoothed displacement clears the moving hip envelope.
# It is solved once across the whole stride; never inflates frame by frame.
margin=.012;passes=[]
for it in range(12):
 shift=np.zeros(len(X))
 for bt in trees:
  for j,x in enumerate(X):
   loc,n,fi,dist=bt.find_nearest(Vector(x));signed=(Vector(x)-loc).dot(n)
   if dist>.2 or signed>=margin:continue
   alignment=float(normals[j]@np.array(n))
   if alignment>.15:shift[j]=max(shift[j],(margin-signed)/alignment)
 delta=normals*shift[:,None]
 for _ in range(3):
  averaged=np.array([delta[list(v)].mean(0) if v else delta[j] for j,v in enumerate(adj)])
  # Spread local corrections without weakening the constrained node.
  projected=np.maximum(np.sum(averaged*normals,axis=1),shift)
  delta=normals*projected[:,None]
 X+=delta
 maxshift=float(np.linalg.norm(X-original,axis=1).max())
 passes.append({'iteration':it,'largest_step_mm':float(shift.max()*1000),'max_static_profile_change_mm':maxshift*1000})
 print('## shell pass',passes[-1],flush=True)
 assert maxshift<.13, 'Static envelope too large; inspect before proceeding'
 if shift.max()<.00001:break
checks=[]
for k,bt in enumerate(trees):
 ds=[]
 for x in X:
  loc,n,fi,dist=bt.find_nearest(Vector(x));ds.append((Vector(x)-loc).dot(n))
 checks.append({'phase':k,'signed_nearest_min_mm':min(ds)*1000})
assert min(x['signed_nearest_min_mm'] for x in checks)>8
P=part['positions_R7'].copy()
for k,(R,t) in enumerate(frames):P[k,ids]=X@R.T+t
part['positions_R7']=P
np.savez_compressed(D/'rigid_partition_r53.npz',**part)
np.savez_compressed(D/'shell_profile.npz',original=original,profile=X,indices=ids,rotations=np.array([r for r,t in frames]),translations=np.array([t for r,t in frames]),body_local=np.array(localbody))
(H/'shell_profile.json').write_text(json.dumps({'source_loop_sha256':hashlib.sha256((W/'native_physics_loop_r51j.npz').read_bytes()).hexdigest(),'spine_anchor_indices':np.where(spine)[0].tolist(),'rigid_vertices':len(ids),'spine_fit_rms_mm':rms,'passes':passes,'checks':checks,'max_static_profile_change_mm':float(np.linalg.norm(X-original,axis=1).max()*1000),'per_phase_shape_change_mm':0.,'scope':'R7 resting region only; one constant shell transformed with the croup; horse body and gait unchanged; new cloth bake required'},indent=2)+'\n')
print('## shell profile ready',float(np.linalg.norm(X-original,axis=1).max()*1000),flush=True)
