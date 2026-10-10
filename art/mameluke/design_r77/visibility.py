from pathlib import Path
import json
import bpy
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rows=[{'name':o.name,'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers],'vertex_groups':list(o.vertex_groups.keys())} for o in bpy.context.scene.objects if o.type=='MESH']
(H/'visibility.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
for r in rows:
 if not r['hidden'] or r['name'] in ['Cataphract_Varangian_Torso_R1','Kenchoo_Body_CC0_Gaits_PROOF']:print('##',r['name'],'hidden',r['hidden'],r['modifiers'])
