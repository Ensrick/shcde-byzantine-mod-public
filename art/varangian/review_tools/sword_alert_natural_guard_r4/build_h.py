"""Complete guarded alert, native shoulder/hinge controls and protected source body."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_natural_guard_r4';sys.path.insert(0,str(H));import arm_controls as arm;import geometry;import guard_style;import armpit_fit_v2 as sleeve_fit
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();S=R/'art/varangian/review/sword_alert_idle_r1/candidate_g.blend';E=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend';expected='338c09b79a5854f8eae43adab93f735384ee614c7873808178f37e1129fcc4bd';assert sha(S)==expected;C=O/'candidate_b.blend';assert not C.exists()
bpy.ops.wm.open_mainfile(filepath=str(E),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];neutral={n:[list(x) for x in rig.pose.bones[n].matrix] for n in ['upperarm_r','lowerarm_r','hand_r']}
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];original_names=[b.name for b in rig.pose.bones];modes={b.name:b.rotation_mode for b in rig.pose.bones};source=[]
for j in range(181):
 f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();source.append({'frame':f,'basis':{b.name:b.matrix_basis.copy() for b in rig.pose.bones}})
sc.frame_set(0);bpy.context.view_layer.update();mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;co=[bpy.data.objects[n] for n in json.loads((R/'art/varangian/review/sword_alert_idle_r1/build_receipt_g.json').read_text())['kinematic_chest_objects']];cm={o.name:(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()@o.matrix_world for o in co};rig.animation_data_clear()
for o in [weapon]+co:o.animation_data_clear();o.rotation_mode='QUATERNION'
profile=arm.install(rig,neutral);base={**arm.requested_from_target(rig,profile,(-.085,-.08,-.2),(-.035,-.18,.11)),'forearm_roll_deg':75};(H/'PROFILE_B.json').write_text(json.dumps(profile,indent=2)+'\n');old=json.loads((R/'art/varangian/review/sword_alert_point_up_r2/build_receipt_a.json').read_text());axis=Vector(old['weapon_local_axis']);arm.set_request(rig,profile,base);fit=sleeve_fit.install(rig,O/'armpit_fit_h.json');keys={};pk={o.name:{} for o in [weapon]+co};prev={};pp={};pre=[]
def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([f,float(x)])
for row in source:
 f=row['frame'];phase=f*math.tau/90
 for n,m in row['basis'].items():rig.pose.bones[n].matrix_basis=m
 values={**base,'swing_x':base['swing_x']+.008*math.sin(phase),'swing_z':base['swing_z']+.004*math.sin(phase+.3)-.004*math.sin(.3),'flex_deg':base['flex_deg']+.6*math.sin(phase+.6)-.6*math.sin(.6),'forearm_roll_deg':base['forearm_roll_deg']+.3*math.sin(phase)};arm.set_request(rig,profile,values);g=geometry.elbow_report(rig);obs=arm.validate(rig,profile,g)
 for n in original_names:
  b=rig.pose.bones[n];assert b.rotation_mode==modes[n]
  if b.rotation_mode=='QUATERNION':q=b.rotation_quaternion.copy();q.make_compatible(prev.get(n,q));prev[n]=q.copy();add(keys,f'pose.bones["{n}"].rotation_quaternion',q,f)
  else:add(keys,f'pose.bones["{n}"].rotation_euler',b.rotation_euler,f)
  add(keys,f'pose.bones["{n}"].location',b.location,f);add(keys,f'pose.bones["{n}"].scale',b.scale,f)
 for prop in ['swing_x','swing_z','twist']:add(keys,f'pose.bones["{profile["names"]["Shoulder"]}"]["{prop}"]',[values[prop]],f)
 add(keys,f'pose.bones["{profile["names"]["Elbow"]}"].rotation_euler',[math.radians(values['flex_deg']-profile['neutral_flex_deg']),0,0],f)
 add(keys,f'pose.bones["{profile["names"]["ForearmRoll"]}"].rotation_euler',[0,math.radians(values['forearm_roll_deg']),0],f)
 targets={weapon.name:(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount};targets.update({n:(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@m for n,m in cm.items()})
 for o in [weapon]+co:
  o.matrix_world=targets[o.name];bpy.context.view_layer.update();q=o.rotation_quaternion.copy();q.make_compatible(pp.get(o.name,q));pp[o.name]=q.copy()
  for path,val in [('location',o.location),('rotation_quaternion',q),('scale',o.scale)]:add(pk[o.name],path,val,f)
 elev=math.degrees(math.asin(max(-1,min(1,(weapon.matrix_world.to_3x3()@axis).normalized().z))));assert 75<=elev<=90,(f,elev);style=guard_style.validate(rig,weapon,old);pre.append({'frame':f,'controls':values,'observed':obs,'elbow_geometry':g,'sword_elevation_deg':elev,'guard_style':style})
 if f%12==0:print('GUARDED_PREKEY',f,round(obs['elbow_outward_m'],3),round(obs['flex_deg'],1),round(elev,1),flush=True)
ac.play(rig,ac.write_keys('Varangian guarded point-up alert R4',rig,keys))
for o in [weapon]+co:ac.play(o,ac.write_keys('R4 retained mount | '+o.name,o,pk[o.name]))
sc.frame_start=0;sc.frame_end=90;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();arm.validate(rig,profile,geometry.elbow_report(rig));assert sha(S)==expected;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=False)
(O/'prekey_b.json').write_text(json.dumps({'state':'COMPLETE_GUARDED_PREKEY','rows':pre},indent=2)+'\n');old=json.loads((R/'art/varangian/review/sword_alert_point_up_r2/build_receipt_a.json').read_text());(O/'build_receipt_b.json').write_text(json.dumps({'state':'PROPOSED_NATIVE_REOPEN_PENDING','source':S.relative_to(R).as_posix(),'source_sha256':expected,'candidate':C.name,'candidate_sha256':sha(C),'frames':[0,90],'fps':30,'fitting_key':sleeve_fit.NAME,'fitting_report':'armpit_fit_h.json','kinematic_chest_objects':list(cm),'weapon_local_axis':list(axis),'local_hilt_end':old['local_hilt_end'],'local_tip':old['local_tip'],'profile':profile,'base_controls':base,'protected_original_bones':original_names,'new_control_shapes':[arm.PREFIX+'ShoulderRing',arm.PREFIX+'ElbowRing',arm.PREFIX+'ForearmRing'],'source_reference':'Original G whole-body Idle_Loop breathing retained; constrained right arm adaptation, no new donor claim.','point_up_style_gate':'New predeclared coupled guard: upper arm35deg from down, elbow drop160mm, hand/blade beside right shoulder, sword75..90deg elevation. These style gates are not human clinical measurements or visual approval.','reference':'Motion Actor Inc Hiroaki Tanaka https://www.youtube.com/watch?v=zK5K4fVVnYw paused front guard0:00; qualitative right-arm relationship only.'},indent=2)+'\n');print('GUARDED_A_SAVED',sha(C),flush=True)
