import bpy,json,hashlib,math
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_body_drive_r7'
SOURCE=ROOT/'art/varangian/review/sword_horizontal_speed_r6/Varangian_Sword_Horizontal_Speed_R6.blend'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()=='b60baf19ab51eba5f27b52ec604b4435d69744dad53607012a62e2e33824dcf0'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for o in sc.objects:
 if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
names=['root','pelvis','spine_01','spine_02','spine_03','clavicle_r','clavicle_l','upperarm_r','thigh_r','calf_r','foot_r','toe_r','thigh_l','calf_l','foot_l','toe_l']
rows=[]
for t in [25,29,35,40,41.4742,43,45.7471,47.1128,53,61.6667,70]:
 sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 rows.append({'frame':t,'bones':{n:{'head':list(rig.matrix_world@rig.pose.bones[n].head),'tail':list(rig.matrix_world@rig.pose.bones[n].tail),'matrix':[list(x) for x in rig.pose.bones[n].matrix],'basis':[list(x) for x in rig.pose.bones[n].matrix_basis]} for n in names if n in rig.pose.bones}})
r={'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'rig_world':[list(x) for x in rig.matrix_world],'rest':{b.name:{'parent':b.parent.name if b.parent else None,'length':b.length,'matrix':[list(x) for x in b.matrix_local]} for b in rig.data.bones},'rows':rows}
(OUT/'source_anatomy.json').write_text(json.dumps(r,indent=2));print('ANATOMY_READY',flush=True)
