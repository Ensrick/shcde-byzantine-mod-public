"""Actual saved full-loop and close-up 3D review; fixed renderer seed."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);fit=json.loads(Path('C:/CodexArtBackups/lord-varangian/shoulder_legs_r25/native_v1/report.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==fit['candidate_sha256'];s=bpy.context.scene;cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.cycles.seed=42;s.cycles.use_animated_seed=False;s.render.film_transparent=False;s.render.threads=2;cam=gk.ensure_camera('R25 complete model review')
def camera(target,d,scale):
 target=Vector(target);cam.location=target+Vector(d);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
if 'stills' in out.name:
 for name,d,f in [('front',(0,-4,.1),257),('left_quarter',(3,-4,.1),257),('left_side',(4,0,.1),263),('rear',(3,4,.1),290)]:
  s.frame_set(f);bpy.context.view_layer.update();camera((.03,.02,1.19),d,1.35);gk.render_png(cam,out/(name+'.png'),(720,720));print('## R25 actual still',name,flush=True)
else:
 view='side' if 'side' in out.name else 'quarter';camera((0,.035,1.04),(4,0,.14) if view=='side' else (3,-4,.14),2.18);s.cycles.samples=4
 for i,f in enumerate(range(240,360,2)):
  s.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,out/f'frame_{i:03d}.png',(480,540))
  if i%15==0:print('## R25 full loop',view,i,'/60',flush=True)
 (out/'receipt.json').write_text(json.dumps(dict(candidate_sha256=fit['candidate_sha256'],frames=list(range(240,360,2)),fps=30,dimensions=[480,540],samples=4,seed=42,animated_seed=False),indent=2))
print('## R25 saved model review complete',out,flush=True)
