"""Multi-angle current model with its saved three-track cloth/action playback."""
import bpy,sys,json,math,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,fs_look,team_review_r22 as team
scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];plume=bpy.data.objects['IB_Helmet10_plume'];r=json.loads((HERE/'final_receipt.json').read_text());pairs=r['pairs'];joins='--joins' in sys.argv;proof='--proof' in sys.argv or joins
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256'],'Render the current receipt, not a superseded scene'
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=4;scene.cycles.use_denoising=True;team.apply('red')
for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
cam=gk.three_quarter_camera(name='FS_Final_Polish_Review');views=[('three_quarter',(2.7,5,-.35)),('side',(1,0,-.08))]
clips=('rest_to_ready','ready_to_rest','rest_to_aim','aim_to_rest','walk','run')
if joins:clips=('rest_to_ready','rest_to_aim','ready_to_aim','rest_to_walk','walk_to_run','rest_to_run','ready_to_vertical','ready_to_diagonal','rest_to_cheer')
elif proof:views=[('front',(0,1,-.08)),('side',(1,0,-.08)),('back',(0,-1,-.08)),('three_quarter',(2.7,5,-.35))];clips=('rest_to_aim','walk','run')
for label in clips:
 p=pairs[label];ac.play(rig,bpy.data.actions[p['body']]);ac.play(prop,bpy.data.actions[p['prop']]);ac.play(plume.data.shape_keys,bpy.data.actions[p['plume']]);end=p['range'][1];frames=[1,(end+1)//2,end] if proof else list(range(1,end+1,2))
 for view,d in views:
  folder=HERE/('join_proof' if joins else 'final_proof' if proof else 'final_frames')/label/view;folder.mkdir(parents=True,exist_ok=True);gk.aim_camera(cam,(-.03,-.22,1.07),d,2.7)
  for f in frames:
   path=folder/f'{f:03d}.png'
   if path.exists():continue
   scene.frame_set(f);gk.render_png(cam,path,(336,368));print('RENDERED FINAL',label,view,f,flush=True)
# Profile crop shows actual strand motion, with the same head/action evaluation.
if not proof:
 p=pairs['inspection'];ac.play(rig,bpy.data.actions[p['body']]);ac.play(prop,bpy.data.actions[p['prop']]);ac.play(plume.data.shape_keys,bpy.data.actions[p['plume']]);folder=HERE/'final_frames'/'plume_detail'/'side';folder.mkdir(parents=True,exist_ok=True)
 gk.aim_camera(cam,(0,.015,1.64),(1,0,-.04),.60)
 for f in range(1,122,2):
  path=folder/f'{f:03d}.png'
  if path.exists():continue
  scene.frame_set(f);gk.render_png(cam,path,(360,400));print('RENDERED PLUME DETAIL',f,flush=True)
print('FINAL PREVIEWS FINISHED',flush=True)
