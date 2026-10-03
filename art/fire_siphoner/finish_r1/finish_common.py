"""Select all synchronized tracks; prevent inactive death visibility curves leaking into living clips."""
import bpy,math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import anim_cookbook as ac

def pose(receipt,label,frame):
 scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];prop=bpy.data.objects['Sol_Hand_Siphon'];plume=bpy.data.objects['IB_Helmet10_plume']
 death=label.startswith('death_');pair=receipt['deaths'][label[6:]] if death else receipt['pairs'][label]
 for obj in bpy.data.objects:
  if obj.name.startswith(('FS_Finish_Death_','FS_Death_','Fire_Siphoner_Death_')) and obj.animation_data:
   obj.animation_data.action=None
   for track in obj.animation_data.nla_tracks:track.mute=True
 for owner,key in ((rig,'body'),(prop,'prop'),(plume.data.shape_keys,'plume')):ac.play(owner,bpy.data.actions[pair[key]])
 if death:
  ac.play(bpy.data.objects[pair['objects']['drop']],bpy.data.actions[pair['drop_action']])
  for key,action in pair.get('visibility_actions',{}).items():ac.play(bpy.data.objects[pair['objects'][key]],bpy.data.actions[action])
 scene.frame_set(math.floor(frame),subframe=frame%1)
 for obj in bpy.data.objects:
  if obj.name.startswith(('FS_Finish_Death_','FS_Death_','Fire_Siphoner_Death_')):obj.hide_render=True;obj.hide_viewport=True
 prop.hide_render=prop.hide_viewport=death and frame>=pair['release']
 if death:
  for key,name in pair['objects'].items():
   if not name:continue
   visible=frame>=pair['release'] if key=='drop' else frame>=pair['blood_from'] if key=='blood' else True
   obj=bpy.data.objects[name];obj.hide_render=obj.hide_viewport=not visible
 return pair
