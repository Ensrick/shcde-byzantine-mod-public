"""Reduced-sample production-material complete R20 action preview."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
ART=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites')]
import gear_kit as gk,render_sprites as rs,anim_cookbook as ac
ROOT=Path('D:/CodexArtBackups/lord-attack-r20');meta=json.loads((ROOT/'authoring_report.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)==meta['candidate_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;ac.play(rig,bpy.data.actions[meta['saved_action']])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.use_denoising=True;scene.render.use_persistent_data=False;scene.render.threads=2
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R20 review');folder=ROOT/'frames';folder.mkdir(exist_ok=True)
views={'front':(0,-6,1.7),'quarter':(-4,-6,1.7),'side':(-6,0,1.7),'rear':(0,6,1.7)}
requested=sys.argv[-1]
if requested!='all':views={k:v for k,v in views.items() if k in requested.split(',')}
times=list(range(0,136,3));bank={};images={}
for name,location in views.items():
 cam.location=location;cam.rotation_euler=(Vector((-.15,-.35,1.22))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.7;bpy.context.view_layer.update();bank[name]=[list(r) for r in cam.matrix_world];images[name]={}
 for f in [54]+[f for f in times if f!=54]:
  scene.frame_set(f);bpy.context.view_layer.update();p=folder/f'{name}_{f:03d}.png'
  if not p.exists():gk.render_png(cam,p,(320,432))
  images[name][str(f)]=sha(p)
  if f%15==0:print('## R20 render',name,f,flush=True)
receipt=ROOT/'render_receipt.json';old=json.loads(receipt.read_text()) if receipt.exists() else dict(images={},camera_bank={})
old.update(candidate_sha256=meta['candidate_sha256'],fps=30,frame_samples=times,images={**old['images'],**images},camera_bank={**old['camera_bank'],**bank},resolution=[320,432],samples=12,denoise=True,author_approval=False);receipt.write_text(json.dumps(old,indent=2))
print('## R20 views rendered',list(views),flush=True)
