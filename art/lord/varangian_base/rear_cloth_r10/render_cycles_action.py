"""Author review: actual atlas Cycles/light/tint path, complete181 frames."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
P=Path(__file__).parent.parent;ART=P.parents[1]
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/sprites'),str(P)]
import gear_kit as gk,render_sprites as rs,game_team_tint
view=sys.argv[-2];out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
report=json.loads((Path(bpy.data.filepath).parent/'report.json').read_text());sc=bpy.context.scene
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
sc.render.film_transparent=False;assert sc.render.engine=='CYCLES' and sc.render.threads==2
cam=gk.ensure_camera('Lord Cycles action review');cam.data.type='ORTHO';cam.data.ortho_scale=3.3;target=Vector((0,0,1.05))
if view=='game_rear':position=(0,6,1.05+6*math.tan(math.radians(cfg['camera']['elevation_deg'])))
elif view=='quarter':position=(-4.2,-4.2,1.9)
else:raise ValueError(view)
cam.location=position;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
start,end=report['review_frames'];assert end-start+1==181
for f in range(start,end+1):
 sc.frame_set(f);bpy.context.view_layer.update();gk.render_png(cam,out/f'{view}_{f:03d}.png',(240,320))
 if (f-start)%20==0:print('## Cycles review',view,f,end,flush=True)
(out/'receipt.json').write_text(json.dumps(dict(candidate_sha256=report['candidate_sha256'],view=view,frames=[start,end],fps=report['fps'],engine='CYCLES',samples=8,threads=2,lighting_preset=cfg['lighting']['preset'],team=1,camera_location=list(cam.location),camera_target=list(target),ortho_scale=3.3,resolution=[240,320],scope='Complete action, actual atlas Cycles/material/light/tint path; reduced review resolution/samples; no sprite export, geometry changes or scene save'),indent=2))
print('## Cycles complete',view,flush=True)
