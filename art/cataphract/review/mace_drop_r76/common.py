from pathlib import Path
import hashlib,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
CASE=json.loads((H/'case.json').read_text(encoding='utf-8'))
SRC=json.loads((R/CASE['source_receipt']).read_text(encoding='utf-8'))
SOURCE=Path(SRC['scene']);DEST=W/'Cataphract_Mace_Death_R76_Review.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
def frame(f):
 import bpy
 bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
def select(key):
 import bpy
 for v in SRC['variants']:
  for name in v['parts']:
   o=bpy.data.objects[name];o.hide_render=v['key']!=key;o.hide_set(v['key']!=key)
