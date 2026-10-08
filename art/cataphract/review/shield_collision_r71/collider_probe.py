"""Read actual collider topology and the blocked original grip at fixed phases."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene
print('## source world',None if s.rigidbody_world is None else {'enabled':s.rigidbody_world.enabled,'baked':s.rigidbody_world.point_cache.is_baked,'members':[(o.name,o.type,len(o.data.vertices) if o.type=='MESH' else 0) for o in s.rigidbody_world.collection.objects]},flush=True)
names=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2'];report=[]
grip=bpy.data.objects['Cataphract_Round_flower_border_grip_R40']
for f in [1,29,41,49,61,73,193]:
 s.frame_set(f);bpy.context.view_layer.update();v,_=gk.world_mesh(grip);p=Vector(v.mean(0));row={'frame':f,'original_grip_center':list(p),'body':{}}
 for n in names:
  o=bpy.data.objects[n];v,t=gk.world_mesh(o);tree=gk.world_bvh(o);q,normal,i,d=tree.find_nearest(p);edges={}
  for tri in t:
   for a,b in [(tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])]:k=tuple(sorted([int(a),int(b)]));edges[k]=edges.get(k,0)+1
  row['body'][n]={'vertices':len(v),'triangles':len(t),'boundary_edges':sum(x==1 for x in edges.values()),'nonmanifold_edges':sum(x>2 for x in edges.values()),'distance_to_grip_m':d,'signed_nearest_normal_distance_m':float((p-q).dot(normal)),'nearest_surface':list(q),'modifiers':[(m.type,m.show_viewport) for m in o.modifiers]}
 report.append(row)
(H/'collider_topology_and_pivot.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('## grip torso nearest',[(r['frame'],r['body'][names[0]]['signed_nearest_normal_distance_m']) for r in report],flush=True)
