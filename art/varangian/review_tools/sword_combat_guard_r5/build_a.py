"""Complete controlled combat-ready loop from the retained R4 C checkpoint."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_combat_guard_r5';sys.path.insert(0,str(H));sys.path.insert(0,str(R/'art/varangian/review/danish_straight_legs_r5'));import controls,arm_controls as arm,geometry,guard_style,stance
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();S=R/'art/varangian/review/sword_alert_natural_guard_r4/candidate_c.blend';expected='51345c892f0b8af544e850e5c8ab372ec1fc5a563e2df4fbced6f4e616148780';assert sha(S)==expected;C=O/'candidate_a.blend';assert not C.exists();b=json.loads((S.parent/'build_receipt_c.json').read_text());profile=b['profile'];setups=json.loads((O/'inventory.json').read_text())['varangian']['leg_profiles']
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];names=[q.name for q in rig.pose.bones];source=[]
for j in range(181):
 f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();pb=rig.pose.bones[profile['names']['Shoulder']];eb=rig.pose.bones[profile['names']['Elbow']];rb=rig.pose.bones[profile['names']['ForearmRoll']];source.append({'frame':f,'basis':{q.name:q.matrix_basis.copy() for q in rig.pose.bones},'arm':{**{k:pb[k] for k in ['swing_x','swing_z','twist']},'flex_deg':profile['neutral_flex_deg']+math.degrees(eb.rotation_euler.x),'forearm_roll_deg':math.degrees(rb.rotation_euler.y)}})
sc.frame_set(0);bpy.context.view_layer.update();weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];wm=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;sm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@board.matrix_world;co=[bpy.data.objects[n] for n in b['kinematic_chest_objects']];cm={q.name:(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()@q.matrix_world for q in co};targets={s:rig.matrix_world@rig.pose.bones['foot_'+s].matrix for s in 'lr'}
for s,m in targets.items():m.translation+=Vector((.03 if s=='l' else -.03,-.12 if s=='l' else .06,0))
rig.animation_data.action=None
for ob in [weapon,board]+co:ob.animation_data_clear();ob.rotation_mode='QUATERNION'
keys={};propkeys={q.name:{} for q in [weapon,board]+co};prev={};p_prev={};first={};firstprop={};pre=[];starts=None
def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([f,float(x)])
for row in source:
 f=row['frame']
 for n,m in row['basis'].items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update();stance.body(rig);leg,starts=stance.legs(rig,setups,targets,starts)
 values={**row['arm'],'flex_deg':80+row['arm']['flex_deg']-b['base_controls']['flex_deg']};arm.set_request(rig,profile,values)
 mounted={weapon.name:(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@wm,board.name:(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@sm};mounted.update({n:(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@m for n,m in cm.items()})
 for ob in [weapon,board]+co:ob.matrix_world=mounted[ob.name]
 bpy.context.view_layer.update();g=geometry.elbow_report(rig);obs=arm.validate(rig,profile,g);style=guard_style.validate(rig,weapon,b)
 current={}
 for n in names:
  pb=rig.pose.bones[n];path='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler';value=getattr(pb,path).copy()
  if path=='rotation_quaternion':value.make_compatible(prev.get(n,value));prev[n]=value.copy()
  for channel,val in [(path,value),('location',pb.location),('scale',pb.scale)]:current[f'pose.bones["{n}"].{channel}']=list(val)
 for k in ['swing_x','swing_z','twist']:current[f'pose.bones["{profile["names"]["Shoulder"]}"]["{k}"]']=[values[k]]
 if f==0:first=current.copy()
 if f==90:current=first
 for path,val in current.items():add(keys,path,val,f)
 for ob in [weapon,board]+co:
  q=ob.rotation_quaternion.copy();q.make_compatible(p_prev.get(ob.name,q));p_prev[ob.name]=q.copy();values_prop={'location':list(ob.location),'rotation_quaternion':list(q),'scale':list(ob.scale)}
  if f==0:firstprop[ob.name]=values_prop.copy()
  if f==90:values_prop=firstprop[ob.name]
  for path,val in values_prop.items():add(propkeys[ob.name],path,val,f)
 pre.append({'frame':f,'arm':obs,'style':style,'legs':leg,'elbow_geometry':g})
 if f%15==0:print('COMBAT_PREKEY',f,round(style['blade_elevation_deg'],1),{s:round(v['control_values']['flex'],1) for s,v in leg.items()},flush=True)
ac.play(rig,ac.write_keys('Varangian combat-ready sword guard R5',rig,keys))
for ob in [weapon,board]+co:ac.play(ob,ac.write_keys('R5 retained mount | '+ob.name,ob,propkeys[ob.name]))
sc.frame_start=0;sc.frame_end=90;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();arm.validate(rig,profile,geometry.elbow_report(rig));guard_style.validate(rig,weapon,b);assert sha(S)==expected;bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True)
(O/'prekey_a.json').write_text(json.dumps({'state':'COMPLETE_NATIVE_PREKEY','rows':pre},indent=2)+'\n');fit=json.loads((S.parent/'armpit_fit_i.json').read_text());(O/'inherited_fit.json').write_text(json.dumps(fit,indent=2)+'\n')
allowed=['pelvis','spine_01','spine_02','spine_03','Head',profile['names']['Elbow']]+[setup['controls'][k] for setup in setups.values() for k in ['Proximal','Hinge','End']]
(O/'build_receipt_a.json').write_text(json.dumps({'state':'PROPOSED_SAVED_CHECK_PENDING','source':S.relative_to(R).as_posix(),'source_sha256':expected,'candidate':C.name,'candidate_sha256':sha(C),'profile':profile,'leg_profiles':setups,'allowed_pose_changes':allowed,'allowed_translation_changes':['pelvis'],'new_control_shapes':[],'fitting_key':'__NONE__','fitting_report':'inherited_fit.json','kinematic_chest_objects':list(cm),'weapon_local_axis':b['weapon_local_axis'],'local_hilt_end':b['local_hilt_end'],'local_tip':b['local_tip'],'foot_targets':{s:[list(r) for r in m] for s,m in targets.items()},'frames':[0,90],'fps':30,'source_action':'Original R4 C quiet loop, posture changed through existing guarded controls; original hands and mounts.','stance':'Feet widened60mm total, left120mm forward/right60mm back; pelvis35mm lower/25mm forward;6deg distributed body lean with source head gaze.','blade_style_degrees':[60,78],'author_review':'PENDING'},indent=2)+'\n');print('COMBAT_A_SAVED',sha(C),flush=True)
