"""Reopened sewn-cloak preservation, topology, actual aperture rays and contacts.

Numeric geometry inspection, not author naturalness approval.
"""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=Path(__file__).parent.parent;sys.path[:0]=[str(P),str(P.parents[1]/'tools'),str(P.parents[1]/'reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
folder=Path(bpy.data.filepath).parent;candidate=Path(bpy.data.filepath);r=json.loads((folder/'report.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(candidate)==r['candidate_sha256'];source=Path(r['source']);assert sha(source)==r['source_sha256']
data=np.load(folder/'sewn_display.npz');raw=data['positions'];bridge=data['bridge'];nc=int(data['mantle_vertex_count']);lo,hi=r['review_frames']
def action_snapshot():
 result={}
 for a in bpy.data.actions:
  rows=[]
  for layer in a.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for f in bag.fcurves:rows.append((f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]))
  result[a.name]=cp.digest(rows)
 return result
bpy.ops.wm.open_mainfile(filepath=str(source));snapA,_=cp.snapshot('Shared_Humanoid_CC0_Rig');actA=action_snapshot()
base=json.loads((source.parent/'report.json').read_text());names=[n for n in base['protected_objects'] if n!='Broad shoulder drape and clasp fronts'];refs=[];old_cloth=[]
for step in range(361):
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 refs.append({n:gk.world_mesh(bpy.data.objects[n])[0] for n in names})
 if step in [0,88,118,200,360]:
  vertices=[];tri=[]
  for n in ['Broad shoulder drape and clasp fronts','Lord_R10_Raw_Cloth_Replay']:
   v,t=gk.world_mesh(bpy.data.objects[n]);tri.extend((np.array(t)+len(vertices)).tolist());vertices.extend(v.tolist())
  old_cloth.append((step,np.array(vertices),np.array(tri)))
bpy.ops.wm.open_mainfile(filepath=str(candidate));snapB,_=cp.snapshot('Shared_Humanoid_CC0_Rig');actB=action_snapshot()
changes={cat:[n for n,h in snapA[cat].items() if n not in snapB[cat] or cp.digest(h)!=cp.digest(snapB[cat][n])] for cat in ['meshes','materials','images']}
changes['original_actions']=[n for n,h in actA.items() if actB.get(n)!=h];changes['rest_rig']=[] if cp.digest(snapA['rig'])==cp.digest(snapB['rig']) else ['rig']
assert not any(changes.values()),changes
ob=bpy.data.objects['Lord_R11_Continuous_Cloak'];solid=next(m for m in ob.modifiers if m.type=='SOLIDIFY');solid.show_viewport=False
faces=[list(p.vertices) for p in ob.data.polygons];edges=defaultdict(list)
for f in faces:
 for i,a in enumerate(f):
  b=f[(i+1)%len(f)];edges[tuple(sorted((a,b)))].append((a,b))
nonmanifold=[list(e) for e,uses in edges.items() if len(uses)>2]
orientation=[list(e) for e,uses in edges.items() if len(uses)==2 and uses[0]==uses[1]]
boundary=[e for e,uses in edges.items() if len(uses)==1];joined_edges=[]
for path in [r['hem'],list(range(nc,nc+33))]:
 joined_edges.extend([tuple(sorted((a,b))) for a,b in zip(path,path[1:])])
unsewn=[list(e) for e in joined_edges if len(edges[e])!=2]
assert not unsewn and not nonmanifold and not orientation,(unsewn,nonmanifold,orientation)
rows=[];max_body=0;max_display=0;smallest_area=1e9;bridge_crossings=[]
for step,ref in enumerate(refs):
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 for n,v in ref.items():
  q,t=gk.world_mesh(bpy.data.objects[n]);assert q.shape==v.shape
  if len(v):max_body=max(max_body,float(np.linalg.norm(q-v,axis=1).max()))
 q,t=gk.world_mesh(ob);alpha=f-int(f);index=int(f)-lo;expected=raw[index] if alpha==0 else (1-alpha)*raw[index]+alpha*raw[index+1]
 max_display=max(max_display,float(np.linalg.norm(q-expected,axis=1).max()))
 a=q[bridge];areas=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)/2;smallest_area=min(smallest_area,float(areas.min()))
 tree=BVHTree.FromPolygons(q.tolist(),bridge.tolist(),all_triangles=True);hits={}
 for n,v in ref.items():
  if len(v):
   count=len(tree.overlap(gk.world_bvh(bpy.data.objects[n])))
   if count:hits[n]=count
 if hits:bridge_crossings.append(dict(frame=f,crossings=hits))
 if step%60==0:print('## Seam audit',f,'new bridge pairs',sum(hits.values()),flush=True)
assert max_body<1e-5 and max_display<1e-5
# Aperture regression: render-relevant orthographic rear rays through bridge
# interiors. Compare actual original thick cloth against the sewn display.
solid.show_viewport=True;observations=[]
for step,v,t in old_cloth:
 f=lo+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 current=gk.world_bvh(ob);old=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
 direction=Vector((0,-np.cos(np.pi/6),-np.sin(np.pi/6)))
 positions=raw[int(f)-lo][bridge].mean(1);missed=[];repaired=[]
 for i,point in enumerate(positions):
  origin=Vector(point)-direction*6
  if old.ray_cast(origin,direction,12)[0] is None:
   missed.append(i)
   if current.ray_cast(origin,direction,12)[0] is not None:repaired.append(i)
 observations.append(dict(frame=f,baseline_aperture_rays=len(missed),sewn_hits=len(repaired),unfilled_rays=sorted(set(missed)-set(repaired))))
result=dict(candidate=str(candidate),candidate_sha256=sha(candidate),protected_asset_changes=changes,body_error_m=max_body,display_error_m=max_display,samples=361,
 topology=dict(bridge_faces=len(bridge),unsewn_shared_edges=unsewn,nonmanifold_edges=nonmanifold,inconsistent_orientation_edges=orientation,outer_boundary_edges=len(boundary)),
 minimum_bridge_area_m2=smallest_area,new_bridge_body_crossings=bridge_crossings,aperture_rays=observations,
 author_approved=False,scope='Actual reopened original-asset/body preservation, declared combined surface replay, shared seam-edge topology, bridge-only base-surface/body crossings, rear30-degree actual-shell aperture rays at5 poses. Not full thick-shell clearance, continuous collision or author approval.')
(folder/'seam_audit.json').write_text(json.dumps(result,indent=2)); assert not bridge_crossings and smallest_area>1e-10; assert sum(o['baseline_aperture_rays'] for o in observations)>0 and all(not o['unfilled_rays'] for o in observations);print('## Seam results',json.dumps({k:result[k] for k in ['body_error_m','display_error_m','minimum_bridge_area_m2','topology','aperture_rays']}),flush=True)
