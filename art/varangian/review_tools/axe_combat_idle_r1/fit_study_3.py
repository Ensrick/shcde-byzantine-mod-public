"""Source and rigid axe actual visible geometry; all raw criterion results retained."""
import bpy,json,sys,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_combat_idle_r1';sys.path.insert(0,str(H));sys.path.insert(0,str(R/'art/tools'))
import axe_mount,physical_grip
from mathutils import Vector
S=R/'art/varangian/review/sword_combat_stagger_r6/candidate_a.blend';bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sword=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];axe=bpy.data.objects['Varangian_Core_one_hand_axe_Weapon'];arms=bpy.data.objects['Male_Peasant_Arms'];mount=axe_mount.fit_mount(rig,sword,axe);reports={}
for label,prop in [('source_sword',sword),('mounted_axe',axe)]:
 if label=='mounted_axe':axe_mount.place(rig,axe,mount)
 reports[label]=physical_grip.measure(rig,arms,prop);print('ACTUAL_VISIBLE_GRIP',label,json.dumps(reports[label]),flush=True)
x={'state':'ACTUAL_VISIBLE_GRIP_STUDY','source_sha256':hashlib.file_digest(S.open('rb'),'sha256').hexdigest(),'mount_hand_local':[list(r) for r in mount],'reports':reports,'edge_forward_dot':(axe.matrix_world.to_3x3()@Vector((0,1,0))).normalized().dot(Vector((0,-1,0))),'rig_unchanged':True,'saved_scene':False};(O/'fit_study_3.json').write_text(json.dumps(x,indent=2)+'\n')
