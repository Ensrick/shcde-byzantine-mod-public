"""Measured left upper-arm reduction; every other R2 pose channel retained."""
import bpy,json,hashlib,sys
from pathlib import Path
from mathutils import Quaternion,Matrix
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_fidget_idle_r1';F=O/'failures/waist_turn_r2'
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
S=F/'candidate.blend';old=json.loads((F/'build_receipt.json').read_text());assert sha(S)==old['candidate_sha256']==sha(O/'candidate.blend')
inv=json.loads((O/'inventory.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];mount=Matrix(inv['shield_in_forearm']);base=Quaternion(inv['pose']['upperarm_l']['q']);keys={};props={};prev={};prev_prop=None;rows=[]
def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([f,float(x)])
for i in range(241):
 f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();b=rig.pose.bones['upperarm_l'];b.rotation_quaternion=base.slerp(b.rotation_quaternion,.5);bpy.context.view_layer.update()
 for bone in rig.pose.bones:
  if bone.rotation_mode=='QUATERNION':
   q=bone.rotation_quaternion.copy();q.make_compatible(prev.get(bone.name,q));prev[bone.name]=q.copy();add(keys,f'pose.bones["{bone.name}"].rotation_quaternion',q,f)
  else:add(keys,f'pose.bones["{bone.name}"].rotation_euler',bone.rotation_euler,f)
  add(keys,f'pose.bones["{bone.name}"].location',bone.location,f);add(keys,f'pose.bones["{bone.name}"].scale',bone.scale,f)
 fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;loc,q,scale=(turn.matrix_world.inverted()@fore@mount).decompose();q.make_compatible(prev_prop or q);prev_prop=q.copy()
 for path,val in [('location',loc),('rotation_quaternion',q),('scale',scale)]:add(props,path,val,f)
 rows.append({'frame':f,'hand_r_world':list(hand.translation),'left_forearm_world':list(fore.translation)})
 if f%30==0:print('FIDGET_R3_BUILD',f,flush=True)
ac.play(rig,ac.write_keys('Varangian_Sword_Shield_Fidgets_R3',rig,keys));shield.animation_data_clear();shield.rotation_mode='QUATERNION';ac.play(shield,ac.write_keys('Fidget R3 left forearm shield',shield,props));sc.frame_start=0;sc.frame_end=120;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'candidate.blend'),compress=False)
old.update({'source':str(S.relative_to(R)),'source_sha256':sha(S),'candidate_sha256':sha(O/'candidate.blend'),'action':'Varangian_Sword_Shield_Fidgets_R3','observations':rows,'correction':'Left upper-arm excursion halved by original-pose interpolation; lower-arm adjustment and all other R2 body/finger/wrist/weapon/cloak channels unchanged. Actual contact amplitude probe grounded choice; whole loop requires saved checks.'})
(O/'build_receipt.json').write_text(json.dumps(old,indent=2),encoding='utf-8');print('FIDGET_R3_SAVED',flush=True)
