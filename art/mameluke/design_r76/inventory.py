from pathlib import Path
import json,math
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=I['source_scene'])
s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];s.frame_set(1);bpy.context.view_layer.update()
names=[b.name for b in rig.pose.bones if any(t in b.name.lower() for t in ['spine','pelvis','head','neck','clavicle'])]
rows={n:{'parent':rig.pose.bones[n].parent.name if rig.pose.bones[n].parent else None,'mode':rig.pose.bones[n].rotation_mode,'constraints':[{'name':c.name,'type':c.type} for c in rig.pose.bones[n].constraints],'head':list(rig.pose.bones[n].head),'basis':[list(r) for r in rig.pose.bones[n].matrix_basis]} for n in names}
samples=[]
for f in range(1,34):
 s.frame_set(f);bpy.context.view_layer.update();axis=rig.matrix_world.to_3x3().col[2].normalized()
 samples.append({'frame':f,'rig_world_pitch_deg':math.degrees(math.atan2(-axis.y,axis.z)),'head_world':list(rig.matrix_world@rig.pose.bones['Head'].head),'pelvis_world':list(rig.matrix_world@rig.pose.bones['pelvis'].head)})
out={'bones':rows,'samples':samples,'guard':json.loads(rig['cataphract_arm_guard_setup']),'lance_parent':bpy.data.objects['Mameluke_Arabic_Lance_R42'].parent.name if bpy.data.objects['Mameluke_Arabic_Lance_R42'].parent else None}
(H/'inventory.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('Torso chain',[(n,rows[n]['parent'],rows[n]['constraints']) for n in names]);print('Source pitch range',min(x['rig_world_pitch_deg'] for x in samples),max(x['rig_world_pitch_deg'] for x in samples))
