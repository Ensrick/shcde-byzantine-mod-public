import bpy,sys,json,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/review/lance_length_r134'))
from lengthen import world
sc=bpy.context.scene;sc.frame_set(sc.frame_start)
out={}
for o in sc.objects:
 if o.type not in ('MESH','CURVE') or o.hide_render:continue
 a=world(o);out[o.name]={'type':o.type,'vertices':len(a),'parent':o.parent.name if o.parent else None,'bounds':[[float(a[:,i].min()),float(a[:,i].max())] for i in range(3)],'center':a.mean(0).tolist(),'keys':len(o.data.shape_keys.key_blocks) if o.type=='MESH' and o.data.shape_keys else 0}
 if any(t in o.name for t in ('Case','Cased','Suspension','Braced')):
  out[o.name]['matrix']=list(map(list,o.matrix_world));out[o.name]['base_local']=[list(v.co) for v in o.data.vertices] if o.type=='MESH' and len(o.data.vertices)<300 else None
(O/'inventory.json').write_text(json.dumps(out,indent=2)+'\n')
print('## R135 current visible assembly inventoried')
