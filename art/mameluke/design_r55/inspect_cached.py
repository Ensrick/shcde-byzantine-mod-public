"""Read-only inventory of cached original-geometry scene; no scene assembly."""
import bpy, json
from pathlib import Path
H = Path(__file__).resolve().parent
rows = []
for o in bpy.data.objects:
    if o.type == 'ARMATURE' or any(s in o.name for s in ('Hind_Quarter', 'Upper_Tail', 'Arched_Tail', 'Rigid', 'Resting', 'Driver', 'Turntable', 'Body_CC0')):
        rows.append({'name':o.name,'type':o.type,'scene':o.name in bpy.context.scene.objects,
                     'parent':o.parent.name if o.parent else None,'hidden':o.hide_render,
                     'verts':len(o.data.vertices) if o.type=='MESH' else None,
                     'mods':[(m.name,m.type,m.show_viewport,getattr(getattr(m,'object',None),'name',None),getattr(getattr(m,'target',None),'name',None)) for m in o.modifiers],
                     'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
                     'keys':len(o.data.shape_keys.key_blocks) if o.type=='MESH' and o.data.shape_keys else 0})
(H/'cached_inventory.json').write_text(json.dumps({'frames':[bpy.context.scene.frame_start,bpy.context.scene.frame_end], 'objects':rows},indent=2),encoding='utf-8')
print('## cached scene inventory saved',len(rows),flush=True)
