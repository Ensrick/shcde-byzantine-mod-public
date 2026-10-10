from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(R/'art/tools')]
import gear_kit as gk
rec=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']))
s=bpy.context.scene;rein=bpy.data.objects['Cataphract_R10_Leather_Reins']
print('## REINS',len(rein.data.vertices),[(m.name,m.type,m.show_viewport,getattr(m,'is_bound',None)) for m in rein.modifiers], 'parent',rein.parent.name,flush=True)
base=np.array([v.co[:] for v in rein.data.vertices]);print('## BASE',base.min(0).tolist(),base.max(0).tolist(),'half',len(base)//2,flush=True)
for f in [0,6,20,40,55,72]:
 s.frame_set(f);bpy.context.view_layer.update()
 for name in ['Cataphract_R10_Leather_Reins','R79_00_01','R79_00_02','Cataphract_R6_Front_Quarter_Armor','Cataphract_Native_Cloth_Cloak_R1']:
  o=bpy.data.objects[name];v,t=gk.world_mesh(o)
  print('## BOUNDS',f,name,v.min(0).tolist(),v.max(0).tolist(),flush=True)
