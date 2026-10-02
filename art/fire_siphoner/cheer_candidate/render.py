"""Cycles review of the real saved character, without saving render-only changes."""
import bpy, sys, json, math
from pathlib import Path
HERE=Path(__file__).resolve().parent; UNIT=HERE.parent; ART=UNIT.parent; OUT=HERE/'r1'
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT)]
import anim_cookbook as ac, gear_kit as gk, b1_common as b1, fs_look, team_review_r22 as team
r=json.loads((OUT/'receipt.json').read_text(encoding='utf-8'))
scene=bpy.context.scene;rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon']
fs_look.metal_look();fs_look.review_render(scene,transparent=True)
scene.cycles.samples=8;scene.cycles.use_denoising=True;team.apply('red')
for n in ('Fire_Siphoner_Death_Siphon','Fire_Siphoner_Death_Arrow_Prop','Fire_Siphoner_Death_Blood','Ground'):
 if n in bpy.data.objects:bpy.data.objects[n].hide_render=True
cam=gk.three_quarter_camera(name='FS_Cheer_Review');proof='--proof' in sys.argv
views=[('three_quarter',(2.7,5,-.35)),('side',(1,0,-.08)),('sprite',(0,math.cos(math.radians(30)),-math.sin(math.radians(30))))]
if proof:views=[('front',(0,1,-.08)),('side',(1,0,-.08)),('back',(0,-1,-.08)),('three_quarter',(2.7,5,-.35))]
pair=r['actions']['cheer'];ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']])
for view,d in views:
 gk.aim_camera(cam,(-.03,-.25,1.13),d,2.85)
 folder=OUT/('proof' if proof else 'frames')/view;folder.mkdir(parents=True,exist_ok=True)
 for f in ([1,29,41,61] if proof else range(1,81,2)):
  scene.frame_set(f);gk.render_png(cam,folder/f'{f:03d}.png',(420,460) if view!='sprite' else (336,368));print('RENDERED CHEER',view,f,flush=True)
if proof:
 scene.frame_set(41);prop.hide_render=True
 for view,d in [('front',(0,1,-.08)),('side',(1,0,-.08))]:
  gk.aim_camera(cam,(-.03,-.12,1.3),d,1.5);gk.render_png(cam,OUT/f'arms_{view}.png',(520,560))
print('CHEER RENDER FINISHED',flush=True)
