"""Reopen actual fitted native; fixed original cameras plus rear support proof."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
rec=n.read(H/'fit_receipt.json');source=R/rec['scene'];assert n.sha(source)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.cycles.use_denoising=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[x for x in prefs.devices if x.type=='OPTIX'];assert gpu
for x in prefs.devices:x.use=x==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('R114 source-matched fitted proof');bank=n.read(H/'before_render.json')['bank'];target=bank['front'][0];bank['rear']=(target,(0,-1,-.1),.80);rows=[]
for view,(target,direction,ortho) in bank.items():
 hidden=[]
 if view=='unobstructed':
  for name in ['R97_R72_10_00','R97_R72_10_01','R97_R72_10_02','R110_Coupled_Rest_Cloth',*rec['round_mount']['new_supports']]:
   ob=bpy.data.objects[name];hidden.append((ob,ob.hide_render));ob.hide_render=True
 n.gk.aim_camera(cam,target,direction,ortho);dest=W/'after'/f'{view}.png';dest.parent.mkdir(exist_ok=True);assert not dest.exists();n.gk.render_png(cam,dest,(600,600));rows.append({'view':view,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
 for ob,value in hidden:ob.hide_render=value
(H/'after_render.json').write_text(json.dumps({'scene_sha256':n.sha(source),'bank':bank,'images':rows},indent=2)+'\n',encoding='utf8');print('## R114 saved native fitted wrist and shield front/side/rear proof rendered',flush=True)
