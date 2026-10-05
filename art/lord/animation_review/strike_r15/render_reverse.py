"""Opposite-side and rear critical phases of the final mounted action."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;meta=json.loads((ROOT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
ac.play(rig,bpy.data.actions[meta['action']]);cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord R14 reverse review');out=ROOT/'reverse';out.mkdir(exist_ok=True);receipts={}
for name,location in [('left',(6,0,1.7)),('back',(0,6,1.7))]:
 cam.location=location;cam.rotation_euler=(Vector((0,0,1.30))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1;receipts[name]={}
 for f in [0,20,36,44]:
  scene.frame_set(f);bpy.context.view_layer.update();path=out/(name+f'_{f:03d}.png');gk.render_png(cam,path,(480,640));receipts[name][str(f)]=sha(path);print('## Reverse strike render',name,f,flush=True)
(ROOT/'reverse_receipt.json').write_text(json.dumps({'scene_sha256':meta['candidate_sha256'],'script_sha256':sha(F),'images':receipts},indent=2))
