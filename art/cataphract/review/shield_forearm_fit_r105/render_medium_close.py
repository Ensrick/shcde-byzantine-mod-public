from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/'medium_d_receipt.json').read_text());p=R/rec['candidate'];assert c.sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';cam=gk.ensure_camera('R105 native fit camera');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;rows=[]
for f in [0,20]:
 s.frame_set(f);bpy.context.view_layer.update();target=rig.matrix_world@((pb['lowerarm_l'].head+pb['hand_l'].head)/2);target.z+=.02
 for name,d in {'front':(0,1,-.08),'left':(1,0,-.08),'rear':(0,-1,-.08),'quarter':(-.65,1,-.2)}.items():
  gk.aim_camera(cam,target,d,1.25);dest=W/'medium_d_close'/f'{name}_{f:03d}.png';assert not dest.exists();dest.parent.mkdir(exist_ok=True);gk.render_png(cam,dest,(720,720));rows.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'frame':f,'view':name})
(H/'medium_d_close_render.json').write_text(json.dumps({'files':rows,'actor_unturned':True,'native_materials':True},indent=2)+'\n');print('## R105D eight native forearm fitting views rendered',flush=True)
