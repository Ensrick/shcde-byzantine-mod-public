"""Use actual saved controlled A; coupled shoulder/hinge and fitted-cape gate."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_arm_guard_r3';sys.path.insert(0,str(H));import arm_controls as arm;import geometry
bpy.ops.wm.open_mainfile(filepath=str(R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend'),load_ui=False);bpy.context.scene.frame_set(0);neutral_clavicle=bpy.data.objects['Shared_Humanoid_CC0_Rig'].pose.bones['clavicle_r'].matrix_basis.copy()
b=json.loads((O/'build_receipt_a.json').read_text());S=O/b['candidate'];sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert sha(S)==b['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];profile=b['profile'];rig.animation_data.action=None;rig.pose.bones['clavicle_r'].matrix_basis=neutral_clavicle;bpy.context.view_layer.update();weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;weapon.animation_data_clear();axis=Vector(b['weapon_local_axis']);rows=[]
def tree(n):v,t,w=geometry.surface(n);return BVHTree.FromPolygons(v,t,all_triangles=True)
for ut in [(-.11,-.16,-.10),(-.12,-.14,-.12),(-.13,-.12,-.12),(-.14,-.11,-.12),(-.15,-.09,-.13),(-.11,-.12,-.16)]:
 for ft in [(x,y,z) for x in [-.09,-.11,-.13] for y in [-.09,-.11,-.13] for z in [.14,.18,.22]]:
  request=arm.requested_from_target(rig,profile,ut,ft)
  try:arm.set_request(rig,profile,request)
  except ValueError as exc:rows.append({'target_upper':ut,'target_forearm':ft,'request':request,'refused':str(exc)});continue
  weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();obs=arm.observe(rig,profile);elev=math.degrees(math.asin(max(-1,min(1,(weapon.matrix_world.to_3x3()@axis).normalized().z))));obs['sword_elevation_deg']=elev
  if elev<45:rows.append({'target_upper':ut,'target_forearm':ft,'request':request,'observed':obs,'eligible':False,'reason':'below upward diagonal guard'});continue
  g=geometry.elbow_report(rig);cloak=len(tree('Walk R2 cloak | Shoulder wrap').overlap(tree('Varangian_Armour_Torso')));eligible=cloak==0 and all(z['disjoint_chest_pairs']==0 for z in g['parts'].values()) and g['elbow_nearest_chest_m']>=profile['elbow_surface_clearance_min_m'];rows.append({'target_upper':ut,'target_forearm':ft,'request':request,'observed':obs,'geometry':g,'cloak_torso_pairs':cloak,'eligible':eligible});print('FITTED_GUARD_TRIAL',ut,ft,round(elev,1),cloak,eligible,flush=True)
(O/'control_probe8.json').write_text(json.dumps({'source_sha256':sha(S),'profile':profile,'rows':rows},indent=2)+'\n');print('FITTED_GUARD_PROBE_DONE',flush=True)
