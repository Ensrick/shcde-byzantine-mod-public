import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_celebrate_r1'
p=ROOT/'art/varangian/review/sword_backswing_r4/Varangian_Sword_Backswing_R4.blend'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045'
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for o in bpy.context.scene.objects:
 if o.type=='MESH':o.hide_viewport=True
rows=[]
for f in range(25,49):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update()
 rows.append({'frame':f,'hand':[float(x) for x in rig.pose.bones['hand_r'].head],'elbow':[float(x) for x in rig.pose.bones['lowerarm_r'].head], 'weapon_matrix':[list(x) for x in bpy.data.objects['Varangian_Core_sword_shield_Weapon'].matrix_world]})
rec={'actions':[{'name':a.name,'range':list(a.frame_range)} for a in bpy.data.actions], 'poses':rows,'rig_bones':[b.name for b in rig.pose.bones]}
(OUT/'source_inspection.json').write_text(json.dumps(rec,indent=2));print('INSPECTED',flush=True)
