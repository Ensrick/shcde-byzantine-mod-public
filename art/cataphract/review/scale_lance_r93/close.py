"""Read-only shoulder/hand proof views of the saved candidate; no scene save."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((H/'scene_receipt.json').read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';cam=gk.ensure_camera('R93 Right Sleeve Proof');outputs=[]
for f in [0,29.5,40]:
 s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();target=rig.matrix_world@((rig.pose.bones['upperarm_r'].head+rig.pose.bones['hand_r'].head)/2)
 for view,d in [('front',(0,1,-.1)),('right',(1,0,-.1)),('quarter',(.6,1,-.15))]:
  gk.aim_camera(cam,target,d,1.45);dest=H/'_work/close'/('f'+str(f)+'_'+view+'.png');gk.render_png(cam,dest,(650,650));outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest)})
 # One explicit unobstructed source-preserving diagnostic per phase.
 hide=[o for o in s.objects if 'flower_border' in o.name or o.name=='R93_Cataphract_Native_Cloth_Cloak_R1'];states=[o.hide_render for o in hide]
 for o in hide:o.hide_render=True
 gk.aim_camera(cam,target,(.6,1,-.15),1.45);dest=H/'_work/close'/('f'+str(f)+'_cutaway.png');gk.render_png(cam,dest,(650,650));outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest)})
 for o,v in zip(hide,states):o.hide_render=v
 print('## R93 sleeve closeups',f,flush=True)
(H/'close_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'frames':outputs,'coverage':'Three phases/front true-side quarter plus diagnostic shield/cape hidden only in unsaved render memory; original poses/materials.'},indent=2)+'\n')
