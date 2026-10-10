"""Actual fist mesh/skin/mask inventory. Pure inspection, no source save."""
import bpy,json,hashlib,sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_fist_fit_r1';S=R/'art/varangian/review/sword_adjustment_idles_r2/shield/candidate.blend'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();o=bpy.data.objects['Male_Peasant_Arms'];names={g.index:g.name for g in o.vertex_groups};handnames={side:{i for i,n in names.items() if n.endswith('_'+side) and n.startswith(('hand','index','middle','ring','pinky','thumb'))} for side in 'lr'}
def topology(m):
 m.calc_loop_triangles();counts={};boundary={};bounds={}
 for side,groups in handnames.items():
  ids={v.index for v in m.vertices if sum(g.weight for g in v.groups if g.group in groups)>.5};counts[side]=len(ids);edges={}
  for p in m.polygons:
   if not all(i in ids for i in p.vertices):continue
   for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):
    k=tuple(sorted((a,b)));edges[k]=edges.get(k,0)+1
  boundary[side]=sum(1 for k,n in edges.items() if n==1);v=[o.matrix_world@m.vertices[i].co for i in ids];bounds[side]=[[min(p[k] for p in v),max(p[k] for p in v)] for k in range(3)]
 return {'total_vertices':len(m.vertices),'faces':len(m.polygons),'hand_vertices':counts,'boundary_edges_selected_hand':boundary,'bounds':bounds}
records={};records['raw']=topology(o.data);mods=[]
for m in o.modifiers:
 d={'name':m.name,'type':m.type,'viewport':m.show_viewport,'render':m.show_render}
 if m.type=='MASK':
  d.update({'group':m.vertex_group,'threshold':m.threshold,'invert':m.invert_vertex_group,'smooth':m.use_smooth});g=o.vertex_groups.get(m.vertex_group);d['group_hand_weights']={}
  for s,hs in handnames.items():
   ids=[v for v in o.data.vertices if sum(x.weight for x in v.groups if x.group in hs)>.5];w=[sum(x.weight for x in v.groups if g and x.group==g.index) for v in ids];d['group_hand_weights'][s]={'min':min(w),'max':max(w),'excluded':sum(x<=m.threshold for x in w),'selected':len(ids),'excluded_ids':[v.index for v,x in zip(ids,w) if x<=m.threshold]}
 mods.append(d)
e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());em=e.to_mesh();records['masked']=topology(em);e.to_mesh_clear()
for m in o.modifiers:
 if m.type=='MASK':m.show_viewport=False
bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());em=e.to_mesh();records['unmasked']=topology(em);e.to_mesh_clear()
data={'source':str(S.relative_to(R)),'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'mesh':o.name,'records':records,'modifiers':mods,'finger_pose':{b.name:{'rotation_mode':b.rotation_mode,'basis':[list(x) for x in b.matrix_basis],'head':list(rig.matrix_world@b.head),'tail':list(rig.matrix_world@b.tail)} for b in rig.pose.bones if b.name.endswith('_l') and b.name.startswith(('hand','thumb','index','middle','ring','pinky'))},'shape_keys':[(k.name,k.value) for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []}
(H/'AUDIT.json').write_text(json.dumps(data,indent=2),encoding='utf-8');print(json.dumps({'records':records,'modifiers':mods,'shape_keys':data['shape_keys']},indent=2),flush=True)
