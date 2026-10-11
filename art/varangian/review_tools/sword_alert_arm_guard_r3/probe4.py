"""Whole arm endpoints with fixed native controls; no saved candidate."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_arm_guard_r3';sys.path.insert(0,str(H));import arm_controls as arm;import geometry
E=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend';G=R/'art/varangian/review/sword_alert_idle_r1/candidate_g.blend';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(E),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];neutral={n:[list(x) for x in rig.pose.bones[n].matrix] for n in ['upperarm_r','lowerarm_r','hand_r']}
bpy.ops.wm.open_mainfile(filepath=str(G),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig.animation_data_clear();bpy.context.view_layer.update();weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;weapon.animation_data_clear();profile=arm.install(rig,neutral);axis=Vector(json.loads((R/'art/varangian/review/sword_alert_point_up_r2/build_receipt_a.json').read_text())['weapon_local_axis']);rows=[]
for ux,uy,uz in [(-.11,-.12,-.16),(-.13,-.12,-.12),(-.16,-.10,-.10)]:
 for fx,fy,fz in [(x,y,z) for x in [-.20,-.15,-.10] for y in [-.03,-.06,-.10] for z in [.18,.24,.30]]:
  request=arm.requested_from_target(rig,profile,(ux,uy,uz),(fx,fy,fz))
  try:arm.set_request(rig,profile,request)
  except ValueError as exc:rows.append({'request':request,'refused':str(exc)});continue
  weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();obs=arm.observe(rig,profile);obs['sword_elevation_deg']=math.degrees(math.asin(max(-1,min(1,(weapon.matrix_world.to_3x3()@axis).normalized().z))));g=geometry.elbow_report(rig);eligible=60<=obs['sword_elevation_deg']<=88 and obs['elbow_outward_m']>=profile['elbow_outward_min_m'] and g['elbow_nearest_chest_m']>=profile['elbow_surface_clearance_min_m'] and all(x['disjoint_chest_pairs']==0 for x in g['parts'].values());rows.append({'target_upper':[ux,uy,uz],'target_forearm':[fx,fy,fz],'request':request,'observed':obs,'geometry':g,'eligible':eligible});print('CONTROL_GEOMETRY_TRIAL',ux,uy,uz,fz,round(obs['sword_elevation_deg'],2),round(obs['elbow_outward_m'],3),round(obs['flex_deg'],1),eligible,flush=True)
(O/'control_probe4.json').write_text(json.dumps({'source':G.relative_to(R).as_posix(),'source_sha256':sha(G),'calibration_source':E.relative_to(R).as_posix(),'calibration_sha256':sha(E),'profile':profile,'rows':rows},indent=2)+'\n');print('CONTROL_GEOMETRY_PROBE_DONE',flush=True)
