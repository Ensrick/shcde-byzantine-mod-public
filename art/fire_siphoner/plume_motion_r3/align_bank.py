"""Bounded canonical state matching; raw native output remains untouched."""
import json,hashlib,shutil
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1'
r=json.loads((HERE/'cloth_receipt.json').read_text());assert r['complete']
if r.get('display_join_fitting_version')==3:print('R3 joins already aligned');raise SystemExit(0)
clips=r['clips'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();backup=HERE/'native_unaligned';backup.mkdir(exist_ok=True)
def states(label):
 return label.split('_to_') if '_to_' in label else ('rest','rest') if label=='inspection' else (label,label)
# Independent cold-start simulations can settle on different sides of the
# helmet. Pick a common held shape from a convex blend of actual whole-mesh
# endpoint snapshots, minimizing the worst displacement rather than privileging
# an arbitrary first cache. Every vertex uses the same blend weights.
clouds={};canon={};canonical_report={};canonical_cache=HERE/'canonical_held_shapes.npz'
for label,clip in clips.items():
 assert sha(clip['file'])==clip['sha256']
 display=np.load(clip['file'])['display'];a,b=states(label)
 for state,value in ((a,display[0]),(b,display[-1])):clouds.setdefault(state,[]).append(value.copy())
if 'canonical_cache_sha256' in r:
 assert canonical_cache.exists() and sha(canonical_cache)==r['canonical_cache_sha256']
 with np.load(canonical_cache) as z:canon={state:z[state].copy() for state in z.files}
 canonical_report=r['canonical_held_shapes'];clouds={}
for state,snapshots in clouds.items():
 points=np.array(snapshots)
 def radius(center):return float(np.linalg.norm((points-center)*70,axis=2).max()*1000)
 diameter,i,j=max((float(np.linalg.norm((x-y)*70,axis=1).max()*1000),i,j) for i,x in enumerate(points) for j,y in enumerate(points) if i<j)
 weights=np.zeros(len(points));weights[i]=weights[j]=.5;center=np.einsum('i,ijk->jk',weights,points)
 for iteration in range(20):
  previous=radius(center);farthest=int(np.linalg.norm((points-center)*70,axis=2).max(1).argmax())
  options=[(radius(center*(1-u)+points[farthest]*u),u) for u in np.linspace(0,.5,51)]
  best,u=min(options)
  if previous-best<.001:break
  weights*=1-u;weights[farthest]+=u;center=np.einsum('i,ijk->jk',weights,points)
 assert radius(center)<25.,('no bounded common held shape',state,radius(center))
 canon[state]=center;canonical_report[state]={'endpoints':len(points),'diameter_mm':diameter,'max_endpoint_fit_mm':radius(center),'whole_mesh_convex_weights':weights.tolist()}
endpoints=json.loads((OLD/'endpoints.json').read_text())
pending=[]
for label,clip in clips.items():
 if clip.get('join_alignment',{}).get('endpoints_exact'):
  assert sha(clip['file'])==clip['sha256']
  continue
 a,b=states(label)
 if label in ('vertical','diagonal','cheer'):
  phases=endpoints[label]['phases'];p0,p1=phases[0],phases[-1];assert np.max(np.abs(np.array(p0['prop_basis'])-np.array(p1['prop_basis'])))<1e-6
  for bone,x in p0['pose'].items():
   y=p1['pose'][bone];qa,qb=np.array(x[0]),np.array(y[0]);qa/=np.linalg.norm(qa);qb/=np.linalg.norm(qb)
   assert max(min(np.max(np.abs(qa-qb)),np.max(np.abs(qa+qb))),np.max(np.abs(np.array(x[1])-np.array(y[1]))))<1e-6
 path=Path(clip['file']);assert path.parent==HERE/'native' and sha(path)==clip['sha256'];archive=backup/(path.stem+'_'+clip['sha256'][:12]+'.npz')
 if not archive.exists():shutil.copy2(path,archive)
 assert sha(archive)==clip['sha256'],('unaligned archive mismatch',label)
 with np.load(path) as z:data={key:z[key].copy() for key in z.files}
 raw=data['native'];display=data['display'];n=len(display);window=min(round(.35*clip['hz']),max(1,(n-1)//3));first=canon[a]-display[0];last=canon[b]-display[-1]
 if clip['loop'] or label=='aim':
  # Constant held-shape offset through the loop: do not create extra pulses
  # by fading a static equilibrium correction in and out at the loop boundary.
  for i in range(n):display[i]+=first*(1-i/(n-1))+last*i/(n-1)
 else:
  for i in range(window+1):
   u=i/window;fade=1-u*u*u*(u*(u*6-15)+10);display[i]+=first*fade;display[-1-i]+=last*fade
 change=float(np.linalg.norm((display-raw)*70,axis=2).max()*1000);assert change<25.,('join fitting too large',label,change)
 assert np.max(np.abs(display[0]-canon[a]))<1e-12 and np.max(np.abs(display[-1]-canon[b]))<1e-12
 data['display']=display;pending.append((label,path,data,change,a,b,window))
 print('R3 ALIGNED',label,change)
# Check every correction before touching any valid cache. Persist each completed
# replacement and freeze the canonical shapes, so ordinary interrupted retries
# do not recalculate targets from a mixture of fitted and untouched endpoints.
# A torn file/receipt write still stops on its hash check rather than guessing.
if pending and 'canonical_cache_sha256' not in r:
 np.savez_compressed(canonical_cache,**canon)
 r.update(canonical_cache_sha256=sha(canonical_cache),canonical_held_shapes=canonical_report)
 (HERE/'cloth_receipt.json').write_text(json.dumps(r,indent=2))
for label,path,data,change,a,b,window in pending:
 clip=clips[label]
 np.savez_compressed(path,**data);clip.update(unaligned_source_sha256=clip['sha256'],sha256=sha(path),max_display_adjustment_mm=change,join_alignment={'from':a,'to':b,'seconds':window/clip['hz'],'constant_held_shape_offset':clip['loop'] or label=='aim','endpoints_exact':True,'raw_native_unchanged':True})
 (HERE/'cloth_receipt.json').write_text(json.dumps(r,indent=2))
r['canonical_held_shapes']=canonical_report;r['display_join_fitting_version']=3;(HERE/'cloth_receipt.json').write_text(json.dumps(r,indent=2))
