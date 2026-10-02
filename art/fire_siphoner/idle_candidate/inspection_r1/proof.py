"""Matched upward/downgoing stills; no saving of lighting or diagnostic changes."""
import bpy,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent.parent;ART=UNIT.parent
sys.path[:0]=[str(ART/'tools'),str(UNIT),str(UNIT/'carry_candidate')]
import anim_cookbook as ac,gear_kit as gk,fs_look,team_review_r22 as team
r=json.loads((HERE.parent/'downward_r2/receipt.json').read_text())
for tag,path in [('baseline',r['candidate']),('inspection',str(HERE/'probe_gentle.blend'))]:
 bpy.ops.wm.open_mainfile(filepath=path);scene=bpy.context.scene
 if tag=='baseline':
  ac.play(bpy.data.objects['Shared_Humanoid_CC0_Rig'],bpy.data.actions['FS_Relaxed_Idle_Downward_R2']);ac.play(bpy.data.objects['Sol_Hand_Siphon'],bpy.data.actions['FS_Relaxed_Idle_Downward_R2_Prop']);scene.frame_set(1)
 fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=8;scene.cycles.use_denoising=True;team.apply('red')
 for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
  if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
 cam=gk.three_quarter_camera(name='FS_Inspection_Proof')
 for view,d in [('three_quarter',(2.7,5,-.35)),('front',(0,1,-.08)),('side',(1,0,-.08)),('back',(0,-1,-.08))]:
  gk.aim_camera(cam,(-.03,-.22,1.07),d,2.7);gk.render_png(cam,HERE/f'{tag}_{view}.png',(420,460))
 if tag=='inspection':
  bpy.data.objects['Sol_Hand_Siphon'].hide_render=True
  for view,d in [('front',(0,1,-.08)),('side',(1,0,-.08)),('three_quarter',(2.7,5,-.35))]:
   gk.aim_camera(cam,(0,-.08,1.19),d,1.6);gk.render_png(cam,HERE/f'arms_{view}.png',(520,560))
print('PROOF FINISHED',flush=True)
