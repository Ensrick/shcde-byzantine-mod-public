"""New calibrated chain before candidate: measured roll and coupled guard study."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';sys.path.insert(0,str(H));import arm_controls as arm;import geometry
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();S=R/'art/varangian/review/sword_alert_idle_r1/candidate_g.blend';E=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend';hashes={str(p):sha(p) for p in [S,E]}
def load(p):
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();return bpy.data.objects['Shared_Humanoid_CC0_Rig']
rig=load(E);neutral={n:[list(x) for x in rig.pose.bones[n].matrix] for n in ['upperarm_r','lowerarm_r','hand_r']};rig=load(S);weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;rig.animation_data_clear();weapon.animation_data_clear();profile=arm.install(rig,neutral);old=json.loads((R/'art/varangian/review/sword_alert_point_up_r2/build_receipt_a.json').read_text());axis=Vector(old['weapon_local_axis']);rows=[]
for ut in [(-.055,-.075,-.205),(-.07,-.065,-.205),(-.085,-.08,-.2),(-.1,-.10,-.2)]:
 for ft in [(-.015,-.19,.105),(-.035,-.19,.11),(-.035,-.18,.11),(-.02,-.18,.10)]:
  request=arm.requested_from_target(rig,profile,ut,ft);options=[]
  for roll in range(-80,81,5):
   req={**request,'forearm_roll_deg':roll}
   try:arm.set_request(rig,profile,req);obs=arm.validate(rig,profile)
   except ValueError as exc:options=[{'refused':str(exc)}];break
   weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();d=(weapon.matrix_world.to_3x3()@axis).normalized();options.append({'roll':roll,'elevation_deg':math.degrees(math.asin(d.z)),'axis':list(d)})
  if options and 'refused' not in options[0]:
   best=max(options,key=lambda x:x['elevation_deg']);req={**request,'forearm_roll_deg':best['roll']};arm.set_request(rig,profile,req);obs=arm.validate(rig,profile);g=geometry.elbow_report(rig);weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();s,e,w=[Vector(obs[k]) for k in ['shoulder','elbow','wrist']];row={'upper':ut,'forearm':ft,'request':req,'best':best,'observed':obs,'upper_inclination_deg':math.degrees((e-s).angle(Vector((0,0,-1)))),'elbow_drop_m':s.z-e.z,'hilt':list(weapon.matrix_world@Vector(old['local_hilt_end'])),'tip':list(weapon.matrix_world@Vector(old['local_tip'])),'geometry':g};rows.append(row);print('CONTROL_STUDY',ut,ft,best['roll'],round(best['elevation_deg'],1),round(obs['flex_deg'],1),round(g['elbow_nearest_chest_m'],3),flush=True)
  else:rows.append({'upper':ut,'forearm':ft,'request':request,'refused':options})
assert all(sha(Path(p))==v for p,v in hashes.items());(O/'control_study.json').write_text(json.dumps({'state':'STATIC_NATIVE_CONTROL_STUDY_NO_CANDIDATE','source_hashes':hashes,'profile':profile,'rows':rows,'limits':['Not visual acceptance; sampled native static controls and elbow/chest surfaces only.','No save, source meshes and original local hand channels retained.']},indent=2)+'\n');print('CONTROL_STUDY_COMPLETE',flush=True)
