"""Matched native Cycles seam proof, saved input unchanged; two CPU threads."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent.parent;ART=P.parents[1];sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites'),str(P)]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
sc=bpy.context.scene;cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.render.film_transparent=False
cam=gk.ensure_camera('Exact shoulder seam proof');cam.data.type='ORTHO'
for frame in [660,704,719,760,840]:
 sc.frame_set(frame);bpy.context.view_layer.update()
 for label,scale,target,loc,res in [
  ('game_rear',3.3,Vector((0,0,1.05)),(0,6,1.05+6*math.tan(math.radians(cfg['camera']['elevation_deg']))),(240,320)),
  ('close_rear',1.0,Vector((0,0,1.30)),(0,6,1.30+6*math.tan(math.radians(cfg['camera']['elevation_deg']))),(480,480))]:
  cam.data.ortho_scale=scale;cam.location=loc;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();gk.render_png(cam,out/f'{label}_{frame}.png',res)
(out/'receipt.json').write_text(json.dumps(dict(scene=bpy.data.filepath,sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),frames=[660,704,719,760,840],engine='CYCLES',samples=32,denoiser='OPENIMAGEDENOISE',scope='Matched original/candidate shader-camera proof only; no source saves'),indent=2))
print('## Matched seam proofs',out,flush=True)
