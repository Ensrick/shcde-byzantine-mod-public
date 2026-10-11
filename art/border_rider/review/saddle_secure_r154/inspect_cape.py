import json,sys
from pathlib import Path
import bpy
O=Path(__file__).resolve().parent;R=O.parents[3];bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(x for x in bank['actions'] if x['id']=='standing_aim_0');bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));ob=bpy.data.objects['BR_R89_Loop_Fitted_Cloth']
info={'object':ob.name,'vertices':len(ob.data.vertices),'modifiers':[{ 'name':m.name,'type':m.type,'render':m.show_render,'viewport':m.show_viewport} for m in ob.modifiers],'groups':[{ 'name':g.name,'count':sum(any(w.group==g.index for w in v.groups) for v in ob.data.vertices)} for g in ob.vertex_groups],'keys':len(ob.data.shape_keys.key_blocks) if ob.data.shape_keys else 0,'matrix':[list(x) for x in ob.matrix_world]}
(O/'cape_inventory.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8');print('## CAPE',json.dumps(info))
