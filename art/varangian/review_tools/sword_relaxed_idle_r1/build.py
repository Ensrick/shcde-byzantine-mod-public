"""New current-look relaxed idle, preserving accepted local hand and prop mount."""
import bpy,json,math,sys,hashlib
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_relaxed_idle_r1';sys.path[:0]=[str(R/'art/tools'),str(R/'art/varangian/review/danish_straight_legs_r5')];import anim_cookbook as ac,controls
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mat(m):return [list(x) for x in m]
inv=json.loads((O/'inventory.json').read_text(encoding='utf-8'));fit=json.loads((O/'fitted.json').read_text(encoding='utf-8'));S=R/inv['source'];assert sha(S)==inv['source_sha256'];assert not (O/'candidate.blend').exists();bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;sc.frame_set(15);bpy.context.view_layer.update()
# Original accepted local arm/hand/finger pose, native modes/limits remain unchanged.
rig.animation_data_clear();weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];clasps=[bpy.data.objects[n] for n in inv['clasps'] if n!='Broad shoulder drape and clasp fronts'];mounts={'weapon':Matrix(inv['weapon_in_hand']),'shield':Matrix(inv['shield_in_forearm'])}
for n,p in inv['pose'].items():
 b=rig.pose.bones[n];b.rotation_quaternion=p['q'];b.rotation_euler=p['euler'];b.location=p['loc'];b.scale=p['scale']
for setup in fit['native'].values():controls.validate(rig,setup['setup'])
keys={};propkeys={o.name:{} for o in [weapon,shield]+clasps};prev={};pprev={};states=[]
def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([float(f),float(x)])
for row in fit['rows']:
 f=row['frame']
 for n,p in row['body'].items():
  if n.startswith(('thigh_','calf_','foot_')):continue
  b=rig.pose.bones[n];b.rotation_quaternion=Quaternion(p['q']);b.location=p['loc'];b.scale=p['scale']
 for side in 'lr':rig.pose.bones['ball_'+side].matrix_basis=Matrix.Identity(4)
 for k,v in row['controls'].items():controls.set_pose(rig,fit['native'][k]['setup'],v['proximal'],v['flex'],0,v['end'])
 bpy.context.view_layer.update()
 for b in rig.pose.bones:
  if b.rotation_mode=='QUATERNION':
   q=b.rotation_quaternion.copy();q.make_compatible(prev.get(b.name,q));prev[b.name]=q.copy();add(keys,f'pose.bones["{b.name}"].rotation_quaternion',q,f)
  else:add(keys,f'pose.bones["{b.name}"].rotation_euler',b.rotation_euler,f)
  add(keys,f'pose.bones["{b.name}"].location',b.location,f);add(keys,f'pose.bones["{b.name}"].scale',b.scale,f)
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;states.append((f,chest.copy()))
 for o,m in [(weapon,hand@mounts['weapon']),(shield,fore@mounts['shield'])]+[(c,chest@Matrix(inv['clasps'][c.name])) for c in clasps]:
  l,q,s=(turn.matrix_world.inverted()@m).decompose();q.make_compatible(pprev.get(o.name,q));pprev[o.name]=q.copy()
  for name,val in [('location',l),('rotation_quaternion',q),('scale',s)]:add(propkeys[o.name],name,val,f)
action=ac.write_keys('Varangian_Sword_Relaxed_Idle_R1',rig,keys);ac.play(rig,action)
for o in [weapon,shield]+clasps:
 o.animation_data_clear();o.rotation_mode='QUATERNION';ac.play(o,ac.write_keys('Sword relaxed idle | '+o.name,o,propkeys[o.name]))
# Restore the relaxed cloak snapshot on existing walk display meshes; follow breathing chest.
# This is deliberately kinematic, not a new cloth-physics bake.
sc.frame_set(0);bpy.context.view_layer.update();chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;rest_chest=Matrix(inv['rest_chest']);cloak_records=[]
for name,template in [('Walk R2 cloak | Shoulder wrap','Broad shoulder drape and clasp fronts'),('Walk R2 cloak | Back mantle','Varangian back mantle | Corrective bake')]:
 o=bpy.data.objects[name];original=o.matrix_world.copy();local0=original.inverted();sk=o.data.shape_keys;sk.animation_data_clear()
 for k in sk.key_blocks[1:]:k.value=0
 key=o.shape_key_add(name='Relaxed idle fitted rest cloak');key.value=1;points=inv['rest_cloak'][template];assert len(points)==len(key.data)
 for v,p in zip(key.data,points):v.co=local0@chest0@rest_chest.inverted()@Vector(p)
 o.animation_data_clear();o.rotation_mode='QUATERNION';dst={};previous=None
 for f,chest in states:
  m=turn.matrix_world.inverted()@chest@chest0.inverted()@original;l,q,s=m.decompose();q.make_compatible(previous or q);previous=q.copy()
  for path,val in [('location',l),('rotation_quaternion',q),('scale',s)]:add(dst,path,val,f)
 ac.play(o,ac.write_keys('Sword relaxed idle fitted cloak | '+o.name,o,dst));cloak_records.append({'name':name,'template':template,'method':'Original relaxed rest snapshot transported by chest; kinematic, no fresh Cloth solve'})
# Source walk skirt corrective phase keys must not continue playing during the idle.
torso=bpy.data.objects['Varangian_Armour_Torso']
if torso.data.shape_keys:
 torso.data.shape_keys.animation_data_clear()
 for key in torso.data.shape_keys.key_blocks[1:]:key.value=0
sc.frame_start=0;sc.frame_end=90;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'candidate.blend'),compress=False)
(O/'build_receipt.json').write_text(json.dumps({'source':inv['source'],'source_sha256':inv['source_sha256'],'candidate_sha256':sha(O/'candidate.blend'),'action':'Varangian_Sword_Relaxed_Idle_R1','frames':[0,90],'fps':30,'seconds':3,'fitted_sha256':sha(O/'fitted.json'),'cloth':cloak_records,'method':fit['method'],'wrist_rotation_added_degrees':0},indent=2),encoding='utf-8');print('IDLE_CANDIDATE_SAVED',flush=True)
