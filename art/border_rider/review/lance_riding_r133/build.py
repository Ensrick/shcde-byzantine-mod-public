"""Approved gallop lower body + approved lance-ready upper body, native rig.

No geometry, fingers, native joint limits or donor clips are modified.
New action only. Exact R130 shield/cased-bow surfaces are rigidly mounted.
"""
import bpy,sys,json,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
O=Path(__file__).resolve().parent;R=O.parents[3];H=R/'art/border_rider/candidates/shared_mount'
sys.path.insert(0,str(H))
import riding_shot_r80 as motion
import verify_rear_draw_r124 as preservation
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
W=O/'_work';W.mkdir(exist_ok=True)
N=24;FPS=30
NATIVE=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Gaze_Native_R130.blend'
EQUIPPED=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'
EXPECTED={'native':'7c9b9b66e0e37be521773886475220747cc3f79a70fa56b4b852ec1defcd3d8b','equipped':'414e32803cff7fd8873c64d64102c83cc6da54835840a78b05721420cdbc379e'}

def co(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
 a=np.empty((len(me.vertices),3));me.vertices.foreach_get('co',a.ravel());e.to_mesh_clear()
 m=np.array(e.matrix_world);return a@m[:3,:3].T+m[:3,3]

def main():
 assert sha(NATIVE)==EXPECTED['native'] and sha(EQUIPPED)==EXPECTED['equipped']
 # Source gait is evaluated through the same approved seat transport as R109.
 lower=[]
 if '--reuse-gait' in sys.argv:
  bpy.ops.wm.open_mainfile(filepath=str(W/'Border_Rider_Lance_Ready_Gallop_R133_Native.blend'))
  rr=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hr=bpy.data.objects['AnimalArmature']
  for i in range(N+1):
   bpy.context.scene.frame_set(i+1)
   lower.append({'basis':{b.name:b.matrix_basis.copy() for b in rr.pose.bones},'horse':{b.name:b.matrix_basis.copy() for b in hr.pose.bones},'seat':rr.pose.bones['pelvis'].head.copy()})
 else:
  s=motion.setup()
  for i in range(N+1):
   f=motion.lower(s,i/FPS)
   lower.append({'basis':f['pose'].basis(),'horse':f['horse_basis'],'seat':f['pose'].head('pelvis').copy()})
 bpy.ops.wm.open_mainfile(filepath=str(EQUIPPED));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
 source_names=[o.name for o in sc.objects if o.type=='MESH' and (o.name.startswith('BR_R122_') or o.name.startswith('BR_R89_Display_') and 'VikingShiel' in o.name)]
 assert len([n for n in source_names if 'VikingShiel' in n])==3
 frozen=[];frozen_world={}
 dg=bpy.context.evaluated_depsgraph_get()
 for n in source_names:
  o=bpy.data.objects[n];me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)
  label='R133_'+n
  if 'VikingShiel' in n:
   label='R133_VikingShieldWood' if 'Wood' in n else 'R133_VikingShieldHandle' if 'Handle' in n else 'R133_VikingShielRIm'
  obj=bpy.data.objects.new(label,me);obj.matrix_world=o.matrix_world.copy();obj.hide_render=o.hide_render
  frozen.append(obj);frozen_world[obj.name]=o.matrix_world.copy()
 bpy.data.libraries.write(str(W/'equipment.blend'),set(frozen),compress=True)
 names=[o.name for o in frozen]
 bpy.ops.wm.open_mainfile(filepath=str(NATIVE));sc=bpy.context.scene;sc.frame_set(1)
 original=preservation.inventory();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
 reference={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
 low_names=['root','pelvis']+[b.name for b in rig.pose.bones if b.name.startswith(('thigh_','calf_','foot_','ball_'))]
 fingers={n:m for n,m in reference.items() if n.startswith(('index_','middle_','ring_','pinky_','thumb_'))}
 arm_ref={side:(rig.pose.bones['lowerarm_'+side].head-rig.pose.bones['upperarm_'+side].head).length for side in 'lr'}
 shield_anchor=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
 horse_anchor=horse.matrix_world@horse.pose.bones['Torso2'].matrix
 with bpy.data.libraries.load(str(W/'equipment.blend'),link=False) as (a,b):b.objects=names
 shield_root=bpy.data.objects.new('R133_Shield_Forearm_Mount',None);sc.collection.objects.link(shield_root)
 bow_root=bpy.data.objects.new('R133_Bow_Saddle_Mount',None);sc.collection.objects.link(bow_root)
 for obj in b.objects:
  sc.collection.objects.link(obj);world=frozen_world[obj.name]
  # Preserve world-space fitted geometry; animate only its rigid mount.
  root=shield_root if 'VikingShiel' in obj.name else bow_root
  obj.parent=root;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=world
  obj.hide_set(False)
 for name in ('BR_Bow','Warrior_Bow_String','BR_Chi_Rho_Shield_Arm','BR_Spear_Strap'):
  obj=bpy.data.objects.get(name)
  if obj:obj.hide_render=True
 rig.animation_data.action=None
 action=bpy.data.actions.new('Border_Rider_Lance_Ready_Gallop_R133_REVIEW');rig.animation_data.action=action
 horse.animation_data_create();horse.animation_data.action=None
 spear=bpy.data.objects['BR_Spear'];spear_socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@spear.matrix_world
 records=[]
 for i,src in enumerate(lower):
  frame=i+1;sc.frame_set(frame)
  for b in rig.pose.bones:b.matrix_basis=src['basis'][b.name] if b.name in low_names else reference[b.name]
  for b in horse.pose.bones:b.matrix_basis=src['horse'][b.name]
  bpy.context.view_layer.update()
  shield_root.matrix_world=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@shield_anchor.inverted()
  bow_root.matrix_world=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@horse_anchor.inverted()
  for root in (shield_root,bow_root):
   root.rotation_mode='QUATERNION'
   for field in ('location','rotation_quaternion','scale'):root.keyframe_insert(field,frame=frame)
  for b in [*rig.pose.bones,*horse.pose.bones]:
   for field in ('location','rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):b.keyframe_insert(field,frame=frame)
  finger_error=max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)).max()) for n,m in fingers.items())
  grip_error=float(np.abs(np.array(spear.matrix_world)-np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@spear_socket)).max())
  seat_error=(rig.pose.bones['pelvis'].head-src['seat']).length
  length_error=max(abs((rig.pose.bones['lowerarm_'+side].head-rig.pose.bones['upperarm_'+side].head).length-arm_ref[side]) for side in 'lr')
  assert finger_error<3e-6 and grip_error<5e-6 and seat_error<4e-6 and length_error<4e-6,(i,finger_error,grip_error,seat_error,length_error)
  records.append({'frame':frame,'finger_local_error':finger_error,'spear_mount_error':grip_error,'seat_error_m':seat_error,'upperarm_length_error_m':length_error})
 for obj in (rig,horse,shield_root,bow_root):
  for fc in obj.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 # Attach rigid equipment through actual bone transforms at every subframe.
 # Separate sampled object/arm curves otherwise differ very slightly in between
 # whole phases despite agreeing at keys; no slackening of attachment checks.
 for root,target,bone,anchor in ((shield_root,rig,'lowerarm_l',shield_anchor),(bow_root,horse,'Torso2',horse_anchor)):
  root.animation_data_clear();root.matrix_basis=anchor.inverted()
  c=root.constraints.new('COPY_TRANSFORMS');c.target=target;c.subtarget=bone
  c.owner_space=c.target_space='WORLD';c.mix_mode='BEFORE_FULL'
 sc.frame_start=1;sc.frame_end=N+1;sc.render.fps=FPS;sc.render.fps_base=1;sc.frame_set(1)
 after=preservation.inventory()
 for n,v in original[0].items():assert after[0][n]==v,('Original model changed',n)
 dest=W/'Border_Rider_Lance_Ready_Gallop_R133C_Native.blend';bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 (O/'build_receipt.json').write_text(json.dumps({'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),'native_source':NATIVE.relative_to(R).as_posix(),'native_source_sha256':sha(NATIVE),'equipment_source':EQUIPPED.relative_to(R).as_posix(),'equipment_source_sha256':sha(EQUIPPED),'lower_source':'approved R109/R80 gallop through native seat transport','frames':N+1,'fps':FPS,'cycle_seconds':N/FPS,'samples':records,'original_meshes_preserved':len(original[0]),'allowed_changes':'New gait action, limb-preserving upper/lower clip combination, rigid shield and saddle bow mounts; no source model edits','author_review':'pending','installed':False,'cape':'Fresh simulation is a subsequent stage; native scene is not the final rendered candidate.'},indent=2)+'\n')
 print('R133 native gait saved',dest,flush=True)

if __name__=='__main__':main()
