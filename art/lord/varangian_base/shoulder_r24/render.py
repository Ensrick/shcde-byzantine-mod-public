"""Render the actual saved correction in multiple views through the full walk."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(exist_ok=False,parents=True);expected=json.loads(Path('C:/CodexArtBackups/lord-varangian/shoulder_r24/layers_v1/B_native_continuous_sleeves.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==expected['candidate_sha256']
s=bpy.context.scene;cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
cam=gk.ensure_camera('R24 shoulder correction review')
def camera(target,d,scale):
 target=Vector(target);cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
if 'stills' in out.name:
 for name,d,f in [('front',(0,-4,.2),257),('left_quarter',(2.3,-4,.2),257),('left_side',(4,0,.2),263),('rear',(3,4,.2),290)]:
  s.frame_set(f);bpy.context.view_layer.update();camera((.04,.02,1.32),d,.88);gk.render_png(cam,out/(name+'.png'),(720,720));print('## R24 shoulder still',name,flush=True)
else:
 view='left_side' if 'side' in out.name else 'left_quarter';d=(4,0,.14) if view=='left_side' else (3,-4,.14);camera((0,.035,1.04),d,2.18);s.cycles.samples=2
 for i,f in enumerate(range(240,360,2)):
  s.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,out/f'frame_{i:03d}.png',(420,480))
  if i%15==0:print('## R24 complete correction loop',view,i,'/60',flush=True)
 (out/'receipt.json').write_text(json.dumps(dict(candidate_sha256=expected['candidate_sha256'],view=view,frames=list(range(240,360,2)),fps=30,dimensions=[420,480],samples=2),indent=2))
print('## R24 saved shoulder review complete',out,flush=True)
