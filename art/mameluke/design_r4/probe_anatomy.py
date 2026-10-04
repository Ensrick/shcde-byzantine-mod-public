import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
def loose_parts(me):
 adj=[[] for v in me.vertices]
 for e in me.edges:a,b=e.vertices;adj[a].append(b);adj[b].append(a)
 left=set(range(len(me.vertices)));parts=[]
 while left:
  stack=[min(left)];ids=set()
  while stack:
   i=stack.pop()
   if i in ids:continue
   ids.add(i);stack.extend(x for x in adj[i] if x not in ids)
  left-=ids;parts.append(sorted(ids))
 return parts
bpy.ops.wm.open_mainfile(filepath=str(HERE/'_source/H9_prepared.blend'))
parts=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 for k,ids in enumerate(loose_parts(o.data)):
  points=set(ids);ps=np.array([o.matrix_world@o.data.vertices[int(i)].co for i in ids]);faces=[p.index for p in o.data.polygons if p.vertices[0] in points]
  parts.append({'object':o.name,'part':k,'vertices':ids,'faces':faces,'bounds':[ps.min(0).tolist(),ps.max(0).tolist()],'center':ps.mean(0).tolist()})
(HERE/'_work/scale_parts.json').write_text(json.dumps(parts,indent=2))
for row in parts:
 if len(row['vertices'])>50:print('## SCALE_PART',row['object'],row['part'],len(row['vertices']),row['bounds'],flush=True)
bpy.ops.wm.open_mainfile(filepath=str(HERE/'_source/baseline.blend'));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
rec={'bones':{},'hand_groups':{},'meshes':[]}
for b in rig.pose.bones:
 if b.name.startswith(('hand_','lowerarm_','upperarm_','clavicle_','index_','middle_','ring_','pinky_','thumb_','calf_','foot_','ball_')):
  rec['bones'][b.name]={'rest_head':list(b.bone.head_local),'rest_tail':list(b.bone.tail_local),'world_matrix':list(map(list,rig.matrix_world@b.matrix)), 'basis':list(map(list,b.matrix_basis)),'rotation':list(b.matrix_basis.to_quaternion())}
for o in bpy.context.scene.objects:
 if o.type=='MESH' and not o.hide_render:
  rec['meshes'].append({'name':o.name,'materials':[m.name for m in o.data.materials]})
hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];groups={g.index:g.name for g in hand.vertex_groups}
for side in 'lr':
 ids=[v.index for v in hand.data.vertices if sum(g.weight for g in v.groups if groups[g.group].endswith('_'+side) and groups[g.group].startswith(('hand','index','middle','ring','pinky','thumb')))>.5]
 rec['hand_groups'][side]=ids
(HERE/'_work/anatomy.json').write_text(json.dumps(rec,indent=2));print('## anatomy saved',flush=True)
