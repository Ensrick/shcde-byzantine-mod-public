"""Fixed production-material camera bank, full action and critical phase review."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;meta=json.loads((ROOT/'manifest.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
ac.play(rig,bpy.data.actions[meta['action']]);cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord R14 full-body strike review');frames=ROOT/('stills' if MODE=='stills' else 'frames');frames.mkdir(exist_ok=True)
views={'front':((0,-6,1.7),(0,0,1.30)), 'quarter':((-4,-6,1.95),(0,0,1.30)), 'side':((-6,0,1.7),(0,0,1.30))}
if MODE=='stills':
 timesteps=[0,12,20,28,36,44];size=(480,640)
 views.update({'left':((6,0,1.7),(0,0,1.30)),'back':((0,6,1.7),(0,0,1.30))})
else:timesteps=list(range(45));size=(384,512)
receipts={};camera_bank={}
for name,(location,target) in views.items():
 cam.location=location;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.10
 bpy.context.view_layer.update()
 camera_bank[name]={'matrix_world':[list(r) for r in cam.matrix_world],'scale':cam.data.ortho_scale,'resolution':size};receipts[name]={}
 for f in timesteps:
  scene.frame_set(f);bpy.context.view_layer.update();path=frames/(name+f'_{f:03d}.png');gk.render_png(cam,path,size);receipts[name][str(f)]=sha(path)
  print('## Strike render',name,f,flush=True)
(ROOT/('stills_receipt.json' if MODE=='stills' else 'render_receipt.json')).write_text(json.dumps({'scene_sha256':meta['candidate_sha256'],'script_sha256':sha(F),'action':meta['action'],'fps':30,'frame_samples':timesteps,'camera_bank':camera_bank,'images':receipts,'scope':'actual equipped Cycles renders, original source materials with shared team tint; no painted pose correction'},indent=2))
