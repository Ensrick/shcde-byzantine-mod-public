"""Classify remaining full-helmet contacts; no mesh/native integration."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;P=H.parents[1];sys.path[:0]=[str(H),str(P/'design_r88')]
sys.path[:0]=[str(H.parent),str(H.parent/'pose_audit'),str(H.parent/'pose_audit/collar_audit')]
import guard as g,helmet_fit as hf,fit,append_authored_neck,neck_collar_fit
S=json.loads((P/'design_r92/scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256'];fit.open_source();s=bpy.context.scene;rig=bpy.data.objects[s['Mameluke_R92_actor_rig']];h=bpy.data.objects[fit.HELMET];w=bpy.data.objects[fit.WRAP];head=bpy.data.objects[fit.HEAD]
dependency_paths=[Path(neck_collar_fit.__file__),Path(neck_collar_fit.__file__).parent/'lower_neck_selection.json',Path(neck_collar_fit.__file__).parent/'actual_opening.json'];dependencies={str(p):g.sha(p) for p in dependency_paths}
fit.restore_original_neck_and_skull();original_head_count=len(head.data.vertices);authored=append_authored_neck.apply(head,source_floor=1.49);posture=fit.upright_native_neck(.015);collar=neck_collar_fit.apply(head,bpy.data.objects[fit.TORSO],fit.head_frame(),inset_m=.004,depth_m=.007);F=hf.anatomical_head_frame(rig);Fi=F.inverted();newneckids=set(range(original_head_count,len(head.data.vertices)))
parent=list(range(len(h.data.vertices)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in h.data.edges:
 a,b=map(find,e.vertices)
 if a!=b:parent[b]=a
components={}
for i in range(len(parent)):components.setdefault(find(i),[]).append(i)
f=[list(p.vertices) for p in h.data.polygons];face_component=[find(p[0]) for p in f]
ev=head.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();assert len(me.vertices)==len(head.data.vertices);hc=[Fi@ev.matrix_world@v.co for v in me.vertices];hp=[list(p.vertices) for p in me.polygons];assert len(hp)==len(head.data.polygons);ev.to_mesh_clear();ht=BVHTree.FromPolygons(hc,hp)
neckids=set(json.loads((P/'design_r92/scene_receipt.json').read_text())['assembly']['lower_neck_changed']);scalpids=set(json.loads((P/'design_r26/scalp_selection.json').read_text())['vertices']);nasalids=set(json.loads((P/'design_r13/probe.json').read_text())['selected_vertices'])
def collect():
 co=[Fi@h.matrix_world@v.co for v in h.data.vertices];tree=BVHTree.FromPolygons(co,f);pairs=tree.overlap(ht);assert not pairs or (max(a for a,b in pairs)<len(f) and max(b for a,b in pairs)<len(hp))
 stats={};headids=set();affected_head_faces=set()
 for a,b in pairs:
  comp=face_component[a];q=stats.setdefault(comp,dict(pairs=0,helmet_face_ids=set(),head_face_ids=set(),head_original_ids=set()));q['pairs']+=1;q['helmet_face_ids'].add(a);q['head_face_ids'].add(b);q['head_original_ids'].update(hp[b]);headids.update(hp[b]);affected_head_faces.add(b)
 rows=[]
 for c,d in stats.items():
  points=np.array([co[i] for i in components[c]]);hh=np.array([hc[i] for i in d['head_original_ids']]);signed=[]
  for i in components[c]:
   q=ht.find_nearest(co[i]);signed.append(float((co[i]-q[0]).dot(q[1])))
  rows.append(dict(component_first_original_id=min(components[c]),component_vertices=len(components[c]),shell_component=c==find(0),component_bounds_anatomical_m=[points.min(0).tolist(),points.max(0).tolist()],head_contact_bounds_anatomical_m=[hh.min(0).tolist(),hh.max(0).tolist()],pair_count=d['pairs'],head_original_ids=sorted(d['head_original_ids']),head_face_ids=sorted(d['head_face_ids']),helmet_face_ids=sorted(d['helmet_face_ids']),contacts_include_original_lower_neck=len(d['head_original_ids']&neckids),contacts_include_appended_authored_neck=len(d['head_original_ids']&newneckids),contacts_include_restored_scalp=len(d['head_original_ids']&scalpids),helmet_vertex_signed_nearest_head_distance_min_m=min(signed),helmet_vertex_signed_nearest_head_distance_median_m=float(np.median(signed)),negative_signed_vertex_count=sum(x<-.00001 for x in signed)))
 return dict(full_helmet_head_pairs=len(pairs),contacting_components=len(stats),all_components=len(components),by_component=sorted(rows,key=lambda q:-q['pair_count']),affected_head_original_ids=sorted(headids),original_lower_neck_vertex_contact_count=len(headids&neckids),appended_authored_neck_vertex_contact_count=len(headids&newneckids),restored_scalp_contact_count=len(headids&scalpids),head_contact_bounds_anatomical_m=[np.array([hc[i] for i in headids]).min(0).tolist(),np.array([hc[i] for i in headids]).max(0).tolist()] if headids else None)
before=collect();hf.pure_uniform_kit(rig,h,w,1.075,.009);after=collect();full=hf.kit_clearance_audit(rig,h,w,head,bpy.data.objects['CC0_Eyes'],sorted(nasalids));shell=hf.shell_head_audit(rig,h,head,bpy.data.objects['CC0_Eyes']);assert not(H/'contact_components_fitted_receipt.json').exists();assert all(g.sha(p)==sig for p,sig in dependencies.items())
(H/'contact_components_fitted_receipt.json').write_text(json.dumps(dict(source_sha256=S['scene_sha256'],collar_dependencies=dependencies,head_append=authored,native_pose=posture,actual_collar_fit=collar,before=before,after=after,complete_kit=full,shell=shell,coverage='Actual evaluated fitted-neck+nativeupright/15mmseat case. Source skin cut fitted to actual native collar opening before full helmet1.075/+9mm kit. Signed nearest-face projection is a local depth diagnostic, not global solid containment for open neckline or rings. In-memory numerical diagnosis only; no render/native save.'),indent=2));print('## Fittedneck wholekit contact localization',json.dumps({k:v for k,v in after.items() if k not in ['by_component','affected_head_original_ids']}),flush=True);print('## Fittedneck fullkit contacts',json.dumps({k:v for k,v in full.items() if not k.endswith('ids')}),flush=True);assert g.sha(S['scene'])==S['scene_sha256']
