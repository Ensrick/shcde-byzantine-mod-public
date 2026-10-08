import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r1'
p=OUT/'Failed_Helmet_Celebration.blend';bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for o in sc.objects:
 if o.type=='MESH' and 'cloak |' in o.name:o.hide_viewport=True
mount=json.loads((OUT/'manifest.json').read_text())['mounts']['Varangian_Core_sword_shield_Weapon']
from mathutils import Matrix
rows=[]
for f in (25,41,51,57,63,67,79,91,106,115):
 sc.frame_set(f);bpy.context.view_layer.update();m=rig.matrix_world@rig.pose.bones['hand_r'].matrix@Matrix(mount)
 rows.append({'frame':f,'joints':{n:list(rig.matrix_world@rig.pose.bones[n].head) for n in ('upperarm_r','lowerarm_r','hand_r','neck_01','Head')},'tip':list(m@Vector((0,0,.885)))})
(OUT/'failed_arm_probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows),flush=True)
