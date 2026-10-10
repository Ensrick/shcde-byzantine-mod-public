from pathlib import Path
import json,sys,math
import bpy
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=I['source_scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
names=[b.name for b in rig.pose.bones if any(s in b.name for s in ['spine','neck','Head','ARM_L','ARM_R','hand_','clavicle'])]
rows={n:{'parent':rig.pose.bones[n].parent.name if rig.pose.bones[n].parent else None,'mode':rig.pose.bones[n].rotation_mode,'euler_deg':[math.degrees(v) for v in rig.pose.bones[n].rotation_euler],'world_head':list(rig.matrix_world@rig.pose.bones[n].head),'world_y':list((rig.matrix_world@rig.pose.bones[n].matrix).to_3x3().col[1].normalized()),'constraints':[c.name for c in rig.pose.bones[n].constraints]} for n in names}
props={n:{'parent':bpy.data.objects[n].parent.name if bpy.data.objects[n].parent else None,'parent_bone':bpy.data.objects[n].parent_bone,'world':[list(r) for r in bpy.data.objects[n].matrix_world]} for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Arabic_Lance_R42','Mameluke_Sabre_Roll_Corrected_R10']}
(H/'inventory.json').write_text(json.dumps({'bones':rows,'props':props,'rig_properties':dict(rig.items())},indent=2),encoding='utf-8')
for n,r in rows.items():
 if 'ARM_' in n or n in ['spine_01','spine_02','spine_03','neck_01','Head']:print('##',n,r['euler_deg'],r['world_y'])
print('## shield mounts',[(n,r['parent'],r['parent_bone']) for n,r in props.items()])
