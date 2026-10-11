"""Complete three-angle walk at original timing, plus multi-angle details."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,compare_preservation as cp,render_sprites as rs,game_team_tint
source=Path(bpy.data.filepath);s=bpy.context.scene
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
def camera(name,d,target,scale):
 cam=gk.ensure_camera('R29 '+name);cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;return cam
media={}
for name,d in [('front',(0,-4,.10)),('quarter',(3,-4,.10)),('left_side',(4,0,.10)),('rear',(-3,4,.10))]:
 s.frame_set(240);bpy.context.view_layer.update();cam=camera(name,d,Vector((0,-.04,1.02)),2.05);gk.render_png(cam,out/(name+'.png'),(640,720));media[name]=cp.sha_file(out/(name+'.png'));print('## R29 detail',name,flush=True)
if 'stills' in out.name:sys.exit(0)
for name,d in [('quarter',(3,-4,.10)),('left_side',(4,0,.10)),('rear',(-3,4,.10))]:
 folder=out/(name+'_walk');folder.mkdir();cam=camera(name+' walk',d,Vector((0,-.04,1.02)),2.05)
 for i,f in enumerate(range(240,360,2)):
  s.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,folder/f'{i:03d}.png',(360,432))
  if i%15==0:print('## R29 complete walk',name,i,'/60',flush=True)
(out/'render.json').write_text(json.dumps(dict(source=str(source),source_sha256=cp.sha_file(source),views=media,native_frames=[240,360],native_fps=60,playback_fps=30,render_count=184,scope='Actual saved model in complete walk, cape hidden pending equipped rebake. Orthographic Cycles/4 samples/denoised; no image manipulation.'),indent=2))

