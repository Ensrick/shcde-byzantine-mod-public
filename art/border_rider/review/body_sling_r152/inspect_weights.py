import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];row=json.loads((O/'fitting_manifest.json').read_bytes())['sources'][0];bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));records=[]
for name in ('Warrior_Part_Upper','BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth'):
 o=bpy.data.objects[name];records.append({'name':name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'groups':[{ 'name':g.name,'index':g.index,'members':sum(1 for v in o.data.vertices for q in v.groups if q.group==g.index)} for g in o.vertex_groups],'modifiers':[m.type for m in o.modifiers]})
(O/'weights_inventory.json').write_text(json.dumps(records,indent=2)+'\n');print('## R152 WEIGHTS',json.dumps(records),flush=True)
