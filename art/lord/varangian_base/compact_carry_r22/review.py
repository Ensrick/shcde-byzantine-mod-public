"""Full figure and unobstructed shoulder-to-hand views of the saved pose."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s=bpy.context.scene;s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.1))),('side',Vector((4,0,.1))),('quarter',Vector((3,-4,.1)))]:
 cam=gk.ensure_camera('R22 complete figure '+name);target=Vector((0,-.05,.99));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.1;gk.render_png(cam,out/('whole_'+name+'.png'),(720,800))
# Hide cape for this diagnostic render only; the saved model is not edited.
bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'].hide_render=True
for name,d in [('front',Vector((0,-4,.1))),('side',Vector((4,0,.1))),('other_side',Vector((-4,0,.1)))]:
 cam=gk.ensure_camera('R22 exposed arm '+name);target=Vector((0,-.03,1.2));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.16;gk.render_png(cam,out/('diagnostic_'+name+'.png'),(720,720))
print('## R22 complete figure/arm review complete',flush=True)
