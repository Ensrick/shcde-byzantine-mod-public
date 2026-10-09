"""Verify bounded copied-mantle fit and actual changed-patch shell contacts.

Preserve all original cape/unaffected-mantle samples and their captured hashes.
Check every half-native frame. This does not certify unmodified mantle regions.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;r=json.loads((folder/'report.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==r['candidate_sha256']
baseline=folder.parent/'sewn_v1';br=json.loads((baseline/'report.json').read_text())
assert br['source_sha256']==r['source_sha256'] and sha(baseline/'sewn_display.npz')==br['sewn_samples_sha256']
assert sha(folder/'sewn_display.npz')==r['sewn_samples_sha256']
a=np.load(baseline/'sewn_display.npz')['positions'];d=np.load(folder/'sewn_display.npz');b=d['positions'];nc=int(d['mantle_vertex_count']);N=b.shape[1]
fit=np.load(folder/'mantle_fit.npz');w=fit['weights'];allowance=float(fit['allowance']);changed=set(np.flatnonzero(w>0).tolist())
assert len(changed)==r['mantle_fit']['affected_vertices']==50 and allowance==.030
assert a.shape==b.shape and len(w)==nc==1491
cape_error=float(np.linalg.norm(a[:,nc:]-b[:,nc:],axis=2).max())
unaffected_error=float(np.linalg.norm(a[:,:nc][:,w==0]-b[:,:nc][:,w==0],axis=2).max())
delta=np.linalg.norm(b[:,:nc]-a[:,:nc],axis=2)
assert cape_error<1e-5 and unaffected_error<1e-5 and float(delta.max())<=allowance+1e-5
native=json.loads(Path(r['original_r10_report']).read_text());names=[n for n in native['protected_objects'] if n!=r['displayed_mantle']]
ob=bpy.data.objects['Lord_R11_Continuous_Cloak'];lo,hi=r['review_frames'];rows=[];minimum=1e9;shell_count=None
for step in range((hi-lo)*2+1):
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();v,t=gk.world_mesh(ob)
 patch=[face for face in t if all(int(i)%N<nc for i in face) and any(int(i)%N in changed for i in face)]
 if shell_count is None:shell_count=len(patch)
 assert len(patch)==shell_count and shell_count>0
 tree=BVHTree.FromPolygons(v.tolist(),patch,all_triangles=True);hits={}
 for n in names:
  q,_=gk.world_mesh(bpy.data.objects[n])
  if not len(q):continue
  pairs=tree.overlap(gk.world_bvh(bpy.data.objects[n]))
  if pairs:hits[n]=len(pairs)
 cape_faces=[face for face in t if all(int(i)%N>=nc for i in face)]
 pairs=tree.overlap(BVHTree.FromPolygons(v.tolist(),cape_faces,all_triangles=True))
 if pairs:hits['native lower cape']=len(pairs)
 ids=sorted({int(i) for face in patch for i in face});minimum=min(minimum,float(v[ids,2].min()))
 if hits:rows.append(dict(frame=f,contacts=hits))
 if step%60==0:print('## Mantle fit',f,'pairs',sum(hits.values()),flush=True)
result=dict(candidate_sha256=r['candidate_sha256'],samples=(hi-lo)*2+1,changed_vertices=len(changed),patch_shell_triangles=shell_count,
 original_cape_error_m=cape_error,unaffected_mantle_error_m=unaffected_error,maximum_mantle_fit_m=float(delta.max()),
 baseline_sewn_samples_sha256=br['sewn_samples_sha256'],minimum_patch_shell_z=minimum,crossings=rows,pass_fit=not rows and minimum>=-.00001,
 scope='Actual changed50-vertex mantle patch with Solidify vs protected body/equipment and unchanged native lower-cape shell at649 samples, plus fixed30mm fitting bound and untouched raw cape/unaffected mantle samples. Unmodified mantle regions, universal self-contact and continuous collision remain excluded.')
(folder/'mantle_fit_audit.json').write_text(json.dumps(result,indent=2));assert result['pass_fit'],rows[:3]
print('## Mantle fit passed',json.dumps({k:result[k] for k in ['maximum_mantle_fit_m','minimum_patch_shell_z','original_cape_error_m','unaffected_mantle_error_m','patch_shell_triangles']}),flush=True)
