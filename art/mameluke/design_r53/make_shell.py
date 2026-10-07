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
# Stabilize the crown, preserving the fitted lower haunch and cloth pins.
# Their phase motion is necessary for the swinging thigh; rigidifying them
# required an excessive offset and was rejected.
u=np.clip((original[:,2]-1.23)/.16,0,1);weight=u*u*(3-2*u)
local_old=np.array([(old[k,ids]-t)@R for k,(R,t) in enumerate(frames)])
# Smooth the rest crown itself, before solving its fixed support envelope.
for _ in range(8):
 mean=np.array([X[list(v)].mean(0) if v else X[j] for j,v in enumerate(adj)])
 X+=.25*weight[:,None]*(mean-X)
# Check source triangle interiors, not just vertices: a face can cut through
# a convex haunch while its corners all remain outside.
rt=[]
for f in faces:
 if all(rig[v] for v in f):
  for i in range(1,len(f)-1):rt.append([remap[f[0]],remap[f[i]],remap[f[i+1]]])
rt=np.array(rt);samples=[(np.array([j]),np.array([1.])) for j in range(len(X))]
for f in rt:
 for bary in ((.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)):
  samples.append((f,np.array(bary)))
samples=[(ii,bw) for ii,bw in samples if np.dot(bw,weight[ii])>.02]
margin=.014;passes=[]
for it in range(25):
 largest=0.
 for k,bt in enumerate(trees):
  for ii,bw in samples:
   wp=weight[ii];eff=float(bw@wp)
   pts=(1-wp[:,None])*local_old[k,ii]+wp[:,None]*X[ii];x=bw@pts
   loc,n,fi,dist=bt.find_nearest(Vector(x));signed=(Vector(x)-loc).dot(n)
   if dist>.2 or signed>=margin:continue
   needed=margin-signed;largest=max(largest,needed)
   X[ii]+=np.array(n)*(needed/eff)
 maxshift=float(np.linalg.norm((X-original)*weight[:,None],axis=1).max())
 passes.append({'iteration':it,'largest_effective_step_mm':largest*1000,'max_static_profile_change_mm':maxshift*1000})
 print('## shell pass',passes[-1],flush=True)
 assert maxshift<.13, 'Static envelope too large; inspect before proceeding'
 if largest<.00001:break
P=part['positions_R7'].copy();checks=[]
for k,(R,t) in enumerate(frames):
 Q=(1-weight[:,None])*local_old[k]+weight[:,None]*X
 ds=[]
 for x in Q:
  loc,n,fi,dist=trees[k].find_nearest(Vector(x));ds.append((Vector(x)-loc).dot(n))
 checks.append({'phase':k,'signed_nearest_min_mm':min(ds)*1000})
 P[k,ids]=Q@R.T+t
assert min(x['signed_nearest_min_mm'] for x in checks)>7
# The cloth attachment vertices must remain precisely the existing pin path.
boundary={i for f in faces if any(not rig[v] for v in f) for i in f if rig[i]}
assert all(weight[remap[i]]==0 for i in boundary), 'Changed cloth pins require a new native bake'
part['positions_R7']=P
out={n:loop[n].copy() for n in loop.files};out[name][:32,ids]=P[:,ids];out[name][32,ids]=P[0,ids]
np.savez_compressed(D/'native_physics_loop_r53.npz',**out)
np.savez_compressed(D/'rigid_partition_r53.npz',**part)
np.savez_compressed(D/'shell_profile.npz',original=original,profile=X,indices=ids,stabilize_weight=weight,rotations=np.array([r for r,t in frames]),translations=np.array([t for r,t in frames]),body_local=np.array(localbody))
(H/'shell_profile.json').write_text(json.dumps({'source_loop_sha256':hashlib.sha256((W/'native_physics_loop_r51j.npz').read_bytes()).hexdigest(),'spine_anchor_indices':np.where(spine)[0].tolist(),'rigid_vertices':len(ids),'spine_fit_rms_mm':rms,'passes':passes,'checks':checks,'max_static_profile_change_mm':maxshift*1000,'constant_crown_vertices':int((weight==1).sum()),'unchanged_boundary_vertices':len(boundary),'per_phase_crown_shape_change_mm':0.,'scope':'R7 crown stabilized with croup; blend to original fitted haunch; horse/gait, free curtain, cloth pins unchanged exactly'},indent=2)+'\n')
print('## shell profile ready',float(np.linalg.norm(X-original,axis=1).max()*1000),flush=True)
