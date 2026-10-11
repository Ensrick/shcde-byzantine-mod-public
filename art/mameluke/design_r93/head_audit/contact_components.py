"""Classify remaining full-helmet contacts; no mesh/native integration."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;P=H.parents[1];sys.path[:0]=[str(H),str(P/'design_r88')]
import guard as g,helmet_fit as hf
S=json.loads((P/'design_r92/scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects[s['Mameluke_R92_actor_rig']];h=bpy.data.objects['Mameluke_Lower_Helmet_R14'];w=bpy.data.objects['Mameluke_Folded_Helmet_Rim_Wrap_R24'];head=bpy.data.objects['CC0_Head_Only'];head.modifiers['Hide_scalp_covered_by_helmet_R26'].show_viewport=head.modifiers['Hide_scalp_covered_by_helmet_R26'].show_render=False;bpy.context.view_layer.update();F=hf.anatomical_head_frame(rig);Fi=F.inverted()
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
 co=[Fi@h.matrix_world@v.co for v in h.data.vertices];tree=BVHTree.FromPolygons(co,f);pairs=tree.overlap(ht);assert max(a for a,b in pairs)<len(f) and max(b for a,b in pairs)<len(hp)
 stats={};headids=set();affected_head_faces=set()
 for a,b in pairs:
  comp=face_component[a];q=stats.setdefault(comp,dict(pairs=0,helmet_face_ids=set(),head_face_ids=set(),head_original_ids=set()));q['pairs']+=1;q['helmet_face_ids'].add(a);q['head_face_ids'].add(b);q['head_original_ids'].update(hp[b]);headids.update(hp[b]);affected_head_faces.add(b)
 rows=[]
 for c,d in stats.items():
  points=np.array([co[i] for i in components[c]]);hh=np.array([hc[i] for i in d['head_original_ids']]);rows.append(dict(component_first_original_id=min(components[c]),component_vertices=len(components[c]),shell_component=c==find(0),component_bounds_anatomical_m=[points.min(0).tolist(),points.max(0).tolist()],head_contact_bounds_anatomical_m=[hh.min(0).tolist(),hh.max(0).tolist()],pair_count=d['pairs'],head_original_ids=sorted(d['head_original_ids']),head_face_ids=sorted(d['head_face_ids']),helmet_face_ids=sorted(d['helmet_face_ids']),contacts_include_r92_extended_neck=len(d['head_original_ids']&neckids),contacts_include_restored_scalp=len(d['head_original_ids']&scalpids)))
 return dict(full_helmet_head_pairs=len(pairs),contacting_components=len(stats),all_components=len(components),by_component=sorted(rows,key=lambda q:-q['pair_count']),affected_head_original_ids=sorted(headids),r92_neck_vertex_contact_count=len(headids&neckids),restored_scalp_contact_count=len(headids&scalpids),head_contact_bounds_anatomical_m=[np.array([hc[i] for i in headids]).min(0).tolist(),np.array([hc[i] for i in headids]).max(0).tolist()])
before=collect();hf.pure_uniform_kit(rig,h,w,1.075,.009);after=collect();(H/'contact_components_receipt.json').write_text(json.dumps(dict(source_sha256=S['scene_sha256'],before=before,after=after,coverage='Actual face-index contact classification, full restored R92 skull. Existing raw helmet has rigid bone parent and no evaluated geometry modifier. In-memory uniformkit only; baseline neck remains R92 rejected extended skin.'),indent=2));print('## Wholekit contact localization',json.dumps({k:v for k,v in after.items() if k not in ['by_component','affected_head_original_ids']}),flush=True);print('## Baseline wholekit crossings',before['full_helmet_head_pairs'],before['contacting_components'],flush=True);assert g.sha(S['scene'])==S['scene_sha256']
