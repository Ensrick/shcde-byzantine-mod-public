"""Saved R8 hand restoration review using actual Cycles materials."""
from pathlib import Path
R8_FILE=Path(__file__).resolve();p=R8_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R8_FILE);HERE=R8_FILE.parent
meta=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
frames=HERE/'frames';frames.mkdir(exist_ok=True);cam=gk.ensure_camera('Lord native fist review')
views={'front':((0,-6,1.15),(0,0,1),2.48,(540,675)),
 'left':((6,0,1.15),(0,0,1),2.48,(540,675)),
 'quarter':((-4,-6,1.50),(0,0,1),2.48,(540,675)),
 'right':((-6,0,1.15),(0,0,1),2.48,(540,675)),
 'left_hand':((2,-4,2.3),(.29,-.4,1.29),.43,(600,600)),
 'left_hand_side':((4,-2,1.40),(.29,-.4,1.29),.43,(600,600)),
 'right_hand':((-2,-4,2),(-.236,-.3307,1.59),.43,(600,600))}
if MODE=='probe':views={k:v for k,v in views.items() if k in ['front','left_hand','right_hand']}
elif MODE=='rest':views={k:v for k,v in views.items() if k in ['left','quarter','right','left_hand_side']}
for name,(loc,target,scale,size) in views.items():
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 gk.render_png(cam,frames/(name+'.png'),size);print('## Restored fist render '+name,flush=True)
(HERE/('render_'+MODE+'.json')).write_text(json.dumps({'scene_sha256':meta['candidate_sha256'],'script_sha256':sha(__file__),
 'images':{n:sha(frames/(n+'.png')) for n in views},'scene_saved':False},indent=2))
