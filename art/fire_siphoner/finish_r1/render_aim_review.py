"""True Cycles renders of the saved low/middle/high holds, with unchanged sprite lighting."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT),str(UNIT/'carry_candidate')]
import anim_cookbook as ac,gear_kit as gk,fs_look,team_review_r22 as team
r=json.loads((HERE/'motion_receipt.json').read_text());scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];prop=bpy.data.objects['Sol_Hand_Siphon'];plume=bpy.data.objects['IB_Helmet10_plume']
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=8;scene.cycles.use_denoising=True;team.apply('red')
for obj in bpy.data.objects:
 if obj.name.startswith(('FS_Finish_Death_','Fire_Siphoner_Death_')) or obj.name=='Ground':obj.hide_render=True
cam=gk.three_quarter_camera(name='FS_Finish_Aim_Review');dest=HERE/'review/aim';dest.mkdir(parents=True,exist_ok=True)
for label in ('aim_low','aim','aim_high'):
 pair=r['pairs'][label]
 for owner,key in ((rig,'body'),(prop,'prop'),(plume.data.shape_keys,'plume')):ac.play(owner,bpy.data.actions[pair[key]])
 scene.frame_set(1);prop.hide_render=False
 for obj in bpy.data.objects:
  if obj.name.startswith(('FS_Finish_Death_','Fire_Siphoner_Death_','FS_Death_')):obj.hide_render=True
 for angle,direction in (('front',(0,1,-.16)),('quarter',(.7,1,-.16)),('side',(1,.02,-.16))):
  gk.aim_camera(cam,Vector((0,-.12,.9)),direction,2.6);gk.render_png(cam,dest/(label+'_'+angle+'.png'),(400,440))
  print('AIM REVIEW RENDER',label,angle,flush=True)
