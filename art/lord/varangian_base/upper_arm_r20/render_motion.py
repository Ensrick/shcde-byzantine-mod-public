"""Complete unchanged walking action, two views, sampled at15fps for model review."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,4);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s=bpy.context.scene;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.render.film_transparent=False;s.render.threads=2
for name,d in [('quarter',Vector((3,-4,.16))),('front',Vector((0,-4,.16)))]:
 folder=out/name;folder.mkdir();cam=gk.ensure_camera('R20 whole walk '+name);target=Vector((0,.035,1.04));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.18
 for i,f in enumerate(range(240,361,4)):
  s.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,folder/f'frame_{i:03d}.png',(520,560))
  if i%10==0:print('## R20 render',name,i,'/30',flush=True)
(out/'receipt.json').write_text(json.dumps(dict(source=bpy.data.filepath,source_frames=list(range(240,361,4)),sample_fps=15,native_fps=60,scope='Original walk clock untouched; complete two-second cycle sampled at15fps for garment coverage review, not a smoothness certification.'),indent=2))
print('## R20 complete motion preview',flush=True)
