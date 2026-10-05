import bpy,json,sys
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;base=json.loads((H.parent/'design_r29/manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=base['candidate']);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];result={}
for n in ['upperarm_l','lowerarm_l','hand_l']:
 b=rig.pose.bones[n];result[n]={'head':list(rig.matrix_world@b.head),'tail':list(rig.matrix_world@b.tail)}
shield=bpy.data.objects[base['changed_object']];result['shield_origin']=list(shield.matrix_world.translation);result['shield_normal']=list((-shield.matrix_world.to_3x3().col[1]).normalized());result['grip']=base['pivot_world'];(H/'landmarks.json').write_text(json.dumps(result,indent=2));print('## landmarks',json.dumps(result),flush=True)
