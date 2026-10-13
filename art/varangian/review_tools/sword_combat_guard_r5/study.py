"""Native posture/carry study; no candidate saved or guards widened."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_guard_r5';sys.path.insert(0,str(H));sys.path.insert(0,str(R/'art/varangian/review/danish_straight_legs_r5'));import controls,arm_controls as arm,geometry,guard_style,stance
S=R/'art/varangian/review/sword_alert_natural_guard_r4/candidate_c.blend';b=json.loads((S.parent/'build_receipt_c.json').read_text());p=b['profile'];bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.context.view_layer.update();setups=json.loads((O/'inventory.json').read_text())['varangian']['leg_profiles'];targets={s:rig.matrix_world@rig.pose.bones['foot_'+s].matrix for s in 'lr'}
for s,m in targets.items():m.translation+=Vector((.03 if s=='l' else -.03,-.12 if s=='l' else .06,0))
basis={n:q.matrix_basis.copy() for n,q in rig.pose.bones.items()};weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;rig.animation_data.action=None;weapon.animation_data_clear();body_before=list((rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation);stance.body(rig);legrows,starts=stance.legs(rig,setups,targets);rows=[]
base=b['base_controls']
for flex in [80,85,90,95]:
 values={**base,'flex_deg':flex};arm.set_request(rig,p,values);weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();g=geometry.elbow_report(rig);obs=arm.observe(rig,p);style=guard_style.observe(rig,weapon,b)
 try:arm.validate(rig,p,g);guard_style.validate(rig,weapon,b);error=None
 except ValueError as e:error=str(e)
 rows.append({'flex_request_deg':flex,'controls':obs,'guard_style':style,'elbow_geometry':g,'error':error});print('COMBAT_STUDY',flex,round(style['blade_elevation_deg'],1),error,flush=True)
(O/'study.json').write_text(json.dumps({'source_sha256':hashlib.file_digest(S.open('rb'),'sha256').hexdigest(),'targets':{s:[list(r) for r in m] for s,m in targets.items()},'legs':legrows,'pelvis_before':body_before,'pelvis_after':list((rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation),'rows':rows},indent=2)+'\n')
