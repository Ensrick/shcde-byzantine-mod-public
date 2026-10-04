import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
bpy.ops.wm.open_mainfile(filepath=str(R/ref['scene']))
rows=[]
for o in bpy.context.scene.objects:
 if o.type not in ['MESH','ARMATURE']:continue
 rows.append({'name':o.name,'type':o.type,'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,
 'bone':o.parent_bone,'modifiers':[{'name':m.name,'type':m.type,'object':m.object.name if m.type=='ARMATURE' and m.object else None,'render':m.show_render,'viewport':m.show_viewport} for m in o.modifiers],
 'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
 'keys':list(o.keys()),'materials':[m.name if m else None for m in o.data.materials] if o.type=='MESH' else None,
 'bones':[(b.name,b.parent.name if b.parent else None) for b in o.data.bones] if o.type=='ARMATURE' else None})
(HERE/'inventory.json').write_text(json.dumps({'objects':rows,'actions':[{'name':a.name,'range':list(a.frame_range),'users':a.users} for a in bpy.data.actions],
 'frame':bpy.context.scene.frame_current,'source':ref['scene'],'source_sha256':ref['scene_sha256']},indent=2))
