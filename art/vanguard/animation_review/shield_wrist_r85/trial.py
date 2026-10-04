"""Disposable anatomical alignment trial; preserve shield and throwing motion."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'javelin_release_peak_r84/manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];old=bpy.data.actions[m['action']];ps=rig.pose.bones;scene=bpy.context.scene;h.c.ac.play(rig,old)
scene.frame_set(1);bpy.context.view_layer.update()
# Identify the actual current fingers, not a stale socket from another idle.
def fist_center():
 points=[ps[f'{finger}_0{i}_l'].head.copy() for finger in ('index','middle','ring','pinky') for i in (1,2,3)]
 points += [ps[f'{finger}_03_l'].tail.copy() for finger in ('index','middle','ring','pinky')]
 return sum(points,Vector())/len(points)
center_local=ps['hand_l'].matrix.inverted()@fist_center();socket=Matrix.Translation(center_local);samples=[]
for i in range(481):
 f=1+i*.25;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 samples.append((f,{n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()},[bpy.data.objects[n].matrix_world.copy() for n in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C')]))
changed='pose.bones["hand_l"].rotation_quaternion';curves=h.c.ac.channelbag(old).fcurves;keys={(c.data_path,c.array_index):[float(v) for p in c.keyframe_points for v in p.co] for c in curves if c.data_path!=changed};newkeys={i:[] for i in range(4)}
props=[bpy.data.objects[n] for n in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C')];propkeys=[{},{}];last=None;rows=[]
for p in props:p.rotation_mode='QUATERNION'
for f,basis,worlds in samples:
 rig.animation_data_clear()
 for n,(q,l,s) in basis.items():ps[n].rotation_quaternion=q;ps[n].location=l;ps[n].scale=s
 bpy.context.view_layer.update();hand=ps['hand_l'];wrist=hand.head.copy();oldpalm=rig.matrix_world@hand.matrix@socket
 fore=(wrist-ps['lowerarm_l'].head).normalized();knuckle=(ps['middle_01_l'].head-wrist).normalized()
 rot=knuckle.rotation_difference(fore).to_matrix()@hand.matrix.to_3x3().normalized();hand.matrix=Matrix.Translation(wrist)@rot.to_4x4();bpy.context.view_layer.update()
 q=hand.rotation_quaternion.copy()
 if last is not None:q.make_compatible(last)
 last=q.copy()
 for i in range(4):newkeys[i].extend((f,q[i]))
 newpalm=rig.matrix_world@hand.matrix@socket;delta=newpalm.translation-oldpalm.translation
 for j,(p,world) in enumerate(zip(props,worlds)):
  axis=world.to_3x3().col[2].normalized();v=oldpalm.translation-world.translation
  nearest=world.translation+axis*v.dot(axis)
  across=(rig.matrix_world.to_3x3()@fore).normalized();across=(across-axis*across.dot(axis)).normalized()
  # Source shaft axes missed the actual fist by ~9cm. Seat them in the actual
  # corrected fingers, preserving the source angles and along-shaft grip height.
  world.translation+=delta+(oldpalm.translation-nearest)+across*((-1 if j==0 else 1)*.0127)
  p.matrix_world=world;bpy.context.view_layer.update()
  for field,vals in [('location',p.location),('rotation_quaternion',p.rotation_quaternion),('scale',p.scale)]:
   for k,v in enumerate(vals):propkeys[j].setdefault((field,k),[]).extend((f,float(v)))
 rows.append({'frame':f,'forearm_knuckle_angle':math.degrees((ps['hand_l'].head-ps['lowerarm_l'].head).angle(ps['middle_01_l'].head-ps['hand_l'].head)),'spare_vs_hand_local_z_deg':math.degrees(newpalm.to_3x3().col[2].normalized().angle(worlds[0].to_3x3().col[2].normalized()))})
for i in range(4):keys[changed,i]=newkeys[i]
new=h.c.ac.write_keys('Vanguard_R85_Straight_Shield_Wrist_TRIAL',rig,keys);h.c.ac.play(rig,new)
for j,p in enumerate(props):h.c.ac.play(p,h.c.ac.write_keys(f'R85_Spare_{j}_TRIAL',p,propkeys[j]))
scene.frame_set(58);bpy.context.view_layer.update();out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-shield-wrist-r85');out.mkdir(parents=True,exist_ok=True);dest=out/'straight_wrist_trial.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m.update(scene=str(dest),sha256=h.sha(dest),source_scene=m['scene'],source_sha256=m['sha256'],source_action=m['action'],action=new.name,raw_render_root=str(out),status='Anatomical shield wrist and seated spare shafts; complete saved checks/review pending',author_review='pending',installed_in_game=False,trial_rows=rows,left_fist_center_hand_local=list(center_local),spare_fit='Correct original ~9cm shaft-line miss; preserve world angles and along-axis height, separate centers +/-12.7mm across corrected fist')
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R85 trial',rows[0],rows[228],flush=True)
