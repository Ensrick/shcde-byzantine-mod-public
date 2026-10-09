"""Guide the shield arm out of the torso during the body-first fall.

Native-length two-bone geometry, no translation/scale edits or feedback into
trunk motion. Prevents the shield-free arm solve folding the board into legs.
"""
import bpy,json,hashlib,math,sys,shutil,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r5';sys.path.insert(0,str(R/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((O/'manifest.json').read_text(encoding='utf-8'));d=json.loads((O/'body_physics.json').read_text(encoding='utf-8'));p=O/m['candidate'];assert sha(p)==m['candidate_sha256']
raw=O/'failed_A_Varangian_Sword_Disease_R5_body.blend'
if 'arm_guide' in m and raw.exists():
 receipt=json.loads((O/'failed_A_body_source_receipt.json').read_text(encoding='utf-8'));assert sha(raw)==receipt['sha256']
 rm=json.loads((O/'failed_A_manifest.json').read_text(encoding='utf-8'));assert rm['body_physics_sha256']==sha(O/'body_physics.json') and 'arm_guide' not in rm
else:
 assert 'arm_guide' not in m,'Do not compound guide corrections on an already guided action';raw=p
bpy.ops.wm.open_mainfile(filepath=str(raw),load_ui=False);raw_input_path=raw;raw_input_sha256=sha(raw);shutil.copyfile(raw,O/'Body_Before_Arm_Guide.blend');sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];order=['upperarm_l','lowerarm_l','hand_l'];keys={};prev={};rows=[]
orig={n:Matrix(d['original_matrices'][n]) for n in order+['spine_03']};handbasis=Matrix(d['original_basis']['hand_l'])
guard_out=Vector((1,-1,0)).normalized()
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];sc.frame_set(0);e=shield.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();_,vectors=np.linalg.eigh(np.cov(np.array([v.co for v in mesh.vertices]).T));shield_normal=Vector(vectors[:,0]);e.to_mesh_clear();board_relative=orig['lowerarm_l'].to_quaternion().inverted()@Matrix(d['shield_strap']['original_shield_matrix']).to_quaternion();last_roll=0
for i in range(325):
 t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 raw={n:rig.pose.bones[n].rotation_quaternion.copy() for n in order}
 shoulder=rig.matrix_world@rig.pose.bones['upperarm_l'].head;chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
 out=shoulder-chest.translation;out.z=0;out.normalize()
 uout=max(0,min(1,(t-10)/26));out=out.lerp(guard_out,uout*uout*(3-2*uout)).normalized()
 usettle=max(0,min(1,(t-48)/24));drop=.05+.07*usettle*usettle*(3-2*usettle)
 target=shoulder+out*.44+Vector((0,0,-drop));reach=target-shoulder;length=reach.length;direction=reach.normalized()
 a=rig.pose.bones['upperarm_l'].length;b=rig.pose.bones['lowerarm_l'].length;assert abs(a-b)<length<a+b
 along=(a*a-b*b+length*length)/(2*length);height=math.sqrt(max(0,a*a-along*along));pole=out*.2+Vector((0,0,-1));pole-=direction*pole.dot(direction);pole.normalize();elbow=shoulder+direction*along+pole*height
 u=max(0,min(1,(t-5)/13));weight=u*u*(3-2*u)
 chest_delta=chest.to_quaternion()@orig['spine_03'].to_quaternion().inverted()
 for n,desired in (('upperarm_l',elbow-shoulder),('lowerarm_l',target-elbow)):
  bone=rig.pose.bones[n];basisloc=bone.location.copy();baseq=chest_delta@orig[n].to_quaternion();q=(baseq@Vector((0,1,0))).rotation_difference(desired.normalized())@baseq
  if n=='lowerarm_l':
   rolls=[deg for deg in range(-70,71,2) if abs(deg-last_roll)<=4]
   roll=max(rolls,key=lambda deg:abs(((q@Quaternion((0,1,0),math.radians(deg))@board_relative)@shield_normal).z));last_roll=roll
   uroll=max(0,min(1,(t-8)/30));roll_weight=uroll*uroll*(3-2*uroll);q=q@Quaternion((0,1,0),math.radians(roll)*roll_weight)
  world=Matrix.LocRotScale(rig.matrix_world@bone.head,q,None);bone.matrix=rig.matrix_world.inverted()@world;guided=bone.rotation_quaternion.copy();bone.location=basisloc;bone.scale=(1,1,1);bone.rotation_quaternion=raw[n].slerp(guided,weight);bpy.context.view_layer.update()
 bone=rig.pose.bones['hand_l'];bone.rotation_quaternion=raw['hand_l'].slerp(handbasis.to_quaternion(),weight);bpy.context.view_layer.update()
 for n in order:
  q=rig.pose.bones[n].rotation_quaternion.copy();q.make_compatible(prev.get(n,q));prev[n]=q.copy()
  for j,v in enumerate(q):keys.setdefault((f'pose.bones["{n}"].rotation_quaternion',j),[]).extend((t,float(v)))
 error=((rig.matrix_world@rig.pose.bones['hand_l'].head)-target).length
 if weight==1:assert error<.005,('Native-length guide target miss',t,error)
 rows.append({'frame':t,'guide_weight':weight,'upperarm_lowerarm_angle_deg':math.degrees((rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head).angle(rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head)),'target_hand_world':list(target),'actual_hand_error_m':error})
ac.replace_keys(rig.animation_data.action,keys);sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=False)
m.update(candidate_sha256=sha(p),body_candidate_sha256=sha(p),arm_input_raw_sha256=raw_input_sha256,arm_guide='Native-length outward two-bone guide blends5..18; gradual forearm roll, later arm settling48..72. Other trunk/head/leg physical keys unchanged. No shield solver feedback.');(O/'manifest.json').write_text(json.dumps(m,indent=2),encoding='utf-8');(O/'arm_guide.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('GUIDED_ARM_READY',flush=True)
