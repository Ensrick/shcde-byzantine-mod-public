from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np,sys
sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
rec=json.loads((H/'teardrop_scene_receipt.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=rec['scene']);s=bpy.context.scene
rows=[]
for f in [14,28,43,49,193]:
 s.frame_set(f);bpy.context.view_layer.update()
 for name in rec['shield_parts']:
  o=bpy.data.objects[name];v,t=gk.world_mesh(o);index=int(v[:,2].argmin());mats=sorted(set(o.material_slots[p.material_index].material.name for p in o.data.polygons if index in p.vertices))
  rows.append({'frame':f,'part':name,'lowest_z':float(v[index,2]),'vertex':index,'materials':mats,'world':v[index].tolist()})
(H/'teardrop_floor_probe.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('## actual lowest vertices',json.dumps(rows),flush=True)
