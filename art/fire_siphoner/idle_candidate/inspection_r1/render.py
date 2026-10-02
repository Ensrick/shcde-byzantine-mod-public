"""Real Cycles idle reviews, unchanged model and sprite lights/team shaders."""
import bpy,sys,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent.parent;ART=UNIT.parent;OUT=HERE
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,fs_look,team_review_r22 as team
r=json.loads((OUT/'receipt.json').read_text(encoding='utf-8'));scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon']
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=6;scene.cycles.use_denoising=True;team.apply('red')
for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
cam=gk.three_quarter_camera(name='FS_Inspection_Review');proof='--proof' in sys.argv
views=[('three_quarter',(2.7,5,-.35)),('side',(1,0,-.08)),('sprite',(0,math.cos(math.radians(30)),-math.sin(math.radians(30))))]
if proof:views=[('front',(0,1,-.08)),('side',(1,0,-.08)),('back',(0,-1,-.08)),('three_quarter',(2.7,5,-.35))]
for kind,pair in r['actions'].items():
 ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']])
 for view,d in views:
  gk.aim_camera(cam,(-.03,-.22,1.07),d,2.7);folder=OUT/('proof' if proof else 'frames')/kind/view;folder.mkdir(parents=True,exist_ok=True)
  for f in ([1,61] if proof else range(1,121,3)):
   scene.frame_set(f);gk.render_png(cam,folder/f'{f:03d}.png',(420,460) if view!='sprite' else (336,368));print('RENDERED',kind,view,f,flush=True)
 if proof:
  scene.frame_set(61);prop.hide_render=True
  for view,d in [('front',(0,1,-.08)),('side',(1,0,-.08))]:
   gk.aim_camera(cam,(-.03,-.08,1.25),d,1.55);gk.render_png(cam,OUT/f'{kind}_arms_{view}.png',(520,560))
  prop.hide_render=False
print('INSPECTION IDLE RENDER FINISHED',flush=True)
