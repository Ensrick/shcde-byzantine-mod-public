"""Production materials and fixed multiview playback. Never exports game art."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;meta=json.loads((ROOT/'authoring_report.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
assert meta['complete_authored_cycle']
ac.play(rig,bpy.data.actions[meta['saved_action']])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord R17 full-body review');frames=ROOT/'frames';frames.mkdir(exist_ok=True)
views={'front':((0,-6,1.7),(0,0,1.3)),'quarter':((-4,-6,1.95),(0,0,1.3)),'side':((-6,0,1.7),(0,0,1.3))}
timesteps=list(range(0,145,3));size=(384,512);receipts={};bank={}
for name,(location,target) in views.items():
 cam.location=location;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.10;bpy.context.view_layer.update()
 bank[name]={'matrix_world':[list(r) for r in cam.matrix_world],'scale':cam.data.ortho_scale,'resolution':size};receipts[name]={}
 for f in timesteps:
  scene.frame_set(f);bpy.context.view_layer.update();path=frames/(name+f'_{f:03d}.png');gk.render_png(cam,path,size);receipts[name][str(f)]=sha(path)
  print('## R17 render',name,f,flush=True)
(ROOT/'render_receipt.json').write_text(json.dumps({'scene_sha256':meta['candidate_sha256'],'action':meta['saved_action'],'fps':30,'frame_samples':timesteps,'camera_bank':bank,'images':receipts,'scope':'Actual Cycles production materials, every third frame, whole attack and recovery; original meshes and shared team tint. Author approval pending.'},indent=2))
