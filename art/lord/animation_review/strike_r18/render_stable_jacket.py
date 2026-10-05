"""Complete corrected-costume preview; fixed cameras, unchanged action."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
ART=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites')]
import gear_kit as gk,render_sprites as rs,anim_cookbook as ac
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19');meta=json.loads((ROOT/'jacket_fix.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(bpy.data.filepath)==meta['candidate_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;ac.play(rig,bpy.data.actions[meta['action']])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset'])
# This review uses denoising and fresh geometry evaluation to reduce low-sample
# preview shimmer. These are preview settings, not changes to unit materials.
scene.cycles.use_denoising=True;scene.render.use_persistent_data=False;scene.render.threads=2
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R19 stable jacket review');folder=ROOT/'frames';folder.mkdir(exist_ok=True)
views={'front':(0,-6,1.7),'quarter':(-4,-6,1.7),'side':(-6,0,1.7),'opposite':(4,-6,1.7),'rear':(0,6,1.7)}
times=list(range(0,109,3));configuration=dict(candidate_sha256=meta['candidate_sha256'],script_sha256=sha(__file__),samples=16,denoise=True,persistent=False,views={k:list(v) for k,v in views.items()},frames=times,resolution=[400,540])
job=ROOT/'render_job.json'
if job.exists():assert json.loads(job.read_text())==configuration
else:job.write_text(json.dumps(configuration,indent=2))
requested=sys.argv[-1]
if requested!='all':views={k:v for k,v in views.items() if k in requested.split(',')}
bank={};images={}
for name,location in views.items():
 cam.location=location;cam.rotation_euler=(Vector((-.15,-.35,1.28))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.7
 bank[name]=[list(r) for r in cam.matrix_world];images[name]={}
 # Previously disappearing frame first, so fit can be inspected while the
 # complete ordered sequence renders. Packaging restores chronological order.
 for f in [36]+[f for f in times if f!=36]:
  scene.frame_set(f);bpy.context.view_layer.update();p=folder/f'{name}_{f:03d}.png'
  if not p.exists():gk.render_png(cam,p,(400,540))
  images[name][str(f)]=sha(p)
  if f%12==0:print('## stable jacket preview',name,f,flush=True)
receipt=ROOT/'render_receipt.json';previous=json.loads(receipt.read_text()) if receipt.exists() else dict(images={},camera_bank={})
previous.update(candidate_sha256=meta['candidate_sha256'],fps=30,frame_samples=times,images={**previous['images'],**images},camera_bank={**previous['camera_bank'],**bank},configuration=configuration,author_approval=False)
receipt.write_text(json.dumps(previous,indent=2));print('## complete stable jacket renders saved',flush=True)
