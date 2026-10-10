from pathlib import Path
import json,hashlib,bpy
H=Path(__file__).resolve().parent; R=H.parents[3]
rec=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())
p=Path(rec['scene']);assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
for o in bpy.context.scene.objects:
 if o.type=='ARMATURE':
  print('## RIG',o.name)
  for b in o.pose.bones:
   if any(s in b.name.lower() for s in ['left','_l','l.']):print('## BONE',b.name,tuple(o.matrix_world@b.head),tuple(o.matrix_world@b.tail))
 elif any(s in o.name.lower() for s in ['shield','arrow','arm','hand','strap']):print('## OBJECT',o.name,o.type,'HIDDEN',o.hide_render,'LOCATION',tuple(o.matrix_world.translation))
