"""Inspect the saved endpoint as-is; never apply the previous proxy fit."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
ac.play(rig,bpy.data.actions['Lord_R15_Exact_Skin_Endpoint_ONLY'])
scene.frame_set(44);bpy.context.view_layer.update()
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('R15 actual skin endpoint review');out=ROOT/'exact_skin_review';out.mkdir(exist_ok=True)
receipt={'scene_sha256':sha(bpy.data.filepath),'action':'Lord_R15_Exact_Skin_Endpoint_ONLY','frame':44,'scope':'endpoint diagnostic only, no completed action','images':{}}
for name,location in [('quarter',(-4,-6,1.95)),('side',(-6,0,1.7)),('front',(0,-6,1.7)),('left',(6,0,1.7)),('back',(0,6,1.7))]:
 cam.location=location;cam.rotation_euler=(Vector((0,0,1.3))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1
 path=out/f'{name}.png';gk.render_png(cam,path,(480,640));receipt['images'][name]=sha(path);print('## Exact endpoint rendered',name,flush=True)
(out/'receipt.json').write_text(json.dumps(receipt,indent=2))
