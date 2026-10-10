from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))['variants']['lamellar'];bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();rows={}
for name in ['Cataphract_Plume','Cataphract_Helmet','CC0_Head_Only']:
 o=bpy.data.objects[name];v,t=gk.world_mesh(o);rows[name]={'shape_keys':[(s.name,s.value) for s in o.data.shape_keys.key_blocks] if o.data.shape_keys else [],'materials':[m.name for m in o.data.materials],'actual_bounds':[v.min(axis=0).tolist(),v.max(axis=0).tolist()],'raw_world_bounds':[[min((o.matrix_world@q.co)[i] for q in o.data.vertices) for i in range(3)],[max((o.matrix_world@q.co)[i] for q in o.data.vertices) for i in range(3)]]}
o=bpy.data.objects['Cataphract_Helmet'];neighbors=[set() for _ in o.data.vertices]
for e in o.data.edges:
 a,b=e.vertices;neighbors[a].add(b);neighbors[b].add(a)
seen=set();components=[]
for start in range(len(neighbors)):
 if start in seen:continue
 stack=[start];ids=[];seen.add(start)
 while stack:
  i=stack.pop();ids.append(i)
  for j in neighbors[i]-seen:seen.add(j);stack.append(j)
 idset=set(ids);materials={p.material_index for p in o.data.polygons if set(p.vertices).issubset(idset)}
 components.append({'count':len(ids),'materials':list(materials)})
print('## debug',json.dumps({k:{kk:vv for kk,vv in val.items() if kk!='shape_keys'} for k,val in rows.items()}),flush=True)
print('## components',json.dumps(sorted(components,key=lambda x:-x['count'])[:15]),'total',len(components),'keys',len(rows['Cataphract_Plume']['shape_keys']),flush=True)
