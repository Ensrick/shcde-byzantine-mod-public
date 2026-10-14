"""Full native rest frame sequence and rear support proof; original action retained."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
rec=n.read(H/'fit_receipt.json');path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,20);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2;s.cycles.use_denoising=False
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('R114 actual whole rest contact review');bank=n.read(H/'after_render.json')['bank'];rows=[]
s.frame_set(0);bpy.context.view_layer.update();target=bank['front'][0]
bpy.data.objects['R110_Coupled_Rest_Cloth'].hide_render=True
n.gk.aim_camera(cam,target,(-.5,-1,-.12),.75);p=W/'support_rear_unobstructed.png';assert not p.exists();n.gk.render_png(cam,p,(720,720));rows.append({'frame':0,'view':'rear cloak-hidden support diagnostic','path':p.relative_to(R).as_posix(),'sha256':n.sha(p)})
bpy.data.objects['R110_Coupled_Rest_Cloth'].hide_render=False
# Full action coverage, source 145 frames at40fps. Sample every4 frames for a
# 10fps review GIF with unchanged3.6second timing; not a production resample.
for frame in range(0,145,4):
 s.frame_set(frame);bpy.context.view_layer.update();n.gk.aim_camera(cam,target,(-.35,1,-.15),.95)
 p=W/'rest_loop'/f'{frame:03d}.png';p.parent.mkdir(exist_ok=True);assert not p.exists();n.gk.render_png(cam,p,(480,600));rows.append({'frame':frame,'view':'equipped full rest','path':p.relative_to(R).as_posix(),'sha256':n.sha(p)})
(H/'motion_render.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'images':rows,'source_fps':40,'review_fps':10,'source_action_unchanged':True},indent=2)+'\n');print('## R114 whole native rest and positive support rear diagnostic rendered',flush=True)
