"""Complete returning equipped fidgets; original wrist/digits and prop sockets held."""
import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_fidget_idle_r1';P=R/'art/varangian/review/sword_relaxed_idle_r1'
sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
S=P/'candidate.blend';assert sha(S)=='f6eee937cd17293d72211dc9f5b4338623f4d47991b3fedaab9b7d7439ac3648';assert not (O/'candidate.blend').exists()
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
objects=[bpy.data.objects[n] for n in ['Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']]
objects += [o for o in bpy.data.objects if o.type=='MESH' and 'clasp' in o.name.lower() and o not in objects and o.name!='Broad shoulder drape and clasp fronts']
samples=[]
for i in range(241):
 f=i/2;source=f*90/120;sc.frame_set(int(source),subframe=source%1);bpy.context.view_layer.update()
 chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
 samples.append({'frame':f,'bones':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'chest_mounts':{o.name:chest.inverted()@o.matrix_world for o in objects[2:]},'weapon_mount':hand.inverted()@objects[0].matrix_world,'shield_mount':fore.inverted()@objects[1].matrix_world})
rig.animation_data_clear()
for o in objects:o.animation_data_clear()
keys={};propkeys={o.name:{} for o in objects};prev={};p_prev={};observations=[]
def add(dst,path,val,f):
 for i,x in enumerate(val):dst.setdefault((path,i),[]).extend([f,float(x)])
def pulse(f,a,b):return math.sin(math.pi*(f-a)/(b-a))**4 if a<f<b else 0.
def rotate_world_axis(name,axis,degrees):
 b=rig.pose.bones[name];bpy.context.view_layer.update();local=b.matrix.to_3x3().inverted()@Vector(axis);b.rotation_quaternion=b.rotation_quaternion@Quaternion(local,math.radians(degrees))
for row in samples:
 f=row['frame'];a=pulse(f,6,64);b=pulse(f,60,116)
 if f%15==0:print('FIDGET_R2_BUILD',f,flush=True)
 for n,m in row['bones'].items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
 # Distributed torso movement over planted support, then a glance and equipped arm adjustment.
 for n,scale in [('spine_01',1.)]:
  rotate_world_axis(n,(0,0,1),scale*(5*a-4*b));rotate_world_axis(n,(0,1,0),scale*(2*a-2*b))
 rotate_world_axis('neck_01',(0,0,1),6*a-3*b);rotate_world_axis('Head',(0,0,1),12*a-6*b)
 rotate_world_axis('upperarm_l',(1,0,0),-8*a);rotate_world_axis('lowerarm_l',(1,0,0),-6*a)
 rotate_world_axis('upperarm_r',(0,1,0),7*b);rotate_world_axis('upperarm_r',(1,0,0),-4*b);rotate_world_axis('lowerarm_r',(1,0,0),-6*b)
 bpy.context.view_layer.update()
 for bone in rig.pose.bones:
  if bone.rotation_mode=='QUATERNION':
   q=bone.rotation_quaternion.copy();q.make_compatible(prev.get(bone.name,q));prev[bone.name]=q.copy();add(keys,f'pose.bones["{bone.name}"].rotation_quaternion',q,f)
  else:add(keys,f'pose.bones["{bone.name}"].rotation_euler',bone.rotation_euler,f)
  add(keys,f'pose.bones["{bone.name}"].location',bone.location,f);add(keys,f'pose.bones["{bone.name}"].scale',bone.scale,f)
 chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
 mounts={objects[0].name:hand@row['weapon_mount'],objects[1].name:fore@row['shield_mount']};mounts.update({n:chest@m for n,m in row['chest_mounts'].items()})
 for o in objects:
  loc,q,scale=(turn.matrix_world.inverted()@mounts[o.name]).decompose();q.make_compatible(p_prev.get(o.name,q));p_prev[o.name]=q.copy()
  for path,val in [('location',loc),('rotation_quaternion',q),('scale',scale)]:add(propkeys[o.name],path,val,f)
 observations.append({'frame':f,'shield_adjustment':a,'sword_resettle':b,'hand_r_world':list(hand.translation),'left_forearm_world':list(fore.translation)})
ac.play(rig,ac.write_keys('Varangian_Sword_Shield_Fidgets_R1',rig,keys))
for o in objects:o.rotation_mode='QUATERNION';ac.play(o,ac.write_keys('Sword shield fidget | '+o.name,o,propkeys[o.name]))
sc.frame_start=0;sc.frame_end=120;sc.render.fps=30;sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(O/'candidate.blend'),compress=False)
(O/'build_receipt.json').write_text(json.dumps({'source':str(S.relative_to(R)),'source_sha256':sha(S),'candidate_sha256':sha(O/'candidate.blend'),'action':'Varangian_Sword_Shield_Fidgets_R1','frames':[0,120],'fps':30,'observations':observations,'cloth':'Inherited fitted rest cloak follows chest kinematically; no new Cloth simulation','human_reference':'UAL1 Idle_Loop breathing foundation; UAL2 Idle_Shield_Loop quiet coordination. Shield_Break inspected but rejected as impact-like reference. Added glances/arm resettles are authored, not a direct human clip transfer.'},indent=2),encoding='utf-8')
print('FIDGET_SAVED',flush=True)
