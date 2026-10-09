import bpy,json,sys,math
from pathlib import Path
r=Path(__file__).resolve().parents[2]; bank=json.loads((r/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
a=next(a for a in bank['actions'] if a['id']=='moving_aim_0')
bpy.ops.wm.open_mainfile(filepath=str(r/a['candidate']))
rows=[]
for o in bpy.context.scene.objects:
 if 'Warrior_Part_Upper' in o.name or 'Part_Leg_' in o.name or o.type=='ARMATURE':
  rows.append(dict(name=o.name,type=o.type,hidden=o.hide_render,vertices=len(o.data.vertices) if o.type=='MESH' else None,groups=[g.name for g in o.vertex_groups] if o.type=='MESH' else None,shape_keys=[k.name for k in o.data.shape_keys.key_blocks][:12] if o.type=='MESH' and o.data.shape_keys else None))
Path(__file__).with_name('evidence').joinpath('scene-inventory.json').write_text(json.dumps(rows,indent=2))
