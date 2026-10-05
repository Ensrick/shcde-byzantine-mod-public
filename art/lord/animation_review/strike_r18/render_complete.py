"""Actual complete keyed attack playback, production materials, fixed cameras."""
from pathlib import Path
import bpy,json,hashlib,sys
F=Path(__file__).resolve();ART=F.parents[3];ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal');meta=json.loads((ROOT/'authoring_report.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(bpy.data.filepath)==meta['candidate_sha256']
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites')]
import gear_kit as gk,render_sprites as rs,anim_cookbook as ac
from mathutils import Vector
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;ac.play(rig,bpy.data.actions[meta['saved_action']])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R18 complete-cycle review');frames=ROOT/'frames';frames.mkdir(exist_ok=True)
views={'front':(0,-6,1.7),'quarter':(-4,-6,1.7),'side':(-6,0,1.7),'opposite':(4,-6,1.7),'rear':(0,6,1.7)}
times=list(range(0,109,3));receipts={};bank={}
job=ROOT/'render_job.json';configuration=json.loads(json.dumps(dict(scene_sha256=meta['candidate_sha256'],script_sha256=sha(F),frame_samples=times,views=views)))
if job.exists():assert json.loads(job.read_text())==configuration,'Render configuration changed; use a new output directory'
else:job.write_text(json.dumps(configuration,indent=2))
requested=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'all'
if requested!='all':views={n:v for n,v in views.items() if n in requested.split(',')}
for name,location in views.items():
 cam.location=location;cam.rotation_euler=(Vector((-.15,-.35,1.28))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.7;bpy.context.view_layer.update()
 bank[name]=dict(matrix_world=[list(r) for r in cam.matrix_world],ortho_scale=3.7,resolution=[480,640]);receipts[name]={}
 for f in times:
  scene.frame_set(f);bpy.context.view_layer.update();path=frames/f'{name}_{f:03d}.png'
  if not path.exists():gk.render_png(cam,path,(480,640))
  receipts[name][str(f)]=sha(path)
  if f%12==0:print('## complete playback render',name,f,flush=True)
receipt=ROOT/'render_receipt.json'
if receipt.exists():
 old=json.loads(receipt.read_text());assert old['scene_sha256']==meta['candidate_sha256'];bank={**old['camera_bank'],**bank};receipts={**old['images'],**receipts}
receipt.write_text(json.dumps(dict(scene_sha256=meta['candidate_sha256'],action=meta['saved_action'],fps=30,frame_samples=times,camera_bank=bank,images=receipts,author_approval=False,scope='Actual production-material render, every third frame, entire attack/hold/recovery; fixed views as listed. No game export.'),indent=2))
