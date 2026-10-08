import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
bpy.ops.wm.open_mainfile(filepath=str(R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'))
rows=[{'name':o.name,'type':o.type,'visible':not o.hide_render} for o in bpy.context.scene.objects if o.name.startswith('BR_R122_')]
(O/'source_equipment_inventory.json').write_text(json.dumps(rows,indent=2)+'\n');print('## SOURCE EQUIPMENT',rows)
