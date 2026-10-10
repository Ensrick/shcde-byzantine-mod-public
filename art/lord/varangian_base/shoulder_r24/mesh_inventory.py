import bpy,json,sys
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path.insert(0,str(repo/'art/tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);bpy.context.scene.frame_set(257);bpy.context.view_layer.update();rows=[]
for o in bpy.data.objects:
 if o.type!='MESH' or o.hide_render:continue
 v,f=gk.world_mesh(o)
 if not len(v):continue
 if v[:,2].max()<1.2:continue
 rows.append(dict(name=o.name,bounds=[v.min(0).tolist(),v.max(0).tolist()],materials=[m.name if m else None for m in o.data.materials]))
for n in ['Male_Peasant_Arms','Varangian_Armour_Torso','Male_Peasant_Body']:
 o=bpy.data.objects[n];groups={g.index:g.name for g in o.vertex_groups};faces=[]
 for p in o.data.polygons:
  vertices=[o.data.vertices[i] for i in p.vertices]
  weights={}
  for v in vertices:
   for g in v.groups:weights[groups[g.group]]=weights.get(groups[g.group],0)+g.weight/len(vertices)
  faces.append(dict(index=p.index,material=p.material_index,center=list(p.center),weights=weights))
 (out/(n+'.json')).write_text(json.dumps(faces))
(out/'objects.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows),flush=True)
