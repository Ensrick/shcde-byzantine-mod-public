import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parent
sc=bpy.context.scene;sc.frame_set(sc.frame_start)
out={'frame_range':[sc.frame_start,sc.frame_end], 'fps':sc.render.fps,'objects':{}}
for ob in bpy.data.objects:
 if 'Spear' not in ob.name:continue
 d={'type':ob.type,'hidden':ob.hide_render,'world':list(map(list,ob.matrix_world)), 'parent':ob.parent.name if ob.parent else None,'parent_bone':ob.parent_bone}
 if ob.type=='MESH':
  vs=[list(v.co) for v in ob.data.vertices]
  d.update(vertices=len(vs),bounds=[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)],materials=[m.name if m else None for m in ob.data.materials],keys=[{'name':k.name,'frame':k.frame} for k in ob.data.shape_keys.key_blocks] if ob.data.shape_keys else [])
  d['material_bounds']={}
  for mi,m in enumerate(ob.data.materials):
   inds=sorted({i for p in ob.data.polygons if p.material_index==mi for i in p.vertices})
   if inds:d['material_bounds'][m.name]={'indices':inds,'bounds':[[min(vs[v][i] for v in inds),max(vs[v][i] for v in inds)] for i in range(3)]}
 out['objects'][ob.name]=d
(O/'inventory.json').write_text(json.dumps(out,indent=2)+'\n')
print('## source geometry inventoried')
