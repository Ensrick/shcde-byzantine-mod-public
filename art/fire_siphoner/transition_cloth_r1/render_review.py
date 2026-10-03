"""Authentic current-model previews; no scene/model edits are saved."""
import bpy,sys,json,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,fs_look,team_review_r22 as team
scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];plume='--plume' in sys.argv;proof='--proof' in sys.argv
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=4;scene.cycles.use_denoising=True;team.apply('red')
for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
r=json.loads((HERE/('probe_plume.json' if plume else 'probe_bridge.json')).read_text());pair=r['pair'];ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']])
cam=gk.three_quarter_camera(name='FS_Polish_Review_R1');kind='plume_probe' if plume else 'rest_ready'
views=[('three_quarter',(2.7,5,-.35)),('side',(1,0,-.08))]
if proof:views=[('front',(0,1,-.08)),('side',(1,0,-.08)),('back',(0,-1,-.08)),('three_quarter',(2.7,5,-.35))]
frames=[1,25,49] if proof else list(range(1,50,3))
if plume:frames=[61,151,241] if proof else list(range(61,242,6))
for view,d in views:
 gk.aim_camera(cam,(-.03,-.22,1.07),d,2.7);folder=HERE/('proof' if proof else 'frames')/kind/view;folder.mkdir(parents=True,exist_ok=True)
 for f in frames:
  path=folder/f'{f:03d}.png'
  if path.exists():continue
  scene.frame_set(f);gk.render_png(cam,path,(336,368));print('RENDERED',kind,view,f,flush=True)
if proof and not plume:
 scene.frame_set(25);prop.hide_render=True
 for view,d in [('front',(0,1,-.08)),('side',(1,0,-.08))]:
  gk.aim_camera(cam,(-.03,-.08,1.25),d,1.55);gk.render_png(cam,HERE/f'transition_arms_{view}.png',(420,460))
print('POLISH REVIEW FINISHED',flush=True)
