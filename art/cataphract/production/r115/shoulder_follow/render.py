"""Complete action with original production appearance and multiple actual views."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/review';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/hoplite/sprites')]
import native as n,render_sprites as rs
rec=n.read(H/'candidate_receipt.json');check=n.read(H/'checks.json');assert check['status'].startswith('PASS')
path=R/rec['scene'];assert n.sha(path)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
cfg=n.read(R/'art/cataphract/review/sprite_pilot_r96/sprite_config.json');rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d==gpu[0]
s.cycles.device='GPU';cam=n.gk.ensure_camera('R115 shoulder-follow complete review')
views={'front_arms':((0,-.3,1.85),(0,1,-.12),1.25,(608,608)),
       'quarter':((0,-.3,1.9),(-.7,1,-.10),1.4,(608,608)),
       'shoulder':((-.18,-.32,2.04),(0,1,-.12),.55,(448,448))}
rows=[]
for f in range(0,101,2):
 s.frame_set(f);bpy.context.view_layer.update()
 for name,(center,direction,ortho,size) in views.items():
  n.gk.aim_camera(cam,center,direction,ortho);dest=W/name/f'{f:03d}.png';dest.parent.mkdir(exist_ok=True);assert not dest.exists();n.gk.render_png(cam,dest,size);rows.append({'frame':f,'view':name,'path':dest.relative_to(R).as_posix(),'sha256':n.sha(dest)})
 if f%20==0:print('## Shoulder full native material review',f,flush=True)
assert n.sha(path)==rec['scene_sha256'];(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'rows':rows,'source_fps':40,'review_fps':20,'duration_seconds':2.5,'endpoint_frame':100,'scope':'Complete unchanged source thrust/recovery; shoulder-skin proposal only, author pending/game unchanged'},indent=2)+'\n',encoding='utf8')
