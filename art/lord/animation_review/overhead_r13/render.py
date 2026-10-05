"""Actual equipped overhead preparation from fixed multi-angle Cycles cameras."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE
meta=json.loads((HERE/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
frames=HERE/'frames';frames.mkdir(exist_ok=True);cam=gk.ensure_camera('Lord overhead preparation review')
views={'front':((0,-6,1.35),(0,0,1.05),2.70,(600,750)),
 'quarter':((-4,-6,1.70),(0,0,1.05),2.70,(600,750)),
 'right':((-6,0,1.35),(0,0,1.05),2.70,(600,750)),
 'left':((6,0,1.35),(0,0,1.05),2.70,(600,750)),
 'back':((0,6,1.35),(0,0,1.05),2.70,(600,750)),
 'hands':((0,-4,2.0),(0,-.15,1.7),1.05,(800,650))}
camera_bank={}
for name,(location,target,scale,size) in views.items():
 cam.location=location;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 gk.render_png(cam,frames/(name+'.png'),size);camera_bank[name]={'world_matrix':[list(row) for row in cam.matrix_world],'ortho_scale':scale,'resolution':size}
 print('## Overhead render',name,flush=True)
bpy.data.objects['Lord_R43_Settled_Cape'].hide_render=True
cam.location=(4,-4,1.90);cam.rotation_euler=(Vector((.08,-.15,1.5))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.45
gk.render_png(cam,frames/'arms_diagnostic.png',(800,700));views['arms_diagnostic']=None
(HERE/'render.json').write_text(json.dumps({'scene_sha256':meta['candidate_sha256'],'script_sha256':sha(F),'images':{name:sha(frames/(name+'.png')) for name in views},'camera_bank':camera_bank,
 'scene_saved':False,'scope':'single overhead preparation; original outfit/materials retained in equipped views; cloak hidden only in separately labelled arm diagnostic'},indent=2))
