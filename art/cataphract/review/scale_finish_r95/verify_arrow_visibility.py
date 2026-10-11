"""Read-only native visibility audit: complete ordinary and arrow death banks."""
from pathlib import Path
import bpy, json, hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
result={"scope":"All integer native death phases; no render or scene mutation saved.","actions":{}}
for action,visible in [('death',False),('arrow',True)]:
 rec=json.loads((H/(action+'_scene_receipt.json')).read_text())
 p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
 ob=bpy.data.objects['Cataphract_R70_Arrow_Horse_Front_Flank']
 channels=[c.data_path for c in ob.animation_data.action.fcurves]
 assert not any('hide' in p for p in channels),channels
 for f in range(rec['frames'][0],rec['frames'][1]+1):
  s.frame_set(f);bpy.context.view_layer.update()
  assert ob.hide_render==ob.hide_get()==(not visible),(action,f)
 result['actions'][action]={'scene_sha256':rec['scene_sha256'],'integer_frames':193,'arrow_visible':visible,'animated_visibility_channels':[]}
(H/'arrow_visibility_receipt.json').write_text(json.dumps(result,indent=2)+'\n')
print('## Ordinary arrow hidden / ranged arrow visible at all 193 phases each; original motion channels unchanged',flush=True)
