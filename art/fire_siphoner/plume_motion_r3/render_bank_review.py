"""Actual saved R3 plume playback; no scene edits are saved back to the master."""
import bpy,sys,json,hashlib,math,shutil
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'transition_cloth_r1';UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(OLD),str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,fs_look,team_review_r22 as team
r=json.loads((HERE/'final_receipt.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
render_root=HERE/'bank_review';render_root.mkdir(exist_ok=True);marker=render_root/'source.json'
if marker.exists():assert json.loads(marker.read_text())['candidate_sha256']==r['candidate_sha256']
else:marker.write_text(json.dumps({'candidate_sha256':r['candidate_sha256']},indent=2))
scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];plume=bpy.data.objects['IB_Helmet10_plume']
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=4;scene.cycles.use_denoising=True;team.apply('red')
for name in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if name in bpy.data.objects:bpy.data.objects[name].hide_render=True
def head():
 location,rotation,scale=(rig.matrix_world@rig.pose.bones[plume.parent_bone].matrix).decompose()
 return Matrix.LocRotScale(location,rotation,Vector((1,1,1)))
def play(pair):
 for owner,key in ((rig,'body'),(prop,'prop'),(plume.data.shape_keys,'plume')):ac.play(owner,bpy.data.actions[pair[key]])
 scene.frame_set(1)
cam=gk.three_quarter_camera(name='FS_R3_Final_Head_Review')
for label in ('inspection','walk','run','vertical','diagonal'):
 pair=r['pairs'][label];play(pair);h0=head();gk.aim_camera(cam,Vector((0,.015,1.64)),(.65,-1,-.04),.60);bpy.context.view_layer.update();mount=h0.inverted()@cam.matrix_world.copy()
 folder=HERE/'bank_review'/label;folder.mkdir(parents=True,exist_ok=True)
 if label=='inspection':
  # Compare the complete final bank with the same old physics bank. Append only
  # in the disposable render process; the final model stays immutable.
  oldc=json.loads((OLD/'cloth_receipt.json').read_text());arr=np.load(oldc['clips']['inspection']['file'])['display'];key_times=[]
  for i,co in enumerate(arr):
   key=plume.shape_key_add(name=f'REVIEW_OLD_{i}',from_mix=False);key.data.foreach_set('co',co.astype(np.float32).ravel());key.interpolation='KEY_LINEAR';key_times.append(float(key.frame))
  values=[v for i,t in enumerate(key_times) for v in (1.+120*i/(len(arr)-1),t)]
  before=ac.write_keys('FS_R3_RENDER_ONLY_BEFORE',plume.data.shape_keys,{('eval_time',0):values})
  samples=(0,12,24,36,48,60) if '--proof' in sys.argv else range(0,61)
  prototype=json.loads((HERE/'preview_receipt.json').read_text())
  for field in ('body','prop','range','fps'):assert pair[field]==prototype['body_prop'][field]
  assert sha(prototype['candidate'])==prototype['candidate_sha256']
  reused={}
  for side,action in (('before',before),('after',bpy.data.actions[pair['plume']])):
   ac.play(plume.data.shape_keys,action);dest=folder/side;dest.mkdir(exist_ok=True)
   for index in samples:
    path=dest/f'{index:03d}.png'
    if path.exists():continue
    if side=='before':
     # Identical old plume/body/camera/lighting already rendered in this work
     # package. Preserve those pixels instead of doing an identical render.
     source=HERE/'frames_head_locked_v2'/'before'/f'{1+index*2:03d}.png'
     assert source.exists();shutil.copy2(source,path);reused[path.name]={'source':str(source),'sha256':sha(source)}
    else:
     t=1.+120*index/60;scene.frame_set(math.floor(t),subframe=t%1);cam.matrix_world=head()@mount;gk.render_png(cam,path,(360,400))
   print('FINAL COMPARISON',side,flush=True)
  if reused:(folder/'reused_before.json').write_text(json.dumps({'prototype_sha256':prototype['candidate_sha256'],'same_unchanged_body_prop_camera_lighting':True,'files':reused},indent=2))
 else:
  for index,u in enumerate(np.linspace(0,1,7)):
   path=folder/f'{index:03d}.png'
   if path.exists():continue
   t=1.+u*(pair['range'][1]-1);scene.frame_set(math.floor(t),subframe=t%1);cam.matrix_world=head()@mount;gk.render_png(cam,path,(360,400))
  print('FINAL PLUME PROOF',label,flush=True)
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
print('FULL BANK REVIEW RENDER FINISHED',flush=True)
