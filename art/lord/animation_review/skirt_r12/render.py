"""Matched actual Cycles skirt views; no pixel edits or saved scene changes."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;HERE=ROOT/MODE;HERE.mkdir(exist_ok=True)
expected=json.loads((ROOT/'inspection.json').read_text())['source_sha256'] if MODE=='before' else json.loads((HERE/'manifest.json').read_text())['candidate_sha256']
assert sha(bpy.data.filepath)==expected
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
frames=HERE/'frames';frames.mkdir(exist_ok=True);cam=gk.ensure_camera('Lord articulated skirt review')
views={'front':((0,-6,1.15),(0,0,1),2.48,(540,675)),
 'quarter':((-4,-6,1.50),(0,0,1),2.48,(540,675)),
 'side':((6,0,1.15),(0,0,1),2.48,(540,675)),
 'back':((0,6,1.15),(0,0,1),2.48,(540,675)),
 'skirt_front':((0,-5,.85),(0,0,.88),.90,(660,550)),
 'skirt_side':((5,-2,.85),(0,0,.87),.90,(660,550))}
for n,(loc,target,scale,size) in views.items():
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 gk.render_png(cam,frames/(n+'.png'),size);print('## Skirt render',MODE,n,flush=True)
(HERE/'render.json').write_text(json.dumps({'scene_sha256':expected,'script_sha256':sha(F),'images':{n:sha(frames/(n+'.png')) for n in views},'scene_saved':False},indent=2))
