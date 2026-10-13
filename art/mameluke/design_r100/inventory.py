from pathlib import Path
import json, sys
import bpy, numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'design_r99'))
import motion as a
S=json.loads((H.parent/'design_r99/idle_scene_receipt.json').read_text(encoding='utf-8'))
assert a.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);a.frame(1)
r=bpy.data.objects[a.ACTOR];o=bpy.data.objects[a.TORSO]
result={'source':S['scene'],'source_sha256':S['scene_sha256'],'torso':o.name,'vertices':len(o.data.vertices),'polygons':len(o.data.polygons),'shape_keys':bool(o.data.shape_keys),'modifiers':[],'bones':{},'regions':{},'visible_hand_meshes':[]}
for m in o.modifiers:
 result['modifiers'].append({k:a.g.value(getattr(m,k)) for k in ['name','type','show_render','show_viewport','use_deform_preserve_volume','use_vertex_groups','vertex_group','invert_vertex_group'] if hasattr(m,k)})
names={g.index:g.name for g in o.vertex_groups}
for n in ['lowerarm_r','hand_r']:
 b=r.pose.bones[n];rest=r.data.bones[n]
 result['bones'][n]={'world_head':list(r.matrix_world@b.head),'world_tail':list(r.matrix_world@b.tail),'rest_head':list(rest.head_local),'rest_tail':list(rest.tail_local),'length':rest.length}
 ids=[v.index for v in o.data.vertices if sum(w.weight for w in v.groups if names[w.group]==n)>.85]
 assert ids
 vertices=a.surface(o)
 result['regions'][n]={'vertices':len(ids),'ids':ids,'world_min':vertices[ids].min(0).tolist(),'world_max':vertices[ids].max(0).tolist(),'raw_min':np.array([o.data.vertices[i].co[:] for i in ids]).min(0).tolist(),'raw_max':np.array([o.data.vertices[i].co[:] for i in ids]).max(0).tolist()}
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or ob.hide_render or ob.name==o.name:continue
 mapping={g.index:g.name for g in ob.vertex_groups}
 ids=[v.index for v in ob.data.vertices if sum(w.weight for w in v.groups if mapping[w.group] in ['hand_r','finger_index_01_r','finger_middle_01_r','finger_ring_01_r','finger_pinky_01_r','thumb_01_r'])>.5]
 if not ids:continue
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 try:
  me.calc_loop_triangles();ts=[t for t in me.loop_triangles if all(i in set(ids) for i in t.vertices)]
  if not ts:continue
  result['visible_hand_meshes'].append({'object':ob.name,'raw_hand_vertices':len(ids),'evaluated_triangles':len(ts),'total_vertices':len(ob.data.vertices),'materials':[m.name for m in ob.data.materials if m]})
 finally:e.to_mesh_clear()
(H/'inventory.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='regions'},indent=2),flush=True)
