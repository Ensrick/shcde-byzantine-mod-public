import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent;ART=P.parents[2];sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
ROOT=Path('D:/CodexArtBackups/lord-attack-r21');scene=bpy.context.scene
if 'cloth_trial_' in Path(bpy.data.filepath).parent.name:ROOT=Path(bpy.data.filepath).parent
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.cycles.use_denoising=True;scene.render.use_persistent_data=False;scene.render.threads=2
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R21 review');views={'quarter':(-4,-6,1.7),'side':(-6,0,1.7),'rear':(0,6,1.7),'front':(0,-6,1.7)}
mode=sys.argv[-1];sample=mode.startswith('sample:');fast=mode.startswith('fast:') or sample
if fast:mode=mode.split(':',1)[1];scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=16
still=mode=='still';folder=ROOT/('probe_frames' if still else 'fast_frames' if fast else 'frames');folder.mkdir(exist_ok=True)
if not still:views={k:v for k,v in views.items() if k in mode.split(',') or mode=='all'}
start=scene.frame_start;end=scene.frame_end
times=[start] if still else list(range(start,end+1,2))
if sample:times=[start,start+30,start+55,start+80,start+110,end]
if not still and times[-1]!=end:times.append(end)
receipt={}
for n,loc in views.items():
 cam.location=loc;cam.rotation_euler=(Vector((-.10,-.30,1.20))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.5;receipt[n]={}
 for f in times:
  scene.frame_set(f);bpy.context.view_layer.update();p=folder/(f'{Path(bpy.data.filepath).stem}_{n}.png' if still else f'{n}_{f-start:03d}.png')
  if not p.exists():gk.render_png(cam,p,(300,400))
  receipt[n][str(f)]=hashlib.sha256(p.read_bytes()).hexdigest()
  if f%10==0 or still:print('## R21 render',n,f,flush=True)
if not still:
 path=ROOT/('fast_render_receipt.json' if fast else 'render_receipt.json');old=json.loads(path.read_text()) if path.exists() else {'images':{}};old.update(candidate=bpy.data.filepath,candidate_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),images={**old['images'],**receipt},frame_start=start,frame_end=end,step=2,resolution=[300,400],samples=16 if fast else 8,engine=scene.render.engine,fps=30);path.write_text(json.dumps(old,indent=2))
