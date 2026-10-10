from pathlib import Path
import bpy,json,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());bpy.ops.wm.open_mainfile(filepath=I['source_scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update();o=bpy.data.objects['Mameluke_Arabic_Lance_R42'];v=(o.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
(H/'approved_carry_profile.json').write_text(json.dumps(dict(source=I['source_scene'],sha256=I['source_sha256'],axis_world=list(v),upward_dot=v.z,absolute_vertical_gate=.95,approved_source_fails_absolute_vertical_gate=v.z<.95,scope='R74 author-approved upward carry is inclined, not mathematically vertical. Scope is preserve original carry while transporting seat; not reposition arms or turn lance independently from palm.'),indent=2));print('## approved upward carry actual axis',list(v),flush=True)
