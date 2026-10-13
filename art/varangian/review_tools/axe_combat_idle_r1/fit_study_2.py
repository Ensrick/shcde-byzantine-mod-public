"""Read-only physical grip/shaft source comparison before saving a new candidate."""
import bpy,json,sys,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_combat_idle_r1';sys.path.insert(0,str(H));sys.path.insert(0,str(R/'art/tools'))
import axe_mount,grip_enclosure as ge
from grip_proxy import displayed_hand
from mathutils import Vector
S=R/'art/varangian/review/sword_combat_stagger_r6/candidate_a.blend';bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sword=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];axe=bpy.data.objects['Varangian_Core_one_hand_axe_Weapon'];arms=bpy.data.objects['Male_Peasant_Arms'];mount=axe_mount.fit_mount(rig,sword,axe)
original={p.name:p.matrix_basis.copy() for p in rig.pose.bones};reports={}
for label,prop in [('source_sword',sword),('mounted_axe',axe)]:
 if label=='mounted_axe':axe_mount.place(rig,axe,mount)
 with displayed_hand(arms) as (visible,proof):reports[label]=ge.check_enclosure(rig,visible,prop,grip_center_local_m=(0,0,0),shaft_axis_local=(0,0,1),grip_half_span_m=.07);reports[label]['native_display_equivalence']=proof
 print('ACTUAL_GRIP',label,json.dumps(reports[label]['criteria']),flush=True)
assert max(max(abs(x-y) for a,b in zip(original[p.name],p.matrix_basis) for x,y in zip(a,b)) for p in rig.pose.bones)==0
edge=axe.matrix_world.to_3x3()@Vector((0,1,0));up=axe.matrix_world.to_3x3()@Vector((0,0,1))
x={'state':'READ_ONLY_GRIP_STUDY','source_sha256':hashlib.file_digest(S.open('rb'),'sha256').hexdigest(),'mount_hand_local':[list(r) for r in mount],'reports':reports,'edge_forward_dot':edge.normalized().dot(Vector((0,-1,0))),'shaft_up_fraction':up.normalized().z,'rig_pose_unchanged':True,'saved_scene':False};(O/'fit_study_2.json').write_text(json.dumps(x,indent=2)+'\n');print('AXE_MOUNT_STUDY_COMPLETE',x['edge_forward_dot'],x['shaft_up_fraction'],flush=True)
