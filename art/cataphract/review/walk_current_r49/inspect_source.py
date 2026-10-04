"""Inventory current protected mount actions without invoking legacy builders."""
import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent
ref=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
p=R/ref['scene'];assert hashlib.sha256(p.read_bytes()).hexdigest()==ref['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p))
out={'source':ref,'armatures':{o.name:{'bones':len(o.data.bones),'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None} for o in bpy.context.scene.objects if o.type=='ARMATURE'},'actions':{a.name:{'range':list(a.frame_range),'curves':len(a.fcurves)} for a in bpy.data.actions}}
(H/'source_inventory.json').write_text(json.dumps(out,indent=2))
print('## current walk source inventory',json.dumps(out),flush=True)
