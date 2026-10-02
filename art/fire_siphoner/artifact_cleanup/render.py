"""Matched real-model stills and a fresh unchanged relaxed idle after armor cleanup."""
import bpy,sys,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent;OUT=HERE/'r1'
sys.path[:0]=[str(ART/'tools'),str(UNIT),str(UNIT/'carry_candidate')]
import anim_cookbook as ac,gear_kit as gk,fs_look,team_review_r22 as team
r=json.loads((OUT/'receipt.json').read_text())
def setup():
 scene=bpy.context.scene;fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=8;scene.cycles.use_denoising=True;team.apply('red')
 for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
  if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];prop=bpy.data.objects['Sol_Hand_Siphon']
 ac.play(rig,bpy.data.actions['FS_Relaxed_Idle_R1']);ac.play(prop,bpy.data.actions['FS_Relaxed_Idle_R1_Prop']);scene.frame_set(1)
 return scene,gk.three_quarter_camera(name='FS_Artifact_Review')
for tag,path in ([] if '--loop-only' in sys.argv else [('before',r['source']),('after',r['candidate'])]):
 bpy.ops.wm.open_mainfile(filepath=path);scene,cam=setup()
 for view,d in [('three_quarter',(2.7,5,-.35)),('side',(1,0,-.08)),('back',(0,-1,-.08))]:
  gk.aim_camera(cam,(-.03,-.22,1.07),d,2.7);gk.render_png(cam,OUT/f'{tag}_{view}.png',(420,460))
 gk.aim_camera(cam,(0,-.1,1.02),(2.7,5,-.35),1.25);gk.render_png(cam,OUT/f'{tag}_waist.png',(740,560))
if '--stills' not in sys.argv:
 if '--loop-only' in sys.argv:
  bpy.ops.wm.open_mainfile(filepath=r['candidate']);scene,cam=setup()
 for view,d in [('three_quarter',(2.7,5,-.35)),('side',(1,0,-.08))]:
  gk.aim_camera(cam,(-.03,-.22,1.07),d,2.7);folder=OUT/'frames'/view;folder.mkdir(parents=True,exist_ok=True)
  for f in range(1,81,2):
   scene.frame_set(f);gk.render_png(cam,folder/f'{f:03d}.png',(420,460));print('CLEAN IDLE',view,f,flush=True)
print('CLEANUP RENDER FINISHED',flush=True)
